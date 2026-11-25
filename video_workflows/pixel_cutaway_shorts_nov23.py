"""Render the three approved Motion Labs Pixel Cutaway Shorts."""

import argparse
import json
import math
from pathlib import Path
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageColor, ImageDraw

from layout import SafeArea
from master_audio import master
from narration import read_words
from pixel_cutaway_beats import Camera, SIZE, STAGE, SpeedRamp, ease, outlined_caption, pan_zoom
from render import encode, verify, write_review_sheet
from sound import RATE, TAU, add

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "shorts_v2"))
from blueprint_audio import BlueprintCaptions, reconcile, srt_time
from short_audio import cue_sound, default_voice_assets, narrate, write_wav
from narration import transcribe

MANIFEST = ROOT / "stories/pixel-cutaway-shorts-nov23.json"
WORK = ROOT.parent / "renders/previews/pixel-cutaway/shorts-nov23"
FPS = 30
WHITE = "#fff7e6"
INK = "#14232c"
STAGE_SAFE = SafeArea(16, 61, 297, 492)
BRAND_SAFE = SafeArea(14, 24, 298, 60)
WIDE = Camera(156, 277)
SLOW = .1
IMPACT_STEPS = (2.85,3.18,3.53,25.0,25.56,26.06,26.49,26.87)

STYLES = {
    "seatbelt": ("#253940", "#303f44", "#c9d0ba", "#e8b463", "#8ee0cf"),
    "microwave": ("#483934", "#735344", "#efd7af", "#edb775", "#98e5bc"),
    "impact": ("#324437", "#4b5440", "#e4cb98", "#f2b859", "#a0ded3"),
}
# Each row is start, end, world camera pose, and the focus drawn on that shot.
SHOTS = {
    "seatbelt": ((5.80,10.05,Camera(149,303,2.52),"reel"),
                 (11.16,15.95,Camera(150,305,2.42),"flywheel"),
                 (16.92,22.84,Camera(168,307,2.18),"lock")),
    "microwave": ((5.70,10.23,Camera(141,263,2.28),"mesh"),
                  (11.21,15.26,Camera(152,263,2.23),"light"),
                  (16.52,22.40,Camera(152,263,2.23),"wave")),
    "impact": ((6.03,10.41,Camera(173,254,2.47),"hammer"),
               (11.56,16.51,Camera(143,251,2.48),"spring"),
               (17.68,24.13,Camera(188,254,2.37),"strike")),
}
FIELDS = {
    "reel":"REEL", "flywheel":"FLYWHEEL", "lock":"LOCK BAR",
    "mesh":"PERFORATED METAL", "light":"VISIBLE LIGHT", "wave":"COOKING MICROWAVES",
    "hammer":"ROTATING HAMMER", "spring":"SPRING + RAMP", "strike":"HAMMER + ANVIL",
}


def clamp(u):
    return min(1,max(0,u))


def progress(t,a,b):
    return ease((t-a)/(b-a))


def box(center,r):
    x,y=center
    return (x-r,y-r,x+r,y+r)


def dot(draw,xy,r,fill,outline=None,width=1):
    draw.ellipse(box(xy,r),fill=fill,outline=outline,width=width)


def point(center,r,a):
    return (center[0]+r*math.cos(a),center[1]+r*math.sin(a))


def rr(draw,b,fill,edge=None,r=6,w=2):
    draw.rounded_rectangle(b,r,fill=fill,outline=edge,width=w)


def line(draw,points,fill,width=2):
    draw.line(points,fill=fill,width=width,joint="curve")


def arrow(draw,from_xy,to,color,width=3):
    line(draw,(from_xy,to),color,width)
    a=math.atan2(to[1]-from_xy[1],to[0]-from_xy[0])
    draw.polygon((to,point(to,7,a+2.6),point(to,7,a-2.6)),fill=color)


def text(draw,xy,value,pixels,fill=WHITE,anchor="mt",face="segoeuib.ttf",space=STAGE_SAFE):
    space.text(draw,xy,value,pixels,fill,anchor,face)


