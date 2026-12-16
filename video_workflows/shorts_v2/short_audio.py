"""Stereo music, frame-timed Foley, and local narration for Motion LAB Shorts."""

from functools import lru_cache
import math
import os
from pathlib import Path
import wave

import numpy as np

from sound import RATE, TAU, add
from pixel_experiments import MAGNET_CONTACTS, MAGNET_REPLAY_START


MUSIC = {
    "magnet-brake": (0.52, (45, 52, 57, 60, 43, 50, 55, 59)),
    "bottle-race": (0.46, (48, 55, 60, 64, 50, 57, 62, 65)),
    "backward-wheel": (0.50, (42, 54, 61, 57, 45, 52, 60, 57)),
    "ratchet": (0.68, (45, 52, 57, 60, 50, 57, 60, 55)),
    "idler-gear": (0.55, (43, 50, 55, 57, 46, 53, 58, 60)),
    "pulley-lift": (0.67, (45, 57, 52, 60, 48, 55, 60, 64)),
    "cone-roll": (0.58, (43, 50, 55, 53, 46, 53, 57, 55)),
    "paper-bridge": (0.71, (48, 55, 60, 55, 50, 57, 60, 62)),
    "fiber-bend": (0.94, (45, 52, 59, 57, 48, 55, 62, 59)),
    "car-wheel-speeds": (0.52, (45, 57, 52, 55, 45, 60, 52, 59)),
    "rounded-airplane-windows": (0.86, (50, 57, 64, 62, 48, 55, 62, 60)),
    "train-wheel-curve": (0.65, (43, 50, 43, 55, 46, 53, 46, 58)),
    "elevator-overspeed": (0.73, (45, 48, 43, 46, 41, 45, 43, 52)),
}

# Note attack, decay, overtone level, bed gain, bass gain.
MUSIC_VOICING = {
    "cone-roll": (33, 7.0, .11, .65, .063),
    "paper-bridge": (48, 9.4, .21, .56, .042),
    "fiber-bend": (9, 3.85, .12, .66, .047),
    "car-wheel-speeds": (36, 8.25, .18, .42, .033),
    "rounded-airplane-windows": (10, 3.70, .11, .42, .030),
    "train-wheel-curve": (46, 9.10, .15, .39, .041),
    "elevator-overspeed": (23, 6.25, .12, .40, .038),
}

# SFX Kit by Wyzowl (CC0). https://github.com/wyzowl/sfx-kit
# Source file, sync position in the source, optional excerpt start and end.
SFX_ROOT = Path(__file__).resolve().parents[2] / "sfx-kit" / "sounds"
SFX_CUES = {
    "coins": ("money/money-coin-stack.wav", 0, 0, .095),
    "coin-spill": ("money/money-coin-drop.wav", .010, 0, None),
    "paper-flex": ("foley/foley-paper-touch.wav", .022, 0, None),
    "slider": ("mechanical/mechanical-slider-light.wav", .424, .405, None),
    "cone-release": ("interface/click-latch-soft.wav", .011, 0, None),
    "cone-contact": ("foley/foley-wood-touch.wav", .012, 0, None),
    "optical": ("shimmers/shimmer-short-soft.wav", .012, 0, None),
}

# Time, character of the sound, starting pitch, gain, stereo position.
CUES = {
    "bottle-race": [(6.40, "bubble", 390, .38, .47), (12.40, "rise", 310, .12, .23),
                    (18.02, "metal", 360, .22, .21), (20.14, "metal", 500, .20, .21)],
    "backward-wheel": [(3.8, "thud", 360, .17, 0), (4.6, "thud", 420, .14, 0),
                        (5.4, "thud", 510, .14, 0), (8.3, "rise", 330, .18, -.3),
                        (12.85, "rise", 410, .19, .3), (18.15, "bell", 675, .25, .45),
                        (21.32, "bell", 805, .18, 0)],
}

MUSIC_DIPS = {
    "magnet-brake": ((0, 2.88, .14), (17.09, 20.13, .13)),
    "bottle-race": ((17.88, 21.91, .12),),
}


