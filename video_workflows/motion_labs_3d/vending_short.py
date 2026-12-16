"""Guard, review, and deliver the approved vending-machine Short."""

import argparse
from bisect import bisect_right
import hashlib
import json
from functools import lru_cache
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from canadair import BLENDER, CHANNEL, SIZE, verify
from channel_audio import build_mix, levels, measure
from gpu_guard import gpu_slot, watch_gpu
from motion_lab_type import AMBER, WHITE, _draw, caption, cover_title, face, wordmark
from picture_review import require_picture_review
from pilatus_rtx_finish import contact_sheet, make_movie
from short_audio import RATE, write_wav
from vending_voice import FPS, ROOT, SLUG, TITLE, WORK


def timing():
    return json.loads((WORK/'timing.json').read_text(encoding='utf-8'))


def encoder_path():
    """Prefer the installed GPL FFmpeg build for the channel's software encoder."""
    packages = Path.home()/'AppData/Local/Microsoft/WinGet/Packages'
    candidates = list(packages.glob('Gyan.FFmpeg_*/ffmpeg-*-full_build/bin/ffmpeg.exe'))
    if candidates:
        os.environ['PATH'] = str(sorted(candidates)[-1].parent) + os.pathsep + os.environ['PATH']


def capture(variant, frames, percent, samples, *, muted=False, indirect=False, save=False):
    imports = [str(Path(__file__).parent), str(ROOT/'video_workflows')]
    code = (f'import sys; sys.path[:0]={imports!r}; from vending_scene import capture; '
            f'capture({str(WORK)!r},{variant!r},{percent},{samples},{frames!r},'
            f'{muted!r},{indirect!r},{save!r})')
    run = WORK/f'{variant}-run-{frames[0]:04d}'
    run.mkdir(exist_ok=True)
    log_path = run/'blender.log'
    command = [str(BLENDER), '--background', '--factory-startup', '--gpu-backend','vulkan',
               '--debug-gpu-backend-no-fallback','--gpu-device','10de/28a1/0','--gpu-device-no-fallback',
               '--python-exit-code','1','--python-expr',code]
    print(f'{variant} {frames[0]}–{frames[-1]}, {len(frames)} frames',flush=True)
    with gpu_slot() as initial, log_path.open('w',encoding='utf-8') as log:
        process = subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
        with watch_gpu(process,run,initial):
            try:
                status = process.wait(timeout=2100)
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=10)
    if status:
        raise RuntimeError('\n'.join(log_path.read_text(encoding='utf-8',errors='replace').splitlines()[-25:]))


def audio():
    plan = timing()
    e = plan['events']
    rng = np.random.default_rng(3083)
    t = np.arange(round(plan['duration']*RATE))/RATE
    room = rng.standard_normal(len(t),dtype=np.float32)
    room = np.convolve(np.pad(room,(35,35),mode='wrap'),np.hanning(71)/35,mode='valid')*.009
    room += .0028*np.sin(2*np.pi*60*t)+.0015*np.sin(2*np.pi*120*t)
    for begin,end,hz,gain in ((0,1.24,116,.033),(4.13,8.54,124,.034),(17.4,21.8,124,.034),
                              (e['jog']/FPS,27.05,85,.047)):
        local = t-begin
        envelope = np.clip(local/.12,0,1)*np.clip((end-t)/.15,0,1)
        room += envelope*gain*(.62*np.sin(2*np.pi*hz*local)+.27*np.sin(4*np.pi*hz*local)
                               + .11*np.sin(2*np.pi*hz*3.03*local))
    stereo = np.stack((room,np.roll(room,17)),axis=1)
    bed = WORK/'room-and-motor.wav'
    write_wav(bed,stereo,RATE)
    cues = [
        ('mechanical-slider-light',.09,-18),('foley-plastic-slide',.38,-16),
        ('mechanical-switch-heavy',e['first_motion']/FPS,-18),
        ('foley-plastic-touch',e['first_contact']/FPS,-14),('click-hover-soft',e['sensor']/FPS,-21),
        ('mechanical-switch-heavy',e['repeat_motion']/FPS,-18),
        ('foley-plastic-touch',21.8,-14),('mechanical-ratchet-light',e['jog']/FPS,-16),
        ('foley-plastic-slide',e['release']/FPS,-12),('impact-light-soft',e['land']/FPS,-11),
        ('foley-plastic-touch',(e['land']+9)/FPS,-15),
    ]
    cues = [dict(id=name,seconds=seconds,gain_db=gain) for name,seconds,gain in cues]
    reviewed = json.loads((ROOT/'sfx-kit/sounds.json').read_text(encoding='utf-8'))['sounds']
    (WORK/'sfx-notes.json').write_text(json.dumps(dict(catalogue_count=len(reviewed),cues=cues),indent=2),encoding='utf-8')
    return build_mix(WORK/'voice.wav',cues,plan['duration'],WORK/'sound',ambience=bed,warm=True)


