"""Render the alternate One Trip ending with a freeze, literal rewind and second choice."""

import argparse
import math
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont, ImageOps

import master_audio
from one_bad_decision import mix_foley
from one_bad_decision_comic import (
    BASE_BEATS, CHROME, COMIC_BEATS, ATLAS_COLUMNS, ATLAS_ROWS, composite,
    draw_comic_cat, draw_comic_pose, head_at, map_time, rasterize_atlas,
)
from one_bad_decision_hybrid import (
    EXPORT, FPS, GRID, SIZE, bag, between, carton, foot_at, key, ramp, scene_at,
    set_background, set_door,
)
from render import encode, verify


SECONDS = 31
STOP = 16.75
REWIND = 17.67
FORK = 21.50
PICKUP_DECISION = .62
CHOICE = 22.67
WALK = 23.53
DOOR = 25.43
TURN = 26.29
RETURN = 27.29
LAST_BAG = 29.46
REV_TIMES = (REWIND, 18.35, 19.49, 20.65, FORK)
REV_SOURCE = (STOP, 13.33, 8.66, 2.15, PICKUP_DECISION)


def clean_face(x, y, time, legacy):
    look = .66 * (ramp(time, .03, .58) - ramp(time, .78, 1.42))
    return head_at(x, y, time, legacy, clean_nose=True, look_down=look)


def trial_shot(source):
    legacy = map_time(source, COMIC_BEATS, BASE_BEATS)
    parts = []

    def pose(draw, x, y, left, right, feet, _mood):
        return draw_comic_pose(parts, draw, x, y, left, right, feet, source, legacy, face=clean_face)

    def cat(draw, x, time):
        draw_comic_cat(parts, draw, x, time)

    background, props, crop = scene_at(legacy, draw_actor=pose, draw_thief=cat, second_tug=True)
    return background, props, crop, ''.join(parts)


def second_choice(time):
    background = set_background().copy()
    opening = ramp(time, TURN, TURN + .68)
    hx, hy = set_door(background, opening, None, 0)
    props = Image.new('RGBA', GRID)
    draw = ImageDraw.Draw(props)
    parts = []
    if time < RETURN:
        distance = 63 * ramp(time, WALK, DOOR) + 18 * ramp(time, TURN, RETURN)
        x = 35 + distance
        y = 224 + 9 * (1 - ramp(time, CHOICE, WALK)) - 2 * abs(math.sin(distance * math.pi / 9))
        feet = (foot_at(x, distance, 0), foot_at(x, distance, .5))
        reconsider = ramp(time, CHOICE, CHOICE + .54)
        lock = ramp(time, DOOR, TURN) * (1 - ramp(time, TURN + .36, RETURN))
        left = (x - 5, y + 1)
        right = between(between((51, 232), (x + 13, y + 2), reconsider), (hx + 1, hy + 5), lock)

        def face(px, py, beat, legacy):
            return head_at(px, py, beat, legacy, clean_nose=True, look_down=.9 * (1 - reconsider))

        left, right = draw_comic_pose(parts, draw, x, y, left, right, feet, time, 0, face=face)
        bag(draw, *left, 'bread')
        bag(draw, left[0] + 9, left[1] - 3, None)
        carton(draw, left[0] + 8, left[1] + 4)
        bag(draw, 52, 236)
        if time >= DOOR - .15:
            key(draw, right[0] - 8, right[1] + 1)
        camera = round(38 * ramp(time, WALK, DOOR))
        crop = (camera, 73, camera + 138, 318) if time < DOOR else (53, 81, 179, 305)
    else:
        # A match cut leaves the first load just inside the doorway.
        bag(draw, 131, 219, 'bread')
        bag(draw, 138, 224, None)
        carton(draw, 135, 228)
        distance = 54 * ramp(time, RETURN, LAST_BAG - .50)
        done = ramp(time, LAST_BAG, LAST_BAG + .79)
        exit_walk = 9 * ramp(time, LAST_BAG + .74, SECONDS - .13)
        x = 116 - distance + exit_walk
        crouch = ramp(time, LAST_BAG - .52, LAST_BAG) * (1 - done)
        y = 224 - 2 * abs(math.sin(distance * math.pi / 9)) + 11 * crouch
        facing = -1 if time < LAST_BAG + .66 else 1
        feet = (foot_at(x, distance + exit_walk, 0), foot_at(x, distance + exit_walk, .5))
        if facing < 0:
            feet = tuple((2 * x - fx, fy) for fx, fy in feet)
        grip = between((x + 10 * facing, y + 7), (52, 236), crouch)
        if time >= LAST_BAG:
            grip = between((52, 236), (x + 11 * facing, y + 3), done)

        def face(px, py, beat, legacy):
            return head_at(px, py, beat, legacy, clean_nose=True, look_down=crouch)

        # Mirroring the pose changes the visible ear and nose with screen direction.
        pose_parts = []
        pose_target = (x + facing * (grip[0] - x), grip[1])
        local_feet = tuple((x + facing * (fx - x), fy) for fx, fy in feet)
        _, palm = draw_comic_pose(pose_parts, draw, x, y, (x - 6, y + 4), pose_target, local_feet,
                                  time, 0, face=face)
        parts.append(f'<g transform="translate({x:.3f} 0) scale({facing} 1) translate({-x:.3f} 0)">'
                     + ''.join(pose_parts) + '</g>')
        if time >= LAST_BAG:
            bag(draw, x + facing * (palm[0] - x), palm[1])
        else:
            bag(draw, 52, 236)
        crop = (10, 49, 160, 316) if facing < 0 else (26, 72, 164, 317)
    return background, props, crop, ''.join(parts)


