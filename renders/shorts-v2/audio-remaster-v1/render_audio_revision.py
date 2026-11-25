"""Remix three verified Motion LAB masters without decoding their picture for the edit."""

import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

import numpy as np


WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK.parents[2] / "video_workflows"))
import master_audio
from sound import RATE, add


MASTER_RATE = 4 * RATE
EPISODES = ("one-gear-flips-the-spin", "half-the-pull-same-load", "which-swing-turns-the-bolt")


def ffmpeg(*args, data=None):
    return subprocess.run(["ffmpeg", "-v", "error", "-xerror", *map(str, args)], input=data,
                          check=True, stdout=subprocess.PIPE).stdout


def decode(path, rate=RATE, channels=2, filters=None):
    filter_args = ("-af", filters) if filters else ()
    raw = ffmpeg("-i", path, "-map", "0:a:0", *filter_args, "-ar", rate, "-ac", channels, "-f", "f64le", "-")
    return np.frombuffer(raw, "<f8").reshape(-1, channels)


def write_pcm(path, samples, rate=RATE, filters=None):
    filter_args = ("-af", filters) if filters else ()
    ffmpeg("-y", "-f", "f64le", "-ar", rate, "-ac", 2, "-i", "-", *filter_args, "-c:a", "pcm_f32le", path,
           data=np.asarray(samples, dtype="<f8").tobytes())


def stream_hash(path, kind):
    return ffmpeg("-i", path, "-map", f"0:{kind}:0", "-c", "copy", "-f", "hash", "-hash", "sha256", "-").decode().strip()


class Foley:
    def __init__(self, duration):
        self.track = np.zeros((round(duration * RATE), 2))
        self.folder = WORK / "sfx"
        manifest = json.loads((self.folder / "kit.json").read_text(encoding="utf-8"))
        self.sync = {entry["id"]: entry["sync"]["at"] for entry in manifest["sounds"]}
        self.clips = {}
        self.cues = []

    def clip(self, filename, filters=None):
        key = (filename, filters)
        if key not in self.clips:
            self.clips[key] = decode(self.folder / filename, channels=1, filters=filters)[:, 0]
        return self.clips[key]

    def kit(self, name, time, peak, pan=0):
        clip = self.clip(f"{name}.wav")
        start = time - self.sync[name]
        clip = clip * (peak / np.max(np.abs(clip)))
        if start < 0:
            clip = clip[round(-start * RATE):]
            clip *= np.minimum(1, np.arange(len(clip)) / 96)
        add(self.track, max(start, 0), clip, pan)
        self.cues.append({"sound": name, "at": time})

    def tick(self, time, source_hit, peak, pan=0):
        sound = self.clip("ratchet-recording.mp3", "highpass=f=310,lowpass=f=7800")
        before, after = round(.004 * RATE), round(.031 * RATE)
        center = round(source_hit * RATE)
        clip = sound[center - before:center + after].copy()
        clip *= np.minimum(1, np.arange(len(clip)) / 48) * np.minimum(1, np.arange(len(clip), 0, -1) / 430)
        add(self.track, time - before / RATE, clip * (peak / np.max(np.abs(clip))), pan)
        self.cues.append({"sound": "recorded tool tick", "at": time})

    def movement(self, filename, at, duration, source_at, source_duration, rms, pan, filters):
        samples = self.clip(filename, filters)
        start = round(source_at * RATE)
        source = samples[start:start + round(source_duration * RATE)]
        length = round(duration * RATE)
        position = np.linspace(0, len(source) - 1, length)
        clip = np.interp(position, np.arange(len(source)), source)
        phase = np.linspace(0, 1, length)
        envelope = (4 * phase * (1 - phase)) ** 1.5
        trim = rms / np.sqrt(np.mean(clip ** 2))
        add(self.track, at, clip * envelope * trim, pan)
        self.cues.append({"sound": filename, "at": at, "length": duration})


def idler_effects(foley, cues):
    gear = "gear-recording.mp3"
    sweep = "highpass=f=165,lowpass=f=1850"
    foley.movement(gear, 0, 3.49, .81, 3.49, .038, -.1, sweep)
    foley.movement(gear, 4.05, 4.20, 5.04, 2.63, .025, 0, sweep)
    foley.movement(gear, 14.40, 3.75, 8.03, 3.75, .049, .10, sweep)
    _, contact, seat, _, first, second, _, *teeth = cues
    foley.kit("mechanical-latch-heavy", seat[0], .30, -.04)
    foley.kit("click-latch-firm", contact[0], .165, -.10)
    foley.kit("click-latch-firm", first[0], .142, -.18)
    foley.kit("mechanical-switch-light", second[0], .151, .14)
    hits = (.1491, .8019, 1.698, 2.4482, 3.1921, 4.7165)
    for index, (at, _, _, _, pan) in enumerate(teeth):
        foley.tick(at, hits[index % len(hits)], .091 if 4 <= at < 8.5 else .052, pan)


