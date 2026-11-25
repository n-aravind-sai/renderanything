"""Render the Motion Labs 16:9 Pixel Cutaway companion to the toothbrush Short."""

import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import tempfile
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from electric_toothbrush import arc_arrow, bristles, circle, gear, point, sound_window, tooth
from electric_toothbrush_pixel_cutaway import BATTERY, CRANK, HEAD, MOTOR, PINION, REST_ANGLE, diagram, rotor, shell_image
from blueprint_audio import BlueprintCaptions, reconcile, srt_time
from layout import fit_text, font
from master_audio import master
from narration import read_words, transcribe
from pixel_cutaway_beats import SpeedRamp, ease, outlined_caption
from render import encode, verify
from short_audio import cue_sound, default_voice_assets, narrate, write_wav
from sound import RATE, TAU, add

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent / "renders/previews/pixel-cutaway/electric-toothbrush-long"
STORY = ROOT / "stories/electric-toothbrush-long-form.json"
SIZE = (640, 360)
FPS = 30
STAGE = (22, 69, 408, 307)
PANEL = (424, 69, 617, 307)
CENTER = (214, 187)
INK = "#152a35"
MUTED = "#364b50"
PAPER = "#fff6dd"
EDGE = "#74968b"
SEAFOAM = "#078d76"
TEAL = "#0d6d76"
AMBER = "#a05619"
TERRACOTTA = "#a94f3b"
GOLD = "#f8bb5a"
PINK = "#df5280"
FOCUS_TAG = "#fff2c4"
BRUSH_PHASE = .62
MAIN_OFFSET = 13
CLOSE_RATE = 1 / 10

# Time, world-space camera center, zoom, and mechanism playback rate.
# Carry the slowed rate across close-up pans. Pull back before returning to 1x.
WIDE = (136, 273, .75, 1)
OPEN = (136, 274, .76, 1)
OUTSIDE_CLOSE = (155, 214, 1.12, CLOSE_RATE)
BATTERY_CLOSE = (*BATTERY, 3.12, CLOSE_RATE)
SHAFT_CLOSE = (117, 293, 2.9, CLOSE_RATE)
MOTOR_CLOSE = (*MOTOR, 3.35, CLOSE_RATE)
PINION_CLOSE = (*PINION, 4.25, CLOSE_RATE)
GEAR_CLOSE = (*CRANK, 3.4, CLOSE_RATE)
MESH_CLOSE = (117, 242, 2.25, CLOSE_RATE)
ROCKER_CLOSE = (138, 210, 2.2, CLOSE_RATE)
HEAD_CLOSE = (*HEAD, 2.35, CLOSE_RATE)
DRIVE_CLOSE = (138, 242, 1.0, CLOSE_RATE)
VIEWS = (
    (0, *OPEN), (4.55, *OPEN), (6.25, *OUTSIDE_CLOSE), (11.75, *OUTSIDE_CLOSE),
    (13.25, *WIDE), (15.20, *WIDE), (16.57, *BATTERY_CLOSE), (18.27, *BATTERY_CLOSE),
    (19.24, *WIDE), (19.95, *WIDE), (21.40, *SHAFT_CLOSE), (27.70, *SHAFT_CLOSE),
    (29.32, *WIDE), (30.3, *WIDE), (32.0, *MOTOR_CLOSE), (43.9, *MOTOR_CLOSE),
    (45.45, *WIDE), (47.15, *WIDE), (48.65, *PINION_CLOSE), (51.05, *PINION_CLOSE),
    (52.36, *GEAR_CLOSE), (52.86, *GEAR_CLOSE), (54.0, *MESH_CLOSE), (61.70, *MESH_CLOSE),
    (63.25, *WIDE), (64.1, *WIDE), (66.0, *GEAR_CLOSE), (78.32, *GEAR_CLOSE),
    (80.05, *WIDE), (82.8, *WIDE), (84.65, *ROCKER_CLOSE), (96.0, *ROCKER_CLOSE),
    (97.5, *HEAD_CLOSE), (100.4, *HEAD_CLOSE), (102.0, *WIDE), (103.0, *WIDE), (159.8, *WIDE),
    (162.4, *DRIVE_CLOSE), (165.5, *DRIVE_CLOSE), (167.6, *WIDE),
    (173.7, *WIDE), (175.6, *DRIVE_CLOSE), (181.4, *DRIVE_CLOSE),
    (184.0, *WIDE), (225, *WIDE),
)

# Macro shots expose one component. Wide X-ray shots retain the already explained parts.
XRAY_START, XRAY_READY = 12.08, 14.45
DETAIL_SHOTS = (
    (15.80, 18.83, "battery"), (20.48, 28.78, "shaft"),
    (30.93, 44.85, "motor"), (47.75, 51.65, "pinion"),
    (51.85, 53.20, "gear"), (53.60, 62.68, "mesh"),
    (65.0, 79.26, "pin"), (83.65, 96.48, "rocker"),
    (96.48, 101.58, "head"),
)
EXPLAINED_AT = {
    "battery": 18.20, "shaft": 27.68, "motor": 43.86, "mesh": 61.59,
    "pin": 78.18, "rocker": 96.48, "head": 99.7,
}
CONTEXT_ORDER = ("battery", "shaft", "motor", "mesh", "pin", "head", "rocker")
FOCAL_BOUNDS = {
    "battery": (91, 357, 143, 407), "shaft": (109, 259, 125, 324),
    "motor": (91, 296, 143, 348), "pinion": (100, 246, 134, 280),
    "gear": (89, 197, 145, 253), "mesh": (89, 197, 145, 280),
    "pin": (89, 197, 145, 253), "rocker": (72, 166, 181, 264),
    "head": (132, 135, 213, 216),
}
DETAIL_NOTES = {
    "battery": ("BATTERY", "Supplies electrical energy."),
    "shaft": ("DRIVE SHAFT", "Carries the rotation into the neck."),
    "motor": ("ROTOR", "Follow the bright mark on the part that turns."),
    "pinion": ("SMALL GEAR", "The motor drives this gear."),
    "gear": ("LARGE GEAR", "This gear turns in the opposite direction."),
    "mesh": ("TEETH IN CONTACT", "The gears touch at a single transfer point."),
    "pin": ("OFF-CENTER PIN", "The bright pin circles the darker fixed center."),
    "rocker": ("SLOTTED ROCKER", "The pin slides in the slot while it pushes the arm sideways."),
    "head": ("BRUSH HEAD", "The head turns with the rocking lever."),
}


