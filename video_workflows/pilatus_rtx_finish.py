"""Composite passenger, approved captions, and a frame-exact audio stream."""
import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parent.parent
WORK=ROOT/"renders/previews/pilatus-rtx"
APPROVED=ROOT/"renders/previews/motion-labs-vnext/pilatus-voice-first"
CAST=ROOT/"video_workflows/pilatus_passenger.js"
SIZE=(1080,1920)
FPS=30
INK="#142329"
CREAM="#F4EFE0"
GOLD="#F7C271"
BLUE="#B6E8E6"
GREEN="#C0D99A"
OUT="why-this-mountain-train-bites-the-track-sideways-rtx.mp4"
sys.path.insert(0,str(ROOT/"video_workflows/motion_labs_vnext"))
sys.path.insert(0,str(ROOT/"video_workflows/shorts_v2"))
from canvas_session import CanvasSession


def fonts(name,size):
    return ImageFont.truetype(f"C:/Windows/Fonts/{name}.ttf",size)


TITLE=fonts("segoeuib",61)
SUB=fonts("segoeuib",55)
TAG=fonts("segoeuib",36)
MARK=fonts("segoeuisl",33)


def ease(u):
    x=min(1.,max(0.,u))
    return x*x*(3-2*x)


def timecode(stamp):
    h,m,s,ms=map(int,re.split("[:,]",stamp))
    return round((h*3600+m*60+s+ms/1000)*FPS)


