"""Review, master, and deliver the approved film-mechanism Shorts."""

import argparse
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image

from mechanism_batch import FPS, SIZE, WORK
from mechanism_finish import (CYAN, GOLD, RATE, Edit, add, check_voice_sync, contact_sheet,
                              cue_sound, encoded_review, file_hash, levels, make_movie, master,
                              measure, report, text, trim_audio, verify, write_wav)
from movie_mechanisms import FILMS, ISLAND, SHIP, WORM


class FilmEdit(Edit):
    def graphics(self, draw, beat, u, info):
        if self.key == ISLAND and beat == 1:
            text(draw,'IMAGINED MECHANISM',(540,485),42,GOLD)
        if self.key == SHIP and beat == 2 and info['contact'] > .95:
            text(draw,'OUTWARD WALL',(540,1430),42,CYAN)


def samples(edit):
    available=sorted(map(int,edit.anchors))
    milestones=[0,22,*edit.plan['events'].values(),edit.plan['count']-1]
    for beat in edit.plan['beats']:
        start,stop=beat['frame'],beat['stop']
        milestones.extend((start,stop-1,(start+stop)//2))
    return sorted({min(available,key=lambda f:abs(f-target)) for target in milestones})


def review(edit):
    contact_sheet(edit,samples(edit),edit.frames/'contact-sheet.jpg')
    count=edit.plan['count']
    if edit.frames.name!='frames' and all(str(f) in edit.anchors for f in range(0,count,3)):
        make_movie(edit,[i-i%3 for i in range(count)],(432,768),edit.frames/'motion-proof.mp4',software=True)


def audio(edit):
    duration=edit.plan['count']/FPS
    clock=np.arange(round(duration*RATE))/RATE
    rng=np.random.default_rng(71)
    noise=np.convolve(rng.uniform(-1,1,len(clock)),np.hanning(97)/48,mode='same')
    events=edit.plan['events']
    if edit.key==SHIP:
        cabin=edit.plan['beats'][2]['frame']/FPS
        mono=.006*noise + .004*np.sin(2*np.pi*74*clock)*(clock>=cabin)
        cues=[(events['contact']+5,'metal',176,.09)]
    elif edit.key==ISLAND:
        mono=.060*noise+.004*np.sin(2*np.pi*59*clock)
        cues=[(events['drive']-5,'catch',122,.09),(events['roller']+11,'metal',169,.08)]
    else:
        mono=.074*noise+.006*np.sin(2*np.pi*52*clock)
        cues=[(events['lift']-8,'catch',202,.12),(events['gap']+14,'crunch',135,.10),
              (events['roll']+16,'thud',74,.11),(events['back']+10,'bite',113,.08)]
    stereo=np.stack((mono,np.roll(mono,53)*.94),axis=1)
    for frame,name,pitch,gain in cues:
        add(stereo,frame/FPS,cue_sound(name,pitch,rng)*gain,.05)
    edge=np.linspace(0,1,round(.035*RATE))[:,None]
    stereo[:len(edge)]*=edge
    stereo[-len(edge):]*=edge[::-1]
    foley=edit.work/'foley.wav'
    write_wav(foley,stereo,RATE)
    mixed=master(foley,edit.work/'voice.wav',edit.work,duration,control_foley=True)
    track=edit.work/'delivery-audio.m4a'
    trim_audio(mixed,track,duration)
    return track


def verify_picture(edit):
    frames=range(edit.plan['count'])
    rows=[edit.anchors[str(f)] for f in frames]
    middle=[row for row in rows if row['shot']==1]
    if edit.key==ISLAND:
        if len({tuple(row['camera']) for row in middle})!=1:
            raise RuntimeError('The island drive camera changed during the proof.')
        motion=('angle',)
    elif edit.key==SHIP:
        if rows[-1]['contact']<.99 or any(row['gap']<.98 for row in middle[10:]):
            raise RuntimeError('The spin or canister proof did not complete.')
        motion=('gap','spin','contact')
    else:
        if min(rows[-1][name] for name in ('catch','lift','roll'))<.99:
            raise RuntimeError('The hook, lift, or roll did not complete.')
        motion=('catch','lift','roll')
    if any(right[name]<left[name] for left,right in zip(rows,rows[1:]) for name in motion):
        raise RuntimeError('A physical event reversed unexpectedly.')
    for row in middle:
        for x,y,z in row['points'][:2]:
            if not (24<x<1056 and 275<y<1550 and z>0):
                raise RuntimeError('The decisive mechanism fell outside the usable frame.')
    previous=None
    largest=0.
    for frame,row in zip(frames,rows,strict=True):
        with Image.open(edit.frames/f'{frame:04}.jpg') as im:
            pixels=np.asarray(im.convert('L').resize((72,128)),dtype=np.int16)
        if np.ptp(pixels)<20:
            raise RuntimeError(f'Blank or clipped frame {frame}.')
        if previous is not None and rows[frame-1]['shot']==row['shot']:
            largest=max(largest,float(np.abs(pixels-previous).mean()))
        previous=pixels
    if largest>24:
        raise RuntimeError('Unexpected picture jump inside a scene.')
    return {'continuous_frames':len(middle),'maximum_neighbor_difference':round(largest,3)}


def finish(edit):
    count=edit.plan['count']
    checks=verify_picture(edit)
    pending=edit.work/'encoding.mp4'
    make_movie(edit,list(range(count)),SIZE,pending,audio(edit),software=True)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    loudness,peak=levels(measure(pending))
    report(loudness,peak)
    encoded_review(pending,samples(edit),edit.work/'encoded-review.jpg',count)
    cover={SHIP:94,ISLAND:39,WORM:52}[edit.key]
    edit.render(cover,cover=True).save(edit.work/'cover.png')
    safety=json.loads((edit.work/'frames-cli/gpu-safety.json').read_text(encoding='utf-8'))
    qa={'full_decode':'pass','duration':count/FPS,'frames':count,'lufs':loudness,'dbtp':peak,
        'voice_sync':sync,'picture':checks,'gpu_guard':safety,'cover_sec':cover/FPS}
    (edit.work/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    pending.replace(edit.work/f'{edit.plan["slug"]}.mp4')


def deliver(key):
    ep,work=FILMS[key],WORK/key
    metadata=json.loads((work/'qa.json').read_text(encoding='utf-8'))
    if metadata['full_decode']!='pass':
        raise RuntimeError('Delivery requires a verified export.')
    folder=Path('C:/clipping/The motion lab')
    slug=ep['slug']
    assets=(('MP4',work/f'{slug}.mp4',folder/f'{slug}.mp4'),
            ('Cover',work/'cover.png',folder/'thumbnails'/f'{slug}.png'),
            ('English captions',work/'captions.srt',folder/'captions'/f'{slug}.srt'))
    for _,src,dst in assets:
        if not src.is_file() or (dst.exists() and file_hash(src)!=file_hash(dst)):
            raise RuntimeError(f'Delivery conflict at {dst}.')
    for _,src,dst in assets:
        if not dst.exists():
            candidate=dst.with_suffix(dst.suffix+'.pending')
            shutil.copyfile(src,candidate)
            if file_hash(candidate)!=file_hash(src):
                raise RuntimeError(f'Incomplete delivery copy of {src.name}.')
            candidate.replace(dst)
    registry=folder/'YouTube Publishing.md'
    heading=f'## {ep["title"]}'
    if heading not in registry.read_text(encoding='utf-8-sig').splitlines():
        links=' · '.join(f'[{label}](<{dst.as_posix()}>)' for label,_,dst in assets)
        refs='\n'.join(f'- [{label}]({url})' for label,url in ep['refs'])
        clarification='- The underwater drive is an imagined mechanism.\n' if key==ISLAND else ''
        with registry.open('a',encoding='utf-8') as out:
            out.write(f'\n\n{heading}\n\n{ep["description"]}\n\n{ep["tags"]} #Engineering #MotionLAB\n\n'
                      f'- {links}\n- Mode B, {metadata["duration"]:.2f}s at 1080 × 1920 and 30 fps. '
                      f'Cover at {metadata["cover_sec"]:.2f}s. Pitch score {ep["score"]}/10.\n'
                      f'{clarification}- Original Blender scenes, local Kokoro narration, and original Foley. Full decode passed.\n'
                      f'- Mix at {metadata["lufs"]:.1f} LUFS and {metadata["dbtp"]:.1f} dBTP.\n{refs}\n')
    print(assets[0][2],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=FILMS)
    parser.add_argument('stage',choices=('proof-contact','proof-retake','proof','frames','deliver'))
    args=parser.parse_args()
    if args.stage=='deliver':
        deliver(args.episode)
    elif args.stage=='frames':
        finish(FilmEdit(args.episode,'frames'))
    else:
        review(FilmEdit(args.episode,args.stage))
