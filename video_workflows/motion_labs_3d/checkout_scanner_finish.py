"""Composite and deliver the verified Mode B checkout-scanner Short."""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from checkout_scanner import KEY, SLUG, TITLE, WORK
from mechanism_batch import FPS, SIZE
from mechanism_finish import (CYAN, GOLD, RATE, WHITE, Edit, add, check_voice_sync, contact_sheet,
                              encoded_review, file_hash, label, levels, make_movie, master, measure,
                              text, trim_audio, verify, write_wav)


SOURCES = (
    ('Checkout scanner optics patent', 'https://patents.google.com/patent/US7556201B2/en'),
    ('Symbol laser scanner product guide', 'https://www.motorola-ua.com/images/manuals/LS%209208%20LS9208i%20Symbol%20scanner%20Product%20Reference%20Guide%20en.pdf'),
    ('EEVblog scanner teardown', 'https://www.youtube.com/watch?v=PIn00-qW5WI'),
)


class ScannerEdit(Edit):
    def __init__(self, key, kind):
        super().__init__(key, kind)
        self.retake = self.work / 'frames-retake'
        self.retaken = set()
        retake_index = self.retake / 'anchors.json'
        if kind == 'frames' and retake_index.is_file():
            revised = json.loads(retake_index.read_text(encoding='utf-8'))
            self.retaken = set(map(int, revised))
            self.anchors.update(revised)

    def plate(self, frame):
        root = self.retake if frame in self.retaken else self.frames
        return root / f'{frame:04}.jpg'

    def render(self, frame, layer=None, cover=False):
        with Image.open(self.plate(frame)) as source:
            picture = source.convert('RGB')
        if picture.size != SIZE:
            picture = picture.resize(SIZE, Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(picture)
        draw.line((73, 129, 120, 129), fill=CYAN, width=5)
        text(draw, 'THE MOTION LABS', (143, 142), 29, WHITE, 'ls')
        if cover or frame < 55:
            for i, line in enumerate(self.plan['cover'].splitlines()):
                text(draw, line, (73, 261 + i * 71), 77 if cover else 61, GOLD if i == 0 else WHITE, 'ls')
        if cover:
            return picture

        cues = self.plan['events']
        row = self.anchors[str(frame)]
        beat = row['shot']
        if beat == 1:
            if frame < cues['cross']:
                text(draw, 'ONE SCAN ANGLE', (540, 1440), 42, GOLD)
        elif beat == 2 and row['cutaway']:
            part, caption = ('rotor', 'SPINNING MIRROR') if frame < cues['laser'] + 16 else (
                ('emitter', 'ONE LASER') if frame < cues['fixed'] - 8 else ('mirrors', 'FIXED MIRRORS'))
            point = row['points'][part]
            x = min(910, max(180, round(point[0])))
            label(draw, caption, (min(870, x), max(870, round(point[1]) - 150)), point, GOLD)
        elif beat == 3:
            if cues['replay'] + 7 <= frame < cues['sweep'] + 4:
                text(draw, 'MULTIPLE SCAN ANGLES', (540, 1440), 42, GOLD)
            elif self.decode <= frame < self.decode + 39:
                text(draw, 'CODE READ', (540, 1440), 49, CYAN)

        page = bisect_right(self.page_starts, frame) - 1
        if page >= 0:
            start, stop, line = self.pages[page]
            following = self.page_starts[page + 1] if page + 1 < len(self.pages) else stop + 3
            if start <= frame < min(following, stop + 3):
                text(draw, line, (540, 1657), 61)
        return picture

    @property
    def decode(self):
        return self.plan['events']['sweep'] + 37


def review_frames(edit):
    frames = sorted(map(int, edit.anchors))
    if edit.frames.name == 'frames':
        return [0, 36, 85, 137, 208, 253, 285, 321, 356, 399, 445, 469,
                524, 561, 574, 589, edit.decode, edit.decode + 16, 644, frames[-1]]
    if len(frames) <= 20:
        return frames
    wanted = [0, 27, 72, 144, 249, 270, 292, 316, 352, 392, 426, 469, 557,
              572, 588, 590, 612, 697]
    return [frame for frame in wanted if frame in frames]


def soundtrack(edit):
    duration = edit.plan['duration']
    clock = np.arange(round(duration * RATE), dtype=np.float64) / RATE
    rng = np.random.default_rng(78344)
    noise = rng.uniform(-1, 1, len(clock))
    ventilation = np.convolve(noise, np.hanning(117) / 58, mode='same')
    room = ventilation * .062 + .003 * np.sin(2 * np.pi * 120 * clock)
    track = np.stack((room, np.roll(room, 29) * .97), axis=1)
    frame_of_replay = edit.plan['beats'][3]['frame']
    scrape_clock = np.arange(round(3.50 * RATE)) / RATE
    texture = rng.uniform(-1, 1, len(scrape_clock))
    texture = np.convolve(texture, np.hanning(13) / 6, mode='same')
    friction = texture * (.06 + .009 * np.sin(2 * np.pi * 21 * scrape_clock))
    friction *= np.sin(np.pi * scrape_clock / 3.50) ** 1.14
    for frame in (0, frame_of_replay):
        add(track, frame / FPS, friction, -.12)

    optics_start = edit.plan['beats'][2]['frame'] + 11
    motor_duration = (frame_of_replay - optics_start) / FPS
    motor_clock = np.arange(round(motor_duration * RATE)) / RATE
    motor = (.015 * np.sin(2 * np.pi * 238 * motor_clock) + .004 * np.sin(2 * np.pi * 476 * motor_clock))
    motor *= np.sin(np.pi * motor_clock / motor_duration) ** .75
    add(track, optics_start / FPS, motor, .10)

    tone_clock = np.arange(round(.155 * RATE)) / RATE
    attack = 1 - np.exp(-250 * tone_clock)
    tail = np.exp(-22 * tone_clock) * np.minimum(1, (.155 - tone_clock) / .020)
    beep = (.86 * np.sin(2 * np.pi * 2040 * tone_clock) + .14 * np.sin(2 * np.pi * 3060 * tone_clock))
    add(track, edit.decode / FPS, .42 * beep * attack * tail, .16)
    edge = np.linspace(0, 1, round(.045 * RATE))[:, None]
    track[:len(edge)] *= edge
    track[-len(edge):] *= edge[::-1]

    foley = WORK / 'foley.wav'
    write_wav(foley, track, RATE)
    cues = [{'frame': 0, 'sound': 'coffee carton sliding'},
            {'frame': optics_start, 'sound': 'optical motor'},
            {'frame': frame_of_replay, 'sound': 'same coffee carton sliding'},
            {'frame': edit.decode, 'sound': 'checkout confirmation beep'}]
    (WORK / 'foley-cues.json').write_text(json.dumps(cues, indent=2), encoding='utf-8')
    mastered = master(foley, WORK / 'voice.wav', WORK, duration, control_foley=True)
    audio = WORK / 'delivery-audio.m4a'
    trim_audio(mastered, audio, duration)
    return audio


def spans_symbol(line, box_x):
    bottom, top = sorted(line, key=lambda point: point[2])
    code_bottom, code_top = 1.152 - .090, 1.152 + .090
    if bottom[2] > code_bottom or top[2] < code_top:
        return False
    return all(abs(bottom[0] + (top[0] - bottom[0]) * (z - bottom[2]) / (top[2] - bottom[2]) - box_x) <= .061
               for z in (code_bottom, code_top))


def audit(edit):
    count = edit.plan['count']
    if set(map(int, edit.anchors)) != set(range(count)):
        raise RuntimeError('The full frame sequence is incomplete.')
    rows = [edit.anchors[str(i)] for i in range(count)]
    replay = edit.plan['beats'][3]['frame']
    opening = edit.plan['beats'][0]['stop']
    for index in range(opening):
        first, second = rows[index], rows[index + replay]
        if first['camera'] != second['camera'] or first['x'] != second['x'] or first['age'] != second['age']:
            raise RuntimeError('The matched replay changed the camera or carton motion.')
    if any(spans_symbol(row['lines'][0], row['x']) for row in rows[:opening]):
        raise RuntimeError('The single-angle demonstration should miss the full barcode.')
    if not spans_symbol(rows[edit.decode]['lines'][1], rows[edit.decode]['x']):
        raise RuntimeError('The success sweep does not cross the full barcode and both quiet margins.')
    if [i for i, row in enumerate(rows) if row['decoded']] != list(range(edit.decode, count)):
        raise RuntimeError('The checkout readout is out of sync.')
    last = None
    largest = (0., 0)
    exposure_change = 0.
    for i, row in enumerate(rows):
        with Image.open(edit.plate(i)) as source:
            # Average fine barcode stripes before testing for abrupt changes in framing or light.
            luminance = source.convert('L').resize((90, 160)).filter(ImageFilter.GaussianBlur(2.4))
            low = np.asarray(luminance, dtype=np.int16)
        if np.ptp(low) < 25:
            raise RuntimeError(f'Blank image at frame {i}.')
        if last is not None and i != replay:
            difference = low - last
            delta = float(np.abs(difference).mean())
            exposure = float(abs(difference.mean()))
            largest = max(largest, (delta, i))
            exposure_change = max(exposure_change, exposure)
            if delta > 16 or exposure > 8:
                raise RuntimeError(f'Abrupt change within a moving shot at frame {i}.')
        last = low
    return {'matching_opening_frames': opening, 'one_angle_reads': False, 'two_angle_reads': True,
            'decode_frame': edit.decode, 'maximum_luma_delta': round(largest[0], 3),
            'worst_frame': largest[1], 'maximum_mean_exposure_change': round(exposure_change, 3)}


def finish(edit):
    count = edit.plan['count']
    checks = audit(edit)
    pending = WORK / 'encoding.mp4'
    make_movie(edit, list(range(count)), SIZE, pending, soundtrack(edit), software=True)
    verify(pending, SIZE, FPS, count)
    sync = check_voice_sync(pending, edit)
    loudness, peak = levels(measure(pending))
    encoded_review(pending, review_frames(edit), WORK / 'encoded-review.jpg', count)
    edit.render(61, cover=True).save(WORK / 'cover.png')
    plans = []
    for beat, focus in zip(edit.plan['beats'], ('red line and register', 'barcode stripes',
                                                'laser emitter and mirrors', 'complete scan and register'), strict=True):
        plans.append({'frames': [beat['frame'], beat['stop']], 'narration': beat['narration'],
                      'action': beat['action'], 'focus': focus})
    (WORK / 'shot-plan.json').write_text(json.dumps(plans, indent=2, ensure_ascii=False), encoding='utf-8')
    qa = {'mode': 'B', 'duration_sec': count / FPS, 'frames': count, 'fps': FPS, 'resolution': SIZE,
          'narration_speed': edit.plan['audio']['speed'], 'full_decode': 'pass', 'lufs': loudness,
          'dbtp': peak, 'voice_sync': sync, 'continuity': checks, 'retaken_frames': sorted(edit.retaken),
          'gpu': json.loads((edit.frames / 'gpu.json').read_text(encoding='utf-8'))}
    (WORK / 'qa.json').write_text(json.dumps(qa, indent=2), encoding='utf-8')
    pending.replace(WORK / f'{SLUG}.mp4')


def deliver():
    qa = json.loads((WORK / 'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode'] != 'pass':
        raise RuntimeError('The export must pass verification before delivery.')
    root = Path('C:/clipping/The motion lab')
    media = (('MP4', WORK / f'{SLUG}.mp4', root / f'{SLUG}.mp4'),
             ('Cover', WORK / 'cover.png', root / 'thumbnails' / f'{SLUG}.png'),
             ('English captions', WORK / 'captions.srt', root / 'captions' / f'{SLUG}.srt'))
    for _, source, target in media:
        if not source.is_file() or (target.exists() and file_hash(target) != file_hash(source)):
            raise RuntimeError(f'Delivery file conflict at {target}.')
    for _, source, target in media:
        if not target.exists():
            scratch = target.with_suffix(target.suffix + '.pending')
            shutil.copy2(source, scratch)
            if file_hash(source) != file_hash(scratch):
                raise RuntimeError(f'Delivery copy failed for {source.name}.')
            scratch.replace(target)
    notes = root / 'YouTube Publishing.md'
    heading = f'## {TITLE}'
    if heading not in notes.read_text(encoding='utf-8-sig').splitlines():
        files = ' · '.join(f'[{tag}](<{target.as_posix()}>)' for tag, _, target in media)
        refs = '\n'.join(f'- [{name}]({url})' for name, url in SOURCES)
        with notes.open('a', encoding='utf-8') as stream:
            stream.write(f'\n\n{heading}\n\n'
                         'Why can one checkout laser miss a sideways barcode and then read it without turning the box? '
                         'Follow one beam through the mirrors and replay the same pass.\n\n'
                         '#Engineering #HowItWorks #Barcode #Checkout #MotionLAB\n\n'
                         f'- {files}\n'
                         f'- Mode B, {qa["duration_sec"]:.2f}s, 1080 × 1920 at 30 fps. Cover source at 2.03s. '
                         'Editorial score 9/10.\n'
                         '- Original Blender checkout and packaging, Kokoro narration, and original synthetic Foley.\n'
                         f'- Full decode passed. Audio measured {qa["lufs"]:.1f} LUFS and {qa["dbtp"]:.1f} dBTP.\n'
                         f'{refs}\n')
    print(media[0][2], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('proof', 'proof-retake', 'proof-contact', 'frames', 'deliver'))
    parser.add_argument('--motion', action='store_true')
    args = parser.parse_args()
    if args.stage == 'deliver':
        deliver()
    else:
        edit = ScannerEdit(KEY, args.stage)
        if args.stage == 'frames':
            finish(edit)
        else:
            contact_sheet(edit, review_frames(edit), edit.frames / 'contact-sheet.jpg')
            if args.motion:
                selected = sorted(map(int, edit.anchors))
                make_movie(edit, selected, (432, 768), edit.frames / 'motion-proof.mp4', software=True)
