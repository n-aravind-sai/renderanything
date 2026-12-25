"""Compose the piano-led score and place Foley on the picture clock."""

import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt


ROOT = Path(__file__).resolve().parent
KIT = ROOT.parents[1] / 'sfx-kit'
RATE = 48000
DURATION = json.loads((ROOT / 'timeline.json').read_text(encoding='utf8'))['seconds']
CATALOGUE = json.loads((KIT / 'sounds.json').read_text(encoding='utf8'))
RNG = np.random.default_rng(11042)


def collect_sounds(value):
    if isinstance(value, dict):
        if 'id' in value and 'sync' in value and 'timing' in value:
            yield value
        for child in value.values():
            yield from collect_sounds(child)
    elif isinstance(value, list):
        for child in value:
            yield from collect_sounds(child)


SOUNDS = {sound['id']: sound for sound in collect_sounds(CATALOGUE)}
FILES = {path.stem: path for path in (KIT / 'sounds').glob('*/*.wav')}
MIX = np.zeros((RATE * DURATION, 2), dtype=np.float32)


def add(at, sound, level=1.0, pan=0.0):
    start = round(at * RATE)
    if start < 0:
        sound = sound[-start:]
        start = 0
    length = min(len(sound), len(MIX) - start)
    if length <= 0:
        return
    if sound.ndim == 1:
        sound = np.stack((sound, sound), axis=1)
    gain = np.sqrt([1 - pan, 1 + pan]) * level
    MIX[start:start + length] += sound[:length] * gain


def effect(at, name, level, pan=0.0, speed=1.0):
    sound = SOUNDS[name]
    rate, samples = wavfile.read(FILES[name])
    assert rate == RATE
    pcm_scale = 2 ** (8 * samples.dtype.itemsize - 1)
    samples = samples.astype(np.float32) / pcm_scale
    if speed != 1.0:
        time = np.arange(0, len(samples), speed)
        original = np.arange(len(samples))
        if samples.ndim == 1:
            samples = np.interp(time, original, samples)
        else:
            samples = np.stack([np.interp(time, original, c) for c in samples.T], axis=1)
    add(at - sound['sync']['at'] / speed, samples, level, pan)


def note(start, pitch, length, gain, pan, voice='piano'):
    t = np.arange(round(RATE * length), dtype=np.float32) / RATE
    freq = 440 * 2 ** ((pitch - 69) / 12)
    cycle = 2 * np.pi * freq * t
    if voice == 'air':
        env = np.minimum(t / .75, 1) * np.minimum((length - t) / .92, 1)
        tone = .68 * np.sin(cycle) + .18 * np.sin(cycle * 1.003) + .10 * np.sin(cycle * 2.002 + .38)
        tone *= env ** 1.7 * (.91 + .09 * np.sin(2 * np.pi * 1.7 * t))
    else:
        attack = 1 - np.exp(-t / .008)
        release = np.minimum(np.maximum((length - t) / .23, 0), 1)
        tone = np.zeros_like(t)
        for h, amp, decay in [(1, .70, .95), (2, .20, .58), (3, .10, .33), (4, .046, .24), (6, .022, .15)]:
            drift = h * (1 + .00024 * h * h)
            partial = np.sin(cycle * drift) + .19 * np.sin(cycle * drift * 1.0015 + .12)
            tone += amp * partial * np.exp(-t / decay)
        hammer = RNG.uniform(-1, 1, len(t)).astype(np.float32) * np.exp(-t / .022) * .028
        tone = (tone + hammer) * attack * release
    add(start, tone, gain, pan)
    add(start + .117, tone, .095 * gain, -.41 - pan * .15)
    add(start + .183, tone, .078 * gain, .40 - pan * .15)


