"""Mux and verify the 4:30 Reverse Decision pilot from its locked picture and Foley."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys
import tempfile

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[3]
sys.path.insert(0, str(ROOT / "video_workflows"))

import master_audio
from render import verify

FPS = 24
SECONDS = 270
SIZE = (1920, 1080)
PICTURE = WORK / "picture-only.mp4"
FOLEY = WORK / "foley-mix.wav"
AAC = WORK / "delivery-mix.m4a"
MASTER = ROOT / "renders" / "reverse-decision" / "he-tried-to-make-it-fit.mp4"


def master_mix():
    with tempfile.TemporaryDirectory(dir=WORK) as directory:
        mix = Path(directory) / "delivery-mix.m4a"
        # The Foley mix is already balanced. Add a small gain lift and leave
        # headroom for peaks that AAC encoding can raise between samples.
        subprocess.run([
            "ffmpeg", "-v", "error", "-xerror", "-i", str(FOLEY), "-map", "0:a:0",
            "-af", "volume=0.7dB,alimiter=limit=0.59:attack=2:release=45:level=false:latency=true",
            "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "256k", str(mix),
        ], check=True)
        master_audio.report(*master_audio.levels(master_audio.measure(mix)))
        mix.replace(AAC)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--audio-only", action="store_true")
    args = parser.parse_args()
    if args.audio_only:
        master_mix()
        return
    for source in (PICTURE, FOLEY):
        if not source.is_file():
            raise FileNotFoundError(source)
    if not AAC.is_file() or AAC.stat().st_mtime < FOLEY.stat().st_mtime:
        master_mix()
    MASTER.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK) as directory:
        temp = Path(directory)
        candidate = temp / "delivery.mp4"
        subprocess.run([
            "ffmpeg", "-v", "error", "-xerror", "-i", str(PICTURE), "-i", str(AAC),
            "-map", "0:v:0", "-map", "1:a:0", "-c", "copy", "-movflags", "+faststart",
            "-metadata", "title=He Tried to Make It Fit",
            "-metadata", "artist=Reverse Decision", str(candidate),
        ], check=True)
        verify(candidate, SIZE, FPS, SECONDS * FPS)
        candidate.replace(MASTER)
    print(MASTER, flush=True)


if __name__ == "__main__":
    main()
