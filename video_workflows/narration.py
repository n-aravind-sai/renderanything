"""Use one word clock for captions, optional beat boundaries, and accents."""

from bisect import bisect_right
from dataclasses import dataclass
from itertools import accumulate
import json
import math
import re
import subprocess

import numpy as np


@dataclass(frozen=True)
class Word:
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class Cue:
    frame: int
    until: int
    text: str
    accent: bool


def as_frame(seconds, fps):
    return math.floor(seconds * fps + .5)


def read_words(path, fps):
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(rows, dict):
        rows = rows.get("words")
    if not isinstance(rows, list):
        raise ValueError(f"{path}: expected a list of timed words")

    words = []
    previous = -1
    for index, row in enumerate(rows, 1):
        try:
            value = " ".join(row.get("text", row.get("w", row.get("word", ""))).split())
            if "startMs" in row:
                start, end = row["startMs"] / 1000, row["endMs"] / 1000
            elif "from" in row:
                start, end = row["from"] / fps, row["to"] / fps
            elif "s" in row:
                start, end = row["s"], row["e"]
            else:
                start, end = row["start"], row["end"]
            if not (value and math.isfinite(start) and math.isfinite(end) and 0 <= start <= end
                    and start >= previous):
                raise ValueError
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise ValueError(f"{path}: invalid timed word at entry {index}") from error
        previous = start
        first = as_frame(start, fps)
        words.append(Word(value, first, max(first + 1, as_frame(end, fps))))
    return words


def transcribe(path, fps, model_name):
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise ValueError("Install faster-whisper for automatic alignment or supply --words.") from error
    print(f"Aligning narration with Whisper ({model_name})", flush=True)
    try:
        model = WhisperModel(model_name, device="cpu", compute_type="int8", local_files_only=True)
        decoded = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", "16000",
                                  "-f", "f32le", "-"], check=True, capture_output=True)
        audio = np.frombuffer(decoded.stdout, dtype="<f4").copy()
        segments, _ = model.transcribe(audio, word_timestamps=True, vad_filter=True)
        words = []
        for segment in segments:
            for word in segment.words or []:
                value = " ".join(word.word.split())
                if value:
                    start = as_frame(max(0, word.start), fps)
                    words.append(Word(value, start, max(start + 1, as_frame(word.end, fps))))
        return sorted(words, key=lambda word: word.start)
    except subprocess.CalledProcessError as error:
        raise ValueError(f"Could not read narration {path.name}: {error.stderr.decode(errors='replace').strip()}") from error
    except (RuntimeError, OSError, ValueError) as error:
        raise ValueError(f"Whisper could not align {path.name}: {error}. Supply --words or a cached --whisper-model.") from error


def tokens(value):
    return re.findall(r"\w+(?:'\w+)*", value.casefold().replace("’", "'"))


