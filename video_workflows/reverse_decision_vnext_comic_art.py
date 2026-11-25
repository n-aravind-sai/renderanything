"""Inked sets and smooth line art for the Reverse Decision three-short batch."""

from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

from one_bad_decision_comic import (
    ATLAS_COLUMNS, ATLAS_ROWS, CELL_H, CELL_W, CHROME, TOP, rasterize_atlas,
)
from one_bad_decision_hybrid import GRID, PAPER, SIZE
from reverse_decision_vnext import FREEZE, REVERSE, NATIVE, SAFE


SCALE = 6
LAYER_SIZE = tuple(v * SCALE for v in GRID)
INKED_SIZE = (540, 960)
SMOOTH = Image.Resampling.LANCZOS
INK = "#302537"
LIGHT = "#f4ddba"
WOOD = "#9d716b"


def px(value):
    return round(value * SCALE)


def xy(points):
    return [(px(x), px(y)) for x, y in points]


class Ink:
    """Draw in the episode's world coordinates at six samples per unit."""

    def __init__(self, image):
        self.draw = ImageDraw.Draw(image)

    def rectangle(self, box, fill=None, outline=None, width=.65):
        bounds = tuple(map(px, box))
        if outline and box[2] - box[0] > 4 and box[3] - box[1] > 4:
            self.draw.rounded_rectangle(bounds, radius=px(1.1), fill=fill, outline=outline,
                                        width=max(1, px(width)))
        else:
            self.draw.rectangle(bounds, fill=fill, outline=outline, width=max(1, px(width)))

    def polygon(self, points, fill=None, outline=None, width=.68):
        self.draw.polygon(xy(points), fill=fill, outline=outline, width=max(1, px(width)))

    def line(self, points, fill, width=.6, joint="curve"):
        points = xy(points)
        size = max(1, px(width))
        self.draw.line(points, fill=fill, width=size, joint=joint)
        r = size // 2
        for x, y in (points[0], points[-1]):
            self.draw.ellipse((x-r,y-r,x+r,y+r), fill=fill)

    def ellipse(self, box, fill=None, outline=None, width=.7):
        self.draw.ellipse(tuple(map(px, box)), fill=fill, outline=outline, width=max(1, px(width)))

    def arc(self, box, start, end, *, fill, width=.6):
        self.draw.arc(tuple(map(px, box)), start, end, fill=fill, width=max(1, px(width)))


def curve(d, start, ctrl1, ctrl2, end, fill=INK, width=.6):
    points = []
    for i in range(25):
        t = i / 24
        s = 1 - t
        points.append(tuple(s**3*a + 3*s*s*t*b + 3*s*t*t*c + t**3*e
                            for a,b,c,e in zip(start,ctrl1,ctrl2,end,strict=True)))
    d.line(points,fill,width)


def hatches(d, x, y, number, color, *, spacing=1.7, reach=3):
    for i in range(number):
        start = x + i * spacing
        d.line(((start,y),(start-reach*.48,y+reach)),color,.23 + .11*(i%3))


