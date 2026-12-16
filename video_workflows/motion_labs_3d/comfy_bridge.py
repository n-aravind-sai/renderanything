"""Guarded ComfyUI HTTP bridge sharing the RTX 4050 slot with Blender."""

from contextlib import contextmanager
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from gpu_guard import (
    SAMPLE_SECONDS,
    START_MEMORY_MIB,
    STOP_MEMORY_MIB,
    STOP_TEMP_C,
    gpu_slot,
    sample_gpu,
)

DEFAULT_URL = 'http://127.0.0.1:8188'
ROOT = Path(__file__).resolve().parents[2]
COMFY_ROOT = ROOT / 'comfyui'
COMFY_DIR = COMFY_ROOT / 'ComfyUI'
COMFY_PYTHON = COMFY_ROOT / '.venv' / 'Scripts' / 'python.exe'


def _http_json(url, payload=None, method=None, timeout=15):
    data = None if payload is None else json.dumps(payload).encode('utf-8')
    headers = {'Content-Type': 'application/json'} if payload is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method or ('POST' if data else 'GET'))
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read()
        return json.loads(body.decode('utf-8')) if body else {}


def is_alive(base_url=DEFAULT_URL):
    """Return True if ComfyUI responds on /system_stats."""
    try:
        _http_json(f'{base_url}/system_stats', timeout=2)
        return True
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


@contextmanager
def managed_server(base_url=DEFAULT_URL, log_dir=None, extra_args=()):
    """Ensure a local ComfyUI server is running, terminating it on exit if we started it."""
    if is_alive(base_url):
        yield False
        return
    if not COMFY_PYTHON.is_file() or not (COMFY_DIR / 'main.py').is_file():
        raise RuntimeError(f'Isolated ComfyUI not found at {COMFY_DIR}.')
    parsed = urllib.parse.urlparse(base_url)
    host = parsed.hostname or '127.0.0.1'
    port = str(parsed.port or 8188)
    log_path = (Path(log_dir) if log_dir else COMFY_ROOT) / 'comfy-server.log'
    log_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(COMFY_PYTHON),
        '-u',
        str(COMFY_DIR / 'main.py'),
        '--listen',
        host,
        '--port',
        port,
        '--disable-auto-launch',
        '--reserve-vram',
        '2.6',
        '--vram-headroom',
        '0.5',
        *extra_args,
    ]
    env = {**os.environ, 'PYTHONUTF8': '1'}
    with log_path.open('w', encoding='utf-8') as log:
        proc = subprocess.Popen(cmd, cwd=str(COMFY_DIR), env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.perf_counter() + 90
            while time.perf_counter() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f'ComfyUI exited early (code {proc.returncode}). See {log_path}.')
                if is_alive(base_url):
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError(f'ComfyUI did not become ready within 90s. See {log_path}.')
            yield True
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()


def free_vram(base_url=DEFAULT_URL, wait_seconds=15.0):
    """Ask ComfyUI to unload models and wait until GPU VRAM falls below START_MEMORY_MIB."""
    try:
        _http_json(f'{base_url}/free', {'unload_models': True, 'free_memory': True}, timeout=10)
    except (urllib.error.URLError, TimeoutError, OSError):
        return None
    deadline = time.perf_counter() + wait_seconds
    sample = sample_gpu()
    while sample.used_mib >= START_MEMORY_MIB and time.perf_counter() < deadline:
        time.sleep(0.4)
        sample = sample_gpu()
    return sample


def upload_image(base_url, image_path, overwrite=True):
    """Upload a local PNG/JPEG to ComfyUI's input directory via multipart form-data."""
    path = Path(image_path)
    boundary = uuid.uuid4().hex
    content_type = 'image/png' if path.suffix.lower() == '.png' else 'image/jpeg'
    parts = [
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="overwrite"\r\n\r\n'
        f'{"true" if overwrite else "false"}\r\n',
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="image"; filename="{path.name}"\r\n'
        f'Content-Type: {content_type}\r\n\r\n',
    ]
    body = parts[0].encode('utf-8') + parts[1].encode('utf-8') + path.read_bytes() + f'\r\n--{boundary}--\r\n'.encode('utf-8')
    req = urllib.request.Request(
        f'{base_url}/upload/image',
        data=body,
        headers={'Content-Type': f'multipart/form-data; boundary={boundary}'},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _check_gpu_safety(status, base_url):
    sample = sample_gpu()
    status['samples'] += 1
    status['peak_used_mib'] = max(status['peak_used_mib'], sample.used_mib)
    status['peak_temperature_c'] = max(status['peak_temperature_c'], sample.temperature_c)
    if sample.used_mib >= STOP_MEMORY_MIB or sample.temperature_c >= STOP_TEMP_C:
        reason = (
            f'GPU limit reached ({sample.used_mib} MiB, {sample.temperature_c} °C; '
            f'limits are {STOP_MEMORY_MIB} MiB and {STOP_TEMP_C} °C).'
        )
        status['trip'] = reason
        try:
            _http_json(f'{base_url}/interrupt', {}, timeout=5)
        except Exception:
            pass
        free_vram(base_url, wait_seconds=5.0)
        raise RuntimeError(f'ComfyUI job stopped by GPU guard. {reason}')


def run_prompt_guarded(workflow, uploads, output_node_id, dest_path, log_dir, base_url=DEFAULT_URL, timeout=300):
    """Execute one ComfyUI workflow under gpu_slot(), upload inputs, enforce VRAM/temp guard, and free VRAM."""
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    dest_path = Path(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    with gpu_slot() as initial:
        status = {
            'initial': asdict(initial),
            'samples': 1,
            'peak_used_mib': initial.used_mib,
            'peak_temperature_c': initial.temperature_c,
            'stop_memory_mib': STOP_MEMORY_MIB,
            'stop_temperature_c': STOP_TEMP_C,
            'trip': None,
        }
        try:
            for node_id, field, local_path in uploads:
                uploaded = upload_image(base_url, local_path)
                workflow[str(node_id)]['inputs'][field] = uploaded['name']

            client_id = uuid.uuid4().hex
            queued = _http_json(f'{base_url}/prompt', {'prompt': workflow, 'client_id': client_id}, timeout=20)
            prompt_id = queued['prompt_id']

            deadline = time.perf_counter() + timeout
            history = None
            while time.perf_counter() < deadline:
                _check_gpu_safety(status, base_url)
                hist = _http_json(f'{base_url}/history/{prompt_id}', timeout=10)
                if prompt_id in hist:
                    history = hist[prompt_id]
                    break
                time.sleep(SAMPLE_SECONDS)
            if history is None:
                raise TimeoutError(f'ComfyUI prompt {prompt_id} did not finish within {timeout}s.')
            if history.get('status', {}).get('status_str') == 'error':
                raise RuntimeError(f'ComfyUI prompt failed: {json.dumps(history.get("status"), indent=2)}')

            images = history['outputs'][str(output_node_id)]['images']
            info = images[0]
            query = urllib.parse.urlencode({
                'filename': info['filename'],
                'subfolder': info.get('subfolder', ''),
                'type': info.get('type', 'output'),
            })
            with urllib.request.urlopen(f'{base_url}/view?{query}', timeout=30) as resp:
                dest_path.write_bytes(resp.read())
            return dest_path, status
        finally:
            after = free_vram(base_url)
            if after is not None:
                status['after_free_mib'] = after.used_mib
                status['after_free_temp_c'] = after.temperature_c
            (log_dir / 'comfy-gpu-safety.json').write_text(json.dumps(status, indent=2), encoding='utf-8')
