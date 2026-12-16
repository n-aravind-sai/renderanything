"""Run the Reverse Decision ComfyUI + Three.js + Mesh2Motion + Raea branching video pipeline."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DEFAULT_PIPELINE = ROOT.parent / "image_gen testing"
WORKFLOWS_DIR = ROOT / "video_workflows"
sys.path.insert(0, str(WORKFLOWS_DIR))
sys.path.insert(0, str(WORKFLOWS_DIR / "motion_labs_3d"))
sys.path.insert(0, str(HERE))

from branch_story import (  # noqa: E402
    attach_visual_timing,
    compile_story_beats,
    merge_branch_sfx,
    resolve_branch_id,
)
from picture_review import require_picture_review  # noqa: E402


GLB_KIT_PREP = HERE / "glb_kit_prep.mjs"
TEMPLATE_MAIN = HERE / "templates" / "Main.tsx"
MUTED = "motion-proof-muted.mp4"
TIMED = "motion-proof-with-sound.mp4"
PROOF_INPUTS = "preview-inputs.sha256"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _pipeline_root() -> Path:
    root = Path(os.environ.get("MOTION_LAB_PIPELINE_ROOT", DEFAULT_PIPELINE)).resolve()
    if not (root / "pipeline" / "raea_run.py").is_file():
        raise FileNotFoundError(f"Cannot find pipeline/raea_run.py in {root}. Set MOTION_LAB_PIPELINE_ROOT.")
    return root


def _import_shared_pipeline():
    proot = _pipeline_root()
    if str(proot) not in sys.path:
        sys.path.insert(0, str(proot))
    from pipeline import audio_captions, comfy_assets, config, gpu_guard, raea_run
    from pipeline.asset_prep import fetch_polyfork_glb, load_polyfork_catalog, resolve_polyfork_entry

    return {
        "root": proot,
        "audio_captions": audio_captions,
        "comfy_assets": comfy_assets,
        "config": config,
        "gpu_guard": gpu_guard,
        "raea_run": raea_run,
        "load_polyfork_catalog": load_polyfork_catalog,
        "resolve_polyfork_entry": resolve_polyfork_entry,
        "fetch_polyfork_glb": fetch_polyfork_glb,
    }


def _resolve_work_dir(job_path: Path, raw: dict[str, Any]) -> Path:
    work_raw = raw.get("work_dir")
    if not work_raw:
        return job_path.parent.resolve()
    p = Path(work_raw)
    return p.resolve() if p.is_absolute() else (job_path.parent / p).resolve()


def _branch_work_dir(base_work: Path, mode: str, branch_id: str | None, raw: dict[str, Any]) -> Path:
    default_branch = raw.get("story", {}).get("decision_fork", {}).get("default_branch")
    if mode == "full_rewind" and (branch_id is None or branch_id == default_branch):
        return base_work
    tag = f"{mode}_{branch_id or 'default'}" if mode != "branch_rebuild" else (branch_id or "default")
    return base_work / "branches" / tag


def _make_job_spec(
    shared: dict[str, Any],
    job_path: Path,
    raw_override: dict[str, Any],
    work_dir: Path,
    output_mp4: Path,
):
    JobSpec = shared["config"].JobSpec
    with TemporaryDirectory(dir=work_dir.parent if work_dir.parent.is_dir() else ROOT) as tmp:
        tmp_job = Path(tmp) / job_path.name
        tmp_data = copy.deepcopy(raw_override)
        tmp_data["work_dir"] = str(work_dir)
        tmp_data["output_mp4"] = str(output_mp4)
        tmp_job.write_text(json.dumps(tmp_data, indent=2), encoding="utf-8")
        return JobSpec.from_file(tmp_job)


def stage_comfy(shared: dict[str, Any], job_path: Path, raw: dict[str, Any], base_work: Path) -> dict[str, Any]:
    """Generate ComfyUI backdrops & de-lit textures into base_work/comfy_assets under GPU guard."""
    dummy_beats = [{"id": "comfy_prep", "narration": ""}]
    prep_raw = {**raw, "beats": dummy_beats}
    job = _make_job_spec(shared, job_path, prep_raw, base_work, base_work / f"{raw.get('name', job_path.stem)}.mp4")
    tools = shared["config"].discover_toolchain()
    manifest = shared["comfy_assets"].generate_comfy_assets(job, tools, job_path.parent)
    return manifest


def stage_assets(
    shared: dict[str, Any],
    job_path: Path,
    raw: dict[str, Any],
    base_work: Path,
    comfy_manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    """Prepare uniform GLBs via Mesh2Motion retargeting/clip packing + glTF-Transform normalization."""
    raw_dir = base_work / "raw_assets"
    prepped_dir = base_work / "prepped_assets"
    raw_dir.mkdir(parents=True, exist_ok=True)
    prepped_dir.mkdir(parents=True, exist_ok=True)

    asset_specs = list(raw.get("assets", []))
    catalog: dict[str, Any] | None = None
    manifest: list[dict[str, Any]] = []

    with TemporaryDirectory(dir=base_work) as scratch:
        scratch_dir = Path(scratch)
        for idx, raw_spec in enumerate(asset_specs):
            spec = dict(raw_spec)
            asset_id = str(spec.get("id") or f"asset_{idx}")
            role = str(spec.get("role", "prop")).lower()

            prep_spec: dict[str, Any] = {
                "id": asset_id,
                "output_glb": str(prepped_dir / f"{asset_id}.glb"),
                "meta_out": str(prepped_dir / f"{asset_id}.prep.json"),
                "height_m": spec.get("height_m"),
                "pivot": spec.get("pivot", "below"),
                "facing_yaw_deg": spec.get("facing_yaw_deg", 0),
                "simplify": spec.get("simplify"),
                "error": spec.get("simplify_error", 0.01),
                "max_tex": int(spec.get("max_tex", 1024)),
                "keep_parts": bool(spec.get("keep_parts", False)),
                "strip_animations": bool(spec.get("strip_animations", False)),
                "roughness": spec.get("roughness"),
                "metalness": spec.get("metalness"),
                "skeleton_type": spec.get("skeleton_type", "human"),
                "root_correction_x_degrees": spec.get("root_correction_x_degrees", 0),
                "clips": spec.get("clips", []),
            }

            sidecar: dict[str, Any] = {
                "id": asset_id,
                "role": role,
                "license": str(spec.get("license", "")),
                "credit": str(spec.get("credit", "")),
            }

            if spec.get("mesh2motion_model"):
                prep_spec["mesh2motion_model"] = str(spec["mesh2motion_model"])
                sidecar["source"] = str(spec["mesh2motion_model"])
                sidecar["license"] = sidecar["license"] or "CC0 / CC-BY (Mesh2Motion manifest)"
            elif spec.get("polyfork_id") or spec.get("polyfork_query"):
                if catalog is None:
                    catalog = shared["load_polyfork_catalog"]()
                entry = shared["resolve_polyfork_entry"](
                    catalog,
                    polyfork_id=spec.get("polyfork_id"),
                    query=spec.get("polyfork_query"),
                    asset_type=spec.get("polyfork_type"),
                    kit=spec.get("polyfork_kit"),
                )
                raw_glb = shared["fetch_polyfork_glb"](entry, raw_dir)
                prep_spec["input_glb"] = str(raw_glb)
                sidecar.update(
                    {
                        "source": entry.get("page"),
                        "license": "CC BY 4.0",
                        "credit": f"Polyfork: {entry.get('title')} ({entry.get('id')})",
                        "polyfork_id": entry.get("id"),
                        "kit": entry.get("kit"),
                    }
                )
            elif spec.get("glb_path"):
                src = Path(spec["glb_path"])
                if not src.is_absolute():
                    cand_job = (job_path.parent / src).resolve()
                    cand_root = (ROOT / src).resolve()
                    src = cand_job if cand_job.is_file() else cand_root
                if not src.is_file():
                    raise FileNotFoundError(f"GLB asset {asset_id!r} not found: {spec['glb_path']}")
                prep_spec["input_glb"] = str(src)
                sidecar["source"] = str(src)
                sidecar["license"] = sidecar["license"] or "local"
            else:
                raise ValueError(f"Asset {asset_id!r} needs 'mesh2motion_model', 'polyfork_id'/'polyfork_query', or 'glb_path'")

            tex_ref = spec.get("bind_comfy_texture")
            if tex_ref:
                if tex_ref not in comfy_manifest:
                    raise KeyError(f"Asset {asset_id!r} references missing ComfyUI texture {tex_ref!r}")
                prep_spec["albedo"] = str(comfy_manifest[tex_ref]["path"])

            spec_file = scratch_dir / f"{asset_id}_prep_spec.json"
            spec_file.write_text(json.dumps(prep_spec, indent=2), encoding="utf-8")
            subprocess.run(["node", str(GLB_KIT_PREP), "--spec", str(spec_file)], check=True)

            prep_report = read_json(prepped_dir / f"{asset_id}.prep.json")
            if prep_report.get("credit") and not sidecar["credit"]:
                sidecar["credit"] = prep_report["credit"]
            sidecar["prep"] = {
                "triangles": prep_report["after"]["triangles"],
                "dims": prep_report["after"]["dims"],
                "bytes": prep_report["outputBytes"],
                "animations": prep_report["after"]["animations"],
            }
            sidecar_path = prepped_dir / f"{asset_id}.glb.json"
            write_json(sidecar_path, sidecar)

            clip_durations = {a["name"]: a["duration"] for a in prep_report["after"]["animations"]}
            manifest.append(
                {
                    "id": asset_id,
                    "role": role,
                    "glb_path": str(prepped_dir / f"{asset_id}.glb"),
                    "sidecar_path": str(sidecar_path),
                    "relPath": f"models/{asset_id}.glb",
                    "position": spec.get("position", [0, 0, 0]),
                    "rotation": spec.get("rotation", [0, 0, 0]),
                    "scale": spec.get("scale", 1.0),
                    "defaultClip": spec.get("default_clip") or (next(iter(clip_durations), None)),
                    "clipDurations": clip_durations,
                    "triangles": prep_report["after"]["triangles"],
                    "dims": prep_report["after"]["dims"],
                }
            )

    write_json(base_work / "assets_manifest.json", manifest)
    return manifest


def stage_voice_and_scene(
    shared: dict[str, Any],
    job_path: Path,
    raw: dict[str, Any],
    base_work: Path,
    branch_work: Path,
    *,
    mode: str,
    branch_id: str | None,
    comfy_manifest: dict[str, Any],
    assets_manifest: list[dict[str, Any]],
) -> tuple[dict[str, Any], Path]:
    """Generate branch-locked narration, Whisper word alignment, -14 LUFS mix, and Raea project."""
    branch_work.mkdir(parents=True, exist_ok=True)
    fps = int(raw.get("fps", 30))
    compiled_beats, story_meta = compile_story_beats(raw, mode=mode, branch_id=branch_id, fps=fps)
    branch_sfx = merge_branch_sfx(raw, mode=mode, branch_id=story_meta["branch_id"])

    ep_name = str(raw.get("name") or job_path.stem)
    out_mp4_name = (
        f"{ep_name}.mp4"
        if branch_work == base_work
        else f"{ep_name}__{story_meta['branch_id']}.mp4"
    )
    compiled_raw = copy.deepcopy(raw)
    compiled_raw["beats"] = compiled_beats
    compiled_raw["sfx_events"] = branch_sfx

    job = _make_job_spec(shared, job_path, compiled_raw, branch_work, branch_work / out_mp4_name)
    tools = shared["config"].discover_toolchain()
    audio_captions = shared["audio_captions"]

    has_speech = any(str(b.get("narration", "")).strip() for b in compiled_beats)
    timing = audio_captions.generate_voiceover(job, tools)
    if has_speech:
        audio_captions.align_captions(job, tools, timing)
    else:
        (branch_work / "words.json").write_text("[]", encoding="utf-8")
        (branch_work / "captions.srt").write_text("", encoding="utf-8")
    audio_captions.mix_and_master_audio(job, tools, timing)

    # Enforce exact frame count on any beat requesting exact_frames (such as the 45-frame rewind).
    exact_map = {b["id"]: int(b["exact_frames"]) for b in compiled_beats if b.get("exact_frames")}
    if exact_map and timing.get("beats"):
        beats_list = timing["beats"]
        cursor = int(beats_list[0].get("start_frame", 0))
        for b in beats_list:
            span = exact_map.get(b["id"], max(1, int(b["end_frame"]) - int(b["start_frame"])))
            b["start_frame"] = cursor
            b["end_frame"] = cursor + span
            b["start_sec"] = round(cursor / job.fps, 4)
            b["end_sec"] = round((cursor + span) / job.fps, 4)
            cursor += span
        tail_frames = max(0, round(float(job.voice.get("tail_pad_sec", 0.25)) * job.fps))
        timing["frame_count"] = max(int(timing["frame_count"]), cursor + tail_frames)
        timing["duration"] = round(timing["frame_count"] / job.fps, 4)
        write_json(branch_work / "timing.json", timing)

    visual_beats = attach_visual_timing(compiled_beats, timing, job.fps)

    # Scaffold Raea 3D project
    project_dir = branch_work / "raea_project"
    assets_dir = project_dir / "assets"
    models_dir = assets_dir / "models"
    comfy_dir = assets_dir / "comfy"
    comps_dir = project_dir / "compositions"
    data_dir = comps_dir / "data"
    for d in (project_dir / ".raea", models_dir, comfy_dir, data_dir, project_dir / "out"):
        d.mkdir(parents=True, exist_ok=True)
    (project_dir / ".raea" / "project").write_text("", encoding="utf-8")

    title = str(raw.get("raea", {}).get("title") or f"{ep_name} ({story_meta['branch_label'] or mode})")
    (project_dir / "brief.ts").write_text(
        'import { brief } from "raea/brief";\n\n'
        "export default brief({\n"
        f"  title: {json.dumps(title)},\n"
        '  for: "Reverse Decision branching 3D story (ComfyUI + Mesh2Motion + Raea)",\n'
        '  mode: ["explain", "story"],\n'
        "});\n",
        encoding="utf-8",
    )
    write_json(
        project_dir / "tsconfig.json",
        {
            "compilerOptions": {
                "jsx": "react-jsx",
                "module": "esnext",
                "moduleResolution": "bundler",
                "target": "es2022",
                "strict": True,
                "noEmit": True,
            }
        },
    )

    has_master = (branch_work / "audio_master.wav").is_file()
    if has_master:
        shutil.copy2(branch_work / "audio_master.wav", assets_dir / "audio_master.wav")

    words_data = read_json(branch_work / "words.json") if (branch_work / "words.json").is_file() else []
    write_json(data_dir / "words.json", words_data)
    write_json(data_dir / "timing.json", timing)

    comfy_rel_map: dict[str, str] = {}
    for cid, cinfo in comfy_manifest.items():
        src_img = Path(cinfo["path"])
        if src_img.is_file():
            dst_img = comfy_dir / src_img.name
            if cinfo.get("kind") in ("backdrop", "depth_restyle"):
                # Lift ultra-dark near-black pixels above 8-bit H.264 macroblocking threshold.
                from PIL import Image

                with Image.open(src_img) as im:
                    rgb = im.convert("RGB")
                    lut = [min(255, round(24 + (231 / 255.0) * p)) for p in range(256)] * 3
                    rgb.point(lut).save(dst_img)
            else:
                shutil.copy2(src_img, dst_img)
            comfy_rel_map[cid] = f"comfy/{src_img.name}"

    manifest_assets: list[dict[str, Any]] = []
    for item in assets_manifest:
        src_glb = Path(item["glb_path"])
        if src_glb.is_file():
            shutil.copy2(src_glb, models_dir / src_glb.name)
        sidecar = Path(item["sidecar_path"])
        if sidecar.is_file():
            shutil.copy2(sidecar, models_dir / sidecar.name)
        manifest_assets.append(
            {
                "id": item["id"],
                "role": item["role"],
                "relPath": item["relPath"],
                "position": item["position"],
                "rotation": item["rotation"],
                "scale": item["scale"],
                "defaultClip": item.get("defaultClip"),
                "clipDurations": item.get("clipDurations", {}),
            }
        )

    scene_cfg = dict(raw.get("scene", {}))
    backdrop_cfg = dict(scene_cfg.get("backdrop", {}))
    backdrop_id = backdrop_cfg.get("comfy_id") or next(
        (cid for cid, info in comfy_manifest.items() if info.get("kind") in ("backdrop", "depth_restyle")),
        None,
    )
    backdrop_manifest = None
    if backdrop_id and backdrop_id in comfy_rel_map:
        backdrop_manifest = {
            "relPath": comfy_rel_map[backdrop_id],
            "width": float(backdrop_cfg.get("width", 22.0)),
            "position": backdrop_cfg.get("position", [0.0, 5.2, -12.0]),
            "rotation": backdrop_cfg.get("rotation", [0.0, 0.0, 0.0]),
        }

    ground_cfg = dict(scene_cfg.get("ground", scene_cfg.get("terrain", {})))
    ground_tex_id = ground_cfg.get("comfy_texture_id") or next(
        (cid for cid, info in comfy_manifest.items() if info.get("kind") == "texture"),
        None,
    )
    ground_tex_manifest = (
        {"relPath": comfy_rel_map[ground_tex_id]}
        if ground_tex_id and ground_tex_id in comfy_rel_map
        else None
    )

    scene_manifest = {
        "compositionId": f"{ep_name}-{story_meta['branch_id'] or 'main'}".replace("_", "-"),
        "width": job.width,
        "height": job.height,
        "audio": {"hasMasterWav": has_master},
        "captions": {
            "enabled": job.burn_captions,
            "wordsPerCue": int(raw.get("captions", {}).get("words_per_cue", 2)),
            "highlightColor": str(raw.get("captions", {}).get("highlight_color", "#FFD83D")),
        },
        "look": raw.get("look", {"style": "zack_stylized"}),
        "scene": {
            "background": scene_cfg.get("background", "#182235"),
            "fog": scene_cfg.get("fog"),
            "ground": ground_cfg,
            "defaultCamera": scene_cfg.get("default_camera", {"pos": [0.0, 1.5, 4.6], "target": [0.0, 0.9, 0.0], "fov": 42}),
        },
        "backdrop": backdrop_manifest,
        "groundTexture": ground_tex_manifest,
        "assets": manifest_assets,
        "story": story_meta,
        "visualBeats": visual_beats,
    }
    write_json(data_dir / "scene_manifest.json", scene_manifest)

    custom_tsx = raw.get("raea", {}).get("custom_tsx")
    src_tsx = (job_path.parent / custom_tsx).resolve() if custom_tsx else TEMPLATE_MAIN
    shutil.copy2(src_tsx, comps_dir / "Main.tsx")
    write_json(branch_work / "branch_build_meta.json", {"mode": mode, **story_meta, "output_mp4": str(job.output_mp4)})
    return timing, project_dir


def _fingerprint(project: Path, job_path: Path, build_meta_path: Path) -> str:
    paths = [project / name for name in ("brief.ts", "tsconfig.json")]
    for name in ("compositions", "assets"):
        if (project / name).is_dir():
            paths.extend(sorted((project / name).rglob("*")))
    digest = hashlib.sha256(job_path.read_bytes())
    if build_meta_path.is_file():
        digest.update(build_meta_path.read_bytes())
    for path in paths:
        if path.is_file():
            digest.update(str(path.relative_to(project)).encode())
            with path.open("rb") as stream:
                digest.update(hashlib.file_digest(stream, "sha256").digest())
    return digest.hexdigest()


def _probe(movie: Path) -> dict[str, Any]:
    return json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(movie)],
            text=True,
        )
    )


def _render_raea(shared: dict[str, Any], raea: str, project: Path, output: Path, manifest: Path, options: list[str]) -> None:
    gpu_guard = shared["gpu_guard"]
    command = [raea, "render", "compositions/Main.tsx", "-o", str(output), "--manifest", str(manifest), *options]
    log_path = output.with_suffix(".log")
    with gpu_guard.gpu_slot() as initial, log_path.open("w", encoding="utf-8") as log:
        with subprocess.Popen(command, cwd=project, stdout=log, stderr=subprocess.STDOUT) as process:
            with gpu_guard.watch_process_gpu(process, output.parent, initial) as gpu:
                try:
                    status = process.wait()
                finally:
                    if process.poll() is None:
                        process.terminate()
    if gpu["trip"]:
        raise RuntimeError(f"{gpu['trip']} See {output.parent / 'gpu-safety.json'}")
    if status:
        log_txt = log_path.read_text(encoding="utf-8", errors="replace")
        hook_failed = (
            "Could not find export 'spawn' in module 'raea:node/child_process'" in log_txt
            and "raea render: 0 errors" in log_txt
        )
        if not hook_failed:
            raise RuntimeError(f"Raea failed. See {log_path}\n{log_txt[-4000:]}")
    if not output.is_file() or not manifest.is_file():
        raise RuntimeError(f"Raea did not write both the MP4 and manifest. See {log_path}")


def _mux_aac(picture: Path, audio: Path, output: Path, duration: float) -> None:
    from master_audio import RATE, master

    aligned = output.parent / "aligned.wav"
    samples = round(duration * RATE)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(audio),
            "-af",
            f"aresample={RATE},apad,atrim=end_sample={samples}",
            "-c:a",
            "pcm_f32le",
            str(aligned),
        ],
        check=True,
    )
    encoded = master(aligned, None, output.parent, duration)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(picture),
            "-i",
            str(encoded),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(output),
        ],
        check=True,
    )


def _verify_master(movie: Path, width: int, height: int, fps: int, count: int) -> dict[str, Any]:
    from master_audio import levels, measure

    streams = _probe(movie)["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"), {})
    audio = next((s for s in streams if s["codec_type"] == "audio"), {})
    if (
        video.get("codec_name"),
        video.get("width"),
        video.get("height"),
        video.get("avg_frame_rate"),
        int(video.get("nb_frames", 0)),
    ) != ("h264", width, height, f"{fps}/1", count):
        raise ValueError("Encoded picture does not match approved dimensions, frame rate, or frame count.")
    if (audio.get("codec_name"), audio.get("sample_rate"), audio.get("channels")) != ("aac", "48000", 2):
        raise ValueError("Encoded audio must be 48 kHz stereo AAC.")
    frame_time = 1 / fps
    for stream in (video, audio):
        if abs(float(stream["start_time"])) > frame_time or abs(float(stream["duration"]) - count * frame_time) > frame_time:
            raise ValueError("Picture or audio timestamps diverged from locked frame clock.")
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(movie), "-f", "null", "-"], check=True)
    lufs, peak = levels(measure(movie))
    if not math.isfinite(lufs) or abs(lufs + 14) > 1 or peak > -1:
        raise ValueError(f"Encoded mix measures {lufs:.2f} LUFS and {peak:.2f} dBTP (expected -14 LUFS +/-1, <= -1 dBTP).")
    return {"frames": count, "lufs": lufs, "true_peak_dbtp": peak, "decoded": True}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path, help="Reverse Decision branching job JSON")
    parser.add_argument(
        "stage",
        choices=("dry-run", "comfy", "assets", "build", "preview", "master"),
    )
    parser.add_argument("--branch", help="Branch ID from story.branches to build/rebuild from the decision fork.")
    parser.add_argument(
        "--mode",
        choices=("full_rewind", "branch_rebuild"),
        help="Timeline mode (defaults to full_rewind when --branch is omitted, or branch_rebuild when --branch is passed if mode not forced).",
    )
    args = parser.parse_args()

    job_path = args.job.resolve()
    raw = read_json(job_path)
    base_work = _resolve_work_dir(job_path, raw)
    if not base_work.is_relative_to(ROOT / "renders"):
        parser.error("Set work_dir inside renderanything/renders.")

    aspect = str(raw.get("aspect", "9:16"))
    size = {"9:16": (1080, 1920), "16:9": (1920, 1080)}[aspect]
    fps = int(raw.get("fps", 30))
    if fps != 30:
        parser.error("Reverse Decision Raea production runs at 30 fps.")

    chosen_branch = resolve_branch_id(raw, args.branch)
    mode = args.mode or ("branch_rebuild" if args.branch else "full_rewind")
    branch_work = _branch_work_dir(base_work, mode, chosen_branch, raw)

    shared = _import_shared_pipeline()
    raea = shared["raea_run"]._find_raea_exe()

    if args.stage == "dry-run":
        compiled_beats, story_meta = compile_story_beats(raw, mode=mode, branch_id=chosen_branch, fps=fps)
        print(
            json.dumps(
                {
                    "job": raw.get("name", job_path.stem),
                    "aspect": aspect,
                    "resolution": list(size),
                    "fps": fps,
                    "mode": mode,
                    "branch_id": story_meta["branch_id"],
                    "available_branches": list((raw.get("story", {}).get("branches") or {}).keys()),
                    "base_work_dir": str(base_work),
                    "branch_work_dir": str(branch_work),
                    "compiled_beat_ids": [b["id"] for b in compiled_beats],
                    "comfy_assets": len(raw.get("comfy_assets", [])),
                    "assets": len(raw.get("assets", [])),
                    "raea_exe": raea,
                    "glb_kit_prep_exists": GLB_KIT_PREP.is_file(),
                },
                indent=2,
            )
        )
        return 0

    base_work.mkdir(parents=True, exist_ok=True)

    if args.stage == "comfy":
        manifest = stage_comfy(shared, job_path, raw, base_work)
        print(json.dumps({"comfy_assets": list(manifest.keys())}, indent=2))
        return 0

    comfy_manifest_path = base_work / "comfy_assets" / "manifest.json"
    comfy_manifest = read_json(comfy_manifest_path) if comfy_manifest_path.is_file() else {}

    if args.stage == "assets":
        manifest = stage_assets(shared, job_path, raw, base_work, comfy_manifest)
        print(json.dumps({"assets": [m["id"] for m in manifest]}, indent=2))
        return 0

    assets_manifest_path = base_work / "assets_manifest.json"
    assets_manifest = read_json(assets_manifest_path) if assets_manifest_path.is_file() else []

    if args.stage == "build":
        if raw.get("comfy_assets") and not comfy_manifest:
            parser.error("Run 'comfy' stage first so world backdrops/textures are generated.")
        if raw.get("assets") and not assets_manifest:
            parser.error("Run 'assets' stage first so GLB cast/props are packed and normalized.")
        timing, project_dir = stage_voice_and_scene(
            shared,
            job_path,
            raw,
            base_work,
            branch_work,
            mode=mode,
            branch_id=chosen_branch,
            comfy_manifest=comfy_manifest,
            assets_manifest=assets_manifest,
        )
        print(
            json.dumps(
                {
                    "branch_work_dir": str(branch_work),
                    "raea_project": str(project_dir),
                    "mode": mode,
                    "branch_id": chosen_branch,
                    "frames": timing["frame_count"],
                    "duration_sec": timing["duration"],
                },
                indent=2,
            )
        )
        return 0

    project_dir = branch_work / "raea_project"
    build_meta_path = branch_work / "branch_build_meta.json"
    if not (project_dir / "compositions" / "Main.tsx").is_file() or not build_meta_path.is_file():
        parser.error("Run 'build' stage for this mode/branch before 'preview' or 'master'.")

    build_meta = read_json(build_meta_path)
    timing = read_json(project_dir / "compositions" / "data" / "timing.json")
    count = int(timing["frame_count"])
    output_mp4 = Path(build_meta["output_mp4"])
    proof_inputs = branch_work / PROOF_INPUTS
    current_fp = _fingerprint(project_dir, job_path, build_meta_path)

    if args.stage == "preview":
        proof_inputs.unlink(missing_ok=True)
        for name in (MUTED, TIMED):
            with TemporaryDirectory(dir=branch_work) as folder:
                movie = Path(folder) / name
                props = ["--props", '{"reviewMuted":true}'] if name == MUTED else []
                try:
                    _render_raea(shared, raea, project_dir, movie, movie.with_suffix(".json"), ["--scale", "0.35", *props])
                    streams = _probe(movie)["streams"]
                    video = next(s for s in streams if s["codec_type"] == "video")
                    if (int(video["nb_frames"]), video["avg_frame_rate"]) != (count, f"{fps}/1"):
                        raise ValueError(f"{name} frame count/rate differs from locked timing.")
                    has_audio = any(s["codec_type"] == "audio" for s in streams)
                    if has_audio != (name == TIMED):
                        raise ValueError(f"Audio stream mismatch in {name}.")
                    movie.replace(branch_work / name)
                finally:
                    if movie.with_suffix(".log").is_file():
                        movie.with_suffix(".log").replace(branch_work / f"{movie.stem}.log")
                    safety = movie.parent / "gpu-safety.json"
                    if safety.is_file():
                        safety.replace(branch_work / f"{movie.stem}-gpu.json")
        if _fingerprint(project_dir, job_path, build_meta_path) != current_fp:
            raise ValueError("Inputs changed during preview render; re-run preview.")
        proof_inputs.write_text(current_fp + "\n", encoding="ascii")
        print(f"Previews ready: {branch_work / MUTED} and {branch_work / TIMED}")
        return 0

    # stage == "master"
    require_picture_review(branch_work)
    if not proof_inputs.is_file() or proof_inputs.read_text(encoding="ascii").strip() != current_fp:
        raise ValueError("Staged inputs changed since preview; render and review fresh previews.")

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=branch_work) as folder:
        run_dir = Path(folder)
        picture, manifest_json, candidate = (run_dir / n for n in ("picture.mp4", "render.json", "candidate.mp4"))
        try:
            _render_raea(shared, raea, project_dir, picture, manifest_json, ["--quality", "master"])
            _mux_aac(picture, project_dir / "assets" / "audio_master.wav", candidate, count / fps)
            report = _verify_master(candidate, size[0], size[1], fps, count)
            check_json = run_dir / "check.json"
            platform = ["--platform", "shorts"] if aspect == "9:16" else []
            check_res = subprocess.run(
                [raea, "check", str(candidate), "--manifest", str(manifest_json), "--shape", aspect, *platform, "-o", str(check_json)],
                cwd=project_dir,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            require_picture_review(branch_work)
            if _fingerprint(project_dir, job_path, build_meta_path) != current_fp:
                raise ValueError("Inputs changed during master render; re-verify previews.")
            candidate.replace(output_mp4)
            manifest_json.replace(branch_work / "render.json")
            if check_json.is_file():
                check_json.replace(branch_work / "check.json")
            report["raea_check_exit"] = check_res.returncode
            report["raea_check_stdout"] = check_res.stdout.strip()
            write_json(branch_work / "delivery-check.json", report)
        finally:
            for artifact in (picture.with_suffix(".log"), run_dir / "gpu-safety.json"):
                if artifact.is_file():
                    artifact.replace(branch_work / artifact.name)

    cover_frame = int(raw.get("cover_frame", min(count - 1, max(0, count // 2))))
    cover_png = output_mp4.with_name(f"{output_mp4.stem}-cover.png")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(output_mp4),
            "-vf",
            f"select=eq(n\\,{cover_frame})",
            "-vframes",
            "1",
            str(cover_png),
        ],
        check=True,
    )
    print(f"{output_mp4} | {count} frames | {report['lufs']:.2f} LUFS | {report['true_peak_dbtp']:.2f} dBTP | cover={cover_png.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
