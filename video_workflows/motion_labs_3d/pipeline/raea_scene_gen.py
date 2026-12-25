"""Stage authored Motion LAB compositions with the locked frame clock, sound and assets."""

import json
from pathlib import Path
import shutil
import subprocess
from typing import Any

from .config import JobSpec, find_raea


def _ensure_raea_packages(project_dir: Path, packages: list[str]) -> None:
    package = project_dir / "package.json"
    deps = json.loads(package.read_text(encoding="utf-8-sig")).get("dependencies", {}) if package.is_file() else {}
    # Split on the final @ so scoped names such as @react-three/fiber retain their scope.
    locked = (project_dir / "raea.lock").is_file() and all(
        spec.rpartition("@")[0] and deps.get(spec.rpartition("@")[0]) == spec.rpartition("@")[2]
        for spec in packages
    )
    if locked and all((project_dir / "node_modules" / name / "package.json").is_file() for name in deps):
        return
    command = ["install"] if locked else ["add", *packages]
    subprocess.run([find_raea(), *command], cwd=project_dir, check=True)


def build_raea_project(
    job: JobSpec,
    job_dir: Path,
    timing: dict[str, Any],
    comfy_manifest: dict[str, dict[str, Any]],
    assets_manifest: list[dict[str, Any]],
) -> Path:
    """Scaffold/update work_dir/raea_project with Three.js + three-mesh-bvh + prepped assets."""
    raea_cfg = dict(job.raw.get("raea", {}))
    project_dir = job.work_dir / "raea_project"
    custom_tsx = raea_cfg.get("custom_tsx")
    if not custom_tsx or not (job_dir / custom_tsx).is_file():
        raise FileNotFoundError(f"Set raea.custom_tsx to an authored composition next to {job_dir / 'job.json'}")
    if (job_dir / custom_tsx).resolve().is_relative_to(project_dir.resolve()):
        raise ValueError("Keep the authored composition outside raea_project.")

    assets_dir = project_dir / "assets"
    models_dir = assets_dir / "models"
    comfy_dir = assets_dir / "comfy"
    comps_dir = project_dir / "compositions"
    data_dir = comps_dir / "data"
    components_dir = project_dir / "components"
    for d in (project_dir / ".raea", models_dir, comfy_dir, data_dir, components_dir, project_dir / "out"):
        d.mkdir(parents=True, exist_ok=True)
    (project_dir / ".raea" / "project").write_text("", encoding="utf-8")

    # Minimal brief and TypeScript settings
    title = str(raea_cfg.get("title") or job.name)
    brief_text = (
        'import { brief } from "raea/brief";\n\n'
        "export default brief({\n"
        f"  title: {json.dumps(title)},\n"
        '  for: "ComfyUI + Three.js + raea video pipeline",\n'
        '  mode: ["explain"],\n'
        "});\n"
    )
    (project_dir / "brief.ts").write_text(brief_text, encoding="utf-8")
    (project_dir / "tsconfig.json").write_text(
        json.dumps(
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
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    # Copy mastered audio + words + timing
    has_master = False
    master_wav = job.work_dir / "audio_master.wav"
    if master_wav.is_file():
        shutil.copy2(master_wav, assets_dir / "audio_master.wav")
        has_master = True

    words_file = job.work_dir / "words.json"
    words_data = json.loads(words_file.read_text(encoding="utf-8")) if words_file.is_file() else []
    (data_dir / "words.json").write_text(json.dumps(words_data, indent=2), encoding="utf-8")
    (data_dir / "timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")

    # Copy ComfyUI images into assets/comfy/
    comfy_rel_map: dict[str, str] = {}
    for cid, cinfo in comfy_manifest.items():
        src_img = Path(cinfo["path"])
        if src_img.is_file():
            dst_img = comfy_dir / src_img.name
            shutil.copy2(src_img, dst_img)
            comfy_rel_map[cid] = f"comfy/{src_img.name}"

    # Stage 3D GLBs and img2threejs TS modules
    manifest_assets: list[dict[str, Any]] = []

    for item in assets_manifest:
        if item["kind"] == "ts_module":
            src_ts = Path(item["ts_module"])
            dst_ts = components_dir / f"{item['id']}.ts"
            shutil.copy2(src_ts, dst_ts)
            manifest_assets.append(
                {
                    "id": item["id"],
                    "kind": "ts_module",
                    "position": item["position"],
                    "rotation": item["rotation"],
                    "scale": item["scale"],
                    "groundSnap": item["ground_snap"],
                    "isTerrain": False,
                    "animate": item["animate"],
                }
            )
        else:
            src_glb = Path(item["glb_path"])
            dst_glb = models_dir / src_glb.name
            shutil.copy2(src_glb, dst_glb)
            sidecar = Path(item["sidecar_path"])
            if sidecar.is_file():
                shutil.copy2(sidecar, models_dir / sidecar.name)
            manifest_assets.append(
                {
                    "id": item["id"],
                    "kind": "glb",
                    "relPath": f"models/{src_glb.name}",
                    "position": item["position"],
                    "rotation": item["rotation"],
                    "scale": item["scale"],
                    "groundSnap": item["ground_snap"],
                    "isTerrain": item["is_terrain"],
                    "animate": item["animate"],
                }
            )

    scene_cfg = dict(job.scene)
    backdrop_cfg = dict(scene_cfg.get("backdrop", {}))
    backdrop_id = backdrop_cfg.get("comfy_id") or next(
        (cid for cid, info in comfy_manifest.items() if info.get("kind") in ("backdrop", "depth_restyle")),
        None,
    )
    backdrop_manifest = None
    if backdrop_id:
        backdrop_manifest = {
            "relPath": comfy_rel_map[backdrop_id],
            "mode": str(backdrop_cfg.get("mode", "cyclorama")),
            "radius": float(backdrop_cfg.get("radius", 22.0)),
            "height": float(backdrop_cfg.get("height", 14.0)),
        }

    terrain_cfg = dict(scene_cfg.get("terrain", {}))
    ground_tex_id = terrain_cfg.get("comfy_texture_id") or next(
        (cid for cid, info in comfy_manifest.items() if info.get("kind") == "texture"),
        None,
    )
    ground_tex_manifest = (
        {"relPath": comfy_rel_map[ground_tex_id]}
        if ground_tex_id
        else None
    )

    scene_manifest = {
        "compositionId": job.name.replace("_", "-"),
        "width": job.width,
        "height": job.height,
        "audio": {"hasMasterWav": has_master},
        "captions": {
            "enabled": job.burn_captions,
            "wordsPerCue": int(job.raw.get("captions", {}).get("words_per_cue", 4)),
        },
        "scene": {
            "background": scene_cfg.get("background", "#dce6f2"),
            "fog": scene_cfg.get("fog"),
        },
        "lighting": scene_cfg.get("lighting", {}),
        "backdrop": backdrop_manifest,
        "groundTexture": ground_tex_manifest,
        "terrain": terrain_cfg,
        "cameraKeyframes": scene_cfg.get(
            "camera_keyframes",
            [
                {"frame": 0, "pos": [0.0, 2.2, 6.2], "target": [0.0, 0.9, 0.0], "fov": 42},
                {"frame": max(1, timing["frame_count"] - 1), "pos": [1.8, 2.5, 5.2], "target": [0.0, 0.9, 0.0], "fov": 40},
            ],
        ),
        "assets": manifest_assets,
    }
    (data_dir / "scene_manifest.json").write_text(json.dumps(scene_manifest, indent=2), encoding="utf-8")

    # Install Three.js + R3F peer (needed by raea/r3f barrel) + three-mesh-bvh via raea add
    packages = list(raea_cfg.get("packages", ["three@0.185.0", "@react-three/fiber@9.8.2", "three-mesh-bvh@0.10.0"]))
    _ensure_raea_packages(project_dir, packages)

    custom_path = (job_dir / custom_tsx).resolve()
    shutil.copyfile(custom_path, comps_dir / "Main.tsx")
    return project_dir
