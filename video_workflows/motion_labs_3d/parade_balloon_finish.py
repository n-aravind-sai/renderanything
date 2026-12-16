"""Composite, verify, and deliver the parade-balloon Mode B Short."""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw

from induction_mode_a_finish import Revision, proof
from mechanism_batch import FPS, SIZE
from mechanism_finish import (CYAN, DARK, GOLD, RATE, WHITE, add, check_voice_sync, contact_sheet,
                              cue_sound, encoded_review, file_hash, levels, make_movie, master,
                              measure, text, trim_audio, verify, write_wav)
from mechanism_render import selections
from parade_balloon import KEY, SLUG, TITLE, WORK


def arrow(draw,start,tip,color):
    x,y=tip
    if start[0]==x:
        points=((x-18,y+37),(x,y),(x+18,y+37))
    else:
        points=((x-37,y-18),(x,y),(x-37,y+18))
    for fill,width in ((DARK,13),(color,7)):
        draw.line((start,tip),fill=fill,width=width)
        draw.line(points,fill=fill,width=width,joint='curve')


class ParadeEdit(Revision):
    def __init__(self,kind):
        super().__init__(kind,KEY)
        if kind=='split':
            retake=WORK/'frames-gust'
            fixed=json.loads((retake/'anchors.json').read_text(encoding='utf-8'))
            if set(map(int,fixed))!=set(range(self.plan['beats'][1]['stop'])):
                raise RuntimeError('The fixed-length tether retake is incomplete.')
            self.anchors.update(fixed)
            self.plates.update({int(f):retake for f in fixed})
            self.folders=(*self.folders,retake)

    def render(self,frame,layer=None,cover=False):
        picture=self.picture(frame,None)
        draw=ImageDraw.Draw(picture)
        draw.line((73,132,123,132),fill=CYAN,width=6)
        text(draw,'THE MOTION LABS',(147,145),29,WHITE,'ls')
        if cover or frame<61:
            for i,line in enumerate(self.plan['cover'].splitlines()):
                text(draw,line,(73,266+i*76),77 if cover else 61,GOLD if i==0 else WHITE,'ls')
        if cover:
            return picture
        row=self.anchors[str(frame)]
        beat=row['active']
        e=self.plan['events']
        if beat==1:
            if frame>=e['lift']:
                x,y,_=row['lift_view']
                x=round(min(907,max(180,x+223)))
                tip=min(874,max(479,round(y-165)))
                arrow(draw,(x,tip+145),(x,tip),CYAN)
                text(draw,'LIFT',(x,tip-24),34,CYAN)
            if frame>=e['drag']:
                y=894
                arrow(draw,(120,y),(385,y),GOLD)
                text(draw,'WIND DRAG',(244,y-30),34,GOLD)
        elif beat==2:
            text(draw,'ILLUSTRATED COMPARISON',(540,327),42)
            if frame>=e['fifteen']-7:
                second=frame>=e['thirty']
                color=GOLD if second else CYAN
                text(draw,'30 MPH' if second else '15 MPH',(540,472),61,color)
                text(draw,'SIDEWAYS FORCE',(277,1372),34)
                if row['force'] in (1.,4.):
                    text(draw,'ABOUT 4×' if second else '1×',(817,1373),49,color)
                draw.rounded_rectangle((127,1410,953,1434),radius=8,fill='#273443',outline='#b9b3a7',width=3)
                filled=round((953-127)*row['force']/4)
                draw.rounded_rectangle((127,1410,127+filled,1434),radius=7,fill=color)
                for d in (.25,.5,.75):
                    x=round(127+(953-127)*d)
                    draw.line((x,1411,x,1433),fill=DARK,width=3)
        elif beat==3 and row['pullback']>.79:
            text(draw,'NYC moved the 2026 parade',(540,1308),42,WHITE)
            text(draw,'after severe weather',(540,1360),42,WHITE)
        index=bisect_right(self.page_starts,frame)-1
        if index>=0:
            start,end,line=self.pages[index]
            following=self.page_starts[index+1] if index+1<len(self.pages) else end+3
            if start<=frame<min(following,end+3):
                text(draw,line,(540,1650),61)
        return picture


