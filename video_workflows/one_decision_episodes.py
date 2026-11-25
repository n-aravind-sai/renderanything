"""Render the Quiet Chips and Five More Minutes comedy Shorts locally."""

import argparse
from functools import lru_cache
import math
from pathlib import Path
import tempfile

from PIL import Image, ImageDraw, ImageFont

import master_audio
from one_bad_decision import mix_foley
from one_bad_decision_comic import CHROME, draw_comic_pose, frames, hand_at, head_at, stroke_curve
from one_bad_decision_hybrid import EXPORT, FPS, GRID, GROUND, SIZE, between, foot_at, joint, ramp, rect
from one_bad_decision_illustrated_unlock import INK as COMIC_PALETTE
from render import encode, verify


SECONDS = 22
INK = '#302a38'
CREAM = '#f8e6b4'
GOLD = '#f1ba61'
ROOMMATE = {**COMIC_PALETTE, 'skin': '#e1a571', 'light_skin': '#f1c495', 'dark_skin': '#b37759',
            'hair': '#683e3b', 'hair_light': '#b26a4c'}


def panel(draw, box, fill, edge, shadow):
    x, y, w, h = box
    rect(draw, x + 2, y + 3, w, h, shadow)
    rect(draw, x, y, w, h, edge)
    rect(draw, x + 2, y + 2, w - 4, h - 4, fill)


def polygon(draw, points, color):
    draw.polygon([(round(x), round(y)) for x, y in points], fill=color)


@lru_cache(maxsize=2)
def room(bedroom):
    image = Image.new('RGB', GRID, '#aa8f85' if bedroom else '#c9b192')
    draw = ImageDraw.Draw(image)
    polygon(draw, [(0, 0), (120, 0), (76, 244), (0, 240)], '#c6aca0' if bedroom else '#e5c8a0')
    rect(draw, 0, 241, 180, 8, '#8f625d')
    rect(draw, 0, 249, 180, 71, '#af796d')
    for x in range(-20, 221, 24):
        draw.line((x, 249, (x - 90) * 1.4 + 90, 320), fill='#925f5d')
    for y in (261, 280, 304):
        draw.line((0, y + 4, 180, y - 4), fill='#986360')
    polygon(draw, [(20, 257), (146, 254), (166, 278), (9, 282)], '#7f6265')
    polygon(draw, [(21, 255), (143, 253), (161, 275), (9, 278)], '#a69b83')
    for y in range(258, 277, 4):
        draw.line((18, y, 151, y - 3), fill='#b8a88c')
    if bedroom:
        panel(draw, (98, 138, 73, 66), '#7ea0ac', '#664a51', '#87666b')
        panel(draw, (17, 219, 83, 31), '#7e6572', '#69505a', '#82565d')
        panel(draw, (16, 195, 20, 59), '#967168', '#71545b', '#98686a')
        rect(draw, 25, 224, 73, 8, '#d1b7ad')
        rect(draw, 100, 236, 26, 23, '#9b715c')
        rect(draw, 99, 234, 29, 4, '#d2a272')
        rect(draw, 103, 240, 20, 1, '#d2a272')
        rect(draw, 112, 244, 4, 2, GOLD)
    else:
        panel(draw, (99, 140, 56, 45), '#e3cd9f', '#8b6153', '#a57361')
        polygon(draw, [(104, 175), (120, 151), (135, 173), (142, 160), (149, 178)], '#77958a')
        rect(draw, 135, 147, 7, 7, '#d39061')
        panel(draw, (88, 207, 79, 42), '#719091', '#4d6872', '#836265')
        panel(draw, (92, 217, 72, 26), '#7ea3a2', '#5b797e', '#526c73')
        for x in (116, 141):
            rect(draw, x, 213, 1, 14, '#4d6a73')
        panel(draw, (86, 224, 13, 23), '#719195', '#526d75', '#79636a')
        panel(draw, (158, 225, 11, 22), '#719195', '#526d75', '#79636a')
        for x in (92, 160):
            rect(draw, x, 247, 5, 9, '#5c4850')
        rect(draw, 24, 202, 2, 39, '#916656')
        polygon(draw, [(14, 205), (19, 185), (32, 185), (37, 205)], '#e2bd79')
        rect(draw, 12, 205, 27, 2, '#ae8159')
        rect(draw, 18, 240, 14, 3, '#9d6c53')
    return image


