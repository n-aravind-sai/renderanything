"""Mix frame-timed Foley separately from the score and the locked narration."""

from functools import lru_cache
import subprocess

import numpy as np

import master_audio
from short_audio import RATE, SFX_ROOT, add, cue_sound, soundtrack, write_wav


SCAN = "whooshes/whoosh-fast-soft.wav"
RESULT = "interface/click-latch-soft.wav"
WHEELS = ("foley/foley-plastic-slide.wav", "mechanical/mechanical-slider-light.wav",
          SCAN, "interface/click-latch-firm.wav", RESULT)
WINDOW = ("impacts/impact-light-hard.wav", "impacts/impact-light-soft.wav",
          "impacts/impact-light-hard.wav", "impacts/impact-light-soft.wav",
          "impacts/impact-light-hard.wav", "impacts/impact-light-soft.wav", SCAN,
          "impacts/impact-light-hard.wav")
ELEVATOR = ("whooshes/whoosh-medium-soft.wav", SCAN, "mechanical/mechanical-latch-light.wav",
            "interface/click-latch-medium.wav", "interface/click-latch-firm.wav",
            "mechanical/mechanical-latch-heavy.wav", "impacts/impact-medium-firm.wav")


@lru_cache(maxsize=24)
def recorded(sample, scan=False):
    source = SFX_ROOT / sample
    command = ["ffmpeg", "-v", "error", "-i", str(source), "-ac", "1", "-ar", str(RATE),
               "-af", "highpass=f=145,lowpass=f=3600", "-f", "f32le", "-"]
    pcm = np.frombuffer(subprocess.check_output(command), dtype="<f4")
    block = RATE // 200
    strength = np.max(np.abs(pcm[:len(pcm) // block * block].reshape(-1, block)), axis=1)
    begin = int(np.flatnonzero(strength > strength.max() * .12)[0]) * block
    length = round(RATE * (.29 if scan else .22))
    result = pcm[begin:begin + length].copy()
    result /= max(float(np.max(np.abs(result))), .001)
    fade = min(len(result) // 3, RATE // 35)
    result[-fade:] *= np.linspace(1, 0, fade)
    result[:48] *= np.linspace(0, 1, 48)
    return result


def effects(story, cues):
    slug = story["id"]
    samples = round(story["duration"] * RATE)
    foley = np.zeros((samples, 2))
    rng = np.random.default_rng(31)
    if slug == "rounded-airplane-windows":
        clips = WINDOW
        levels = (.20, .12, .19, .13, .24, .12, .15, .21)
    elif slug == "elevator-overspeed":
        clips = ELEVATOR
        levels = (.14, .15, .18, .21, .17, .27, .23)
        add(foley, .48, recorded("whooshes/whoosh-slow-soft.wav") * .14, -.12)
    else:
        clips = WHEELS
        levels = (.18, .20, .15, .19, .16)
    for (at, style, pitch, gain, pan), clip, level in zip(cues, clips, levels, strict=True):
        add(foley, at, recorded(clip, style == "rise") * level, pan)
        add(foley, at, cue_sound(style, pitch, rng) * (.13 * gain), pan)
    return foley


def blueprint_mix(story, cues, voice, work):
    score = work / "music.wav"
    soundtrack(story, score, ())
    samples = round(story["duration"] * RATE)
    transient = work / "foley.wav"
    write_wav(transient, effects(story, cues), RATE)
    combined = separate_mix(score, transient, voice, work, samples)
    return master_audio.master(combined, None, work, story["duration"])


def separate_mix(score, transient, voice, work, samples):
    speech_and_music = work / "speech-and-music.wav"
    master_audio.prepare_mix(score, voice, speech_and_music, samples)
    combined = work / "three-track-mix.wav"
    # Speech keys a light reduction on Foley alone. Music has its own stronger
    # duck, and the original voice take has no dynamics processing here.
    # Keep the sidechain open for effects after the last spoken word.
    graph = (f"[2:a]aresample={RATE},apad=whole_len={samples},atrim=end_sample={samples},"
             "highpass=f=180,lowpass=f=4200[voicekey];"
             "[1:a][voicekey]sidechaincompress=threshold=0.065:ratio=1.45:attack=12:release=95[fx];"
             "[0:a][fx]amix=inputs=2:duration=first:normalize=0[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(speech_and_music), "-i", str(transient),
                    "-i", str(voice), "-filter_complex", graph, "-map", "[out]", "-c:a", "pcm_f32le",
                    str(combined)], check=True)
    return combined
