"""Render the approved Motion Labs seat belt episode on a native 640 × 360 grid."""

import argparse
from bisect import bisect_right
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

from layout import fit_text
from master_audio import master
from narration import read_words, transcribe
from pixel_cutaway_beats import SpeedRamp, ease
from render import encode, verify
from sound import RATE, TAU, add
from seat_belt_art import (BELT_GUIDE, BLUE, CENTER, CONTACT, DEEP, GOLD, INK, PAPER, RED,
                           REEL_IN_CAR, SENSOR_IN_CAR, SIZE, STEEL, arrow, bench_plate, cabin,
                           dot, housing, label, label_face, line, pill, polar, road, webbing, wheel)

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "shorts_v2"))
from blueprint_audio import BlueprintCaptions, normalized, reconcile, srt_time
from short_audio import cue_sound, default_voice_assets, narrate, write_wav

WORK = ROOT.parent / "renders/previews/pixel-cutaway/seat-belt-long"
STORY = ROOT / "stories/seat-belt-long-form.json"
FPS = 30
OUTPUT_SIZE = (1920, 1080)
CLOSE = .1
STAGE = (19, 57, 420, 310)
WIDE = (216, 183, 1)

# Camera target, view, accumulated components, and the label for the current proof.
ALL = tuple("reel spring fly trip ring bar ball lever".split())
TUG = ALL[:6]
DETAILS = {
    "reel": ((222,179,1.74), "reel", ("reel",), "THE SPOOL", "Webbing unwinds as the spool turns."),
    "spring": ((119,180,2.46), "spring", ALL[:2], "REWIND SPRING", "Stores energy as you pull the belt out."),
    "flyweight": ((222,179,2.62), "fly", ALL[:3], "WEIGHTED DISC", "Blue shows the inertia disc. Gold shows the spool."),
    "trip": ((239,179,1.56), "trip", ALL[:5], "TRIGGER CATCH", "The lag sends a small tooth into the ring."),
    "ring": ((249,179,1.52), "ring", TUG, "CONTROL RING", "A short turn moves the cam against the bar."),
    "lock": ((255,181,1.53), "lock", TUG, "LOCKING BAR", "The steel bar seats against the ratchet tooth."),
    "full-tug": (WIDE, "all", TUG, "TUG PATH", "Disc lags → catch trips → bar stops the spool."),
    "ball": ((251,241,2.63), "ball", TUG+("ball",), "INERTIA BALL", "The cup slows with the car. The ball shifts forward."),
    "lever": ((258,188,1.47), "lever", ALL, "SENSOR LEVER", "The raised lever trips the second catch."),
    "armed": ((247,187,1.45), "lock", ALL, "ARMED, THEN LOCKED", "A little payout lets the ring finish the lock."),
    "full-brake": (WIDE, "all", ALL, "BRAKING PATH", "Ball shifts → lever rises → bar stops the spool."),
    "load": ((239,182,1.42), "lock", ALL, "THE LOAD PATH", "Webbing → spool → bar → fixed frame."),
    "reset": ((248,183,1.50), "lock", ALL, "RELEASE & RESET", "With the pull released, the bar clears the tooth."),
    "merge": ((248,183,1.50), "lock", ALL, "ONE LOCK", "Both routes engage the same steel bar."),
}
ISOLATE = {"spring": ("spring",), "flyweight": ("fly",), "ball": ("ball",)}

# Motion and sound use these same phase windows. Values are presentation seconds
# relative to a shot. Each window is evaluated on the shot's retimed playhead.
PULLS = {
    "opening": ((.00,2.48,"draw"), (2.58,3.36,"return"), (3.45,3.77,"snap")),
    "pull": ((1.12,5.40,"draw"), (1.12,1.92,"snap")),
    "reel": ((1.28,7.65,"draw"),), "spring": ((1.36,4.23,"draw"),(4.68,7.57,"return")),
    "retract": ((1.12,5.66,"return"),), "flyweight": ((1.4,7.57,"draw"),),
    "fly": ((1.21,5.84,"draw"), (1.21,4.60,"snap")),
    "trip": ((1.26,4.66,"snap"),), "ring": ((1.53,5.32,"snap"),),
    "lock": ((1.40,5.70,"snap"),), "full-tug": ((2.42,2.98,"snap"),),
    "allow": ((1.27,7.59,"draw"),), "armed": ((4.22,6.64,"draw"),),
    "ball": ((1.48,4.09,"roll"),), "ball-match": ((1.42,4.75,"roll"),),
    "lever": ((1.48,3.4,"roll"),),
    "full-brake": ((4.64,5.10,"draw"),), "occupant": ((3.66,4.26,"draw"),),
    "reset": ((2.05,4.65,"return"),(5.44,7.32,"draw")),
    "same-lock": ((1.54,4.76,"snap"), (2.60,4.76,"draw")),
    "merge": ((1.40,4.60,"snap"),(5.48,7.87,"draw")),
    "final": ((.25,4.66,"draw"),(4.65,6.47,"return"),(6.50,9.32,"draw"),(9.40,9.65,"snap")),
}
CLICKS = {"opening": (3.77,), "pull": (1.92,), "lock": (5.70,), "full-tug": (2.98,),
          "armed": (6.64,), "full-brake": (5.10,), "occupant": (4.26,),
          "same-lock": (4.76,), "merge": (4.60,7.87), "final": (9.65,)}