def tag(draw,x,y,label,fill=WHITE,ink=INK,w=124):
    rr(draw,(x-w//2,y,x+w//2,y+19),fill,None,6)
    text(draw,(x,y+4),label,10,ink,face="consolab.ttf")


def teeth(draw,xy,outer,angle,fill,inner="#55666b",count=14):
    shape=[point(xy,outer if i%4 in (1,2) else outer-4,angle+i*TAU/(count*4))
           for i in range(count*4)]
    draw.polygon(shape,fill=fill,outline=INK,width=2)
    dot(draw,xy,outer-8,inner,fill,2)
    for i in range(4):
        p=point(xy,outer-14,angle+i*math.pi/2)
        dot(draw,p,2,"#e7e5cc")
    dot(draw,xy,max(3,int(outer*.21)),fill,INK,2)


def gradient(top,bottom):
    a,b=ImageColor.getrgb(top),ImageColor.getrgb(bottom)
    p=Image.new("RGB",SIZE)
    draw=ImageDraw.Draw(p)
    for y in range(SIZE[1]):
        u=y/(SIZE[1]-1)
        draw.line((0,y,360,y),fill=tuple(round(v+(w-v)*u) for v,w in zip(a,b)))
    return p


def backdrop(kind):
    a,b,wall,amber,mint=STYLES[kind]
    p=gradient(a,b)
    d=ImageDraw.Draw(p)
    rr(d,(14,125,298,422),wall,"#18282b",14,2)
    if kind=="seatbelt":
        rr(d,(27,141,284,288),"#afc9bd","#526d73",15,3)
        d.polygon(((31,274),(103,199),(136,227),(174,188),(233,235),(279,209),(282,276)),fill="#789e95")
        d.ellipse((216,151,253,188),fill="#ffe0a0")
        line(d,((31,275),(282,275)),"#526a6a",5)
        rr(d,(41,294,277,399),"#70817a","#334848",15,3)
        for x in range(48,271,14):
            line(d,((x,374),(x+7,369)),"#86958a",1)
    elif kind=="microwave":
        for y in range(146,411,24):
            line(d,((17,y),(294,y)),"#cab089",1)
            for x in range(23+(y//24%2)*23,294,46):
                line(d,((x,y),(x,y+24)),"#cab089",1)
        d.rectangle((15,332,297,420),fill="#c88061")
        line(d,((17,333),(294,333)),"#8d5e4f",4)
        for x,y in ((35,181),(260,160),(246,385),(75,401),(60,168)):
            dot(d,(x,y),2,"#f1d6a3")
    else:
        rr(d,(26,143,283,301),"#cab989","#a89968",12,2)
        for y in range(157,296,15):
            for x in range(35,276,16):
                dot(d,(x,y),1,"#9e895f")
        d.rectangle((16,323,296,416),fill="#a88058")
        for y in range(334,415,12):
            line(d,((18,y),(296,y+2)),"#b98b5f",1)
        d.polygon(((35,366),(260,366),(288,384),(54,401)),fill="#987456")
    for i in range(6):
        line(d,((16,503+i*23),(297,481+i*23)),"#687466" if kind=="impact" else "#756e60",1)
    d.rectangle((15,120,51,122),fill=amber)
    d.rectangle((263,430,297,432),fill=mint)
    return p


def belt_ext(d,t,pull,cut):
    frame="#507171" if cut else "#687b7b"
    edge="#3d595b"
    rr(d,(106,144,169,378),frame,edge,12,3)
    line(d,((118,153),(118,367)),"#a4bfb5",2)
    rr(d,(126,175,166,201),"#bac5ba",INK,5)
    if cut:
        rr(d,(105,263,210,349),"#729592","#b9dfcf",9,2)
        rr(d,(115,270,205,344),"#a4beb1","#638885",6,2)
    p0=(151,191)
    end=(205+38*pull,310+31*pull)
    line(d,(p0,end),"#24373b",15)
    line(d,(p0,end),"#585d55",9)
    dx,dy=end[0]-p0[0],end[1]-p0[1]
    for i in range(8):
        u=(i/8+.22*pull)%1
        p=(p0[0]+dx*u,p0[1]+dy*u)
        line(d,((p[0]-3,p[1]+1),(p[0]+3,p[1]-1)),"#918d76",1)
    rr(d,(end[0]-8,end[1]-7,end[0]+10,end[1]+10),"#aab7ae",INK,4,2)
    rr(d,(250,346,273,385),"#573d34",INK,5,2)
    rr(d,(254,350,269,358),"#d97050",None,3)


def belt_part(d,part,t,elapsed,catch,context=False):
    xy=(148,304)
    phase=elapsed*TAU*.93
    if part=="reel" or (part=="lock" and not context):
        teeth(d,xy,32,phase,"#a7b6af","#506d72",14)
        d.ellipse(box(xy,21),outline="#e7d29e",width=3)
        point_pos=point(xy,19,phase)
        dot(d,point_pos,4,"#ffe0a0",INK)
    if part=="flywheel":
        radius=15 if context else 31
        dot(d,xy,radius,"#657a76","#c4d4c2",2)
        d.ellipse(box(xy,radius-3),outline="#a0b2a9",width=2)
        lag=.76*progress(t,12.05,13.35)
        for p,color,stroke in ((phase,"#fbdf8e",4),(phase-lag,"#8ae6c9",5)):
            pt=point(xy,radius-5,p)
            line(d,(xy,pt),color,2)
            dot(d,pt,stroke,color,INK)
        dot(d,xy,5,"#687a76",INK)
    if part=="lock":
        pivot=(203,322)
        amount=progress(t,catch-.75,catch)
        to=(189-13*amount,293+8*amount)
        line(d,(pivot,to),INK,13)
        line(d,(pivot,to),"#e9ac64",8)
        dot(d,pivot,6,"#d7d2ae",INK,2)
        if catch<=t<=catch+.46:
            dot(d,to,8,None,"#fff2bc",2)


def plate_food(d,t):
    d.ellipse((71,285,204,317),fill="#aac5ad",outline="#5d7467",width=2)
    d.ellipse((82,287,193,308),fill="#dbe4c3")
    for i in range(5):
        a=t*2.35+i*TAU/5
        x=138+33*math.cos(a)
        y=295+6*math.sin(a)
        rr(d,(x-9,y-6,x+8,y+4),("#b96b43","#e6a83f","#7da460")[i%3],INK,4,1)


def oven_ext(d,t,cut):
    gray="#a9c9b5" if cut else "#d8d8bf"
    rr(d,(35,192,278,341),gray,INK,11,4)
    rr(d,(44,204,232,330),"#5b8076" if cut else "#303b38",INK,9,3)
    rr(d,(54,214,221,318),"#8fbaa6" if cut else "#697966","#b2c5a5",6,2)
    if not cut:
        plate_food(d,t)
        for y in range(219,317,6):
            for x in range(57+(y//6%2)*3,222,7):
                dot(d,(x,y),1,"#384f44")
    rr(d,(240,207,267,252),"#29463f",INK,4)
    rr(d,(244,212,263,225),"#acc894",None,2)
    dot(d,(254,266),9,"#9aa997",INK,2)
    rr(d,(240,282,267,305),"#adbdab","#647363",4,2)
    line(d,((224,230),(224,303)),"#e0dec2",6)
    line(d,((52,342),(61,349)),"#514840",4)
    line(d,((256,342),(265,349)),"#514840",4)


def mesh_part(d,small=False):
    x0,y0,x1,y1=(112,240,196,290)
    rr(d,(x0,y0,x1,y1),"#355b55",INK,5,2)
    for y in range(y0+5,y1-2,8):
        for x in range(x0+5,x1-2,8):
            rr(d,(x,y,x+4,y+4),"#c3dacc",None,1)
    if not small:
        line(d,((x0+2,y0+3),(x1-3,y0+3)),"#8caea1",1)


def wave_shape(d,x0,x1,y,lam,amp,phase,color,width=2):
    pixels=[(x,y+amp*math.sin((x/lam-phase)*TAU)) for x in range(x0,x1+1)]
    line(d,pixels,color,width)


def oven_wave(d,part,t,elapsed,reflection):
    d.rounded_rectangle((96,232,209,301),5,fill="#395744",outline="#b9d9ae",width=1)
    # Edge-on sketch of the same sheet. Distances and frequencies are schematic.
    y=268
    for y0,y1 in ((238,260),(276,295)):
        rr(d,(152,y0,158,y1),"#d1d1aa",INK,2,1)
    line(d,((154,239),(154,258)),"#e7e0b7",1)
    line(d,((154,277),(154,294)),"#e7e0b7",1)
    if part=="light":
        wave_shape(d,102,201,y,8,3,elapsed*1.8,"#f3d46e",2)
        arrow(d,(180,283),(200,283),"#ebde92",1)
    else:
        wave_shape(d,102,151,y-7,42,9,elapsed*1.2,"#f0a466",2)
        appear=progress(t,reflection-.16,reflection+.24)
        if appear>.2:
            wave_shape(d,102,149,y+10,42,8,-elapsed*1.2,"#a8dcc6",2)
            arrow(d,(137,289),(111,289),"#a8dcc6",1)
    dot(d,(155,267),3,None,"#e3ddad",1)


def driver_ext(d,t,steps,cut):
    cast="#91a99b" if cut else "#d9a148"
    d.polygon(((42,225),(61,211),(178,211),(203,224),(212,257),(194,277),
               (126,279),(112,287),(111,363),(68,367),(59,282),(43,265)),fill=cast,outline=INK,width=3)
    rr(d,(69,268,116,351),"#79978c" if cut else "#3c4540",INK,9,3)
    for y in range(280,347,9):
        line(d,((82,y),(104,y+1)),"#a5a484" if cut else "#687064",2)
    rr(d,(65,351,122,373),"#637870" if cut else "#c1883e",INK,5,3)
    rr(d,(197,229,234,271),"#a4bbae" if cut else "#59645b",INK,6,3)
    rr(d,(229,238,247,260),"#a2ada0",INK,5,2)
    line(d,((57,218),(168,219)),"#edd694" if not cut else "#b3d3bf",3)
    for x in (51,58,65,72):
        line(d,((x,231),(x,247)),"#4b6057",2)
    if not cut:
        rr(d,(82,232,151,250),"#ad742e",None,5)
    d.rectangle((276,209,297,370),fill="#b77e49",outline="#794b2a",width=2)
    for x in (282,288,293):
        line(d,((x,216),(x-2,360)),"#d4a166",1)
    bit_end=269+min(12,steps)
    line(d,((241,248),(bit_end,248)),INK,8)
    line(d,((243,248),(bit_end,248)),"#bbc4b0",5)
    x=bit_end-17
    for i in range(5):
        dx=(i*4+t*19) % 19
        line(d,((x+dx,243),(x+dx+3,253)),"#6f7972",2)
    dot(d,(bit_end-1,248),4,"#a6afa4",INK)


def spring(d,a,b,y,c):
    pts=[(a,y)]+[(a+(b-a)*i/16,y+(6 if (i%2) else -6)) for i in range(1,16)]+[(b,y)]
    line(d,pts,INK,5)
    line(d,pts,c,2)


def driver_part(d,part,t,elapsed,hit,ramp):
    rate=elapsed*TAU*1.43
    if part=="hammer":
        rr(d,(143,232,185,270),"#dcaa55",INK,7,2)
        d.ellipse((170,233,200,269),fill="#e4ba6e",outline=INK,width=2)
        dot(d,(185,251),10,"#697d70",INK,2)
        for a in (rate,rate+math.pi):
            pos=(185+13*math.cos(a),251+15*math.sin(a))
            rr(d,(pos[0]-4,pos[1]-4,pos[0]+4,pos[1]+4),"#f6e0a6",INK,2,1)
    elif part=="spring":
        compress=14*progress(elapsed,ramp.elapsed(12.30),ramp.elapsed(14.60))
        line(d,((108,251),(181,251)),"#52685c",4)
        spring(d,111,165-compress,251,"#dcb96e")
        rr(d,(161-compress,236,188-compress,266),"#ce9849",INK,5,2)
        arrow(d,(181,227),(150,227),"#8a5b31",2)
        line(d,((113,263),(133,250),(155,245)),"#6e917a",3)
    elif part=="strike":
        u=progress(elapsed,ramp.elapsed(hit-2.16),ramp.elapsed(hit))
        hx=155+20*u
        hx-=6*progress(elapsed,ramp.elapsed(hit+.32),ramp.elapsed(hit+.97))
        rr(d,(hx-23,235,hx+4,268),"#d8a44c",INK,5,2)
        d.ellipse((hx-9,235,hx+17,268),fill="#e2b264",outline=INK,width=2)
        rr(d,(hx+10,247,hx+20,255),"#f5d88a",INK,2,1)
        d.ellipse((195,229,225,270),fill="#7da89a",outline=INK,width=2)
        rr(d,(190,245,204,256),"#acd5bb",INK,2,1)
        stepped=.68*progress(elapsed,ramp.elapsed(hit+.32),ramp.elapsed(hit+.97))
        dot(d,(210+10*math.cos(1.8+stepped),250+13*math.sin(1.8+stepped)),
            2,"#fff0a2",INK)
        line(d,((218,249),(235,249)),"#a2ae9e",5)
        if hit<=t<=hit+.42:
            dot(d,(195,251),8,None,"#fff0a2",2)
            for i in range(4):
                a=i*TAU/4+.37
                line(d,(point((195,251),10,a),point((195,251),16,a)),"#ffe09a",2)


class Short:
    def __init__(self,story,captions=None):
        self.story=story
        self.kind=story["id"]
        self.captions=captions
        self.plate=backdrop(self.kind)
        self.shots=SHOTS[self.kind]
        self.catch=self.word_time("catches the ratchet",19.4) if self.kind=="seatbelt" else None
        self.hit=self.word_time("strikes the anvil",19.77) if self.kind=="impact" else None
        self.yank=self.word_time("yank it",2.87) if self.kind=="seatbelt" else None
        self.reflect=self.word_time("reflects most",20.17) if self.kind=="microwave" else None
        keys=[(0,1)]
        for start,end,_,_ in self.shots:
            keys.extend(((start,1),(start+.56,SLOW),(end-.56,SLOW),(end,1)))
        keys.append((story["duration"],1))
        moment=self.catch if self.kind=="seatbelt" else self.hit if self.kind=="impact" else None
        if moment is not None:
            keys.extend(((moment-.18,SLOW),(moment,0),(moment+.32,0),(moment+.48,SLOW)))
        self.ramp=SpeedRamp(sorted(keys))

    def word_time(self,phrase,fallback):
        if not self.captions:
            return fallback
        return self.captions.word_frame(phrase,"visual contact")/FPS

    def shot(self,t):
        for start,end,pose,name in self.shots:
            if start<=t<end:
                zoom=min(progress(t,start,start+.56),progress(t,end,end-.56))
                visibility=min(progress(t,start+.12,start+.60),progress(t,end-.05,end-.58))
                return pan_zoom(WIDE,pose,zoom),name,visibility
        return WIDE,None,0

    def exterior(self,layer,t,cut,alternate):
        d=ImageDraw.Draw(layer)
        if self.kind=="seatbelt":
            yank=self.yank
            pull=.30+.53*progress(t,0,1.65)-.50*progress(t,1.8,yank-.11)+.56*progress(t,yank,yank+.31)
            if t>23:
                pull=.23+.37*progress(t,23,24.4)-.33*progress(t,24.5,25.08)+.53*progress(t,25.1,25.44)
            belt_ext(d,t,pull,cut)
        elif self.kind=="microwave":
            oven_ext(d,t,cut)
        else:
            if t >= 24.13:
                steps=2.15*sum(t>=at for at in IMPACT_STEPS if at>=25)
            else:
                steps=4*progress(t,0,2)+2*sum(t>=at for at in IMPACT_STEPS if at<25)
            driver_ext(d,t,steps,cut)
            if not cut and any(0<=t-at<.086 for at in IMPACT_STEPS):
                d.arc(box((269,248),14),57,303,fill="#fff2a6",width=2)

    def internal(self,d,part,t,elapsed,small=False):
        if self.kind=="seatbelt":
            belt_part(d,part,t,elapsed,self.catch,small)
        elif self.kind=="microwave":
            if part=="mesh" or small:
                mesh_part(d,small)
            else:
                oven_wave(d,part,t,elapsed,self.reflect)
        else:
            driver_part(d,part,t,elapsed,self.hit,self.ramp)

    def frame(self,i,alternate=False):
        t=i/FPS
        pose,part,visibility=self.shot(t)
        if alternate and t<3.9:
            pose=Camera(168,267,1.22)
        slow=float(self.ramp.rate(t))
        elapsed=float(self.ramp.elapsed(t))
        # Hold the reel in the lock shot through the pullback so its marker never creeps.
        if self.kind=="seatbelt" and t>=self.catch:
            elapsed=float(self.ramp.elapsed(self.catch))
        frame=self.plate.copy()
        outer=Image.new("RGBA",SIZE)
        self.exterior(outer,t,False,alternate)
        cut=Image.new("RGBA",SIZE)
        self.exterior(cut,t,True,alternate)
        reveal=progress(t,3.65,5.03)
        normal=progress(t,self.shots[-1][1],self.shots[-1][1]+1.08)
        base=Image.blend(outer,cut,reveal*(1-normal))
        if reveal>0 and normal<1:
            context=cut.copy()
            inside=ImageDraw.Draw(context)
            for _,end,_,name in self.shots:
                if t>=end-.42:
                    self.internal(inside,name,t,elapsed,True)
            base=Image.blend(outer,context,reveal*(1-normal))
            if part and visibility:
                focused=cut.copy()
                # Dim the shell through the macro while its silhouette still anchors the part.
                alpha=focused.getchannel("A").point(lambda v: round(v*.29))
                focused.putalpha(alpha)
                subject=Image.new("RGBA",SIZE)
                self.internal(ImageDraw.Draw(subject),part,t,elapsed)
                focused.alpha_composite(subject)
                base=Image.blend(base,focused,visibility)
        region=pose.crop(base).crop(STAGE)
        frame.paste(region,STAGE[:2],region)
        d=ImageDraw.Draw(frame)
        if t<3.7:
            if self.kind=="seatbelt":
                tag(d,156,378,"SLOW PULL" if t<self.yank else "QUICK YANK", "#e6e3c7")
            elif self.kind=="microwave":
                tag(d,156,363,"WATCH THE PLATE","#e9d8a8")
            else:
                tag(d,156,388,"FREE SPIN" if t<2.65 else "RESISTANCE","#edd191")
        elif t<self.shots[0][0]:
            tag(d,156,139,"WHOLE OBJECT / X-RAY","#d0e2c4",w=156)
        elif part and visibility>.72:
            tag(d,156,141,FIELDS[part],"#e6e3c7",w=156)
            if part in ("light","wave"):
                tag(d,156,383,"ILLUSTRATION / NOT TO SCALE","#d9dbb8",w=179)
            if part=="flywheel" and t>=12.55:
                tag(d,156,382,"REEL LEADS · FLYWHEEL LAGS","#d8e4c7",w=175)
        else:
            if t<self.shots[-1][1]:
                tag(d,156,141,"EXPLORED PARTS IN PLACE","#d3e5c9",w=161)
            else:
                label={"seatbelt":"LOCKED ON THE YANK","microwave":"LIGHT IN YOUR LINE OF SIGHT","impact":"EACH HIT TURNS THE SCREW"}[self.kind]
                tag(d,156,388,label,"#eddda8",w=179)
        if slow<.999 and part:
            label="HOLD" if slow==0 else "1/10 SPEED" if abs(slow-SLOW)<.001 else "RAMPING SPEED"
            tag(d,244,402,label,"#e5d4a4",w=94)
        chapter=0 if t<self.shots[0][0] else sum(t>=s[0] for s in self.shots)
        if t>=self.shots[-1][1]:
            chapter=4
        sub,heading=self.story["chapters"][chapter]
        accent=STYLES[self.kind][3]
        text(d,(156,39),"THE MOTION LABS",11,"#dddebc",space=BRAND_SAFE,face="consolab.ttf")
        text(d,(156,70),sub,11,STYLES[self.kind][4],face="consolab.ttf")
        text(d,(156,91),heading,23)
        line(d,((36,115),(275,115)),accent,2)
        if self.captions:
            words,active=self.captions.caption(i)
            outlined_caption(d,words,active,accent=accent)
        return frame


def prepare(episode, folder):
    voice = folder / "voice.wav"
    narrate(episode, voice, default_voice_assets())
    heard = transcribe(voice, FPS, "small.en")
    expected = " ".join(row["voice"] for row in episode["beats"]).split()
    aligned, changes = reconcile(expected, heard)
    if [word.text for word in aligned] != expected or len(heard) < len(expected)*.91:
        raise ValueError(f"Review Whisper alignment for {episode['id']}: {changes}")
    serial = [{"word": w.text, "start": w.start/FPS, "end": w.end/FPS} for w in aligned]
    (folder/"words.json").write_text(json.dumps(serial, indent=2), encoding="utf-8")


def gate(t, start, end, fade=.11):
    return np.clip((t-start)/fade,0,1)*np.clip((end-t)/fade,0,1)


def mix_audio(picture, caps, folder):
    duration = picture.story["duration"]
    count = round(duration*RATE)
    clock = np.arange(count,dtype=np.float32)/RATE
    with wave.open(str(folder/"voice.wav"),"rb") as stream:
        source = stream.getframerate()
        voice = np.frombuffer(stream.readframes(stream.getnframes()),dtype="<i2").astype(np.float32)/32768
    voice = np.interp(clock,np.arange(len(voice))/source,voice).astype(np.float32)*.53
    duck = np.ones(count,dtype=np.float32)
    for word in caps.words:
        start=max(0,round((word.start/FPS-.055)*RATE))
        end=min(count,round((word.end/FPS+.09)*RATE))
        gain=gate(clock[start:end],start/RATE,end/RATE,.055)
        duck[start:end]=np.minimum(duck[start:end],1-.62*gain)
    music=np.zeros(count,dtype=np.float32)
    notes={"seatbelt":(98,130.81,146.83,164.81,110,130.81,146.83,196),
           "microwave":(110,146.83,164.81,196,130.81,146.83,164.81,220),
           "impact":(82.41,110,123.47,164.81,98,110,146.83,164.81)}[picture.kind]
    n=np.arange(round(.22*RATE))/RATE
    envelope=np.minimum(n*150,1)*np.exp(-19*n)
    for i,at in enumerate(np.arange(0,duration,.249)):
        start=round(at*RATE)
        length=min(count-start,len(n))
        phase=TAU*notes[i%len(notes)]*n[:length]
        music[start:start+length]+=.030*(np.sin(phase)+.20*np.sin(3*phase))*envelope[:length]
    music*=duck

    running=np.zeros(count,dtype=np.float32)
    if picture.kind=="impact":
        t=clock.astype(float)
        rate=picture.ramp.rate(t)
        phase=TAU*169*picture.ramp.elapsed(t)
        source=.016*np.sin(phase)+.027*np.sin(3*phase)+.010*np.sin(8*phase)
        profile=gate(t,0,2.76)+gate(t,6.81,9.71)+gate(t,24.13,28.86)
        running=source*profile*np.sqrt(rate)*(.65+.35*duck)
    elif picture.kind=="microwave":
        t=clock.astype(float)
        phase=TAU*55*picture.ramp.elapsed(t)
        source=.012*np.sin(2*phase)+.009*np.sin(4*phase)
        running=source*(gate(t,.11,3.50)+gate(t,23.0,25.2))*(.6+.4*duck)

    score=np.column_stack((voice+music+running,voice+.93*music+.91*running))
    rng=np.random.default_rng(87)
    if picture.kind=="seatbelt":
        cues=((.37,"fall",141,.070,1),(picture.yank+.31,"metal",760,.15,1),(5,"rise",440,.043,1),
              (12.2,"metal",530,.064,.1),(picture.catch,"catch",334,.16,.1),
              (23.65,"fall",165,.061,1),(25.41,"metal",690,.165,1))
    elif picture.kind=="microwave":
        cues=((.16,"metal",570,.047,1),(4.37,"rise",390,.055,1),(6.35,"metal",520,.042,1),
              (12.1,"bell",880,.061,1),(picture.reflect,"catch",390,.067,.2),(24.7,"bell",850,.116,1))
    else:
        base=tuple((at,"crunch",227,.127,1) for at in IMPACT_STEPS)
        cues=base+((5.03,"rise",390,.050,1),(11.96,"metal",440,.057,.1),
                   (picture.hit,"crunch",275,.173,.1),(23.99,"rise",270,.056,1))
    for j,(at,kind,pitch,gain,rate) in enumerate(cues):
        signal=cue_sound(kind,pitch,rng)
        if rate < 1:
            signal=signal[:round(.092*RATE)]
            signal*=np.minimum(1,np.arange(len(signal)-1,-1,-1)/(RATE*.018))
            signal=np.interp(np.arange(0,len(signal),rate),np.arange(len(signal)),signal)
        add(score,at,signal*gain,.16*(-1)**j)
    fade=round(RATE*.08)
    score[-fade:]*=np.linspace(1,0,fade)[:,None]
    path=folder/"mix.wav"
    write_wav(path,score,RATE)
    return path


def review(picture, folder):
    marks=[0,1,2,4.75]
    for start,end,_,_ in picture.shots:
        marks.extend((start+.84,end-.31))
    if picture.catch is not None:
        marks.append(picture.catch+.10)
    if picture.hit is not None:
        marks.append(picture.hit+.10)
    marks.extend((picture.story["duration"]-3,picture.story["duration"]-.2))
    frames=sorted(set(round(at*FPS) for at in marks))
    for i in frames:
        picture.frame(i).save(folder/f"frame_{i:04d}.png")
    write_review_sheet(folder,frames,FPS,"Shorts")
    alternatives=Image.new("RGB",(720,682),"#263431")
    d=ImageDraw.Draw(alternatives)
    for index,label in enumerate(("A · WHOLE OBJECT","B · TIGHTER OPENING")):
        for k,t in enumerate((0,1,2,3)):
            x,y=180*k,341*index
            d.text((x+6,y+3),f"{label} / {t}s",fill=WHITE)
            alternatives.paste(picture.frame(round(t*FPS),alternate=bool(index)).resize(
                (180,320),Image.Resampling.NEAREST),(x,y+20))
    alternatives.save(folder/"opening-comparison.jpg",quality=92)


def deliver_candidate(episode,picture,caps,folder):
    output=folder/(episode["slug"]+".mp4")
    if output.exists():
        raise FileExistsError(output)
    lines=[f"{i}\n{srt_time(page[0].start)} --> {srt_time(page[-1].end)}\n"
           + " ".join(word.text for word in page) for i,page in enumerate(caps.pages,1)]
    (folder/(episode["slug"]+".srt")).write_text("\n\n".join(lines)+"\n",encoding="utf-8")
    picture.frame(11).resize((1080,1920),Image.Resampling.NEAREST).save(
        folder/(episode["slug"]+"_thumb.jpg"),quality=94)
    audio=mix_audio(picture,caps,folder)
    count=episode["duration"]*FPS
    with tempfile.TemporaryDirectory(dir=folder) as name:
        temp=Path(name)
        mix=master(audio,None,temp,episode["duration"])
        pending=temp/"verified.mp4"
        encode(pending,mix,(picture.frame(i) for i in range(count)),SIZE,(1080,1920),FPS)
        verify(pending,(1080,1920),FPS,count)
        pending.rename(output)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare",action="store_true")
    parser.add_argument("--review",action="store_true")
    parser.add_argument("--master",action="store_true")
    parser.add_argument("--only",choices=tuple(SHOTS))
    args=parser.parse_args()
    for episode in json.loads(MANIFEST.read_text(encoding="utf-8")):
        if args.only and args.only!=episode["id"]:
            continue
        folder=WORK/episode["id"]
        folder.mkdir(parents=True,exist_ok=True)
        print(episode["title"],flush=True)
        if args.prepare:
            prepare(episode,folder)
        word_file=folder/"words.json"
        caps=(BlueprintCaptions(read_words(word_file,FPS),episode["duration"]*FPS)
              if word_file.exists() else None)
        picture=Short(episode,caps)
        if args.review:
            review(picture,folder)
        if args.master:
            if caps is None:
                raise FileNotFoundError(f"Aligned narration required for {episode['id']}")
            deliver_candidate(episode,picture,caps,folder)


if __name__=="__main__":
    main()