PANELS = (
    ("Same brush.\nTwo motions.", "ROTATING MOTOR", "ROCKING HEAD",
     "Follow the pink tuft. It changes direction at both ends of its swing."),
    ("From battery\nto shaft", "BATTERY", "MOTOR SHAFT",
     "The motor supplies rotation. The shaft carries it into the neck."),
    ("The middle\nturns", "FIXED HOUSING", "TURNING ROTOR",
     "Watch the bright mark complete a full turn in the same direction."),
    ("The teeth\npass along spin", "SMALL GEAR", "LARGE GEAR",
     "At their contact the teeth move together. The gears rotate in opposite directions."),
    ("Two dots.\nOne orbit.", "GEAR CENTER", "OFF-CENTER PIN",
     "The center stays put. The pin travels around it."),
    ("A slot turns\nspin into swing", "PIN SLIDES", "ROCKER PIVOTS",
     "The slot lets the pin slide along it. The sideways component turns the rocker."),
    ("Same spin.\nDifferent result.", "CENTERED PIN", "OFF-CENTER PIN",
     "Keep the gears turning at the same rate. Move only the pin."),
    ("Change the\npin offset", "SMALL OFFSET", "LARGER OFFSET",
     "The pivot stays put. A bigger pin orbit makes a wider brush swing in this model."),
    ("One connected\ndrive", "INPUT: SPIN", "OUTPUT: ROCK",
     "Trace the battery, rotor, gears, pin, slot, and the pink tuft in one view."),
    ("Same arc.\nNew tempo.", "OUTPUT ANGLE", "PLAYBACK RATE",
     "Playback changes how fast the brush completes each swing. Its turning points stay put."),
    ("At the bristle\ntips", "ILLUSTRATED SCRUB", "REPEATED PASSES",
     "The bristles sweep the surface each time the head reverses."),
    ("Three marks\ntell the story", "BLUE AND GOLD: SPIN", "PINK: BACK AND FORTH",
     "The off-center pin and the slot connect the two kinds of motion."),
)


def f(name, size):
    return font(name, size)


def time_in(at, a, b):
    return ease((at - a) / (b - a))


def draw_text(draw, xy, value, size=15, fill=INK, *, anchor="lt", face="segoeuib.ttf", limit=550):
    typeface, _ = fit_text(value, face, size, anchor, limit, size * 2)
    draw.text(xy, value, font=typeface, fill=fill, anchor=anchor)


def pill(draw, x, y, value, color, fill, width=None):
    typeface = f("consolab.ttf",11)
    width = width or round(typeface.getlength(value)) + 16
    draw.rounded_rectangle((x, y, x + width, y + 20), 6, fill=fill)
    draw_text(draw, (x + width / 2, y + 5), value, 11, color, anchor="mt",
              face="consolab.ttf", limit=width-10)
    return width


def wrap(draw, at, value, width, size=13, color=MUTED):
    typeface = f("segoeui.ttf", size)
    x, y = at
    line = ""
    for word in value.split():
        test = f"{line} {word}".strip()
        if line and typeface.getlength(test) > width:
            draw.text((x, y), line, font=typeface, fill=color, anchor="lt")
            y += size + 5
            line = word
        else:
            line = test
    if line:
        draw.text((x, y), line, font=typeface, fill=color, anchor="lt")


def background():
    """A sunlit, tiled sink setting drawn on the native landscape grid."""
    plate = Image.new("RGB",SIZE)
    draw = ImageDraw.Draw(plate)
    for y in range(SIZE[1]):
        u = y / (SIZE[1]-1)
        color = (round(252-30*u),round(239-22*u),round(196-5*u))
        draw.line((0,y,640,y),fill=color)
    for x in range(-20,650,48):
        draw.line((x,12,x,302), fill="#dcc99e", width=1)
    for y in range(16,320,31):
        draw.line((0,y,640,y), fill="#dcc99e", width=1)
    draw.polygon(((296,0),(527,0),(630,301),(449,301)), fill="#f4e3b5")
    for x in (338,392,446):
        draw.line((x,0,x+134,301),fill="#faedcb",width=2)
    draw.rectangle((0,309,640,360), fill="#b9d6c1")
    draw.line((0,309,640,309),fill="#628e80",width=3)
    draw.line((0,314,640,314),fill="#d5e9cd",width=2)
    draw.rectangle((0,332,640,360), fill="#365b54")
    draw.line((0,331,640,331),fill="#6a9784",width=1)
    return plate