def magnet_cues():
    cues = [(7.05, "rise", 300, .12, 0), (12.40, "rise", 420, .13, .24)]
    for trial, (start, contacts) in enumerate(zip((0, MAGNET_REPLAY_START), MAGNET_CONTACTS)):
        for lane, contact in enumerate(contacts):
            # Match the first 30 fps frame that reads LANDED.
            at = math.ceil((start + contact) * 30 - 1e-8) / 30
            pan = (-.42, .42)[lane]
            pitch = ((204, 161), (219, 154))[trial][lane]
            if lane == 0:
                cues.append((at - .135, "fall", 610, .26, pan))
            cues.append((at, "landing", pitch, 1.21 if lane == 0 else .89, pan))
            if lane == 0:
                cues.append((at + .093, "metal", pitch * 2.2, .27, pan))
    return sorted(cues)


def write_wav(path, signal, rate):
    pcm = np.int16(np.clip(signal, -.99, .99) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1 if signal.ndim == 1 else signal.shape[1])
        output.setsampwidth(2)
        output.setframerate(rate)
        output.writeframes(pcm.tobytes())


def envelope(time, attack, decay):
    return np.minimum(1, time * attack) * np.exp(-time * decay)


@lru_cache(maxsize=len(SFX_CUES))
def kit_sound(style):
    source, sync, start, end = SFX_CUES[style]
    return read_kit_sample(source, start, end), sync - start


