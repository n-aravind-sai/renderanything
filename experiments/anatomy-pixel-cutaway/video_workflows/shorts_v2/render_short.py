"""Render a Motion LAB experiment to a verified vertical Short."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import master_audio
from delivery import is_delivery_path, output_path
from cone_roll import ConeShort
from fiber_bend import FiberShort
from idler_gear import IdlerShort
from narration import Narration, read_words, transcribe
from paper_bridge import PaperBridgeShort
from pulley_lift import PulleyShort
from ratchet import RatchetShort
from render import encode, verify, write_review_sheet
from pixel_experiments import PixelExperiment, SIZE as PIXEL_SIZE
from short_audio import default_voice_assets, narrate, soundtrack

PIXEL_FPS = 30
MASTER_SIZE = (1080, 1920)
DRAFT_SIZE = (720, 1280)
WORD_ALIGNED_SHORTS = {
    "ratchet": RatchetShort,
    "idler-gear": IdlerShort,
    "pulley-lift": PulleyShort,
    "cone-roll": ConeShort,
    "paper-bridge": PaperBridgeShort,
    "fiber-bend": FiberShort,
}


def read_story(path):
    story = json.loads(path.read_text(encoding="utf-8-sig"))
    duration = story["duration"]
    starts = [beat["start"] for beat in story["beats"]]
    if (story["channel"] != "pixel" or duration < 20 or
            abs(round(duration * PIXEL_FPS) - duration * PIXEL_FPS) > 1e-6 or
            not starts or starts[0] != 0 or sorted(set(starts)) != starts or starts[-1] >= duration):
        raise ValueError(f"Expected a Motion LAB pixel Short with valid beat timing in {path.name}")
    return story, PIXEL_FPS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story", type=Path)
    parser.add_argument("--output", type=Path, help="MP4 filename or preview path; masters route to clipping")
    parser.add_argument("--review", action="store_true", help="render the storyboard's key frames to an output directory")
    parser.add_argument("--draft", action="store_true", help="use quicker 720 × 1280 settings")
    parser.add_argument("--voice-assets", type=Path, default=default_voice_assets())
    parser.add_argument("--voice", type=Path, help="reuse a prepared narration take")
    parser.add_argument("--words", type=Path, help="reuse reviewed word timings for the prepared take")
    args = parser.parse_args()
    try:
        story, fps = read_story(args.story)
        output = output_path(args.story, args.output, story["channel"], draft=args.draft, stills=args.review)
    except ValueError as error:
        parser.error(str(error))
    count = round(story["duration"] * fps)
    output.parent.mkdir(parents=True, exist_ok=True)
    size = DRAFT_SIZE if args.draft else MASTER_SIZE
    ratchet = story["id"] == "ratchet"
    director = WORD_ALIGNED_SHORTS.get(story["id"])
    if args.words and (not args.voice or not director):
        parser.error("--words requires --voice and a word-aligned story")
    wanted = sorted({min(count - 1, round(at * fps)) for at in [0, *story["review"]]}) if args.review else []
    stage_parent = output.parent.parent if is_delivery_path(output) else output.parent
    with tempfile.TemporaryDirectory(prefix="short-stage-", dir=stage_parent) as folder:
        work = Path(folder)
        voice = args.voice
        if director:
            if voice is None:
                voice = work / "narration.wav"
                narrate(story, voice, args.voice_assets)
            words = read_words(args.words, fps) if args.words else transcribe(voice, fps, "tiny.en")
            if ratchet and not args.words:
                substitutions = {"paul", "paw", "pole"}
                corrected = []
                for word in words:
                    spelling = word.text.rstrip(".,!?")
                    ending = word.text[len(spelling):]
                    corrected.append(replace(word, text="pawl" + ending) if spelling.casefold() in substitutions else word)
                words = corrected
            pixel = director(story, Narration(words, fps, count))
        else:
            pixel = PixelExperiment(story)

        def frame(index):
            return pixel.frame(index / fps)

        if args.review:
            output.mkdir(parents=True, exist_ok=True)
            for index in wanted:
                frame(index).resize(size, Image.Resampling.NEAREST).save(output / f"frame_{index:04d}.png")
            write_review_sheet(output, wanted, fps, "all" if director else "shorts")
        else:
            score = work / "score.wav"
            cues = None
            if director:
                cues = pixel.motion.cues() if ratchet else pixel.cues()
            soundtrack(story, score, cues)
            if voice is None:
                voice = work / "narration.wav"
                narrate(story, voice, args.voice_assets)
            mixed = master_audio.master(score, voice, work, story["duration"])
            pending = work / "export.mp4"
            encode(pending, mixed, (frame(index) for index in range(count)), PIXEL_SIZE, size, fps)
            verify(pending, size, fps, count)
            pending.replace(output)
        print(output, flush=True)


if __name__ == "__main__":
    main()