def transform(source, x, y, zoom):
    k = 1 / zoom
    a = (k, 0, x - CENTER[0]*k, 0, k, y - CENTER[1]*k)
    return source.transform(SIZE,Image.Transform.AFFINE,a,Image.Resampling.NEAREST)


def camera(at):
    for (start,x,y,zoom,_),(end,nx,ny,nz,_) in zip(VIEWS,VIEWS[1:]):
        if at <= end:
            w = time_in(at,start,end)
            return (x+(nx-x)*w,y+(ny-y)*w,zoom+(nz-zoom)*w)
    return VIEWS[-1][1:4]


def pointer(draw, xy, target, label, color, background_color, from_right):
    width = round(f("consolab.ttf",11).getlength(label))+16
    edge = xy[0] if from_right else xy[0]+width
    draw.line((target,(edge,target[1]),(edge,xy[1]+10)),fill=color,width=2)
    draw.ellipse((target[0]-2,target[1]-2,target[0]+2,target[1]+2),fill=color)
    pill(draw,*xy,label,color,background_color,width)


def pinpoint(stage_pose, obj):
    x,y,zoom = stage_pose
    return (round(CENTER[0]+(obj[0]-x)*zoom), round(CENTER[1]+(obj[1]-y)*zoom))


def detail_at(at):
    for start,end,part in DETAIL_SHOTS:
        if start <= at < end:
            opacity=min(time_in(at,start,start+.55),time_in(at,end,end-.57))
            return part,opacity
    return None,0


def shown_parts(at):
    return tuple(name for name in CONTEXT_ORDER if at >= EXPLAINED_AT[name])


def make_xray_shell():
    alpha=shell_image(0).getchannel("A")
    silhouette=Image.new("RGBA",alpha.size,"#b1d9cf")
    silhouette.putalpha(alpha.point(lambda value: round(value*.82)))
    border=ImageChops.subtract(alpha.filter(ImageFilter.MaxFilter(3)),alpha)
    contour=Image.new("RGBA",alpha.size,"#2f7975")
    contour.putalpha(border)
    silhouette.alpha_composite(contour)
    draw=ImageDraw.Draw(silhouette)
    draw.rounded_rectangle((84,292,150,414),24,outline="#89b9ac",width=2)
    draw.line(((116,298),(116,238),(143,213),(155,199)),fill="#87b5a6",width=2)
    draw.ellipse((140,143,202,205),outline="#8ab6a6",width=2)
    return silhouette


def xray_in_context(base, at, angle, pin, axis, swing):
    layer=base.copy()
    revealed=shown_parts(at)
    if "battery" in revealed and "motor" in revealed:
        draw=ImageDraw.Draw(layer)
        draw.line(((137,385),(149,385),(149,337),(140,337)),fill="#45abab",width=3)
        draw.line(((117,358),(117,346)),fill="#cc9d49",width=3)
    for part in revealed:
        if part=="mesh" and "pin" in revealed:
            layer.alpha_composite(focused_part("pinion",angle,pin,axis,swing))
        else:
            layer.alpha_composite(focused_part(part,angle,pin,axis,swing))
    return layer


def fit_detail(pose, part):
    x, y, zoom = pose
    left,top,right,bottom = FOCAL_BOUNDS[part]
    sx,sy = CENTER
    a,b,c,d = STAGE
    pad=13
    zoom = min(zoom,(c-a-2*pad)/(right-left),(d-b-2*pad)/(bottom-top))
    x = max(right-(c-pad-sx)/zoom,min(x,left+(sx-a-pad)/zoom))
    y = max(bottom-(d-pad-sy)/zoom,min(y,top+(sy-b-pad)/zoom))
    return x,y,zoom


def stage_margin(pose, part):
    x0,y0=pinpoint(pose,FOCAL_BOUNDS[part][:2])
    x1,y1=pinpoint(pose,FOCAL_BOUNDS[part][2:])
    left,top,right,bottom=STAGE
    return min(x0-left,y0-top,right-x1,bottom-y1)


def detail_pose(pose, part, opacity):
    target=fit_detail(pose,part)
    return tuple(a+(b-a)*opacity for a,b in zip(pose,target))


def focused_part(part, angle, pin, axis, swing):
    canvas=Image.new("RGBA",(360,640))
    draw=ImageDraw.Draw(canvas)
    if part=="battery":
        x,y=BATTERY
        draw.rounded_rectangle((x-23,y-20,x+23,y+20),8,fill="#39cd9f",outline=INK,width=2)
        draw.rectangle((x-7,y-25,x+7,y-20),fill=GOLD,outline=INK)
        draw.line((x-6,y,x+6,y),fill=PAPER,width=2)
        draw.line((x,y-6,x,y+6),fill=PAPER,width=2)
    elif part=="shaft":
        draw.rounded_rectangle((111,261,123,323),4,fill="#69dcff",outline=INK,width=2)
        for y in range(269,319,9):
            x=117+3*math.sin(angle+y*.1)
            draw.line((x-2,y+2,x+2,y-2),fill=PAPER,width=1)
    elif part=="motor":
        rotor(draw,-angle*1.8,0)
    elif part in ("pinion","gear","mesh","pin"):
        if part in ("pinion","mesh"):
            gear(draw,PINION,16,10,-angle*1.8,"#69dcff")
        if part in ("gear","mesh","pin"):
            gear(draw,CRANK,27,18,angle,"#e887a2")
        if part=="pin":
            draw.ellipse((CRANK[0]-MAIN_OFFSET,CRANK[1]-MAIN_OFFSET,
                          CRANK[0]+MAIN_OFFSET,CRANK[1]+MAIN_OFFSET),outline=GOLD,width=1)
            circle(draw,CRANK,3,INK)
            circle(draw,pin,5,GOLD,INK)
    elif part=="rocker":
        draw.line((HEAD,point(HEAD,94,axis)),fill=INK,width=15)
        draw.line((HEAD,point(HEAD,94,axis)),fill="#b0d569",width=11)
        draw.line((point(HEAD,57,axis),point(HEAD,94,axis)),fill="#1b4548",width=5)
        circle(draw,pin,5,GOLD,INK)
        circle(draw,HEAD,8,"#33738d","#69dcff",2)
    elif part=="head":
        bristles(draw,HEAD,.78,swing)
    return canvas