@lru_cache(maxsize=1)
def paper():
    rng=np.random.default_rng(28)
    height,width=LAYER_SIZE[1],LAYER_SIZE[0]
    fine=rng.normal(0,2.8,(height,width))
    grain=Image.fromarray(np.uint8(248+rng.integers(-8,8,(height//24,width//24))))
    coarse=np.array(grain.resize(LAYER_SIZE,Image.Resampling.BICUBIC),dtype=np.float32)
    return Image.fromarray(np.uint8(np.clip(fine+coarse,0,255))).convert("RGB")


def rim(d, bounds, color, glint=LIGHT):
    d.rectangle(bounds,fill=color,outline=INK)
    x,y,right,bottom=bounds
    d.line(((x+2,bottom-2),(x+2,y+2),(right-2,y+2)),glint,.48)


def boards(d, floor, seam, warm):
    d.rectangle((0,237,179,319.9),floor)
    d.polygon(((0,237),(155,237),(174,248),(100,254),(14,251),(0,255)),warm)
    for x in range(-42,258,27):
        top=110+(x-110)*.67
        curve(d,(top,237),(top+(x-top)*.31,258),(x-2,293),(x,321),seam,.55)
        for i in range(4):
            a=top+6+i*2.1
            b=x+7+i*2.1
            curve(d,(a,249+i*9),(a+1,260+i*8),(b-2,277+i*8),(b,281+i*8),seam,.18+i%2*.1)
    for x,y in ((28,254),(96,275),(136,258),(168,287),(81,304),(44,292)):
        d.arc((x-7,y-1,x+7,y+2),0,175,fill=seam,width=.3)
        d.arc((x-3,y-.4,x+4,y+1.5),185,350,fill=seam,width=.27)
    d.line(((0,236),(179,236)),INK,.65)
    d.rectangle((0,230,179,236),"#a99182",INK,.54)
    d.line(((0,231.2),(179,231.2)),LIGHT,.55)


@lru_cache(maxsize=3)
def inked_stage(kind):
    palettes=(
        ("#e8cdb8","#f3ddbe","#c59580","#866366","#cda88e"),
        ("#c7c5ac","#e0d5ae","#bd9190","#825f73","#cba294"),
        ("#c1cbd0","#ded7ca","#a5a3ad","#777184","#bdb1b1"),
    )
    wall,light,floor,seam,warm=palettes[kind]
    image=Image.new("RGB",LAYER_SIZE,wall)
    d=Ink(image)
    d.polygon(((0,94),(69,111),(105,223),(94,230),(0,218)),light)
    for i in range(19):
        x=6+i*10
        d.line(((x,134),(x,229)),"#a7877a" if kind==0 else "#989490",.13)
    boards(d,floor,seam,warm)
    if kind==0:
        rim(d,(64,151,91,176),"#9b6b67")
        rim(d,(67,154,88,173),"#e4b89a")
        d.polygon(((68,171),(75,160),(80,169),(84,158),(87,171)),"#658884",INK,.38)
        d.ellipse((70,156,74,160),"#e2a15c")
        rim(d,(116,158,157,219),"#765b67")
        rim(d,(114,155,159,161),"#b88770")
        for y in (162,178,194):
            rim(d,(118,y,155,y+13),"#966f72","#d3a089")
            curve(d,(121,y+10),(129,y+8),(144,y+12),(153,y+9),"#79565e",.32)
            d.arc((133,y+4,142,y+9),0,180,fill=LIGHT,width=.75)
        for x in (118,151):
            d.polygon(((x,217),(x+4,217),(x+3,224),(x+.4,224)),WOOD,INK)
        hatches(d,118,211,16,"#654a56")
        d.ellipse((120,149,132,155),"#bca59a",INK,.54)
        for x,y in ((122,136),(126,130),(131,140)):
            curve(d,(126,151),(123,144),(x,143),(x,y),"#546967",.55)
            d.ellipse((x-2,y-3,x+2,y+2),"#819c87",INK,.33)
    elif kind==1:
        rim(d,(62,146,105,188),"#78847d")
        rim(d,(66,150,101,184),"#829da7")
        d.polygon(((66,176),(75,171),(84,177),(94,173),(100,178),(100,183),(66,183)),"#d3dfd4")
        d.line(((83.5,150),(83.5,184)),LIGHT,1.5)
        d.line(((67,168),(100,168)),LIGHT,1.4)
        for x,y in ((71,161),(95,155),(95,177),(76,174),(92,170),(87,157)):
            d.ellipse((x-.5,y-.5,x+.5,y+.5),LIGHT)
        curve(d,(108,148),(125,165),(155,161),(178,138),"#6b544c",.68)
        for x,y in ((116,154),(129,158),(143,157),(154,152),(166,146)):
            d.ellipse((x-1.5,y-1,x+1.5,y+3),"#efd086","#9e7153",.42)
        hatches(d,65,189,18,"#a7a58d")
    else:
        rim(d,(63,148,92,179),"#c2b19d")
        rim(d,(66,150,90,177),"#e5d7bb")
        for y in (154,159,172):
            d.line(((69,y),(84,y+.5)),"#908986",.4)
        d.ellipse((74,162,83,171),None,"#797787",.47)
        d.line(((70,167),(86,167)),"#797787",.3)
        rim(d,(110,147,161,190),"#a4a2aa","#dad0c1")
        for x in (114,122,130,138,146,154):
            for y in (152,159,166,173,180,187):
                d.ellipse((x-.38,y-.38,x+.38,y+.38),"#686272")
        curve(d,(117,179),(121,176),(125,165),(126,158),INK,2.3)
        curve(d,(117,179),(121,176),(125,165),(126,158),"#b9b3ab",1.4)
        d.arc((122,153,130,163),204,489,fill=INK,width=1.2)
        d.line(((138,157),(148,178)),INK,2.4)
        d.line(((138,157),(148,178)),"#9e7371",1.4)
        hatches(d,111,191,20,"#88818a")
    return ImageChops.multiply(image,paper())


def bench_art(d, color):
    for x in (104,148):
        rim(d,(x,238,x+5,262),"#90686d","#bd8d7d")
        hatches(d,x+1,251,3,"#573d52",spacing=1.12,reach=4)
    d.polygon(((96,231),(153,231),(158,234),(156,239),(98,239),(96,235)),color,INK)
    curve(d,(99,232.8),(119,233),(139,232),(154,234),LIGHT,.57)
    for i in range(4):
        x=103+i*10
        curve(d,(x,236),(x+2,235.5),(x+4,237.3),(x+8,236.2),"#77515d",.32)


def draw_poses(shot, sources, work):
    keys=sorted(sources)
    poses={}
    capacity=ATLAS_COLUMNS*ATLAS_ROWS
    for start in range(0,len(keys),capacity):
        batch=keys[start:start+capacity]
        layers=[shot(number,retry) for retry,number in batch]
        atlas=rasterize_atlas([art for _,_,_,art in layers],work,CHROME,start)
        for i,(key,(stage,props,camera,_)) in enumerate(zip(batch,layers,strict=True)):
            x,y=i%ATLAS_COLUMNS*CELL_W,i//ATLAS_COLUMNS*CELL_H
            character=atlas.crop((x,y,x+CELL_W,y+CELL_H))
            if character.getchannel("A").getbbox() is None:
                raise RuntimeError(f"Missing inked character at {key}")
            under=stage.crop(tuple(round(v*SCALE) for v in camera)).resize(INKED_SIZE,SMOOTH)
            art=Image.new("RGBA",SIZE)
            art.paste(character,(0,TOP*PAPER))
            art=art.crop(tuple(round(v*PAPER) for v in camera)).resize(INKED_SIZE,SMOOTH)
            under.paste(art,(0,0),art)
            front=props.crop(tuple(round(v*SCALE) for v in camera)).resize(INKED_SIZE,SMOOTH)
            under.paste(front,(0,0),front)
            poses[key]=under
    return poses


@lru_cache(maxsize=1)
def comic_label():
    return ImageFont.truetype("comicbd.ttf",24)


def finish_ink(image, frame, timeline):
    offset=frame-timeline.load
    if FREEZE<=offset<FREEZE+REVERSE:
        r,g,b=image.split()
        shift=3+offset%3
        image=Image.merge("RGB",(ImageChops.offset(r,-shift,0),g,ImageChops.offset(b,shift,0)))
        dark=ImageChops.multiply(image,Image.new("RGB",INKED_SIZE,"#b7acb4"))
        mask=Image.new("L",INKED_SIZE)
        draw=ImageDraw.Draw(mask)
        for y in range(offset%6,INKED_SIZE[1],6):
            draw.line((0,y,INKED_SIZE[0],y),fill=255,width=2)
        image=Image.composite(dark,image,mask)
    else:
        image=image.copy()
    d=ImageDraw.Draw(image)
    k=INKED_SIZE[0]/NATIVE[0]
    if 0<=offset<FREEZE:
        d.rounded_rectangle(tuple(round(v*k) for v in SAFE),radius=5,
                            outline="#eb5c69" if offset<4 else "#a24959",width=4)
    if FREEZE<=offset<FREEZE+REVERSE and (offset-FREEZE)//5!=1:
        d.rounded_rectangle((154,164,309,208),radius=7,fill=INK,outline=LIGHT,width=2)
        d.polygon(((167,187),(181,177),(181,197)),fill=LIGHT)
        d.polygon(((181,187),(195,177),(195,197)),fill=LIGHT)
        d.text((203,169),"RETRY",font=comic_label(),fill=LIGHT,stroke_width=0)
    healthy=frame<timeline.fail or offset>=FREEZE+REVERSE
    d.rounded_rectangle((36,116,167,150),radius=6,fill=INK,outline=LIGHT,width=2)
    d.polygon(((45,125),(51,125),(56,129),(61,125),(67,125),(67,134),(56,143),(45,134)),
              fill="#e76d7e" if healthy else "#553649",outline="#f19593")
    d.rounded_rectangle((76,128,154,138),radius=2,fill="#87c8a3" if healthy else "#644251")
    return image