def pulley_effects(foley, cues):
    (tension, _, settle, attach, pull, _, stop) = [cue[0] for cue in cues]
    roller = "pulley-recording.mp3"
    slide = "rope-recording.mp3"
    roller_tone = "highpass=f=140,lowpass=f=2600"
    rope_tone = "highpass=f=240,lowpass=f=4200"
    foley.movement(roller, 0, 2.56, 1.54, 2.56, .051, .08, roller_tone)
    foley.movement(slide, .10, 2.35, .17, 2.13, .038, .12, rope_tone)
    foley.movement(roller, settle - 1.51, 1.51, 3.2, 1.51, .034, -.10, roller_tone)
    foley.movement(roller, pull, stop - pull, 13.05, 4.45, .060, .08, roller_tone)
    foley.movement(slide, pull + .12, stop - pull - .14, 4.62, 2.25, .053, .18, rope_tone)
    foley.kit("mechanical-latch-light", tension, .145, .12)
    foley.kit("impact-medium-firm", settle, .22, -.16)
    foley.kit("click-clip-firm", attach, .31, -.13)
    foley.kit("mechanical-latch-light", pull + .075, .15, .14)
    foley.kit("mechanical-latch-light", stop, .175, .08)


def ratchet_effects(foley, cues):
    samples = (.8372, 1.6424, 2.4911, 3.1921, 3.9557, 4.7553, 5.5496, 6.3094)
    for index, (at, _, pitch, _, pan) in enumerate(cues):
        if pitch == 1480:
            foley.tick(at, samples[index % len(samples)], .28 if 10 < at < 15 else .21, pan)
        elif pitch == 850:
            foley.kit("mechanical-switch-light", at, .32)
        else:
            foley.kit("mechanical-latch-light", at, .16 if at == 0 else .22, -.04)


EFFECTS = dict(zip(EPISODES, (idler_effects, pulley_effects, ratchet_effects)))


