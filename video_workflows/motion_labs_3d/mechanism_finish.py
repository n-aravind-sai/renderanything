"""Composite, verify, and deliver the three approved Shorts."""

import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import re
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from finish import (RATE, add, check_voice_sync, contact_sheet, cue_sound, encoded_review, levels,
                    make_movie, master, measure, report, stamp, trim_audio, verify, write_wav)
from handoff import file_hash
from mechanism_batch import FPS, SHORTS, SIZE, WORK
from mechanism_render import selections


WHITE='#fff7e8'
DARK='#1a2634'
CYAN='#94edf2'
GOLD='#ffce8a'
CORAL='#ffbb9b'
FONT_PATH=Path('C:/Windows/Fonts/segoeuib.ttf')
FONTS={i:ImageFont.truetype(str(FONT_PATH),i) for i in (29,34,42,49,61,77)}

CUES={
    'induction': ((0,.19,'catch',208,.28),(0,.65,'metal',434,.26),(0,.83,'glug',218,.23),
                  (1,.32,'rise',221,.10),(2,.60,'bubble',245,.17),(2,.77,'glug',203,.21),
                  (3,.59,'thud',144,.22),(3,.76,'metal',928,.40)),
    'wing': ((0,.21,'bite',176,.36),(0,.36,'crunch',107,.23),(1,.47,'rise',126,.17),
             (2,.43,'bite',145,.43),(2,.65,'crunch',107,.23),
             (3,.39,'bite',154,.44),(3,.64,'crunch',110,.22)),
    'tires': ((0,.31,'crunch',104,.33),(0,.55,'crunch',117,.31),(1,.46,'bite',119,.18),
              (2,.61,'thud',124,.18),(3,.30,'crunch',94,.28),(3,.52,'bite',131,.33)),
}


def text(draw,value,xy,size=42,color=WHITE,align='ms'):
    draw.text(xy,value,font=FONTS[size],anchor=align,fill=color,stroke_width=3 if size<50 else 5,
              stroke_fill=DARK)


def label(draw,name,at,target,tint=CYAN):
    x,y,z=target
    if not (35<x<1045 and 310<y<1540 and z>0.):
        return
    start=(at[0],at[1]+14)
    elbow=(start[0],start[1]+32)
    draw.line((start,elbow,(x,y)),fill=DARK,width=9)
    draw.line((start,elbow,(x,y)),fill=tint,width=4)
    draw.ellipse((x-9,y-9,x+9,y+9),fill=tint,outline=DARK,width=3)
    text(draw,name,at,34,tint)