def step_feet(x, distance):
    return foot_at(x, distance, 0), foot_at(x, distance, .5)


def standing(x):
    return (x - 6, GROUND), (x + 7, GROUND)


def chip(draw, x, y, angle=0):
    corners = [(-2.6, -1.7), (1.5, -2.8), (4, -.4), (2.4, 2.3), (-1.5, 2.0)]
    cs, sn = math.cos(angle), math.sin(angle)
    polygon(draw, [(x + a * cs - b * sn, y + a * sn + b * cs) for a, b in corners], '#e6ac5d')
    rect(draw, x - 1, y - 1, 2, 1, '#fce08a')


def crisps(draw, x, y, opened, stretch):
    top = y - 5 - stretch
    shape = [(x - 10 - stretch, top), (x + 10 + stretch, top + 1),
             (x + 8, y + 18), (x - 7, y + 19)]
    if opened:
        shape[0:2] = [(x - 12, top + 1), (x - 7, top + 4), (x - 4, top),
                      (x + 1, top + 3), (x + 5, top - 1), (x + 11, top + 2)]
    polygon(draw, [(a + 1, b + 1) for a, b in shape], INK)
    polygon(draw, shape, '#ba6850')
    rect(draw, x - 6, y + 5, 13, 8, '#e1a450')
    chip(draw, x, y + 8)
    if not opened:
        rect(draw, x - 7, top + 1, 14, 2, '#f7bf6a')


def cat(parts, x, y, time, direction=1):
    gait = math.sin(time * 13)
    parts.append(f'''<g transform="translate({x:.2f} {y:.2f}) scale({direction} 1)" stroke="{INK}" stroke-width=".82">
    <path d="M-6 1Q-12 1-12 {-8+gait:.2f}" fill="none" stroke="#614c72" stroke-width="1.9"/>
    <path d="M-5 1l{-gait:.2f} 4m9-3 {gait:.2f} 3" stroke="#3e334a" stroke-width="1.8"/>
    <ellipse cx="0" cy=".2" rx="7.8" ry="3.5" fill="#695576"/>
    <path d="M3-1.5 4-7 7-4.5q1.5-1 3.4 0L13-7l.4 5.3q2 4.3-4.8 4.4-5.8-.5-5.6-4.2Z" fill="#695576"/>
    <path d="M9-2.2l1.4-.1" stroke="#f1ce91" stroke-width=".75"/>
    </g>''')


