"""Search and download real physical CC0/CC-BY Foley from Freesound into a Motion LAB episode."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
SFX_SOURCE = ROOT / "video-shotcraft" / "assets" / "scripts" / "sfx-source.py"


def main(argv: list[str] | None = None) -> int:
    if not SFX_SOURCE.is_file():
        raise FileNotFoundError(f"Missing Freesound script: {SFX_SOURCE}")
    cmd = [sys.executable, "-I", str(SFX_SOURCE), *(sys.argv[1:] if argv is None else argv)]
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