def shot(time, *, consequence_open=False):
    if consequence_open and time < .65:
        return trial_shot(11.40 + time * .18)
    if time < STOP:
        return trial_shot(time)
    if time < REWIND:
        return trial_shot(STOP)
    if time < FORK:
        return trial_shot(map_time(time, REV_TIMES, REV_SOURCE))
    if time < CHOICE:
        return trial_shot(PICKUP_DECISION)
    return second_choice(time)


def mono(picture):
    return ImageOps.autocontrast(ImageOps.grayscale(picture), cutoff=.7).convert('RGB')


def sign(picture, text, *, color, y=141, dark=True, icon=None):
    draw = ImageDraw.Draw(picture)
    face = ImageFont.truetype('arialbd.ttf', 30)
    icon_width = 42 if icon else 0
    length = round(draw.textlength(text, font=face)) + icon_width
    x = (SIZE[0] - length) // 2
    draw.polygon([(x - 17, y - 5), (x + length + 16, y - 5), (x + length + 12, y + 39),
                  (x - 13, y + 40)], fill='#171719' if dark else '#fff0ca')
    if icon == 'pause':
        draw.rectangle((x + 6, y + 8, x + 11, y + 28), fill=color)
        draw.rectangle((x + 17, y + 8, x + 22, y + 28), fill=color)
    elif icon == 'rewind':
        for offset in (0, 14):
            draw.polygon([(x + offset, y + 18), (x + offset + 13, y + 8), (x + offset + 13, y + 28)], fill=color)
    draw.text((x + icon_width, y + 2), text, font=face, fill=color)


def decorate(picture, time, memory, *, consequence_open=False):
    if time < 1.43:
        if not consequence_open or time >= .65:
            sign(picture, 'ONE TRIP?', color='#352a33', dark=False)
    elif STOP <= time < REWIND:
        picture = mono(picture)
        sign(picture, 'TIME STOPPED', color='#ffffff', icon='pause')
    elif REWIND <= time < FORK:
        picture = mono(picture)
        source = map_time(time, REV_TIMES, REV_SOURCE)
        sign(picture, f'REWIND   00:{int(source):02d}', color='#ffffff', icon='rewind')
    elif FORK + .18 <= time < CHOICE:
        # Only the memory stays monochrome after the timeline returns to color.
        pic = memory[int(time >= FORK + .66)]
        x, y = 128, 209
        draw = ImageDraw.Draw(picture)
        draw.rounded_rectangle((x - 8, y - 8, x + pic.width + 8, y + pic.height + 8), radius=12, fill='#29262d')
        picture.paste(pic, (x, y))
        sign(picture, 'I REMEMBER.', color='#352a33', dark=False)
    elif CHOICE + .18 <= time < DOOR - .16:
        sign(picture, 'TWO TRIPS.', color='#352a33', dark=False)
    return picture


