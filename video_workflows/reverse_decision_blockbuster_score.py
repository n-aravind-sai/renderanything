"""Chiptune and frame-synced Foley for the Blockbuster pilot."""

import math
from pathlib import Path
import subprocess

import numpy as np

import master_audio
from short_audio import write_wav
from sound import RATE, TAU, add


FX = Path(__file__).resolve().parent.parent / "sfx-kit" / "sounds"
FPS = 30


def samples(length):
    return np.arange(round(length * RATE)) / RATE


def kit(path):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(FX / path),
                                   "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"])
    wave = np.frombuffer(raw, dtype="<f4")
    return wave / max(.001, np.max(np.abs(wave)))


def chip(t, note, falloff):
    f = 440 * 2 ** ((note - 69) / 12)
    phase = TAU * f * t
    voice = .82*np.sin(phase) + .15*np.sin(phase*3) + .05*np.sin(phase*5)
    return voice * np.minimum(t*145, 1) * np.exp(-t*falloff)


def score(picture, folder, *, foley=None):
    seconds = picture.count / FPS
    start = [frame/FPS for frame in picture.starts]
    music = np.zeros((round(seconds*RATE), 2), np.float32)
    notes_t = samples(.58)
    bass_t = samples(.8)
    rng = np.random.default_rng(14)
    note_sets = ((57, 60, 64, 69, 55, 59, 62, 67), (60, 64, 67, 72, 57, 60, 64, 69))
    for phase, (first,last) in enumerate(((0,start[4]), (start[5], seconds))):
        for i, pos in enumerate(np.arange(first, last, .30)):
            pattern = note_sets[phase]
            note = pattern[(i*3 + i//8) % len(pattern)]
            add(music, pos, .084*chip(notes_t, note, 9), (-1)**i*.27)
            if i % 4 == 0:
                add(music, pos, .128*chip(bass_t, pattern[(i//4 % 2)*4]-12, 3.9))
            if i % 2:
                dust = rng.normal(0, .55, len(notes_t)) * np.exp(-75*notes_t)
                add(music, pos, .04*dust, .22)
    clock = samples(seconds)
    fade_out = np.clip((start[4]-clock)/.024, 0, 1)
    after = (clock >= start[5]).astype(np.float32)
    close = np.clip((seconds-clock)/.22, 0, 1)
    music *= ((fade_out + after) * close)[:,None]

    if foley is None:
        foley = blockbuster_foley(picture, start)
    hit = [
        (start[4]+.40, "interface/click-button-medium.wav", .31, 0),
        (start[4]+.8, "reverse-whooshes/reverse-whoosh-medium-strong.wav", .44, 0),
        (start[5]+.01, "notifications/notification-success-soft.wav", .19, 0),
        *foley,
    ]
    for position, path, gain, pan in hit:
        add(music, position, gain*kit(path), pan)

    # A braking capstan and a separate rising motor cue mark the two actions.
    stop_t = samples(.34)
    stop_phase = TAU * 81 * (1-np.exp(-10*stop_t))
    braking = .47*np.sin(stop_phase) + .12*rng.normal(0, .45, len(stop_t))
    add(music, start[4], braking * np.exp(-10*stop_t) * np.minimum(1, stop_t*600))
    tape_t = samples(1.70)
    tape_phase = TAU * (120*tape_t + 115*tape_t**2)
    gate = np.sin(math.pi * tape_t / 1.70)**.64
    chatter = .14*np.sin(tape_phase)*(1+.4*np.sin(TAU*18*tape_t))
    chatter += .25*rng.normal(0, .58, len(tape_t))
    add(music, start[4]+.8, chatter*gate)

    path = folder / "score.wav"
    write_wav(path, music, RATE)
    mastered = master_audio.master(path, folder / "voice.wav", folder, seconds)
    # Loudness normalization can pad its final block. Keep the mux within the
    # picture clock by dropping any AAC packets beyond the final frame.
    timed = folder / "timed.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mastered), "-t", f"{seconds:.8f}",
                    "-c:a", "copy", str(timed)], check=True)
    return timed


def blockbuster_foley(picture, start):
    event = picture.events
    return [
        (.04, "foley/foley-card-slide.wav", .19, -.24),
        (event["reject"]+.20, "foley/foley-card-slide.wav", .29, .22),
        (start[1]+.03, "interface/click-button-medium.wav", .13, .07),
        (start[2]+event["click"], "interface/click-mouse-medium.wav", .23, -.24),
        (start[2]+event["by_mail"]-.12, "foley/foley-paper-slide.wav", .22, .25),
        (start[2]+event["by_mail"]+.67, "shimmers/shimmer-short-soft.wav", .16, .2),
        (start[3]+event["shutter"]-.29, "mechanical/mechanical-slider-light.wav", .28, .06),
        (start[3]+event["shutter"]+.5, "impacts/impact-light-firm.wav", .33, 0),
        (start[5]+event["pilot_order"], "interface/click-mouse-medium.wav", .19, -.3),
        (start[5]+event["pilot_return"], "foley/foley-card-touch.wav", .28, .28),
        (start[5]+event["pilot_return"]+.48, "mechanical/mechanical-slider-light.wav", .27, .25),
        (start[6]+event["real_return"]+.85, "foley/foley-card-touch.wav", .25, .25),
        (start[7]+.08, "foley/foley-card-slide.wav", .19, -.35),
        (start[7]+.26, "foley/foley-card-slide.wav", .21, .33),
    ]
