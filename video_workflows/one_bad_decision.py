"""Render the One Bad Decision paper-cutout pilot using local tools and assets."""

import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import master_audio
from render import encode, verify
from sound import RATE, add


SIZE = (450, 800)
EXPORT = (1080, 1920)
FPS = 24
SECONDS = 17
ROOT = Path(__file__).resolve().parents[1]
INK = '#352829'
CREAM = '#f4e4c0'
TEAL = '#307576'
CORAL = '#d86452'
GOLD = '#eeb449'
SKIN = '#b97051'

# The decisive sounds use the same clock as the action.
CUES = {
    'lift': 0.75, 'key': 3.5, 'snag': 5.5, 'tear': 7.5,
    'bounce': 8.25, 'catch': 10.5, 'slide': 10.75, 'latch': 12.5, 'handle': 14, 'last_orange': 15.8,
}


def ramp(t, start, end):
    fraction = min(1, max(0, (t - start) / (end - start)))
    return fraction * fraction * (3 - 2 * fraction)


def shift(points, x, y):
    return [(x + px, y + py) for px, py in points]


def cut(draw, points, fill, depth=4):
    draw.polygon(shift(points, 3, depth + 2), fill='#73504a')
    draw.polygon(shift(points, 1, depth), fill=INK)
    draw.polygon(points, fill=fill)


def oval(draw, x, y, rx, ry, color):
    draw.ellipse((x - rx, y - ry, x + rx, y + ry), fill=color)


def bar(draw, points, color, width):
    draw.line(points, fill=color, width=width, joint='curve')
    for x, y in points:
        oval(draw, x, y, width / 2, width / 2, color)


