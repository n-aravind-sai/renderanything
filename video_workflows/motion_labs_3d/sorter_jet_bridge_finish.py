"""Caption, mix, verify and hand off the two approved Motion LAB Shorts."""

import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from mechanism_batch import FPS, SIZE, WORK
from mechanism_finish import (CYAN, DARK, GOLD, RATE, WHITE, Edit, add, check_voice_sync,
                              contact_sheet, cue_sound, encoded_review, file_hash, label, levels,
                              make_movie, master, measure, text, trim_audio, verify, write_wav)
from mechanism_render import selections
from sorter_jet_bridge import BRIDGE, EPISODES, SORTER


REVISION_NOTES = {
    SORTER: 'The camera looks up from beneath the slats to show the selected guide pins taking the diagonal rail.',
    BRIDGE: 'A fixed start-height line and a moving marker on the nose show the aircraft rise in the opening shot.',
}
NOSE_PAINT_SEAM = (-12.13, -.85 * math.cos(.405), 3.29 - .85 * math.sin(.405))


class TransportEdit(Edit):
    def __init__(self, key, kind):
        super().__init__(key, kind)
        self.retakes = self.work/'frames-retake'
        retake_index = self.retakes/'anchors.json'
        replacement = json.loads(retake_index.read_text(encoding='utf-8')) if kind == 'frames' and retake_index.exists() else {}
        self.retake_frames = set(map(int, replacement))
        self.anchors.update(replacement)

    def plate(self, frame):
        folder = self.retakes if frame in self.retake_frames else self.frames
        return folder/f'{frame:04}.jpg'

    def annotate_part(self, draw, name, point):
        x, y, _ = point
        label(draw, name, (round(min(859, max(220, x))), round(max(430, y - 125))), point, GOLD)

    def render(self, frame, layer=None, cover=False):
        with Image.open(self.plate(frame)) as source:
            picture = source.convert('RGB')
        if picture.size != SIZE:
            picture = picture.resize(SIZE, Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(picture)
        draw.line((73, 128, 120, 128), fill=CYAN, width=5)
        text(draw, 'THE MOTION LABS', (143, 142), 29, WHITE, 'ls')
        if cover or frame < 63:
            for i, line in enumerate(self.plan['cover'].splitlines()):
                text(draw, line, (73, 259 + i * 65), 61 if cover else 49, GOLD if i == 0 else WHITE, 'ls')
        if cover:
            return picture
        row = self.anchors[str(frame)]
        shot, points = row['shot'], row['points']
        cue = self.plan['events']
        if self.key == SORTER:
            if shot == 1 and frame >= cue['pin'] - 34:
                self.annotate_part(draw, 'STEEL GUIDE PIN', points['pin'])
            if shot == 2:
                if frame < cue['diagonal'] - 1:
                    self.annotate_part(draw, 'DIVERT SWITCH', points['gate'])
                elif frame < cue['diagonal'] + 31:
                    self.annotate_part(draw, 'DIAGONAL RAIL', points['rail'])
                elif frame < cue['contact'] - 45 and 'leading_pin' in points:
                    self.annotate_part(draw, 'GUIDE PIN', points['leading_pin'])
        elif shot == 1 and frame >= cue['struts'] - 5:
            self.annotate_part(draw, 'SHOCK STRUT', points['strut'])
        elif shot == 2:
            if cue['wheel'] - 5 <= frame < cue['rolls'] + 24:
                self.annotate_part(draw, 'AUTO-LEVEL WHEEL', points['wheel'])
            if frame >= cue['lift'] - 2:
                self.annotate_part(draw, 'LIFT COLUMN', points['lift'])
        elif shot == 3:
            self.floor_guide(draw, row)
        elif shot == 0:
            self.nose_gauge(draw, row)

        page = bisect_right(self.page_starts, frame) - 1
        if page >= 0:
            start, stop, line = self.pages[page]
            next_start = self.page_starts[page + 1] if page + 1 < len(self.pages) else stop + 3
            if start <= frame < min(next_start, stop + 3):
                text(draw, line, (540, 1650), 61)
        return picture

    def nose_gauge(self, draw, row):
        reference = self.anchors['0']
        x, y, z = NOSE_PAINT_SEAM
        initial_x, initial_y = opening_projection(reference['camera'], NOSE_PAINT_SEAM)
        nose_x, nose_y = opening_projection(row['camera'], (x, y, z + row['rise']))
        origin, baseline = round(initial_x), round(initial_y)
        marker, top = round(nose_x), round(nose_y)
        scale_x = origin + 94
        for dash in range(origin - 24, scale_x + 141, 26):
            draw.line((dash, baseline, dash + 16, baseline), fill=DARK, width=8)
            draw.line((dash, baseline, dash + 16, baseline), fill=CYAN, width=4)
        draw.line((scale_x, baseline - 63, scale_x, baseline + 23), fill=DARK, width=9)
        draw.line((scale_x, baseline - 63, scale_x, baseline + 23), fill=WHITE, width=3)
        for tick in range(baseline - 56, baseline, 14):
            draw.line((scale_x - 12, tick, scale_x + 12, tick), fill=DARK, width=7)
            draw.line((scale_x - 12, tick, scale_x + 12, tick), fill=WHITE, width=3)
        draw.line((marker, top, scale_x + 109, top), fill=DARK, width=9)
        draw.line((marker, top, scale_x + 109, top), fill=GOLD, width=5)
        draw.ellipse((marker - 7, top - 7, marker + 7, top + 7), fill=GOLD, outline=DARK, width=3)
        text(draw, 'START HEIGHT', (origin - 6, baseline + 67), 34, CYAN, 'ls')
        if baseline - top >= 7:
            text(draw, 'NOSE UP', (scale_x + 24, baseline - 43), 34, GOLD, 'ls')


    def floor_guide(self, draw, row):
        points = row['points']
        plane = tuple(round(v) for v in points['plane_floor'][:2])
        bridge = tuple(round(v) for v in points['bridge_floor'][:2])
        if not all(55 <= pt[0] <= 1025 and 500 <= pt[1] <= 1510 for pt in (plane, bridge)):
            return
        y = plane[1]
        for x in range(max(84, min(bridge[0], plane[0]) - 178), min(991, max(bridge[0], plane[0]) + 215), 29):
            draw.line((x, y, x + 15, y), fill=DARK, width=7)
            draw.line((x, y, x + 15, y), fill=CYAN, width=3)
        for xy, tint in ((plane, CYAN), (bridge, GOLD)):
            x, y = xy
            draw.ellipse((x-7, y-7, x+7, y+7), fill=tint, outline=DARK, width=3)
        if row['gap'] >= .026:
            x = min(950, bridge[0] + 83)
            draw.line((x, plane[1], x, bridge[1]), fill=GOLD, width=4)
        elif row['follow'] > .11:
            text(draw, 'FLOORS LINE UP', (540, min(1440, y + 225)), 42, CYAN)


def opening_projection(camera, point):
    """Project to the archived 22 mm opening camera without rerendering the plate."""
    cx, cy, cz = (math.cos(angle) for angle in camera[3:6])
    sx, sy, sz = (math.sin(angle) for angle in camera[3:6])
    rotation = np.array(((cz*cy, cz*sy*sx-sz*cx, cz*sy*cx+sz*sx),
                         (sz*cy, sz*sy*sx+cz*cx, sz*sy*cx-cz*sx),
                         (-sy, cy*sx, cy*cx)))
    x, y, z = rotation.T @ (np.asarray(point) - camera[:3])
    width, height = SIZE
    focal_pixels = height * 22 / 32
    return width / 2 + focal_pixels * x / -z, height / 2 - focal_pixels * y / -z


def reviewed_frames(edit):
    frames = sorted(map(int, edit.anchors))
    key = edit.key
    cue = edit.plan['events']
    final = edit.plan['count'] - 1
    if key == SORTER:
        targets = [0, 23, 47, 74, 115, cue['pin'] - 31, cue['pin'] + 4, cue['switch'] + 29,
                   cue['diagonal'] + 41, cue['contact'] - 30, cue['contact'] + 3,
                   edit.plan['beats'][3]['frame'], cue['reset'], cue['next'], final]
    else:
        targets = [0, 35, 77, 102, cue['struts'] - 22, cue['struts'] + 14, cue['struts'] + 48,
                   cue['wheel'] + 15, cue['rolls'] + 10, cue['lift'] + 15,
                   edit.plan['beats'][3]['frame'], cue['first'] + 28, cue['follow'] + 2, cue['line_up'] + 10, final]
    return sorted({min(frames, key=lambda frame: abs(frame - wanted)) for wanted in targets})


def bed(edit, clock):
    rng = np.random.default_rng(440329 if edit.key == SORTER else 247813)
    air = np.convolve(rng.uniform(-1, 1, len(clock)), np.hanning(83) / 41, mode='same')
    if edit.key == SORTER:
        motor = .012*np.sin(2*np.pi*132*clock) + .006*np.sin(2*np.pi*264*clock)
        roll = (.032 + .012*np.sin(2*np.pi*6.36*clock))*air
        mono = roll + motor
    else:
        mono = .077*air + .004*np.sin(2*np.pi*73*clock)
        cue = edit.plan['events']
        start, end = (cue['lift'] - 13)/FPS, edit.plan['beats'][2]['stop']/FPS
        run = np.interp(clock, (0, start, start+.13, end-.14, end, clock[-1]), (0,0,.013,.013,0,0))
        mono += run * (np.sin(2*np.pi*137*clock) + .31*np.sin(2*np.pi*274*clock))
    return np.stack((mono, np.roll(mono, 36)*.96), axis=1), rng


def soundtrack(edit):
    count = edit.plan['count']
    duration = count / FPS
    clock = np.arange(round(RATE*duration)) / RATE
    motor, rng = bed(edit, clock)
    cue = edit.plan['events']
    if edit.key == SORTER:
        cues = ((25,'catch',164,.18),(81,'thud',128,.11),(cue['switch']+30,'metal',355,.22),
                (cue['diagonal']+27,'bite',168,.13),(cue['contact']-44,'catch',174,.18),
                (edit.plan['beats'][3]['frame']+25,'catch',164,.18),(cue['reset']-25,'metal',301,.11))
    else:
        cues = ((18,'thud',118,.14),(61,'thud',126,.11),(cue['struts']+2,'rise',112,.09),
                (cue['rolls']+9,'metal',226,.10),(cue['lift']-11,'catch',128,.10),
                (cue['follow']-3,'rise',101,.10))
    for frame, sound, pitch, gain in cues:
        add(motor, frame / FPS, cue_sound(sound,pitch,rng)*gain, -.13 if sound == 'thud' else .1)
    edge = np.linspace(0, 1, round(.046*RATE))[:, None]
    motor[:len(edge)] *= edge
    motor[-len(edge):] *= edge[::-1]
    path = edit.work / 'foley.wav'
    write_wav(path, motor, RATE)
    (edit.work/'foley-cues.json').write_text(json.dumps([{'frame': f, 'sound': name} for f,name,*_ in cues],
                                                     indent=2), encoding='utf-8')
    encoded = master(path,edit.work/'voice.wav',edit.work,duration,control_foley=True)
    delivery = edit.work/'delivery-audio.m4a'
    trim_audio(encoded,delivery,duration)
    return delivery


def proof_checks(edit, rows):
    if edit.key == SORTER:
        replay = edit.beat_starts[3]
        intro = edit.plan['beats'][0]['stop']
        for i in range(intro):
            if any(rows[i][key] != rows[i + replay][key] for key in ('camera','drive','carton_x','second_x')):
                raise RuntimeError('The two sorter passes disagree in speed, route, or framing.')
        divert = [row for row in rows if row['shot'] == 2]
        entry = next(row for row in divert if row['shoe_y'] >= -.57)
        if entry['switch'] < .999 or divert[-1]['switch'] > .001:
            raise RuntimeError('The selected pins did not reach a pre-set switch and a later reset.')
        return {'matched_opening_frames': intro, 'gate_open_at_first_pin': entry['switch'],
                'first_box_crosses_m': max(row['carton_x'] for row in divert) - divert[0]['carton_x']}
    proof = [row for row in rows if row['shot'] == 3]
    gap_max = max(row['gap'] for row in proof)
    wheel_error = max(row['wheel_contact_error'] for row in rows)
    if len({tuple(row['camera']) for row in proof}) != 1 or gap_max < .10 or abs(proof[-1]['gap']) > .0001:
        raise RuntimeError('The fixed jet bridge proof does not show the gap appear and close.')
    if wheel_error > .00001 or max(row['wheel_turn'] for row in rows) < .9:
        raise RuntimeError('The contact wheel lost registration or failed to roll.')
    return {'illustrated_gap_m': gap_max, 'final_floor_offset_m': proof[-1]['gap'],
            'maximum_wheel_contact_error_m': wheel_error}


def picture_checks(edit):
    count = edit.plan['count']
    if set(map(int,edit.anchors)) != set(range(count)):
        raise RuntimeError('Full-resolution picture sequence is incomplete.')
    rows = [edit.anchors[str(f)] for f in range(count)]
    expected = proof_checks(edit,rows)
    previous, max_delta = None, (0.,0)
    for i,row in enumerate(rows):
        with Image.open(edit.plate(i)) as src:
            src.draft('L',(150,264))
            plate = src.convert('L').resize((90,160)).filter(ImageFilter.GaussianBlur(1.9))
            pixel = np.asarray(plate,dtype=np.int16)
        if np.ptp(pixel) < 21:
            raise RuntimeError(f'Blank or clipped picture at frame {i}.')
        if previous is not None and rows[i-1]['shot'] == row['shot']:
            difference = float(np.abs(pixel-previous).mean())
            max_delta = max(max_delta,(difference,i))
            if difference > 18:
                raise RuntimeError(f'Unexpected picture change inside shot at frame {i}.')
        previous = pixel
    return {**expected,'largest_internal_picture_delta':round(max_delta[0],3),'frame':max_delta[1]}


def audio_stream_hash(movie):
    return subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(movie), '-map', '0:a:0',
                                    '-c:a', 'copy', '-f', 'hash', '-hash', 'SHA256', '-']).strip()


