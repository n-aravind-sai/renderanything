"""Assemble and verify the five Three.js Cracked Watch remakes."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

import master_audio
from render import encode, verify
from reverse_decision_cracked_watch import EPISODES
from reverse_decision_key_drain_three import check_decoded
from reverse_decision_vnext_audio import Foley, Note, mix_motion


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'renders' / 'reverse-decision' / 'cracked-watch-three'
SOURCE, EXPORT = (540, 960), (1080, 1920)
FPS, TOTAL = 30, 540
CUES = json.loads((ROOT / 'experiments' / 'reverse-decision-character' / 'cracked-watch-cues.json').read_text())
COVERS = (72, 232, 241, 339, 90)


def still(folder, frame):
    with Image.open(folder / 'frames' / f'f{frame:04}.jpg') as image:
        return image.convert('RGB')


def audio(ep, scratch):
    i = ep.number - 24
    marks = CUES[i]
    fail, save, clue = (marks[key] for key in ('fail', 'save', 'clue'))
    effects = [Foley(32, 'foley-fabric-slide', -23, -.17, .92),
               Foley(fail, ep.impact, -12, .16, .94),
               Foley(153, 'notification-failure-low', -15, 0, .94),
               Foley(172, 'reverse-whoosh-short-soft', -13, -.19, .84),
               Foley(198, 'data-tick', -16, -.14, .76),
               Foley(save, ep.saved, -11, -.05, 1.06),
               Foley(clue, 'data-tick' if i > 0 else 'foley-paper-touch', -17, .17, .87),
               Foley(517, 'foley-card-slide', -18, -.15, .90)]
    effects.extend(Foley(frame, fx, -18, .19, .96) for frame, fx in marks['follow'])
    tone = (67, 64, 62, 60, 57)[i]
    notes = [Note(1, tone-12, 35, -21, 'bell', -.22),
             Note(19, tone-5, 23, -22, 'pluck', -.12),
             Note(41, tone, 27, -18, 'bell', .13),
             Note(fail-9, tone+3, 19, -19, 'pluck', .19),
             Note(fail, tone-20, 40, -14, 'bell', .11),
             Note(fail+26, tone-15, 25, -20, 'pluck', -.13),
             Note(198, tone+4, 24, -17, 'bell', -.18),
             Note(save, tone-12, 33, -16, 'chip', -.07),
             Note(save+16, tone-5, 37, -17, 'bell', .16),
             Note(save+36, tone+2, 29, -19, 'pluck', -.17),
             Note(305, tone-1, 27, -21, 'bell', .17),
             Note(352, tone-10, 38, -20, 'pluck', -.10),
             Note(clue, tone-17, 45, -17, 'bell', .13),
             Note(465, tone-4, 34, -19, 'bell', -.15),
             Note(495, tone-10, 25, -22, 'pluck', .11),
             Note(534, tone-12, 6, -23, 'pluck', -.12)]
    notes.extend(Note(frame, tone + 4 - i*3, 10, -19, 'chip', pan)
                 for i, (frame, pan) in enumerate(((165, -.19), (169, .15), (174, -.12), (179, .17))))
    return mix_motion(scratch, TOTAL, FPS, effects, notes, (), save)


def cover(ep, folder, prefix):
    picture = still(folder, COVERS[ep.number - 24]).resize(EXPORT, Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(picture)
    draw.rectangle((28, 28, 1052, 298), fill='#28232e', outline='#d8b795', width=3)
    draw.text((76, 51), 'REVERSE DECISION', fill='#d9ad7d', font=ImageFont.truetype('bahnschrift.ttf', 36))
    font = ImageFont.truetype('bahnschrift.ttf', 87)
    for i, title in enumerate(ep.cover):
        draw.text((73, 99 + 87*i), title, fill='#f3ddb1', font=font, stroke_fill='#f3ddb1', stroke_width=1)
    picture.save(folder / f'{prefix}-cover.png', optimize=True)


def review(ep, folder):
    mark = CUES[ep.number - 24]
    frames = sorted({0, 36, mark['fail']-1, mark['fail'], mark['fail']+1, 104, 153, 177, 197, 198,
                     mark['save']-1, mark['save'], mark['save']+1, 287, 337, mark['clue'], 473, 539})
    w, h, columns = 146, 260, 6
    sheet = Image.new('RGB', (w*columns, 3*(h+22)), '#28232e')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('consola.ttf', 13)
    for i, frame in enumerate(frames):
        x, y = i % columns*w, i // columns*(h+22)
        sheet.paste(still(folder, frame).resize((w, h), Image.Resampling.LANCZOS), (x, y+22))
        draw.text((x+6, y+4), f'{frame:03} · {frame/FPS:.2f}s', font=font, fill='#f3ddb1')
    sheet.save(folder / 'numbered-review.jpg', quality=92)


def finish(ep):
    folder = WORK / str(ep.number)
    prefix = f'{ep.number}-{ep.slug}-threejs'
    geometry = json.loads((folder / 'contact-geometry.json').read_text())
    if len(geometry) != TOTAL or any(row['overlaps'] for row in geometry):
        raise RuntimeError(f'Collision or missing pose in {ep.title}')
    max_reach = max(max(row['errors']) for row in geometry)
    if max_reach > .025:
        raise RuntimeError(f'Grip target exceeds reach in {ep.title}')
    for a, b in ((0, 539), (197, 198)):
        if still(folder, a).tobytes() != still(folder, b).tobytes():
            raise RuntimeError(f'Loop or matched cut differs in {ep.title} at {a} and {b}')
    review(ep, folder)
    cover(ep, folder, prefix)
    with TemporaryDirectory(dir=folder) as scratch:
        scratch = Path(scratch)
        candidate = scratch / f'{prefix}.mp4'
        encode(candidate, audio(ep, scratch), (still(folder, n) for n in range(TOTAL)), SOURCE, EXPORT, FPS, 'lanczos')
        verify(candidate, EXPORT, FPS, TOTAL)
        levels = master_audio.levels(master_audio.measure(candidate))
        report = {'frames': TOTAL, 'collision_frames': 0, 'maximum_reach_error': max_reach,
                  'lufs': levels[0], 'peak_dbtp': levels[1], **check_decoded(candidate)}
        candidate.replace(folder / candidate.name)
        (folder / 'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(f'{ep.title} verified', flush=True)


if __name__ == '__main__':
    parse = argparse.ArgumentParser(description=__doc__)
    parse.add_argument('episodes', nargs='*', type=int)
    allowed = parse.parse_args().episodes or range(24, 29)
    if any(number not in range(24, 29) for number in allowed):
        parse.error('Use episode numbers 24 through 28')
    for ep in EPISODES:
        if ep.number in allowed:
            finish(ep)