def room(start, duration, gain, low, high, seed):
    rng = np.random.default_rng(seed)
    chunk = round(RATE * duration)
    band = butter(2, [low, high], btype='bandpass', fs=RATE, output='sos')
    noise = sosfilt(band, rng.normal(0, 1, (chunk, 2)), axis=0).astype(np.float32)
    edge = round(min(duration / 4, 1.2) * RATE)
    fade = np.linspace(0, 1, edge, dtype=np.float32)[:, None]
    noise[:edge] *= fade
    noise[-edge:] *= fade[::-1]
    add(start, noise, gain)


def score():
    # Bass plus scale tones. The same four-note figure changes register as the model grows.
    d = (38, 57, 62, 64, 66, 69)
    bm = (35, 57, 59, 62, 66, 69)
    g = (43, 55, 59, 62, 66, 67)
    a = (45, 57, 59, 61, 64, 69)
    em = (40, 55, 59, 62, 64, 67)
    fsm = (42, 54, 57, 61, 64, 66)
    stages = [
        (0, 15, .18, [d, g, bm, a]),
        (15, 44, .25, [g, d, bm, em, g, d, a]),
        (44, 63, .14, [bm, em, bm, fsm, a]),
        (63, 104, .23, [d, bm, g, a, d, fsm, g, a]),
        (104, 156, .28, [d, g, bm, a, g, d, em, a]),
        (156, 188, .31, [bm, g, d, a, em, g, d, a]),
        (188, 232, .29, [d, g, d, bm, em, g, d, a]),
        (232, 252, .24, [g, d, bm, g, d]),
        (252, 260, .16, [g, d]),
    ]
    patterns = [((.18, 2), (1.34, 3), (2.04, 4), (3.05, 3)),
                ((.30, 1), (1.06, 2), (1.86, 4), (2.75, 5), (3.39, 4)),
                ((0, 2), (1.48, 4), (2.53, 5), (3.28, 3)),
                ((.15, 5), (1.00, 4), (2.08, 3), (3.44, 2))]
    for start, end, strength, chords in stages:
        for bar, stamp in enumerate(np.arange(start, end, 4.0)):
            chord = chords[bar % len(chords)]
            note(stamp + .04, chord[0], 3.65, .52 * strength, -.14)
            if start >= 104 or bar % 2 == 1:
                note(stamp + .31, chord[1] - 12, 3.35, .16 * strength, .15, voice='air')
                note(stamp + .53, chord[3], 3.23, .13 * strength, -.26, voice='air')
            for k, (offset, key) in enumerate(patterns[bar % len(patterns)]):
                if stamp + offset > end - .12:
                    continue
                if start in (0, 44, 252) and k == 2:
                    continue
                pitch = chord[key] + (12 if start in (156, 188) and k == 3 else 0)
                human = RNG.uniform(.88, 1.04)
                note(stamp + offset + .014 * (k % 3), pitch, 2.33,
                     strength * human * (.59 if k % 2 else .67), (-.22, .09, .24, -.07)[k % 4])
            if 104 <= start <= 188 and bar % 3 == 0:
                note(stamp + 2.42, chord[1], 1.4, .32 * strength, -.18)
    note(257.8, 62, 3.0, .10, .07)
    note(258.1, 66, 2.35, .07, -.17)
    note(258.4, 69, 2.15, .075, .19)