def quiet_chips(t):
    scene = room(False).copy()
    props = Image.new('RGBA', GRID)
    draw = ImageDraw.Draw(props)
    parts = []
    wake = ramp(t, 16.20, 16.65)
    # The crinkle briefly tilts his head. The later bite wakes him fully.
    stir = ramp(t, 7.23, 7.81) * (1 - ramp(t, 8.12, 8.8))
    tilt = -62 + 62 * wake + 11 * stir
    sleep_x, sleep_y = 112 - 3 * wake, 239 - 21 * wake - 2 * stir
    panel(ImageDraw.Draw(scene), (94, 210, 24, 18), '#e0bb85', '#94775f', '#647c81')
    collar = sleep_y - 8
    parts.append(f'<path d="M{sleep_x-6:.2f} {collar:.2f}Q{sleep_x+7:.2f} {collar-6:.2f} '
                 f'{sleep_x+12:.2f} {collar+4:.2f}L{sleep_x+30:.2f} 232L{sleep_x+27:.2f} 242H{sleep_x-3:.2f}Z" '
                 f'fill="#a18461" stroke="{INK}" stroke-width=".9"/>')
    parts.append(f'<g transform="rotate({tilt:.2f} {sleep_x:.2f} {sleep_y-20:.2f})">'
                 + head_at(sleep_x, sleep_y, t, 7 if wake > .3 else 0,
                           asleep=wake < .3, colors=ROOMMATE) + '</g>')
    rect(draw, 111, 230 - 5 * wake, 48, 13 + 5 * wake, '#576f98')
    rect(draw, 114, 232 - 5 * wake, 40, 2, '#9db0bf')
    for x in (121, 134, 147):
        rect(draw, x, 234 - 4 * wake, 2, 8, '#7490ad')
    if t < 16.21:
        draw.text((119 + int(t * 2) % 4, 198 - int(t * 4) % 4), 'z', fill=CREAM)

    distance = 36 * ramp(t, 1.45, 4.64)
    x = 34 + distance - 5 * ramp(t, 16.2, 16.85) + 2.5 * ramp(t, 18.2, 18.9)
    y = 224 - 2 * abs(math.sin(distance * math.pi / 9)) + 2 * stir
    stretch = 2.6 * (ramp(t, 5.2, 7.28) - ramp(t, 7.29, 8.3)) + 4 * ramp(t, 9.1, 11.4)
    if t >= 11.4:
        stretch *= 1 - ramp(t, 11.4, 11.71)
    eating = None
    left = (x + 3 - stretch, y - .8)
    right = (x + 19 + stretch, y - 1)
    if t >= 13.6:
        bite = ramp(t, 14.35, 15.78) - ramp(t, 16.1, 16.55)
        right = between(right, (x + 15, y - 12), bite)
        if 14.35 <= t < 15.94:
            eating = (right[0] + 1, right[1] - 2)
    if 12.8 <= t < 15.05:
        cx = 4 + 37 * ramp(t, 12.8, 13.59) - 55 * ramp(t, 13.86, 14.99)
        carrying = t >= 13.81
        cat(parts, cx, 254, t)
        if carrying:
            chip(draw, cx + 15, 253)
    feet = step_feet(x, distance) if t < 4.65 else standing(70)
    left_hand, right_hand = draw_comic_pose(parts, draw, x, y, left, right, feet, t,
                                            6.6 if 11.4 <= t < 12.02 or t >= 16.2 and t < 17.45 else 12.8 if t > 17.45 else 0)
    crisps(draw, left_hand[0] + 9, left_hand[1] + 4, t >= 11.4, stretch)
    if eating:
        chip(draw, right_hand[0] + 2, right_hand[1] - 1, -.4)
    if t >= 11.4:
        elapsed = t - 11.4
        for index, dx in enumerate((-25, -9, 6, 21, 33, 42)):
            flight = min(1., elapsed / (1.0 + .12 * index))
            xx = 78 + dx * flight
            yy = 222 - (22 + 4 * index) * math.sin(math.pi * flight) + 34 * flight
            if index == 0 and t >= 13.81:
                continue
            chip(draw, xx, yy, index * .54 + flight * 4)
    if 11.36 <= t < 11.75:
        for dx, dy in ((-9, -9), (3, -16), (12, -10)):
            rect(draw, 79 + dx, 219 + dy, 2, 2, CREAM)
    crop = (16, 54, 168, 324) if t < 5.15 else (38, 76, 174, 318)
    if 12.62 <= t < 15.26 or t >= 19.25:
        crop = (0, 13, 171, 317)
    elif 15.26 <= t < 19.25:
        crop = (44, 103, 161, 311)
    crop = (crop[0], crop[1], crop[2], min(crop[3], 320))
    return scene, props, crop, ''.join(parts)


@lru_cache(maxsize=1)
def digits():
    return ImageFont.load_default(size=9)


def alarm(draw, time_label, ringing, t):
    jitter = round(math.sin(t * 52)) if ringing else 0
    x = 100 + jitter
    panel(draw, (x, 219, 27, 15), '#3a3043', '#745569', '#785361')
    draw.text((x + 2, 221), time_label, font=digits(), fill='#facd77')
    if ringing:
        rect(draw, x - 3, 219, 2, 4, GOLD)
        rect(draw, x + 28, 218, 2, 4, GOLD)


