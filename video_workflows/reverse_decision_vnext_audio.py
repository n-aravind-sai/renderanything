"""Build a dialogue-free score from the same frame cues as the picture."""

from dataclasses import dataclass
import json
import math
from pathlib import Path
import subprocess

import numpy as np

import master_audio
from sound import RATE, add


KIT = Path(__file__).resolve().parents[1] / 'sfx-kit'


@dataclass(frozen=True)
class Foley:
    frame: int
    sound: str
    db: float
    pan: float = 0
    speed: float = 1


@dataclass(frozen=True)
class Note:
    frame: int
    pitch: int
    duration: int
    db: float
    voice: str = 'pluck'
    pan: float = 0


@dataclass(frozen=True)
class Motor:
    start: int
    end: int
    # Relative progress and rotor pitch in Hz. These knots describe the audible speed curve.
    pitch_curve: tuple[tuple[float, float], ...]


def gain(db):
    return 10 ** (db / 20)


def place_foley(stereo, cues, fps):
    entries = json.loads((KIT / 'sounds.json').read_text(encoding='utf-8'))['sounds']
    sounds = {Path(item['file']).stem: item for item in entries}
    decoded = {}
    for cue in cues:
        item = sounds[cue.sound]
        if cue.sound not in decoded:
            raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(KIT / item['file']),
                                           '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'])
            samples = np.frombuffer(raw, dtype=np.float32)
            decoded[cue.sound] = samples / np.max(np.abs(samples))
        samples = decoded[cue.sound]
        if cue.speed != 1:
            samples = np.interp(np.arange(0, len(samples), cue.speed), np.arange(len(samples)), samples)
        start = cue.frame / fps - item['sync']['at'] / cue.speed
        add(stereo, max(0, start), samples[round(max(0, -start) * RATE):] * gain(cue.db), cue.pan)


def play_notes(stereo, notes, fps):
    for note in notes:
        duration = note.duration / fps
        t = np.arange(round(duration * RATE)) / RATE
        phase = math.tau * 440 * 2 ** ((note.pitch - 69) / 12) * t
        if note.voice == 'chip':
            tone = np.sin(phase) + .28 * np.sin(3 * phase) + .12 * np.sin(5 * phase)
            envelope = (1 - t / duration) ** 1.4
        elif note.voice == 'bell':
            tone = np.sin(phase) + .23 * np.sin(2.01 * phase) * np.exp(-12 * t)
            envelope = (1 - t / duration) ** 1.1
        else:
            tone = np.sin(phase) + .27 * np.sin(2 * phase) * np.exp(-25 * t)
            envelope = (1 - t / duration) ** 2
        tone *= np.minimum(1, t / .006) * envelope
        add(stereo, note.frame / fps, tone * gain(note.db), note.pan)


def play_motor(stereo, motor, fps):
    duration = (motor.end - motor.start) / fps
    t = np.arange(round(duration * RATE)) / RATE
    progress = t / duration
    phase = math.tau * np.cumsum(np.interp(progress, *zip(*motor.pitch_curve))) / RATE
    harmonics = np.sin(phase) + .42 * np.sin(2 * phase) + .28 * np.sin(4 * phase)
    flutter = .81 + .19 * np.sin(phase / 8)
    envelope = np.minimum(1, t / .035) * np.minimum(1, (duration - t) / .075)
    add(stereo, motor.start / fps, harmonics * flutter * envelope * gain(-19), .23)


def mix_motion(work, total, fps, foley, notes, motors, punchline):
    stereo = np.zeros((round(total * RATE / fps), 2), dtype=np.float32)
    place_foley(stereo, foley, fps)
    play_notes(stereo, notes, fps)
    for motor in motors:
        play_motor(stereo, motor, fps)
    contact = round(punchline * RATE / fps)
    rest = contact - RATE // 4
    fade = RATE // 200
    stereo[rest - fade:rest] *= np.linspace(1, 0, fade)[:, None]
    stereo[rest:contact] = 0
    stereo[contact:contact + fade] *= np.linspace(0, 1, fade)[:, None]
    stereo[-fade:] *= np.linspace(1, 0, fade)[:, None]
    source = work / 'mix.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-i', '-',
                    '-c:a', 'pcm_f32le', str(source)], input=stereo.tobytes(), check=True)
    return master_audio.master(source, None, work, total / fps, control_foley=True)