def motion(value, begin, end):
    return ease((value-begin)/(end-begin))


@dataclass(frozen=True)
class Shot:
    start: float
    length: float
    scene: str
    name: str
    ramp: SpeedRamp
    hold: tuple[float,float] | None = None

    def phase(self, t, begin, end):
        return motion(float(self.ramp.elapsed(t)), float(self.ramp.elapsed(begin)), float(self.ramp.elapsed(end)))


def close_ramp(length, hold=None, already_close=False):
    keys = [(0,CLOSE)] if already_close else [(0,1),(.38,1),(1.12,CLOSE)]
    if hold:
        at,stop = hold
        keys.extend(((at-1/FPS,CLOSE),(at,0),(stop,0),(stop+1/FPS,CLOSE)))
    keys.extend(((length-1.03,CLOSE),(length-.27,1),(length,1)))
    assert all(a[0]<b[0] for a,b in zip(keys,keys[1:]))
    return SpeedRamp(keys)


def caption(draw, words, active):
    phrase = " ".join(words)
    if not phrase:
        return
    font, bounds = fit_text(phrase,"segoeuib.ttf",20,"ls",584,29)
    left=round(320-(bounds[0]+bounds[2])/2)
    draw.text((left,339),phrase,font=font,fill=PAPER,anchor="ls",stroke_width=3,stroke_fill=INK)
    if active >= 0:
        prefix = " ".join(words[:active]) + (" " if active else "")
        draw.text((left+font.getlength(prefix),339),words[active],font=font,fill=GOLD,
                  anchor="ls",stroke_width=1,stroke_fill=INK)


def camera_plate(frame, plate, pose):
    x0,y0,x1,y1 = STAGE
    tx,ty,scale=pose
    staged=plate.transform((x1-x0,y1-y0),Image.Transform.AFFINE,
                          (1/scale,0,tx-(216-x0)/scale,0,1/scale,ty-(183-y0)/scale),
                          Image.Resampling.NEAREST,fillcolor=DEEP)
    frame.paste(staged,(x0,y0))
    return lambda point: (216+(point[0]-tx)*scale,183+(point[1]-ty)*scale)


def card(d, title, explanation, *, rows=(), color=GOLD):
    d.rounded_rectangle((435,76,619,286),11,fill="#20383e",outline="#78918b",width=2)
    d.rectangle((449,89,480,91),fill=color)
    label(d,(449,102),title,16,color,width=155,mono=True)
    y = 133
    buf = ""
    for w in explanation.split():
        new=(buf+" "+w).strip()
        if label_face(new,15,600,"lt",False).getlength(new)>151:
            label(d,(449,y),buf,15)
            buf,y=w,y+19
        else:
            buf=new
    label(d,(449,y),buf,15)
    for index,(value,ink) in enumerate(rows):
        dot(d,(453,215+index*20),3,ink)
        label(d,(465,210+index*20),value,11,ink,width=138,mono=True)


def panel(d, bounds, title, status, accent):
    x,y,x1,y1=bounds
    d.rounded_rectangle(bounds,10,fill="#34535a",outline="#8da7a0",width=2)
    label(d,(x+14,y+13),title,14,accent,mono=True)
    pill(d,(x+14,y1-34),status,accent)
    for xi in range(x+15,x1-10,8):
        for yi in range(y+48,y1-49,8):
            if (xi*31+yi*13)%13<5:
                d.point((xi,yi),"#577676")


def trail(d, x, y, value, color):
    d.rounded_rectangle((x,y,x+111,y+7),3,fill="#243d45")
    for j in range(round(10*value)):
        d.rectangle((x+j*11,y,x+j*11+8,y+7),fill=color)


