"""Prepare a job for three_pipeline.py. This module has no render or approval stage."""

import argparse
import json
from pathlib import Path

from .config import JobSpec, WORKSPACE_ROOT, discover_toolchain, find_raea as _find_raea_exe


def _manifest(job, name, specs, default):
    file = job.work_dir / name
    if not file.is_file():
        if specs:
            raise FileNotFoundError(f"Missing {file}. Prepare assets first or recover the saved episode.")
        return default
    return json.loads(file.read_text(encoding="utf-8-sig"))


def _resolve(job, item, field):
    path = (job.work_dir / item[field]).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Missing {field} in asset manifest: {path}. Rebuild or recover the assets.")
    item[field] = str(path)


def load_comfy_manifest(job):
    specs = job.raw.get("comfy_assets", [])
    images = _manifest(job, "comfy_assets/manifest.json", specs, {})
    required = {spec.get("id") or f"comfy_{i}" for i, spec in enumerate(specs)}
    for section, key in (("backdrop", "comfy_id"), ("terrain", "comfy_texture_id")):
        if cid := job.scene.get(section, {}).get(key):
            required.add(cid)
    missing = required.difference(images)
    if missing:
        raise ValueError(f"Missing plates in comfy_assets/manifest.json: {sorted(missing)}")
    for image in images.values():
        _resolve(job, image, "path")
    return images


def load_assets_manifest(job):
    specs = job.raw.get("assets", [])
    assets = _manifest(job, "assets_manifest.json", specs, [])
    missing = {spec.get("id") or f"asset_{i}" for i, spec in enumerate(specs)} - {a["id"] for a in assets}
    if missing:
        raise ValueError(f"Missing models in assets_manifest.json: {sorted(missing)}")
    for item in assets:
        if item["kind"] == "ts_module":
            _resolve(job, item, "ts_module")
        else:
            _resolve(job, item, "glb_path")
            _resolve(job, item, "sidecar_path")
    return assets


def prepare(job, stage):
    if not job.raw.get("work_dir") or WORKSPACE_ROOT / "renders" not in job.work_dir.parents:
        raise ValueError("Set work_dir to a dedicated episode folder inside renders.")
    job.work_dir.mkdir(parents=True, exist_ok=True)
    if stage == "voice":
        from .audio_captions import align_captions, generate_voiceover, mix_and_master_audio

        tools = discover_toolchain()
        timing = generate_voiceover(job, tools)
        if any(str(beat.get("narration", "")).strip() for beat in job.beats):
            align_captions(job, tools, timing)
        else:
            (job.work_dir / "words.json").write_text("[]", encoding="utf-8")
            (job.work_dir / "captions.srt").write_text("", encoding="utf-8")
        mix_and_master_audio(job, tools, timing)
    elif stage == "comfy":
        from .comfy_assets import generate_comfy_assets

        generate_comfy_assets(job, discover_toolchain(), job.job_dir)
    elif stage == "assets":
        from .asset_prep import prepare_assets

        prepare_assets(job, job.job_dir, load_comfy_manifest(job))
    elif stage == "scene":
        from .raea_scene_gen import build_raea_project

        timing = json.loads((job.work_dir / "timing.json").read_text(encoding="utf-8-sig"))
        build_raea_project(job, job.job_dir, timing, load_comfy_manifest(job), load_assets_manifest(job))
    else:
        raise ValueError(f"Unknown preparation stage: {stage}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    parser.add_argument("--stage", required=True, choices=("voice", "comfy", "assets", "scene"))
    args = parser.parse_args()
    prepare(JobSpec.from_file(args.job), args.stage)
