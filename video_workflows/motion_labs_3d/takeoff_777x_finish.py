"""Composite, mix, verify, and deliver the 777X Short locally."""

import argparse
from bisect import bisect_right
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from takeoff_777x import FPS, SIZE, SLUG, TITLE, WORK, reset_frame, timing
from motion_lab_type import AMBER, WHITE, _draw, caption, cover_title, face, wordmark
from picture_review import require_picture_review
from pilatus_rtx_finish import contact_sheet, make_movie
from master_audio import levels, master, measure
from render_blueprint import trim_audio
from short_audio import RATE, write_wav


COVER_FRAME = 48
CHANNEL = Path('C:/clipping/The motion lab')
SOURCE_GEAR = 'https://www.boeing.com/content/dam/boeing/boeingdotcom/commercial/mmel/777_9_FAA_PMMEL_02262026_5Ea.pdf#page=706'
SOURCE_FLIGHT = 'https://www.boeing.com/content/theboeingcompany/us/en/features/2025/07/high-five--fifth-777-9-takes-flight-.html'


@lru_cache(maxsize=18)
def frame_image(path):
    with Image.open(path) as image:
        return image.convert('RGB')


class Picture:
    def __init__(self, kind, titled):
        self.plan = timing()
        self.kind = kind
        self.titled = titled
        self.proof = self.plan['beats'][3]['frame']
        self.reset = reset_frame(self.plan)
        self.main = self.frames(kind)
        self.refs = self.frames(f'{kind}-free')
        self.anchors = [json.loads((WORK/f'{kind}-{condition}'/'anchors.json').read_text(encoding='utf-8'))
                        for condition in ('free','holding')]
        self.pages = []
        current = []
        for word in json.loads((WORK/'words.json').read_text(encoding='utf-8')):
            if current and (len(current) == 4 or current[-1]['word'].endswith(('.', '?'))
                            or word['start'] - current[-1]['end'] > .24):
                self.pages.append(current)
                current = []
            current.append(word)
        self.pages.append(current)
        self.starts = [page[0]['start'] for page in self.pages]

    def frames(self, name):
        return sorted(int(p.stem) for p in (WORK/name).glob('*.png'))

    def cast(self, frames):
        return {}

    def image(self, kind, frame):
        return frame_image(WORK/kind/f'{frame:04d}.png')

    def comparison(self, frame):
        chosen = self.refs[max(0,bisect_right(self.refs, min(frame,self.proof+60))-1)]
        canvas = Image.new('RGB',SIZE,'#19222a')
        for i, (condition,label,color) in enumerate(
                [('free','LINK FREE',WHITE),('holding','LINK HOLDING',AMBER)]):
            image = self.image(f'{self.kind}-{condition}',chosen).resize((1080,600),Image.Resampling.LANCZOS)
            y = 253 + i*616
            canvas.paste(image,(0,y))
            draw = ImageDraw.Draw(canvas)
            [(tail_x,tail_y),(runway_x,runway_y)] = self.anchors[i][str(chosen)]
            end_x = round(1080*tail_x)
            top = round(y+600*tail_y)
            bottom = round(y+600*runway_y)
            marker_x = max(85,min(934,end_x+55))
            draw.line((marker_x,top,marker_x,bottom),fill='#19222a',width=13)
            draw.line((marker_x,top,marker_x,bottom),fill=color,width=6)
            draw.line((end_x-4,top,marker_x+15,top),fill=color,width=4)
            draw.line((marker_x-16,bottom,marker_x+16,bottom),fill=color,width=5)
            if self.titled:
                _draw(draw,(78,y+276),label,face(37,'Bold SemiCondensed'),color,'ls')
        if self.titled:
            _draw(ImageDraw.Draw(canvas),(83,1505),'Illustration',face(30,'SemiBold'),WHITE,'ls')
        return canvas

    def render(self, frame, cast=None, cover=False):
        if self.proof <= frame < self.reset-8:
            canvas = self.comparison(frame)
        else:
            index = max(0,bisect_right(self.main,frame)-1)
            canvas = self.image(self.kind,self.main[index]).resize(SIZE,Image.Resampling.LANCZOS)
            if self.reset-8 <= frame < self.reset:
                ratio = (frame-(self.reset-8)+1)/8
                mask = Image.new('L',SIZE)
                top = round(869*(1-ratio))
                bottom = round(1469 + (SIZE[1]-1469)*ratio)
                ImageDraw.Draw(mask).rectangle((0,top,SIZE[0],bottom),fill=round(ratio*255))
                canvas = Image.composite(canvas,self.comparison(frame),mask)
        if self.titled or cover:
            draw = ImageDraw.Draw(canvas)
            wordmark(draw)
            if cover:
                cover_title(draw,('THE LAST TWO','TIRES ON THE RUNWAY'))
            else:
                index = bisect_right(self.starts,frame/FPS)-1
                if index>=0 and frame/FPS <= self.pages[index][-1]['end']+.035:
                    caption(draw,' '.join(word['word'] for word in self.pages[index]))
        return canvas


