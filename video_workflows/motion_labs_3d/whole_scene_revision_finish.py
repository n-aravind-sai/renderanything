"""Finish the wider stories using the unchanged Blender archive for the close-ups."""
import argparse
from bisect import bisect_right
from functools import lru_cache
import json
import math
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw

from continuous_mechanism_finish import ContinuousEdit, soundtrack
from continuous_mechanisms import BRAKE, EPISODES, PHONE, SPACE
from mechanism_batch import FPS, SIZE, WORK, phase
from mechanism_finish import (CYAN, DARK, GOLD, WHITE, check_voice_sync, contact_sheet,
                              encoded_review, file_hash, levels, make_movie, measure,
                              report, stamp, text, verify)
from whole_scene_revision import alignment, archive_frame, plan_at, revision_work


def canvas(path):
    with Image.open(path) as file:
        return file.convert('RGB').resize(SIZE,Image.Resampling.LANCZOS)


def extend_truck_foreground(picture):
    """Fill any ground lost below the near plane in the archived exterior framing."""
    width,height=picture.size
    strip=np.asarray(picture.crop((0,round(height*.72),width,height)).resize((44,round(height*.28))),
                     dtype=np.int16)
    sky=np.array((118,141,157),dtype=np.int16)
    rows=np.flatnonzero(np.mean(np.max(np.abs(strip-sky),axis=2)<=6,axis=1)>.9)
    if len(rows)>24:
        y=round(height*.72)+int(rows[0])-64
        picture.paste(picture.crop((0,y,width,y+1)).resize((width,height-y)),(0,y))
    return picture


def on_screen(picture, source, points):
    corners = [p[:2] for p in points]
    if not all(p[2] > 0 for p in points):
        return
    left,top = (math.floor(min(p[i] for p in corners)) for i in (0,1))
    right,bottom = (math.ceil(max(p[i] for p in corners))+1 for i in (0,1))
    if right-left<11 or bottom-top<20 or left<0 or top<0 or right>=SIZE[0] or bottom>=SIZE[1]:
        return
    equations,values = [],[]
    sw,sh = source.size
    for (x,y),(u,v) in zip(corners,((0,0),(sw,0),(sw,sh),(0,sh)),strict=True):
        x,y=x-left,y-top
        equations.extend(((x,y,1,0,0,0,-u*x,-u*y),(0,0,0,x,y,1,-v*x,-v*y)))
        values.extend((u,v))
    coeffs=np.linalg.solve(equations,values)
    pixels=source.transform((right-left,bottom-top),Image.Transform.PERSPECTIVE,coeffs,Image.Resampling.BICUBIC)
    mask=Image.new('L',pixels.size)
    ImageDraw.Draw(mask).polygon([(x-left,y-top) for x,y in corners],fill=255)
    picture.paste(pixels,(left,top),mask)


