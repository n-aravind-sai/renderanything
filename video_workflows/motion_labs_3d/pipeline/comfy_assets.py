"""ComfyUI asset generation (backdrops, textures, concepts, depth-restyle) with img2threejs intake."""

from __future__ import annotations

from contextlib import nullcontext
from dataclasses import asdict
import json
import re
from pathlib import Path
import subprocess
import sys
import time
from typing import Any
import urllib.parse
import urllib.request
import uuid

from .comfy_bridge import (
    DEFAULT_COMFY_URL,
    _http_json,
    free_vram,
    managed_comfy_server,
    upload_image,
)
from .config import JobSpec, ToolchainPaths
from .gpu_guard import SAMPLE_SECONDS, STOP_MEMORY_MIB, STOP_TEMP_C, gpu_slot, sample_gpu

IMG2THREEJS_INTAKE = Path(__file__).resolve().parents[1] / "third_party" / "img2threejs" / "forge" / "stage1_intake"
PROBE_SCRIPT = IMG2THREEJS_INTAKE / "probe_image.py"
DELIGHT_SCRIPT = IMG2THREEJS_INTAKE / "delight_albedo.py"


def _default_dims(kind: str, job: JobSpec) -> tuple[int, int, int, int]:
    if kind == "texture":
        return 512, 512, 1024, 1024
    if kind == "concept":
        return 512, 512, 1024, 1024
    return job.comfy_width, job.comfy_height, job.width, job.height


def build_comfy_asset_workflow(spec: dict[str, Any], job: JobSpec) -> tuple[dict[str, Any], str]:
    """Build a ComfyUI API graph for txt2img or depth_restyle; returns (graph, output_node_id)."""
    kind = str(spec.get("kind", "backdrop")).lower()
    mode = str(spec.get("mode", "depth_restyle" if kind == "depth_restyle" else "txt2img")).lower()

    comfy_defaults = job.comfy
    ckpt_name = str(spec.get("checkpoint", comfy_defaults.get("checkpoint", "Realistic_Vision_V5.1_fp16-no-ema.safetensors")))
    vae_name = str(spec.get("vae", comfy_defaults.get("vae", "vae-ft-mse-840000-ema-pruned.safetensors")))
    upscaler_name = str(spec.get("upscaler", comfy_defaults.get("upscaler", "4x-UltraSharp.pth")))

    prompt = str(spec.get("prompt", comfy_defaults.get("prompt", "clean stylized scene backdrop, soft daylight")))
    negative_prompt = str(
        spec.get(
            "negative_prompt",
            comfy_defaults.get("negative_prompt", "text, watermark, signature, blurry, low quality, artifacts"),
        )
    )

    gen_w, gen_h, out_w, out_h = _default_dims(kind, job)
    gen_w = int(spec.get("gen_width", gen_w))
    gen_h = int(spec.get("gen_height", gen_h))
    out_w = int(spec.get("width", out_w))
    out_h = int(spec.get("height", out_h))
    upscale = bool(spec.get("upscale", True))

    seed = int(spec.get("seed", comfy_defaults.get("seed", 42071)))
    steps = int(spec.get("steps", comfy_defaults.get("steps", 22)))
    cfg = float(spec.get("cfg", comfy_defaults.get("cfg", 6.5)))
    sampler_name = str(spec.get("sampler_name", comfy_defaults.get("sampler_name", "dpmpp_2m")))
    scheduler = str(spec.get("scheduler", comfy_defaults.get("scheduler", "karras")))

    graph: dict[str, Any] = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": ckpt_name}},
        "2": {"class_type": "VAELoader", "inputs": {"vae_name": vae_name}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["1", 1]}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": negative_prompt, "clip": ["1", 1]}},
    }

    pos_ref: list[Any] = ["3", 0]
    neg_ref: list[Any] = ["4", 0]
    denoise = float(spec.get("denoise", 1.0))

    if mode == "depth_restyle":
        controlnet_name = str(
            spec.get("controlnet", comfy_defaults.get("controlnet", "control_v11f1p_sd15_depth_fp16.safetensors"))
        )
        cn_strength = float(spec.get("controlnet_strength", comfy_defaults.get("controlnet_strength", 0.85)))
        cn_end = float(spec.get("controlnet_end", comfy_defaults.get("controlnet_end", 0.95)))
        denoise = float(spec.get("denoise", comfy_defaults.get("denoise", 0.65)))

        graph["5"] = {"class_type": "ControlNetLoader", "inputs": {"control_net_name": controlnet_name}}
        graph["6"] = {"class_type": "LoadImage", "inputs": {"image": "depth_guide.png"}}
        graph["7"] = {
            "class_type": "ImageScale",
            "inputs": {"image": ["6", 0], "upscale_method": "lanczos", "width": gen_w, "height": gen_h, "crop": "disabled"},
        }
        graph["8"] = {
            "class_type": "ControlNetApplyAdvanced",
            "inputs": {
                "positive": pos_ref,
                "negative": neg_ref,
                "control_net": ["5", 0],
                "image": ["7", 0],
                "strength": cn_strength,
                "start_percent": 0.0,
                "end_percent": cn_end,
            },
        }
        pos_ref = ["8", 0]
        neg_ref = ["8", 1]

        if spec.get("base_image"):
            graph["9"] = {"class_type": "LoadImage", "inputs": {"image": "base_guide.png"}}
            graph["10"] = {
                "class_type": "ImageScale",
                "inputs": {"image": ["9", 0], "upscale_method": "lanczos", "width": gen_w, "height": gen_h, "crop": "disabled"},
            }
            graph["11"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["10", 0], "vae": ["2", 0]}}
            latent_ref = ["11", 0]
        else:
            graph["11"] = {"class_type": "EmptyLatentImage", "inputs": {"width": gen_w, "height": gen_h, "batch_size": 1}}
            latent_ref = ["11", 0]
            denoise = 1.0
    else:
        graph["11"] = {"class_type": "EmptyLatentImage", "inputs": {"width": gen_w, "height": gen_h, "batch_size": 1}}
        latent_ref = ["11", 0]

    graph["12"] = {
        "class_type": "KSampler",
        "inputs": {
            "model": ["1", 0],
            "positive": pos_ref,
            "negative": neg_ref,
            "latent_image": latent_ref,
            "seed": seed,
            "steps": steps,
            "cfg": cfg,
            "sampler_name": sampler_name,
            "scheduler": scheduler,
            "denoise": denoise,
        },
    }
    graph["13"] = {"class_type": "VAEDecode", "inputs": {"samples": ["12", 0], "vae": ["2", 0]}}

    image_ref: list[Any] = ["13", 0]
    if upscale:
        graph["14"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": upscaler_name}}
        graph["15"] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["14", 0], "image": image_ref}}
        image_ref = ["15", 0]

    graph["16"] = {
        "class_type": "ImageScale",
        "inputs": {"image": image_ref, "upscale_method": "lanczos", "width": out_w, "height": out_h, "crop": "disabled"},
    }
    prefix = f"{job.name}_{spec['id']}"
    graph["17"] = {"class_type": "SaveImage", "inputs": {"images": ["16", 0], "filename_prefix": prefix}}
    return graph, "17"


