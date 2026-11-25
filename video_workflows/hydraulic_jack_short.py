"""Render an original 2D/3D hydraulic jack explainer."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw
from onnxruntime import InferenceSession, SessionOptions
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "motion_labs_vnext"), str(ROOT / "shorts_v2")]
from mini3d import Stage
from layout import font
from render import encode, verify
from render_blueprint import trim_audio
from audio_vnext import VOICE_RATE, align, make_take
from short_audio import RATE, default_voice_assets, soundtrack, write_wav
from sound import add
from blueprint_foley import recorded
from master_audio import master, prepare_mix

FPS = 30
NATIVE = (540, 960)
DELIVERY = (1080, 1920)
OUTPUT = ROOT.parent / "renders" / "previews" / "motion-labs-hydraulic-jack"
SCRIPT = (
    ("hook", "One big push. The steel barely moves. How does a little jack lift that much weight?"),
    ("open", "Inside, the handle moves a narrow pump piston beside a much wider lifting piston."),
    ("refill", "On the way up, the pump draws oil in through a one-way valve. The load stays up."),
    ("lift", "Push down and that inlet shuts. Oil takes the other path and pushes under the wide piston."),
    ("proof", "The same pressure acts over more area, giving more lifting force. The trade is distance. The handle moves far. The weight rises a little."),
)
STORY_SCRIPT = (
    ("hold", "The handle came back up, but this steel block didn't drop. The jack held on to every bit of lift."),
    ("try", "Here's the test. Get the block to the yellow line. One full push moves the handle a long way, and the steel barely clears the first mark."),
    ("open", "At that rate, one stroke won't get it there. It can only work if every little lift adds to the last. So watch what happens when the handle comes back."),
    ("refill", "The small piston rises and draws in fresh oil. A steel ball seals the other passage, trapping oil beneath the wide piston. That's what holds the block."),
    ("lift", "Now the handle goes down again. The inlet shuts, the outlet opens, and another small shot of oil goes under the wide piston. The block climbs another step."),
    ("proof", "Watch the marks. The block climbs on each push and holds on every return. It finally reaches the line, a little at a time."),
)
INK = "#101C1E"
CREAM = "#F3EDDB"
MUTED = "#A6BDB4"
TEAL = "#67E5D1"
GOLD = "#FFC877"
STEEL = "#ABBCB9"
RED = "#B7432C"
PUMP = (-.83, 1.05, .45)
RAM = (.25, 1.23, .13)
RESERVOIR = (1.04, .83, .57)
PIVOT = (-.84, 1.37, .45)
INLET = ((1.04,.53,.57),(1.04,.32,.83),(-.83,.32,.83),(-.83,.67,.45))
OUTLET = ((-.83,.67,.45),(-.83,.49,.50),(.25,.49,.50),(.25,.71,.17))


def grip_points(piston):
    angle = .50 - .64 * piston
    tip = (PIVOT[0] - 1.30 * math.cos(angle), PIVOT[1] + 1.30 * math.sin(angle), PIVOT[2])
    inner = (tip[0] + .38 * math.cos(angle), tip[1] - .38 * math.sin(angle), tip[2])
    return angle, tip, inner


def ease(x):
    x = min(1, max(0, x))
    return x*x*(3-2*x)


def tube_mesh(stage, outer, inner, start, stop):
    points, normals = [], []
    for i in range(36):
        a, b = (start + (stop-start)*j/36 for j in (i,i+1))
        def pt(angle, radius, y):
            return radius*math.sin(angle), y, radius*math.cos(angle)
        for radius, n in ((outer, 1), (inner, -1)):
            lo, hi = pt(a,radius,-1), pt(a,radius,1)
            lr, hr = pt(b,radius,-1), pt(b,radius,1)
            points.extend((lo,lr,hr,lo,hr,hi))
            normals.extend(((n*math.sin((a+b)/2),0,n*math.cos((a+b)/2)),)*6)
        for y in (-1,1):
            lo, lr = pt(a,outer,y), pt(b,outer,y)
            hi, hr = pt(a,inner,y), pt(b,inner,y)
            points.extend((lo,lr,hr,lo,hr,hi))
            normals.extend(((0,y,0),)*6)
    for a, n in ((start,-1),(stop,1)):
        lo, lr = pt(a,inner,-1), pt(a,outer,-1)
        hi, hr = pt(a,inner,1), pt(a,outer,1)
        points.extend((lo,lr,hr,lo,hr,hi))
        normals.extend(((n*math.cos(a),0,-n*math.sin(a)),)*6)
    return stage.mesh(points, normals)


def rod(stage, start, stop, thickness, color):
    a,b = np.array(start),np.array(stop)
    x,y,z = b-a
    horizontal = math.hypot(x,z)
    stage.draw("box", (a+b)/2, (thickness,np.linalg.norm(b-a)/2,thickness), color,
               angle=math.atan2(x,z), pitch=math.atan2(horizontal,y), shine=.75)


def round_part(stage, x,y,z, radius,length,color):
    stage.draw("cylinder",(x,y,z),(radius,length/2,radius),color,shine=.68)
    for h in (y-length/2,y+length/2):
        stage.draw("cylinder",(x,h,z),(radius*1.01,.018,radius*1.01),color,shine=.52)
        stage.draw("sphere",(x,h,z),(radius,.018,radius),color,shine=.52)


def flow(draw, stage, points, t, color):
    xy = np.array([stage.project(point) for point in points])*2
    distances = np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
    path = [tuple(v) for v in xy]
    draw.line(path, fill="#1B3D3C", width=19, joint="curve")
    draw.line(path, fill=color, width=8, joint="curve")
    for phase in (.02,.29,.56,.83):
        at = ((t*.68+phase)%1)*distances[-1]
        x,y = [np.interp(at,distances,xy[:, axis]) for axis in (0,1)]
        draw.ellipse((x-7,y-7,x+7,y+7),fill=CREAM)


def piece(draw, name, pos, size, color=CREAM, face="segoeuib.ttf", anchor="mm"):
    draw.text(pos,name,fill=color,font=font(face,size),anchor=anchor,stroke_width=2,stroke_fill=INK)


def leader(draw, stage, target, y, text, color):
    x2,y2 = np.array(stage.project(target))*2
    x = 104 if x2<540 else 945
    corner = min(x+33,x2-14) if x2>x else max(x-33,x2+14)
    draw.line(((x,y+15),(corner,y+15),(x2,y2)),fill=color,width=3)
    draw.ellipse((x2-6,y2-6,x2+6,y2+6),fill=color)
    piece(draw,text,(x,y),33,color,anchor="lm" if x<540 else "rm")


def state(name,u):
    if name=="hold":
        return .96*(1-ease((u+.01)/.42)),.09
    if name in ("hook","try"):
        return .96*ease(u/.62),.09*ease(u/.62)
    if name=="open":
        return .96,.09
    if name=="refill":
        return .96*(1-ease(u/.77)),.09
    if name=="lift":
        k=ease(u/.74)
        return .96*k,.09+.11*k
    # Three complete pump cycles. The load only moves on the pressure stroke.
    count=min(3,u*3.45)
    whole=int(count)
    phase=count-whole
    refill=phase<.55
    piston=.96*(1-ease(phase/.55)) if refill else .96*ease((phase-.55)/.45)
    return piston,.20+.073*(whole+(0 if refill else piston/.96))


class JackPicture:
    def __init__(self, story, captions, storytelling=False):
        self.beats=story["beats"]
        self.captions=captions
        self.storytelling=storytelling
        self.stage=Stage(NATIVE)
        self.shell=tube_mesh(self.stage,.68,.61,0,math.tau)
        self.cut=tube_mesh(self.stage,.68,.61,math.radians(101),math.radians(291))
        self.cylinder=tube_mesh(self.stage,.38,.32,math.radians(105),math.radians(285))
        self.valve=tube_mesh(self.stage,.20,.16,math.radians(102),math.radians(290))

    def begin_stage(self, extent):
        s=self.stage
        focus=(-.47,1.35,0)
        s.begin((3.0-extent*2.0,3.0-extent*.39,7.7),focus,7.05-extent*.66,
                "#152B2B","#54736B",(-.48,.76,.52))

    def draw_load(self, rise):
        s=self.stage
        load_y=2.41+rise
        s.draw("box",(.26,load_y,.12),(.80,.32,.49),"#697F78",shine=.57)
        s.draw("box",(.26,load_y+.327,.12),(.795,.014,.48),"#9DAC96",shine=.57)
        s.draw("box",(.26,load_y-.31,.622),(.78,.028,.017),"#2C4241",shine=.57)
        for x in (-.38,.90):
            s.draw("box",(x,load_y+.33,.12),(.035,.013,.417),"#B6A270",shine=.57)

    def draw_fixture_base(self):
        s=self.stage
        s.draw("box",(0,-.31,0),(8,.27,10),"#78877A",shine=.57)

    def draw_check_valves(self, phase):
        s=self.stage
        for x,y,z,valve in ((-.40,.32,.83,"refill"),(-.38,.49,.50,"lift")):
            s.draw("box",(x-.064,y,z),(.017,.12,.082),"#657D73",shine=.57)
            ball=x+.084 if valve==phase else x
            s.draw("sphere",(ball,y,z),(.072,.072,.072),STEEL,shine=.8)

    def geometry(self, opened, piston, rise, extent, phase):
        self.begin_stage(extent)
        s=self.stage
        box=lambda pos,sz,col: s.draw("box",pos,sz,col,shine=.57)
        self.draw_fixture_base()
        # Workshop mat with quiet seam and shallow tray below the mechanism.
        box((.05,-.055,.22),(1.73,.035,1.23),"#304443")
        for x in (-1.67,1.77):
            box((x,-.017,.22),(.015,.010,1.21),"#8C9A86")
        box((.12,.16,.20),(1.23,.14,.70),"#384C4B")
        box((.12,.30,.20),(1.22,.035,.69),"#6F7F74")
        if not opened:
            s.draw(self.shell,(RAM[0],1.00,.13),(1,.72,1),RED,shine=.88)
            round_part(s,RAM[0],1.71,.13,.66,.08,"#9E422F")
            box((.17,1.06,.805),(.26,.14,.017),"#BDAB88")
            for i in range(6):
                box((-.003+i*.069,1.03,.826),(.014,.05,.008),"#6A4B3B")
        else:
            s.draw(self.cut,(RAM[0],1.00,.13),(1,.72,1),RED,shine=.67)
            s.draw(self.cylinder,(RAM[0],1.02,.13),(1,.70,1),"#5D7773",shine=.58)
            round_part(s,RESERVOIR[0],.69,RESERVOIR[2],.20,.65,"#3C8880")
            round_part(s,RAM[0],.62+rise/2,.14,.287,.58+rise,"#286D64")
            for path in (INLET,OUTLET):
                for a,b in zip(path,path[1:]):
                    rod(s,a,b,.052,"#385F5C")
            self.draw_check_valves(phase)
        # The plunger and lever drive one coordinate. The ram and test load share another.
        round_part(s,RAM[0],1.20+rise,.13,.287,.50,"#99AFAA")
        round_part(s,RAM[0],1.65+rise,.13,.183,.63,STEEL)
        round_part(s,RAM[0],2.01+rise,.13,.33,.11,"#87988D")
        for offset in (-.2,-.10,0,.10,.20):
            box((RAM[0]+offset,2.07+rise,.13),(.028,.018,.24),"#A0AEA2")
        round_part(s,PUMP[0],.83,PUMP[2],.21,.94,"#738F83") if not opened else s.draw(
            self.valve,(PUMP[0],.83,PUMP[2]),(1,.47,1),"#69867D",shine=.59)
        round_part(s,PUMP[0],1.22-.24*piston,PUMP[2],.132,.38,STEEL)
        self.draw_load(rise)
        angle,arm_end,grip=grip_points(piston)
        rod(s,PIVOT,arm_end,.056,"#859B94")
        self.draw_grip(grip,arm_end)
        knuckle=(PIVOT[0]-.26*math.cos(angle),PIVOT[1]+.26*math.sin(angle),PIVOT[2])
        rod(s,knuckle,(PUMP[0],1.40-.24*piston,PUMP[2]),.052,"#728D80")
        s.draw("sphere",PIVOT,(.145,.145,.145),"#555D4C")
        return s.image()

    def draw_grip(self, grip, tip):
        rod(self.stage,grip,tip,.092,"#7D3E32")

    def frame(self, index):
        beat_id=max(i for i,b in enumerate(self.beats) if b["frame"]<=index)
        beat=self.beats[beat_id]
        u=(index-beat["frame"])/max(1,beat["stop"]-beat["frame"]-1)
        name=beat["id"]
        piston,rise=state(name,u)
        intro=name in ("hook","hold","try")
        extent=ease(u) if name=="open" else 0 if intro else 1 if name!="proof" else 1-.36*ease(u)
        proof=name=="proof"
        phase=name if name in ("refill","lift") else None
        if proof and u*3.45 < 3:
            phase="refill" if (u*3.45)%1<.55 else "lift"
        closed=self.geometry(False,piston,rise,extent,phase) if intro or name=="open" else None
        if not intro:
            scene=self.geometry(True,piston,rise,extent,phase)
            if name=="open":
                # The two passes use the same camera and pose.
                blend=ease((u-.09)/.64)
                scene=Image.blend(closed,scene,blend)
        else:
            scene=closed
        image=scene.resize(DELIVERY,Image.Resampling.LANCZOS)
        d=ImageDraw.Draw(image)
        piece(d,"THE MOTION LABS",(86,148),28,MUTED,anchor="lm")
        if name=="hold":
            piece(d,"WHY DOESN’T IT DROP?",(84,260),66,CREAM,anchor="lm")
        elif name=="try":
            piece(d,"FIRST STROKE",(84,260),64,CREAM,anchor="lm")
        elif name=="hook":
            piece(d,"BIG PUSH.",(84,242),87,CREAM,anchor="lm")
            piece(d,"TINY LIFT.",(84,337),87,GOLD,anchor="lm")
        elif name=="open" and u>.76 and not self.storytelling:
            leader(d,self.stage,(-.83,1.13,.66),1240,"PUMP PISTON",TEAL)
            leader(d,self.stage,(.25,1.69,.36),570,"LIFTING PISTON",GOLD)
        elif name in ("refill","lift"):
            refilling=name=="refill"
            route=INLET if refilling else OUTLET
            ink=TEAL if refilling else GOLD
            if (.05 < u < .77 if self.storytelling else u > .11):
                flow(d,self.stage,route,index/FPS,ink)
            if self.storytelling and refilling and u>.35:
                piece(d,"OIL TRAPPED BELOW",(86,262),61,GOLD,anchor="lm")
                leader(d,self.stage,(-.38,.49,.50),1323,"OUTLET SEALED",GOLD)
            else:
                piece(d,"OIL IN" if refilling else "OIL UNDER THE RAM",(86,262),62,ink,anchor="lm")
                point=(-.40,.32,.83) if refilling else (-.38,.49,.50)
                leader(d,self.stage,point,1310,"ONE-WAY VALVE",ink)
        elif proof:
            if self.storytelling:
                reached=rise>=.40
                title="AT THE LINE" if reached else "LIFTS" if phase=="lift" else "HOLDS"
                piece(d,title,(86,265),68,GOLD if reached else TEAL,anchor="lm")
            else:
                piece(d,"MORE FORCE",(86,253),61,GOLD,anchor="lm")
                piece(d,"LESS TRAVEL",(86,324),59,TEAL,anchor="lm")
                x,y=np.array(self.stage.project((1.10,2.07+rise,.61)))*2
                _,baseline=np.array(self.stage.project((1.10,2.27,.61)))*2
                ruler=min(1000,x+47)
                d.line(((ruler-17,baseline),(ruler+17,baseline)),fill=MUTED,width=4)
                d.line(((ruler-17,y),(ruler+17,y)),fill=GOLD,width=5)
                d.line(((ruler,y),(ruler,baseline)),fill=GOLD,width=4)
        if self.storytelling:
            dashes=((.00,MUTED),(.09,MUTED),(.40,GOLD))
            x,_=np.array(self.stage.project((.99,2.12,.63)))*2
            ruler=min(988,x+45)
            for height,color in dashes:
                _,y=np.array(self.stage.project((.99,2.12+height,.63)))*2
                d.line(((ruler-27,y),(ruler+17,y)),fill=color,width=4)
            _,y=np.array(self.stage.project((.99,2.12+rise,.63)))*2
            d.polygon(((ruler-31,y),(ruler-47,y-8),(ruler-47,y+8)),fill=TEAL)
        words,active=self.captions.caption(index)
        if words:
            message=" ".join(words)
            piece(d,message,(540,1455),58,CREAM)
        return image


def build(args):
    output=OUTPUT.with_name("motion-labs-hydraulic-jack-story") if args.storytelling else OUTPUT
    script=STORY_SCRIPT if args.storytelling else SCRIPT
    story={"id":"hydraulic-jack","audio":{"voice":"am_michael:0.65,bm_daniel:0.35","speed":1.05,
           "bgm_db":-26,"tail_pad_sec":.10},"beats":[
               {"id":slug,"narration":text,"min_visual_sec":0,"pad_after_sec":.17} for slug,text in script
           ]}
    output.mkdir(parents=True,exist_ok=True)
    timing=output/"timing.json"
    if args.reuse:
        locked=json.loads(timing.read_text(encoding="utf-8"))
    else:
        assets=args.voice_assets
        opt=SessionOptions()
        opt.intra_op_num_threads=4
        session=InferenceSession(str(assets/"kokoro-v1.0.int8.onnx"),opt,providers=["CPUExecutionProvider"])
        engine=Kokoro.from_session(session,str(assets/"voices-v1.0.bin"))
        locked,samples=make_take(story,engine)
        print([(b["id"],b["frame"],b["stop"]) for b in locked["beats"]],flush=True)
        write_wav(output/"voice.wav",samples,VOICE_RATE)
        timing.write_text(json.dumps(locked,indent=2),encoding="utf-8")
    from audio_vnext import Captions
    from narration import read_words
    if (output/"words.json").exists() and args.reuse:
        captions=Captions(read_words(output/"words.json",FPS),locked)
    elif not args.stills:
        captions,_=align(locked,output,args.whisper_model)
    else:
        captions=Captions([],locked)
    picture=JackPicture(locked,captions,args.storytelling)
    frames=sorted({0,30,*[(b["frame"]+b["stop"])//2 for b in locked["beats"]],locked["count"]-1})
    sheet=Image.new("RGB",(4*270,math.ceil(len(frames)/4)*480),INK)
    for i,frame in enumerate(frames):
        thumb=picture.frame(frame).resize((270,480),Image.Resampling.LANCZOS)
        sheet.paste(thumb,(i%4*270,i//4*480))
    sheet.save(output/"contact-sheet.jpg",quality=93)
    if args.stills:
        return
    with tempfile.TemporaryDirectory(dir=output) as scratch_name:
        scratch=Path(scratch_name)
        score=scratch/"score.wav"
        soundtrack({"id":"fiber-bend","duration":locked["duration"]},score,())
        import wave
        with wave.open(str(score),"rb") as raw:
            backing=np.frombuffer(raw.readframes(raw.getnframes()),dtype="<i2").reshape(-1,2).astype(float)/32768
        backing*=.28
        beats={beat["id"]:beat for beat in locked["beats"]}
        for beat,fraction,kit,gain in (
            ("hold",.20,"mechanical/mechanical-switch-light.wav",.055),
            ("try" if args.storytelling else "hook",.30,"mechanical/mechanical-latch-light.wav",.10),
            ("open",.36,"whooshes/whoosh-fast-soft.wav",.075),
            ("refill",.25,"mechanical/mechanical-switch-light.wav",.065),
            ("lift",.32,"mechanical/mechanical-latch-light.wav",.095),
            ("proof",.27,"mechanical/mechanical-latch-light.wav",.08),
            ("proof",.56,"mechanical/mechanical-latch-light.wav",.08),
            ("proof",.85,"mechanical/mechanical-latch-light.wav",.09),
        ):
            if beat not in beats:
                continue
            b=beats[beat]
            at=(b["frame"]+(b["stop"]-b["frame"])*fraction)/FPS
            add(backing,at,recorded(kit)*gain)
        write_wav(score,backing,RATE)
        combined=scratch/"combined.wav"
        prepare_mix(score,output/"voice.wav",combined,len(backing))
        audio=scratch/"exact.m4a"
        trim_audio(master(combined,None,scratch,locked["duration"]),audio,locked["duration"])
        filename="why-the-jack-doesnt-drop.mp4" if args.storytelling else "why-a-tiny-jack-can-lift-so-much.mp4"
        out=output/filename
        encode(out,audio,(picture.frame(i) for i in range(locked["count"])),DELIVERY,DELIVERY,FPS)
        verify(out,DELIVERY,FPS,locked["count"])
        print(out,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse",action="store_true")
    parser.add_argument("--stills",action="store_true")
    parser.add_argument("--storytelling",action="store_true")
    parser.add_argument("--voice-assets",type=Path,default=default_voice_assets())
    parser.add_argument("--whisper-model",default="small.en")
    build(parser.parse_args())
