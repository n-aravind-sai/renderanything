"""Search and download real physical CC0/CC-BY Foley from Freesound into a Motion LAB episode."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    checkout = Path(os.environ.get("VIDEO_SHOTCRAFT_ROOT") or ROOT / "video-shotcraft").expanduser().resolve()
    script = checkout / "assets" / "scripts" / "sfx-source.py"
    if not script.is_file():
        raise FileNotFoundError(
            f"Missing optional Freesound helper: {script}. Set VIDEO_SHOTCRAFT_ROOT to a checkout of "
            "https://github.com/Vincentwei1021/video-shotcraft containing assets/scripts/sfx-source.py."
        )
    cmd = [sys.executable, "-I", str(script), *(sys.argv[1:] if argv is None else argv)]
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