def comparison(shot,t):
    frame=bench_plate().copy()
    d=ImageDraw.Draw(frame)
    for side,x in enumerate((25,327)):
        end=x+288
        cx=x+147
        hot=bool(side)
        color=(GOLD if hot else BLUE)
        if shot.name=="ball-match":
            a=shot.phase(t,1.42,4.75) * (1 if hot else .19)
            panel(d,(x,66,end,300),"HARD BRAKING" if hot else "MILD BRAKING",
                  "LEVER RAISED" if a>.85 else "LEVER CLEAR",color)
            tooth=((cx+28,118),(cx+61,118),(cx+61,135),(cx+48,135),(cx+44,142),(cx+36,142))
            d.polygon(tooth,fill=STEEL,outline=INK,width=2)
            d.polygon(((cx-62,181),(cx-47,196),(cx+45,196),(cx+62,180),(cx+69,186),
                       (cx+51,211),(cx-51,211),(cx-69,187)),fill="#b8956f",outline=INK,width=3)
            b=(cx+47*a,176-14*a)
            dot(d,b,17,STEEL,INK,3)
            dot(d,(b[0]-5,b[1]-5),4,PAPER)
            line(d,((cx-49,152),(cx+34,159-15*a),(cx+44,158-16*a)),INK,11)
            line(d,((cx-49,152),(cx+34,159-15*a),(cx+44,158-16*a)),BLUE,6)
            dot(d,(cx-49,152),5,STEEL,INK)
            arrow(d,(cx+83,193),(cx+106,193),color)
        else:
            fly=shot.name=="fly"
            last=shot.name=="same-lock"
            begin,end,_=PULLS[shot.name][side]
            fraction=shot.phase(t,begin,end)
            locked=hot if not last else True
            theta=(fraction-1)*(1.65 if not fly else 3.65) if locked else fraction*4.65-1.2
            state="LOCKED" if locked and fraction>=1 else ("PULLING" if fraction>0 else "READY")
            if fly:
                state="MARKS SEPARATE" if hot and fraction>.42 else "MARKS TRACK"
            title=("HARD BRAKING" if hot else "SHARP TUG") if last else ("SHARP TUG" if hot else "GENTLE PULL")
            panel(d,(x,66,x+288,300),title,state,color)
            center=(cx-23,172)
            wheel(d,center,51,theta,mark=not fly)
            if fly or last and not hot:
                lag=1.03*fraction if hot or last else .05*fraction
                dot(d,center,32,"#3a686d",BLUE,2)
                line(d,(polar(center,8,theta),polar(center,17,theta)),GOLD,4)
                for ang,ink in ((theta,GOLD),(theta-lag,BLUE)):
                    out=polar(center,27,ang)
                    if ink==BLUE:
                        line(d,(polar(center,18,ang),out),ink,4)
                    dot(d,out,4,ink,INK)
                dot(d,center,6,STEEL,INK)
            if not fly:
                contact=polar(center,51,math.pi/5)
                h=17*(not locked or fraction<1)
                line(d,((cx+72,220),(contact[0],contact[1]+h)),INK,13)
                line(d,((cx+72,220),(contact[0],contact[1]+h)),STEEL,8)
                if locked and fraction>=1:
                    dot(d,contact,8,None,GOLD,2)
                if last and hot:
                    shift=shot.phase(t,1.54,3.0)
                    dot(d,(cx+64+13*shift,163-7*shift),8,STEEL,INK,2)
                    line(d,((cx+54,176),(cx+72,176),(cx+84,167)),GOLD,2)
            shown=fraction*(.37 if locked and not fly and not last else 1)
            trail(d,cx-58,235,shown,color)
            if not fly:
                webbing(d,(cx-44,125),(cx-44-31*shown,114),shown*46,9)
    return frame


