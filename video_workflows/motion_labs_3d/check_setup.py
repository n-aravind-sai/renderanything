"""Check local Motion LAB prerequisites without installing, downloading or rendering."""

import argparse
from importlib.util import find_spec
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from workstation import BUNDLED, ROOT, configure_environment


def _whisper_cached(name):
    # faster-whisper accepts a local directory or a model in the Hugging Face cache.
    def complete(folder):
        return all((folder / leaf).is_file() for leaf in ("model.bin", "config.json", "tokenizer.json"))

    if complete(Path(name)):
        return True
    home = Path(os.getenv("HF_HOME", Path.home() / ".cache/huggingface"))
    hub = Path(os.getenv("HF_HUB_CACHE", home / "hub"))
    repo = name if "/" in name else f"Systran/faster-whisper-{name}"
    cached = hub / ("models--" + repo.replace("/", "--"))
    ref = cached / "refs/main"
    return ref.is_file() and complete(cached / "snapshots" / ref.read_text().strip())


def _models(job):
    """Read loader filenames from the same graph that will be sent to ComfyUI."""
    from pipeline.comfy_assets import build_comfy_asset_workflow

    loaders = {
        "CheckpointLoaderSimple": ("checkpoints", "ckpt_name"),
        "VAELoader": ("vae", "vae_name"),
        "ControlNetLoader": ("controlnet", "control_net_name"),
        "UpscaleModelLoader": ("upscale_models", "model_name"),
    }
    files = set()
    for i, spec in enumerate(job.raw.get("comfy_assets", [])):
        if spec.get("input_path"):
            continue
        graph, _ = build_comfy_asset_workflow({"id": f"comfy_{i}", **spec}, job)
        for node in graph.values():
            if node["class_type"] in loaders:
                folder, key = loaders[node["class_type"]]
                files.add(Path(folder) / node["inputs"][key])
    return files


def _kit_files(kit, identifiers):
    catalog = kit / "sounds.json"
    if not catalog.is_file():
        return [f"Missing {catalog}. Initialize the sfx-kit submodule or set SFX_KIT_DIR."]
    sounds = {entry["id"]: entry["file"] for entry in json.loads(catalog.read_bytes())["sounds"]}
    return [f"Missing SFX Kit cue {cue} under {kit}" for cue in sorted(identifiers)
            if cue not in sounds or not (kit / sounds[cue]).is_file()]


def _node_check():
    if not shutil.which("node"):
        return "Install Node on PATH for GLB preparation."
    command = ["node", str(BUNDLED / "pipeline/gltf_prep.mjs"), "--check"]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        if result.returncode:
            return "GLB dependencies failed. Run npm ci --prefix video_workflows/motion_labs_3d/pipeline"
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"Could not check Node GLB dependencies: {exc}"
    return None


