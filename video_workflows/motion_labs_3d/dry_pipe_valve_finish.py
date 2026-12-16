"""Composite, verify, and deliver the approved differential dry-pipe valve Short."""

from bisect import bisect_right
import json
import math
from pathlib import Path
import shutil

import av
import numpy as np
from PIL import Image, ImageDraw

from dry_pipe_valve import COVER, KEY, SLUG, TITLE, WORK
from episodes import FPS, SIZE
from finish import contact_sheet
from handoff import file_hash
from mechanism_finish import (RATE, Edit, add, check_voice_sync, cue_sound, encoded_review,
                              levels, make_movie, master, measure, report, trim_audio, verify,
                              write_wav)
from motion_lab_type import AMBER, SHADOW, WHITE, caption, cover_title, face, wordmark


CYAN = '#8fe8ff'
BLUE = '#58b4ff'
CORAL = '#ff7d6b'


def tag(draw, text_str, xy, color=WHITE, size=32, anchor='ms'):
    x, y = xy
    font = face(size, 'SemiBold')
    draw.text((x, y + 3), text_str, fill=SHADOW, font=font, anchor=anchor, stroke_width=4, stroke_fill=SHADOW)
    draw.text((x, y), text_str, fill=color, font=font, anchor=anchor)


def callout(draw, label_str, text_xy, target_pt, color=AMBER):
    tx, ty, tz = target_pt
    if not (45 < tx < 1035 and 240 < ty < 1510 and tz > 0):
        return
    ax, ay = text_xy
    elbow = (ax, ay + (24 if ay < ty else -24))
    draw.line((text_xy, elbow, (tx, ty)), fill=SHADOW, width=8)
    draw.line((text_xy, elbow, (tx, ty)), fill=color, width=4)
    draw.ellipse((tx - 8, ty - 8, tx + 8, ty + 8), fill=color, outline=SHADOW, width=3)
    tag(draw, label_str, (ax, ay - 10 if ay < ty else ay + 34), color=color, size=31)


class DryPipeEdit(Edit):
    def graphics(self, draw, beat, u, info):
        pts = info['points']
        p = self.plan['picture_events']
        ev = self.plan['events']
        frame = round(self.plan['beats'][beat]['frame'] + u * (self.plan['beats'][beat]['stop'] - self.plan['beats'][beat]['frame']))

        if beat == 0:
            ag = pts['air_gauge']
            wg = pts['water_gauge']
            if ag[2] > 0:
                tag(draw, 'AIR: 25 PSI', (ag[0], ag[1] - 78), color=CYAN, size=34)
            if wg[2] > 0:
                tag(draw, 'WATER: 100 PSI', (wg[0], wg[1] + 95), color=BLUE, size=34)
            if 76 <= frame <= 165:
                tag(draw, 'DRY PIPE (AIR ONLY)', (540, 415), color=CYAN, size=32)
        elif beat == 1:
            tag(draw, '1:1 EQUAL AREA TEST', (540, 420), color=AMBER, size=38)
            if frame >= p['naive_open']:
                tag(draw, '100 PSI > 25 PSI  •  PIPE FREEZES', (540, 1468), color=CORAL, size=34)
        elif beat == 2:
            tag(draw, '6:1 DIFFERENTIAL CLAPPER', (540, 395), color=AMBER, size=36)
            if frame >= ev['water_ring'] - 8:
                callout(draw, 'WATER SEAT (1×)', (230, 1290), pts['water_seat'], color=BLUE)
            if frame >= ev['air_ring'] - 8:
                callout(draw, 'AIR SEAT (6×)', (810, 565), pts['air_seat'], color=CYAN)
                tag(draw, '25 PSI × 6  >  100 PSI × 1', (540, 1468), color=WHITE, size=34)
        elif beat == 3:
            ag = pts['air_gauge']
            if ag[2] > 0:
                tag(draw, f'AIR: {round(info["air_psi"])} PSI', (ag[0] - 10, ag[1] - 78),
                    color=CORAL if info['air_psi'] < 17 else CYAN, size=34)
            if frame >= p['clapper_lift']:
                tag(draw, 'SLOWED MECHANISM VIEW', (540, 1468), color=CYAN, size=30)
                callout(draw, 'BRONZE LATCH', (830, 740), pts['latch'], color=AMBER)
        elif beat == 4 and frame < p['loop_start']:
            if frame >= p['latch_click']:
                callout(draw, 'LATCH LOCKED', (820, 740), pts['latch'], color=AMBER)
            if frame >= p['pipe_full'] - 16:
                tag(draw, 'DRY PIPE FLOODED', (540, 405), color=BLUE, size=38)

    def styled(self, picture, frame, cover=False):
        draw = ImageDraw.Draw(picture)
        wordmark(draw)
        if cover:
            cover_title(draw, COVER.splitlines())
            return picture
        beat = bisect_right(self.beat_starts, frame) - 1
        row = self.plan['beats'][beat]
        u = (frame - row['frame']) / (row['stop'] - row['frame'])
        self.graphics(draw, beat, u, self.anchors[str(frame)])
        if frame < 75:
            cover_title(draw, COVER.splitlines())
        page = bisect_right(self.page_starts, frame) - 1
        if page >= 0:
            start, end, words = self.pages[page]
            following = self.page_starts[page + 1] if page + 1 < len(self.pages) else end + 3
            if start <= frame < min(following, end + 3):
                caption(draw, words)
        return picture

    def render(self, frame, layer=None, cover=False):
        with Image.open(self.frames / f'{frame:04}.jpg') as source:
            picture = source.convert('RGB')
        if picture.size != SIZE:
            picture = picture.resize(SIZE, Image.Resampling.LANCZOS)
        if self.frames.name.startswith('proof'):
            return picture
        return self.styled(picture, frame, cover)


