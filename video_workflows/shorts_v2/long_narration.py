"""Record and align the landscape companion's narration by chapter."""

from dataclasses import asdict
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from blueprint_audio import RATE, SAMPLES_PER_FRAME, VOICE, reconcile, trim
from blueprint_picture import FPS
from narration import transcribe
from short_audio import write_wav


MANIFEST = HERE / "stories" / "hidden-engineering-long.json"


def prepare(work, assets, section_key=None):
    from kokoro_onnx import Kokoro

    engine = Kokoro(str(assets / "kokoro-v1.0.int8.onnx"), str(assets / "voices-v1.0.bin"))
    voice = engine.get_voice_style(VOICE)
    for section in json.loads(MANIFEST.read_text(encoding="utf-8"))["sections"]:
        if section_key and section["key"] != section_key:
            continue
        folder = work / section["key"]
        folder.mkdir(parents=True, exist_ok=True)
        frame, pieces, beats = 0, [], []
        head = round(.56 * RATE)
        for scene, title, text, principle, note in section["beats"]:
            signal, rate = engine.create(text, voice=voice, lang="en-us", speed=1.02, trim=False)
            if rate != RATE:
                raise ValueError(f"Unexpected recording rate {rate}")
            signal = trim(signal)
            signal *= (10 ** (-4 / 20)) / max(float(np.max(np.abs(signal))), .3)
            signal[:120] *= np.linspace(0, 1, 120)
            signal[-120:] *= np.linspace(1, 0, 120)
            count = math.ceil((head + len(signal) + .26 * RATE) / SAMPLES_PER_FRAME)
            beats.append(dict(scene=scene, title=title, text=text, principle=principle, note=note,
                              frame=frame, count=count, speech_start=frame + head / SAMPLES_PER_FRAME,
                              speech_end=frame + (head + len(signal)) / SAMPLES_PER_FRAME))
            pieces.append(np.pad(signal, (head, count * SAMPLES_PER_FRAME - head - len(signal))))
            frame += count
            head = round(.16 * RATE)
        write_wav(folder / "voice.wav", np.concatenate(pieces), RATE)
        (folder / "timing.json").write_text(json.dumps({**section, "beats": beats, "count": frame}, indent=2),
                                            encoding="utf-8")
        print(section["key"], f"{frame / FPS:.2f}s", flush=True)


def align(work, model, section_key=None):
    for timing in sorted(work.glob("*/timing.json")):
        if section_key and timing.parent.name != section_key:
            continue
        section = json.loads(timing.read_text(encoding="utf-8"))
        heard = transcribe(timing.parent / "voice.wav", FPS, str(model.resolve()))
        expected = " ".join(beat["text"] for beat in section["beats"]).split()
        words, corrections = reconcile(expected, heard)
        if not words or not heard:
            raise ValueError(f"Could not align {section['key']}")
        (timing.parent / "aligned.json").write_text(json.dumps([asdict(word) for word in words]), encoding="utf-8")
        print(section["key"], len(words), "aligned words", corrections, flush=True)


def tighten(source, destination):
    """Use a modest pitch-preserving adjustment to fit a seven-minute edit."""
    import subprocess

    entries = [(p, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(source.glob("*/timing.json"))]
    ratio = max(1, sum(s["count"] for _, s in entries) / (FPS * 417))
    if ratio > 1.12:
        raise ValueError(f"Re-edit the script before accelerating narration by {ratio - 1:.1%}")
    for path, section in entries:
        out = destination / section["key"]
        out.mkdir(parents=True, exist_ok=True)
        count = round(section["count"] / ratio)
        for beat in section["beats"]:
            stop = round((beat["frame"] + beat["count"]) / ratio)
            beat["frame"] = round(beat["frame"] / ratio)
            beat["count"] = stop - beat["frame"]
            beat["speech_start"] /= ratio
            beat["speech_end"] /= ratio
        section["count"] = count
        fit = f"atempo={ratio:.9f},apad,atrim=end_sample={count * SAMPLES_PER_FRAME}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path.parent / "voice.wav"), "-af", fit,
                        "-c:a", "pcm_s16le", str(out / "voice.wav")], check=True)
        (out / path.name).write_text(json.dumps(section, indent=2), encoding="utf-8")
    print(f"Assembly narration pace: {ratio:.3f}× recorded takes", flush=True)


if __name__ == "__main__":
    task, work, resource, *key = sys.argv[1:]
    if task == "record":
        prepare(Path(work), Path(resource), *key)
    elif task == "align":
        align(Path(work), Path(resource), *key)
    elif task == "tighten":
        tighten(Path(work), Path(resource))
    else:
        raise ValueError(task)