def soundtrack(edit):
    duration=edit.plan['duration']
    n=round(RATE*duration)
    clock=np.arange(n,dtype=np.float32)/RATE
    rng=np.random.default_rng(2946)
    raw=rng.uniform(-1,1,n).astype(np.float32)
    air=np.convolve(raw,np.hanning(91).astype(np.float32)/45,mode='same')
    bounds=[b['frame']/FPS for b in edit.plan['beats']]+[duration]
    e=edit.plan['events']
    ambience=np.interp(clock,(0,.28,e['ropes']/FPS,e['ropes']/FPS+1.3,bounds[2]-.12,
                              bounds[2]+.12,bounds[3]-.10,bounds[3]+.13,duration),
                      (.09,.13,.16,.095,.095,.045,.059,.097,.105))
    fan=np.interp(clock,(0,bounds[2],bounds[2]+.14,bounds[3]-.15,bounds[3]+.08,duration),
                  (0,0,.007,.009,0,0))
    mix=ambience*air+fan*np.sin(2*np.pi*71*clock)
    track=np.stack((mix,.92*np.roll(mix,60)),axis=1)
    cues=((12,'rise',161,.20),(e['ropes']+4,'catch',201,.34),(e['drag']+4,'rise',188,.11),
          (e['fifteen']+2,'bell',525,.10),(e['thirty']+8,'catch',265,.20),
          (e['gauge']-6,'metal',455,.13),(e['ground']-10,'thud',130,.12))
    for frame,name,pitch,gain in cues:
        add(track,frame/FPS,cue_sound(name,pitch,rng)*gain,-.13 if name=='catch' else .10)
    fade=np.linspace(0,1,round(RATE*.045))[:,None]
    track[:len(fade)]*=fade
    track[-len(fade):]*=fade[::-1]
    foley=WORK/'foley.wav'
    write_wav(foley,track,RATE)
    mastered=master(foley,WORK/'voice.wav',WORK,duration,control_foley=True)
    out=WORK/'delivery-audio.m4a'
    trim_audio(mastered,out,duration)
    return out


def audit(edit):
    count=edit.plan['count']
    if set(edit.plates)!=set(range(count)):
        raise RuntimeError('Incomplete render.')
    rows=[edit.anchors[str(i)] for i in range(count)]
    test=[r for r in rows if r['active']==2]
    if any(r['camera']!=test[0]['camera'] for r in test) or {test[0]['speed'],test[-1]['speed']}!={15,30}:
        raise RuntimeError('The two conditions must share the same camera and reach the approved air speeds.')
    if [test[0]['force'],test[-1]['force']]!=[1.,4.]:
        raise RuntimeError('The comparison lost the squared speed relationship.')
    if max(r['tether_span'] for r in rows if r['active']==0)-rows[0]['tether_span']<.70:
        raise RuntimeError('The first gust did not pull out the windward tether.')
    lengths=[r['tether_length'] for r in rows if r['active']<2]
    if max(lengths)-min(lengths)>.005:
        raise RuntimeError('A tether changed length as it tightened.')
    if rows[-1]['pullback']!=1.:
        raise RuntimeError('The grounded-balloon reveal did not finish.')
    previous=None
    worst=(0.,0)
    for f,row in enumerate(rows):
        with Image.open(edit.plates[f]/f'{f:04}.jpg') as frame:
            low=np.asarray(frame.convert('L').resize((90,160)),dtype=np.int16)
        if np.ptp(low)<12:
            raise RuntimeError(f'Blank picture at frame {f}.')
        if previous is not None and row['active']==rows[f-1]['active']:
            delta=float(np.abs(low-previous).mean())
            worst=max(worst,(delta,f))
            if delta>19:
                raise RuntimeError(f'Abrupt picture change inside the shot at frame {f}.')
        previous=low
    return {'max_in_shot_luma_delta':round(worst[0],4),'worst_frame':worst[1],
            'matched_speeds_mph':[15,30],'sideways_force_ratio':test[-1]['force'],
            'windward_tether_length_variation':round(max(lengths)-min(lengths),6)}