def tiny_rota(draw, origin, pivot, phase, offset):
    pin = point(origin,offset,phase)
    axis = math.atan2(pin[1]-pivot[1],pin[0]-pivot[0])
    circle(draw,origin,24,"#e9bfa9",TERRACOTTA,width=2)
    if offset:
        draw.ellipse((origin[0]-offset,origin[1]-offset,origin[0]+offset,origin[1]+offset),
                     outline=AMBER, width=1)
    circle(draw, origin, 3, INK)
    circle(draw,pivot,11,"#cce0b7",SEAFOAM,width=2)
    draw.line((pivot,point(pivot,97,axis)),fill=INK,width=14)
    draw.line((pivot,point(pivot,97,axis)),fill="#a6ca64",width=10)
    draw.line((point(pivot,48,axis),point(pivot,94,axis)),fill=INK,width=4)
    circle(draw,pin,5,GOLD,INK)
    circle(draw,pivot,5,"#3a9b84",INK)
    extent = math.degrees(math.asin(offset / (pivot[0] - origin[0])))
    if extent > 0:
        draw.arc((pivot[0]-33,pivot[1]-33,pivot[0]+33,pivot[1]+33),
                 -extent,extent,fill=TERRACOTTA,width=3)
        for sign in (-1,1):
            endpoint = point(pivot,33,math.radians(extent*sign))
            circle(draw,endpoint,2,TERRACOTTA)


def speed_wave(draw, phase, offsets):
    left, top, right, bottom = 440, 210, 601, 255
    draw.rounded_rectangle((left,top,right,bottom),8,fill="#d9e5cf",outline="#98b3a2")
    mid = (top + bottom) / 2
    draw.line((left+5,mid,right-5,mid),fill="#a5b9a2")
    phase %= TAU
    compare = len(offsets) == 2
    for offset, hue in zip(offsets, (TERRACOTTA, TEAL)):
        def sample(angle):
            if compare:
                pin = point((0,0),offset,angle)
                direction = math.atan2(pin[1],pin[0]-72)
                return direction - math.copysign(math.pi,direction)
            pin = point(CRANK,offset,angle)
            return math.atan2(pin[1]-HEAD[1],pin[0]-HEAD[0]) - REST_ANGLE
        points = [(left+7 + i*(right-left-14)/90, mid + 68*sample(i*TAU/90)) for i in range(91)]
        draw.line(points,fill=hue,width=2)
        px = left+7 + phase/TAU * (right-left-14)
        py = mid + 68*sample(phase)
        circle(draw,(px,py),3,hue,INK)


