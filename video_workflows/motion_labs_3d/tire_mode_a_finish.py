"""Finish and verify the 3D winter-tire Short against its approved timeline."""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw

from induction_mode_a_finish import Revision, proof
from mechanism_batch import FPS, SHORTS, SIZE
from mechanism_finish import (CORAL, CYAN, DARK, GOLD, RATE, WHITE, add, check_voice_sync, cue_sound,
                              encoded_review, file_hash, levels, make_movie, master,
                              measure, report, text, trim_audio, verify, write_wav)
from mechanism_render import selections
from tire_mode_a import KEY, SLUG, TITLE, WORK


def callout(draw,name,base,target,color):
    x,y,z=target
    if 35<x<1045 and 310<y<1540 and z>0:
        start=(base[0],base[1]-38)
        elbow=(base[0],base[1]-65)
        draw.line((start,elbow,(x,y)),fill=DARK,width=8,joint='curve')
        draw.line((start,elbow,(x,y)),fill=color,width=4,joint='curve')
        draw.ellipse((x-8,y-8,x+8,y+8),fill=color,outline=DARK,width=3)
        text(draw,name,base,34,color)


class TireEdit(Revision):
    def __init__(self,kind):
        super().__init__(kind,KEY)

    def render(self,frame,layer=None,cover=False):
        picture=self.picture(frame,layer)
        draw=ImageDraw.Draw(picture)
        draw.line((73,132,123,132),fill=CYAN,width=6)
        text(draw,'THE MOTION LABS',(147,145),29,WHITE,'ls')
        if cover or frame<62:
            for i,line in enumerate(self.plan['cover'].splitlines()):
                text(draw,line,(73,265+i*77),77 if cover else 61,GOLD if i==0 else WHITE,'ls')
        if cover:
            return picture
        at=self.anchors[str(frame)]
        beat,e,points=at['active'],self.plan['events'],at['points']
        if beat in (0,4):
            if beat==4:
                text(draw,'ILLUSTRATED COMPARISON',(540,373),42)
                text(draw,'SAME START SPEED  •  SAME BRAKE POINT',(540,437),34,CYAN)
            if frame>=e['line']:
                callout(draw,'STOP LINE',(778,1324),points['target'],GOLD)
        elif beat==1 and frame>=e['cuts']+10:
            callout(draw,'TINY CUTS',(775,1363),points['sample'],CYAN)
        elif beat==2 and frame>=e['flex']+7:
            callout(draw,'SIPES OPEN UNDER LOAD',(429,1378),points['sipe'],CYAN)
        elif beat==3:
            text(draw,'SAME RUBBER  •  SAME SNOW',(540,490),42)
            text(draw,'PLAIN',(279,1327),42,CORAL)
            text(draw,'SIPED',(799,1327),42,CYAN)
            text(draw,'EQUAL PRESSURE' if frame<e['pull'] else 'SAME DIRECTION AND SPEED',
                 (540,1449),34)
        page=bisect_right(self.page_starts,frame)-1
        if page>=0:
            start,end,line=self.pages[page]
            next_start=self.page_starts[page+1] if page+1<len(self.pages) else end+3
            if start<=frame<min(next_start,end+3):
                text(draw,line,(540,1640),61)
        return picture