class Edit:
    def __init__(self,key,kind,*,work=None):
        self.key=key
        self.work=WORK/key if work is None else work
        self.frames=self.work/kind
        self.plan=json.loads((self.work/'timing.json').read_text(encoding='utf-8'))
        self.anchors=json.loads((self.frames/'anchors.json').read_text(encoding='utf-8'))
        self.beat_starts=[x['frame'] for x in self.plan['beats']]
        pages=(self.work/'captions.srt').read_text(encoding='utf-8').strip().split('\n\n')
        self.pages=[(*map(stamp,lines[1].split(' --> ')),lines[2]) for p in pages if (lines:=p.splitlines())]
        self.page_starts=[x[0] for x in self.pages]
        caption_words=' '.join(page[2] for page in self.pages)
        narration=' '.join(b['narration'] for b in self.plan['beats'])
        canonical=lambda s: re.findall(r"[\w]+",s.casefold().replace('’',"'"))
        if canonical(caption_words)!=canonical(narration):
            raise RuntimeError('The caption text diverged from the approved narration.')

    def cast(self,selected):
        return {}

    def graphics(self,draw,beat,u,info):
        points=info['points']
        if self.key=='induction':
            if beat==0:
                text(draw,'SAME BURNER  •  TIME COMPRESSED',(540,470),34)
                text(draw,'PLAIN ALUMINUM' if u<.48 else 'INDUCTION-COMPATIBLE STEEL',
                     (540,1420),42,CORAL if u<.48 else CYAN)
            elif beat==1:
                label(draw,'COPPER COIL',(280,570),points['coil'],GOLD)
                text(draw,'MAGNETIC FIELD  /  SLOWED VIEW',(540,1420),34,CYAN)
            elif beat==2:
                label(draw,'HEAT IN THE PAN BASE' if u>.45 else 'INDUCED CURRENT',
                      (552,555),points['base'],GOLD)
            else:
                text(draw,'MAGNET TEST ON COLD PANS',(540,478),42)
                text(draw,'ALUMINUM',(287,1395),34,CORAL)
                text(draw,'STEEL',(775,1395),34,CYAN)
        elif self.key=='wing':
            if beat==1:
                label(draw,'AIR CHANNELS',(298,510),points['air'],CYAN)
                text(draw,'PNEUMATIC DEICING BOOT',(540,1415),42,GOLD)
            elif beat==2:
                label(draw,'DEICING BOOT',(270,532),points['boot'],GOLD)
                if u>.48:
                    text(draw,'AIRFLOW CARRIES THE ICE BACK',(540,1430),34,CYAN)
            elif beat==3:
                text(draw,'SLOW-MOTION REPLAY',(540,466),34,CYAN)
                phase='BOOT EXPANDS' if u<.43 else 'ICE SHEDS' if u<.73 else 'BOOT DEFLATES'
                text(draw,phase,(540,1410),42,GOLD)
        elif beat==1:
            label(draw,'SIPES',(356,565),points['sipe'],CYAN)
            text(draw,'EXTRA EDGES AT THE SNOW',(540,1420),42)
        elif beat in (2,3) and not info['road']:
            text(draw,'SAME RUBBER  •  SAME SNOW',(540,585),42)
            text(draw,'PLAIN',(283,1330),42,CORAL)
            text(draw,'SIPED',(795,1330),42,CYAN)
            text(draw,'EQUAL PRESSURE' if beat==2 else 'SAME DIRECTION AND SPEED',
                 (540,1460),34)

    def render(self,frame,layer=None,cover=False):
        with Image.open(self.frames/f'{frame:04}.jpg') as still:
            picture=still.convert('RGB')
        if picture.size!=SIZE:
            picture=picture.resize(SIZE,Image.Resampling.LANCZOS)
        draw=ImageDraw.Draw(picture)
        draw.line((73,132,123,132),fill=CYAN,width=6)
        text(draw,'THE MOTION LABS',(147,145),29,WHITE,'ls')
        if cover:
            for i,line in enumerate(self.plan['cover'].splitlines()):
                text(draw,line,(73,276+i*84),77,GOLD if i==0 else WHITE,'ls')
            return picture
        beat=bisect_right(self.beat_starts,frame)-1
        row=self.plan['beats'][beat]
        u=(frame-row['frame'])/(row['stop']-row['frame'])
        self.graphics(draw,beat,u,self.anchors[str(frame)])
        if frame<86:
            for i,line in enumerate(self.plan['cover'].splitlines()):
                text(draw,line,(73,263+i*74),61,GOLD if i==0 else WHITE,'ls')
        page=bisect_right(self.page_starts,frame)-1
        if page>=0:
            start,end,line=self.pages[page]
            next_start=self.page_starts[page+1] if page+1<len(self.pages) else end+4
            if start<=frame<min(next_start,end+4):
                text(draw,line,(540,1660),61)
        return picture


