"""Run the existing Motion Labs compositor on audio-timed blueprint scenes."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from blueprint_audio import BlueprintCaptions, align, create_takes
from blueprint_foley import blueprint_mix
from blueprint_picture import FPS, SIZE
from narration import read_words
from render import encode, verify


def director_for(story, work, opening):
    if story["id"] in ("car-wheel-speeds", "train-wheel-curve"):
        from blueprint_wheels import DifferentialShort, TrainShort

        director = DifferentialShort if story["id"] == "car-wheel-speeds" else TrainShort
    else:
        from blueprint_safety import ElevatorShort, WindowsShort

        director = WindowsShort if story["id"] == "rounded-airplane-windows" else ElevatorShort
    narration = BlueprintCaptions(read_words(work / "words.json", FPS), story["count"])
    return director({**story, "opening": opening}, narration)


def silent_clip(director, output, scratch):
    silent = scratch / "silent.m4a"
    frames = 120
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=48000", "-t", "4", "-c:a", "aac", str(silent)], check=True)
    encode(output, silent, (director.frame(i) for i in range(frames)), SIZE, SIZE, FPS)


def opening_sheet(directors, output):
    frames = (0, 15, 45, 100)
    width, height = 180, 320
    sheet = Image.new("RGB", (width * len(frames), 2 * (height + 20)), "#152234")
    ink = ImageDraw.Draw(sheet)
    for row, director in enumerate(directors):
        for column, index in enumerate(frames):
            x, y = column * width, row * (height + 20)
            ink.text((x + 5, y + 4), f"{'AB'[row]}  {index / FPS:.2f}s", fill="white")
            still = director.frame(index).resize((width, height), Image.Resampling.NEAREST)
            sheet.paste(still, (x, y + 20))
    sheet.save(output, quality=93)


def pick_frames(director):
    end = director.count - 1
    starts = [*director.starts, director.count]
    cues = [round(cue[0] * FPS) for cue in director.cues()]
    return sorted({0, 15, 45, end, *(starts[2] + x for x in (0, 9, 18)),
                   *((a + b) // 2 for a, b in zip(starts, starts[1:])),
                   *(frame for frame in cues if 0 <= frame <= end)})


def numbered_sheet(director, output):
    frames = pick_frames(director)
    w, h, band = 180, 320, 22
    columns, rows = 5, (len(frames) + 4) // 5
    sheet = Image.new("RGB", (columns * w, rows * (h + band)), "#152234")
    ink = ImageDraw.Draw(sheet)
    for number, frame in enumerate(frames):
        row, column = divmod(number, columns)
        x, y = column * w, row * (h + band)
        ink.text((x + 7, y + 4), f"{number + 1:02d}", fill="white")
        image = director.frame(frame).resize((w, h), Image.Resampling.NEAREST)
        sheet.paste(image, (x, y + band))
    sheet.save(output, quality=93)
    return frames


def trim_audio(source, output, duration):
    """Remove trailing AAC packets added by rounding the loudness filter output."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-map", "0:a:0",
                    "-t", f"{duration:.9f}", "-c:a", "copy", str(output)], check=True)


def export(director, story, work, destination):
    count = director.count
    size = (1080, 1920)
    if not 35 <= count / FPS <= 42:
        raise ValueError("Expected a 35–42 second blueprint Short")
    if not story["concept_fit"].startswith("PASS") or sum(story["scores"]) < 7:
        raise ValueError("Concept did not meet Motion Labs requirements")
    pauses = [beat["pause_sec"] for beat in story["beats"]]
    if max(pauses[:-1]) > .60 or pauses[-1] > .15:
        raise ValueError(f"Narration gaps exceed the blueprint gate: {pauses}")
    destination.mkdir(parents=True, exist_ok=True)
    output = destination / f'{story["id"]}.mp4'
    with tempfile.TemporaryDirectory(prefix="blueprint-", dir=work) as path:
        scratch = Path(path)
        mixed = blueprint_mix(story, director.cues(), work / "voice.wav", scratch)
        exact_audio = scratch / "delivery-audio.m4a"
        trim_audio(mixed, exact_audio, count / FPS)
        pending = scratch / "master.mp4"
        encode(pending, exact_audio, (director.frame(i) for i in range(count)), SIZE, size, FPS)
        try:
            verify(pending, size, FPS, count)
        except RuntimeError:
            pending.replace(work / "export-to-diagnose.mp4")
            raise
        pending.replace(output)
    print(output.resolve(), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("stage", choices=("voice", "align", "opening", "review", "master"))
    parser.add_argument("--episode", action="append", help="Limit this pass to these episode IDs")
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--model", type=Path)
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--opening", choices=("a", "b"), default="a")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if manifest["format"] != "short_9x16" or manifest["fps"] != FPS:
        parser.error("Expected the 30 fps vertical blueprint format")
    episodes = [e for e in manifest["episodes"] if not args.episode or e["id"] in args.episode]
    if not episodes:
        parser.error("No matching episodes")
    if args.stage == "voice":
        if args.assets is None:
            parser.error("--assets is required for voice")
        create_takes(episodes, args.work, args.assets)
        return
    for episode in episodes:
        work = args.work / episode["id"]
        if args.stage == "align":
            if args.model is None:
                parser.error("--model is required for alignment")
            align(work, args.model)
            continue
        story = json.loads((work / "timing.json").read_text(encoding="utf-8"))
        director = director_for(story, work, args.opening)
        if args.stage == "opening":
            alternate = director_for(story, work, "b")
            opening_sheet((director, alternate), work / "opening-comparison.jpg")
            with tempfile.TemporaryDirectory(prefix="opening-", dir=work) as path:
                for label, opening in (("a", director), ("b", alternate)):
                    silent_clip(opening, work / f"opening-{label}-mute.mp4", Path(path))
        elif args.stage == "review":
            frames = numbered_sheet(director, work / "numbered.jpg")
            print(episode["id"], frames, flush=True)
        else:
            if args.destination is None:
                parser.error("--destination is required for master delivery")
            export(director, story, work, args.destination)


if __name__ == "__main__":
    main()