def sound(edit):
    duration=edit.plan['duration']
    n=round(RATE*duration)
    t=np.arange(n,dtype=np.float32)/RATE
    rng=np.random.default_rng(2804)
    raw=rng.uniform(-1,1,n).astype(np.float32)
    air=np.convolve(raw,np.hanning(135).astype(np.float32)/67,mode='same')
    rolling=np.convolve(raw,np.hanning(35).astype(np.float32)/17,mode='same')
    speed=np.interp(t,np.arange(edit.plan['count'])/FPS,
                    [edit.anchors[str(f)]['speed'] for f in range(edit.plan['count'])])
    bed=.093*air+(.093*rolling+.025*np.sin(2*np.pi*48*t))*speed
    track=np.stack((bed,.91*np.roll(bed,51)),axis=1)
    e=edit.plan['events']
    cues=((17,'crunch',93,.20),(e['past']+5,'crunch',126,.32),(e['grooves']+2,'catch',164,.12),
          (e['cuts']+9,'bite',135,.16),(e['flex']+12,'crunch',193,.17),
          (e['press']+27,'thud',135,.21),(e['pull']+14,'crunch',116,.29),
          (e['edges']+8,'bite',116,.22),(e['replay']+17,'crunch',101,.22),
          (e['stop']+5,'crunch',122,.18))
    for frame,name,pitch,gain in cues:
        add(track,frame/FPS,cue_sound(name,pitch,rng)*gain,-.12 if frame%2 else .12)
    fade=np.linspace(0,1,round(RATE*.055))[:,None]
    track[:len(fade)]*=fade
    track[-len(fade):]*=fade[::-1]
    foley=WORK/'foley.wav'
    write_wav(foley,track,RATE)
    mix=master(foley,WORK/'voice.wav',WORK,duration,control_foley=True)
    output=WORK/'delivery-audio.m4a'
    trim_audio(mix,output,duration)
    return output


def audit(edit):
    count=edit.plan['count']
    if set(edit.plates)!=set(range(count)):
        raise RuntimeError('The render is missing picture frames.')
    rows=[edit.anchors[str(f)] for f in range(count)]
    brakes=[[r for r in rows if r['active']==shot] for shot in (0,4)]
    if not all(r['eye']==rows[0]['eye'] and r['angle']==rows[0]['angle']
               and r['scale']==rows[0]['scale'] and r['points']['target']==rows[0]['points']['target']
               for run in brakes for r in run):
        raise RuntimeError('The two braking runs differ in camera or marker position.')
    if any(brakes[0][0][k]!=brakes[1][0][k] for k in ('front_x','speed')):
        raise RuntimeError('The two braking runs have different initial conditions.')
    if brakes[0][-1]['front_x']<=.1 or not brakes[1][-1]['front_x']< -1.10 or brakes[1][-1]['speed']:
        raise RuntimeError('The payoff must show the baseline crossing and the second run stopped short.')
    if any(any(b['front_x']<a['front_x'] or b['speed']>a['speed'] for a,b in zip(run,run[1:]))
           for run in brakes):
        raise RuntimeError('A vehicle jumped backward or accelerated during braking.')
    for shot in (2,3):
        if max(r['pressure'] for r in rows if r['active']==shot)!=1.:
            raise RuntimeError('The intended amount of tread compression was not shown.')
    if max(r['slide'] for r in rows)!=.27:
        raise RuntimeError('The matched slide did not reach its endpoint.')
    actions={r['model_glove']['action'] for r in rows if 'model_glove' in r}
    if actions!={'press','pinch'}:
        raise RuntimeError('The character must trace the groove and grip the second sample.')
    previous=None
    worst=(0.,0)
    for f,row in enumerate(rows):
        with Image.open(edit.plates[f]/f'{f:04}.jpg') as frame:
            low=np.asarray(frame.convert('L').resize((90,160)),dtype=np.int16)
        if np.ptp(low)<12:
            raise RuntimeError(f'Blank or flattened picture at frame {f}.')
        if previous is not None and row['active']==rows[f-1]['active']:
            delta=float(np.abs(low-previous).mean())
            worst=max(worst,(delta,f))
            if delta>17:
                raise RuntimeError(f'An abrupt picture change remains inside a shot at frame {f}.')
        previous=low
    return {'first_crossing_frame':next(i for i,r in enumerate(rows) if r['active']==0 and r['front_x']>0),
            'final_front_x':brakes[1][-1]['front_x'],'max_within_shot_luma_delta':round(worst[0],4),
            'max_delta_frame':worst[1],'model_glove_frames':sum('model_glove' in r for r in rows)}