@lru_cache(maxsize=1)
def stage():
    image = Image.new('RGB', SIZE, '#e4bfa0')
    draw = ImageDraw.Draw(image)
    draw.polygon([(0, 0), (110, 0), (191, 658), (0, 725)], fill='#f4d9aa')
    draw.polygon([(450, 0), (397, 0), (353, 654), (450, 710)], fill='#c6957f')
    for x in (35, 64, 91):
        draw.line((x, 128, x, 658), fill='#e8cba4', width=2)
    draw.rectangle((0, 641, 450, 674), fill='#a85e4c')
    draw.rectangle((0, 641, 450, 649), fill='#f3cb99')
    draw.polygon([(0, 670), (450, 670), (450, 800), (0, 800)], fill='#b8715e')
    for x in range(-160, 650, 90):
        draw.line((225 + (x - 225) * .58, 673, x, 800), fill='#9d5e51', width=2)
    draw.line((0, 735, 450, 735), fill='#98594c', width=2)
    cut(draw, [(219, 655), (382, 655), (412, 700), (201, 700)], '#cba865', 3)
    for y in range(661, 696, 6):
        draw.line((224 - (y - 661) // 3, y, 382 + (y - 661) // 2, y), fill='#e3c47f', width=2)
    # A fixed paper picture makes the hallway recognizable between cuts.
    cut(draw, [(34, 263), (99, 254), (108, 329), (39, 337)], '#80544b')
    cut(draw, [(41, 270), (93, 263), (100, 322), (47, 329)], CREAM, 1)
    draw.polygon([(51, 317), (66, 291), (80, 310), (84, 300), (94, 315)], fill=TEAL)
    oval(draw, 84, 282, 6, 6, GOLD)
    return image


def door(draw, opening, interior_key, handle_twist=0):
    cut(draw, [(226, 658), (226, 254), (239, 232), (404, 232), (418, 255), (418, 658)], '#664745', 3)
    cut(draw, [(235, 654), (235, 258), (246, 243), (399, 243), (409, 259), (409, 654)], '#f0c99d', 2)
    draw.rectangle((246, 255, 398, 646), fill='#473832')
    if opening > 0:
        draw.polygon([(247, 608), (396, 585), (397, 648), (247, 648)], fill='#937050')
        draw.polygon([(250, 624), (348, 611), (379, 641), (250, 641)], fill='#c6a66c')
        if interior_key:
            key(draw, *interior_key, 6)
    edge = 249 + 85 * opening
    cut(draw, [(edge, 255 + 40 * opening), (396, 255), (396, 647), (edge, 646 - 16 * opening)], TEAL)
    for y, h in ((284, 133), (455, 147)):
        x = edge + 13
        top = y + 28 * opening
        draw.polygon([(x, top), (382, y), (382, y + h), (x, y + h - 10 * opening)], fill='#276366')
        draw.line((x + 2, top + 1, 382, y, 382, y + h), fill='#80aaa0', width=2)
    x = edge + 15
    y = 441 + 9 * opening
    oval(draw, x, y + 12, 7, 17, '#19484d')
    oval(draw, x, y + 11, 5, 14, '#bc935b')
    bar(draw, [(x, y), (x + 21, y + handle_twist)], '#efd18b', 6)
    oval(draw, x, y + 22, 2, 3, INK)
    return x, y


def orange(draw, x, y, size=11, angle=0):
    oval(draw, x + 2, y + 3, size, size, '#9e493e')
    oval(draw, x, y, size, size, '#ef8f35')
    oval(draw, x - size * .27, y - size * .28, size * .43, size * .33, '#f7ab52')
    dx, dy = np.cos(angle) * size * .8, np.sin(angle) * size * .8
    oval(draw, x + dx, y + dy, size * .26, size * .17, '#587e62')


def carton(draw, x, y, tilt=0):
    points = [(-30, 0), (-25, -12), (16, -12), (32, -3), (30, 9), (-26, 11)]
    cut(draw, [(x + px, y + py + tilt * px / 30) for px, py in points], '#a8b9a2')
    draw.line((x - 27, y - tilt, x + 29, y + tilt - 1), fill='#e2dfb9', width=3)
    for offset in (-17, -5, 7, 19):
        oval(draw, x + offset, y + 5 + tilt * offset / 30, 3, 3, '#739089')


def bag(draw, x, y, scale=1, *, torn=False, content='orange'):
    def coords(points):
        return [(x + px * scale, y + py * scale) for px, py in points]

    bar(draw, coords([(-17, -15), (-17, -38), (8, -37), (16, -14)]), '#a87548', max(2, round(5 * scale)))
    if content == 'orange':
        orange(draw, x + 10 * scale, y - 19 * scale, 13 * scale, -1.4)
        cut(draw, coords([(-25, -11), (-24, -43), (-12, -32), (-6, -44), (0, -26), (-4, -10)]), '#668462', 1)
    elif content == 'eggs':
        carton(draw, x - 2, y - 22 * scale, -3)
    shape = [(-33, -19), (30, -19), (25, 36), (-25, 39)]
    if torn:
        shape = [(-33, -19), (30, -19), (15, 2), (24, 6), (2, 13), (14, 20), (-4, 34), (-25, 39)]
    cut(draw, coords(shape), '#d4a56e')
    draw.polygon(coords([(-32, -17), (-17, -11), (-14, 34), (-24, 38)]), fill='#b88254')
    draw.line(coords([(-14, 32), (12, 29)]), fill='#ebc38e', width=2)


def key(draw, x, y, tilt=0):
    oval(draw, x + 1, y + 2, 8, 7, INK)
    oval(draw, x, y, 7, 6, GOLD)
    oval(draw, x, y, 3, 2, '#76563b')
    bar(draw, [(x + 5, y), (x + 19, y + tilt)], '#e9ba63', 4)
    draw.line((x + 15, y + tilt, x + 15, y + tilt + 4), fill='#e9ba63', width=3)


def puppet(draw, x, y, lean, pose, look, mood, blink, supporting_hand=None):
    """Place the character around a chest anchor."""
    seated = pose == 'sit'
    head_x = x + lean
    elbow = (x + 36, y + 17)
    if seated:
        legs = [[(x - 22, y + 62), (x - 41, y + 51), (x - 67, 675)],
                [(x + 15, y + 66), (x + 39, y + 45), (x + 49, 676)]]
    else:
        legs = [[(x - 19, y + 64), (x - 25, 610), (x - 29, 662)],
                [(x + 16, y + 65), (x + 31, 611), (x + 52, 662)]]
    for hip, knee, foot in legs:
        bar(draw, [hip, knee, foot], INK, 24)
        bar(draw, [(a - 2, b - 3) for a, b in (hip, knee, foot)], '#555254', 18)
        fx, fy = foot
        cut(draw, shift([(-11, -12), (10, -10), (24, -1), (22, 5), (-12, 5)], fx, fy), '#79534a', 2)
        draw.line((fx - 7, fy + 2, fx + 21, fy + 2), fill=CREAM, width=2)
    cut(draw, shift([(-30, -31), (22, -36), (37, -4), (33, 65), (-28, 74), (-42, 29)], x, y), CORAL)
    draw.polygon(shift([(-30, -31), (-13, -34), (-20, 67), (-28, 74), (-42, 29)], x, y), '#c05447')
    draw.line((x - 19, y + 59, x + 30, y + 54), fill='#ed8b67', width=2)
    cut(draw, shift([(-16, -53), (14, -52), (16, -28), (-15, -25)], head_x, y), '#995741', 1)
    hy = y - 77
    cut(draw, shift([(-45, -18), (-31, -49), (5, -55), (36, -35), (46, -8), (39, 27), (20, 48), (-15, 47), (-39, 28)], head_x, hy), SKIN)
    cut(draw, shift([(-47, -13), (-49, -38), (-39, -50), (-25, -50), (-22, -60), (0, -66), (21, -58), (27, -49), (43, -46), (47, -24), (28, -30), (14, -42), (-7, -30), (-24, -33), (-32, -7)], head_x, hy), '#362c33', 2)
    oval(draw, head_x - 42, hy + 11, 11, 12, '#cf8d66')
    oval(draw, head_x - 42, hy + 11, 4, 6, '#995743')
    for offset in (-13, 20):
        ex = head_x + offset
        if blink:
            draw.line((ex - 9, hy + 3, ex + 9, hy + 3), fill=INK, width=3)
        elif mood == 'flat':
            draw.rectangle((ex - 10, hy + 1, ex + 9, hy + 8), fill=CREAM)
            oval(draw, ex + 2 * look, hy + 4, 3, 4, INK)
        else:
            oval(draw, ex, hy + 1, 11, 13, CREAM)
            oval(draw, ex + 4 * look, hy + 3, 4, 6, INK)
            oval(draw, ex + 4 * look + 1, hy + 1, 1, 1, CREAM)
        angle = -4 if mood == 'strain' else 3
        bar(draw, [(ex - 10, hy - 16), (ex + 7, hy - 16 + angle)], INK, 5)
    cut(draw, shift([(6, 6), (13, 19), (3, 22), (-2, 16)], head_x, hy), '#cd8860', 1)
    if mood in ('strain', 'shock'):
        oval(draw, head_x + 9, hy + 33, 10, 6 if mood == 'strain' else 9, INK)
    else:
        dy = -3 if mood == 'smile' else 0
        draw.line((head_x - 2, hy + 32, head_x + 11, hy + 34, head_x + 23, hy + 30 + dy), fill=INK, width=3)
    hand = pose if isinstance(pose, tuple) else (x + 40, y + 41)
    other = supporting_hand or (x - 18, y + 36)
    for points in ([(x - 25, y - 12), (x - 46, y + 28), other], [(x + 20, y - 14), elbow, hand]):
        bar(draw, points, '#a65146', 19)
        bar(draw, [(a, b - 3) for a, b in points], '#db7259', 15)
        hx, hy = points[-1]
        oval(draw, hx, hy, 9, 8, '#cb8866')


@lru_cache(maxsize=1)
def paper_texture():
    rng = np.random.default_rng(193)
    w, h = SIZE
    yy, xx = np.ogrid[:h, :w]
    vignette = -19 * (((xx - 218) / w) ** 2 + ((yy - 386) / h) ** 2)
    return (rng.normal(0, 3, (h, w)) + vignette).astype(np.int16)[:, :, None]


@lru_cache(maxsize=1)
def opening_font():
    return ImageFont.truetype('arialbd.ttf', 41)


def frame_at(t):
    image = stage().copy()
    draw = ImageDraw.Draw(image)
    opening = ramp(t, 3.65, 5.35) * (1 - ramp(t, 11.25, CUES['latch']))
    interior_key = None
    if CUES['slide'] <= t < CUES['latch']:
        slide = ramp(t, CUES['slide'], 11.35)
        interior_key = (252 + 47 * slide, 644 - 22 * slide)
    knob_x, knob_y = door(draw, opening, interior_key,
                          8 * ramp(t, 13.95, 14.12) * (1 - ramp(t, 14.12, 14.42)))

    oval(draw, 163, 672, 103, 11, '#995b50')
    blink = t % 3.75 > 3.59
    if t < 2.65:
        dip = ramp(t, .15, CUES['lift']) * (1 - ramp(t, .86, 1.8))
        x, y = 128 + 13 * dip, 479 + 46 * dip
        pickup = ramp(t, CUES['lift'], 1.8)
        bx, by = 202 - 22 * pickup, 618 - 111 * pickup
        puppet(draw, x, y, 15 + 17 * dip, (bx + 2, by - 37), 1, 'smile', blink)
        bag(draw, x - 39, y + 55, .9)
        bag(draw, x + 6, y + 36, 1.05, content='eggs')
        bag(draw, bx, by, .9)
    elif t < CUES['tear']:
        reach = ramp(t, 2.65, CUES['key'])
        pull = ramp(t, CUES['snag'], CUES['tear'])
        x, y = 144 + 11 * opening - 15 * pull, 478 + 6 * pull
        hand = (x + 47 + (knob_x - 21 - x - 47) * reach, knob_y + 19)
        if t >= CUES['snag']:
            hand = (knob_x - 43 - 23 * pull, knob_y + 31)
        puppet(draw, x, y, 17 - 11 * pull, hand, 1, 'strain', blink)
        bag(draw, x - 33, y + 55, .93)
        bag(draw, x + 23, y + 44, .96, content='eggs')
        if t < 3.65:
            key(draw, hand[0] + 5, hand[1] + 1, -1)
        if t >= CUES['snag']:
            bar(draw, [(knob_x + 13, knob_y), (knob_x + 9, knob_y + 7), (knob_x - 26 - 23 * pull, knob_y + 34)], '#aa754d', 5)
            bag(draw, knob_x - 32 - 23 * pull, knob_y + 53, .85)
        else:
            bag(draw, x + 56, y + 65, .8)
    else:
        fall = ramp(t, CUES['tear'], CUES['catch'])
        settle = ramp(t, 12.75, 15)
        x, y = 142 + 30 * fall - 27 * settle, 484 + 72 * fall + 39 * settle
        catch_x, catch_y = 232 - 65 * settle, 618 + 14 * settle
        reach = ramp(t, 13.35, 14) * (1 - ramp(t, 14.12, 14.45))
        hand = (catch_x + 23 + (knob_x - catch_x - 23) * reach,
                catch_y + 3 + (knob_y - catch_y - 3) * reach)
        if t >= 14.45:
            hand = 'sit'
        supporting_hand = (catch_x - 26, catch_y + 6) if t >= CUES['catch'] else None
        puppet(draw, x, y, 13 + 19 * fall - 32 * settle, hand, 1 - settle,
               'shock' if t < 12.55 else 'flat', blink, supporting_hand)
        if t < 8.12:
            bag(draw, knob_x - 40, knob_y + 46, .8, torn=True, content=None)
        for i in range(3):
            spin = max(0, t - CUES['tear'] - i * .12)
            ox = max(-20, 279 - (43 + i * 18) * spin + 18 * i)
            oy = min(656 + i * 7, 492 + i * 5 + 215 * spin**2)
            if oy >= 650:
                oy -= 16 * abs(np.sin(spin * 15)) * np.exp(-3 * max(0, spin - .85))
            orange(draw, ox, oy, 10 + i * 2, spin * 6)
        if t >= 8.12:
            cut(draw, [(50, 652), (75, 629), (101, 649), (121, 641), (117, 672), (65, 677)], '#c49a65', 2)
        arrival = ramp(t, 8.45, CUES['catch'])
        carton(draw, 203 + (catch_x - 203) * arrival, 483 + (catch_y - 483) * arrival, 7 * np.sin(arrival * 3.14))
        if t >= 15.15:
            roll = ramp(t, 15.15, CUES['last_orange'])
            orange(draw, 280 - 78 * roll, 682, 11, -7 * roll)

    # Portrait crops create insert shots around the prop driving each beat.
    if 2.65 <= t < 5.45:
        box = (55, 188, 397, 796)
    elif 5.45 <= t < 8.70:
        box = (101, 239, 416, 799)
    elif t >= 15:
        box = (15, 318, 285, 798)
    else:
        box = (12, 104, 403, 799)
    image = image.transform(SIZE, Image.Transform.EXTENT, box, Image.Resampling.BICUBIC)
    if t < 1.75:
        draw = ImageDraw.Draw(image)
        cut(draw, [(57, 121), (262, 115), (265, 172), (55, 175)], CREAM, 3)
        draw.text((73, 122), 'ONE TRIP.', fill=INK, font=opening_font())
    pixels = np.clip(np.array(image, dtype=np.int16) + paper_texture(), 0, 255)
    return Image.fromarray(pixels.astype(np.uint8))


def frames():
    for index in range(0, SECONDS * FPS, 2):
        picture = frame_at(index / FPS)
        yield picture
        yield picture


def write_audio(path):
    effects = [
        ('lift', 'foley-paper-touch', 0.65, -.25),
        ('key', 'click-tap-medium', .75, .4),
        ('snag', 'foley-fabric-slide', .85, .35),
        ('tear', 'props-page-turn', 1.05, .2),
        ('bounce', 'impact-light-firm', .75, .2),
        ('bounce', 'impact-light-soft', .47, -.25, .16),
        ('bounce', 'impact-light-soft', .38, -.45, .31),
        ('catch', 'props-box-open', .62, -.10),
        ('slide', 'foley-card-slide', .90, .35),
        ('latch', 'props-book-close', 1.05, .35),
        ('handle', 'click-tap-firm', .52, .20),
        ('last_orange', 'impact-light-soft', .44, -.08),
    ]
    mix_foley(path, CUES, effects, SECONDS)


def mix_foley(path, cues, effects, seconds):
    kit = ROOT / 'sfx-kit'
    sounds = json.loads((kit / 'sounds.json').read_text(encoding='utf-8'))['sounds']
    by_name = {Path(item['file']).stem: item for item in sounds}
    stereo = np.zeros((round(seconds * RATE), 2), dtype=np.float32)
    for cue, name, gain, pan, *delay in effects:
        item = by_name[name]
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(kit / item['file']),
                                       '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'])
        time = max(0, cues[cue] + sum(delay) - item['sync']['at'])
        add(stereo, time, np.frombuffer(raw, np.float32) * gain, pan)
    # Soften isolated transients before loudness normalization, preserving the silent holds.
    stereo = .055 * np.tanh(stereo / .055)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-i', '-',
                    '-c:a', 'pcm_f32le', str(path)], input=stereo.tobytes(), check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--stills', type=float, nargs='+', help='Seconds to capture as PNGs in the output directory')
    args = parser.parse_args()
    if args.stills:
        args.output.mkdir(parents=True, exist_ok=True)
        for time in args.stills:
            frame_at(time).save(args.output / f'frame-{time:05.2f}.png')
        return
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as folder:
        scratch = Path(folder)
        audio = scratch / 'foley.wav'
        video = scratch / 'pilot.mp4'
        write_audio(audio)
        mix = master_audio.master(audio, None, scratch, SECONDS, control_foley=True)
        encode(video, mix, frames(), SIZE, EXPORT, FPS, scaling='lanczos')
        verify(video, EXPORT, FPS, SECONDS * FPS)
        video.replace(args.output)


if __name__ == '__main__':
    main()
