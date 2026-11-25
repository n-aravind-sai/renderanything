"""Render the 22-second grocery short with inked characters and pixel scenery."""

import argparse
from bisect import bisect_right
import math
from pathlib import Path
import subprocess
import tempfile

from PIL import Image

import master_audio
from one_bad_decision_hybrid import (
    CUES, EXPORT, FPS, GRID, GROUND, PAPER, SIZE, between, caption, joint,
    orange, ramp, rect, scene_at, write_audio,
)
from one_bad_decision_illustrated_unlock import INK
from render import encode, verify


SECONDS = 22
CHROME = Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
PIXEL = Image.Resampling.NEAREST
LINE = INK['line']
TIMING = (
    (0, 0), (1.10, 1.54), (3.79, 4.62), (4.42, 5.56), (5.52, 7.09),
    (6.85, 9.02), (8.04, 10.53), (8.54, 11.39), (9.14, 12.14),
    (10.65, 14.21), (11.10, 14.79), (12.77, 17.08), (14.25, 19.61), (16, SECONDS),
)
BASE_BEATS, COMIC_BEATS = zip(*TIMING)
TOP, BOTTOM = 153, 277
CELL_W, CELL_H = SIZE[0], (BOTTOM - TOP) * PAPER
ATLAS_COLUMNS, ATLAS_ROWS = 5, 8
TITLES = ((0, 1.73, 'ALL IN ONE TRIP.'), (19.61, SECONDS, 'DID YOU SPOT THE THIEF?'))


def map_time(value, starts, ends):
    index = min(len(starts) - 2, max(0, bisect_right(starts, value) - 1))
    progress = (value - starts[index]) / (starts[index + 1] - starts[index])
    return ends[index] + progress * (ends[index + 1] - ends[index])


def point(p):
    return f'{p[0]:.3f},{p[1]:.3f}'


def stroke_curve(start, bend, finish, width, color):
    enter = between(start, bend, .76)
    leave = between(bend, finish, .23)
    route = f'M{point(start)} L{point(enter)} Q{point(bend)} {point(leave)} L{point(finish)}'
    return (f'<path d="{route}" fill="none" stroke="{LINE}" stroke-width="{width + 1.6}"/>'
            f'<path d="{route}" fill="none" stroke="{color}" stroke-width="{width}"/>')


def hand_at(wrist, elbow):
    angle = math.degrees(math.atan2(wrist[1] - elbow[1], wrist[0] - elbow[0]))
    x, y = wrist
    return f'''<g transform="translate({x:.3f} {y:.3f}) rotate({angle:.3f})">
    <path d="M-2.9-2.4Q-.6-4.1 1.3-3.2L3.7-1.1Q5.1.8 3.5 2.7L.2 3.2Q-3 2.8-3.5.7Z" fill="{INK['skin']}" stroke="{LINE}" stroke-width=".71"/>
    <path d="M.2-1.7Q2-1.9 2.9-.6M1.1 1.3l1.9.3" stroke="{INK['dark_skin']}" stroke-width=".49" fill="none"/>
    </g>'''


def leg_at(start, desired, color):
    knee, foot = joint(start, desired, 13, 13, -1)
    ankle_x, ankle_y = foot
    flex = max(0., GROUND - ankle_y)
    shoe_angle = -min(13, flex * 2.5)
    return stroke_curve(start, knee, foot, 6.45, color) + f'''
    <g transform="translate({ankle_x:.3f} {ankle_y:.3f}) rotate({shoe_angle:.3f})" stroke="{LINE}" stroke-width=".78">
      <path d="M-4.4-3.1Q-1.7-3.9 1.7-2.5L6.2-1.4Q8.4-.7 8.3 1.6L-4.7 2.1Q-5.4-.4-4.4-3.1Z" fill="{INK['hair_light']}"/>
      <path d="M-4.8 1.25L8.27.9v1.15L-4.6 2.5Z" fill="{INK['cream']}" stroke-width=".58"/>
      <path d="m2.0-1.55 2 .4m-.87-1.06 1.65.43" stroke="{INK['cream']}" stroke-width=".56"/>
    </g>'''