def street(scene, t, morning):
    draw = ImageDraw.Draw(scene)
    sky = '#dcac95' if morning else '#a3a4b7'
    rect(draw, 103, 143, 63, 55, sky)
    rect(draw, 103, 179, 63, 19, '#7d7d89')
    rect(draw, 103, 176, 63, 3, '#c3a19b')
    rect(draw, 148, 152, 2, 26, '#546973')
    rect(draw, 145, 151, 8, 5, '#517e86')
    if 10.7 <= t < 19.12:
        x = 70 + 43 * ramp(t, 10.72, 12.96) + 67 * ramp(t, 16.52, 18.92)
        # Clip the moving bus at the window mullions.
        bus = Image.new('RGB', (63, 23), (125, 125, 137))
        pen = ImageDraw.Draw(bus)
        x -= 103
        polygon(pen, [(x, 3), (x + 28, 3), (x + 35, 10), (x + 35, 18), (x, 18)], '#daa254')
        for offset in (3, 11, 19, 27):
            rect(pen, x + offset, 6, 5, 5, '#436778')
        for offset in (5, 27):
            rect(pen, x + offset, 16, 5, 5, INK)
            rect(pen, x + offset + 1, 17, 3, 3, '#a99784')
        rect(pen, x + 2, 12, 30, 2, CREAM)
        scene.paste(bus, (103, 175))
    rect(draw, 103, 192, 63, 2, '#c2a098')


def sock(draw, x, y, blue):
    shade = '#6b9baa' if blue else '#cd725c'
    polygon(draw, [(x-2, y-6), (x+3, y-6), (x+3, y), (x+7, y+1), (x+7, y+4), (x-2, y+4)], shade)
    rect(draw, x - 1, y - 5, 4, 1, CREAM)


def five_minutes(t):
    scene = room(True).copy()
    props = Image.new('RGBA', GRID)
    draw = ImageDraw.Draw(props)
    parts = []
    street(scene, t, t > 8.8)
    time_label = '07:00' if t < 5.69 else '07:05' if t < 8.8 else '07:30'
    alarm(draw, time_label, 0.2 < t < 3.55 or 10.9 < t < 12.32, t)

    if t < 12.38:
        wake = ramp(t, 11.98, 12.38)
        nx = 49 + 17 * wake
        ny = 241 - 18 * wake
        lean = -77 + 77 * wake
        parts.append(f'<path d="M{nx-6:.2f} {ny-8:.2f}Q{nx+4:.2f} {ny-13:.2f} '
                     f'{nx+10:.2f} {ny-5:.2f}L94 232 95 240 55 240Z" '
                     f'fill="#d26755" stroke="{INK}" stroke-width=".9"/>')
        parts.append(f'<g transform="rotate({lean:.2f} {nx:.2f} {ny-20:.2f})">'
                     + head_at(nx, ny, t, 6.7 if wake > .3 else 0, asleep=wake < .3) + '</g>')
        touch = ramp(t, 2.07, 3.56) - ramp(t, 3.69, 4.32)
        if touch:
            shoulder = (81, 230)
            elbow, palm = joint(shoulder, between((90, 226), (106, 218), touch), 14, 14, -1)
            parts.extend((stroke_curve(shoulder, elbow, palm, 5.4, '#d26755'), hand_at(palm, elbow)))
        panel(draw, (55, 227, 42, 17), '#758ba4', '#546781', '#876777')
    else:
        distance = 72 * ramp(t, 12.38, 17.55)
        hop = 8 * (ramp(t, 12.41, 12.75) - ramp(t, 12.76, 13.33))
        check = ramp(t, 14.26, 14.89) - ramp(t, 15.19, 15.66)
        x, y = 66 + distance, 224 + 7 * check - hop - 2 * abs(math.sin(distance * math.pi / 9))
        feet = step_feet(x, distance) if t < 17.56 else standing(x)
        reach = ramp(t, 16.8, 17.62) * (1 - ramp(t, 18.62, 19.53))
        left = (x - 1, y + 11)
        right = between((x + 11, y + 11), (x + 12, y - 20), reach)
        draw_comic_pose(parts, draw, x, y, left, right, feet, t, 6.8 if t < 13.1 or 17.52 < t < 19.41 else 13.4 if t > 19.41 else 0)
        if t >= 14.89:
            rect(draw, feet[0][0] - 3, feet[0][1] - 5, 7, 4, '#6598a6')
            rect(draw, feet[1][0] - 3, feet[1][1] - 5, 7, 4, '#cb765e')

    if t < 8.83:
        sock(draw, 137, 253, True)
    elif t < 11.58:
        travel = ramp(t, 9.11, 11.48)
        cx = 152 - 54 * travel
        cat(parts, cx, 255, t, -1)
        sock(draw, cx - 15, 253, True)
    if t < 14.89:
        sock(draw, 119, 253, True)
        sock(draw, 111, 253, False)
    crop = (11, 47, 163, 317) if t < 11.4 else (30, 51, 179, 316)
    if 3.13 <= t < 5.46 or 8.8 <= t < 10.73:
        crop = (48, 106, 166, 316)
    elif 17.1 <= t:
        crop = (72, 118, 180, 310)
    return scene, props, crop, ''.join(parts)