class Landscape:
    def __init__(self, story, captions=None):
        self.captions = captions
        self.duration = story["duration"]
        self.starts = [line["start"] for line in story["narration"]]
        self.mark_at = captions.word_frame("bright mark","rotor mark")/FPS if captions else 38.90
        self.resume_at = captions.word_frame("it keeps coming around","rotor resume")/FPS if captions else 40.47
        keys = [(time, rate) for time, _, _, _, rate in VIEWS]
        keys.extend(((self.mark_at-.16,CLOSE_RATE),(self.mark_at,0),
                     (self.resume_at,0),(self.resume_at+.18,CLOSE_RATE)))
        self.ramp = SpeedRamp(sorted(keys))
        self.plate = background()
        self.xray_shell = make_xray_shell()

    def mark_paused(self, at):
        return self.mark_at <= at < self.resume_at

    def render(self, index, alternate=False):
        at = index/FPS
        chapter = bisect_right(self.starts,at)-1
        angle = float(self.ramp.elapsed(at)) * TAU * 4.2 + BRUSH_PHASE
        pin = point(CRANK,MAIN_OFFSET,angle)
        axis = math.atan2(pin[1]-HEAD[1],pin[0]-HEAD[0])
        swing = axis-REST_ANGLE
        rate = float(self.ramp.rate(at))
        backdrop = self.plate.copy()
        draw = ImageDraw.Draw(backdrop)
        draw.rounded_rectangle(STAGE,14,fill="#e2eed8",outline=EDGE,width=2)
        draw.rounded_rectangle(PANEL,14,fill="#fff4d8",outline=EDGE,width=2)
        if chapter == 0:
            self.bathroom(draw)
        if chapter in (6,7):
            self.compare(draw, at, angle, chapter)
        elif chapter == 10:
            self.scrub(backdrop, draw, at, swing)
        else:
            pose=camera(at)
            part,opacity=detail_at(at)
            if alternate and at < 5:
                pose=(164,201,1.15)
            if part:
                if part=="motor":
                    focus=time_in(at,self.mark_at-.15,self.mark_at+.11) * time_in(at,self.resume_at+.4,self.resume_at)
                    pose=(pose[0],pose[1],pose[2]+.52*focus)
                pose=detail_pose(pose,part,opacity)
                opacity *= time_in(stage_margin(pose,part),2,12)
            if at < XRAY_START:
                layer=shell_image(swing)
            elif at < XRAY_READY:
                layer=Image.blend(shell_image(swing),self.xray_shell,time_in(at,XRAY_START,XRAY_READY))
            elif at < 103:
                context=xray_in_context(self.xray_shell,at,angle,pin,axis,swing)
                if part and opacity > 0:
                    focus_layer=self.xray_shell.copy()
                    focus_layer.alpha_composite(focused_part(part,angle,pin,axis,swing))
                    layer=Image.blend(context,focus_layer,opacity)
                else:
                    layer=context
            else:
                trail=30*time_in(rate,.76,1)
                layer=diagram(angle,pin,axis,swing,trail,angle/TAU/2)
            frame=transform(layer,*pose).crop(STAGE)
            backdrop.paste(frame,STAGE[:2],frame)
            draw=ImageDraw.Draw(backdrop)
            if part and opacity > .86:
                self.annotate_detail(draw,at,pose,part,angle,pin,axis)
            elif at < XRAY_START or at >= 145:
                self.annotations(draw,at,chapter,pose)
            elif XRAY_READY <= at < 103 and opacity <= .22:
                self.context_labels(draw,at,pose)
        draw = ImageDraw.Draw(backdrop)
        self.side_panel(draw,at,chapter,angle)
        draw_text(draw,(25,11),"THE MOTION LABS",11,TEAL,face="consolab.ttf")
        heading = "HOW AN ELECTRIC TOOTHBRUSH WORKS" if chapter == 0 else (
            "SPIN TO SCRUB" if chapter == 11 else "INSIDE AN ELECTRIC TOOTHBRUSH")
        draw_text(draw,(24,27),heading,24,INK)
        if chapter in (6,7):
            pill(draw, 502, 33, "MODEL TEST", "#614115", "#f6dca1", 112)
        elif rate < .995 or chapter in (8,9,11):
            label = "PAUSED" if self.mark_paused(at) else "1/10 SPEED" if abs(rate-CLOSE_RATE)<.001 else "1x SPEED" if rate >= .995 else (
                "SPEEDING UP" if self.ramp.rate(at + 1/FPS) > rate else "SLOWING DOWN")
            pill(draw, 502, 33, label, "#614115", "#f6dca1", 112)
        if self.captions:
            words, active = self.captions.caption(index)
            outlined_caption(draw,words,active,center=320,baseline=351)
        return backdrop

    def bathroom(self, draw):
        # Only the opening includes a faucet and sink reflection.
        draw.ellipse((36,251,382,307), fill="#bad5b8", outline="#a2c5ac", width=2)
        draw.ellipse((61,252,350,292),fill="#eaf0d7",outline="#a1baa5")
        draw.rounded_rectangle((74,165,89,264),5,fill="#a8b7ae",outline="#689293",width=2)
        draw.arc((70,144,128,192),180,355,fill="#688f8f",width=7)
        draw.arc((74,147,125,188),188,335,fill="#eff1d4",width=2)
        draw.line((121,168,121,183),fill="#729494",width=4)
        draw.ellipse((337,101,352,114),fill="#fcf1ba")
        draw.line((344,130,344,189),fill="#83a68b",width=1)
        for x,y in ((337,156),(354,145),(332,135),(352,126)):
            draw.ellipse((x-10,y-3,x+9,y+4),fill="#6aa589")
        draw.polygon(((328,178),(362,178),(355,209),(335,209)),fill="#bb7056",outline="#895745")

    def context_labels(self,draw,at,pose):
        shown=shown_parts(at)
        pill(draw,34,80,"WHOLE BRUSH / X-RAY",TEAL,"#cde2d2",141)
        if shown:
            active=max(shown,key=EXPLAINED_AT.get)
            points={"battery":BATTERY,"shaft":(117,287),"motor":MOTOR,
                    "mesh":CRANK,"pin":CRANK,"rocker":(144,202),"head":HEAD}
            names={"battery":"BATTERY","shaft":"SHAFT","motor":"MOTOR","mesh":"GEARS",
                   "pin":"PIN","rocker":"ROCKER","head":"BRUSH HEAD"}
            at_screen=pinpoint(pose,points[active])
            if STAGE[0]+10<at_screen[0]<STAGE[2]-10 and STAGE[1]+10<at_screen[1]<STAGE[3]-10:
                pointer(draw,(303,222),at_screen,names[active],TEAL,"#cde2d2",True)

    def annotate_detail(self, draw, at, pose, part, angle, pin, axis):
        if part=="motor" and self.mark_paused(at):
            marked = pinpoint(pose,point(MOTOR,10,-angle*1.8))
            circle(draw,marked,13,None,INK,3)
            circle(draw,marked,12,None,"#fff3a0",2)
            pointer(draw,(306,118),marked,"BRIGHT MARK",AMBER,FOCUS_TAG,True)
        elif part=="motor":
            arc_arrow(draw,pinpoint(pose,MOTOR),round(26.5*pose[2]),177,247,TEAL,2,True)
        elif part=="pin":
            pointer(draw,(292,115),pinpoint(pose,pin),"OFF-CENTER PIN",AMBER,FOCUS_TAG,True)
        elif part=="rocker":
            pointer(draw,(303,110),pinpoint(pose,HEAD),"PIVOT",TEAL,"#cde1cf",True)
            if at>=90:
                pointer(draw,(36,263),pinpoint(pose,pin),"PIN IN SLOT",AMBER,FOCUS_TAG,False)

    def annotations(self, draw, at, chapter, pose):
        def label(obj,text,position,hue=TEAL,face="#e7efd4",right=True):
            dot = pinpoint(pose,obj)
            if STAGE[0]+1<dot[0]<STAGE[2]-1 and STAGE[1]+1<dot[1]<STAGE[3]-1:
                pointer(draw,position,dot,text,hue,face,right)

        if chapter == 0:
            hx,hy = pinpoint(pose,HEAD)
            if hy >= STAGE[1] + 38:
                arc_arrow(draw,(hx,hy),35,25,62,TERRACOTTA,2)
                arc_arrow(draw,(hx,hy),35,206,245,SEAFOAM,2,True)
        elif chapter == 9:
            label(HEAD,"PIVOT",(312,102),TEAL)
        elif chapter in (8,11):
            label(HEAD,"BRISTLES",(289,111),TERRACOTTA)
            label(CRANK,"PIN",(49,170),AMBER,FOCUS_TAG,False)
            label((117,290),"SHAFT",(287,220),TEAL)
            label(MOTOR,"MOTOR",(289,257),TERRACOTTA)

    def compare(self, draw, at, angle, chapter):
        for x in (32,220):
            draw.rounded_rectangle((x,111,x+176,286),10,fill="#edf0d2",outline="#a8b89c")
        if chapter == 6:
            first, second = 13 * (1-time_in(at,105,111)), 13
            labels = ("MOVE TO CENTER" if at < 111 else "CENTERED PIN","OFF-CENTER PIN")
        else:
            first, second = 7, 17
            labels = ("SMALL OFFSET","LARGER OFFSET")
        for x, offset, title in zip((34,222),(first,second),labels):
            gear_center, pivot = (x+48,193),(x+120,193)
            tiny_rota(draw,gear_center,pivot,angle,offset)
            pill(draw,x+10,121,title,TEAL,"#cde0ce",151)
            sweep = round(math.degrees(2*math.asin(offset/72)))
            draw_text(draw,(x+88,253),f"{sweep}° modeled swing",13,TERRACOTTA,anchor="mt",limit=157)

    def scrub(self, backdrop, draw, at, swing):
        x = 149 + 29 * time_in(at,189,192) + 17 * math.sin((at-192)*.8)*time_in(at,192,195)
        y = 177 + 8 * math.sin((at-191)*.9)*time_in(at,189,193)
        clean = time_in(at,190,203)
        layer = Image.new("RGBA", (360,640))
        tooth(ImageDraw.Draw(layer),0,clean)
        crop = layer.crop((174,209,293,359)).resize((151,189),Image.Resampling.NEAREST)
        backdrop.paste(crop,(199,93),crop)
        draw.rounded_rectangle((x-17,y+35,x+19,299),12,fill="#65c9af",outline=INK,width=3)
        draw.line((x-7,y+56,x-7,289),fill=PAPER,width=3)
        bristles(draw,(x,y),1.11,swing)
        if 191 < at < 202:
            for i in range(15):
                q = (at*.68+i/15)%1
                circle(draw,(x+41+q*(31+i%4*5),y+i%5*9-35*q),1+i%3,
                       ("#eab965","#82bbaa","#da789a")[i%3],INK)

    def side_panel(self, draw, at, chapter, angle):
        heading, one, two, note = PANELS[chapter]
        draw_text(draw,(439,83),f"{chapter+1:02} / {len(PANELS):02}",11,TEAL,face="consolab.ttf")
        for i, row in enumerate(heading.splitlines()):
            draw_text(draw,(438,104+i*22),row,21,INK,limit=169)
        draw.line((439,151,600,151),fill="#c0c6a4")
        part,_ = detail_at(at)
        if part:
            label,description=DETAIL_NOTES[part]
            if part=="motor" and self.mark_paused(at):
                label,description="BRIGHT MARK","The motor is paused so you can locate the exact mark."
            pill(draw,439,160,label,TEAL,"#d7e8cb",161)
            wrap(draw,(439,196),description,162,13)
            if part=="rocker":
                speed_wave(draw,angle,(MAIN_OFFSET,))
                draw_text(draw,(440,261),"MODELED HEAD ANGLE",10,MUTED,face="consolab.ttf")
        elif XRAY_START <= at < 103:
            pill(draw,439,160,"WHOLE BRUSH",TEAL,"#d7e8cb",161)
            wrap(draw,(439,199),"Find the parts we have explained inside the brush.",162,13)
        else:
            pill(draw,439,160,one,TEAL,"#d7e8cb",161)
            pill(draw,439,184,two,"#773c36","#f2d4ba",161)
        if not part and chapter in (7,9,11):
            speed_wave(draw,angle,(7,17) if chapter == 7 else (MAIN_OFFSET,))
            draw_text(draw,(440,261),"MODELED HEAD ANGLE",10,MUTED,face="consolab.ttf")
            if chapter == 9:
                rate = float(self.ramp.rate(at))
                speed_text = "1/10 SPEED" if abs(rate-CLOSE_RATE)<.001 else f"{rate:.2f}x"
                draw_text(draw,(440,278),f"PLAYBACK  {speed_text}",12,TERRACOTTA,face="consolab.ttf")
            elif chapter == 7:
                draw_text(draw,(440,279),"SMALL / LARGER OFFSET",11,TERRACOTTA,face="consolab.ttf")
            else:
                draw_text(draw,(440,279),"SWINGS ABOUT ITS PIVOT",11,TERRACOTTA,face="consolab.ttf")
        elif not part and not (XRAY_START <= at < 103):
            wrap(draw,(439,216),note,162,13)
        draw.rectangle((25,321,615,323),fill="#98b8a4")
        progress = round(590 * at / self.duration)
        if progress:
            draw.rectangle((25,321,25+progress,323),fill=SEAFOAM)


