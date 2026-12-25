"""GPU lock and VRAM/thermal safety watchdog for single-GPU local rendering."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import subprocess
import threading

if os.name == "nt":
    import msvcrt


START_MEMORY_MIB = int(os.environ.get("PIPELINE_GPU_START_MIB", "2600"))
STOP_MEMORY_MIB = int(os.environ.get("PIPELINE_GPU_STOP_MIB", "5200"))
START_TEMP_C = int(os.environ.get("PIPELINE_GPU_START_TEMP", "70"))
STOP_TEMP_C = int(os.environ.get("PIPELINE_GPU_STOP_TEMP", "80"))
SAMPLE_SECONDS = 0.5


@dataclass(frozen=True)
class GpuSample:
    name: str
    used_mib: int
    total_mib: int
    temperature_c: int


def sample_gpu() -> GpuSample | None:
    """Return current primary NVIDIA GPU VRAM and temperature, or None if unavailable."""
    fields = "name,memory.used,memory.total,temperature.gpu"
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        output = subprocess.check_output(
            ["nvidia-smi", f"--query-gpu={fields}", "--format=csv,noheader,nounits"],
            encoding="utf-8",
            timeout=3.0,
            creationflags=flags,
        )
    except (OSError, subprocess.SubprocessError):
        return None

    for line in output.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 4:
            continue
        name, used, total, temp = parts
        try:
            return GpuSample(name, int(used), int(total), int(temp))
        except ValueError:
            continue
    return None


@contextmanager
def gpu_slot(enforce_thresholds: bool = True):
    """Serialize Blender and ComfyUI GPU execution on the local machine."""
    lock_base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "RenderAnything"
    lock_base.mkdir(parents=True, exist_ok=True)
    lock_path = lock_base / "hybrid-3d-pipeline.lock"

    with lock_path.open("a+b") as lock:
        if os.name == "nt":
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as error:
                raise RuntimeError("Another Blender or ComfyUI job holds the GPU lock.") from error
        try:
            sample = sample_gpu()
            if enforce_thresholds and sample is None:
                raise RuntimeError("Cannot monitor NVIDIA memory and temperature. Check nvidia-smi before rendering.")
            if enforce_thresholds and sample is not None:
                if sample.used_mib >= START_MEMORY_MIB or sample.temperature_c >= START_TEMP_C:
                    raise RuntimeError(
                        f"GPU held at startup: {sample.used_mib} MiB used, {sample.temperature_c} °C "
                        f"(requires < {START_MEMORY_MIB} MiB and < {START_TEMP_C} °C)."
                    )
            yield sample
        finally:
            if os.name == "nt":
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


@contextmanager
def watch_process_gpu(process: subprocess.Popen, log_dir: Path, initial: GpuSample | None):
    """Monitor a running GPU subprocess and terminate it if VRAM/temp thresholds trip."""
    done = threading.Event()
    status: dict = {
        "initial": asdict(initial) if initial else None,
        "samples": 1 if initial else 0,
        "peak_used_mib": initial.used_mib if initial else 0,
        "peak_temperature_c": initial.temperature_c if initial else 0,
        "stop_memory_mib": STOP_MEMORY_MIB,
        "stop_temperature_c": STOP_TEMP_C,
        "trip": None,
    }

    def monitor() -> None:
        while not done.is_set() and process.poll() is None:
            sample = sample_gpu()
            if sample is None and not done.is_set() and process.poll() is None:
                status["trip"] = "NVIDIA memory and temperature readings were lost."
                process.terminate()
                return
            if sample is not None:
                status["samples"] += 1
                status["peak_used_mib"] = max(status["peak_used_mib"], sample.used_mib)
                status["peak_temperature_c"] = max(status["peak_temperature_c"], sample.temperature_c)
                if sample.used_mib >= STOP_MEMORY_MIB or sample.temperature_c >= STOP_TEMP_C:
                    reason = (
                        f"GPU limit reached ({sample.used_mib} MiB, {sample.temperature_c} °C; "
                        f"limits: {STOP_MEMORY_MIB} MiB, {STOP_TEMP_C} °C)."
                    )
                    if not done.is_set() and process.poll() is None:
                        status["trip"] = reason
                        process.terminate()
                        return
            done.wait(SAMPLE_SECONDS)

    thread = threading.Thread(target=monitor, name="HybridPipelineGPUGuard", daemon=True)
    thread.start()
    try:
        yield status
    finally:
        done.set()
        thread.join(3)
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "gpu-safety.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
        if status["trip"]:
            raise RuntimeError(f"Subprocess stopped by GPU safety guard: {status['trip']}")
