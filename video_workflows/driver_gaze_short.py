"""Render the Motion LAB's approved Mode A target-fixation story."""
import argparse
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

from hydraulic_jack_short import (
    CREAM, DELIVERY, FPS, GOLD, INK, RATE, ROOT,
    add, encode, font, master, prepare_mix, recorded, soundtrack, trim_audio, verify, write_wav,
)
from audio_vnext import Captions
from canvas_session import CanvasSession
from driver_gaze_scene import Car, DAY, DUSK, EDGE, LANE, NIGHT, TREE, RoadScene, clamp, ease, mix
from narration import read_words

OUTPUT = ROOT.parent/"renders/previews/motion-labs-driver-gaze"
OUT_NAME = "the-tree-that-kept-getting-hit.mp4"
CAST = ROOT/"motion_labs_vnext/driver_gaze_cast.js"
NATIVE = (540, 960)
CHAIR = (5.56,0.,6.49)
WORKER = (2.96,0.,1.66)
OPERATOR = (4.58,0.,7.01)
MATCH_EYE = (2.53,1.60,-9.1)
MATCH_FOCUS = (3.35,.80,1.97)
APPROACH_SPEED = 6.72


def seconds(frames):
    return frames/FPS


@dataclass(frozen=True)
class Shot:
    view: str
    progress: float = 0.
    car: Car | None = None
    tree: bool = True
    lights: bool = False
    glow: float = 0.
    cast: str = ""
    steer: float = 0.
    gaze: float = 0.
    alarm: float = 0.
    speed: int = 0
    track: str = ""
    impact: float = -1.