def finish(edit):
    continuity=audit(edit)
    count=edit.plan['count']
    pending=WORK/'encoding.mp4'
    make_movie(edit,list(range(count)),SIZE,pending,sound(edit),software=True)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    integrated,peak=levels(measure(pending))
    report(integrated,peak)
    stills,_=selections(edit.plan)
    encoded_review(pending,stills,WORK/'encoded-review.jpg',count)
    cover=continuity['first_crossing_frame']-15
    edit.render(cover,cover=True).save(WORK/'cover.png')
    qa={'duration_sec':count/FPS,'frames':count,'fps':FPS,'resolution':SIZE,'mode':'A',
        'narration_speed':edit.plan['audio']['speed'],
        'audio_lufs':integrated,'true_peak_dbtp':peak,'cover_frame':cover,'full_decode':'pass',
        'continuity':continuity,'encoded_voice_sync':sync,
        'gpu':[json.loads((p/'gpu.json').read_text(encoding='utf-8')) for p in edit.folders]}
    (WORK/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    pending.replace(WORK/f'{SLUG}.mp4')


def deliver():
    qa=json.loads((WORK/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode']!='pass' or qa['continuity']['model_glove_frames']<1:
        raise RuntimeError('The Mode A revision has not passed verification.')
    root=Path('C:/clipping/The motion lab')
    assets=((WORK/f'{SLUG}.mp4',root/f'{SLUG}.mp4'),(WORK/'cover.png',root/'thumbnails'/f'{SLUG}.png'),
            (WORK/'captions.srt',root/'captions'/f'{SLUG}.srt'))
    for source,target in assets:
        if not source.is_file() or (target.exists() and file_hash(source)!=file_hash(target)):
            raise RuntimeError(f'Conflict in the channel folder: {target}')
    for source,target in assets:
        if not target.exists():
            staged=target.with_suffix(target.suffix+'.pending')
            shutil.copy2(source,staged)
            if file_hash(staged)!=file_hash(source):
                raise RuntimeError(f'Incomplete copy of {source}.')
            staged.replace(target)
    entry=f'## {TITLE} (Mode A, natural-speed narration and 3D character)'
    notes=root/'YouTube Publishing.md'
    if entry not in notes.read_text(encoding='utf-8-sig').splitlines():
        media=' · '.join(f'[{label}](<{p.as_posix()}>)'
                         for label,(_,p) in zip(('MP4','Cover','English captions'),assets))
        refs=[*SHORTS['tires']['refs'],
              ('Quaternius Ultimate Modular Men Pack',
               'https://quaternius.com/packs/ultimatemodularcharacters.html'),
              ('Lighting and camera reference','https://github.com/Leonxlnx/golden-temple'),
              ('Mechanism framing reference','https://github.com/wheresryan22/anatomy')]
        reference_lines=''.join(f'- [{label}]({url})\n' for label,url in refs)
        with notes.open('a',encoding='utf-8') as stream:
            stream.write(f'\n\n{entry}\n\n'
                'What do the tiny cuts in winter tires do? Follow the rubber to the snow, '
                'then watch an illustrated braking comparison on the same track.\n\n'
                '#WinterTires #Engineering #TireSipes #HowItWorks #MotionLAB\n\n'
                f'- {media}\n'
                f'- Mode A, {qa["duration_sec"]:.2f}s, 1080 × 1920 at 30 fps. '
                'Original Blender animation, adapted Quaternius (CC0) hoodie arm, '
                'Kokoro narration at its native pace, and synthetic Foley.\n'
                f'- Full decode passed. Audio at {qa["audio_lufs"]:.1f} LUFS and {qa["true_peak_dbtp"]:.1f} dBTP.\n'
                f'{reference_lines}')
    print(assets[0][1],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('proof','proof-retake','split','deliver'))
    parser.add_argument('--stills',nargs='+',type=int)
    args=parser.parse_args()
    if args.stage=='deliver':
        deliver()
    else:
        edit=TireEdit(args.stage)
        if args.stills:
            layers=edit.cast(args.stills)
            for f in args.stills:
                edit.render(f,layers.get(f)).resize((432,768),Image.Resampling.LANCZOS).save(edit.frames/f'cut-{f}.jpg')
        else:
            (proof if args.stage.startswith('proof') else finish)(edit)