def _run_probe_and_delight(
    raw_png: Path,
    asset_id: str,
    spec: dict[str, Any],
    out_dir: Path,
) -> tuple[Path, Path | None, Path | None]:
    probe_path = out_dir / f"{asset_id}.probe.json"
    if PROBE_SCRIPT.is_file():
        subprocess.run(
            [sys.executable, str(PROBE_SCRIPT), str(raw_png), "--out", str(probe_path)],
            check=True,
            capture_output=True,
            text=True,
        )
    else:
        probe_path = None

    final_path = raw_png
    delight_report: Path | None = None
    should_delight = bool(spec.get("delight", spec.get("kind") == "texture"))
    if should_delight and DELIGHT_SCRIPT.is_file():
        delit_png = out_dir / f"{asset_id}_delit.png"
        delight_report = out_dir / f"{asset_id}.delight.json"
        strength = float(spec.get("delight_strength", 0.6))
        subprocess.run(
            [
                sys.executable,
                str(DELIGHT_SCRIPT),
                str(raw_png),
                "--out",
                str(delit_png),
                "--report",
                str(delight_report),
                "--strength",
                str(strength),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        final_path = delit_png

    return final_path, probe_path, delight_report


def generate_comfy_assets(job: JobSpec, tools: ToolchainPaths, job_dir: Path) -> dict[str, dict[str, Any]]:
    """Generate ComfyUI backdrop/texture/concept assets under GPU guard, then probe and optionally delight."""
    specs = list(job.raw.get("comfy_assets", []))
    out_dir = job.work_dir / "comfy_assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"

    if not specs:
        manifest_path.write_text(json.dumps({}, indent=2), encoding="utf-8")
        return {}

    base_url = str(job.comfy.get("url", DEFAULT_COMFY_URL))
    timeout_s = float(job.comfy.get("timeout_seconds", 300.0))
    results: dict[str, dict[str, Any]] = {}

    ids = set()
    for i, spec in enumerate(specs):
        asset_id = str(spec.get("id") or f"comfy_{i}")
        if not re.fullmatch(r"[\w. -]+", asset_id) or asset_id.endswith((".", " ")) or asset_id.casefold() in ids:
            raise ValueError(f"Invalid or duplicate ComfyUI asset ID: {asset_id!r}")
        ids.add(asset_id.casefold())

    generate = any(not spec.get("input_path") for spec in specs)
    server = managed_comfy_server(tools, base_url=base_url, log_dir=job.work_dir) if generate else nullcontext()
    with server:
        with (gpu_slot() if generate else nullcontext()) as initial:
            status: dict[str, Any] = {
                "initial": asdict(initial) if initial else None,
                "samples": 1 if initial else 0,
                "peak_used_mib": initial.used_mib if initial else 0,
                "peak_temperature_c": initial.temperature_c if initial else 0,
                "trip": None,
            }
            try:
                for idx, raw_spec in enumerate(specs):
                    spec = dict(raw_spec)
                    asset_id = str(spec.get("id") or f"comfy_{idx}")
                    spec["id"] = asset_id
                    raw_png = out_dir / f"{asset_id}.png"

                    if spec.get("input_path"):
                        src = Path(spec["input_path"])
                        if not src.is_absolute():
                            src = (job_dir / src).resolve()
                        if src.resolve() != raw_png.resolve():
                            raw_png.write_bytes(src.read_bytes())
                    else:
                        workflow, out_node = build_comfy_asset_workflow(spec, job)
                        if spec.get("depth_image"):
                            dp = Path(spec["depth_image"])
                            if not dp.is_absolute():
                                dp = (job_dir / dp).resolve()
                            up = upload_image(base_url, dp)
                            workflow["6"]["inputs"]["image"] = up["name"]
                        if spec.get("base_image"):
                            bp = Path(spec["base_image"])
                            if not bp.is_absolute():
                                bp = (job_dir / bp).resolve()
                            up_b = upload_image(base_url, bp)
                            workflow["9"]["inputs"]["image"] = up_b["name"]

                        client_id = uuid.uuid4().hex
                        queued = _http_json(f"{base_url}/prompt", {"prompt": workflow, "client_id": client_id})
                        prompt_id = queued["prompt_id"]
                        deadline = time.perf_counter() + timeout_s
                        entry: dict[str, Any] | None = None

                        while time.perf_counter() < deadline:
                            sample = sample_gpu()
                            if sample is None:
                                status["trip"] = "NVIDIA telemetry was lost during ComfyUI generation."
                            else:
                                status["samples"] += 1
                                status["peak_used_mib"] = max(status["peak_used_mib"], sample.used_mib)
                                status["peak_temperature_c"] = max(status["peak_temperature_c"], sample.temperature_c)
                                if sample.used_mib >= STOP_MEMORY_MIB or sample.temperature_c >= STOP_TEMP_C:
                                    status["trip"] = f"GPU limit reached ({sample.used_mib} MiB, {sample.temperature_c} °C)"
                            if status["trip"]:
                                try:
                                    _http_json(f"{base_url}/interrupt", {}, timeout=5)
                                except OSError:
                                    pass
                                raise RuntimeError(status["trip"])

                            history = _http_json(f"{base_url}/history/{prompt_id}", timeout=10)
                            if prompt_id in history:
                                entry = history[prompt_id]
                                break
                            time.sleep(SAMPLE_SECONDS)

                        if entry is None:
                            raise TimeoutError(f"ComfyUI asset {asset_id!r} timed out after {timeout_s}s")
                        status_info = entry.get("status", {})
                        if status_info.get("status_str") == "error":
                            raise RuntimeError(f"ComfyUI asset {asset_id!r} failed: {status_info}")

                        images = entry.get("outputs", {}).get(out_node, {}).get("images", [])
                        if not images:
                            raise RuntimeError(f"ComfyUI node {out_node} returned no image for {asset_id!r}")
                        img_info = images[0]
                        qs = urllib.parse.urlencode(
                            {
                                "filename": img_info["filename"],
                                "subfolder": img_info.get("subfolder", ""),
                                "type": img_info.get("type", "output"),
                            }
                        )
                        with urllib.request.urlopen(f"{base_url}/view?{qs}", timeout=30) as resp:
                            raw_png.write_bytes(resp.read())

                    final_png, probe_path, delight_path = _run_probe_and_delight(raw_png, asset_id, spec, out_dir)
                    results[asset_id] = {
                        "id": asset_id,
                        "kind": str(spec.get("kind", "backdrop")),
                        "raw_path": raw_png.relative_to(job.work_dir).as_posix(),
                        "path": final_png.relative_to(job.work_dir).as_posix(),
                        "probe_path": probe_path.relative_to(job.work_dir).as_posix() if probe_path else None,
                        "delight_report_path": delight_path.relative_to(job.work_dir).as_posix() if delight_path else None,
                    }
            finally:
                if generate:
                    free_vram(base_url)
                (job.work_dir / "comfy-assets-safety.json").write_text(json.dumps(status, indent=2), encoding="utf-8")

    manifest_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results
