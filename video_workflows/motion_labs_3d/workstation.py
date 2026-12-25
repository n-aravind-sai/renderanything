"""Resolve the active Motion LAB tools before importing pipeline code or changing cwd."""

import os
from pathlib import Path
import shutil


BUNDLED = Path(__file__).resolve().parent
ROOT = BUNDLED.parents[1]


def configure_environment() -> Path:
    """Normalize overrides once so child processes use the same local paths."""
    os.environ["RENDERANYTHING_ROOT"] = str(ROOT)
    for name in ("MOTION_LAB_PIPELINE_ROOT", "KOKORO_DIR", "MOTION_LAB_WHISPER_DIR",
                 "SFX_KIT_DIR", "COMFYUI_DIR", "COMFYUI_PYTHON", "RAEA_EXE",
                 "CHATTERBOX_PYTHON", "HF_HOME", "HF_HUB_CACHE"):
        if os.getenv(name):
            os.environ[name] = str(Path(os.environ[name]).expanduser().resolve())

    # Shared FFmpeg and QA helpers launch binaries by name. Preserve the user's
    # PATH order except for explicit overrides, and try Raea's tools last.
    paths = os.get_exec_path()
    fallback = str(Path.home() / ".raea" / "bin")
    if fallback not in paths:
        paths.append(fallback)
    for name in ("FFMPEG_EXE", "FFPROBE_EXE"):
        if not os.getenv(name):
            continue
        exe = Path(os.environ[name]).expanduser().resolve()
        if not exe.is_file() or exe.stem.lower() != name[:-4].lower():
            raise ValueError(f"Set {name} to the installed {name[:-4].lower()} executable. Missing or invalid: {exe}")
        os.environ[name] = str(exe)
        paths.insert(0, str(exe.parent))
    os.environ["PATH"] = os.pathsep.join(dict.fromkeys(paths))
    for name in ("FFMPEG_EXE", "FFPROBE_EXE"):
        if os.getenv(name):
            found = shutil.which(name[:-4].lower())
            if not found or not Path(found).samefile(os.environ[name]):
                raise ValueError(f"Conflicting FFmpeg tool directories. Check {name} and PATH.")
    return Path(os.getenv("MOTION_LAB_PIPELINE_ROOT") or BUNDLED)