def head_at(x, y, time, legacy, *, asleep=False, colors=INK, clean_nose=False, look_down=0):
    c = colors
    turn = ramp(legacy, 12.55, 13.12) - ramp(legacy, 13.68, 14.18)
    deadpan = ramp(legacy, 13.68, 14.34)
    lean = -5.2 * (ramp(legacy, 3.72, 4.4) - ramp(legacy, 4.49, 5.14))
    lean += 6.5 * (ramp(legacy, 6.83, 7.67) - ramp(legacy, 8.48, 9.0)) + 9 * turn - 4.5 * deadpan + 13 * look_down
    tilt = -2 * (ramp(legacy, 5.48, 5.82) - ramp(legacy, 5.96, 6.34))
    elevation = -.9 * math.sin(time * 5.2) * ramp(legacy, 14.0, 14.3)
    pupils = 2.2 - 4 * deadpan + 1.2 * turn
    pupil_y = .3 + 2.4 * turn + 3.3 * look_down
    squint = .22 * (ramp(legacy, 4.15, 4.38) - ramp(legacy, 4.49, 4.66)) + .28 * deadpan
    blink = asleep or any(abs(time - moment) < .085 for moment in (1.18, 4.71, 6.84, 12.47, 16.92, 18.40, 20.66))
    mouth = ('M148 364Q156 358 164 364Q162 373 155 371Q149 369 148 364Z' if 5.53 <= legacy < 8.06
             else 'M147 365Q154 368 166 364' if legacy < 11.16
             else 'M148 368Q155 363 165 367')
    if legacy < 5.5:
        brow = 'M129 325q8-9 20-6m5 2q8-4 15 1'
    elif legacy < 8.08:
        brow = 'M128 324q8-12 20-8m6 4q8-10 16-4'
    else:
        brow = 'M129 325q9-5 20-2m5 1q7-6 15-3'
    eyes = []
    for cx, rx, height in ((141, 10.7, 13.3), (162.5, 9.1, 12.4)):
        if blink:
            eyes.append(f'<path d="M{cx-rx} 342q{rx} 4 {2*rx} 0" stroke="{LINE}" stroke-width="2.1" fill="none"/>')
        else:
            ry = height * (1 - squint)
            eyes.append(f'''<ellipse cx="{cx}" cy="339" rx="{rx}" ry="{ry:.2f}" fill="{c['cream']}" stroke-width="1.45"/>
                <ellipse cx="{cx+pupils:.2f}" cy="{339+pupil_y:.2f}" rx="3.5" ry="{7*(1-squint):.2f}" fill="{LINE}" stroke="none"/>
                <circle cx="{cx+pupils+.7:.2f}" cy="{335+pupil_y:.2f}" r="1.17" fill="{c['cream']}" stroke="none"/>''')
    profile = ('M102 333q-2-23 22-33 24-7 42 11 11 11 8 31l-1 13q-4 24-23 27-20 2-39-13-13-11-9-36z' if clean_nose
               else 'M102 333q-2-23 22-33 24-7 42 11 11 11 8 31-1 9 5 13-1 6-9 5-5 19-20 22-20 2-39-13-13-11-9-36z')
    return f'''<g transform="translate({x+2+tilt:.3f} {y-20+elevation:.3f}) rotate({lean:.3f}) scale(.325) translate(-136 -338)"
                stroke="{LINE}" stroke-width="2.4" stroke-linejoin="round">
      <path d="{profile}" fill="{c['skin']}"/>
      <path d="M103 349q3 18 22 25 19 7 33 0-6 8-17 8-20-2-33-16z" fill="{c['dark_skin']}" opacity=".57" stroke="none"/>
      <path d="M105 352q-13 1-14-11 0-9 7-10 6 0 9 8z" fill="{c['light_skin']}"/>
      <path d="M96 339q5-4 8 4" fill="none" stroke="{c['dark_skin']}" stroke-width="1.3"/>
      <path d="M100 338q-9-2-7-12-7-12 2-20 0-12 14-15 5-8 17-7 9-8 22 0 13 1 18 11 12-1 16 10 0 12-10 15-8-3-15-10-6 7-15 3-9 4-16 0-6 4-13 3-4 7-9 10l3 10z" fill="{c['hair']}"/>
      <path d="M100 314q2-12 15-14 5-10 16-7m5 6q13-9 23 0m4 5q8-2 13 3" fill="none" stroke="{c['hair_light']}" stroke-width="2.4"/>
      {''.join(eyes)}
      <path d="{brow}" fill="none" stroke="{c['hair']}" stroke-width="3.65"/>
      <path d="M154 345q1-2 5 2l7 5q0 6-9 5" fill="{c['light_skin']}" stroke="{c['dark_skin']}" stroke-width="1.2"/>
      <path d="{mouth}" fill="{'#632d37' if 5.53 <= legacy < 8.06 else 'none'}" stroke="{LINE}" stroke-width="1.9"/>
      <path d="M132 357l5 1m-3 3 4 1" stroke="{c['dark_skin']}" stroke-width="1.04" opacity=".66"/>
    </g>'''