def finish(edit, audio, revised=False):
    count = edit.plan['count']
    shots = picture_checks(edit)
    output = edit.work/'revision-1' if revised else edit.work
    output.mkdir(exist_ok=True)
    if revised and edit.key == SORTER:
        beat = edit.plan['beats'][2]
        if not set(range(beat['frame'], beat['stop'])).issubset(edit.retake_frames):
            raise RuntimeError('The under-belt retake is incomplete.')
        pins = [row for row in edit.anchors.values() if row['shot'] == 2 and row['camera'][2] < .4
                and 'leading_pin' in row['points']]
        ready = [row for row in pins if 80 < row['points']['leading_pin'][0] < 1000
                 and 190 < row['points']['leading_pin'][1] < 1550]
        if len(ready) < FPS * 2:
            raise RuntimeError('The underside camera does not hold the moving pins in view.')
        shots['under_belt_pin_frames_in_view'] = len(ready)
    if revised and edit.key == BRIDGE:
        start = edit.anchors['0']
        end = edit.anchors[str(edit.plan['beats'][0]['stop']-1)]
        x, y, z = NOSE_PAINT_SEAM
        displacement = opening_projection(start['camera'], NOSE_PAINT_SEAM)[1] - opening_projection(
            end['camera'], (x,y,z + end['rise']))[1]
        if start['camera'] != end['camera'] or displacement < 10:
            raise RuntimeError('The fixed nose gauge failed to show the actual upward displacement.')
        shots['nose_gauge_travel_pixels'] = round(displacement, 3)
    pending = output/'encoding.mp4'
    make_movie(edit,list(range(count)),SIZE,pending,audio,software=True)
    verify(pending,SIZE,FPS,count)
    sync = check_voice_sync(pending,edit)
    integrated, peak = levels(measure(pending))
    encoded_review(pending,reviewed_frames(edit),output/'encoded-review.jpg',count)
    if not revised:
        edit.render(32 if edit.key==SORTER else 56,cover=True).save(output/'cover.png')
    qa = {'mode':'B','duration_sec':count/FPS,'fps':FPS,'frames':count,'resolution':SIZE,
          'narration_speed':edit.plan['audio']['speed'],'full_decode':'pass','lufs':integrated,'dbtp':peak,
          'voice_sync':sync,'picture_checks':shots,
          'gpu':json.loads((edit.frames/'gpu.json').read_text(encoding='utf-8')),
          'gpu_safety':json.loads((edit.work/'frames-cli/gpu-safety.json').read_text(encoding='utf-8'))}
    if edit.retake_frames:
        qa['retaken_frames'] = sorted(edit.retake_frames)
        qa['gpu_retake_safety'] = json.loads((edit.work/'frames-retake-cli/gpu-safety.json').read_text(encoding='utf-8'))
    if revised:
        if audio_stream_hash(pending) != audio_stream_hash(edit.work/f'{edit.plan["slug"]}.mp4'):
            raise RuntimeError('The revision changed the approved audio stream.')
        qa['original_audio_stream_match'] = True
        qa['revision'] = REVISION_NOTES[edit.key]
    (output/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    ep = EPISODES[edit.key]
    brief = (f'# {ep["title"]}\n\nMode B vertical 3D Short. Concept fit PASS. Editorial score {ep["score"]}/10.\n\n'
             f'{ep["staging"]}\n\n{ep["look"]}\n\n'
             + '\n'.join(f'- [{name}]({url})' for name,url in ep['refs']) + '\n')
    (output/'episode-brief.md').write_text(brief,encoding='utf-8')
    (output/'shot-plan.json').write_text(json.dumps(edit.plan['beats'],indent=2,ensure_ascii=False),encoding='utf-8')
    pending.replace(output/f'{edit.plan["slug"]}.mp4')


def deliver_revision(key):
    work, ep = WORK/key, EPISODES[key]
    revision = work/'revision-1'
    qa = json.loads((revision/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode'] != 'pass' or qa.get('original_audio_stream_match') is not True:
        raise RuntimeError('Deliver only a verified picture revision.')
    root = Path('C:/clipping/The motion lab')
    name = f'{ep["slug"]}.mp4'
    source, original, target = revision/name, work/name, root/name
    current_hash = file_hash(target)
    revised_hash = file_hash(source)
    if current_hash != revised_hash:
        if current_hash != file_hash(original):
            raise RuntimeError(f'The channel master changed independently at {target}.')
        temp = target.with_suffix('.mp4.pending')
        shutil.copy2(source,temp)
        if file_hash(temp) != revised_hash:
            raise RuntimeError(f'Incomplete copy of {name}.')
        temp.replace(target)
    publishing = root/'YouTube Publishing.md'
    notes = publishing.read_bytes()
    heading = f'\n## {ep["title"]}'.encode('utf-8')
    first = notes.index(heading)
    end = notes.index(b'\n', first+len(heading)) + 1
    newline = b'\r\n' if notes[end-2:end] == b'\r\n' else b'\n'
    line = f'- Visual revision. {REVISION_NOTES[key]}'.encode('utf-8')
    if line not in notes:
        pending = publishing.with_suffix('.md.pending')
        pending.write_bytes(notes[:end] + newline + line + newline + notes[end:])
        pending.replace(publishing)
    print(target,flush=True)


def deliver(key):
    work, ep = WORK/key, EPISODES[key]
    qa = json.loads((work/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode'] != 'pass':
        raise RuntimeError('Deliver only the verified master.')
    root = Path('C:/clipping/The motion lab')
    slug = ep['slug']
    media = (('MP4',work/f'{slug}.mp4',root/f'{slug}.mp4'),
             ('Cover',work/'cover.png',root/'thumbnails'/f'{slug}.png'),
             ('English captions',work/'captions.srt',root/'captions'/f'{slug}.srt'))
    for _,src,dst in media:
        if not src.is_file() or (dst.exists() and file_hash(src) != file_hash(dst)):
            raise RuntimeError(f'Delivery file conflict at {dst}.')
    for _,src,dst in media:
        if not dst.exists():
            temp = dst.with_suffix(dst.suffix+'.pending')
            shutil.copy2(src,temp)
            if file_hash(temp) != file_hash(src):
                raise RuntimeError(f'Incomplete copy of {src.name}.')
            temp.replace(dst)
    registry = root/'YouTube Publishing.md'
    header = f'## {ep["title"]}'
    if header not in registry.read_text(encoding='utf-8-sig').splitlines():
        files = ' · '.join(f'[{name}](<{dst.as_posix()}>)' for name,_,dst in media)
        refs = '\n'.join(f'- [{name}]({url})' for name,url in ep['refs'])
        desc = ('Follow the steel pin below a moving conveyor to see why one carton turns and the next goes straight.'
                if key==SORTER else 'A parked plane rises as its load changes. See how a small contact wheel tells the boarding bridge to follow.')
        tags = '#Conveyor #Logistics' if key==SORTER else '#Aviation #Airport'
        with registry.open('a',encoding='utf-8') as stream:
            stream.write(f'\n\n{header}\n\n{desc}\n\n{tags} #Engineering #HowItWorks #MotionLAB\n\n'
                         f'- {files}\n- Mode B. {qa["duration_sec"]:.2f}s, 1080 × 1920, 30 fps. Score {ep["score"]}/10.\n'
                         f'- Cover source at {32/FPS if key==SORTER else 56/FPS:.2f}s.\n'
                         '- Original Blender scene, natural-speed Kokoro narration and original synthetic Foley.\n'
                         f'- Full decode passed. Audio measured {qa["lufs"]:.1f} LUFS and {qa["dbtp"]:.1f} dBTP.\n'
                         f'{refs}\n')
    print(media[0][2],flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=EPISODES)
    parser.add_argument('stage',choices=('proof','proof-retake','proof-contact','frames','deliver','revise','deliver-revision'))
    args = parser.parse_args()
    if args.stage == 'deliver':
        deliver(args.episode)
    elif args.stage == 'deliver-revision':
        deliver_revision(args.episode)
    elif args.stage == 'revise':
        edit = TransportEdit(args.episode,'frames')
        finish(edit,edit.work/'delivery-audio.m4a',revised=True)
    else:
        edit = TransportEdit(args.episode,args.stage)
        if args.stage == 'frames':
            finish(edit,soundtrack(edit))
        else:
            contact_sheet(edit,reviewed_frames(edit),edit.frames/'contact-sheet.jpg')
            if args.stage == 'proof-contact':
                _, clips = selections(edit.plan)
                frames = sorted({f for clip in clips for f in clip if str(f) in edit.anchors})
                make_movie(edit,frames,(432,768),edit.frames/'motion-proof.mp4',software=True)
