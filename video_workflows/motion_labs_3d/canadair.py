"""Guarded Canadair render, sound-on proof, and local Short delivery."""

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

from canadair_voice import FPS, ROOT, SLUG, TITLE, WORK
from episodes import SIZE
from gpu_guard import gpu_slot, watch_gpu
from picture_review import require_picture_review
from motion_lab_type import AMBER, WHITE, _draw, caption, cover_title, face, wordmark
from pilatus_rtx_finish import contact_sheet, make_movie
from channel_audio import build_mix, levels, measure
from short_audio import RATE, write_wav
from render_blueprint import trim_audio


BLENDER = Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')
CHANNEL = Path('C:/clipping/The motion lab')


def timing():
    return json.loads((WORK/'timing.json').read_text(encoding='utf-8'))


def guarded(variant, resolution, first, stop, step=1, indirect=False, scoop_zoom=False):
    imports = [str(Path(__file__).parent), str(ROOT/'video_workflows')]
    script = (f'import sys; sys.path[:0]={imports!r}; from canadair_scene import capture; '
              f'capture({str(WORK)!r},{variant!r},{resolution},{first},{stop},{step},{indirect!r},{scoop_zoom!r})')
    log_folder = WORK / f'{variant}-run-{first:04d}'
    log_folder.mkdir(exist_ok=True)
    command = [str(BLENDER), '--background', '--factory-startup', '--gpu-backend', 'vulkan',
               '--debug-gpu-backend-no-fallback', '--gpu-device', '10de/28a1/0', '--gpu-device-no-fallback',
               '--python-exit-code', '1', '--python-expr', script]
    print(f'Guarded Blender {variant} {first}–{stop-1}',flush=True)
    log_path=log_folder/'blender.log'
    with gpu_slot() as initial, log_path.open('w',encoding='utf-8') as log:
        process=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
        with watch_gpu(process,log_folder,initial):
            try:
                status=process.wait(timeout=1800)
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=10)
    if status:
        raise RuntimeError('\n'.join(log_path.read_text(encoding='utf-8',errors='replace').splitlines()[-24:]))


def audio():
    plan=timing()
    e=plan['events']
    b={x['id']:x['frame'] for x in plan['beats']}
    count=round(plan['duration']*RATE)
    sec=np.arange(count)/RATE
    clock=2*np.pi*sec/plan['duration']
    rng=np.random.default_rng(415)
    noise=rng.normal(0,1,count)
    breeze=np.convolve(np.pad(noise,(21,21),mode='wrap'),np.hanning(43)/21,mode='valid')
    propeller=(.022*np.sin(round(plan['duration']*84)*clock+.20*np.sin(clock))+
               .012*np.sin(round(plan['duration']*167)*clock+.28*np.sin(2*clock)))
    bed=(.91+.09*np.cos(clock))*propeller+.014*breeze
    touched=np.clip((sec-e['hull_touch']/FPS)/.22,0,1)
    clear=1-np.clip((sec-e['wide_exit']/FPS)/.45,0,1)
    wash=.043*touched*clear*breeze
    ambience=np.stack((bed+wash,np.roll(bed+wash,17)),axis=1)
    bed_file=WORK/'lake-ambience.wav'
    write_wav(bed_file,ambience,RATE)
    cues=[dict(id='whoosh-slow-medium',seconds=.57,gain_db=-13),
          dict(id='impact-light-firm',seconds=e['hull_touch']/FPS,gain_db=-11),
          dict(id='swish-soft',seconds=(b['up']-10)/FPS,gain_db=-11),
          dict(id='reverse-whoosh-short-soft',seconds=b['cue']/FPS,gain_db=-12),
          dict(id='mechanical-ratchet-light',seconds=e['scoop_start']/FPS,gain_db=-10),
          dict(id='props-splash',seconds=e['scoop_wet']/FPS,gain_db=-8),
          dict(id='transform-fill',seconds=(e['scoop_wet']+11)/FPS,gain_db=-10),
          dict(id='zip-out-soft',seconds=(e['full']+4)/FPS,gain_db=-11)]
    catalog=json.loads((ROOT/'sfx-kit/sounds.json').read_text(encoding='utf-8'))['sounds']
    reviewed=[dict(id=s['id'],category=s['category'],description=s['description'],
                   selected=s['id'] in {cue['id'] for cue in cues}) for s in catalog]
    if len(reviewed)!=320:
        raise ValueError('Verify the complete SFX Kit catalog before selecting cues.')
    (WORK/'sfx-catalog-review.json').write_text(json.dumps(reviewed,indent=2),encoding='utf-8')
    audio_path=build_mix(WORK/'voice.wav',cues,plan['duration'],WORK/'sound',ambience=bed_file,warm=True)
    print(f'Canadair mix at {levels(measure(audio_path))}',flush=True)
    return audio_path