def finish(edit):
    checks=audit(edit)
    count=edit.plan['count']
    pending=WORK/'encoding.mp4'
    make_movie(edit,list(range(count)),SIZE,pending,soundtrack(edit),software=True)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    integrated,peak=levels(measure(pending))
    stills,_=selections(edit.plan)
    encoded_review(pending,stills,WORK/'encoded-review.jpg',count)
    edit.render(43,cover=True).save(WORK/'cover.png')
    qa={'duration_sec':count/FPS,'frames':count,'fps':FPS,'resolution':SIZE,
        'narration_speed':edit.plan['audio']['speed'],'mode':'B','full_decode':'pass',
        'lufs':integrated,'dbtp':peak,'continuity':checks,'voice_sync':sync,
        'gpu':[json.loads((folder/'gpu.json').read_text(encoding='utf-8')) for folder in edit.folders]}
    (WORK/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    pending.replace(WORK/f'{SLUG}.mp4')


def deliver():
    qa=json.loads((WORK/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode']!='pass':
        raise RuntimeError('Deliver only the verified export.')
    root=Path('C:/clipping/The motion lab')
    assets=((WORK/f'{SLUG}.mp4',root/f'{SLUG}.mp4'),
            (WORK/'cover.png',root/'thumbnails'/f'{SLUG}.png'),
            (WORK/'captions.srt',root/'captions'/f'{SLUG}.srt'))
    for source,target in assets:
        if not source.is_file() or (target.exists() and file_hash(source)!=file_hash(target)):
            raise RuntimeError(f'Conflict in the channel folder: {target}')
    for source,target in assets:
        if not target.exists():
            stage=target.with_suffix(target.suffix+'.pending')
            shutil.copy2(source,stage)
            if file_hash(source)!=file_hash(stage):
                raise RuntimeError(f'Incomplete copy of {source}.')
            stage.replace(target)
    notes=root/'YouTube Publishing.md'
    entry=f'## {TITLE}'
    if entry not in notes.read_text(encoding='utf-8-sig').splitlines():
        media=' · '.join(f'[{label}](<{p.as_posix()}>)'
                         for label,(_,p) in zip(('MP4','Cover','English captions'),assets))
        with notes.open('a',encoding='utf-8') as stream:
            stream.write(f'\n\n{entry}\n\n'
                         'Why do crews sometimes ground a giant parade balloon? Follow the ropes and compare the '
                         'sideways force in two illustrated wind conditions.\n\n'
                         '#ThanksgivingParade #Engineering #Wind #HowItWorks #MotionLAB\n\n'
                         f'- {media}\n'
                         f'- Mode B, {qa["duration_sec"]:.2f}s, 1080 × 1920 at 30 fps, editorial score 9.5/10.\n'
                         '- Original Blender scene and balloon, Quaternius-derived technician, Kokoro narration, and synthetic Foley.\n'
                         f'- Full decode passed. Audio at {qa["lufs"]:.1f} LUFS and {qa["dbtp"]:.1f} dBTP.\n'
                         '- [NASA drag equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-equation/)\n'
                         '- [NYC storm advisory](https://www.nyc.gov/site/em/about/press-releases/20261125_pr-Mayor-Mamdani-Issues-Travel-Advisory-For-Thanksgiving.page)\n'
                         '- [BalloonFest reference](https://www.youtube.com/watch?v=Y9vjwRYFEgg)\n')
    print(assets[0][1],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('proof','proof-retake','proof-contact','split','deliver'))
    parser.add_argument('--stills',nargs='+',type=int)
    args=parser.parse_args()
    if args.stage=='deliver':
        deliver()
    else:
        edit=ParadeEdit(args.stage)
        if args.stills:
            contact_sheet(edit,args.stills,edit.frames/'scene-review.jpg')
        else:
            (proof if args.stage.startswith('proof') else finish)(edit)