def proof_checks(edit):
    count = edit.plan['count']
    p = edit.plan['picture_events']
    rows = [edit.anchors[str(n)] for n in range(count)]
    for f in (0, 25, 59):
        pts = rows[f]['points']
        for name in ('air_gauge', 'water_gauge', 'drain_handle'):
            x, y, z = pts[name]
            if not (40 < x < 1040 and 240 < y < 1600 and z > 0):
                raise RuntimeError(f'{name} fell outside phone safe framing at frame {f}: {pts[name]}')
    if max(rows[i]['naive_open'] for i in range(edit.plan['beats'][1]['frame'], edit.plan['beats'][1]['stop'])) < 0.95:
        raise RuntimeError('The naive 1:1 flap failed to blow open.')
    if any(rows[i]['clapper_deg'] > 0.5 for i in range(edit.plan['beats'][2]['frame'], edit.plan['beats'][2]['stop'])):
        raise RuntimeError('The 6:1 clapper moved prematurely before bulb release.')
    if rows[p['latch_click']]['clapper_deg'] < 48 or rows[p['latch_click']]['latch_deg'] < 8:
        raise RuntimeError('The clapper did not clear and lock behind the bronze latch.')
    if rows[p['pipe_full']]['water_level'] < 0.95 or rows[p['pipe_full']]['spray'] < 0.7:
        raise RuntimeError('The dry pipe did not visibly flood to the open sprinkler.')
    if rows[-1]['clapper_deg'] > 0.1 or rows[-1]['points']['air_gauge'] != rows[0]['points']['air_gauge']:
        raise RuntimeError('The final frame did not return cleanly to the opening composition.')
    return {
        'air_psi_start': rows[0]['air_psi'],
        'air_psi_trip': rows[p['clapper_lift']]['air_psi'],
        'latch_clapper_deg': rows[p['latch_click']]['clapper_deg'],
        'pipe_full_water': rows[p['pipe_full']]['water_level'],
        'loop_delta_deg': abs(rows[-1]['clapper_deg'] - rows[0]['clapper_deg']),
    }


def assemble(kind):
    edit = DryPipeEdit(KEY, kind, work=WORK)
    count = edit.plan['count']
    if kind.startswith('proof'):
        available = sorted(map(int, edit.anchors))
        repeat = [available[bisect_right(available, i) - 1] for i in range(count)]
        out = WORK / f'{kind}-muted.mp4'
        make_movie(edit, repeat, (432, 768), out, software=True)
        with av.open(str(out)) as video:
            if video.streams.audio or sum(1 for _ in video.decode(video=0)) != count:
                raise RuntimeError('The muted movement preview did not decode.')
        contact_sheet(edit, available[:32], WORK / f'{kind}-contact-sheet.jpg')
        return
    evidence = proof_checks(edit)
    p = edit.plan['picture_events']
    ev = edit.plan['events']
    rng = np.random.default_rng(7071)
    clock = np.arange(round(count * RATE / FPS)) / RATE
    noise = np.convolve(rng.uniform(-1, 1, len(clock)), np.hanning(161) / 80, mode='same')
    hum = 0.018 * noise + 0.008 * np.sin(math.tau * 88 * clock)
    bed = np.stack((hum, 0.93 * np.roll(hum, 19)), axis=1)
    cues = (
        (ev['drain'], 'catch', 260, 0.20),
        (p['xray_start'], 'rise', 210, 0.14),
        (p['naive_open'], 'thud', 135, 0.32),
        (ev['air_ring'], 'catch', 290, 0.16),
        (p['bulb_pop'], 'bite', 420, 0.28),
        (p['clapper_lift'], 'metal', 145, 0.20),
        (p['latch_click'], 'catch', 240, 0.34),
        (p['pipe_full'] - 18, 'bubble', 190, 0.26),
        (p['loop_start'], 'metal', 180, 0.15),
    )
    for f, sample, pitch, gain in cues:
        add(bed, f / FPS, cue_sound(sample, pitch, rng) * gain, -0.02)
    ramp = np.linspace(0, 1, round(0.05 * RATE))[:, None]
    bed[:len(ramp)] *= ramp
    bed[-len(ramp):] *= ramp[::-1]
    foley = WORK / 'foley.wav'
    audio = WORK / 'delivery-audio.m4a'
    write_wav(foley, bed, RATE)
    (WORK / 'foley-cues.json').write_text(json.dumps(
        [{'frame': f, 'cue': cue} for f, cue, _, _ in cues], indent=2), encoding='utf-8')
    trim_audio(master(foley, WORK / 'voice.wav', WORK, count / FPS, control_foley=True), audio, count / FPS)
    output = WORK / 'encoding.mp4'
    make_movie(edit, range(count), SIZE, output, audio, software=True)
    verify(output, SIZE, FPS, count)
    sync = check_voice_sync(output, edit)
    lufs, peak = levels(measure(output))
    report(lufs, peak)
    cover_frame = 20
    edit.render(cover_frame, cover=True).save(WORK / 'cover.png')
    encoded_review(output, [0, 45, p['naive_open'] + 10, ev['air_ring'], p['bulb_pop'],
                            p['clapper_lift'] + 45, p['latch_click'], p['pipe_full'], count - 1],
                   WORK / 'encoded-review.jpg', count)
    gpu = json.loads((edit.frames / 'gpu.json').read_text(encoding='utf-8'))
    (WORK / 'qa.json').write_text(json.dumps({
        'full_decode': 'pass', 'duration': count / FPS, 'frames': count,
        'lufs': lufs, 'dbtp': peak, 'voice_sync': sync, 'picture': evidence,
        'gpu': gpu, 'cover_sec': cover_frame / FPS,
    }, indent=2), encoding='utf-8')
    output.replace(WORK / f'{SLUG}.mp4')