@lru_cache(maxsize=10)
def image(path):
    with Image.open(path) as source:
        return source.convert('RGB')


class Edit:
    def __init__(self, variant, titles):
        self.plan=timing()
        self.variant=variant
        self.titles=titles
        self.files={int(path.stem):path for path in (WORK/variant).glob('*.png') if path.stem.isdecimal()}
        self.frames=sorted(self.files)
        self.beats={b['id']:b['frame'] for b in self.plan['beats']}
        self.events=self.plan['events']
        self.pages=[]
        for item in json.loads((WORK/'words.json').read_text(encoding='utf-8')):
            if (not self.pages or len(self.pages[-1])>=4 or self.pages[-1][-1]['word'].endswith(('.', '?'))
                    or item['start']-self.pages[-1][-1]['end']>6):
                self.pages.append([])
            self.pages[-1].append(item)
        self.starts=[page[0]['start'] for page in self.pages]

    def cast(self, frames):
        return {}

    def render(self, frame, cast=None, *, cover=False):
        index=bisect_right(self.frames,frame)-1
        result=image(self.files[self.frames[max(0,index)]])
        if not (self.titles or cover):
            return result.copy()
        result=result.resize(SIZE,Image.Resampling.LANCZOS)
        ink=ImageDraw.Draw(result)
        if cover:
            wordmark(ink)
            cover_title(ink,('INTO THE','LAKE?'))
            return result
        if self.beats['up'] <= frame < self.events['wide_exit']:
            name='SCOOPS UP' if frame<self.beats['cue'] else 'SCOOPS DOWN'
            _draw(ink,(118,560),name,face(37,'SemiBold'),AMBER,'ls')
        page_index=bisect_right(self.starts,frame)-1
        if page_index>=0:
            page=self.pages[page_index]
            if frame < page[-1]['end']+3:
                caption(ink,' '.join(word['word'] for word in page))
        return result


def samples(plan):
    e=plan['events']
    return [0,18,e['hull_touch'],58,plan['beats'][1]['frame']+12,
            e['scoop_start'],e['scoop_wet']+4,e['scoop_wet']+89,e['full'],
            e['wide_exit']+12,plan['count']-1]


def compose_preview():
    plan=timing()
    mix=audio()
    timed=Edit('preview-v2',True)
    render_frames=range(plan['count'])
    make_movie(Edit('preview-v2',False),render_frames,(378,672),WORK/'motion-proof-muted.mp4',software=True)
    make_movie(timed,render_frames,(378,672),WORK/'motion-proof-with-sound.mp4',mix,software=True)
    contact_sheet(timed,samples(plan),WORK/'preview-contact-sheet.jpg')


def verify(movie,plan):
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)],text=True))
    picture,sound=[next(s for s in probe['streams'] if s['codec_type']==kind) for kind in ('video','audio')]
    assert (picture['width'],picture['height'],picture['avg_frame_rate'],picture['codec_name']) == (*SIZE,'30/1','h264')
    assert int(picture['nb_frames'])==plan['count'] and plan['duration']<=35
    assert (sound['codec_name'],sound['sample_rate'],sound['channels'])==('aac','48000',2)
    assert abs(float(picture['duration'])-float(sound['duration']))<=1/FPS
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(movie),'-f','null','-'],check=True)
    loudness,peak=levels(measure(movie))
    assert abs(loudness+14)<=1 and peak<=-1
    return loudness,peak


def export():
    require_picture_review(WORK)
    plan=timing()
    edit=Edit('final',True)
    verify_frames=range(plan['count']+12)
    if not set(verify_frames).issubset(edit.files):
        raise RuntimeError('Complete the guarded frame sequence before export.')
    for i in (0,plan['count']-1):
        if np.asarray(image(edit.files[i])).std()<12:
            raise RuntimeError('The first or last final frame is blank.')
    guards=[json.loads(path.read_text(encoding='utf-8')) for path in WORK.glob('final-run-*/gpu-safety.json')]
    if not guards or any(g['trip'] for g in guards):
        raise RuntimeError('Final frame telemetry is incomplete.')
    tmp=WORK/'master-building.mp4'
    sound=WORK/'sound/delivery-audio.m4a'
    trim_audio(WORK/'sound/mastered.m4a',sound,plan['duration'])
    make_movie(edit,range(plan['count']),SIZE,tmp,sound,software=True)
    finalize(tmp)