def sound():
    audio = WORK/'delivery-audio.m4a'
    if audio.is_file() and audio.stat().st_mtime_ns >= (WORK/'voice.wav').stat().st_mtime_ns:
        return audio
    plan = timing()
    frames, duration = plan['count'], plan['duration']
    count = round(frames*RATE/FPS)
    clock = np.arange(count,dtype=np.float64)/RATE
    rng = np.random.default_rng(7779)
    noise = rng.uniform(-1,1,count)
    filtered = np.convolve(np.pad(noise,(24,24),mode='wrap'),np.hanning(49)/24,mode='valid')
    phase = clock/duration*2*np.pi
    cold_air = .033*filtered*(.95+.05*np.cos(phase))
    engine = (.008*np.sin(2*np.pi*round(duration*87)*clock/duration + .55*np.sin(phase))
              + .006*np.sin(2*np.pi*round(duration*169)*clock/duration))
    bed = np.stack((cold_air+engine,np.roll(cold_air,21)+engine*.92),axis=1)
    contact = plan['beats'][2]['frame']/FPS
    end_contact = contact+52/FPS
    reset = reset_frame(plan)/FPS
    first_tire = np.clip((end_contact-clock)/.19,0,1)
    return_tire = np.clip((clock-reset)/.37,0,1)
    tire = filtered*(.068*np.maximum(first_tire,return_tire))
    subtle_rumble = .009*np.sin(2*np.pi*round(duration*49)*clock/duration)*np.maximum(first_tire,return_tire)
    gear = plan['beats'][1]['frame']/FPS + .82
    mechanical = np.exp(-((clock-gear)/.18)**2)*(.065*filtered+.012*np.sin(2*np.pi*178*clock))
    mechanical += np.exp(-((clock-(end_contact+.12))/.18)**2)*.029*filtered
    foley = np.stack((tire+subtle_rumble+mechanical,(tire+subtle_rumble)*.86+mechanical*.65),axis=1)
    write_wav(WORK/'ambience.wav',bed,RATE)
    write_wav(WORK/'foley.wav',foley,RATE)
    write_wav(WORK/'sound-bed.wav',bed+foley,RATE)
    voice = WORK/'voice-shaped.wav'
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(WORK/'voice.wav'),'-af',
         'equalizer=f=200:t=q:w=0.85:g=1.2,equalizer=f=3400:t=q:w=1:g=1.2,acompressor=threshold=0.24:ratio=1.6:attack=12:release=85',
         '-c:a','pcm_f32le',str(voice)],check=True)
    trim_audio(master(WORK/'sound-bed.wav',voice,WORK,duration,control_foley=True),audio,duration)
    return audio


def samples(plan):
    b = [beat['frame'] for beat in plan['beats']]
    return [0,43,b[1]+44,b[2]+37,b[2]+66,b[3]+63,b[4]+28,reset_frame(plan)+6,plan['count']-1]


def review():
    plan = timing()
    cut = Picture('proof-balanced',False)
    make_movie(cut,range(plan['count']),(378,672),WORK/'motion-proof-muted.mp4',software=True)
    annotated = Picture('proof-balanced',True)
    make_movie(annotated,range(plan['count']),(378,672),WORK/'motion-proof-with-sound.mp4',sound(),software=True)
    contact_sheet(annotated,samples(plan),WORK/'proof-contact-sheet.jpg')
    print(f'Muted and sound-on phone proofs staged at {WORK}',flush=True)


def verify(movie, plan):
    report = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)],text=True))
    video, audio = [next(s for s in report['streams'] if s['codec_type']==kind) for kind in ('video','audio')]
    assert (video['width'],video['height']) == SIZE and video['codec_name'] == 'h264'
    assert video['avg_frame_rate'] == '30/1' and int(video['nb_frames']) == plan['count']
    assert audio['codec_name'] == 'aac' and (audio['sample_rate'],audio['channels']) == ('48000',2)
    assert abs(float(audio['duration'])-float(video['duration'])) <= 1/FPS
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(movie),'-f','null','-'],check=True)
    lufs, peak = levels(measure(movie))
    assert abs(lufs+14)<=1 and peak<=-1
    return lufs, peak


