"""Time the Motion Labs blueprint batch from recorded speech."""

from dataclasses import replace
import difflib
import json
import math
from pathlib import Path
import re

import numpy as np

from blueprint_picture import FPS
from narration import Narration, Word, read_words, transcribe
from short_audio import write_wav


RATE = 24000
SAMPLES_PER_FRAME = RATE // FPS
VOICE = "af_heart"


def trim(signal):
    """Trim silence at the edges using a ten millisecond strength window."""
    step = RATE // 100
    windows = np.pad(signal, (0, (-len(signal)) % step)).reshape(-1, step)
    loud = np.flatnonzero(np.sqrt(np.mean(windows ** 2, axis=1)) >= 10 ** (-45 / 20))
    if not len(loud):
        raise ValueError("The narration take has no speech")
    return signal[loud[0] * step:min(len(signal), (loud[-1] + 1) * step)].copy()


def make_take(episode, engine, voice, speed):
    beats = []
    pieces = []
    frame = 0
    for index, beat in enumerate(episode["beats"]):
        samples, rate = engine.create(beat["narration"], voice=voice, speed=speed, lang="en-us", trim=False)
        if rate != RATE:
            raise ValueError(f"Unexpected Kokoro sample rate {rate}")
        samples = trim(samples)
        samples *= min(4.0, 10 ** (-4 / 20) / np.max(np.abs(samples)))
        fade = min(100, len(samples) // 2)
        samples[:fade] *= np.linspace(0, 1, fade)
        samples[-fade:] *= np.linspace(1, 0, fade)
        final = index + 1 == len(episode["beats"])
        pad = (.08 if final else .10) * RATE
        minimum = round(beat["min_visual_sec"] * FPS)
        count = max(minimum, math.ceil((len(samples) + pad) / SAMPLES_PER_FRAME))
        spoken_end = frame + len(samples) / SAMPLES_PER_FRAME
        gap = (frame + count - spoken_end) / FPS
        beats.append({**beat, "frame": frame, "voice_end": spoken_end, "pause_sec": round(gap, 4)})
        pieces.append(np.pad(samples, (0, count * SAMPLES_PER_FRAME - len(samples))))
        frame += count
    return {**episode, "beats": beats, "count": frame, "duration": frame / FPS, "speed": speed}, np.concatenate(pieces)


def create_takes(episodes, destination, assets):
    from kokoro_onnx import Kokoro

    engine = Kokoro(str(assets / "kokoro-v1.0.int8.onnx"), str(assets / "voices-v1.0.bin"))
    voice = engine.get_voice_style(VOICE)
    for episode in episodes:
        work = destination / episode["id"]
        work.mkdir(parents=True, exist_ok=True)
        for speed in (1.04, 1.08, 1.00, 1.12):
            locked, signal = make_take(episode, engine, voice, speed)
            if 35 <= locked["duration"] <= 42:
                break
        else:
            raise ValueError(f"{episode['id']} narration needs a script adjustment ({locked['duration']:.2f}s)")
        (work / "timing.json").write_text(json.dumps(locked, indent=2), encoding="utf-8")
        write_wav(work / "voice.wav", signal, RATE)
        print(episode["id"], locked["duration"], "seconds, starts", [b["frame"] for b in locked["beats"]],
              "gaps", [b["pause_sec"] for b in locked["beats"]], flush=True)


def normalized(word):
    return re.sub(r"[^\w']", "", word.casefold().replace("’", "'"))


def reconcile(expected, words):
    """Use authored spelling with matched Whisper times and bound any split word."""
    result = []
    edits = []
    matcher = difflib.SequenceMatcher(None, list(map(normalized, expected)),
                                      [normalized(word.text) for word in words], autojunk=False)
    for tag, a, b, c, d in matcher.get_opcodes():
        if tag == "equal" or (tag == "replace" and b - a == d - c):
            result.extend(replace(word, text=spelling) for spelling, word in zip(expected[a:b], words[c:d]))
            if tag == "replace":
                edits.append((expected[a:b], [word.text for word in words[c:d]]))
        elif tag == "replace" and d > c:
            left, right = words[c].start, words[d - 1].end
            for offset, spelling in enumerate(expected[a:b]):
                start = round(left + (right - left) * offset / (b - a))
                stop = round(left + (right - left) * (offset + 1) / (b - a))
                result.append(Word(spelling, start, max(start + 1, stop)))
            edits.append((expected[a:b], [word.text for word in words[c:d]]))
        elif tag == "delete":
            # Whisper occasionally merges a function word into the adjacent sound.
            left = words[c - 1].end if c else max(0, words[0].start - 4)
            right = max(left + b - a, words[c].start if c < len(words) else left + 4)
            for offset, spelling in enumerate(expected[a:b]):
                start = round(left + (right - left) * offset / (b - a))
                stop = round(left + (right - left) * (offset + 1) / (b - a))
                result.append(Word(spelling, start, max(start + 1, stop)))
            edits.append((expected[a:b], []))
        else:
            edits.append(([], [word.text for word in words[c:d]]))
    return result, edits


class BlueprintCaptions(Narration):
    def __init__(self, words, count):
        super().__init__(words, FPS, count)
        self.pages = []
        page = []
        for word in self.words:
            if page and (len(page) == 4 or page[-1].text.endswith(tuple(".?!")) or
                         word.start - page[-1].end > .25 * FPS):
                self.pages.append(tuple(page))
                page = []
            page.append(word)
        if page:
            self.pages.append(tuple(page))
        self.starts = [page[0].start for page in self.pages]


def srt_time(frame):
    ms = round(frame * 1000 / FPS)
    minutes, rest = divmod(ms, 60000)
    seconds, msec = divmod(rest, 1000)
    return f"00:{minutes:02d}:{seconds:02d},{msec:03d}"


def align(work, model):
    story = json.loads((work / "timing.json").read_text(encoding="utf-8"))
    heard = transcribe(work / "voice.wav", FPS, str(Path(model).resolve()))
    if not heard:
        raise ValueError(f"No spoken words found in {work.name}")
    expected = " ".join(beat["narration"] for beat in story["beats"]).split()
    words, changes = reconcile(expected, heard)
    assert [word.text for word in words] == expected
    serial = [{"word": word.text, "start": word.start / FPS, "end": word.end / FPS} for word in words]
    (work / "words.json").write_text(json.dumps(serial, indent=2), encoding="utf-8")
    (work / "whisper-review.json").write_text(json.dumps(changes, indent=2), encoding="utf-8")
    narration = BlueprintCaptions(read_words(work / "words.json", FPS), story["count"])
    subtitles = [f"{i}\n{srt_time(page[0].start)} --> {srt_time(page[-1].end)}\n"
                 + " ".join(word.text for word in page)
                 for i, page in enumerate(narration.pages, 1)]
    (work / f"{work.name}.srt").write_text("\n\n".join(subtitles) + "\n", encoding="utf-8")
    print(work.name, len(words), "timed words", changes, flush=True)