def finalize(tmp):
    require_picture_review(WORK)
    plan=timing()
    edit=Edit('final',True)
    guards=[json.loads(path.read_text(encoding='utf-8')) for path in WORK.glob('final-run-*/gpu-safety.json')]
    if not guards or any(g['trip'] for g in guards):
        raise RuntimeError('Final frame telemetry is incomplete.')
    loudness,peak=verify(tmp,plan)
    edit.render(21,cover=True).save(WORK/'cover.png')
    contact_sheet(edit,samples(plan),WORK/'encoded-review.jpg')
    tmp.replace(WORK/f'{SLUG}.mp4')
    quality=dict(duration=plan['duration'],frames=plan['count'],lufs=loudness,dbtp=peak,decoded=True,guards=guards)
    (WORK/'qa.json').write_text(json.dumps(quality,indent=2),encoding='utf-8')
    print(f"Encoded and decoded {plan['duration']:.2f} s; {loudness:.2f} LUFS, {peak:.2f} dBTP",flush=True)


def deliver():
    require_picture_review(WORK)
    quality=json.loads((WORK/'qa.json').read_text(encoding='utf-8'))
    verify(WORK/f'{SLUG}.mp4',timing())
    ledger=CHANNEL/'YouTube Publishing.md'
    stored=ledger.read_bytes()
    old=stored.decode('utf-8-sig')
    if not old.startswith('# The Motion LAB YouTube publishing'):
        raise ValueError('The existing channel publishing ledger was not recognized.')
    pairs=((WORK/f'{SLUG}.mp4',CHANNEL/f'{SLUG}.mp4'),(WORK/'cover.png',CHANNEL/'thumbnails'/f'{SLUG}.png'),
           (WORK/'captions.srt',CHANNEL/'captions'/f'{SLUG}.srt'))
    def checksum(path):
        with path.open('rb') as data:
            return hashlib.file_digest(data,'sha256').hexdigest()
    for source,target in pairs:
        if not source.is_file() or not target.parent.is_dir():
            raise FileNotFoundError(target)
        if target.exists() and checksum(source)!=checksum(target):
            raise FileExistsError(target)
    for source,target in pairs:
        if not target.exists():
            scratch=target.with_name(target.name+'.canadair-part')
            shutil.copyfile(source,scratch)
            scratch.replace(target)
        assert checksum(source)==checksum(target)
    heading=f'## {TITLE}'
    if heading not in old.splitlines():
        entry=(f'\n\n{heading}\n\n'
               'The Canadair CL-415 skims a lake. Watch what changes when its two scoops meet the water, and how forward motion fills the tanks.\n\n'
               '#Engineering #Aviation #Firefighting #MotionLAB\n\n'
               f'- [MP4](<{pairs[0][1].as_posix()}>) · [Cover](<{pairs[1][1].as_posix()}>) · [English captions](<{pairs[2][1].as_posix()}>)\n'
               f'- Local delivery. Illustrated Blender cutaway, {quality["duration"]:.2f} seconds at 1080 × 1920 and 30 fps.\n'
               '- Credits. Original Blender animation, local Kokoro narration, and selected SFX Kit by Wyzowl (CC0).\n'
               '- Pinned comment draft. Did you spot the scoop opening or the tank waterline first?\n'
               '- [Canadair water system](https://publications.gc.ca/collections/collection_2015/bst-tsb/TU3-5-13-0075-eng.pdf#page=8) · [Field reference](https://www.dvidshub.net/video/1018701/moose-fire-air-operations)\n')
        if b'\r\n' in stored:
            entry=entry.replace('\n','\r\n')
        with ledger.open('ab') as stream:
            stream.write(entry.encode('utf-8'))
    print(pairs[0][1])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('smoke','indirect','preview','compose','final','export','deliver'))
    parser.add_argument('--from-frame',type=int,default=0)
    parser.add_argument('--to-frame',type=int)
    args=parser.parse_args()
    plan=timing()
    if args.stage=='smoke':
        guarded('smoke-v2',48,0,70,22)
        guarded('smoke-v2',48,plan['events']['scoop_wet']+70,plan['events']['scoop_wet']+71)
    elif args.stage=='indirect':
        guarded('indirect',48,plan['events']['scoop_wet'],plan['events']['scoop_wet']+1,indirect=True)
    elif args.stage=='preview':
        guarded('preview-v2',38,0,plan['count'],3)
    elif args.stage=='final':
        require_picture_review(WORK)
        guarded('final',100,args.from_frame,args.to_frame or plan['count']+12)
    else:
        {'compose':compose_preview,'export':export,'deliver':deliver}[args.stage]()