def finish():
    require_picture_review(WORK)
    plan = timing()
    edit = Picture('picture',True)
    assert plan['count'] <= 35*FPS
    assert set(range(edit.proof)).issubset(edit.main)
    assert set(range(edit.reset-8,plan['count']+12)).issubset(edit.main)
    tmp = WORK/'master-building.mp4'
    make_movie(edit,range(plan['count']),SIZE,tmp,sound(),software=True)
    lufs, peak = verify(tmp,plan)
    edit.render(COVER_FRAME,cover=True).save(WORK/'cover.png')
    contact_sheet(edit,samples(plan),WORK/'encoded-review.jpg')
    tmp.replace(WORK/f'{SLUG}.mp4')
    guard = json.loads((WORK/'picture-run'/'gpu-safety.json').read_text(encoding='utf-8'))
    gpu = json.loads((WORK/'picture'/'gpu.json').read_text(encoding='utf-8'))
    qa = dict(fps=FPS,frames=plan['count'],runtime=plan['duration'],lufs=lufs,dbtp=peak,
              full_decode='pass',gpu=gpu,gpu_guard=guard,rendered_trim_handles=12)
    (WORK/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    print(f'Final verified {plan["duration"]:.2f}s, {lufs:.1f} LUFS, {peak:.1f} dBTP.',flush=True)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def handoff():
    require_picture_review(WORK)
    qa = json.loads((WORK/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode'] != 'pass' or qa['runtime'] > 35 or qa['gpu_guard']['trip']:
        raise RuntimeError('The 777X master has not passed local delivery checks.')
    video = CHANNEL/f'{SLUG}.mp4'
    cover = CHANNEL/'thumbnails'/f'{SLUG}.png'
    subtitles = CHANNEL/'captions'/f'{SLUG}.srt'
    ledger = CHANNEL/'YouTube Publishing.md'
    heading = f'## {TITLE}'
    saved = ledger.read_bytes()
    old = saved.decode('utf-8-sig')
    if not old.startswith('# The Motion LAB YouTube publishing'):
        raise RuntimeError('The existing Motion LAB publishing ledger was not recognized.')
    copies = [(WORK/f'{SLUG}.mp4',video),(WORK/'cover.png',cover),(WORK/'captions.srt',subtitles)]
    for source, target in copies:
        if not source.is_file() or not target.parent.is_dir():
            raise FileNotFoundError(f'Missing source or delivery directory for {target}.')
        if target.exists() and digest(target) != digest(source):
            raise FileExistsError(f'A different file already exists at {target}.')
    for source, target in copies:
        if not target.exists():
            pending = target.with_name(target.name+'.777x-part')
            shutil.copyfile(source,pending)
            pending.replace(target)
        if digest(target) != digest(source):
            raise RuntimeError(f'Delivery verification failed for {target}.')
    if heading not in old.splitlines():
        newline = '\r\n' if b'\r\n' in saved else '\n'
        entry = f'''{heading}

Why do the last two tires on this 777X keep rolling after the others lift? An illustrated takeoff shows the small link that shifts the pivot to the rear axle and leaves more room under the tail.

#Aviation #Engineering #Boeing777X #HowItWorks #MotionLAB

- [MP4](<{video.as_posix()}>) · [Cover](<{cover.as_posix()}>) · [English captions](<{subtitles.as_posix()}>)
- Local delivery. Mode B, {qa['runtime']:.2f}s at 1080 × 1920 and 30 fps. Cover at {COVER_FRAME/FPS:.2f}s. Editorial pitch score 9.25/10.
- H.264 and 48 kHz stereo AAC. Full decode passed. Mix {qa['lufs']:.1f} LUFS and {qa['dbtp']:.1f} dBTP.
- Motion LAB Blender aircraft, mechanism, comparison, and animation. ComfyUI supplied the distant scenery. Local Kokoro narration and original synthesized runway Foley. Matched takeoff views are illustrative.
- Pinned comment draft. Which detail did you spot first, the last tire still rolling or the extra space under the tail?
- [Boeing gear documentation]({SOURCE_GEAR})
- [Paine Field flight test]({SOURCE_FLIGHT})
'''
        if ledger.read_bytes() != saved:
            raise RuntimeError('The ledger changed during delivery.')
        with ledger.open('ab') as stream:
            stream.write((newline*2+entry.replace('\n',newline)).encode('utf-8'))
    if ledger.read_text(encoding='utf-8-sig').splitlines().count(heading) != 1:
        raise RuntimeError('The 777X entry could not be verified in the existing ledger.')
    print(f'Delivered {video}',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('review','finish','handoff'))
    {'review':review,'finish':finish,'handoff':handoff}[parser.parse_args().stage]()
