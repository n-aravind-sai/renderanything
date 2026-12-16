"""Build the voice clock first and use it for captions, Foley and audio QA."""

from dataclasses import replace
import json
import math
import subprocess
import wave

import numpy as np

from blueprint_audio import reconcile, srt_time
from layout_constants import FPS
from narration import Narration, transcribe
from short_audio import RATE, add, soundtrack, write_wav
from blueprint_foley import recorded, separate_mix
from master_audio import master

VOICE_RATE = 24000
SAMPLES_PER_FRAME = VOICE_RATE // FPS
WINDOW = VOICE_RATE // 100
VOICE = "am_michael:0.65,bm_daniel:0.35"


def activity(samples, threshold):
    windows = np.pad(samples, (0, (-len(samples)) % WINDOW)).reshape(-1, WINDOW)
    return np.flatnonzero(np.sqrt(np.mean(windows ** 2, axis=1)) >= 10 ** (threshold / 20))


def blend(engine, voice):
    names, weights = [], []
    for item in voice.split(","):
        name, _, weight = item.strip().partition(":")
        names.append(name)
        weights.append(float(weight or "1"))
    if not all(math.isfinite(weight) and weight > 0 for weight in weights):
        raise ValueError(f"Invalid Kokoro voice weights in {voice!r}")
    return np.average([engine.get_voice_style(name) for name in names], axis=0, weights=weights).astype(np.float32)


def make_take(story, engine):
    settings = story["audio"]
    threshold = settings.get("trim_silence_db", -45)
    blend_cache = {}
    beats, pieces = [], []
    start = 0

    def record(text, voice, speed, beat_id):
        if voice not in blend_cache:
            blend_cache[voice] = blend(engine, voice)
        samples, rate = engine.create(text, voice=blend_cache[voice], speed=speed, lang="en-us", trim=False)
        if rate != VOICE_RATE:
            raise ValueError(f"Unexpected Kokoro sample rate {rate}")
        active = activity(samples, threshold)
        if not len(active):
            raise ValueError(f"{beat_id} has no audible speech")
        samples = samples[active[0] * WINDOW:(active[-1] + 1) * WINDOW].copy()
        peak = 10 ** (settings.get("vo_target_db", -4) / 20)
        samples *= min(4.0, peak / np.max(np.abs(samples)))
        fade = min(100, len(samples) // 2)
        samples[:fade] *= np.linspace(0, 1, fade)
        samples[-fade:] *= np.linspace(1, 0, fade)
        return samples

    for index, beat in enumerate(story["beats"]):
        voice = beat.get("voice_override") or settings.get("voice", VOICE)
        speed = beat.get("speed_override") or settings.get("speed", 1.12)
        turns = []
        if beat.get("dialogue"):
            clips, offset = [], 0
            for line in beat["dialogue"]:
                speaker = line["speaker"]
                spoken = record(line["text"], story.get("cast", {}).get(speaker, voice), speed, beat["id"])
                if clips:
                    gap = 3 * SAMPLES_PER_FRAME + (-offset % SAMPLES_PER_FRAME)
                    clips.append(np.zeros(gap, dtype=np.float32))
                    offset += gap
                mouth_signal = np.pad(spoken, (0, -len(spoken) % SAMPLES_PER_FRAME))
                level = np.sqrt(np.mean(mouth_signal.reshape(-1, SAMPLES_PER_FRAME) ** 2, axis=1))
                mouth = np.digitize(level, (.018, .075)).tolist()
                first = start + offset // SAMPLES_PER_FRAME
                turns.append({"speaker": speaker, "frame": first, "stop": first + len(mouth), "mouth": mouth})
                clips.append(spoken)
                offset += len(spoken)
            samples = np.concatenate(clips)
        else:
            samples = record(beat["narration"], voice, speed, beat["id"])
        final = index == len(story["beats"]) - 1
        pad = settings.get("tail_pad_sec", .06) if final else beat.get("pad_after_sec", .08)
        frames = math.ceil(max(beat["min_visual_sec"] * FPS, (len(samples) + pad * VOICE_RATE) / SAMPLES_PER_FRAME))
        stop = start + frames
        cues = [{**event, "time_ms": round((start + event["progress"] * frames) * 1000 / FPS),
                 "frame": start + round(event["progress"] * frames)}
                for event in beat.get("sfx_events", [])]
        locked = {**beat, "frame": start, "stop": stop,
                  "voice_end": start + len(samples) / SAMPLES_PER_FRAME, "sfx_events": cues}
        if turns:
            locked["turns"] = turns
        beats.append(locked)
        pieces.append(np.pad(samples, (0, frames * SAMPLES_PER_FRAME - len(samples))))
        start = stop
    locked = {**story, "beats": beats, "count": start, "duration": start / FPS}
    return fit_narration(locked, np.concatenate(pieces))


def fit_narration(locked, signal):
    """Tighten pauses without altering speech unless a legacy take explicitly requests a fit."""
    settings = locked['audio']
    target = settings.get('narration_target_sec')
    pause = settings.get('max_phrase_pause_sec')
    if target is None and pause is None:
        return locked, signal
    pause = .34 if pause is None else pause
    blocks = []
    for beat in locked['beats']:
        if beat.get('turns') or beat['min_visual_sec']:
            raise ValueError('Narration editing needs narrator-only beats with no fixed visual minimums')
        block = signal[beat['frame'] * SAMPLES_PER_FRAME:round(beat['voice_end'] * SAMPLES_PER_FRAME)]
        active = activity(block, settings.get('trim_silence_db', -45))
        joins = np.flatnonzero(np.diff(active) > round(pause * 100))
        chunks, previous = [], 0
        keep = round(pause * 40)
        for index in joins:
            left, right = active[index] + 1, active[index + 1]
            # Remove the quiet middle of a long pause, leaving both speech edges intact.
            chunks.append(block[previous:(left + keep) * WINDOW])
            previous = (right - keep) * WINDOW
        blocks.append(np.concatenate([*chunks, block[previous:]]))
    pads = [beat.get('pad_after_sec', .08) for beat in locked['beats'][:-1]] + [settings.get('tail_pad_sec', .06)]
    ratio = sum(map(len, blocks)) / (VOICE_RATE * (target - sum(pads))) if target else 1
    if not .80 <= ratio <= 1.20:
        raise ValueError('Narration timing needs a new take before fitting the episode')
    pieces, beats, start = [], [], 0
    for beat, block, pad in zip(locked['beats'], blocks, pads, strict=True):
        audio = block
        if target is not None:
            pcm = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ac', '1', '-ar', str(VOICE_RATE),
                                  '-i', 'pipe:0', '-af', f'atempo={ratio:.6f}', '-f', 'f32le', 'pipe:1'],
                                 input=block.astype('<f4').tobytes(), capture_output=True, check=True).stdout
            audio = np.frombuffer(pcm, dtype='<f4')
        active = activity(audio, settings.get('trim_silence_db', -45))
        audio = audio[active[0] * WINDOW:(active[-1] + 1) * WINDOW]
        frames = math.ceil((len(audio) + pad * VOICE_RATE) / SAMPLES_PER_FRAME)
        stop = start + frames
        cues = [{**event, 'time_ms': round((start + event['progress'] * frames) * 1000 / FPS),
                 'frame': start + round(event['progress'] * frames)} for event in beat['sfx_events']]
        beats.append({**beat, 'frame': start, 'stop': stop, 'voice_end': start + len(audio) / SAMPLES_PER_FRAME,
                      'sfx_events': cues})
        pieces.append(np.pad(audio, (0, frames * SAMPLES_PER_FRAME - len(audio))))
        start = stop
    return {**locked, 'beats': beats, 'count': start, 'duration': start / FPS}, np.concatenate(pieces)


