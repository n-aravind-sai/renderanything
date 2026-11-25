"""Render a local vNext workflow proof using the existing Blender scene."""

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFont

from one_bad_decision_comic import ATLAS_COLUMNS, ATLAS_ROWS, CHROME, composite, rasterize_atlas
from one_bad_decision_hybrid import GRID, between, ramp, rect
from one_decision_episodes import cat
from render import encode, verify
from reverse_decision_batch_scenes import blender, crop, disc, feet_at, lid_shape, pose, pulse, room
from reverse_decision_vnext_audio import Foley, Motor, Note, mix_motion


FPS = 30
NATIVE = (360, 640)
EXPORT = (1080, 1920)
SAFE = (16, 70, 295, 475)
PIXEL = Image.Resampling.NEAREST
FREEZE, REVERSE, REFILL = 12, 18, 15
QUICK_LOAD = FREEZE + REVERSE + REFILL
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'renders' / 'previews' / 'reverse-decision-vnext' / 'blender-motion-audio'
EXPORT_NAME = 'blender-motion-audio.mp4'


@dataclass(frozen=True)
class Timeline:
    total: int = 540
    fail: int = 60
    load: int = 270
    rewind: tuple[int, int, int, int] = (78, 65, 47, 12)

    def __post_init__(self):
        if not (16 * FPS <= self.total <= 22 * FPS and len(self.rewind) == 4
                and 0 < self.fail <= self.rewind[0] < self.load and self.retry < self.total - 45
                and all(a > b for a, b in zip(self.rewind, self.rewind[1:])) and self.rewind[-1] > 0):
            raise ValueError('Check runtime, fail and quick-load cuts, and four descending rewind poses.')

    @property
    def retry(self):
        return self.load + QUICK_LOAD

    def source(self, frame, failed_contacts, retry_contacts):
        """Sample character motion at 12 fps, holding the authored contact frames exactly."""
        offset = frame - self.load
        if offset < 0:
            return False, stepped(frame, (self.fail, *failed_contacts))
        if offset < FREEZE:
            return False, self.rewind[0]
        if offset < FREEZE + REVERSE:
            return False, self.rewind[(offset - FREEZE) * 4 // REVERSE]
        if offset < QUICK_LOAD:
            return False, 0
        return True, stepped(frame - self.retry, (*retry_contacts, self.total - self.retry - 1))


def stepped(frame, contacts):
    # The 30 fps holds alternate between three and two frames.
    sample = (frame // 5) * 5 + (3 if frame % 5 >= 3 else 0)
    return max((sample, *(contact for contact in contacts if contact <= frame)))


PROOF = Timeline()
START_MOTOR, SAFE_MOTOR, CAT_PAW, LID_CAUGHT = 60, 77, 202, 224
FAIL_MOTOR_OFF, SAFE_MOTOR_OFF = 100, 143
FAILED_CONTACTS = (START_MOTOR, 65, 78)
RETRY_CONTACTS = (SAFE_MOTOR, CAT_PAW, LID_CAUGHT)


def blender_scene(number, retry):
    t = number / FPS
    props = Image.new('RGBA', GRID)
    d = ImageDraw.Draw(props)
    parts = []
    splash = not retry and number >= START_MOTOR
    hit = t - START_MOTOR / FPS
    shock = pulse(t, 2, 2.25, 2.48, 3.24) if splash else 0
    turned = pulse(t, 3.33, 3.85, 5.15, 6.35) if splash else 0
    settle = ramp(t, 6.72, LID_CAUGHT / FPS) if retry else 0
    press = pulse(t, 2.25, SAFE_MOTOR / FPS, 2.68, 2.99) if retry else pulse(t, 1.42, 2, 2.04, 2.50)
    x = 94 - 9 * shock - 2 * turned
    y = 220 + 3 * shock
    right = between((113 - 6 * shock, 219 - 12 * shock), (118, 232), press)
    left = (x - 5 - 4 * shock, y + 9 - 25 * shock)
    mount = ramp(t, .71, 1.66) if retry else 0
    knock = ramp(t, CAT_PAW / FPS, 7.22) if retry else 0
    lid = mount * (1 - knock)
    lx, ly = between((103, 226), (128, 195), lid)
    ly -= 12 * math.sin(math.pi * mount) * (1 - knock) + 9 * math.sin(math.pi * knock)
    if retry:
        reach = pulse(t, .18, .70, 1.66, 2.04)
        right = between(right, (lx - 5, ly - 1), reach)
        right = between(right, (113, 219), settle)

    animation_t = t * (1 - settle) if retry else t
    pose(parts, d, x, y, left, right, feet_at(x, height=4), animation_t,
         mood=6.5 if splash and hit < .95 else 13.95 if splash else 0,
         down=.27 * (1 - turned), glasses=True)
    motor = SAFE_MOTOR <= number < SAFE_MOTOR_OFF if retry else START_MOTOR <= number < FAIL_MOTOR_OFF
    level = .68 * (1 - .83 * ramp(t, 2, 2.62)) if splash else .68
    blender(d, t, motor, level, 0, 0)
    disc(d, 128, 196, 11, 2.6, '#465658', '#e3ead4')
    lid_shape(d, lx, ly, round(5 * math.sin(math.pi * knock)))
    rect(d, 117, 231, 5, 4, '#fa635d' if motor else '#b94449')

    if splash:
        for i in range(18):
            elapsed = hit - i * .016
            if elapsed < 0:
                continue
            end_y = 229 + i % 4 if i > 6 else 254 + i % 4
            progress = min(1, elapsed / (.81 + i % 4 * .11))
            sx = 128 + (i * 5 - 43) * progress
            sy = 195 + (end_y - 195) * progress - (27 + i % 6 * 6) * math.sin(math.pi * progress)
            disc(d, sx, sy, 1.6 + i % 3 * .65, 2 if progress < 1 else 1,
                 '#dc6581' if progress < 1 else '#b64e72')
        if t >= 2.22:
            disc(d, x + 7, y - 22, 4, 3, '#b95374')
            disc(d, x + 11, y - 31, 3, 2, '#e3788e')
            rect(d, x + 4, y - 9, 5, 8, '#b95374')

    jump = pulse(t, 6.35, CAT_PAW / FPS, 6.85, 7.26) if retry else 0
    cx, cy = 140.5, 226 - 29 * jump
    cat(parts, cx, cy, 0 if not jump else t, -1)
    parts[-1] = parts[-1].replace('#695576', '#252031').replace('#614c72', '#453852')
    if jump > .85:
        parts.append(f'<path d="M{cx-5:.2f} {cy+1:.2f} L{cx-12.5:.2f} {cy-2:.2f}" '
                     'stroke="#312638" stroke-width="2.4" fill="none"/>')
    if not retry and number < START_MOTOR or retry and number in (0, LID_CAUGHT):
        d.polygon(((122, 175), (126, 167), (130, 175)), fill='#f6bc68', outline='#392a39')
        d.line((126, 170, 126, 171), fill='#392a39')
        d.point((126, 173), fill='#392a39')
    return room('lid'), props, crop(114, 217, 124), ''.join(parts)


def render_poses(shot, sources, work, closing_pose):
    capacity = ATLAS_COLUMNS * ATLAS_ROWS
    poses = {}
    painted = {}
    keys = sorted(set(sources))
    for start in range(0, len(keys), capacity):
        batch = keys[start:start + capacity]
        shots = []
        for retry, number in batch:
            data = shot(number, retry)
            stage, props, camera, art = data
            # Chrome can antialias identical SVG at different atlas offsets differently.
            shared = number == 0 or (retry and number == closing_pose)
            fingerprint = (stage.tobytes(), props.tobytes(), camera, art) if shared else None
            if fingerprint is not None and fingerprint in painted:
                poses[retry, number] = painted[fingerprint]
            else:
                shots.append(((retry, number), data, fingerprint))
        if shots:
            atlas = rasterize_atlas([data[3] for _, data, _ in shots], work, CHROME, start)
            for index, (key, data, fingerprint) in enumerate(shots):
                image = composite(data, atlas, index, key[1] / FPS, ()).resize(NATIVE, PIXEL)
                poses[key] = image
                if fingerprint is not None:
                    painted[fingerprint] = image
    return poses


def finish(image, frame, timeline):
    offset = frame - timeline.load
    hp = 100 if frame < timeline.fail or offset >= FREEZE + REVERSE else 0
    image = image.copy()
    if 0 <= offset < FREEZE:
        ImageDraw.Draw(image).rectangle(SAFE, outline='#f44455' if offset < 4 else '#a93145', width=3)
    elif FREEZE <= offset < FREEZE + REVERSE:
        split = 2 + offset % 3
        red, green, blue = image.split()
        image = Image.merge('RGB', (ImageChops.offset(red, -split, 0), green, ImageChops.offset(blue, split, 0)))
        d = ImageDraw.Draw(image)
        for y in range(offset % 4, NATIVE[1], 4):
            line = image.crop((0, y, NATIVE[0], y + 1)).point(lambda value: value * .64)
            image.paste(line, (0, y))
        if (offset - FREEZE) // 5 != 1:
            d.rectangle((106, 111, 205, 137), fill='#272234')
            d.polygon(((116, 124), (123, 117), (123, 131)), fill='#f4ebd6')
            d.polygon(((123, 124), (130, 117), (130, 131)), fill='#f4ebd6')
            d.text((137, 116), 'RETRY', font=ImageFont.load_default(size=16), fill='#f4ebd6')

    d = ImageDraw.Draw(image)
    d.rectangle((24, 77, 111, 99), fill='#272234', outline='#f4ebd6', width=2)
    heart = ((30, 83), (34, 83), (37, 86), (40, 83), (44, 83), (44, 89), (37, 95), (30, 89))
    d.polygon(heart, fill='#f76073' if hp else '#473244', outline='#f76073')
    d.rectangle((51, 85, 103, 91), fill='#75d8a0' if hp else '#5a394c')
    return image


def mix_proof(work, timeline, sources):
    retry = timeline.retry
    rewind = timeline.load + FREEZE
    refill = rewind + REVERSE
    paw = retry + CAT_PAW
    closing = timeline.total - 1
    jumps = [frame for frame in range(rewind, refill)
             if frame == rewind or sources[frame] != sources[frame - 1]]
    foley = (
        Foley(43, 'foley-fabric-touch', -24, -.18),
        Foley(START_MOTOR, 'click-tap-firm', -9, .21),
        Foley(65, 'props-splash', -10, .24, 1.12),
        Foley(78, 'notification-failure-deflate', -12, -.14),
        Foley(84, 'pop-small-bubble', -18, -.11, 1.16),
        Foley(92, 'pop-small-bubble', -22, .18, .83),
        Foley(FAIL_MOTOR_OFF, 'click-toggle-off-soft', -16, .20),
        Foley(108, 'foley-fabric-touch', -23, -.19, .87),
        Foley(timeline.load, 'digital-power-down', -11),
        Foley(rewind, 'digital-glitch-clear', -16, -.14, 1.17),
        Foley(refill, 'reverse-whoosh-short-soft', -17),
        Foley(retry + 23, 'foley-plastic-touch', -18, -.06, 1.12),
        Foley(retry + 50, 'foley-plastic-touch', -10, .18, .86),
        Foley(retry + SAFE_MOTOR, 'click-tap-firm', -11, .21, 1.16),
        Foley(retry + SAFE_MOTOR_OFF, 'click-toggle-off-soft', -14, .20),
        Foley(paw, 'foley-plastic-slide', -12, .17, 1.38),
        Foley(paw + 5, 'foley-plastic-touch', -15, .02, 1.24),
        Foley(retry + 218, 'impact-light-soft', -17, .21, 1.25),
        Foley(closing, 'click-tap-firm', -13, -.12),
    )
    notes = (
        # The reach compresses the opening motif into the button press.
        Note(0, 57, 21, -20), Note(21, 60, 15, -23), Note(43, 64, 9, -20),
        Note(53, 68, 7, -18, 'chip'), Note(START_MOTOR, 45, 8, -14, 'chip'),
        Note(65, 52, 11, -17, 'chip', .12), Note(78, 36, 18, -16, 'chip'),
        Note(108, 59, 22, -23, pan=-.13), Note(118, 56, 15, -24, pan=-.13),
        Note(155, 45, 35, -26), Note(185, 56, 35, -25), Note(216, 52, 27, -28),
        Note(timeline.load, 40, 11, -15, 'chip'),
        *(Note(frame, pitch, 4, -17, 'chip', pan) for frame, pitch, pan
          in zip(jumps, (57, 60, 64, 68), (-.20, .17, -.12, .08), strict=True)),
        Note(refill, 69, 19, -15, 'bell'), Note(refill, 81, 14, -20, 'bell'),
        # Retry takes the same motif into a brighter answer.
        Note(retry + 3, 57, 16, -22, 'bell'), Note(retry + 23, 61, 13, -21),
        Note(retry + 38, 64, 12, -20), Note(retry + 50, 69, 21, -17, 'bell'),
        Note(retry + SAFE_MOTOR, 45, 16, -17), Note(retry + 88, 57, 15, -22),
        Note(retry + 111, 64, 17, -21), Note(retry + 126, 66, 11, -23),
        Note(retry + SAFE_MOTOR_OFF, 73, 23, -18, 'bell'),
        Note(retry + 163, 69, 20, -24, 'bell'),
        Note(paw - 9, 76, 2, -21), Note(paw, 82, 5, -14, 'chip', .18),
        Note(paw + 5, 68, 7, -19, 'bell'), Note(retry + 218, 60, 6, -21),
        Note(closing, 52, 1, -19),
    )
    motors = (
        Motor(START_MOTOR, FAIL_MOTOR_OFF, ((0, 88), (.16, 235), (.41, 270), (.67, 165), (1, 91))),
        Motor(retry + SAFE_MOTOR, retry + SAFE_MOTOR_OFF, ((0, 88), (.22, 180), (.5, 196), (.85, 200), (1, 147))),
    )
    return mix_motion(work, timeline.total, FPS, foley, notes, motors, paw)


def check_frames(poses, timeline):
    opening = finish(poses[False, 0], 0, timeline)
    for frame in (timeline.retry - REFILL, timeline.retry - 1, timeline.retry, timeline.total - 1):
        source = timeline.source(frame, FAILED_CONTACTS, RETRY_CONTACTS)
        if ImageChops.difference(opening, finish(poses[source], frame, timeline)).getbbox():
            raise RuntimeError(f'Opening and reset/loop pose differ at frame {frame}.')


def create_proof(output, picture=None):
    timeline = PROOF
    sources = [timeline.source(frame, FAILED_CONTACTS, RETRY_CONTACTS) for frame in range(timeline.total)]
    cat_contact = timeline.retry + CAT_PAW
    marks = (0, 59, 60, 78, 269, 270, 281, 282, 291, 299, 300, 314, 315, 392, 510, cat_contact, 522, 539)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp)
        audio = mix_proof(work, timeline, sources)
        export = work / EXPORT_NAME
        if picture:
            subprocess.run(['ffmpeg', '-v', 'error', '-i', str(picture), '-i', str(audio),
                            '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy', '-movflags', '+faststart',
                            str(export)], check=True)
        else:
            poses = render_poses(blender_scene, sources, work, timeline.total - timeline.retry - 1)
            check_frames(poses, timeline)
            frames = (finish(poses[source], frame, timeline) for frame, source in enumerate(sources))
            encode(export, audio, frames, NATIVE, EXPORT, FPS)
        verify(export, EXPORT, FPS, timeline.total)
        if not picture:
            sheet = Image.new('RGB', (1080, 1026), '#1d202b')
            d = ImageDraw.Draw(sheet)
            for index, frame in enumerate(marks):
                x, y = index % 6 * 180, index // 6 * 342
                d.text((x + 6, y + 5), f'F{frame:03d} / {frame / FPS:.2f}s', fill='#fff3d2')
                still = finish(poses[sources[frame]], frame, timeline)
                sheet.paste(still.resize((180, 320), PIXEL), (x, y + 22))
            sheet.save(work / 'contact-review.png')
            (work / 'contact-review.png').replace(output / 'contact-review.png')
        (work / 'verification.json').write_text(json.dumps({
            'fps': FPS, 'frames': timeline.total, 'native_size': NATIVE, 'export_size': EXPORT,
            'safe_area': SAFE, 'quick_load_start': timeline.load, 'freeze': FREEZE, 'reverse': REVERSE,
            'refill': REFILL, 'retry_start': timeline.retry, 'rewind_poses': timeline.rewind,
            'cat_contact': cat_contact, 'checked_frames': marks if not picture else (),
            'picture_source': str(picture) if picture else 'local render',
        }, indent=2) + '\n', encoding='utf-8')
        for name in (EXPORT_NAME, 'verification.json'):
            (work / name).replace(output / name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--picture', type=Path, help='Reuse the locked Blender proof picture for an audio-only comparison.')
    args = parser.parse_args()
    create_proof(args.output.resolve(), args.picture.resolve() if args.picture else None)
