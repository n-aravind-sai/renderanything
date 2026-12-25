"""ComfyUI SD 1.5 Depth-ControlNet workflow builder and guarded HTTP bridge."""

from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request
import uuid

from .config import ToolchainPaths
from .gpu_guard import SAMPLE_SECONDS, START_MEMORY_MIB, sample_gpu

DEFAULT_COMFY_URL = "http://127.0.0.1:8188"


def _http_json(url: str, payload: dict[str, Any] | None = None, method: str | None = None, timeout: int = 15) -> Any:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method or ("POST" if data else "GET"))
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read()
        return json.loads(body.decode("utf-8")) if body else {}


def is_alive(base_url: str = DEFAULT_COMFY_URL) -> bool:
    try:
        _http_json(f"{base_url}/system_stats", timeout=2)
        return True
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


@contextmanager
def managed_comfy_server(tools: ToolchainPaths, base_url: str = DEFAULT_COMFY_URL, log_dir: Path | None = None):
    """Start local ComfyUI with VRAM headroom if not already listening, and shut it down on exit."""
    if is_alive(base_url):
        yield False
        return
    if not tools.comfy_python.is_file() or not (tools.comfy_dir / "main.py").is_file():
        raise FileNotFoundError(f"ComfyUI not found at {tools.comfy_dir} / {tools.comfy_python}")

    parsed = urllib.parse.urlparse(base_url)
    host = parsed.hostname or "127.0.0.1"
    port = str(parsed.port or 8188)
    log_path = (log_dir or tools.comfy_dir.parent) / "comfy-server.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        str(tools.comfy_python),
        "-u",
        str(tools.comfy_dir / "main.py"),
        "--listen",
        host,
        "--port",
        port,
        "--disable-auto-launch",
        "--reserve-vram",
        "2.6",
        "--vram-headroom",
        "0.5",
    ]
    env = {**os.environ, "PYTHONUTF8": "1"}
    with log_path.open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(cmd, cwd=str(tools.comfy_dir), env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.perf_counter() + 90
            while time.perf_counter() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f"ComfyUI exited early ({proc.returncode}). See {log_path}")
                if is_alive(base_url):
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError(f"ComfyUI did not respond within 90s. See {log_path}")
            yield True
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()


def upload_image(base_url: str, image_path: Path, overwrite: bool = True) -> dict[str, Any]:
    boundary = uuid.uuid4().hex
    ctype = "image/png" if image_path.suffix.lower() == ".png" else "image/jpeg"
    header = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="overwrite"\r\n\r\n'
        f'{"true" if overwrite else "false"}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="image"; filename="{image_path.name}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n"
    ).encode("utf-8")
    body = header + image_path.read_bytes() + f"\r\n--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/upload/image",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def free_vram(base_url: str = DEFAULT_COMFY_URL, wait_seconds: float = 15.0) -> None:
    try:
        _http_json(f"{base_url}/free", {"unload_models": True, "free_memory": True}, timeout=10)
    except (urllib.error.URLError, TimeoutError, OSError):
        return
    deadline = time.perf_counter() + wait_seconds
    sample = sample_gpu()
    while sample is not None and sample.used_mib >= START_MEMORY_MIB and time.perf_counter() < deadline:
        time.sleep(0.4)
        sample = sample_gpu()