def speaker_at(beat, frame):
    return next((turn for turn in beat.get("turns", ()) if turn["frame"] <= frame < turn["stop"]), None)


def check_silence(story, signal):
    threshold = story["audio"].get("trim_silence_db", -45)
    active = activity(signal, threshold)
    if not len(active):
        raise ValueError("The narration is below the silence threshold after mixing")
    tail = max(0, len(signal) / VOICE_RATE - (active[-1] + 1) * WINDOW / VOICE_RATE)
    if tail > .12:
        raise ValueError(f"Narration tail is {tail:.3f}s; maximum is 0.12s")
    boundaries = np.flatnonzero(np.diff(active) > 50)
    for boundary in boundaries:
        left = (active[boundary] + 1) * WINDOW / SAMPLES_PER_FRAME
        right = active[boundary + 1] * WINDOW / SAMPLES_PER_FRAME
        beat = next((beat for beat in story["beats"] if beat["frame"] <= left < beat["stop"]), None)
        if not beat or not beat.get("allow_pause", False) or right > beat["stop"] + FPS / 100:
            location = f" in {beat['id']}" if beat else ""
            raise ValueError(f"Narration gap of {(right - left) / FPS:.2f}s begins at {left / FPS:.2f}s{location}")
    return round(tail, 4)


class Captions(Narration):
    def __init__(self, words, story):
        super().__init__(words, FPS, story["count"])
        starts = {beat["frame"] for beat in story["beats"]}
        starts.update(turn["frame"] for beat in story["beats"] for turn in beat.get("turns", ()))
        pages, page = [], []
        for word in self.words:
            if page and (len(page) == 2 or page[-1].text.endswith((".", "!", "?")) or
                         word.start - page[-1].end > .20 * FPS or
                         any(page[0].start < start <= word.start for start in starts)):
                pages.append(tuple(page))
                page = []
            page.append(word)
        if page:
            pages.append(tuple(page))
        self.pages = pages
        self.starts = [page[0].start for page in pages]


