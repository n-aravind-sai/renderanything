"""Assemble and verify the 3D remake of Reverse Decision's The Key at the Drain."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import master_audio
from render import encode, verify
from reverse_decision_vnext_audio import Foley, Note, mix_motion


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'renders' / 'reverse-decision' / 'key-drain-three'
FPS, TOTAL = 30, 540
SOURCE, EXPORT = (540, 960), (1080, 1920)
SLUG = '23-the-key-at-the-drain-threejs'


def image_at(frame):
    with Image.open(WORK / 'frames' / f'f{frame:04}.jpg') as image:
        return image.convert('RGB')


def score(folder):
    cues = [
        Foley(16, 'click-latch-soft', -25, .086, 1.21),
        Foley(39, 'foley-fabric-slide', -21, -.14, .86),
        Foley(62, 'click-tap-firm', -11, .12, .92),
        Foley(71, 'foley-wood-slide', -15, .22, 1.26),
        Foley(83, 'reverse-whoosh-short-soft', -22, .24, 1.3),
        Foley(104, 'impact-light-hard', -11, .09, 1.41),
        Foley(108, 'click-latch-soft', -16, .10, .77),
        Foley(153, 'notification-failure-low', -15, -.08, .95),
        Foley(172, 'reverse-whoosh-short-strong', -13, -.24, .84),
        Foley(198, 'data-tick', -14, -.13, .78),
        Foley(214, 'foley-fabric-touch', -19, -.22, .93),
        Foley(224, 'click-tap-firm', -13, .10, 1.04),
        Foley(233, 'foley-wood-slide', -19, .15, 1.19),
        Foley(246, 'click-latch-soft', -13, -.08, .95),
        Foley(250, 'click-tap-soft', -21, -.12, 1.16),
        Foley(277, 'foley-fabric-slide', -24, -.16, 1.2),
        Foley(356, 'impact-light-soft', -24, .24, 1.15),
        Foley(364, 'impact-light-soft', -22, .20, .93),
        Foley(372, 'click-tap-soft', -22, .20, .73),
        Foley(379, 'impact-light-soft', -24, .19, 1.09),
        Foley(426, 'click-tap-soft', -13, .19, .78),
        Foley(433, 'data-tick', -18, .14, .78),
        Foley(471, 'click-latch-soft', -20, -.09, 1.28),
        Foley(518, 'foley-card-slide', -15, -.22, 1.08),
    ]
    notes = [
        Note(2, 53, 34, -20, 'bell', -.15), Note(18, 60, 19, -21, 'pluck', .10),
        Note(34, 65, 17, -19, 'pluck', -.06), Note(46, 69, 17, -17, 'bell', .1),
        Note(58, 72, 16, -17, 'pluck', .16), Note(72, 67, 19, -17, 'bell', .23),
        Note(84, 63, 20, -20, 'pluck', .25), Note(94, 56, 16, -19, 'chip', .08),
        Note(104, 41, 34, -13, 'bell', -.08), Note(126, 50, 22, -23, 'pluck'),
        Note(164, 71, 13, -18, 'chip', .14), Note(169, 67, 10, -19, 'chip', -.08),
        Note(174, 62, 10, -18, 'chip', .12), Note(179, 57, 13, -20, 'chip', -.14),
        Note(198, 74, 18, -15, 'bell', -.10), Note(209, 57, 17, -18, 'pluck', -.17),
        Note(224, 64, 20, -18, 'pluck', .13), Note(235, 68, 13, -20, 'pluck', -.05),
        Note(246, 72, 38, -15, 'bell', -.12), Note(250, 60, 31, -16, 'bell', .16),
        Note(280, 64, 32, -20, 'pluck', -.17), Note(301, 69, 46, -21, 'bell', .10),
        Note(328, 57, 33, -21, 'pluck', .09), Note(353, 52, 26, -18, 'pluck', -.12),
        Note(370, 59, 32, -20, 'bell', .24), Note(386, 61, 36, -20, 'pluck', .15),
        Note(426, 47, 34, -17, 'bell', .22), Note(438, 64, 32, -19, 'bell', -.15),
        Note(464, 53, 39, -21, 'bell', -.09), Note(494, 60, 24, -21, 'pluck', .12),
        Note(534, 53, 7, -24, 'pluck', -.12),
    ]
    return mix_motion(folder, TOTAL, FPS, cues, notes, (), 246)


def cover():
    picture = image_at(335).resize(EXPORT, Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(picture)
    draw.rectangle((27, 26, 1053, 297), fill='#28232e', outline='#d8b795', width=4)
    draw.text((72, 54), 'REVERSE DECISION', fill='#dbb483', font=ImageFont.truetype('bahnschrift.ttf', 36))
    draw.text((67, 116), 'KEY VS. DRAIN', fill='#f3ddb1', font=ImageFont.truetype('bahnschrift.ttf', 121),
              stroke_fill='#f3ddb1', stroke_width=1)
    picture.save(WORK / f'{SLUG}-cover.png', optimize=True)


def review():
    frames = (0, 36, 62, 73, 83, 100, 105, 120, 153, 178, 197, 198,
              221, 224, 242, 244, 245, 246, 255, 277, 305, 377, 415, 426, 441, 475, 532, 539)
    w, h, columns = 134, 238, 7
    sheet = Image.new('RGB', (columns * w, 4 * (h + 24)), '#28232e')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('consola.ttf', 13)
    for i, frame in enumerate(frames):
        x, y = i % columns * w, i // columns * (h + 24)
        sheet.paste(image_at(frame).resize((w, h), Image.Resampling.LANCZOS), (x, y + 24))
        draw.text((x + 6, y + 4), f'{frame:03} / {frame / FPS:.2f}s', font=font, fill='#f3ddb1')
    sheet.save(WORK / 'numbered-review.jpg', quality=92)


def check_decoded(path):
    frames = (0, 197, 198, 539)
    select = '+'.join(f'eq(n\\,{n})' for n in frames)
    scaled = (270, 480)
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-an', '-vf',
                                   f'select={select},scale={scaled[0]}:{scaled[1]}', '-fps_mode', 'passthrough',
                                   '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'])
    data = np.frombuffer(raw, dtype=np.uint8).astype(np.float32).reshape((4, scaled[1], scaled[0], 3))
    loop = float(np.abs(data[0] - data[3]).mean())
    reset = float(np.abs(data[1] - data[2]).mean())
    if loop > 1.4 or reset > 1.4:
        raise RuntimeError(f'Encoded frames shifted at return or loop. Loop {loop:.3f}, return {reset:.3f}')
    return {'loop_mean_difference': round(loop, 3), 'return_mean_difference': round(reset, 3)}


def main():
    geometry = json.loads((WORK / 'contact-geometry.json').read_text(encoding='utf-8'))
    if len(geometry) != TOTAL or any(row['overlaps'] for row in geometry):
        raise RuntimeError('Review the per-frame ledge collision report before exporting')
    for a, b in ((0, 539), (36, 197), (197, 198)):
        if image_at(a).tobytes() != image_at(b).tobytes():
            raise RuntimeError(f'Source loop or reset frames diverged at frames {a} and {b}')
    review()
    cover()
    with TemporaryDirectory(dir=WORK) as scratch:
        scratch = Path(scratch)
        next_master = scratch / f'{SLUG}.mp4'
        encode(next_master, score(scratch), (image_at(f) for f in range(TOTAL)), SOURCE, EXPORT, FPS, scaling='lanczos')
        verify(next_master, EXPORT, FPS, TOTAL)
        lufs, peak = master_audio.levels(master_audio.measure(next_master))
        stats = {'frames': TOTAL, 'lufs': lufs, 'peak_dbtp': peak,
                 'ledge_collision_frames': 0,
                 'max_contact_error': max(max(row['errors']) for row in geometry), **check_decoded(next_master)}
        (WORK / 'verification.json').write_text(json.dumps(stats, indent=2), encoding='utf-8')
        next_master.replace(WORK / next_master.name)
        print(stats, flush=True)


if __name__ == '__main__':
    main()