def deliver():
    target = Path('C:/clipping/The motion lab')
    qa = json.loads((WORK / 'qa.json').read_text(encoding='utf-8'))
    if not (qa['full_decode'] == 'pass' and qa['duration'] <= 35 and abs(qa['lufs'] + 14) <= 1
            and qa['dbtp'] <= -1 and qa['gpu']['renderer'] == 'NVIDIA GeForce RTX 4050 Laptop GPU'):
        raise RuntimeError('The master did not pass its delivery checks.')
    files = (
        (WORK / f'{SLUG}.mp4', target / f'{SLUG}.mp4'),
        (WORK / 'cover.png', target / 'thumbnails' / f'{SLUG}.png'),
        (WORK / 'captions.srt', target / 'captions' / f'{SLUG}.srt'),
    )
    for source, destination in files:
        if destination.exists() and file_hash(source) != file_hash(destination):
            raise RuntimeError(f'Delivery already exists at {destination}.')
    for source, destination in files:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            staged = destination.with_suffix(destination.suffix + '.pending')
            shutil.copyfile(source, staged)
            if file_hash(source) != file_hash(staged):
                raise RuntimeError(f'Copy verification failed for {source.name}.')
            staged.replace(destination)

    links = ' · '.join(f'[{label}](<{destination.as_posix()}>)' for label, (_, destination) in
                       zip(('MP4', 'Cover', 'English captions'), files, strict=True))
    packet = f"""## {TITLE}

Why doesn't 100 PSI of city water blast into a frozen parking garage's dry sprinkler pipes? Inside this cast-iron valve, 25 PSI of air pushes on a ring six times wider than the water inlet—until heat pops one sprinkler bulb.

#Engineering #FireSprinkler #HowItWorks #Physics #MotionLAB

- {links}
- Mode B. {qa['duration']:.2f}s at 1080 × 1920 and 30 fps. Cover at {qa['cover_sec']:.2f}s. Editorial pitch score 9.75/10.
- Full decode and narration sync passed. Mix {qa['lufs']:.1f} LUFS and {qa['dbtp']:.1f} dBTP.
- Original Blender animation, local Kokoro narration, and synthesized riser-room Foley. Captions and cover use the shared Bahnschrift typography.
- Pinned comment draft. Have you ever noticed the air pressure gauge sitting lower than the water gauge on a garage sprinkler riser?
- [NFPA 13 dry-pipe sprinkler systems](https://www.nfpa.org/)
- [Viking Model F-1/F-2 differential dry valve data](https://www.vikinggroupinc.com/)
- [Tyco Model DPV-1 differential ratio TFP1020](https://www.tyco-fire.com/)
"""
    notes = target / 'YouTube Publishing.md'
    existing = notes.read_bytes()
    if f'## {TITLE}'.encode('utf-8') not in existing.splitlines():
        pending = notes.with_suffix('.md.pending')
        pending.write_bytes(existing.rstrip() + b'\n\n' + packet.encode('utf-8'))
        if notes.read_bytes() != existing:
            raise RuntimeError('The publishing log changed while preparing the handoff.')
        pending.replace(notes)
    (WORK / 'publishing.md').write_text(packet, encoding='utf-8')
    print(files[0][1], flush=True)
