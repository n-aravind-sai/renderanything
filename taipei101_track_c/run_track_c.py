"""GPU-guarded Blender Vulkan RTX 4050 runner for Taipei 101 Track C."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = Path(__file__).resolve().parent
MOTION_3D = ROOT / "video_workflows/motion_labs_3d"
BENCHMARK_USER = ROOT / "renders/previews/pilatus-rtx/blender-tool-benchmark"
BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")

sys.path.insert(0, str(MOTION_3D))
from gpu_guard import gpu_slot, watch_gpu


def run_blender_batch(frames_arg, out_name, percent=100, samples=16, save_blend=False, tag="batch"):
    out_dir = WORK_DIR / out_name
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / f"blender_{tag}.log"

    cmd = [
        str(BLENDER),
        "--background",
        "--factory-startup",
        "--gpu-backend", "vulkan",
        "--debug-gpu-backend-no-fallback",
        "--gpu-device", "10de/28a1/0",
        "--gpu-device-no-fallback",
        "--python", str(WORK_DIR / "scene.py"),
        "--",
        "--frames", frames_arg,
        "--out", out_name,
        "--percent", str(percent),
        "--samples", str(samples),
    ]
    if save_blend:
        cmd.append("--save-blend")

    env = {
        **os.environ,
        "PYTHONUTF8": "1",
    }
    if (BENCHMARK_USER / "appdata").exists():
        env["APPDATA"] = str(BENCHMARK_USER / "appdata")
    if (BENCHMARK_USER / "blender-user").exists():
        env["BLENDER_USER_RESOURCES"] = str(BENCHMARK_USER / "blender-user")

    with gpu_slot() as sample, log_path.open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
        with watch_gpu(proc, out_dir, sample):
            rc = proc.wait()

    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    if rc != 0 or "Traceback (most recent call last)" in log_text:
        tail = "\n".join(log_text.splitlines()[-40:])
        raise RuntimeError(f"Blender {tag} failed (exit={rc}):\n{tail}")

    gpu_path = out_dir / "gpu.json"
    if not gpu_path.is_file():
        raise RuntimeError(f"Missing gpu.json verification in {out_dir}")
    gpu_info = json.loads(gpu_path.read_text(encoding="utf-8"))
    print(f"[{tag}] Verified GPU: {gpu_info['renderer']} / {gpu_info['backend']}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("proof-stills", "proof-motion", "frames"))
    parser.add_argument("--batch-size", type=int, default=120)
    args = parser.parse_args()

    if args.mode == "proof-stills":
        run_blender_batch(
            "15,115,215,320,365,420,460,550",
            "proof_stills",
            percent=48,
            samples=8,
            save_blend=True,
            tag="stills",
        )
    elif args.mode == "proof-motion":
        # Continuous phone-size moving proof across the decisive side cutaway (frames 309..440)
        run_blender_batch(
            "309-439",
            "proof_motion",
            percent=44,
            samples=6,
            save_blend=False,
            tag="motion",
        )
    elif args.mode == "frames":
        total = 600
        for start in range(0, total, args.batch_size):
            end = min(total - 1, start + args.batch_size - 1)
            run_blender_batch(
                f"{start}-{end}",
                "frames",
                percent=100,
                samples=14,
                save_blend=(start == 0),
                tag=f"f{start:04d}_{end:04d}",
            )


if __name__ == "__main__":
    main()