class Episode:
    def __init__(self, story, words):
        self.story=story
        self.words=words
        self.captions=Captions(words,story)
        self.at={b["id"]:b["frame"] for b in story["beats"]}
        self.finish=story["count"]
        self.scene=RoadScene(NATIVE)
        self.cues={
            "next": self.cue("stump","on his next drive"),
            "hit_stump": self.cue("stump","hit the stump"),
            "old_crash": self.cue("warning","after another crash"),
            "lights": self.cue("warning","flashing lights"),
            "dusk": self.cue("tow","by dusk"),
            "chair": self.cue("tow","pulled up a chair"),
            "back": self.cue("tow","drive back"),
            "slowed": self.cue("crash","he slowed down"),
            "hands": self.cue("crash","both hands"),
            "rolled": self.cue("crash","rolled right off"),
            "stay": self.cue("reveal","stay on the lights"),
            "turns": self.cue("reveal","wheel turns"),
            "fixation": self.cue("reveal","target fixation"),
            "experiments": self.cue("reveal","in driving experiments"),
            "lane": self.cue("proof","open lane"),
            "same": self.cue("proof","same speed"),
            "passes": self.cue("proof","goes straight past"),
        }

    def cue(self, beat_id, phrase):
        beat=next(b for b in self.story["beats"] if b["id"]==beat_id)
        words=[w for w in self.words if beat["frame"]<=w.start<beat["stop"]]
        keys=[re.sub("[^a-z]","",w.text.lower()) for w in words]
        search=phrase.split()
        for i,word in enumerate(words):
            if keys[i:i+len(search)]==search:
                return word.start
        raise ValueError(f"Missing narration cue {phrase!r} in {beat_id}")

    def shot(self, i):
        at,q=self.at,self.cues
        glow=.23+.77*max(0.,math.sin(seconds(i)*math.tau*1.8))**2
        if i<at["warning"]:
            elapsed=seconds(i)
            if .98<elapsed<seconds(q["next"])+.36:
                return Shot("react",car=None,tree=False,cast="sheriff",gaze=-.38,
                            alarm=1-.45*ease((elapsed-.98)/2),steer=-.21)
            moving=min(elapsed,.81)
            approach=ease(moving/.81)
            x=mix(LANE,3.47,approach)
            z=8.0-APPROACH_SPEED*moving
            impact=elapsed-.81 if elapsed<.98 else (.24 if i<q["hit_stump"] else .6)
            bump=.11*math.sin(max(0.,impact)*28)*math.exp(-max(0.,impact)*6)
            return Shot("matched",car=Car(x-bump,z+bump,-.32*approach,-.22*approach),
                        tree=False,impact=impact)
        if i<at["tow"]:
            if i<q["lights"]-38:
                progress=ease((i-at["warning"])/max(1,q["lights"]-38-at["warning"]))
                car=Car(3.63,2.68,-.36,cruiser=False) if i>=q["old_crash"] else None
                return Shot("aerial",progress,car)
            power=ease((i-q["lights"]+7)/9)
            return Shot("worker",power,lights=power>.20,glow=glow*power,cast="worker")
        if i<at["crash"]:
            if i<q["dusk"]:
                return Shot("tree_lights",ease((i-at["tow"])/45),lights=True,glow=glow)
            if i<q["back"]+3:
                u=ease((i-q["chair"]+15)/37)
                return Shot("chair",u,lights=True,glow=glow,cast="tow")
            t=seconds(i-q["back"]-3)
            z=18.-mix(0.,15.5,clamp(t/2.05))
            drift=ease((18.-z)/14.5)
            return Shot("shoulder",drift,Car(mix(LANE,3.48,drift),z,-.28*drift,-.18*drift,cruiser=False),
                        lights=True,glow=glow,impact=t-2.05)
        if i<at["reveal"]:
            slow=ease((i-q["slowed"])/32)
            shift=ease((i-q["hands"]+5)/19)
            if i<q["rolled"]-8:
                return Shot("drive",slow,lights=True,glow=glow,cast="sheriff",speed=round(mix(38,15,slow)),
                            gaze=mix(-.34,.86,shift),steer=-.16*shift)
            t=seconds(i-q["rolled"]+8)
            hit=min(t,1.37)
            u=ease(hit/1.37)
            return Shot("tree_hit",u,Car(mix(LANE,3.52,u),11.8-6.72*hit,-.33*u,-.24*u),
                        lights=True,glow=glow,impact=t-1.37)
        if i<at["proof"]:
            if i<q["turns"]-4:
                eye=ease((i-q["stay"]+3)/18)
                return Shot("eyes",eye,lights=True,glow=glow,cast="sheriff",gaze=mix(-.32,.90,eye),
                            steer=-.13*eye,track="eyes")
            if i<q["fixation"]-11:
                u=ease((i-q["turns"]+5)/max(1,q["fixation"]-q["turns"]-16))
                return Shot("hands",u,lights=True,glow=glow,cast="sheriff",gaze=.86,
                            steer=mix(-.04,-.34,u),speed=15,track="hands")
            if i<q["experiments"]+9:
                t=clamp((i-q["fixation"]+11)/(q["experiments"]-q["fixation"]+20))
                u=ease(t)
                return Shot("tire",u,Car(mix(1.98,3.30,u),mix(7.66,3.46,t),-.28*u,-.22*u),
                            lights=True,glow=glow,track="tire")
            t=clamp((i-q["experiments"]-9)/(at["proof"]-q["experiments"]-9))
            u=ease(t)
            return Shot("overhead",u,Car(mix(1.74,3.42,u),mix(17.,2.75,t),-.30*u,-.22*u),
                        lights=True,glow=glow,track="path")
        if i<q["same"]:
            u=ease((i-q["lane"]+14)/17)
            return Shot("drive",u,tree=False,cast="sheriff",gaze=mix(.45,-.73,u),speed=15,track="lane")
        t=seconds(i-q["same"])
        z=APPROACH_SPEED*(seconds(q["passes"]-q["same"])-t)-.48
        # Pass the original camera at the same speed, then follow the outbound cruiser.
        view="matched" if z>=-3.2 else "escape"
        return Shot(view,clamp(t/3.5),Car(LANE,z),tree=False,track="pass")

    def prepare(self, shot, draw=True):
        s=self.scene
        view=shot.view
        u=shot.progress
        if view in ("react","drive","eyes","hands"):
            detail={"eyes":"eyes","hands":"hands"}.get(view,"wide")
            if view=="react":
                detail="eyes"
            return s.cabin(shot.steer,detail=detail,is_open=shot.track=="lane")
        if view=="matched":
            jolt=math.sin(max(0.,shot.impact)*27)*math.exp(-max(0.,shot.impact)*8)*.055 if shot.impact>=0 else 0
            camera=((MATCH_EYE[0],MATCH_EYE[1]+jolt,MATCH_EYE[2]),MATCH_FOCUS,NIGHT,50)
        elif view=="aerial":
            camera=((-9.+u*3,24-u*6,38-u*9),(1.20,0,-.5),DAY,37)
        elif view=="worker":
            camera=((-.40,1.77,6.69),(3.85,1.13,.78),DUSK,38)
        elif view=="chair":
            camera=((1.87,1.86,11.46),(5.41,1.08,5.99),NIGHT,43)
        elif view=="tree_lights":
            camera=((-1.36,1.29,6.33-u*.68),(4.38,1.73,.43),DUSK,37)
        elif view=="shoulder":
            camera=((1.03,1.35,-6.1),(3.5,1.4,5.0),NIGHT,36)
        elif view=="tree_hit":
            camera=((.29,1.57,-5.75),(3.93,1.33,3.44),NIGHT,37)
        elif view=="tire":
            car=shot.car
            camera=((6.32,.62,car.z-3.04),(3.13,.38,car.z-1.15),NIGHT,40)
        elif view=="overhead":
            camera=((.13,25.,15.9),(2.40,0.,5.),NIGHT,39)
        else:
            camera=((-.86,2.02,3.03),(3.01,.64,shot.car.z-4.4),NIGHT,33)
        s.begin(*camera)
        if draw:
            s.landscape(tree=shot.tree,lit=shot.lights,glow=shot.glow,stump=not shot.tree)
            if view=="worker":
                s.switch()
            if view=="chair":
                s.car(Car(6.40,3.70,.067,tow=True,cruiser=False))
                s.chair(CHAIR,u)
            if view=="shoulder":
                s.car(Car(6.68,6.14,.067,tow=True,cruiser=False))
            if shot.car:
                s.car(shot.car,headlights=view not in ("aerial","overhead","tire"))
        return ()

    def project(self, world):
        return tuple(c*2 for c in self.scene.stage.project(world))

    def pose(self,i,shot):
        if not shot.cast:
            return None
        anchors=self.prepare(shot,draw=False)
        if shot.cast=="sheriff":
            head=(-.49,1.65-(.085 if shot.view=="react" else 0),.16)
            origin=self.project(head)
            upper=self.project((head[0],head[1]+1,head[2]))
            unit=(origin[1]-upper[1])*.0141
            hands=[self.project(a) for a in anchors]
            gaze, alarm=shot.gaze, shot.alarm
            return {"kind":"sheriff","stand":False,"origin":origin,"unit":unit,"hands":hands,
                    "gaze":gaze,"alarm":alarm,"tilt":.17*alarm+.057*gaze,
                    "blink":i%170 in (84,85,86) and shot.view not in ("eyes","hands")}
        lean=shot.progress
        floor=WORKER if shot.cast=="worker" else OPERATOR
        origin=self.project(floor)
        unit=(origin[1]-self.project((floor[0],1.,floor[2]))[1])*.01235
        if shot.cast=="worker":
            reach=self.project((3.93,1.10,.837))
            idle=(origin[0]+21*unit,origin[1]-68*unit)
            hand=tuple(mix(a,b,ease((i-self.cues["lights"]+33)/28)) for a,b in zip(idle,reach))
            hands=[hand,(origin[0]+14*unit,origin[1]-71*unit)]
            lean=.24+.23*lean
        else:
            x,_,z=CHAIR
            p=self.project((x-.18,.99,z+.23+.31*lean))
            q=self.project((x+.19,.99,z+.23+.31*lean))
            hands=[p,q]
            lean=.43+.29*math.sin(math.pi*lean)
        return {"kind":shot.cast,"stand":True,"origin":origin,"unit":unit,"hands":hands,
                "lean":lean,"gaze":.67,"tilt":.10+.1*lean,"blink":i%137 in (92,93)}

    def paint(self,i,layer=None,*,captions=True):
        shot=self.shot(i)
        self.prepare(shot)
        image=self.scene.stage.image().resize(DELIVERY,Image.Resampling.LANCZOS)
        if layer is not None:
            with layer.open() as person:
                image.paste(person,(layer.x,layer.y),person)
        self.graphics(image,shot,i,captions)
        return image

    def graphics(self,image,shot,i,captions):
        d=ImageDraw.Draw(image,"RGBA")
        q=self.cues
        if shot.view in ("matched","tree_hit","shoulder") and 0<=shot.impact<=.45:
            at=self.project((TREE[0]-.48,.17,.14))
            p=shot.impact/.45
            for dx,dy,k in ((-24,-6,.8),(-66,2,1.2),(34,-12,.66),(9,-45,.66),(55,-35,.60)):
                x,y=at[0]+(1+p)*dx,at[1]+dy-29*p
                size=23+67*k*p
                d.ellipse((x-size,y-size*.47,x+size,y+size*.47),fill=(205,166,125,round(70*(1-p))))
        if shot.track=="path":
            points=[]
            for j in range(21):
                part=j/20
                x=mix(LANE,shot.car.x,ease(part))
                z=mix(18.,shot.car.z+.87,part)
                points.append(self.project((x,.023,z)))
            d.line(points,fill=(205,125,71,224),width=15,joint="curve")
            d.line(points,fill=(251,193,104,245),width=6,joint="curve")
        if shot.track=="tire" and shot.car.x>2.31:
            x,y=self.project(self.scene.tire(shot.car,True))
            if 80<x<970 and 420<y<1230:
                d.arc((x-59,y-37,x+59,y+24),0,146,fill=(254,201,120,238),width=5)
        if shot.view=="drive":
            self.speedometer(d,shot.speed)
        if q["fixation"]<=i<q["experiments"]+15:
            self.text(d,"TARGET FIXATION",(510,353),58,GOLD)
        if self.at["proof"]<=i<q["same"]+28:
            self.text(d,"GAZE ON THE OPEN LANE",(510,350),45,"#BFE2C7")
        if not captions:
            self.text(d,"HE HIT THE STUMP",(510,271),76,GOLD)
            return
        words,_=self.captions.caption(i)
        if words:
            text=" ".join(words)
            size=58 if len(text)<21 else 49
            self.text(d,text,(510,1470),size,CREAM,stroke=4)

    @staticmethod
    def text(draw,value,pos,size,color,stroke=3):
        draw.text(pos,value,fill=color,font=font("segoeuib.ttf",size),anchor="mm",
                  stroke_width=stroke,stroke_fill=INK)

    def speedometer(self,draw,speed):
        pos=(817,1159)
        x,y=pos
        draw.rounded_rectangle((x-77,y-61,x+78,y+57),radius=20,fill=(22,29,39,226),outline=(119,142,141,234),width=3)
        self.text(draw,str(speed),(x,y-11),52,"#F4D292",2)
        self.text(draw,"MPH",(x,y+32),22,CREAM,1)

    def layers(self,frames,session):
        poses=[]
        for i in frames:
            shot=self.shot(i)
            if shot.cast:
                poses.append((i,self.pose(i,shot)))
        result={}
        for start in range(0,len(poses),12):
            result.update(session.paint(poses[start:start+12],DELIVERY))
        if len(result)!=len(poses):
            raise RuntimeError("The Canvas 2D pass dropped a character pose.")
        return result