class Picture:
    def __init__(self,story,caps):
        self.story=story
        self.caps=caps
        self.count=round(story["duration"]*FPS)
        self.starts=[b["start"] for b in story["beats"]]+[story["duration"]]
        self.chapters=[(b["start"],b["chapter"]) for b in story["beats"] if "chapter" in b]
        self.shots=[]
        for row,end in zip(story["beats"],self.starts[1:]):
            start,name,scene=row["start"],row["shot"],row["scene"]
            length=end-start
            hold=None
            if name=="trip":
                mark=4.24
                if caps:
                    gold = [q.start/FPS-start for q in caps.words
                            if start+2 < q.start/FPS < end-2 and normalized(q.text)=="gold"]
                    if len(gold)!=1:
                        raise ValueError("Find the spoken gold-tooth callout before locking picture")
                    mark=gold[0]
                hold=(mark,mark+.76)
            detail=scene=="bench" and DETAILS[name][0]!=WIDE or name in ("fly","ball-match","same-lock")
            if name in ("xray","brake-xray"):
                speed=SpeedRamp(((0,1),(length-1.3,1),(length-.48,CLOSE),(length,CLOSE)))
            else:
                speed=close_ramp(length,hold,name in ("reel","ball")) if detail else SpeedRamp(((0,1),(length,1)))
            self.shots.append(Shot(start,length,scene,name,speed,hold))

    def bench(self, shot, t):
        name=shot.name
        target,focus,parts,title,explanation=DETAILS[name]
        f=shot.phase
        theta=lag=travel=catch=turn=bar=0.
        if name=="reel":
            theta=4.25*f(t,1.28,7.65)
        elif name=="spring":
            theta=3.9*(f(t,1.36,4.23)-f(t,4.68,7.57))
        elif name=="flyweight":
            theta=3.45*f(t,1.4,7.57)
        elif name=="trip":
            mark,resume=shot.hold
            theta=1.2*f(t,1.26,mark)+.28*f(t,resume,shot.length-1.2)
            lag=.92*f(t,1.29,mark)
            catch=.48*f(t,2.16,mark)+.52*f(t,resume,resume+1.14)
            turn=.16*f(t,resume+1.14,shot.length-1.2)
        elif name in ("ring","lock","full-tug"):
            if name=="full-tug":
                turn=.29*f(t,2.62,2.98)
                catch=f(t,2.48,2.62)
                lag=.95*catch
                bar=f(t,2.70,2.98)
                theta=-1.31*(1-f(t,2.42,2.98))
            else:
                end=5.7 if name=="lock" else 5.32
                turn=.29*f(t,1.5,end)
                catch=1
                lag=.75
                bar=f(t,1.7,end)*(.62 if name=="ring" else 1.)
                theta=-.72*(1-f(t,1.4,end))
        elif name in ("ball","lever","armed","full-brake"):
            end=5.10 if name=="full-brake" else 6.64
            travel=f(t,1.48,4.1 if name=="ball" else 3.4)
            if name in ("armed","full-brake"):
                begin=4.64 if name=="full-brake" else 4.22
                turn=.29*f(t,begin,end)
                bar=f(t,begin+.11,end)
                theta=-.44*(1-f(t,begin,end))
        elif name=="load":
            bar=1
            turn=.29
        elif name=="reset":
            clear=f(t,2.05,4.65)
            bar=1-clear
            turn=.29*bar
            theta=-.50*clear+.83*f(t,5.44,7.32)
        elif name=="merge":
            reset=f(t,4.82,5.35)
            first=f(t,1.4,4.6)-reset
            second=f(t,5.48,7.87)
            bar=first+second
            turn=.29*bar
            theta=-.84*(1-bar)
            catch=f(t,1.65,3.3)-reset
            lag=.92*catch
            travel=f(t,5.19,6.36)
        arrival=1 if name in ("reel","ball") else motion(t,.38,1.12)
        zoom=arrival*(1-motion(t,shot.length-1.03,shot.length-.27))
        held=shot.hold and shot.hold[0]<=t<shot.hold[1]
        plate=bench_plate().copy()
        d=ImageDraw.Draw(plate)
        points=housing(d,parts,focus,theta,lag,travel,catch,turn,bar,highlight=bar>=1)
        if name in ISOLATE and zoom>0:
            isolated=bench_plate().copy()
            housing(ImageDraw.Draw(isolated),ISOLATE[name],focus,theta,lag,travel,catch,turn,bar)
            plate=Image.blend(plate,isolated,min(1,zoom*3))
        if name=="load":
            route=((199,91),(199,151),(222,179),CONTACT,(320,239),(359,257))
            line(d,route,GOLD,2)
            for index,(a,b) in enumerate(zip(route,route[1:])):
                u=(t*.87-index*.20)%1
                dot(d,tuple(p+(q-p)*u for p,q in zip(a,b)),3,PAPER)
        frame=bench_plate().copy()
        locate=camera_plate(frame,plate,tuple(a+(b-a)*zoom for a,b in zip(WIDE,target)))
        d=ImageDraw.Draw(frame)
        d.rounded_rectangle(STAGE,10,outline="#78918b",width=2)
        tag_pos=locate(points[focus])
        if 40<tag_pos[0]<399 and 82<tag_pos[1]<284 and not name.startswith("full"):
            hi = GOLD if focus not in ("fly","lever","ball") else BLUE
            if held or name in ("reel","spring","ball","lever","trip","ring"):
                cx,cy=tag_pos
                start=(min(395,cx+49),max(80,cy-25))
                dot(d,tag_pos,8 if not held else 13,None,hi,2)
                arrow(d,start,(cx+8,cy-6),hi,2)
        if held:
            title,explanation="GOLD TOOTH", "This catch swings outward to grip the control ring."
        if name=="armed":
            state="BAR ENGAGED" if bar>=1 else ("ARMED" if travel>=.99 else "LEVER RISING")
            rows=((state,RED if bar>=1 else BLUE),)
        elif name=="merge":
            rows=(("TUG" if t<5.10 else "BRAKING",GOLD if t<5.10 else BLUE),
                  ("BAR ENGAGED" if bar>=1 else "BAR CLEAR",RED if bar>=1 else STEEL))
        elif name in ("full-tug","full-brake","lock","reset"):
            rows=(("BAR ENGAGED" if bar>=1 else "BAR CLEAR",RED if bar>=1 else STEEL),)
        elif name=="flyweight":
            rows=(("SPOOL MARK",GOLD),("DISC MARK",BLUE))
        else:
            rows=()
        if name in ("full-tug","full-brake"):
            steps=(("DISC LAGS",BLUE),("CATCH COUPLES",GOLD),("BAR ENGAGES",RED)) if name=="full-tug" else (
                ("BALL SHIFTS",BLUE),("LEVER ARMS LOCK",GOLD),("BAR ENGAGES",RED))
            shown=bisect_right((2.51,2.64,2.98) if name=="full-tug" else (1.66,3.4,5.10),t)
            rows=steps[:shown]
        card(d,title,explanation,rows=rows,color=BLUE if focus in ("ball","fly","lever") else GOLD)
        if held:
            d.rounded_rectangle((450,198,604,271),8,fill="#293f43",outline="#6e8881")
            x,y=points["trip"]
            feature=plate.transform((146,65),Image.Transform.AFFINE,(.41,0,x-30,.0,.41,y-13),Image.Resampling.NEAREST)
            frame.paste(feature,(454,202))
            dot(d,(527,234),15,None,GOLD,2)
        return frame

    def cabin(self,shot,t):
        n=shot.name
        f=shot.phase
        sky,ray,shown,lean=63,0,False,None
        if n=="opening":
            displacement=.08+.70*f(t,-.28,2.48)-.67*f(t,2.58,3.36)+.25*f(t,3.45,3.77)-.14*f(t,6.27,7.2)
        elif n in ("xray","brake-xray"):
            displacement=.28+.12*f(t,.1,4.2)
            ray=motion(t,.65,2.25)
            shown=n=="brake-xray"
            sky=148-min(30,t*8) if shown else 63
        elif n=="retract":
            lean=.90*(1-f(t,1.12,5.66))
            displacement=.62-.45*f(t,1.12,5.66)
        elif n=="allow":
            lean=.96*f(t,1.27,7.59)
            displacement=lean*.60
        elif n=="occupant":
            lean=.48*f(t,3.52,4.26)-.26*f(t,5.3,7.5)
            sky=178+31*min(t,3.8)+11*f(t,3.8,5.62)
            displacement=.43*lean
        else:
            displacement=(.13+.54*f(t,.25,4.66)-.56*f(t,4.65,6.47)
                          +.18*f(t,6.50,9.32)+.19*f(t,9.40,9.65))
        frame,end=cabin(displacement,sky,ray,shown,lean)
        d=ImageDraw.Draw(frame)
        if n=="opening":
            if t<2.58:
                arrow(d,(end[0]+25,end[1]+2),(end[0]+77,end[1]+20),GOLD,3)
                pill(d,(442,127),"GENTLE PULL",BLUE)
            elif t>=3.45:
                pill(d,(442,127),"SHARP TUG",GOLD)
                if t>=3.77:
                    pill(d,(442,151),"REEL LOCKED",RED)
                    line(d,((end[0]+25,end[1]-11),(end[0]+30,end[1]+16)),GOLD,3)
        elif n in ("xray","brake-xray") and ray>.55:
            if t < 4.05 and not shown:
                arrow(d,(111,120),(BELT_GUIDE[0]-19,BELT_GUIDE[1]),GOLD)
                pill(d,(26,109),"BELT GUIDE")
            elif t<=shot.length-1.3:
                target=SENSOR_IN_CAR if shown else REEL_IN_CAR
                color=BLUE if shown else GOLD
                arrow(d,(125,255),(target[0]-20,target[1]),color)
                pill(d,(25,244),"VEHICLE SENSOR" if shown else "RETRACTOR",color)
            if t>shot.length-1.3:
                q=motion(t,shot.length-1.3,shot.length)
                zoom=1+2.04*q
                tx,ty = SENSOR_IN_CAR if shown else REEL_IN_CAR
                tx += (320-tx)*(1-q)
                ty += (180-ty)*(1-q)
                x_center=320-104*q
                frame=frame.transform(SIZE,Image.Transform.AFFINE,(1/zoom,0,tx-x_center/zoom,0,1/zoom,ty-183/zoom),
                                      Image.Resampling.NEAREST,fillcolor=DEEP)
        elif n=="occupant":
            pill(d,(430,114),"BELT BUCKLED",BLUE)
            if t>=4.26:
                pill(d,(430,139),"PAYOUT LIMITED",GOLD)
                if t<5.1:
                    dot(d,end,12,None,GOLD,2)
        elif n in ("retract","allow"):
            pill(d,(434,125),"TAKES UP SLACK" if n=="retract" else "PAYOUT ALLOWED",BLUE)
            start,stop=[(round(BELT_GUIDE[0]+(end[0]-BELT_GUIDE[0])*u),
                         round(BELT_GUIDE[1]+(end[1]-BELT_GUIDE[1])*u)-13) for u in (.28,.75)]
            if n=="retract":
                start,stop=stop,start
            arrow(d,start,stop,BLUE,2)
        elif n=="final":
            label(d,(623,104),"TWO TRIGGERS",32,INK,anchor="rt",width=263)
            label(d,(623,139),"ONE LOCK",38,INK,anchor="rt",width=235)
            if t>=9.65:
                pill(d,(460,196),"LOCKED",GOLD)
                dot(d,end,16,None,GOLD,2)
        return frame


    def road(self,shot,t):
        hard=shot.name=="brake" and t>=4.45
        active=t-(4.45 if hard else 0)
        braking=shot.name=="brake"
        end=1.45 if hard else 3.86
        stop=motion(active,.83,end) if braking else 0
        # An illustrative speed trace. Its integral advances the road and the car.
        u=max(0,min(1,(active-.83)/(end-.83)))
        displacement=active-.88*((end-.83)*(u**3-.5*u**4)+max(0,active-end)) if braking else active
        offset=150+displacement*(87 if braking else 42)
        frame=road(offset,(.50+min(displacement,3.2)*.105,offset*.17,braking and 0<stop<1))
        d=ImageDraw.Draw(frame)
        if braking:
            pill(d,(22,76),"RUN 2 / HARD BRAKING" if hard else "RUN 1 / MILD BRAKING",INK,fill=GOLD if hard else PAPER)
            pill(d,(22,103),"ILLUSTRATED TEST",PAPER)
            label(d,(496,98),"SPEED",13,INK,mono=True)
            trail(d,494,118,1-.88*stop,GOLD if hard else BLUE)
            for x in range(32,196,34):
                d.polygon(((x,234),(x+11,234),(x+7,215),(x+3,215)),fill=RED,outline=INK)
                line(d,((x+2,228),(x+9,228)),PAPER,2)
        else:
            pill(d,(25,82),"NO ONE PULLS THE BELT",BLUE)
            pill(d,(25,108),"WHAT WILL BRAKING DO?",GOLD)
        return frame

    def scene(self,shot,t):
        if shot.scene=="compare":
            return comparison(shot,t)
        return getattr(self,shot.scene)(shot,t)

    def render(self,index, alternate=False):
        at=index/FPS
        row=bisect_right(self.starts,at)-1
        shot=self.shots[row]
        t=at-shot.start
        if alternate and row==0:
            source=self.shots[1]
            frame=comparison(source,t)
        else:
            frame=self.scene(shot,t)
        # Short matched dissolves carry the eye across the bodywork between views.
        if row and t<.30 and (shot.scene!=self.shots[row-1].scene or shot.scene=="bench"):
            prev=self.shots[row-1]
            frame=Image.blend(self.scene(prev,prev.length-1/FPS),frame,motion(t,0,.30))
        d=ImageDraw.Draw(frame)
        d.rectangle((0,0,639,53),fill=INK)
        d.rectangle((0,53,639,55),fill="#496b67")
        chapter=max(i for i,(start,_) in enumerate(self.chapters) if start<=at)
        label(d,(20,13),"THE MOTION LABS",13,BLUE,mono=True)
        label(d,(20,31),self.chapters[chapter][1],15,PAPER,width=335)
        speed=float(shot.ramp.rate(t))
        shown="HOLD" if speed<.01 else "1/10 SPEED" if speed<=CLOSE+.001 else "1× SPEED" if speed>=.999 else "SPEED RAMP"
        pill(d,(515,20),shown,GOLD if speed<.999 else PAPER,fill="#38575c",width=103)
        for j in range(len(self.chapters)):
            x=401+j*13
            d.rectangle((x,34,x+9,36),fill=BLUE if j<=chapter else "#52716e")
        d.rectangle((0,313,639,359),fill="#1a3037")
        d.rectangle((19,353,621,354),fill="#3b5456")
        d.rectangle((19,353,19+round(602*index/(self.count-1)),354),fill="#b0d4b7")
        if self.caps:
            words,active=self.caps.caption(index)
            caption(d,words,active)
        return frame



