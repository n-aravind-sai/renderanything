"""Composite and verify the continuous-mechanism Shorts."""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from continuous_mechanisms import BRAKE, EPISODES, PHONE, SPACE
from mechanism_batch import FPS, SIZE, WORK
from mechanism_finish import (CYAN, DARK, GOLD, RATE, WHITE, Edit, add, check_voice_sync,
                              contact_sheet, cue_sound, encoded_review, file_hash, levels,
                              make_movie, master, measure, report, text, trim_audio, verify, write_wav)


def save_review(edit):
    available = sorted(map(int, edit.anchors))
    targets = [0, edit.beat_starts[1] - 1, *edit.plan['events'].values(), edit.plan['count'] - 1]
    samples = sorted({min(available, key=lambda f: abs(f - target)) for target in targets})
    contact_sheet(edit, samples, edit.frames/'contact-sheet.jpg')
    start, stop = edit.beat_starts[1], edit.plan['beats'][1]['stop']
    if edit.frames.name != 'frames' and all(str(f) in edit.anchors for f in range(start,stop,2)):
        make_movie(edit, [f for f in range(start,stop,2) for _ in range(2)], (432,768),
                   edit.frames/'muted-mechanism.mp4', software=True)
    return samples


class ContinuousEdit(Edit):
    def __init__(self, key, kind):
        super().__init__(key, kind)
        if key == PHONE:
            first = min(f for f in map(int, self.anchors) if self.anchors[str(f)]['shot'] == 0)
            with Image.open(self.frames/f'{first:04}.jpg') as plate:
                self.street = plate.convert('RGB')

    def panel(self, shake, correction, size):
        width,height = self.street.size
        offset = round(width*.168*(1-correction)*shake)
        frame = (round(width*.185)+offset, round(height*.353),
                 round(width*.815)+offset, round(height*.647))
        result = self.street.crop(frame).resize(size,Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(result)
        x,y = size[0]//2,size[1]//2
        for s in (-1,1):
            draw.line((x+s*19,y,x+s*43,y), fill=WHITE,width=2)
            draw.line((x,y+s*19,x,y+s*36), fill=WHITE,width=2)
        return result

    def compare(self, picture, row):
        shake, correction, _ = row['travel']
        if row['shot'] == 1:
            picture.paste(self.panel(shake, .83*correction, (456,245)),(312,360))
            draw = ImageDraw.Draw(picture)
            draw.rectangle((312,360,767,604), outline=CYAN,width=3)
            text(draw,'CAMERA VIEW',(540,644),29)
            return
        background = picture.filter(ImageFilter.GaussianBlur(26))
        picture.paste(background, (0,0))
        for top, fraction, name, tint in ((415,0,'LENS FIXED',GOLD),(966,.83,'LENS SHIFTS',CYAN)):
            picture.paste(self.panel(shake, fraction, (936,448)),(72,top))
            draw = ImageDraw.Draw(picture)
            draw.rectangle((72,top,1007,top+447),outline=tint,width=4)
            if row['shot'] == 2:
                text(draw,name,(540,top+504),34,tint)

    def render(self, frame, layer=None, cover=False):
        with Image.open(self.frames/f'{frame:04}.jpg') as still:
            picture = still.convert('RGB').resize(SIZE,Image.Resampling.LANCZOS)
        row = self.anchors[str(frame)]
        if self.key == PHONE:
            self.compare(picture, row)
        draw = ImageDraw.Draw(picture)
        draw.line((73,132,123,132), fill=CYAN, width=5)
        text(draw,'THE MOTION LABS',(147,145),29,WHITE,'ls')
        if cover or frame < 60:
            for i, line in enumerate(self.plan['cover'].splitlines()):
                text(draw,line,(73,247+i*64),61 if cover else 49,GOLD if i == 0 else WHITE,'ls')
        if cover:
            return picture
        if self.key == BRAKE:
            point = row['points']['gauge']
            if point[0] > 110:
                text(draw,'AIR PRESSURE',(max(170,round(point[0])),round(point[1]-118)),29,CYAN)
        page = bisect_right(self.page_starts, frame) - 1
        if page >= 0:
            start, end, line = self.pages[page]
            next_start = self.page_starts[page+1] if page+1 < len(self.pages) else end+3
            if start <= frame < min(next_start,end+3):
                text(draw,line,(540,1630),61)
        return picture


def soundtrack(edit):
    duration = edit.plan['count']/FPS
    clock = np.arange(round(duration*RATE))/RATE
    rng = np.random.default_rng(6099)
    air = np.convolve(rng.uniform(-1,1,len(clock)),np.hanning(83)/41,mode='same')
    e = edit.plan['events']
    if edit.key == SPACE:
        bed = .008*air + .002*np.sin(2*np.pi*78*clock)
        cues = ((e['turn']-4,'rise',126,.035),(e['snares']+22,'metal',311,.05),
                (e['seat']+24,'catch',192,.08))
    elif edit.key == PHONE:
        bed = .024*air
        cues = ((e['tilt']+5,'rise',247,.021),(e['shift']+4,'metal',422,.041))
    else:
        bed = .041*air + .007*np.sin(2*np.pi*51*clock)
        cues = ((30,'rise',164,.08),(76,'thud',112,.10),(e['drop']-18,'rise',153,.12),
                (e['spring']+1,'catch',186,.08),(e['contact']+13,'thud',108,.11))
    fx = np.stack((bed,np.roll(bed,55)*.96),axis=1)
    for frame, name, pitch, gain in cues:
        add(fx,frame/FPS,cue_sound(name,pitch,rng)*gain,.06)
    fade = np.linspace(0,1,round(.04*RATE))[:, None]
    fx[:len(fade)] *= fade
    fx[-len(fade):] *= fade[::-1]
    write_wav(edit.work/'foley.wav',fx,RATE)
    output = edit.work/'delivery-audio.m4a'
    trim_audio(master(edit.work/'foley.wav',edit.work/'voice.wav',edit.work,duration,
                      control_foley=True), output, duration)
    return output


def verify_picture(edit):
    count = edit.plan['count']
    rows = [edit.anchors[str(f)] for f in range(count)]
    proof = [r for r in rows if r['shot'] == 1]
    if len({tuple(r['camera']) for r in proof}) != 1:
        raise RuntimeError('The continuous mechanism camera changed during the proof.')
    for row in proof:
        for point in row['points'].values():
            if not (35 < point[0] < 1045 and 310 < point[1] < 1550 and point[2] > 0):
                raise RuntimeError(f'Mechanism fell outside the safe frame in {edit.key}.')
    if edit.key != PHONE:
        for i in range(3):
            travel = [r['travel'][i] for r in proof]
            if min(travel) > .08 or travel[-1] < .99 or any(a > b for a,b in zip(travel,travel[1:])):
                raise RuntimeError('Mechanism movement failed to complete in order.')
    else:
        offsets = [r['travel'][0] * r['travel'][1] for r in proof]
        screen_x = [r['points']['lens'][0] for r in proof]
        if min(offsets) > -.25 or max(offsets) < .25 or max(screen_x)-min(screen_x) < 100:
            raise RuntimeError('The lens does not visibly shift in both directions.')
        replay = rows[edit.beat_starts[2]:]
        if any(opening['travel'][0] != repeat['travel'][0] for opening, repeat in zip(rows, replay)):
            raise RuntimeError('The shake input changed in the matched replay.')
    previous = None
    largest = 0
    for f,row in enumerate(rows):
        with Image.open(edit.frames/f'{f:04}.jpg') as image:
            plate = np.asarray(image.convert('L').resize((72,128)).filter(ImageFilter.GaussianBlur(1.5)),
                               dtype=np.int16)
        if np.ptp(plate) < 17:
            raise RuntimeError(f'Blank or clipped picture at frame {f}.')
        if previous is not None and row['shot'] == rows[f-1]['shot']:
            largest = max(largest,float(np.abs(plate-previous).mean()))
        previous = plate
    if largest > 17:
        raise RuntimeError('A sudden change was found inside a shot.')
    return {'continuous_frames':len(proof),'largest_internal_picture_delta':round(largest,3)}


def finish(edit):
    count = edit.plan['count']
    picture = verify_picture(edit)
    pending = edit.work/'encoding.mp4'
    make_movie(edit,list(range(count)),SIZE,pending,soundtrack(edit),software=True)
    verify(pending,SIZE,FPS,count)
    sync = check_voice_sync(pending,edit)
    integrated, peak = levels(measure(pending))
    report(integrated,peak)
    encoded_review(pending,save_review(edit),edit.work/'encoded-review.jpg',count)
    cover_frames = {SPACE:12, PHONE:20, BRAKE:33}
    edit.render(cover_frames[edit.key],cover=True).save(edit.work/'cover.png')
    qa = {'full_decode':'pass','mode':'B','duration_sec':count/FPS,'frames':count,'lufs':integrated,
          'dbtp':peak,'voice_sync':sync,'checks':picture,'cover':cover_frames[edit.key]/FPS,
          'gpu':json.loads((edit.frames/'gpu.json').read_text(encoding='utf-8'))}
    (edit.work/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    pending.replace(edit.work/f'{edit.plan["slug"]}.mp4')


def deliver(key):
    ep, work = EPISODES[key], WORK/key
    qa = json.loads((work/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode'] != 'pass':
        raise RuntimeError('Deliver only the verified master.')
    root = Path('C:/clipping/The motion lab')
    slug = ep['slug']
    media = (('MP4',work/f'{slug}.mp4',root/f'{slug}.mp4'),
             ('Cover',work/'cover.png',root/'thumbnails'/f'{slug}.png'),
             ('English captions',work/'captions.srt',root/'captions'/f'{slug}.srt'))
    for _,src,dst in media:
        if not src.is_file() or (dst.exists() and file_hash(src)!=file_hash(dst)):
            raise RuntimeError(f'Delivery conflict at {dst}.')
    for _,src,dst in media:
        if not dst.exists():
            pending = dst.with_suffix(dst.suffix+'.pending')
            shutil.copyfile(src,pending)
            if file_hash(src)!=file_hash(pending):
                raise RuntimeError(f'Incomplete copy of {src.name}.')
            pending.replace(dst)
    publishing = root/'YouTube Publishing.md'
    header = f'## {ep["title"]}'
    if header not in publishing.read_text(encoding='utf-8-sig').splitlines():
        links = ' · '.join(f'[{label}](<{dst.as_posix()}>)' for label,_,dst in media)
        refs = '\n'.join(f'- [{name}]({url})' for name,url in ep['refs'])
        with publishing.open('a',encoding='utf-8') as stream:
            stream.write(f'\n\n{header}\n\n{ep["description"]}\n\n'
                         f'{ep["tags"]} #Engineering #HowItWorks #MotionLAB\n\n'
                         f'- {links}\n- Cover source at {qa["cover"]:.2f}s. Mode B, {qa["duration_sec"]:.2f}s.\n'
                         f'- Original Blender picture and Foley. Natural-speed Kokoro voice. Score {ep["score"]}/10.\n'
                         f'- Audio measures {qa["lufs"]:.1f} LUFS and {qa["dbtp"]:.1f} dBTP. Full decode passed.\n{refs}\n')
    print(media[0][2],flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=EPISODES)
    parser.add_argument('stage',choices=('proof-contact','proof-motion','frames','deliver'))
    args = parser.parse_args()
    if args.stage == 'deliver':
        deliver(args.episode)
    elif args.stage == 'frames':
        finish(ContinuousEdit(args.episode,'frames'))
    else:
        save_review(ContinuousEdit(args.episode,args.stage))