def wav_voice():
    with wave.open(str(WORK/"voice.wav"),"rb") as stream:
        rate = stream.getframerate()
        pcm = np.frombuffer(stream.readframes(stream.getnframes()),dtype="<i2").astype(np.float32)/32768
    return pcm,rate


def mix_sound(picture, caption, duration):
    voice, source = wav_voice()
    count = round(duration*RATE)
    t = np.arange(count,dtype=np.float32)/RATE
    voice = np.interp(t,np.arange(len(voice))/source,voice).astype(np.float32)*.54
    voice_duck = np.ones(count,dtype=np.float32)
    for word in caption.words:
        start = max(0,round((word.start/FPS-.07)*RATE))
        end = min(count,round((word.end/FPS+.12)*RATE))
        window = sound_window(t[start:end],start/RATE,end/RATE,.06,.10)
        voice_duck[start:end] = np.minimum(voice_duck[start:end],1-.61*window)
    music = np.zeros(count,dtype=np.float32)
    motifs = ((110,130.81,164.81,196,130.81,146.83,164.81,146.83),
              (98,130.81,146.83,164.81,110,130.81,164.81,196),
              (110,146.83,174.61,220,130.81,146.83,174.61,196))
    pulse = np.arange(int(.29*RATE),dtype=np.float32)/RATE
    envelope = np.minimum(1,pulse*95)*np.exp(-13*pulse)
    for index, at in enumerate(np.arange(0,duration,.309)):
        pos = round(at*RATE)
        motif = motifs[int(at//41)%len(motifs)]
        phase = TAU * motif[index%len(motif)]*pulse
        sound = (np.sin(phase)+.32*np.sin(phase*3)+.16*np.sin(phase*5))*envelope
        stop = min(count-pos,len(sound))
        music[pos:pos+stop] += sound[:stop]*(.028 if index%4 else .038)
    music *= voice_duck
    motor = np.zeros(count,dtype=np.float32)
    ranges = ((0,4.55,.95),(31.15,45.65,1),
              (145,152,.85),(158.9,180,.91),(180.5,184,.66))
    for start,end,gain in ranges:
        a,b = round(start*RATE),round(end*RATE)
        tm = t[a:b].astype(float)
        phase = TAU*188*picture.ramp.elapsed(tm)
        rate = picture.ramp.rate(tm)
        tone = (.020*np.sin(phase)+.017*np.sin(phase*2+.2)+.017*np.sin(phase*4)
                +.010*np.sin(phase*6+.2))
        # The slowed fundamental is below a phone speaker's useful range.
        # Keep harmonics of the same slowed motor audible at the low rate.
        detail = np.clip((1-rate) / (1-CLOSE_RATE), 0, 1)
        tone += detail*(.014*np.sin(phase*8+.2)+.010*np.sin(phase*12))
        env = sound_window(tm,start-.05,end,.19,.33)
        motor[a:b] = tone*rate**.35*env*gain*(.7+.3*voice_duck[a:b])
    gears = np.zeros(count,dtype=np.float32)
    for start, end in ((48,55.5),(64,72.2),(84,91.8),(105,112.6),(128,134.4)):
        a,b = round(start*RATE),round(end*RATE)
        tm = t[a:b].astype(float)
        elapsed = picture.ramp.elapsed(tm)
        tooth_phase = (4.2 * 18 * elapsed) % 1
        detail = np.clip((1-picture.ramp.rate(tm)) / (1-CLOSE_RATE), 0, 1)
        texture = np.sin(TAU*482*elapsed) + .35*np.sin(TAU*846*elapsed)
        texture += detail*.4*np.sin(TAU*1928*elapsed)
        texture *= np.minimum(tooth_phase*14,1)*np.exp(-4.6*tooth_phase)
        gate = sound_window(tm,start-.03,end,.22,.35)
        gears[a:b] = .025*texture*gate*(.55+.45*voice_duck[a:b])
    hold_start = round(picture.mark_at*RATE)
    hold_end = round(picture.resume_at*RATE)
    if np.any(motor[hold_start+2:hold_end-2]):
        raise RuntimeError("Motor must be silent during the bright-mark hold")
    stereo = np.column_stack((voice+motor+gears+music,voice+motor*.93+gears*.91+music*.89))
    rng = np.random.default_rng(16)
    cues = (
        (.1,"metal",700,.06,0),(4.1,"rise",420,.057,0),(15.4,"metal",535,.039,-.14),
        (32.0,"metal",710,.060,0),(49.0,"catch",285,.065,.16),(66.5,"bell",610,.056,.13),
        (85.7,"metal",440,.047,-.12),(103.1,"rise",300,.055,-.16),(111.0,"metal",420,.054,-.21),
        (125.0,"metal",570,.060,.14),(146.0,"bell",660,.060,.0),(173.0,"rise",305,.075,.0),
        (190.8,"bite",190,.083,-.14),(193.1,"bite",200,.083,.14),
        (196.2,"bite",190,.079,-.12),(200.5,"bite",218,.084,.18),
        (203.0,"bell",935,.115,.22),(208.0,"metal",650,.048,0),(223.3,"bell",735,.070,0),
    )
    mechanism_contacts = {32.0,49.0,85.7,111.0,125.0,190.8,193.1,196.2,200.5}
    for at, kind, hz, gain, pan in cues:
        sample = cue_sound(kind,hz,rng) * gain
        if at in mechanism_contacts:
            rate = float(picture.ramp.rate(at))
            sample = np.interp(np.arange(0,len(sample),rate),np.arange(len(sample)),sample)
        add(stereo,at,sample,pan)
    fade = round(.38*RATE)
    stereo[-fade:] *= np.linspace(1,0,fade)[:,None]
    output = WORK/"mix.wav"
    write_wav(output,stereo,RATE)
    return output


def review(picture):
    clocks = (0,12.8,14.7,16.8,19.45,24,29.4,36,39.3,40.2,42,45.7,49.8,52.6,55.2,63.7,71,81,92,99,102.5,117,154,176,196,217)
    sheet = Image.new("RGB",(960, math.ceil(len(clocks)/3)*198),"#203234")
    draw = ImageDraw.Draw(sheet)
    for index, at in enumerate(clocks):
        x,y = index%3*320,index//3*198
        image = picture.render(round(at*FPS)).resize((320,180),Image.Resampling.NEAREST)
        sheet.paste(image,(x,y+18))
        draw_text(draw,(x+5,y+3),f"{at:05.1f}s",11,"#fff6dc",face="consolab.ttf")
    sheet.save(WORK/"contact-sheet.jpg",quality=92)
    openings = Image.new("RGB",(720,412),"#203234")
    draw = ImageDraw.Draw(openings)
    for row, note in enumerate(("A / brush first","B / tighter on the head")):
        for col, at in enumerate((0,2,4)):
            thumb = picture.render(at*FPS,alternate=bool(row)).resize((240,135),Image.Resampling.NEAREST)
            x,y = col*240,row*170+19
            openings.paste(thumb,(x,y))
            draw_text(draw,(x+6,y-17),f"{note} / {at}s",11,"#fff6dc",face="consolab.ttf")
    openings.crop((0,0,720,334)).save(WORK/"opening-comparison.jpg",quality=91)


def make_cover(picture):
    canvas = picture.plate.copy()
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((326,47,611,305),16,fill="#dceace",outline="#74968b",width=3)
    gear(draw,(416,188),47,18,.6,"#ea91a5")
    circle(draw,point((416,188),21,.6),7,GOLD,INK,width=2)
    bristles(draw,(521,171),1.25,.31)
    draw.line(((521,171),(435,200)),fill=INK,width=21)
    draw.line(((521,171),(435,200)),fill="#a9d15e",width=13)
    circle(draw,point((416,188),21,.6),7,GOLD,INK,width=2)
    draw_text(draw,(29,37),"THE MOTION LABS",15,TEAL,face="consolab.ttf")
    for y,value in ((83,"HOW DOES"),(136,"IT ROCK?")):
        draw_text(draw,(25,y),value,52,INK,limit=297)
    draw_text(draw,(29,218),"INSIDE AN ELECTRIC",21,TERRACOTTA,limit=275)
    draw_text(draw,(29,245),"TOOTHBRUSH",30,INK,limit=277)
    canvas.resize((1280,720),Image.Resampling.NEAREST).save(WORK/"thumbnail.jpg",quality=94)


def prepare_narration(story):
    voice = WORK / "voice.wav"
    narrate({"duration": story["duration"], "beats": story["narration"]},
            voice, default_voice_assets())
    heard = transcribe(voice, FPS, "small.en")
    expected = " ".join(line["voice"] for line in story["narration"]).split()
    words, changes = reconcile(expected, heard)
    if len(heard) < len(expected) * .94 or [word.text for word in words] != expected:
        raise ValueError(f"Review Whisper alignment: {changes}")
    serial = [{"word": word.text, "start": word.start / FPS, "end": word.end / FPS} for word in words]
    (WORK / "words.json").write_text(json.dumps(serial, indent=2), encoding="utf-8")
    print(f"Aligned {len(words)} words. Review edits: {changes}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare",action="store_true")
    parser.add_argument("--review",action="store_true")
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    WORK.mkdir(parents=True,exist_ok=True)
    story = json.loads(STORY.read_text(encoding="utf-8"))
    count = round(story["duration"] * FPS)
    if args.prepare:
        prepare_narration(story)
    words = WORK/"words.json"
    caps = BlueprintCaptions(read_words(words,FPS),count) if words.exists() else None
    picture = Landscape(story,caps)
    if args.review:
        review(picture)
    if not args.output:
        return
    if caps is None:
        raise FileNotFoundError("Aligned narration is required for the master")
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(output)
    rows = [f"{i}\n{srt_time(words[0].start)} --> {srt_time(words[-1].end)}\n"
            + " ".join(word.text for word in words) for i,words in enumerate(caps.pages,1)]
    (WORK/(story["slug"]+".srt")).write_text("\n\n".join(rows)+"\n",encoding="utf-8")
    make_cover(picture)
    audio = mix_sound(picture,caps,count/FPS)
    with tempfile.TemporaryDirectory(dir=WORK) as directory:
        stage = Path(directory)
        mastered = master(audio,None,stage,count/FPS)
        pending = stage/"pending.mp4"
        size = (1920,1080)
        encode(pending,mastered,(picture.render(i) for i in range(count)),SIZE,size,FPS)
        verify(pending,size,FPS,count)
        pending.rename(output)


if __name__ == "__main__":
    main()