class WholeSceneEdit:
    def __init__(self,key,folder):
        self.key=key
        self.work=revision_work(key)
        self.frames=self.work/folder
        self.plan=plan_at(self.work)
        self.archive=ContinuousEdit(key,'frames')
        self.cues=alignment(key,self.plan,self.archive.plan)
        self.anchors=json.loads((self.frames/'anchors.json').read_text(encoding='utf-8'))
        self.available=sorted(map(int,self.anchors))
        self.start,self.stop=(self.plan['beats'][i]['frame'] for i in (1,2))
        a,b=self.archive.plan['beats'][1]['frame'],self.archive.plan['beats'][1]['stop']
        if any(not (self.archive.frames/f'{f:04}.jpg').is_file() for f in range(a,b)):
            raise RuntimeError('The archived mechanism shot has missing frames.')
        pages=(self.work/'captions.srt').read_text(encoding='utf-8').strip().split('\n\n')
        self.pages=[(*map(stamp,lines[1].split(' --> ')),lines[2]) for p in pages if (lines:=p.splitlines())]
        self.page_starts=[x[0] for x in self.pages]
        self.first=int(self.available[0])
        self.incoming=max(f for f in self.available if f<self.start)
        self.outgoing=min(f for f in self.available if f>=self.stop)
        self.cut_in=self.exterior(self.incoming)[0]
        self.cut_out=self.exterior(self.outgoing)[0]

    def cast(self,selected):
        return {}

    def exterior(self, frame):
        at=bisect_right(self.available,frame)
        pick=min(self.available[max(0,at-1):at+1],key=lambda x:abs(x-frame))
        picture=canvas(self.frames/f'{pick:04}.jpg')
        if self.key==BRAKE:
            extend_truck_foreground(picture)
        return picture,self.anchors[str(pick)]

    @lru_cache(maxsize=8)
    def plate(self, source):
        return canvas(self.archive.frames/f'{source:04}.jpg')

    def mechanism(self,frame):
        f=archive_frame(frame,self.cues)
        a,b=math.floor(f),math.ceil(f)
        picture=self.plate(a).copy() if a==b else Image.blend(self.plate(a),self.plate(b),f-a)
        row=self.archive.anchors[str(round(f))]
        if self.key==PHONE:
            self.archive.compare(picture,row)
        elif self.key==BRAKE:
            raw=picture.crop((25,630,1058,1216))
            under=self.cut_in if frame < self.stop-16 else self.cut_out
            picture=Image.blend(under,Image.new('RGB',SIZE,'#142331'),.67)
            weight=min(phase(frame,self.start-1,self.start+11),1-phase(frame,self.stop-10,self.stop))
            x,y=round(34+81*(1-weight)),round(668+115*(1-weight))
            w=SIZE[0]-2*x
            height=round(w*raw.height/raw.width)
            picture.paste(raw.resize((w,height),Image.Resampling.LANCZOS),(x,y))
            draw=ImageDraw.Draw(picture)
            draw.line((x,y,x+w,y),fill=CYAN,width=4)
            text(draw,'REAR AXLE CUTAWAY',(540,y-28),34,CYAN)
        return picture

    def display(self,shake,strength):
        tile=Image.new('RGB',(185,304),'#14262f')
        tile.paste(self.archive.panel(shake,strength,(185,130)),(0,83))
        draw=ImageDraw.Draw(tile)
        draw.ellipse((79,250,106,277),outline=WHITE,width=2)
        draw.polygon(((89,255),(89,272),(100,264)),fill=WHITE)
        return tile

    def phone_view(self,picture,row,frame):
        if frame<41:
            x,y=695,520
            picture.paste(self.archive.panel(row['shake'],0,(300,147)),(x,y))
            d=ImageDraw.Draw(picture)
            d.rectangle((x,y,x+299,y+146),outline=GOLD,width=3)
            text(d,'LENS FIXED',(x+150,y+186),29,GOLD)
        if not row['screen_visible']:
            return
        if frame<self.start:
            shake=row['shake']
            correction=.83
        else:
            repeat=frame-self.stop
            shake=math.sin(repeat*.144+.1)
            used=self.plan['events']['compare']
            correction=0 if frame<used+34 else .83
        on_screen(picture,self.display(shake,correction),row['screen'])
        if frame>=self.stop+18:
            y=1306
            for x, amount, label, tint in ((78,0,'LENS FIXED',GOLD),(552,.83,'LENS SHIFTS',CYAN)):
                picture.paste(self.archive.panel(shake,amount,(445,221)),(x,y))
                d=ImageDraw.Draw(picture)
                d.rectangle((x,y,x+444,y+220),outline=tint,width=4)
                text(d,label,(x+222,y+264),34,tint)

    def gauge(self, draw, frame):
        if frame>=self.start:
            return
        progress=phase(frame,.25*self.start,.97*self.start)
        x,y=153,535
        draw.ellipse((x-49,y-49,x+49,y+49),fill='#dde8ef',outline=DARK,width=5)
        for i in range(9):
            a=math.radians(-20+i*27)
            draw.line(((x+35*math.cos(a),y-35*math.sin(a)),(x+42*math.cos(a),y-42*math.sin(a))),
                      fill=DARK,width=3)
        a=math.radians(12+8*progress)
        draw.line((x,y,x+35*math.cos(a),y-35*math.sin(a)),fill='#bf432d',width=6)
        draw.ellipse((x-4,y-4,x+4,y+4),fill=DARK)
        text(draw,'AIR PRESSURE',(x+85,y+10),34,CYAN,'ls')

    def render(self,frame,layer=None,cover=False):
        if self.start<=frame<self.stop:
            picture=self.mechanism(frame)
            bridge=min(phase(frame,self.start,self.start+10),1-phase(frame,self.stop-10,self.stop-1))
            if bridge<1:
                incoming=frame<self.start+8
                outer=self.cut_in if incoming else self.cut_out
                if self.key==PHONE:
                    f=self.incoming if incoming else self.outgoing
                    row=self.anchors[str(f)]
                    outer=outer.copy()
                    self.phone_view(outer,row,f)
                    pts=row['screen']
                    x,y=(sum(p[i] for p in pts)/4 for i in (0,1))
                    radius=55+2350*bridge
                    mask=Image.new('L',SIZE)
                    ImageDraw.Draw(mask).ellipse((x-radius,y-radius,x+radius,y+radius),fill=255)
                    outer.paste(picture,(0,0),mask)
                    picture=outer
                else:
                    picture=Image.blend(outer,picture,bridge)
        else:
            picture,row=self.exterior(frame)
            if self.key==PHONE:
                self.phone_view(picture,row,frame)
        d=ImageDraw.Draw(picture)
        d.line((73,132,123,132),fill=CYAN,width=5)
        text(d,'THE MOTION LABS',(147,145),29,WHITE,'ls')
        if cover or frame<57:
            for i,line in enumerate(self.plan['cover'].splitlines()):
                text(d,line,(73,246+i*64),61 if cover else 49,GOLD if i==0 else WHITE,'ls')
        if cover:
            return picture
        if self.key==BRAKE:
            self.gauge(d,frame)
        at=bisect_right(self.page_starts,frame)-1
        if at>=0:
            start,end,words=self.pages[at]
            limit=self.page_starts[at+1] if at<len(self.pages)-1 else end+3
            if start<=frame<min(limit,end+3):
                text(d,words,(540,1630),61)
        return picture

    def samples(self):
        beats=self.plan['beats']
        targets={0,self.start-1,self.start,self.stop-1,self.stop,self.plan['count']-1,
                 *self.plan['events'].values()}
        targets.update(b['frame']+round((b['stop']-b['frame']-1)*.42) for b in beats)
        return sorted(targets)