def prepare(story):
    voice=WORK / "voice.wav"
    narrate(story,voice,default_voice_assets())
    heard=transcribe(voice,FPS,"small.en")
    expected=" ".join(row["voice"] for row in story["beats"]).split()
    aligned,edits=reconcile(expected,heard)
    if len(heard)<len(expected)*.94 or [q.text for q in aligned]!=expected:
        raise ValueError(f"Review Whisper alignment: {edits}")
    words=[{"word":q.text,"start":q.start/FPS,"end":q.end/FPS} for q in aligned]
    (WORK/"words.json").write_text(json.dumps(words,indent=2),encoding="utf-8")
    print(f"Aligned {len(words)} words · edits {edits}",flush=True)


def timed_sample(t,begin,end):
    return np.clip((t-begin)/.05,0,1)*np.clip((end-t)/.10,0,1)


def mix_sound(picture):
    duration=picture.story["duration"]
    count=round(duration*RATE)
    clock=np.arange(count,dtype=np.float32)/RATE
    with wave.open(str(WORK/"voice.wav"),"rb") as handle:
        rate=handle.getframerate()
        voice=np.frombuffer(handle.readframes(handle.getnframes()),dtype="<i2").astype(np.float32)/32768
    speech=(np.interp(clock,np.arange(len(voice))/rate,voice)*.61).astype(np.float32)
    duck=np.ones(count,dtype=np.float32)
    for word in picture.caps.words:
        start=max(0,round((word.start/FPS-.06)*RATE))
        end=min(count,round((word.end/FPS+.13)*RATE))
        duck[start:end]=np.minimum(duck[start:end],1-.63*timed_sample(clock[start:end],start/RATE,end/RATE))
    music=np.zeros(count,dtype=np.float32)
    pulse=np.arange(round(.33*RATE),dtype=np.float32)/RATE
    envelope=np.minimum(1,pulse*115)*np.exp(-12.5*pulse)
    motifs=((50,57,62,65,57,62,67,62),(48,55,60,64,55,62,60,55),
            (45,52,60,64,52,57,60,64),(53,60,65,69,60,64,67,65))
    for index,at in enumerate(np.arange(.2,duration,.306)):
        notes=motifs[int(at/33)%len(motifs)]
        p=TAU*440*2**((notes[index%len(notes)]-69)/12)*pulse
        sound=(np.sin(p)+.27*np.sin(2*p+.1)+.12*np.sin(4*p))*envelope
        i=round(at*RATE)
        k=min(count-i,len(pulse))
        music[i:i+k]+=sound[:k]*(.026 if index%4==0 else .015)
    stereo=np.stack((speech+music*duck,speech+music*duck*.87),axis=1)
    rng=np.random.default_rng(9439)
    for shot in picture.shots:
        for local_start,local_stop,style in PULLS.get(shot.name,()):
            begin,end=shot.start+max(0,local_start),shot.start+local_stop
            a,b=round(begin*RATE),round(end*RATE)
            t=np.arange(a,b,dtype=float)/RATE-shot.start
            sim=shot.ramp.elapsed(t)-shot.ramp.elapsed(local_start)
            speed=shot.ramp.rate(t)
            phase=TAU*{"return":81,"roll":142}.get(style,103)*sim
            foley=(.28*np.sin(phase*3.4)+.29*np.sin(phase*7.66)+.14*np.sin(phase*16.22))
            foley*=.74+.26*np.sin(phase*.075)
            # Let mechanics fall silent on the held tooth, without cutting speech.
            foley*=np.where(speed>.01,.58+.42*np.sqrt(speed),0)
            foley*=timed_sample(t,local_start,local_stop)*(.48+.52*duck[a:b])
            level={"snap":.07,"return":.037,"roll":.030}.get(style,.051)
            stereo[a:b]+=(foley*level)[:,None]*np.array((.84,1.0))
        for local in CLICKS.get(shot.name,()):
            frame=math.ceil((shot.start+local)*FPS-1e-7)
            click=cue_sound("catch",450,rng)*.20
            rate=float(shot.ramp.rate(frame/FPS-shot.start))
            if rate<.99:
                x=np.arange(0,len(click),rate)
                click=np.interp(x,np.arange(len(click)),click)
                # Retain a narrow metal overtone from the slowed contact for small speakers.
                p=x/RATE
                click+=.033*np.sin(TAU*3300*p)*np.exp(-78*p)*np.minimum(1,p*1800)
            add(stereo,frame/FPS,click,-.10)
        if shot.name in ("brake","occupant","road-question"):
            for start,end in ((.83,3.85),(5.28,5.9)) if shot.name=="brake" else ((0,5.36),):
                a=round((shot.start+start)*RATE)
                b=round((shot.start+end)*RATE)
                t=clock[a:b]
                r=t-(shot.start+start)
                phase=TAU*(73*r-4.2*r*r)
                tires=(np.sin(phase)+.25*np.sin(2.17*phase))*timed_sample(r,0,end-start)
                stereo[a:b]+=(tires*.022*(.72+.28*duck[a:b]))[:,None]
    stereo[-round(.13*RATE):]*=np.linspace(1,0,round(.13*RATE))[:,None]
    output=WORK/"mix.wav"
    write_wav(output,stereo,RATE)
    return output