def align(story, work, model, *, heard=None):
    if heard is None:
        heard = transcribe(work / "voice.wav", FPS, model)
    remaining = iter(heard)
    current = next(remaining, None)
    words, edits = [], []
    for beat in story["beats"]:
        within = []
        while current and current.start < beat["stop"]:
            within.append(current)
            current = next(remaining, None)
        expected = beat["narration"].split()
        if not within:
            raise ValueError(f"Whisper found no words in {beat['id']}")
        resolved, changes = reconcile(expected, within)
        changed = sum(max(len(before), len(after)) for before, after in changes)
        if changed > max(2, len(expected) * .30):
            raise ValueError(f"Review Whisper alignment for {beat['id']}: {changes}")
        edits.extend({"beat": beat["id"], "expected": before, "heard": after} for before, after in changes)
        last = min(beat["stop"], math.ceil(beat["voice_end"]))
        floor = beat["frame"]
        for index, word in enumerate(resolved):
            latest = last - (len(resolved) - index)
            if floor > latest:
                raise ValueError(f"{beat['id']} has too many words for its frame count")
            start = max(floor, min(latest, word.start))
            end = max(start + 1, min(last, word.end))
            words.append(replace(word, start=start, end=end))
            floor = start + 1
    if not words:
        raise ValueError("Whisper alignment returned no usable word timing")
    for index, following in enumerate(words[1:]):
        if words[index].end > following.start:
            words[index] = replace(words[index], end=following.start)
    captions = Captions(words, story)
    serial = [{"word": word.text, "start": word.start / FPS, "end": word.end / FPS} for word in words]
    (work / "words.json").write_text(json.dumps(serial, indent=2), encoding="utf-8")
    (work / "whisper-review.json").write_text(json.dumps(edits, indent=2), encoding="utf-8")
    subtitles = [f"{i}\n{srt_time(page[0].start)} --> {srt_time(max(word.end for word in page))}\n"
                 + " ".join(word.text for word in page)
                 for i, page in enumerate(captions.pages, 1)]
    (work / "captions.srt").write_text("\n\n".join(subtitles) + "\n", encoding="utf-8")
    return captions, len(edits)


def add_river_ambience(track, story, time):
    construction = next((beat for beat in story["beats"] if beat["scene"] == "stakes"), None)
    envelope = 1
    if construction is not None:
        enter, leave = construction["frame"] / FPS, construction["stop"] / FPS
        envelope = np.interp(time, (0, enter - .18, enter, leave, leave + .18), (1, 1, 0, 0, 1))
    white = np.random.default_rng(62).standard_normal(len(time), dtype=np.float32)
    water = np.convolve(np.pad(white, (30, 30), mode="wrap"), np.ones(61, dtype=np.float32) / 61,
                        mode="valid")
    water *= .055 * envelope * (1 + .20 * np.sin(2 * np.pi * round(story["duration"] * .75) * time / story["duration"]))
    track[:, 0] += water
    track[:, 1] += .81 * water + .19 * np.roll(water, 190)


def mix(story, work, voice):
    settings = story["audio"]
    score = work / "music.wav"
    soundtrack({"id": story["music"], "duration": story["duration"]}, score, ())
    with wave.open(str(score), "rb") as file:
        music = np.frombuffer(file.readframes(file.getnframes()), dtype="<i2").reshape(-1, 2) / 32768
    t = np.arange(len(music)) / RATE
    peak = np.max(np.abs(music))
    if peak:
        music *= 10 ** (settings.get("bgm_db", -26) / 20) / peak
    transient = np.zeros_like(music)
    if any(beat.get("setting") == "forest-dam" for beat in story["beats"]):
        add_river_ambience(transient, story, t)
    for beat in story["beats"]:
        if beat.get("transition_in") == "xray_scan_06s":
            scan = (beat.get('picture_frame', beat['frame']) + round(beat.get('transition_delay_sec', 0) * FPS)) / FPS
            music *= np.interp(t, (scan - .28, scan - .25, scan, scan + .14), (1, 0, 0, 1))[:, None]
        for event in beat["sfx_events"]:
            sample = recorded(event["kit"], scan=beat.get("transition_in") == "xray_scan_06s")
            gain = 10 ** (settings.get("sfx_db", -12) / 20) * event.get("gain", 1)
            add(transient, event["time_ms"] / 1000, sample * gain, event.get("pan", 0))
    write_wav(score, music, RATE)
    effects = work / "foley.wav"
    write_wav(effects, transient, RATE)
    combined = separate_mix(score, effects, voice, work, len(music))
    return master(combined, None, work, story["duration"])