def make_audio(edit):
    duration=edit.plan['duration']
    clock=np.arange(round(duration*RATE),dtype=np.float32)/RATE
    rng=np.random.default_rng(2317)
    raw=rng.uniform(-1,1,len(clock)).astype(np.float32)
    air=np.convolve(raw,np.hanning(95).astype(np.float32)/47,mode='same')
    gain,frequency={'induction':(.045,93.),'wing':(.16,71.),'tires':(.080,54.)}[edit.key]
    motor=.010*(np.sin(math.tau*frequency*clock)+.24*np.sin(math.tau*frequency*2*clock))
    bed=gain*air+motor
    fx=np.stack((bed,np.roll(bed,83)*.92),axis=1)
    log=[]
    for beat,p,cue,pitch,level in CUES[edit.key]:
        b=edit.plan['beats'][beat]
        frame=b['frame']+round((b['stop']-b['frame'])*p)
        add(fx,frame/FPS,cue_sound(cue,pitch,rng)*level,(-1)**beat*.13)
        log.append({'frame':frame,'cue':cue})
    fade=np.linspace(.45,1,round(RATE*.02))
    fx[:len(fade)]*=fade[:,None]
    fx[-len(fade):]*=fade[::-1,None]
    foley=edit.work/'foley.wav'
    write_wav(foley,fx,RATE)
    mastered=master(foley,edit.work/'voice.wav',edit.work,duration,control_foley=True)
    output=edit.work/'delivery-audio.m4a'
    trim_audio(mastered,output,duration)
    (edit.work/'foley-cues.json').write_text(json.dumps(log,indent=2),encoding='utf-8')
    return output


def proof(edit):
    stills,clips=selections(edit.plan)
    make_movie(edit,[f for clip in clips for f in clip],(432,768),edit.frames/'movement-review.mp4')
    contact_sheet(edit,stills,edit.frames/'contact-sheet.jpg')