def sheets(picture):
    preview=Image.new("RGB",(960,372),INK)
    d=ImageDraw.Draw(preview)
    for row in range(2):
        for i,t in enumerate((0,1.43,3.84)):
            x,y=i*320,row*186
            preview.paste(picture.render(round(t*FPS),alternate=bool(row)).resize((320,180)),(x,y+6))
            label(d,(x+241,y+165),f"{'B' if row else 'A'} / {t:.2f}s",10)
    preview.save(WORK/"opening-comparison.png")
    clocks=(0,3.8,14.5,22.1,31.3,42.2,48.5,59.8,69.3,78.5,80.1,88.4,97.76,104.1,116,
            124.5,134.33,142.6,150.1,161.5,170.8,178.6,181.7,190.13,198.4,209,218,225.78,237.9,248.7)
    for k in range(0,len(clocks),15):
        sheet=Image.new("RGB",(960,795),INK)
        d=ImageDraw.Draw(sheet)
        for i,t in enumerate(clocks[k:k+15]):
            x,y=(i%3)*320,(i//3)*159
            image=picture.render(round(t*FPS)).resize((281,158),Image.Resampling.NEAREST)
            sheet.paste(image,(x,y))
            label(d,(x+283,y+65),f"{t:.1f}",10)
        sheet.save(WORK/f"contact-sheet-{k//15+1}.png")
    marks=picture.shots[8]
    hold=marks.start+marks.hold[0]
    specific=(hold-1/FPS,hold,hold+.35,hold+.77,97.66,97.7,97.73,97.77,97.80)
    sheet=Image.new("RGB",(960,576),INK)
    d=ImageDraw.Draw(sheet)
    for i,t in enumerate(specific):
        x,y=(i%3)*320,(i//3)*192
        sheet.paste(picture.render(round(t*FPS)).resize((320,180)),(x,y))
        label(d,(x+3,y+180),f"{round(t*FPS)} / {t:.3f}s",10)
    sheet.save(WORK/"contact-continuity.png")


def cover():
    frame,_=cabin(.53,63)
    frame=frame.crop((86,40,606,340)).resize(SIZE,Image.Resampling.NEAREST)
    d=ImageDraw.Draw(frame)
    d.polygon(((270,0),(640,0),(640,360),(221,360)),fill="#244149")
    for x in range(298,638,5):
        for y in range(2,350,5):
            if (x*17+y*13)%16<3:
                d.point((x,y),fill="#3e5557")
    label(d,(309,27),"THE MOTION LABS",14,BLUE,mono=True)
    label(d,(301,61),"WHY IT",57,PAPER)
    label(d,(298,118),"LOCKS",70,GOLD)
    xy=(491,254)
    wheel(d,xy,65,0,mark=True)
    tip=polar(xy,65,math.pi/5)
    line(d,((581,326),(565,314),tip),INK,23)
    line(d,((581,326),(565,314),tip),STEEL,14)
    dot(d,tip,12,None,GOLD,3)
    pill(d,(300,249),"SEAT BELT",BLUE,size=15)
    return frame.resize((1280,720),Image.Resampling.NEAREST)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare",action="store_true")
    parser.add_argument("--review",action="store_true")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--audio-master",type=Path,help="Reuse the verified AAC for a picture-only revision")
    args=parser.parse_args()
    story=json.loads(STORY.read_text(encoding="utf-8"))
    WORK.mkdir(parents=True,exist_ok=True)
    if args.prepare:
        prepare(story)
    words=WORK/"words.json"
    count=round(story["duration"]*FPS)
    caps=BlueprintCaptions(read_words(words,FPS),count) if words.exists() else None
    picture=Picture(story,caps)
    if args.review:
        sheets(picture)
    if not args.output:
        return
    if not caps:
        raise FileNotFoundError("Run --prepare to align narration before export")
    output=args.output.resolve()
    if output.exists():
        raise FileExistsError(output)
    cover().save(WORK/"thumbnail.jpg",quality=95,subsampling=0)
    rows=[f"{i}\n{srt_time(page[0].start)} --> {srt_time(page[-1].end)}\n"
          + " ".join(w.text for w in page) for i,page in enumerate(caps.pages,1)]
    (WORK/(story["slug"]+".srt")).write_text("\n\n".join(rows)+"\n",encoding="utf-8")
    with tempfile.TemporaryDirectory(dir=WORK) as folder:
        temporary=Path(folder)
        mastered=args.audio_master or master(mix_sound(picture),None,temporary,count/FPS)
        pending=temporary/"pending.mp4"
        encode(pending,mastered,(picture.render(i) for i in range(count)),SIZE,OUTPUT_SIZE,FPS)
        verify(pending,OUTPUT_SIZE,FPS,count)
        pending.rename(output)


if __name__=="__main__":
    main()