EPISODES = {
    'quiet-chips': (quiet_chips, ((0, 1.94, 'DON’T WAKE HIM.'), (19.43, 22, 'DID YOU SEE THE SNACK THIEF?')), (
        (.43, 'foley-paper-touch', .61), (3.2, 'impact-light-soft', .42), (4.25, 'impact-light-soft', .4),
        (6.38, 'foley-plastic-touch', .69), (7.25, 'props-page-turn', .87), (9.46, 'foley-plastic-slide', .64),
        (11.40, 'pop-medium-out', 1.15), (11.60, 'props-page-turn', .83), (12.47, 'impact-light-soft', .40),
        (15.91, 'props-scissors', .82), (15.93, 'foley-paper-touch', .60),
        (16.20, 'foley-fabric-touch', .56), (16.42, 'impact-light-firm', .58),
    )),
    'five-more-minutes': (five_minutes, ((0, 2.08, 'FIVE MORE MINUTES.'), (18.72, 19.72, 'MISSED IT.'),
                                        (19.72, 22, 'WHO TOOK THE OTHER SOCK?')), (
        (.25, 'props-shop-bell', .78), (1.25, 'props-shop-bell', .66), (2.28, 'props-shop-bell', .68),
        (3.55, 'click-tap-firm', .84), (5.72, 'time-clock', .56), (8.82, 'time-clock-fast', .64),
        (10.97, 'props-shop-bell', .84), (12.4, 'foley-fabric-touch', .76), (13.6, 'impact-light-firm', .60),
        (14.77, 'foley-fabric-touch', .53), (15.92, 'impact-light-soft', .48),
        (16.78, 'swish-medium', .68), (17.94, 'impact-light-soft', .46),
    )),
}


def render_episode(name, output, browser):
    shot, titles, sounds = EPISODES[name]
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        work = Path(folder)
        audio = work / 'foley.wav'
        cues = {str(i): entry[0] for i, entry in enumerate(sounds)}
        effects = [(str(i), effect, gain, 0) for i, (_, effect, gain) in enumerate(sounds)]
        mix_foley(audio, cues, effects, SECONDS)
        mix = master_audio.master(audio, None, work, SECONDS, control_foley=True)
        video = work / f'{name}.mp4'
        encode(video, mix, frames(work, browser, shot_at_time=shot, seconds=SECONDS, titles=titles), SIZE, EXPORT, FPS)
        verify(video, EXPORT, FPS, SECONDS * FPS)
        video.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', choices=EPISODES)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--browser', type=Path, default=CHROME)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    render_episode(args.episode, args.output.resolve(), args.browser)


if __name__ == '__main__':
    main()
