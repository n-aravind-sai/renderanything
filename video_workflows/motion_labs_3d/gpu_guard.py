"""Serialize local Blender renders and stop the owned process on unsafe GPU telemetry."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass
import json
import msvcrt
import os
from pathlib import Path
import subprocess
import threading


GPU_NAME = 'NVIDIA GeForce RTX 4050 Laptop GPU'
START_MEMORY_MIB = 2048
STOP_MEMORY_MIB = 4096
START_TEMP_C = 65
STOP_TEMP_C = 74
SAMPLE_SECONDS = .40


@dataclass(frozen=True)
class Sample:
    used_mib: int
    total_mib: int
    temperature_c: int


def sample_gpu():
    fields = 'name,memory.used,memory.total,temperature.gpu'
    output = subprocess.check_output(['nvidia-smi', f'--query-gpu={fields}', '--format=csv,noheader,nounits'],
                                     encoding='utf-8', timeout=2.5, creationflags=subprocess.CREATE_NO_WINDOW)
    for line in output.splitlines():
        name, used, total, temperature = (item.strip() for item in line.split(','))
        if name == GPU_NAME:
            sample = Sample(int(used), int(total), int(temperature))
            if 0 <= sample.used_mib <= sample.total_mib and 0 < sample.temperature_c < 130 and sample.total_mib >= 6000:
                return sample
            break
    raise RuntimeError('Expected valid VRAM and temperature readings for the laptop RTX 4050.')


@contextmanager
def gpu_slot():
    lock_path = Path(os.environ['LOCALAPPDATA']) / 'RenderAnything' / 'motion-lab-rtx4050.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open('a+b') as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise RuntimeError('A managed Blender render already holds the RTX 4050 slot.') from error
        try:
            sample = sample_gpu()
            if sample.used_mib >= START_MEMORY_MIB or sample.temperature_c >= START_TEMP_C:
                raise RuntimeError(f'GPU render held at startup: {sample.used_mib} MiB in use, '
                                   f'{sample.temperature_c} °C. Startup requires under '
                                   f'{START_MEMORY_MIB} MiB and {START_TEMP_C} °C.')
            yield sample
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


@contextmanager
def watch_gpu(process, folder, initial):
    done = threading.Event()
    status = {'initial': asdict(initial), 'samples': 1,
              'peak_used_mib': initial.used_mib, 'peak_temperature_c': initial.temperature_c,
              'stop_memory_mib': STOP_MEMORY_MIB, 'stop_temperature_c': STOP_TEMP_C, 'trip': None}

    def monitor():
        while not done.is_set() and process.poll() is None:
            try:
                sample = sample_gpu()
                status['samples'] += 1
                status['peak_used_mib'] = max(status['peak_used_mib'], sample.used_mib)
                status['peak_temperature_c'] = max(status['peak_temperature_c'], sample.temperature_c)
                if sample.used_mib >= STOP_MEMORY_MIB or sample.temperature_c >= STOP_TEMP_C:
                    reason = (f'GPU limit reached ({sample.used_mib} MiB, {sample.temperature_c} °C; '
                              f'limits are {STOP_MEMORY_MIB} MiB and {STOP_TEMP_C} °C).')
                else:
                    done.wait(SAMPLE_SECONDS)
                    continue
            except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
                reason = f'GPU telemetry became unavailable ({type(error).__name__}).'
            if done.is_set() or process.poll() is not None:
                return
            status['trip'] = reason
            process.terminate()
            return

    monitor_thread = threading.Thread(target=monitor, name='Motion LAB GPU guard', daemon=True)
    monitor_thread.start()
    try:
        yield
    finally:
        done.set()
        monitor_thread.join(3)
        (folder / 'gpu-safety.json').write_text(json.dumps(status, indent=2), encoding='utf-8')
        if status['trip']:
            raise RuntimeError(f'Blender was stopped by the GPU safety guard. {status["trip"]}')
