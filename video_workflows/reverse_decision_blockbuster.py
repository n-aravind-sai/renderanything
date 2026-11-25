"""Local narration, timing and delivery for the first Reverse Decision pilot."""

import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "video_workflows" / "shorts_v2"))

from blueprint_audio import BlueprintCaptions, RATE, align, trim
from narration import read_words
from short_audio import default_voice_assets, write_wav

FPS = 30
WORK = ROOT / "renders" / "previews" / "reverse-decision" / "blockbuster-pacing-hands"
NAME = "07-blockbuster-passed-on-netflix"

# Each phrase break controls delivery instead of relying on the voice engine
# to choose the length of an editorial pause.
SCRIPT = (
    ("offer", .18, 1.07, .16, "Blockbuster could've bought Netflix for fifty million dollars. | It passed."),
    ("pitch", .10, 1.12, .12, "Netflix offered to run Blockbuster's online rentals in the year two thousand."),
    ("mail", .12, 1.09, .10, "Pick a movie online. | A DVD comes in the mail. | The video store becomes optional."),
    ("closed", .36, .97, .13, "Ten years later | Blockbuster filed for Chapter Eleven bankruptcy."),
    ("rewind", 2.50, 1, 0, ""),
    ("test", .40, 1.07, .14, "What if they tested it first? | Start with three stores. | Order online. | Return the disc at the counter."),
    ("real", .16, 1.06, .14, "Blockbuster tried store returns for mail rentals in two thousand six. | What could they have learned six years earlier?"),
    ("question", .65, .99, .15, "Would you buy Netflix | or test it first?"),
)


def record(work=WORK, script=SCRIPT, kokoro=None):
    from kokoro_onnx import Kokoro

    if kokoro is None:
        assets = default_voice_assets()
        kokoro = Kokoro(str(assets / "kokoro-v1.0.int8.onnx"), str(assets / "voices-v1.0.bin"))
    voice = kokoro.get_voice_style("am_michael")
    samples_per_frame = RATE // FPS
    takes, beats = [], []
    frame = 0
    for scene, tail, speed, pause, line in script:
        phrases = line.split(" | ") if line else []
        gap = np.zeros(round(pause * RATE), np.float32)
        clips = []
        for phrase in phrases:
            samples, rate = kokoro.create(phrase, voice=voice, speed=speed, lang="en-us", trim=False)
            if rate != RATE:
                raise ValueError(f"Unexpected speech sample rate {rate}")
            samples = trim(samples)
            samples *= min(3, 10 ** (-5 / 20) / max(np.abs(samples)))
            fade = RATE // 250
            samples[:fade] *= np.linspace(0, 1, fade)
            samples[-fade:] *= np.linspace(1, 0, fade)
            clips.extend((samples, gap))
        samples = np.concatenate(clips[:-1]) if clips else np.empty(0, np.float32)
        count = math.ceil((len(samples) + tail * RATE) / samples_per_frame)
        beats.append(dict(scene=scene, frame=frame, count=count, narration=" ".join(phrases)))
        takes.append(np.pad(samples, (0, count * samples_per_frame - len(samples))))
        frame += count
    (work / "timing.json").write_text(json.dumps({"count": frame, "beats": beats}, indent=2), encoding="utf-8")
    write_wav(work / "voice.wav", np.concatenate(takes), RATE)
    print([(beat["scene"], round(beat["frame"] / FPS, 3)) for beat in beats], frame / FPS, flush=True)
    models = Path.home() / ".cache/huggingface/hub/models--Systran--faster-whisper-small.en/snapshots"
    model = next(path for path in models.iterdir() if (path / "model.bin").is_file())
    align(work, model)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("voice", "preview", "render"))
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if args.stage == "voice":
        record()
        return

    from reverse_decision_blockbuster_art import Picture, SIZE, review

    story = json.loads((WORK / "timing.json").read_text(encoding="utf-8"))
    count = story["count"]
    picture = Picture(story, BlueprintCaptions(read_words(WORK / "words.json", FPS), count))
    if args.stage == "preview":
        review(picture, WORK)
        return

    from render import encode, verify
    from reverse_decision_blockbuster_score import score

    audio = score(picture, WORK)
    output = WORK / f"{NAME}.mp4"
    export_size = (1080, 1920)
    encode(output, audio, (picture.frame(frame) for frame in range(count)), SIZE, export_size, FPS)
    verify(output, export_size, FPS, count)
    picture.frame(13, captions=False).resize(export_size, resample=0).save(WORK / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