def review(episode,session):
    starts,q=episode.at,episode.cues
    frames=sorted({12,28,61,starts["warning"]+29,q["old_crash"]+9,q["lights"]+12,
                   q["dusk"]-10,q["chair"]+10,q["back"]+27,starts["crash"]+20,q["hands"]+16,
                   q["rolled"]+35,starts["reveal"]+25,q["stay"]+19,q["turns"]+17,
                   q["fixation"]+9,q["experiments"]+55,q["lane"]+7,q["same"]+24,q["passes"]+5,
                   episode.finish-2})
    layers=episode.layers(frames,session)
    width,height=216,384
    sheet=Image.new("RGB",(width*5,(height+23)*math.ceil(len(frames)/5)),INK)
    draw=ImageDraw.Draw(sheet)
    for n,i in enumerate(frames):
        x,y=n%5*width,n//5*(height+23)
        draw.text((x+8,y+5),f"{n+1:02d}   {seconds(i):05.2f}s   {episode.shot(i).view}",fill=CREAM)
        image=episode.paint(i,layers.get(i))
        sheet.paste(image.resize((width,height),Image.Resampling.LANCZOS),(x,y+23))
        if episode.shot(i).view in ("eyes","hands","chair","matched") and i in (28,q["stay"]+19,q["turns"]+17,q["chair"]+10):
            image.save(OUTPUT/f"shot-{episode.shot(i).view}.jpg",quality=92)
    sheet.save(OUTPUT/"contact-sheet.jpg",quality=94)
    episode.paint(25,captions=False).save(OUTPUT/"cover.png")