@lru_cache(maxsize=12)
def rgb(path):
    with Image.open(path) as frame:
        return frame.convert('RGB')


class Edit:
    def __init__(self, variant, titles):
        self.files = {int(path.stem):path for path in (WORK/variant).glob('*.jpg') if path.stem.isdecimal()}
        if not self.files:
            raise ValueError(f'Missing {variant} frames')
        self.frames = sorted(self.files)
        self.titles = titles
        self.pages = []
        words = json.loads((WORK/'words.json').read_text(encoding='utf-8'))
        for item in words:
            if (not self.pages or len(self.pages[-1])>=4 or self.pages[-1][-1]['word'].endswith(('.', '?'))
                    or item['start']-self.pages[-1][-1]['end']>.22):
                self.pages.append([])
            self.pages[-1].append(item)
        self.starts = [page[0]['start'] for page in self.pages]

    def cast(self, frames):
        return {}

    def render(self, frame, cast=None, *, cover=False):
        selected = self.frames[max(0,bisect_right(self.frames,frame)-1)]
        result = rgb(self.files[selected]).copy()
        if not (self.titles or cover):
            return result
        result = result.resize(SIZE,Image.Resampling.LANCZOS)
        ink = ImageDraw.Draw(result)
        if cover:
            wordmark(ink)
            cover_title(ink,('STILL STUCK?',))
            return result
        if 123<=frame<933:
            _draw(ink,(92,485),'ILLUSTRATED TEST',face(32,'SemiBold'),WHITE,'ls')
            _draw(ink,(92,536),'ONE TURN' if frame<521 else 'TURN + RETRY',face(49,'SemiBold'),AMBER,'ls')
        if 378<=frame<507:
            _draw(ink,(95,1140),'DROP SENSOR',face(39,'SemiBold'),WHITE,'ls')
        pos = bisect_right(self.starts,frame/FPS)-1
        if pos>=0:
            page = self.pages[pos]
            if frame/FPS<page[-1]['end']+.11:
                caption(ink,' '.join(item['word'] for item in page))
        return result


def compose(version=''):
    frames = range(timing()['count'])
    suffix = '-' + version if version else ''
    make_movie(Edit(f'proof-muted{suffix}',False),frames,(378,672),WORK/f'motion-proof-muted{suffix}.mp4',software=True)
    make_movie(Edit(f'proof{suffix}',True),frames,(378,672),WORK/f'motion-proof-with-sound{suffix}.mp4',
               WORK/'sound/mastered.m4a',software=True)
    contact_sheet(Edit(f'proof{suffix}',True),[12,54,174,266,405,579,761,815,873,908,950,988],
                  WORK/f'preview-contact-sheet{suffix}.jpg')


def retake():
    render_frames = [frame for frame in range(0,990,3) if frame<123 or frame>=940]
    for variant, muted in (('proof',False),('proof-muted',True)):
        revised = WORK/f'{variant}-v2'
        revised.mkdir(exist_ok=True)
        for image in (WORK/variant).glob('*.jpg'):
            if int(image.stem) not in render_frames and not (revised/image.name).exists():
                shutil.copyfile(image,revised/image.name)
        for group in (render_frames[:41],render_frames[41:]):
            capture(f'{variant}-v2',group,27,6,muted=muted)
    compose('v2')


def seam_retake():
    seam = [0,3,6,9,12,15,984,987]
    for variant, muted in (('proof',False),('proof-muted',True)):
        revised = WORK/f'{variant}-v3'
        revised.mkdir(exist_ok=True)
        for image in (WORK/f'{variant}-v2').glob('*.jpg'):
            if int(image.stem) not in seam and not (revised/image.name).exists():
                shutil.copyfile(image,revised/image.name)
        capture(f'{variant}-v3',seam,27,6,muted=muted)
    compose('v3')


def export():
    require_picture_review(WORK)
    plan = timing()
    edit = Edit('final',True)
    count = plan['count']
    assert set(range(count+12)).issubset(edit.files)
    for number in (0,count-1):
        assert np.asarray(rgb(edit.files[number])).std()>10
    candidate = WORK/'encoding.mp4'
    make_movie(edit,range(count),SIZE,candidate,WORK/'sound/mastered.m4a',software=True)
    loudness,peak = verify(candidate,plan)
    candidate.replace(WORK/f'{SLUG}.mp4')
    edit.render(21,cover=True).save(WORK/'cover.png')
    contact_sheet(edit,[8,47,164,262,405,579,758,816,873,906,955,989],WORK/'encoded-review.jpg')
    guard = [json.loads(path.read_text(encoding='utf-8')) for path in WORK.glob('final-run-*/gpu-safety.json')]
    assert guard and all(not entry['trip'] for entry in guard)
    quality = dict(duration=plan['duration'],frames=count,lufs=loudness,dbtp=peak,decoded=True,guards=guard)
    (WORK/'qa.json').write_text(json.dumps(quality,indent=2),encoding='utf-8')
    print(f'Full decode passed. {count} frames, {loudness:.2f} LUFS, {peak:.2f} dBTP.')