def art_memory(work, browser):
    panels = [trial_shot(9.43), trial_shot(11.55)]
    atlas = rasterize_atlas([panel[3] for panel in panels], work, browser, 0)
    pictures = [composite(panel, atlas, i, 0, ()) for i, panel in enumerate(panels)]
    # The crops isolate the rupture and the red-tagged key on the floor.
    return tuple(mono(picture.crop(box)).resize((284, 156), Image.Resampling.NEAREST)
                 for picture, box in zip(pictures, ((180, 434, 535, 629), (238, 502, 530, 663))))


def frames(work, browser, times, *, consequence_open=False):
    memory = art_memory(work, browser)
    capacity = ATLAS_COLUMNS * ATLAS_ROWS
    for start in range(0, len(times), capacity):
        stack = times[start:start + capacity]
        shots = [shot(time, consequence_open=consequence_open) for time in stack]
        atlas = rasterize_atlas([row[3] for row in shots], work, browser, start)
        for index, (data, time) in enumerate(zip(shots, stack)):
            picture = composite(data, atlas, index, time, ())
            yield decorate(picture, time, memory, consequence_open=consequence_open)


CONTACTS = (
    (1.17, 'foley-paper-touch', .64, -.26), (2.08, 'impact-light-soft', .38, -.14),
    (2.66, 'impact-light-soft', .40, -.04), (3.18, 'impact-light-soft', .39, .04),
    (4.12, 'impact-light-soft', .40, .18), (5.56, 'click-tap-medium', .80, .42),
    (7.09, 'foley-fabric-slide', .78, .30), (7.73, 'foley-paper-touch', .55, .24),
    (8.54, 'foley-fabric-touch', .51, .18), (9.02, 'props-page-turn', 1.05, .28),
    (10.07, 'impact-light-soft', .42, -.24), (10.53, 'foley-card-touch', .85, -.08),
    (11.39, 'click-tap-firm', .85, .34), (14.79, 'props-book-close', 1.11, .38),
    (16.51, 'click-tap-medium', .62, .40), (STOP, 'impact-medium-hard', .65, 0),
    (REWIND + 1.22, 'reverse-whoosh-long-strong', .58, .05),
    (19.61, 'reverse-whoosh-short-soft', .56, .17),
    (20.75, 'reverse-whoosh-medium-soft', .57, -.15), (FORK, 'click-tap-firm', .68, 0),
    (FORK + .18, 'foley-paper-touch', .53, -.10), (FORK + .66, 'click-tap-soft', .65, .26),
    (23.79, 'impact-light-soft', .38, -.2), (24.34, 'impact-light-soft', .41, .04),
    (24.90, 'impact-light-soft', .40, .23), (TURN, 'click-tap-medium', .72, .34),
    (RETURN + .06, 'foley-paper-touch', .52, .28), (28.06, 'impact-light-soft', .43, .10),
    (28.55, 'impact-light-soft', .41, -.15), (LAST_BAG, 'foley-paper-touch', .71, -.28),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--review', choices=('opening-a', 'opening-b', 'reversal'))
    args = parser.parse_args()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as name:
        work = Path(name)
        video = work / 'cut.mp4'
        if args.review:
            start, end = (16.3, SECONDS) if args.review == 'reversal' else (0., 3.5)
            poses = [frame / FPS for frame in range(round(start * FPS), round(end * FPS), 2)]
            with subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pixel_format', 'rgb24',
                                   '-video_size', f'{SIZE[0]}x{SIZE[1]}', '-framerate', str(FPS // 2), '-i', '-',
                                   '-an', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(video)], stdin=subprocess.PIPE) as job:
                for image in frames(work, CHROME, poses, consequence_open=args.review == 'opening-b'):
                    job.stdin.write(image.tobytes())
                job.stdin.close()
                if job.wait():
                    raise RuntimeError('Muted review encoding failed')
        else:
            cues = {str(i): time for i, (time, _, _, _) in enumerate(CONTACTS)}
            effects = [(str(i), name, gain, pan) for i, (_, name, gain, pan) in enumerate(CONTACTS)]
            audio = work / 'foley.wav'
            mix_foley(audio, cues, effects, SECONDS)
            mix = master_audio.master(audio, None, work, SECONDS, control_foley=True)
            poses = [frame / FPS for frame in range(0, SECONDS * FPS, 2)]
            repeated = (image for pose in frames(work, CHROME, poses) for image in (pose, pose))
            encode(video, mix, repeated, SIZE, EXPORT, FPS)
            verify(video, EXPORT, FPS, SECONDS * FPS)
        video.replace(output)


if __name__ == '__main__':
    main()