def foley():
    room(0, 5.2, .055, 38, 160, 101)
    room(3.2, 11.7, .019, 68, 340, 102)
    room(15, 18.7, .026, 90, 550, 103)
    room(50.9, 10.7, .056, 45, 310, 104)
    room(62.5, 24, .017, 95, 530, 105)
    room(198.9, 53, .020, 125, 710, 106)
    events = [
        (2.14, 'foley-fabric-slide', .48, .48, .92),
        (3.59, 'impact-light-firm', 1.17, .33, .91),
        (4.08, 'foley-fabric-touch', .43, .43, 1.00),
        (5.2, 'riser-2s-soft', .43, 0, 1.00),
        (17.4, 'foley-fabric-slide', .37, -.42, .82),
        (22.2, 'impact-light-soft', .42, -.23, 1.04),
        (28.2, 'foley-fabric-touch', .34, -.31, .90),
        (34.29, 'foley-wood-slide', .64, -.25, .82),
        (37.45, 'foley-wood-touch', .70, -.20, 1.03),
        (40.85, 'foley-wood-touch', .52, .36, .98),
        (44.1, 'props-box-open', .80, -.09, .87),
        (46.2, 'foley-wood-touch', .63, .12, .83),
        (47.0, 'foley-paper-touch', .45, -.17, .90),
        (54.18, 'mechanical-latch-heavy', .56, -.40, .91),
        (56.14, 'impact-light-soft', .55, .13, .91),
        (56.71, 'impact-light-soft', .52, .24, 1.08),
        (57.25, 'impact-light-soft', .48, .32, 1.00),
        (63.14, 'mechanical-switch-light', .68, -.39, 1.00),
        (70.20, 'foley-wood-touch', .68, .17, .96),
        (74.47, 'writing-pen-write', .58, -.15, .91),
        (77.85, 'writing-pen-write', .54, .29, 1.13),
        (80.21, 'foley-wood-slide', .61, .14, 1.13),
        (84.17, 'foley-paper-slide', .57, -.15, .93),
        (89.05, 'foley-wood-touch', .66, .15, .88),
        (96.75, 'impact-light-firm', 1.04, -.21, 1.00),
        (108.18, 'foley-card-slide', .49, -.25, .93),
        (114.30, 'foley-wood-touch', .46, .28, 1.11),
        (120.75, 'foley-wood-slide', .50, -.25, 1.00),
        (126.0, 'foley-card-slide', .63, .32, .82),
        (129.55, 'foley-wood-touch', .52, -.37, .93),
        (133.2, 'impact-light-firm', .62, .20, .89),
        (137.5, 'foley-paper-touch', .43, .09, 1.01),
        (145.87, 'whoosh-slow-soft', .35, .08, 1.00),
        (156.8, 'foley-fabric-slide', .51, .27, .93),
        (161.4, 'click-tap-soft', .75, .33, 1.00),
        (168.4, 'mechanical-shutter-light', .46, .19, 1.03),
        (175.56, 'phone-vibrate-hand', .56, .33, 1.00),
        (177.92, 'notification-message-in-soft', .62, -.18, 1.00),
        (179.31, 'notification-message-in-soft', .49, .29, 1.00),
        (183.7, 'notification-message-in-soft', .46, .04, 1.00),
        (187.42, 'props-box-open', .59, -.12, .89),
        (192.9, 'foley-wood-slide', .58, .16, .89),
        (197.7, 'impact-light-firm', .84, -.30, .95),
        (199.1, 'riser-2s-soft', .40, 0, 1.00),
        (206.2, 'impact-light-soft', .64, -.21, .94),
        (206.91, 'impact-light-soft', .59, -.04, 1.00),
        (207.61, 'impact-light-soft', .54, .16, .87),
        (213.9, 'foley-plastic-touch', .46, -.31, 1.06),
        (223.05, 'foley-fabric-touch', .47, -.22, .90),
        (233.9, 'foley-fabric-slide', .35, .28, .96),
        (245.15, 'impact-light-firm', .43, .08, .93),
    ]
    for event in events:
        effect(*event)


def main():
    score()
    foley()
    tail = round(1.5 * RATE)
    MIX[-tail:] *= np.linspace(1, 0, tail, dtype=np.float32)[:, None]
    MIX[:1440] *= np.linspace(0, 1, 1440, dtype=np.float32)[:, None]
    peak = np.max(np.abs(MIX))
    MIX[:] *= min(10 ** (5.15 / 20), .88 / peak)
    wavfile.write(ROOT / 'media' / 'mix.wav', RATE, np.round(MIX * 32767).astype(np.int16))
    print(f'Wrote original score and Foley: {DURATION:.2f}s, 48 kHz stereo, peak {np.max(np.abs(MIX)):.3f}.')


if __name__ == '__main__':
    main()