def final_render(first, stop):
    require_picture_review(WORK)
    # Each of these holds is an unchanged scene. Caption and label timing is
    # composited separately from the held picture plate.
    holds = {frame: source for source,end in ((285,378),(378,521),(683,737))
             for frame in range(source+1,end)}
    folder = WORK/'final'
    frames = [frame for frame in range(first,stop)
              if frame not in holds and not (folder/f'{frame:05}.jpg').is_file()]
    if frames:
        capture('final',frames,100,16,save=not (WORK/'vending-machine.blend').exists())
    for frame,source in holds.items():
        if first<=frame<stop and not (folder/f'{frame:05}.jpg').is_file():
            shutil.copyfile(folder/f'{source:05}.jpg',folder/f'{frame:05}.jpg')


def deliver():
    require_picture_review(WORK)
    plan = timing()
    verify(WORK/f'{SLUG}.mp4',plan)
    ledger = CHANNEL/'YouTube Publishing.md'
    old = ledger.read_bytes()
    assert old.decode('utf-8-sig').startswith('# The Motion LAB YouTube publishing')
    files = ((WORK/f'{SLUG}.mp4',CHANNEL/f'{SLUG}.mp4'),
             (WORK/'cover.png',CHANNEL/'thumbnails'/f'{SLUG}.png'),
             (WORK/'captions.srt',CHANNEL/'captions'/f'{SLUG}.srt'))

    def digest(path):
        with path.open('rb') as stream:
            return hashlib.file_digest(stream,'sha256').hexdigest()

    for source,target in files:
        if target.exists() and digest(source)!=digest(target):
            raise FileExistsError(target)
    for source,target in files:
        if not target.exists():
            scratch = target.with_name(target.name+'.vending-part')
            shutil.copyfile(source,scratch)
            scratch.replace(target)
        assert digest(source)==digest(target)
    if f'## {TITLE}' not in old.decode('utf-8-sig').splitlines():
        entry = (
            f'\n\n## {TITLE}\n\n'
            'How does a vending machine know if your snack dropped? Watch the AMS Sensit 3 drop sensor '
            'and the extra coil turn that gives a stuck chip bag another push. '
            'The two passes are an illustrated comparison.\n\n'
            '#Engineering #HowItWorks #VendingMachine #MotionLAB\n\n'
            f'- [Master MP4](<{files[0][1].as_posix()}>) · [Cover](<{files[1][1].as_posix()}>) '
            f'· [English captions](<{files[2][1].as_posix()}>)\n'
            '- Local master. 33.00 seconds, 1080 × 1920, 30 fps. Editorial pitch score 9.0/10. '
            'Cover from frame 21.\n'
            '- Credits. Original Blender cutaway, Forma motor mounting plate, Kokoro narration, '
            'and selected SFX Kit cues by Wyzowl (CC0).\n'
            '- Pinned comment draft. Which detail did you notice first, the coil nudging again '
            'or the empty chute below the bag?\n'
            '- [AMS Sensit technology](https://amsvendors.com/our-technology/) · '
            '[Service manual, page 32](https://www.vendingworld.com/Manuals/AMS/Sensit%20III%20-%20Ops%20and%20Service.pdf#page=32)\n'
        )
        if b'\r\n' in old:
            entry = entry.replace('\n','\r\n')
        with ledger.open('ab') as stream:
            stream.write(entry.encode('utf-8'))
    print(files[0][1])


if __name__ == '__main__':
    encoder_path()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('smoke','indirect','audio','proof','compose','retake','seam','final','export','deliver'))
    parser.add_argument('--first',type=int,default=0)
    parser.add_argument('--stop',type=int)
    args = parser.parse_args()
    if args.stage=='smoke':
        capture('smoke',[8,50,205,267,405,600,765,841,901,952,982],44,8)
    elif args.stage=='indirect':
        capture('lighting-direct',[50,765],100,9)
        capture('lighting-indirect',[50,765],100,9,indirect=True)
    elif args.stage=='proof':
        capture('proof',list(range(0,990,3)),27,6)
        capture('proof-muted',list(range(0,990,3)),27,6,muted=True)
    elif args.stage=='final':
        final_render(args.first,args.stop or 1002)
    else:
        {'audio':audio,'compose':compose,'retake':retake,'seam':seam_retake,'export':export,'deliver':deliver}[args.stage]()