def mute_preview(episode,session):
    q=episode.cues
    frames=[
        *range(0,90),*range(q["chair"]-16,q["chair"]+36),*range(q["hands"]-12,q["rolled"]+45),
        *range(q["turns"]-22,q["turns"]+37),*range(q["fixation"]-15,q["fixation"]+38),
        *range(q["same"]-25,q["same"]+22),*range(q["passes"]-28,q["passes"]+42),
    ]
    size=(432,768)
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{size[0]}x{size[1]}",
         "-r",str(FPS),"-i","-","-c:v","libx264","-preset","fast","-crf","20","-pix_fmt","yuv420p",
         str(OUTPUT/"motion-review.mp4")]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as job:
        for start in range(0,len(frames),81):
            block=frames[start:start+81]
            cast=episode.layers(block,session)
            for i in block:
                job.stdin.write(episode.paint(i,cast.get(i)).resize(size,Image.Resampling.LANCZOS).tobytes())
        job.stdin.close()
        if job.wait():
            raise RuntimeError("The story review did not encode.")


def audio(episode,work):
    length=episode.story["duration"]
    output=work/"score.wav"
    soundtrack({"id":"fiber-bend","duration":length},output,())
    with wave.open(str(output),"rb") as raw:
        bed=np.frombuffer(raw.readframes(raw.getnframes()),dtype="<i2").reshape(-1,2).astype(float)/32768
    bed*=.21
    q=episode.cues
    latch="mechanical/mechanical-latch-light.wav"
    switch="mechanical/mechanical-switch-light.wav"
    pass_sound="whooshes/whoosh-fast-soft.wav"
    events=((24,latch,.17),(episode.at["warning"],pass_sound,.063),(q["lights"],switch,.14),
            (q["chair"]+15,latch,.096),(q["back"]+29,pass_sound,.088),
            (q["rolled"]+31,latch,.20),(q["turns"]+18,switch,.059),(q["same"]+30,pass_sound,.085))
    for i,filename,volume in events:
        add(bed,seconds(i),recorded(filename)*volume)
    # Use a filtered two-stroke road rumble under moving exterior frames only.
    t=np.arange(len(bed),dtype=float)/RATE
    for start,stop,level in ((0,.89,.035),(seconds(q["back"]+5),seconds(episode.at["crash"]),.028),
                             (seconds(q["rolled"]-8),seconds(q["rolled"]+42),.036),
                             (seconds(q["same"]),length,.026)):
        mask=np.clip((t-start)*7.,0.,1.)*np.clip((stop-t)*6.,0.,1.)
        motor=np.sin(math.tau*(47*t+2*np.sin(3*t)))+.31*np.sin(math.tau*102*t)
        bed+=((motor*mask)*level)[:,None]
    write_wav(output,bed,RATE)
    combined=work/"combined.wav"
    prepare_mix(output,OUTPUT/"voice.wav",combined,len(bed))
    exact=work/"audio.m4a"
    trim_audio(master(combined,None,work,length),exact,length)
    return exact


def render(episode,session):
    def stream():
        for start in range(0,episode.finish,96):
            frames=range(start,min(start+96,episode.finish))
            cast=episode.layers(frames,session)
            for i in frames:
                yield episode.paint(i,cast.get(i))
    with tempfile.TemporaryDirectory(dir=OUTPUT) as directory:
        work=Path(directory)
        out=work/"render.mp4"
        encode(out,audio(episode,work),stream(),DELIVERY,DELIVERY,FPS,scaling="lanczos")
        verify(out,DELIVERY,FPS,episode.finish)
        out.replace(OUTPUT/OUT_NAME)
        print(OUTPUT/OUT_NAME,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("stills","preview","render"))
    stage=parser.parse_args().stage
    story=json.loads((OUTPUT/"timing.json").read_text(encoding="utf-8"))
    episode=Episode(story,read_words(OUTPUT/"words.json",FPS))
    browser=os.environ.get("CHROME","C:/Program Files/Google/Chrome/Application/chrome.exe")
    print(story["duration"],{k:round(seconds(v),2) for k,v in episode.cues.items()},flush=True)
    with CanvasSession(browser,CAST) as browser_session:
        {"stills":review,"preview":mute_preview,"render":render}[stage](episode,browser_session)