def check_setup(job_path=None, *, revision=False):
    """Return 0 on success, 1 for unmet dependencies or 2 for invalid input."""
    try:
        pipeline = configure_environment()
        if pipeline != BUNDLED:
            print(f"External pipeline override: {pipeline}")
            print("Unset MOTION_LAB_PIPELINE_ROOT for the bundled setup check. Use the external runner's dry-run otherwise.")
            return 2
        from pipeline.config import JobSpec, discover_toolchain, find_raea, whisper_model
        from pipeline.gpu_guard import sample_gpu
        from pipeline.raea_run import load_comfy_manifest, load_assets_manifest
        from three_pipeline import TIMING_FILES, _glsl_config, read_json, validate_timing

        if revision and not job_path:
            raise ValueError("--revision needs the job.json of a restored or staged episode.")
        job = JobSpec.from_file(job_path) if job_path else None
        tools = discover_toolchain()
        print(f"Motion LAB pipeline: {pipeline / 'pipeline'}")
        print(f"Python {sys.version.split()[0]} at {sys.executable}")
        if job:
            print(f"Job: {job_path}   Work folder: {job.work_dir}")
            if not job.raw.get("work_dir") or ROOT / "renders" not in job.work_dir.parents:
                raise ValueError("Use a dedicated work_dir inside this checkout's renders folder.")
        issues = []
        warnings = []

        def require_file(path, hint=""):
            if not path.is_file():
                issues.append(f"Missing {path}. {hint}".strip())

        if sys.version_info < (3, 12):
            issues.append("The pinned production dependencies require Python 3.12 or newer. Tested with 3.14.")
        delivery = os.getenv("MOTION_LAB_DELIVERY_DIR")
        if delivery:
            ledger = Path(delivery).expanduser() / "YouTube Publishing.md"
            if not ledger.is_file():
                warnings.append(f"Check the handoff folder before delivery. No live ledger at {ledger}.")
            else:
                print(f"Handoff ledger: {ledger.resolve()}")
        try:
            print(f"Raea: {find_raea()}")
        except FileNotFoundError as exc:
            issues.append(str(exc))
        for tool in ("ffmpeg", "ffprobe", "nvidia-smi"):
            binary = shutil.which(tool)
            if not binary:
                issues.append(f"Missing {tool} on PATH.")
            else:
                print(f"{tool}: {binary}")
        if shutil.which("nvidia-smi"):
            gpu = sample_gpu()
            if gpu is None:
                issues.append("Cannot read NVIDIA memory and temperature. Check nvidia-smi and the driver.")
            else:
                print(f"GPU: {gpu.name}, {gpu.used_mib}/{gpu.total_mib} MiB, {gpu.temperature_c} C")

        packages = ["numpy", "PIL"]
        if not job or _glsl_config(job.raw):
            packages.append("moderngl")
            lib = BUNDLED / "third_party/glsl-studies/sculpt/lib"
            for file in ("00_common.glsl", "08_panels.glsl"):
                require_file(lib / file)
        if revision:
            print("Checking saved inputs for scene preparation. Voice and ComfyUI generation are skipped.")
            for name in TIMING_FILES:
                require_file(job.work_dir / name)
            custom = job.raw.get("raea", {}).get("custom_tsx")
            if not custom:
                issues.append("Set raea.custom_tsx to the saved composition.")
            else:
                require_file(job.job_dir / custom)
            clock = job.work_dir / "timing.json"
            if clock.is_file():
                validate_timing(job, read_json(clock))
            for load in (load_comfy_manifest, load_assets_manifest):
                try:
                    load(job)
                except (OSError, ValueError, KeyError) as exc:
                    issues.append(str(exc))
        else:
            voice = job.voice if job else {}
            packages.append("faster_whisper")
            if voice.get("engine", "kokoro").lower() == "kokoro":
                packages.extend(["kokoro_onnx", "onnxruntime"])
                print(f"Kokoro: {tools.kokoro_dir}")
                for name in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin"):
                    require_file(tools.kokoro_dir / name, "Set KOKORO_DIR to the model folder.")
                require_file(ROOT / "assets/voices/motionlab_bru.npy")
            model = whisper_model(voice)
            if not _whisper_cached(model):
                messages = issues if voice.get("whisper_local_only", True) else warnings
                messages.append(f"Whisper {model} is not cached. Set MOTION_LAB_WHISPER_DIR for local small.en.")
            cues = (job.raw.get("sfx", {}).get("cues") or job.sfx_events) if job else []
            ids = {cue["id"] for cue in cues if "id" in cue and not cue.get("file")}
            if not job or ids:
                issues.extend(_kit_files(tools.sfx_kit_dir, ids))
            if job:
                for asset in job.raw.get("assets", []):
                    source = asset.get("ts_module") or asset.get("glb_path")
                    if source:
                        require_file(job.job_dir / source)
                    else:
                        issues.append("Each production asset needs a local ts_module or glb_path.")
                source = job.raw.get("raea", {}).get("custom_tsx")
                if not source or not (job.job_dir / source).is_file():
                    warnings.append("Provide the authored raea.custom_tsx before scene staging.")
                for cue in cues:
                    if cue.get("file"):
                        require_file(job.job_dir / cue["file"])
                for file in (job.music.get("path"), voice.get("wav_path")):
                    if file:
                        require_file(job.job_dir / file)
                for item in job.raw.get("comfy_assets", []):
                    for key in ("input_path", "depth_image", "base_image"):
                        if item.get(key):
                            require_file(job.job_dir / item[key])
            if not job or any(not item.get("input_path") for item in job.raw.get("comfy_assets", [])):
                print(f"ComfyUI: {tools.comfy_dir}")
                require_file(tools.comfy_dir / "main.py", "Set COMFYUI_DIR.")
                require_file(tools.comfy_python, "Set COMFYUI_PYTHON.")
                if job:
                    for file in sorted(_models(job)):
                        require_file(tools.comfy_dir / "models" / file, "Check this job's ComfyUI models.")
                else:
                    print("Pass a job.json to check its specific ComfyUI model files.")
            if not job or any(a.get("glb_path") for a in job.raw.get("assets", [])):
                problem = _node_check()
                if problem:
                    (issues if job else warnings).append(problem)
        missing = [name for name in packages if find_spec(name) is None]
        if missing:
            issues.append(f"Missing Python modules {', '.join(missing)}. Install from {BUNDLED / 'requirements.txt'}.")
        for warning in warnings:
            print(f"Optional: {warning}")
        for issue in issues:
            print(f"ERROR: {issue}")
        if issues:
            print(f"Found {len(issues)} setup problem(s).")
            return 1
        print("Local prerequisites found. GPU execution, package installation and playback remain untested.")
        return 0
    except (OSError, KeyError, TypeError, ValueError, ImportError) as exc:
        print(f"Setup check failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", nargs="?", type=Path)
    parser.add_argument("--revision", action="store_true", help="Check scene preparation using locked files.")
    args = parser.parse_args()
    sys.exit(check_setup(args.job, revision=args.revision))