def verify_motion(edit):
    rows=[edit.anchors[str(i)] for i in range(edit.plan['count'])]
    def shot(n):
        return [row for row in rows if row['active']==n]
    if edit.key=='induction':
        if max(row['boil'] for row in shot(0)[:len(shot(0))//2]) or max(r['boil'] for r in shot(0))<.95:
            raise RuntimeError('The matched pan test did not show both states.')
        if max(r['boil'] for r in shot(2))<.95:
            raise RuntimeError('No boiling water in the cutaway payoff.')
    elif edit.key=='wing':
        for n in (0,2,3):
            span=shot(n)
            amounts=[r['boot'] for r in span]
            if max(amounts)<.95 or amounts[-1]>.04 or span[-1]['release']<.98:
                raise RuntimeError('The boot cycle did not finish in the expected order.')
    else:
        compared=shot(3)
        traversed=[r['slide'] for r in compared if not r['road']]
        if (max(r['pressure'] for r in shot(2))<.99 or traversed[-1]<.25 or
                any(b<a for a,b in zip(traversed,traversed[1:])) or not compared[-1]['road']):
            raise RuntimeError('The matched tread test did not complete its shared motion.')
    cuts={0,*edit.beat_starts}
    if edit.key=='tires':
        cuts.update(i for i in range(1,len(rows)) if rows[i]['road']!=rows[i-1]['road'])
    if edit.key=='induction':
        cuts.add(math.ceil(.48*edit.plan['beats'][0]['stop']))
    old=None
    jumps=[]
    for i in range(len(rows)):
        with Image.open(edit.frames/f'{i:04}.jpg') as im:
            small=np.asarray(im.convert('L').resize((72,128)),dtype=np.int16)
        if small.max()<28 or np.ptp(small)<12:
            raise RuntimeError(f'Blank or flattened Blender frame {i}.')
        if i not in cuts:
            delta=np.abs(small-old)
            if delta.mean()>33 and (delta>40).mean()>.22:
                jumps.append(i)
        old=small
    if jumps:
        raise RuntimeError(f'Unexpected abrupt picture change at frames {jumps[:12]}.')


def finish(edit):
    verify_motion(edit)
    count=edit.plan['count']
    track=make_audio(edit)
    pending=edit.work/'encoding.mp4'
    output=edit.work/f'{edit.plan["slug"]}.mp4'
    make_movie(edit,list(range(count)),SIZE,pending,track)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    loudness,peak=levels(measure(pending))
    report(loudness,peak)
    stills,_=selections(edit.plan)
    encoded_review(pending,[0,*stills,count-1],edit.work/'encoded-review.jpg',count)
    # Keep the opening object in the cover.
    cover_frame=round(edit.plan['beats'][0]['stop']*.32)
    edit.render(cover_frame,cover=True).save(edit.work/'cover.png')
    payload={
        'frames':count,'duration_sec':count/FPS,'fps':FPS,'resolution':SIZE,
        'audio_lufs':loudness,'true_peak_dbtp':peak,'full_decode':'pass','mechanism_and_cut_checks':'pass',
        'encoded_voice_sync':sync,'cover_frame':cover_frame,
        'gpu':json.loads((edit.frames/'gpu.json').read_text(encoding='utf-8')),
    }
    (edit.work/'qa.json').write_text(json.dumps(payload,indent=2),encoding='utf-8')
    pending.replace(output)
    print(output,flush=True)


def deliver(destination):
    sections=[]
    transfers=[]
    for key,data in SHORTS.items():
        work=WORK/key
        qa=json.loads((work/'qa.json').read_text(encoding='utf-8'))
        if qa['full_decode']!='pass' or qa['mechanism_and_cut_checks']!='pass':
            raise RuntimeError(f'{data["title"]} must pass export verification.')
        slug=data['slug']
        paths=((work/f'{slug}.mp4',destination/f'{slug}.mp4'),
               (work/'cover.png',destination/'thumbnails'/f'{slug}.png'),
               (work/'captions.srt',destination/'captions'/f'{slug}.srt'))
        transfers.extend(paths)
        media=' · '.join(f'[{label}](<{p.as_posix()}>)'
                         for label,(_,p) in zip(('MP4','Cover','English captions'),paths))
        refs='\n'.join(f'- [{name}]({url})' for name,url in data['refs'])
        balance=' The matched tread demo is illustrative.' if key=='tires' else ''
        sections.append(f'## {data["title"]}\n\n{data["description"]}\n\n{data["tags"]}\n\n'
            f'- {media}\n- 1080 × 1920, 30 fps, {qa["duration_sec"]:.2f} seconds, H.264 and 48 kHz stereo AAC.\n'
            f'- Cover frame {qa["cover_frame"]} at {qa["cover_frame"]/FPS:.2f}s. Editorial concept score {data["score"]}/10.\n'
            f'- Full decode passed. {qa["audio_lufs"]:.1f} LUFS and {qa["true_peak_dbtp"]:.1f} dBTP.\n'
            f'- Original Motion LAB Blender animation, approved Kokoro narration, and synthesized Foley.{balance}\n\n'
            f'### Research references\n\n{refs}\n')
    for source,target in transfers:
        if not source.is_file() or (target.exists() and file_hash(source)!=file_hash(target)):
            raise RuntimeError(f'Cannot replace delivery file {target}.')
    for source,target in transfers:
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            pending=target.with_name(target.name+'.pending')
            shutil.copy2(source,pending)
            if file_hash(source)!=file_hash(pending):
                raise RuntimeError(f'The staged copy did not match {source}.')
            pending.replace(target)
    notes=destination/'YouTube Publishing.md'
    existing=notes.read_text(encoding='utf-8-sig').splitlines() if notes.exists() else []
    additions=[item for item in sections if item.splitlines()[0] not in existing]
    if additions:
        with notes.open('a',encoding='utf-8') as stream:
            stream.write('\n\n'+'\n\n'.join(additions))
    print(destination,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=(*SHORTS,'deliver'))
    parser.add_argument('stage',choices=('proof','proof-retake','frames'),nargs='?',default='frames')
    args=parser.parse_args()
    if args.episode=='deliver':
        deliver(Path('C:/clipping/The motion lab'))
    else:
        edit=Edit(args.episode,args.stage)
        (proof if args.stage.startswith('proof') else finish)(edit)