def draw_comic_pose(parts, draw, x, y, left, right, feet, time, legacy, *, face=head_at):
    rect(draw, x - 12, GROUND + 2, 28, 2, '#885f62')
    rect(draw, x - 9, GROUND + 4, 21, 1, '#a5716d')
    left_base, right_base = (x - 8, y - 3), (x + 7, y - 4)
    left_elbow, left = joint(left_base, left, 11, 11, 1)
    right_elbow, right = joint(right_base, right, 11, 11, 1)
    c = INK
    torso = f'''<g transform="translate({x:.3f} {y:.3f})" stroke="{LINE}" stroke-width=".9">
        <path d="M-3.7-13.2Q.1-14.7 5-13.2v7.8H-4.2Z" fill="{c['dark_skin']}"/>
        <path d="M-9.3-7.6Q-4-9 1.1-8.1Q9-10 11.1-3.8L10.6 13.4Q9.8 17.1 6.2 18L-8.9 18Q-12 17.1-12.1 13.3L-12.2 1Q-12.3-4-9.3-7.6Z" fill="{c['shirt']}"/>
        <path d="M-10.8-3.2-9.8 11.2Q-7.3 15.2 2.4 15.3L9.7 14.6Q8.8 18 6.2 17.5L-8.8 17.5Q-11.8 16-11.7 13.1Z" fill="{c['shirt_dark']}" stroke="none"/>
        <path d="M-5.9-7.8Q.6-3.5 6.5-8M-7.7 12.4q6.7 1.35 13.5.33M-7.8 2.3l4.3.6" stroke="{c['shirt_light']}" stroke-width=".73" fill="none"/>
        <path d="m-8.5 6 .42 5m1.6-4.1.58 4.7m1.6-3.7.56 3.2" stroke="{c['shirt_dark']}" stroke-width=".49" opacity=".64"/>
    </g>'''
    parts.extend((leg_at((x - 5, y + 14), feet[0], c['pants_dark']),
                  leg_at((x + 5, y + 14), feet[1], c['pants']),
                  stroke_curve(left_base, left_elbow, left, 5.9, c['shirt_dark']),
                  torso, face(x, y, time, legacy),
                  stroke_curve(right_base, right_elbow, right, 6.3, c['shirt_light']),
                  hand_at(left, left_elbow), hand_at(right, right_elbow)))
    return left, right


def draw_comic_cat(parts, draw, x, t):
    crouch = 2 * (ramp(t, 10.29, 10.49) - ramp(t, 10.52, 10.65))
    gait = math.sin(t * 16)
    y = 253 - .5 * abs(gait) + .5 * crouch
    tail = -11 + math.sin(t * 13) * 2.3
    parts.append(f'''<g transform="translate({x:.3f} {y:.3f})" stroke="{LINE}" stroke-width=".79" stroke-linejoin="round">
    <path d="M-6 .1Q-11-2-12 {tail:.3f}" fill="none" stroke="{LINE}" stroke-width="2.5"/>
    <path d="M-6 .1Q-11-2-12 {tail:.3f}" fill="none" stroke="#67546b" stroke-width="1.3"/>
    <path d="M-5.2.5-6.1 4.7l{1.0 + gait:.3f} 1.1 1.4-3.1m7.8-2.3 1.0 3.1 {1.6 + gait:.3f} 1.4 1-1.2-1.9-3.6" fill="#645368"/>
    <path d="M-7.2 1.6Q-9.2-1.2-6-3.1Q.4-5.1 6-3.7Q9.2-1.8 7.7 1.3 3.4 4.3-3.9 3.4Z" fill="#665369"/>
    <g transform="translate(8 {-2.7 + crouch:.3f})">
      <path d="M-5.2-1.9 -4.8-7.0 -1.3-4.7Q.5-5.4 2.3-4.8L4.5-7.0l.7 5.3Q6.5.1 5 2.6 1.7 4.7-2.6 3.4-5.7 2.1-5.2-1.9Z" fill="#665369"/>
      <path d="m-4.1-5.8 1.7 1.6-1.4.3zm7.7 1.3 1.1-1 .2 1.4z" fill="#bd8984" stroke="none"/>
      <path d="M.7-.3 2.9-.7" stroke="#f0cc98" stroke-width=".85"/>
      <path d="m3.9 1.6 2.1.5" stroke="#dba78c" stroke-width=".53"/>
    </g></g>''')
    if t >= 10.65:
        orange(draw, x + 14, y + crouch + .3)


def shot_at(time):
    legacy = map_time(time, COMIC_BEATS, BASE_BEATS)
    comic_paths = []

    def pose(draw, x, y, left, right, feet, _mood):
        return draw_comic_pose(comic_paths, draw, x, y, left, right, feet, time, legacy)

    def thief(draw, x, pose_time):
        draw_comic_cat(comic_paths, draw, x, pose_time)

    background, props, crop = scene_at(legacy, draw_actor=pose, draw_thief=thief, second_tug=True)
    return background, props, crop, ''.join(comic_paths)


