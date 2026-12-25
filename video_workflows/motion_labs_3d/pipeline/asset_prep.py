"""Stage episode-owned TypeScript modules and prepare local GLBs for Three.js."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any

from .config import JobSpec


GLTF_PREP_SCRIPT = Path(__file__).with_name("gltf_prep.mjs").resolve()


def run_gltf_prep(
    input_glb: Path,
    output_glb: Path,
    meta_out: Path,
    spec: dict[str, Any],
    albedo_path: Path | None = None,
) -> dict[str, Any]:
    """Run the project-local glTF transformer. Metadata paths are relative to work_dir."""
    cmd = [
        "node", str(GLTF_PREP_SCRIPT),
        "--input", str(input_glb.resolve()),
        "--output", str(output_glb.resolve()),
        "--meta-out", str(meta_out.resolve()),
        "--pivot", str(spec.get("pivot", "below")),
        "--max-tex", str(int(spec.get("max_tex", 1024))),
    ]
    for field, flag in (
        ("height_m", "--height"), ("simplify", "--simplify"),
        ("simplify_error", "--error"), ("roughness", "--roughness"),
        ("metalness", "--metalness"),
    ):
        if spec.get(field) is not None:
            cmd.extend([flag, str(float(spec[field]))])
    if albedo_path is not None:
        cmd.extend(["--albedo", str(albedo_path.resolve())])
    if spec.get("keep_parts"):
        cmd.append("--no-join")
    if spec.get("strip_animations"):
        cmd.append("--strip-anim")

    try:
        subprocess.run(cmd, cwd=output_glb.parent.parent, check=True, stdout=subprocess.DEVNULL)
    except FileNotFoundError as exc:
        raise FileNotFoundError("Local GLB preparation requires Node.js on PATH.") from exc
    return json.loads(meta_out.read_text(encoding="utf-8"))


def _copy_input(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"Missing episode asset: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.resolve() != destination.resolve():
        shutil.copy2(source, destination)


def prepare_assets(
    job: JobSpec,
    job_dir: Path,
    comfy_manifest: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Resolve inputs beside job.json and keep all staged paths relative to work_dir."""
    work = job.work_dir
    work.mkdir(parents=True, exist_ok=True)
    prepped = work / "prepped_assets"
    manifest = []
    ids = set()
    for index, spec in enumerate(job.raw.get("assets", [])):
        asset_id = str(spec.get("id") or f"asset_{index}")
        if not re.fullmatch(r"[\w. -]+", asset_id) or asset_id.endswith((".", " ")):
            raise ValueError(f"Invalid asset ID for an episode filename: {asset_id!r}")
        if asset_id.casefold() in ids:
            raise ValueError(f"Duplicate asset ID: {asset_id!r}")
        ids.add(asset_id.casefold())
        item = {
            "id": asset_id,
            "position": spec.get("position", [0, 0, 0]),
            "rotation": spec.get("rotation", [0, 0, 0]),
            "scale": spec.get("scale", 1.0),
            "ground_snap": bool(spec.get("ground_snap", False)),
            "animate": spec.get("animate", {}),
        }
        if spec.get("ts_module"):
            module = prepped / f"{asset_id}.ts"
            _copy_input(job_dir / spec["ts_module"], module)
            manifest.append({
                **item, "kind": "ts_module",
                "ts_module": module.relative_to(work).as_posix(),
                "export_name": str(spec.get("export_name", "createModel")),
            })
            continue
        if not spec.get("glb_path"):
            raise ValueError(f"Asset {asset_id!r} needs a local 'glb_path' or 'ts_module'.")

        albedo = None
        texture = spec.get("bind_comfy_texture")
        if texture:
            if texture not in comfy_manifest:
                raise KeyError(f"Asset {asset_id!r} references missing ComfyUI texture {texture!r}.")
            albedo = work / comfy_manifest[texture]["path"]
            if not albedo.is_file():
                raise FileNotFoundError(f"Missing ComfyUI texture for asset {asset_id!r}: {albedo}")

        source = job_dir / spec["glb_path"]
        raw = work / "raw_assets" / f"{asset_id}.glb"
        output = prepped / f"{asset_id}.glb"
        if source.resolve() == output.resolve():
            raise ValueError(f"Keep the original GLB outside its preparation output: {source}")
        _copy_input(source, raw)
        prepped.mkdir(exist_ok=True)
        report = run_gltf_prep(raw, output, prepped / f"{asset_id}.prep.json", spec, albedo)
        stats = {"triangles": report["after"]["triangles"], "dims": report["after"]["dims"]}
        sidecar = {
            "source": raw.relative_to(work).as_posix(),
            "source_name": source.name,
            "license": str(spec.get("license", "local")),
            "credit": str(spec.get("credit", "")),
            "prep": {**stats, "bytes": report["outputBytes"]},
        }
        sidecar_path = prepped / f"{asset_id}.glb.json"
        sidecar_path.write_text(json.dumps(sidecar, indent=2) + "\n", encoding="utf-8")
        manifest.append({
            **item, **stats, "kind": "glb",
            "glb_path": output.relative_to(work).as_posix(),
            "sidecar_path": sidecar_path.relative_to(work).as_posix(),
            "rel_asset_path": f"models/{asset_id}.glb",
            "role": str(spec.get("role", "prop")),
            "is_terrain": bool(spec.get("is_terrain", False)),
        })

    (work / "assets_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