class Narration:
    def __init__(self, words, fps, count):
        self.words = tuple(Word(word.text, word.start, min(word.end, count)) for word in words if word.start < count)
        self.fps = fps
        self.count = count
        self.cues = []
        pages = []
        current = []
        chars = 0
        for word in self.words:
            if current and (len(current) == 5 or chars + len(word.text) + 1 > 28
                            or word.start - current[-1].end > .42 * fps
                            or word.start - current[0].start >= 2.25 * fps):
                pages.append(tuple(current))
                current = []
                chars = 0
            chars += len(word.text) + bool(current)
            current.append(word)
        if current:
            pages.append(tuple(current))
        self.pages = pages
        self.starts = [page[0].start for page in pages]
        self.spoken = [(token, index) for index, word in enumerate(self.words) for token in tokens(word.text)]

    def word_frame(self, cue, field):
        if isinstance(cue, str):
            cue = {"phrase": cue}
        if not isinstance(cue, dict) or not isinstance(cue.get("phrase"), str) or not tokens(cue["phrase"]):
            raise ValueError(f"{field} needs a phrase or an object with phrase, occurrence and edge")
        phrase = tokens(cue["phrase"])
        edge = cue.get("edge", "start")
        occurrence = cue.get("occurrence")
        if edge not in ("start", "end") or (occurrence is not None and
                                             (type(occurrence) is not int or occurrence < 1)):
            raise ValueError(f"{field}: use edge 'start' or 'end' and a positive occurrence")
        matches = [i for i in range(len(self.spoken) - len(phrase) + 1)
                   if [token for token, _ in self.spoken[i:i + len(phrase)]] == phrase]
        if not matches or (occurrence is not None and occurrence > len(matches)):
            raise ValueError(f"{field}: phrase {cue['phrase']!r} was not found in the episode's timed words")
        if occurrence is None and len(matches) != 1:
            raise ValueError(f"{field}: phrase {cue['phrase']!r} appears {len(matches)} times. Set occurrence.")
        first = matches[(occurrence or 1) - 1]
        if edge == "start":
            return self.words[self.spoken[first][1]].start
        return self.words[self.spoken[first + len(phrase) - 1][1]].end

    def caption(self, frame):
        page = bisect_right(self.starts, frame) - 1
        if page < 0:
            return (), -1
        words = self.pages[page]
        if frame >= max(word.end for word in words) + round(.22 * self.fps):
            return (), -1
        active = -1
        for index in range(len(words) - 1, -1, -1):
            word = words[index]
            if word.start <= frame < word.end:
                active = index
                break
        return tuple(word.text for word in words), active

    def label(self, frame):
        return next((cue.text for cue in reversed(self.cues) if cue.text and cue.frame <= frame < cue.until), "")

    def apply(self, config):
        """Resolve author-selected timing before any picture or sound timeline is built."""
        beats = config.get("beats", [])
        if any("start_on" in beat or "peak_on" in beat for beat in beats):
            edges = [0.0, *accumulate(beat["seconds"] for beat in beats)]
            for index, beat in enumerate(beats):
                if "start_on" in beat:
                    edges[index] = self.word_frame(beat["start_on"], f"beat {index + 1} start_on") / self.fps
            if edges[0] != 0 or any(as_frame(left, self.fps) >= as_frame(right, self.fps)
                                    for left, right in zip(edges, edges[1:])):
                raise ValueError("Speech-timed beats must start at frame zero and leave at least one frame per beat")
            resolved = []
            for index, beat in enumerate(beats):
                start, end = edges[index:index + 2]
                resolved_beat = dict(beat, seconds=end - start)
                if "peak_on" in beat:
                    if config["kind"] != "effects":
                        raise ValueError("peak_on can only time a directed-effects beat")
                    at = self.word_frame(beat["peak_on"], f"beat {index + 1} peak_on")
                    first, last = as_frame(start, self.fps), as_frame(end, self.fps)
                    if not first <= at < last:
                        raise ValueError(f"beat {index + 1} peak_on must land within that beat")
                    resolved_beat["peak"] = (at - first) / (last - first)
                resolved.append(resolved_beat)
            config = dict(config, beats=resolved)
        if "end_on" in config:
            if config["kind"] != "studio":
                raise ValueError("end_on can only time a studio end card")
            config = dict(config, end_at=self.word_frame(config["end_on"], "end_on") / self.fps)
        word_cues = config.get("word_cues", [])
        if not isinstance(word_cues, list):
            raise ValueError("word_cues must be a list of cues")
        for index, cue in enumerate(word_cues, 1):
            field = f"word_cues entry {index}"
            if not isinstance(cue, dict) or "on" not in cue:
                raise ValueError(f"{field} needs an on phrase")
            frame = self.word_frame(cue["on"], field)
            label, accent, seconds = cue.get("text", ""), cue.get("accent", False), cue.get("seconds", 1)
            if not (isinstance(label, str) and isinstance(accent, bool) and (label.strip() or accent)
                    and isinstance(seconds, (int, float)) and math.isfinite(seconds) and seconds > 0
                    and frame < self.count):
                raise ValueError(f"{field} needs text or accent: true and must fit in the episode")
            until = min(self.count, frame + max(1, as_frame(seconds, self.fps)))
            self.cues.append(Cue(frame, until, " ".join(label.split()), accent))
        self.cues.sort(key=lambda cue: cue.frame)
        return config