class Edit:
    def __init__(self,folder):
        self.folder=folder
        self.anchors=json.loads((folder/"anchors.json").read_text(encoding="utf-8"))
        raw=(APPROVED/"captions.srt").read_text(encoding="utf-8-sig").strip().split("\n\n")
        self.captions=[]
        for page in raw:
            _,time,text=page.splitlines()
            a,b=map(timecode,time.split(" --> "))
            self.captions.append((a,b,text))
        self.starts=[v[0] for v in self.captions]
        self.words=json.loads((APPROVED/"words.json").read_text(encoding="utf-8"))
        self.disc=round(next(w["start"] for w in self.words if w["word"].strip(",.").casefold()=="discs")*FPS)
        self.rail=round(next(w["start"] for w in self.words if w["word"].strip(",.").casefold()=="rails")*FPS)

    def pose(self,i):
        info=self.anchors[str(i)]
        foot=info.get("passenger_foot")
        if foot is None:
            return None
        tall=foot[1]-info["passenger_head"][1]
        t=(i-255)/FPS
        u=tall/145.
        sway=.13+.68*ease((i-268)/63)
        rail=info["rail"]
        elbow=(foot[0]-19*u,foot[1]-74*u)
        hold=ease((i-255)/18)
        hand=[a+(b-a)*hold for a,b in zip(elbow,rail[:2])]
        return {"origin":foot[:2],"unit":u,"t":t,"lean":sway,
                "tilt":-.05-.23*ease((i-287)/38)+.018*math.sin(t*2.1),"hand":hand,
                "blink":i in (276,277,320,321),"shocked":i>=315}

    def cast(self,selected):
        keys=[(i,self.pose(i)) for i in selected if "passenger_foot" in self.anchors[str(i)]]
        if not keys:
            return {}
        layers={}
        chrome="C:/Program Files/Google/Chrome/Application/chrome.exe"
        with CanvasSession(chrome,CAST) as browser:
            for start in range(0,len(keys),12):
                layers.update(browser.paint(keys[start:start+12],SIZE))
        return layers

    @staticmethod
    def pill(d,label,x,y,fg=CREAM,font=TAG):
        a,b,c,n=d.textbbox((x,y),label,font=font,anchor="mm")
        d.rounded_rectangle((a-19,b-11,c+19,n+11),radius=10,fill="#172A31")
        d.text((x,y),label,font=font,anchor="mm",fill=fg,stroke_width=1,stroke_fill=INK)

    def leader(self,d,label,pos,anchor,color=GOLD):
        if not anchor or not (48<anchor[0]<1020 and 235<anchor[1]<1400 and anchor[2]>0):
            self.pill(d,label,*pos,color)
            return
        x,y=pos
        ax,ay=anchor[:2]
        control=(x+(27 if ax>x else -27),y+(37 if ay>y else -38))
        d.line(((x,y),control,(ax,ay)),fill="#192B30",width=7,joint="curve")
        d.line(((x,y),control,(ax,ay)),fill=color,width=3,joint="curve")
        d.ellipse((ax-8,ay-8,ax+8,ay+8),fill=color,outline=INK,width=3)
        self.pill(d,label,x,y,color)

    def captions_at(self,d,i):
        pos=bisect_right(self.starts,i)-1
        if pos<0:
            return
        start,stop,text=self.captions[pos]
        if start<=i<stop:
            a,b,c,n=d.textbbox((510,1502),text,font=SUB,anchor="mm")
            d.rounded_rectangle((a-23,b-13,c+23,n+13),radius=14,fill="#14262D",outline="#2C4144",width=2)
            d.text((510,1502),text,font=SUB,anchor="mm",fill=CREAM,stroke_width=1,stroke_fill=INK)

    def render(self,i,layer=None,cover=False):
        with Image.open(self.folder/f"{i:04}.png") as picture:
            back=picture.convert("RGB")
        if back.size!=SIZE:
            back=back.resize(SIZE,Image.Resampling.LANCZOS)
        if layer:
            with layer.open() as art:
                back.paste(art,(layer.x,layer.y),art)
        d=ImageDraw.Draw(back)
        info=self.anchors[str(i)]
        d.text((510,165),"THE MOTION LAB",font=MARK,anchor="mm",fill=CREAM,stroke_width=2,stroke_fill=INK)
        if cover:
            self.pill(d,"WHY THIS TRAIN BITES",510,312,GOLD,TITLE)
            return back
        if i<90:
            self.pill(d,"THE TRAIN BITES",510,306,CREAM,TITLE)
        if 38<=i<131 or i>=1090:
            self.pill(d,"48% GRADE",234,1348,GOLD)
        if self.rail-10<=i<131:
            self.leader(d,"CENTER RACK",(731,1203),info.get("rack"),GOLD)
        if 131<=i<255:
            progress=ease((i-134)/90)
            points=info["route"]
            line=[(x,y) for x,y,z in points[:round(len(points)*progress)]
                  if z>0 and -30<x<1110 and 210<y<1400]
            if len(line)>1:
                d.line(line,fill="#3D321C",width=15,joint="curve")
                d.line(line,fill=GOLD,width=6,joint="curve")
                x,y=line[-1]
                d.ellipse((x-13,y-13,x+13,y+13),fill=GOLD,outline="#5E4232",width=4)
            if i<189:
                self.pill(d,"ALPNACHSTAD  440 m",518,1240,CREAM)
            elif i>=208:
                self.pill(d,"PILATUS KULM  2,073 m",520,342,CREAM)
        if 353<=i<770:
            self.pill(d,"TOP-MESH RACK",520,325,CREAM)
            if 387<=i<497:
                self.leader(d,"TOOTH CONTACT",(716,1202),info.get("mesh"))
            elif 578<=i<643:
                for j in range(3):
                    x=110+j*21+round(45*ease((i-578)/65))
                    y=606+j*46
                    d.line(((x,y),(x+112,y-28)),fill="#A5CBDE",width=4)
                    d.polygon(((x+112,y-28),(x+94,y-36),(x+99,y-14)),fill=BLUE)
            if i>=648:
                self.leader(d,"TEETH LOSE CONTACT",(585,1254),info.get("mesh"),"#FFD49B")
        if 791<=i<825:
            self.pill(d,"X-RAY",188,319,BLUE)
            if i>=809:
                self.leader(d,"CENTER RACK",(666,1200),info.get("rack"),BLUE)
        if 825<=i<1028:
            self.pill(d,"LOCHER SIDE MESH",520,326,CREAM)
            if i<self.disc+3:
                self.leader(d,"CENTER RACK",(736,589),info.get("rack"),GOLD)
            else:
                self.leader(d,"GUIDE DISCS",(511,1356),info.get("disc"),GREEN)
        self.captions_at(d,i)
        return back