def rasterize_atlas(rows, scratch, browser, start):
    width = ATLAS_COLUMNS * CELL_W
    height = math.ceil(len(rows) / ATLAS_COLUMNS) * CELL_H
    chunks = []
    for index, markup in enumerate(rows):
        col, row = index % ATLAS_COLUMNS, index // ATLAS_COLUMNS
        chunks.append(f'<svg x="{col*CELL_W}" y="{row*CELL_H}" width="{CELL_W}" height="{CELL_H}" '
                      f'viewBox="0 {TOP} {GRID[0]} {BOTTOM-TOP}">{markup}</svg>')
    html = scratch / 'atlas.html'
    png = scratch / 'atlas.png'
    html.write_text(f'<!doctype html><meta charset="utf-8"><style>html,body{{margin:0;overflow:hidden}}</style>'
                    f'<svg width="{width}" height="{height}" stroke-linecap="round" stroke-linejoin="round">'
                    f'{"".join(chunks)}</svg>', encoding='utf-8')
    subprocess.run([str(browser), '--headless', '--disable-gpu', '--disable-background-networking',
                    '--no-first-run', '--hide-scrollbars', '--disable-extensions', '--force-device-scale-factor=1',
                    '--default-background-color=00000000', f'--window-size={width},{height}',
                    f'--user-data-dir={scratch / "chrome"}', f'--screenshot={png}', html.as_uri()],
                   check=True, capture_output=True, timeout=50)
    with Image.open(png) as screenshot:
        if screenshot.size != (width, height) or screenshot.mode != 'RGBA' or screenshot.getpixel((0, 0))[3] != 0:
            raise RuntimeError(f'Comic atlas did not rasterize transparently at frame {start}')
        return screenshot.copy()


def composite(data, atlas, index, time, titles=TITLES):
    scene, props, crop, _ = data
    scene = scene.resize(GRID, PIXEL).resize(SIZE, PIXEL)
    x, y = index % ATLAS_COLUMNS * CELL_W, index // ATLAS_COLUMNS * CELL_H
    comic = atlas.crop((x, y, x + CELL_W, y + CELL_H))
    if comic.getchannel('A').getbbox() is None:
        raise RuntimeError(f'Missing character art at {time:.3f} seconds')
    scene.paste(comic, (0, TOP * PAPER), comic)
    props = props.resize(SIZE, PIXEL)
    scene.paste(props, (0, 0), props)
    crop = tuple(round(v * PAPER) for v in crop)
    scene = scene.crop(crop).resize(SIZE, PIXEL)
    for start, end, title in titles:
        if start <= time < end:
            caption(scene, title, 147)
    return scene


def frames(scratch, browser, *, shot_at_time=shot_at, seconds=SECONDS, titles=TITLES):
    capacity = ATLAS_COLUMNS * ATLAS_ROWS
    pose_count = seconds * FPS // 2
    for start in range(0, pose_count, capacity):
        times = [i * 2 / FPS for i in range(start, min(start + capacity, pose_count))]
        shots = [shot_at_time(time) for time in times]
        atlas = rasterize_atlas([shot[3] for shot in shots], scratch, browser, start)
        for index, (shot, time) in enumerate(zip(shots, times)):
            picture = composite(shot, atlas, index, time, titles)
            yield picture
            yield picture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--browser', type=Path, default=CHROME)
    parser.add_argument('--stills', type=float, nargs='+')
    args = parser.parse_args()
    output = args.output.resolve()
    directory = output if args.stills else output.parent
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as scratch:
        work = Path(scratch)
        if args.stills:
            if len(args.stills) > ATLAS_COLUMNS * ATLAS_ROWS or any(not 0 <= time < SECONDS for time in args.stills):
                parser.error('Choose up to 40 still times within the short')
            shots = [shot_at(time) for time in args.stills]
            atlas = rasterize_atlas([shot[3] for shot in shots], work, args.browser, 0)
            for i, (shot, time) in enumerate(zip(shots, args.stills)):
                composite(shot, atlas, i, time).resize(EXPORT, PIXEL).save(output / f'frame-{time:05.2f}.png')
            return
        audio = work / 'foley.wav'
        video = work / 'comic-short.mp4'
        write_audio(audio, retime=lambda t: map_time(t, BASE_BEATS, COMIC_BEATS), seconds=SECONDS)
        mix = master_audio.master(audio, None, work, SECONDS, control_foley=True)
        encode(video, mix, frames(work, args.browser), SIZE, EXPORT, FPS)
        verify(video, EXPORT, FPS, SECONDS * FPS)
        video.replace(output)


if __name__ == '__main__':
    main()