def proof(edit,video):
    contact_sheet(edit,edit.samples(),edit.frames/'edit-review.jpg')
    if video:
        timeline=[f for f in range(0,edit.plan['count'],3) for _ in range(3)]
        make_movie(edit,timeline,(432,768),edit.frames/'muted-review.mp4',software=True)


def finish(edit):
    count=edit.plan['count']
    expected=set(range(edit.start))|set(range(edit.stop,count))
    if set(edit.available)!=expected:
        raise RuntimeError('New picture must cover exactly the exterior ranges.')
    if edit.key==SPACE:
        for f in (0,count-1):
            row=edit.anchors[str(f)]
            if row['wide']<.95 or not all(20 < p[0] < 1060 and 195 < p[1] < 1560 for p in row['points'].values()):
                raise RuntimeError('Wide station frame lost one of its key landmarks.')
    elif edit.key==PHONE:
        if not all(edit.anchors[str(f)]['screen_visible'] for f in (edit.start-1,count-1)):
            raise RuntimeError('The result is missing from the screen in the technician’s hands.')
    elif edit.anchors[str(count-1)]['stop']!=1:
        raise RuntimeError('The full truck never comes to rest.')
    draft=edit.work/'encoding.mp4'
    make_movie(edit,list(range(count)),SIZE,draft,soundtrack(edit),software=True)
    verify(draft,SIZE,FPS,count)
    sync=check_voice_sync(draft,edit)
    integrated,peak=levels(measure(draft))
    report(integrated,peak)
    encoded_review(draft,edit.samples(),edit.work/'encoded-review.jpg',count)
    cover={SPACE:15,PHONE:69,BRAKE:34}[edit.key]
    edit.render(min(cover,edit.start-1),cover=True).save(edit.work/'cover.png')
    guard=json.loads((edit.work/'frames-whole-cli/gpu-safety.json').read_text(encoding='utf-8'))
    qa={'full_decode':'pass','frames':count,'new_frames':len(expected),'reused_closeup_frames':count-len(expected),
        'archive_alignment':edit.cues,'duration':count/FPS,'sync':sync,'lufs':integrated,'dbtp':peak,'gpu_guard':guard}
    (edit.work/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    draft.replace(edit.work/f'{edit.plan["slug"]}.mp4')


def deliver(key):
    work=revision_work(key)
    qa=json.loads((work/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode']!='pass':
        raise RuntimeError('Export verification must pass before delivery.')
    ep=EPISODES[key]
    slug=ep['slug']+'-whole-scene'
    root=Path('C:/clipping/The motion lab')
    items = ((work/f'{slug}.mp4',root/f'{slug}.mp4','Revised MP4'),
             (work/'captions.srt',root/'captions'/f'{slug}.srt','English captions'),
             (work/'cover.png',root/'thumbnails'/f'{slug}.png','Cover'))
    for src,dst,_ in items:
        if dst.exists() and file_hash(src)!=file_hash(dst):
            raise RuntimeError(f'A different revision already exists at {dst}.')
    for src,dst,_ in items:
        if not dst.exists():
            temp=dst.with_suffix(dst.suffix+'.pending')
            shutil.copyfile(src,temp)
            if file_hash(src)!=file_hash(temp):
                raise RuntimeError(f'Failed to copy {src.name}.')
            temp.replace(dst)
    registry=root/'YouTube Publishing.md'
    header=f'## {ep["title"]} — Whole-scene revision'
    if header not in registry.read_text(encoding='utf-8-sig').splitlines():
        links=' · '.join(f'[{label}](<{dst.as_posix()}>)' for _,dst,label in items)
        with registry.open('a',encoding='utf-8') as output:
            output.write(f'\n\n{header}\n\n{ep["description"]}\n\n{ep["tags"]} #Engineering #HowItWorks #MotionLAB\n\n'
                         f'- {links}\n- {qa["duration"]:.2f}s. The close-up reuses the original Blender plates.\n'
                         f'- Audio measures {qa["lufs"]:.1f} LUFS and {qa["dbtp"]:.1f} dBTP. Full decode passed.\n')
    print(items[0][1],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=EPISODES)
    parser.add_argument('stage',choices=('stills','proof','frames','deliver'))
    args=parser.parse_args()
    if args.stage=='deliver':
        deliver(args.episode)
    elif args.stage=='frames':
        finish(WholeSceneEdit(args.episode,'frames-whole'))
    else:
        proof(WholeSceneEdit(args.episode,'proof-whole'),args.stage=='proof')