def read_kit_sample(source, start=0, end=None):
    with wave.open(str(SFX_ROOT / source), "rb") as track:
        if track.getsampwidth() != 3 or track.getframerate() != RATE:
            raise ValueError(f"Expected 24-bit, {RATE} Hz PCM for {source}")
        first = round(start * RATE)
        stop = round(end * RATE) if end is not None else track.getnframes()
        track.setpos(first)
        frames = track.readframes(stop - first)
        channels = track.getnchannels()

    octets = np.frombuffer(frames, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
    packed = octets[:, 0] | (octets[:, 1] << 8) | (octets[:, 2] << 16)
    signed = (packed << 8) >> 8
    # The kit's stereo files are centered. Collapse to mono before cue panning.
    samples = signed.reshape(-1, channels).mean(axis=1) / (1 << 23)
    fade = round(.004 * RATE)
    if start:
        samples[:fade] *= np.linspace(0, 1, fade)
    if end is not None:
        samples[-fade:] *= np.linspace(1, 0, fade)
    return samples


def cue_sound(style, pitch, rng):
    length = {"bell": .67, "thud": .20, "zap": .24, "rise": .32, "bubble": .19, "crunch": .33,
              "metal": .085, "fall": .135, "landing": .29, "glug": .24, "bite": .26, "catch": .18}[style]
    t = np.arange(round(length * RATE)) / RATE
    noise = rng.uniform(-1, 1, len(t))
    tone = np.sin(TAU * pitch * t)
    if style == "landing":
        body = (.51 * np.sin(TAU * pitch * (t - .96 * t**2)) +
                .27 * np.sin(TAU * pitch * 2.12 * t) * np.exp(-19 * t))
        rim = .30 * np.sin(TAU * pitch * 5.69 * t) * np.exp(-72 * t)
        crack = .29 * np.diff(noise, prepend=0) * np.exp(-130 * t)
        return (body + rim + crack) * envelope(t, 1600, 17)
    if style == "fall":
        glide = np.sin(TAU * pitch * (t - 2.03 * t**2))
        air = np.convolve(noise, np.ones(9) / 9, mode="same")
        return (.34 * glide + .55 * air) * np.sin(np.pi * t / length)**1.4
    if style == "glug":
        bloom = np.sin(TAU * pitch * (t - 1.8 * t**2))
        splash = np.convolve(noise, np.ones(5) / 5, mode="same")
        return (.57 * bloom + .66 * splash) * envelope(t, 240, 13)
    if style == "catch":
        shell = .68 * np.sin(TAU * pitch * (t - 1.5 * t**2))
        slap = .49 * np.convolve(noise, np.ones(7) / 7, mode="same") * np.exp(-54 * t)
        return (shell + .19 * np.sin(TAU * pitch * 3.29 * t) + slap) * envelope(t, 1050, 24)
    if style == "bite":
        crack = (.56 * tone + .38 * np.sin(TAU * pitch * 3.24 * t)) * envelope(t, 1900, 58)
        crumbs = np.convolve(noise, np.ones(5) / 5, mode="same")
        crumble = (.24 + .72 * np.cos(TAU * 28 * t)**6) * envelope(t, 650, 14)
        return crack + .91 * crumbs * crumble
    if style == "metal":
        return (.6 * noise + .40 * tone + .17 * np.sin(TAU * pitch * 2.69 * t)) * envelope(t, 1100, 68)
    if style == "bell":
        return (tone + .21 * np.sin(TAU * pitch * 2.52 * t) * np.exp(-10 * t)) * envelope(t, 115, 6.4)
    if style == "thud":
        return (.85 * np.sin(TAU * pitch * (t - 1.6 * t**2)) + .2 * noise) * envelope(t, 550, 24)
    if style == "zap":
        phrase = np.sin(TAU * (pitch * t - 500 * t**2)) + .29 * np.sin(TAU * (pitch * 1.5 * t + 800 * t**2))
        return phrase * envelope(t, 210, 15)
    if style == "rise":
        phrase = .44 * np.sin(TAU * (pitch * t + 430 * t**2)) + .30 * noise
        return phrase * np.sin(math.pi * t / length) ** 2
    if style == "bubble":
        return np.sin(TAU * (pitch * t + 1780 * t**2)) * envelope(t, 110, 22)
    texture = noise * (.39 + .6 * np.cos(TAU * 26 * t)**4)
    return (texture + .2 * np.sin(TAU * pitch * (t - .9 * t**2))) * envelope(t, 540, 9.5)


def fluid_sound(stereo, story_id, rng):
    t = np.arange(len(stereo)) / RATE
    if story_id == "bottle-race":
        gate = np.zeros_like(t)
        for start, end, gain in ((.40, 6.59, .58), (12.40, 18.02, .58), (20.14, 22, 1.0)):
            gate += gain * np.clip(np.minimum((t - start) / .045, (end - t) / .10), 0, 1)
        noise = rng.uniform(-1, 1, len(t))
        stream = .39 * np.convolve(noise, np.ones(7) / 7, mode="same") + .09 * noise
        fizz = stream * (.77 + .21 * np.sin(TAU * 24 * t)) * gate
        stereo[:, 1] += fizz
        stereo[:, 0] += .28 * fizz
        for start, stop, speed, gain in ((.40, 7.8, 1.82, .30), (7.8, 12.4, 2.4, .35),
                                         (18.02, 20.14, 2.4, .71)):
            for at in np.arange(start + .06 / speed, stop - .10, 1 / speed):
                add(stereo, at, cue_sound("glug", rng.uniform(185, 245), rng) * gain, -.33)


def soundtrack(story, file, cues=None):
    duration, story_id = story["duration"], story["id"]
    stereo = np.zeros((round(duration * RATE), 2))
    rng = np.random.default_rng(31)
    gap, notes = MUSIC[story_id]
    t = np.arange(round(1.3 * RATE)) / RATE
    base_gain = .64 if story_id in {"ratchet", "idler-gear", "pulley-lift"} else 1
    attack, decay, overtone, music_gain, bass_gain = MUSIC_VOICING.get(
        story_id, (24, 5.35, .24, base_gain, .072)
    )
    beat_env = envelope(t, attack, decay)
    for index, at in enumerate(np.arange(.18, duration - .28, gap)):
        pitch = 440 * 2 ** ((notes[index % len(notes)] - 69) / 12)
        note = (np.sin(TAU * pitch * t) + overtone * np.sin(TAU * pitch * 2.002 * t)) * beat_env
        add(stereo, at, note * music_gain * (.074 if index % 2 else .101), .19 if index % 2 else -.17)
        if index % 4 == 0:
            sub = np.sin(TAU * pitch * .5 * t) * envelope(t, 18, 5)
            add(stereo, at, sub * bass_gain)
    clock = np.arange(len(stereo)) / RATE
    for start, end, gain in MUSIC_DIPS.get(story_id, ()):
        stereo *= np.interp(clock, (start - .095, start, end, end + .20), (1, gain, gain, 1))[:, None]
    beats = story.get("beats", ())
    if len(beats) > 2 and beats[2].get("title") == "X-RAY MODE" and "frame" in beats[2]:
        scan = beats[2]["frame"] / 30
        silence = scan - beats[2].get("mute_bgm_pre_sec", .30)
        stereo *= np.interp(clock, (silence - .055, silence, scan, scan + .135), (1, 0, 0, 1))[:, None]
    fluid_sound(stereo, story_id, rng)
    if cues is None:
        cues = magnet_cues() if story_id == "magnet-brake" else CUES.get(story_id, ())
    for at, style, pitch, gain, pan in cues:
        if style in SFX_CUES:
            samples, lead = kit_sound(style)
            start = round((at - lead) * RATE)
            add(stereo, max(0, start) / RATE, samples[max(0, -start):] * gain, pan)
        else:
            add(stereo, at, cue_sound(style, pitch, rng) * gain, pan)
    fade = round(.24 * RATE)
    stereo[:1800] *= np.linspace(0, 1, 1800)[:, None]
    stereo[-fade:] *= np.linspace(1, 0, fade)[:, None]
    peak = np.max(np.abs(stereo))
    if peak > .96:
        stereo *= .96 / peak
    write_wav(file, stereo, RATE)


def narrate(story, file, assets):
    from kokoro_onnx import Kokoro

    model = assets / "kokoro-v1.0.int8.onnx"
    voices = assets / "voices-v1.0.bin"
    if not model.is_file() or not voices.is_file():
        raise FileNotFoundError(f"Kokoro ONNX model and voice bank are required in {assets}")
    engine = Kokoro(str(model), str(voices))
    beats = story["beats"]
    rate = 24000
    audio = np.zeros(round(story["duration"] * rate))
    for index, beat in enumerate(beats):
        start = beat["start"] + (.13 if index == 0 else .16)
        end = beats[index + 1]["start"] if index + 1 < len(beats) else story["duration"]
        limit = beat.get("voice_until", end)
        if not start < limit <= end:
            raise ValueError(f"voice_until must fall within the narration beat at {beat['start']:.2f}s")
        needed = limit - start - (.06 if "voice_until" in beat else .14)
        if needed <= 0:
            raise ValueError(f"No space before voice_until at {beat['start']:.2f}s")
        line = beat["voice"]
        samples, actual_rate = engine.create(line, voice="af_heart", speed=1.08, lang="en-us")
        if actual_rate != rate:
            raise ValueError(f"Unexpected narration sample rate {actual_rate}")
        if len(samples) / rate > needed:
            speed = min(1.35, 1.08 * len(samples) / (rate * needed) * 1.04)
            samples, _ = engine.create(line, voice="af_heart", speed=speed, lang="en-us")
        if len(samples) / rate > needed:
            raise ValueError(f"Narration overruns the {beat['start']:.2f}s beat: {line}")
        samples = samples * (.77 / max(.72, float(np.max(np.abs(samples)))))
        fade = min(120, len(samples) // 2)
        samples[:fade] *= np.linspace(0, 1, fade)
        samples[-fade:] *= np.linspace(1, 0, fade)
        position = round(start * rate)
        audio[position:position + len(samples)] = samples
        print(f"Voice {start:.2f}–{start + len(samples) / rate:.2f}s: {line}", flush=True)
    write_wav(file, audio, rate)


def default_voice_assets():
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "RenderAnything" / "kokoro"