def lock_narration(work, baseline):
    archived = WORK / "original-masters" / f"{work.name}.mp4"
    voice = work / "narration.wav"
    if sha256(voice.read_bytes()).hexdigest() != baseline["narration_sha256"]:
        raise ValueError(f"Narration stem changed for {work.name}")
    # A difference after the last speech sample can result from AAC end padding.
    original = decode(archived)
    reproduced = decode(work / "mastered.m4a")
    speech = np.flatnonzero(np.abs(decode(voice, channels=1)[:, 0]) >= 10 ** (-64 / 20))
    speech_end = min(len(original), int(speech[-1]) + RATE // 4)
    if not np.array_equal(original[:speech_end], reproduced[:speech_end]):
        raise ValueError(f"Original narration could not be verified for {work.name}")

    premix = work / "voice-mix.wav"
    stats = master_audio.measure(premix)
    original_filter = (f"loudnorm=I=-14:TP=-2:LRA=11:measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
                       f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:linear=true")
    pre = decode(premix, MASTER_RATE)
    post = decode(premix, MASTER_RATE, filters=original_filter)
    # Recover the shared mastering gain from the before and after sample pairs.
    # Applying it to the narration alone preserves the original gain and limiter movement.
    energy = np.einsum("ij,ij->i", pre, pre)
    known = energy > 1e-12
    gain_points = np.einsum("ij,ij->i", pre, post)[known] / energy[known]
    gain = np.interp(np.arange(len(pre)), np.flatnonzero(known), gain_points)[:, None]
    if np.max(np.abs(pre * gain - post)) >= 1e-5:
        raise RuntimeError(f"Original mastering gain could not be recovered for {work.name}")

    silence = work / "empty-music.wav"
    speech_only = work / "speech-only.wav"
    write_pcm(silence, np.zeros((round(baseline["duration"] * RATE), 2)))
    master_audio.prepare_mix(silence, voice, speech_only, round(baseline["duration"] * RATE))
    dry = decode(speech_only, MASTER_RATE)
    return archived, dry, gain


def make_preview(work, narration, background):
    start, end = round(9.80 * MASTER_RATE), round(14.66 * MASTER_RATE)
    excerpt, backing = narration[start:end], background[start:end]
    orig, polished = work / "voice-a.wav", work / "voice-b.wav"
    source = work / "voice-excerpt.wav"
    write_pcm(source, excerpt, MASTER_RATE)
    filter_spec = ("acompressor=threshold=0.22:ratio=1.25:attack=14:release=95:makeup=1,"
                   "equalizer=f=6300:t=q:w=0.9:g=-1.6")
    alternate = decode(source, MASTER_RATE, filters=filter_spec)
    write_pcm(orig, excerpt + backing, MASTER_RATE)
    write_pcm(polished, alternate + backing, MASTER_RATE)
    lufs_a, _ = master_audio.levels(master_audio.measure(orig))
    lufs_b, _ = master_audio.levels(master_audio.measure(polished))
    level = 10 ** ((lufs_a - lufs_b) / 20)
    gap = np.zeros((MASTER_RATE // 2, 2))
    sample_length = len(excerpt)
    fade = np.minimum(1, np.arange(sample_length) / 960) * np.minimum(1, np.arange(sample_length, 0, -1) / 960)
    comparison = np.concatenate(((excerpt + backing) * fade[:, None], gap,
                                 (alternate + backing) * level * fade[:, None]))
    preview = WORK / "ratchet-voice-a-b.wav"
    ffmpeg("-y", "-f", "f64le", "-ar", MASTER_RATE, "-ac", 2, "-i", "-", "-ar", RATE, "-c:a", "pcm_s16le", preview,
           data=np.asarray(comparison, dtype="<f8").tobytes())


def finish_episode(name, *, design=None, destination=WORK, music_gain=.78):
    baseline_work = WORK / name
    work = destination / name
    work.mkdir(parents=True, exist_ok=True)
    baseline = json.loads((baseline_work / "baseline.json").read_text(encoding="utf-8"))
    duration = baseline["duration"]
    archived, voice, gain = lock_narration(baseline_work, baseline)
    foley = Foley(duration)
    (design or EFFECTS[name])(foley, baseline["cues"])
    write_pcm(work / "foley.wav", foley.track)
    write_pcm(work / "music-and-foley.wav", music_gain * decode(baseline_work / "music.wav") + foley.track)
    ducked = work / "ducked-mix.wav"
    master_audio.prepare_mix(work / "music-and-foley.wav", baseline_work / "narration.wav", ducked, round(duration * RATE))
    background = (decode(ducked, MASTER_RATE) - voice) * gain
    locked = voice * gain
    audio = work / "revised.m4a"
    for fx_level in (1.0, .88, .72, .55):
        mixed = locked + fx_level * background
        ffmpeg("-y", "-f", "f64le", "-ar", MASTER_RATE, "-ac", 2, "-i", "-", "-ar", RATE,
               "-c:a", "aac", "-b:a", "192k", audio, data=np.asarray(mixed, dtype="<f8").tobytes())
        loudness, peak = master_audio.levels(master_audio.measure(audio))
        if master_audio.meets_target(loudness, peak):
            break
    else:
        master_audio.report(loudness, peak)

    staged = destination / "revised-masters"
    staged.mkdir(exist_ok=True)
    target = staged / archived.name
    ffmpeg("-y", "-i", archived, "-i", audio, "-map", "0:v:0", "-map", "1:a:0",
           "-map_metadata", 0, "-c", "copy", "-movflags", "+faststart", target)
    if stream_hash(target, "v") != baseline["old_video_stream"]:
        raise RuntimeError(f"Picture changed in {name}")
    loudness, peak = master_audio.levels(master_audio.measure(target))
    master_audio.report(loudness, peak)
    details = {"lufs": loudness, "true_peak_dbtp": peak, "background_gain": fx_level, "cues": foley.cues,
               "video_stream": stream_hash(target, "v"), "sha256": sha256(target.read_bytes()).hexdigest()}
    (work / "revision.json").write_text(json.dumps(details, indent=2), encoding="utf-8")
    if name == "which-swing-turns-the-bolt" and destination == WORK:
        make_preview(work, locked, background * fx_level)
    print(f"{target.name} | picture stream identical | original narration gain kept | {loudness:.2f} LUFS", flush=True)


if __name__ == "__main__":
    for episode in sys.argv[1:] or EPISODES:
        finish_episode(episode)