def make_movie(edit,selected,size,output,mix=None,*,software=False):
    cast=edit.cast(selected)
    width,height=size
    command=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}","-r",str(FPS),"-i","-"]
    if mix:
        command.extend(("-i",str(mix),"-map","0:v:0","-map","1:a:0","-c:a","copy"))
    else:
        command.append("-an")
    encoder=("-c:v","libx264","-preset","fast","-crf","17","-threads","5") if software else (
             "-c:v","h264_nvenc","-gpu","0","-preset","p6","-tune","hq","-rc","vbr","-cq","17","-b:v","0")
    command.extend(("-vf",f"scale={width}:{height}:flags=lanczos:out_color_matrix=bt709,setsar=1",*encoder,
                    "-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709",
                    "-color_trc","bt709","-movflags","+faststart",str(output)))
    with subprocess.Popen(command,stdin=subprocess.PIPE) as child:
        for k,i in enumerate(selected):
            image=edit.render(i,cast.get(i))
            if size!=SIZE:
                image=image.resize(size,Image.Resampling.LANCZOS)
            child.stdin.write(image.tobytes())
            if k%150==0:
                print(f"Composite {k}/{len(selected)}",flush=True)
        child.stdin.close()
        if child.wait():
            raise RuntimeError("FFmpeg could not encode the picture sequence.")


def contact_sheet(edit,selected,output):
    cast=edit.cast(selected)
    width,height=216,384
    sheet=Image.new("RGB",(width*5,408*math.ceil(len(selected)/5)),INK)
    d=ImageDraw.Draw(sheet)
    for k,i in enumerate(selected):
        x,y=k%5*width,k//5*408
        d.text((x+7,y+6),f"{i/FPS:05.2f}s  /  {i:04}",fill=CREAM)
        sheet.paste(edit.render(i,cast.get(i)).resize((width,height),Image.Resampling.LANCZOS),(x,y+23))
    sheet.save(output,quality=94)


def check(output,active):
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(output)]))
    video,audio=info["streams"]
    assert video["codec_name"]=="h264" and (video["width"],video["height"])==SIZE
    assert video["avg_frame_rate"]=="30/1" and int(video["nb_frames"])==1191
    assert abs(float(video["duration"])-39.70)<.001
    assert audio["codec_name"]=="aac" and audio["channels"]==2 and audio["sample_rate"]=="48000"
    assert abs(float(audio["duration"])-float(video["duration"]))<.03
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(output),"-f","null","-"],check=True)
    def checksum(file):
        return subprocess.check_output(["ffmpeg","-v","error","-i",str(file),"-map","0:a:0",
                                        "-c","copy","-f","hash","-hash","SHA256","-"])
    assert checksum(output)==checksum(APPROVED/"preview.mp4")
    print("1191 NVIDIA picture frames · 39.70 seconds · source AAC hash matches · complete decode passed",flush=True)
    (WORK/"qa.json").write_text(json.dumps({"device":active,"frames":1191,"fps":30,"duration_sec":39.70,
                 "resolution":list(SIZE),"audio_unchanged":True,"encoded_with":"h264_nvenc","decode":"pass"},indent=2),encoding="utf-8")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder")
    p.add_argument("--preview",action="store_true")
    args=p.parse_args()
    folder=WORK/args.folder
    active=json.loads((folder/"gpu.json").read_text())
    if active!={"renderer":"NVIDIA GeForce RTX 4050 Laptop GPU","vendor":"NVIDIA Corporation","backend":"VULKAN","fallback":False}:
        raise ValueError("The picture files did not pass RTX-only device verification.")
    edit=Edit(folder)
    if args.preview:
        frames=sorted(map(int,edit.anchors))
        select=[i for i in frames if 0<=i<=41 or 291<=i<=326 or 786<=i<=823]
        make_movie(edit,select,(432,768),WORK/"motion-review.mp4")
        contact_sheet(edit,[0,36,78,130,175,255,310,390,630,786,805,823,870,955,1190],WORK/"motion-review.jpg")
        return
    result=WORK/OUT
    scratch=WORK/"encoding-rtx.mp4"
    make_movie(edit,list(range(1191)),SIZE,scratch,APPROVED/"preview.mp4")
    check(scratch,active)
    scratch.replace(result)
    edit.render(22,cover=True).save(WORK/"cover.png")
    shutil.copy2(APPROVED/"captions.srt",WORK/"captions.srt")
    contact_sheet(edit,[0,48,104,199,280,324,414,650,789,812,869,910,969,1101,1190],WORK/"encoded-review.jpg")
    print(result,flush=True)


if __name__=="__main__":
    main()
