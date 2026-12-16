"""Original inked panels, animated props, and the returning comic cast."""

from functools import lru_cache
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

from one_bad_decision_comic import CELL_H, CELL_W, CHROME, head_at, rasterize_atlas
from one_bad_decision_illustrated_unlock import INK as CAST
from reverse_decision_cracked_watch import (CLUE, FORK, H, NEXT, RETURN, STRIKE, TOTAL, VISION, W,
                                            cover_motion, cue_frame, mix, smooth)


INK = '#24212e'
PAPER = '#f4e5c5'
BRASS = '#dfa955'
LIGHT = '#ffe0a3'
BONE = '#fff1d3'
SHADOW = '#302339'
R = Image.Resampling


@lru_cache(maxsize=12)
def font(size, bold=False):
    path = Path('C:/Windows/Fonts') / ('bahnschrift.ttf' if bold else 'consola.ttf')
    return ImageFont.truetype(str(path), size)


def poly(d, points, fill, outline=INK, width=3):
    d.polygon(points, fill=fill)
    if outline:
        d.line((*points, points[0]), fill=outline, width=width, joint='curve')


def round_box(d, box, fill, radius=9, width=3, outline=INK):
    d.rounded_rectangle(box, radius, fill=fill, outline=outline, width=width)


def oval(d, x, y, rx, ry, fill, outline=INK, width=3):
    d.ellipse((x-rx, y-ry, x+rx, y+ry), fill=fill, outline=outline, width=width)


def stroke(d, points, color, width, edge=INK):
    d.line(points, fill=edge, width=width+6, joint='curve')
    for x, y in points:
        oval(d, x, y, (width+5)/2, (width+5)/2, edge, None)
    d.line(points, fill=color, width=width, joint='curve')
    for x, y in points:
        oval(d, x, y, width/2, width/2, color, None)


def hatch(d, x, y, count, color, *, space=8, length=16):
    for i in range(count):
        a = x + i * space
        d.line((a, y-i%3*2, a-length//2, y+length), fill=color, width=1+i%3//2)


def bricks(d, color, mortar, left, end, top, bottom, width=85, height=35):
    d.rectangle((left, top, end, bottom), fill=color)
    for row, y in enumerate(range(top, bottom, height)):
        d.line((left, y, end, y+row%3*2), fill=mortar, width=2)
        for x in range(left + (row % 2) * width//2, end, width):
            d.line((x, y, x+2, min(bottom, y+height)), fill=mortar, width=1)
            if x > left:
                hatch(d, x+7, y+5, 3, mortar, space=5, length=9)


def clock(d, x, y, size, step=0, *, broken=False, case=BRASS):
    oval(d, x+3, y+5, size+3, size+3, SHADOW, None)
    oval(d, x, y, size, size, case, INK, max(2, round(size/15)))
    oval(d, x, y, size*.79, size*.79, '#f4dbad', INK, 2)
    for i in range(12):
        angle = i*math.tau/12
        a, b = math.sin(angle), math.cos(angle)
        d.line((x+a*size*.59,y+b*size*.59,x+a*size*.70,y+b*size*.70),fill='#73516a',width=1+i%3//2)
    a = step - .8
    d.line(((x-5,y-3),(x,y),(x+math.sin(a)*size*.58,y-math.cos(a)*size*.58)),fill=INK,width=max(2,round(size/15)))
    oval(d, x, y, size*.063, size*.063, SHADOW, None)
    if broken:
        crack(d, x, y, size)


def crack(d, x, y, size, color=SHADOW):
    coords = ((-.60,-.70), (-.28,-.32), (-.36,-.08), (.02,.04), (.23,.52), (.58,.65))
    d.line([(x+u*size,y+v*size) for u,v in coords], fill=color, width=max(2, round(size*.05)))
    d.line(((x-.02*size,y+.04*size),(x+.24*size,y-.19*size),(x+.52*size,y-.14*size)), fill=color, width=2)


def seal(d, x, y, radius, color='#704d47'):
    oval(d, x, y, radius, radius, None, color, 2)
    d.line(((x-radius*.58,y+1),(x,y-radius*.53),(x+radius*.58,y+1),(x,y+radius*.57),(x-radius*.58,y+1)), fill=color, width=2)


@lru_cache(maxsize=6)
def stage(ep):
    wall, brick, floor, warm = ep.colors
    i = ep.number-23
    image = Image.new('RGB', (W,H), wall)
    d = ImageDraw.Draw(image)
    # Window light and coarse ink shadows establish the depth before any object moves.
    bricks(d, wall, brick, 0, W, 85, 548, 98, 40)
    poly(d, ((0,84),(105,84),(60,547),(0,640)), brick, None)
    poly(d, ((434,69),(540,55),(540,637),(456,539)), floor, None)
    d.line((0,549,540,549), fill=INK,width=4)
    poly(d, ((0,548),(540,548),(540,959),(0,959)), floor, None)
    poly(d, ((98,552),(363,544),(497,679),(447,923),(13,890)), brick, None)
    for x in range(-190,800,99):
        d.line((270+(x-270)*.32,549,x,960),fill=floor,width=3)
    for y in (570,606,653,720,813,914):
        d.line((0,y,W,y+30), fill=floor,width=2)
    oval(d, 200, 633, 144, 19, floor, None)
    for x in range(50,440,15):
        hatch(d, x, 650+x%5, 2, floor, space=4, length=12)
    if i < 3:
        round_box(d,(95,128,228,302),floor,47,4)
        round_box(d,(105,138,218,278),brick,42,4)
        for x in (120,153,187,209):
            d.line((x,161,x-10,266),fill=floor,width=3)
        d.line((112,229,216,220),fill=floor,width=4)
        if i == 0:
            for x in (340, 370, 400, 430):
                d.line((x,149,x+37,362),fill=brick,width=1)
            for x in (230,380):
                poly(d,((x,468),(x+10,473),(x-3,523),(x-12,525),(x-11,515)),floor)
            poly(d, ((222,445),(382,452),(415,478),(209,462)), warm)
            poly(d, ((209,462),(415,478),(414,494),(209,478)), brick)
            hatch(d, 223, 468, 20, floor, space=9, length=10)
            drain(d, 305, 601)
        elif i == 1:
            for x in range(364,510,22):
                d.line((x,231,x,597),fill=INK,width=8)
                d.line((x-2,232,x-2,597),fill=brick,width=2)
            d.line((355,294,517,299),fill=INK,width=9)
            d.line((354,514,518,526),fill=INK,width=7)
            poly(d, ((208,465),(352,464),(384,484),(201,489)), warm)
            poly(d, ((201,489),(384,484),(382,497),(204,502)), floor)
        else:
            d.line((276,224,417,228),fill=INK,width=10)
            d.line((277,222,395,224),fill=warm,width=3)
            d.arc((349,213,398,278),0,180,fill=INK,width=6)
            round_box(d,(361,366,482,616),floor,28,4)
            round_box(d,(374,389,470,610),brick,16)
            seal(d, 421, 445, 15, warm)
    elif i == 3:
        round_box(d,(233,211,449,619),floor,59,5)
        round_box(d,(246,232,430,619),INK,55,5)
        d.line((263,595,415,595),fill='#765d58',width=3)
        poly(d, ((272,616),(426,616),(444,628),(253,631)),warm)
        hatch(d, 260, 623, 25, floor, space=7,length=10)
    else:
        round_box(d,(228,180,438,618),INK,70,6)
        round_box(d,(242,197,422,604),floor,61,3)
        d.arc((253,215,413,363),183,350,fill=warm,width=3)
        for x in (245,414):
            d.line((x,303,x,604),fill=brick,width=3)
        if i == 5:
            poly(d,((424,381),(461,383),(504,599),(222,576)),'#826b7d',None)
            clock(d, 332, 320, 66, broken=True, case='#9f795d')
            d.line((443,386,445,552),fill=INK,width=7)
            poly(d,((426,371),(461,370),(472,391),(412,393)), '#874c51')
            oval(d,443,393,16,4,LIGHT,INK,2)
            d.line((422,391,461,390),fill=LIGHT,width=2)
    for x in range(28,511,6):
        for y in range(113+x%8,854,6):
            if (x*17+y*13)%31 < (12 if x < 99 or x > 416 else 2):
                d.point((x,y),fill=floor)
    values = np.asarray(image, dtype=np.int16)
    grain = np.random.default_rng(ep.number).integers(-4,5,(H,W,1),dtype=np.int16)
    return Image.fromarray(np.clip(values+grain,0,255).astype('uint8'))


def faces(work):
    choices = ((0, .15, .0), (6.6,.20,.0), (13.95,.53,.0), (0,.64,.0), (0,.15,1.18), (13.95,0,.0))
    atlas = rasterize_atlas([head_at(90,217,t,mood,look_down=down) for mood,down,t in choices],work,CHROME,0)
    heads = []
    for i in range(len(choices)):
        x, y = (i%5)*CELL_W, (i//5)*CELL_H
        cell = atlas.crop((x,y,x+CELL_W,y+CELL_H))
        tile = cell.crop(cell.getchannel('A').getbbox())
        heads.append(tile.resize((112,round(tile.height*112/tile.width)),R.LANCZOS))
    return heads


def arm(d, points, *, far=False, palm=False, cover=False):
    sh, el, wr, tip = points
    color = CAST['shirt_dark'] if far else CAST['shirt_light']
    stroke(d, (sh,el,wr), color, 17 if far else 21)
    d.line((el[0]+2,el[1]-9,wr[0]-1,wr[1]-8), fill=CAST['shirt'],width=2)
    x,y = wr
    d.line((x-4,y-8,x-3,y+7),fill=INK,width=3)
    x,y = tip
    if palm:
        shape = ((x-24,y+6),(x-13,y-2),(x-5,y-1),(x+8,y-1), (x+12,y+4), (x+6,y+9),(x-10,y+13),(x-21,y+11))
    elif cover:
        shape = ((x-24,y+3),(x-15,y-10),(x+5,y-14),(x+13,y-5),(x+10,y+11),(x-7,y+15),(x-17,y+11))
    else:
        shape = ((x-23,y+4),(x-17,y-7),(x-7,y-10),(x+1,y-8),(x+4,y-2),(x-1,y+5),(x-9,y+9),(x-19,y+9))
    poly(d,shape,CAST['light_skin'],width=3)
    d.line((x-11,y-2,x-5,y-4,x,y-2),fill=CAST['dark_skin'],width=2)


def actor(image, d, baked, face):
    dy = baked['duck']
    dx = baked['walk']
    fx,fy = baked['foot']
    def p(x,y):
        return x+dx,y+dy
    back_x = 103 + max(0, dx-12)*1.25
    back_y = 621 - 11*math.sin(math.pi*min(1,dx/40))
    stroke(d, (p(114,511),(103+dx*.6,565+dy*.24),(back_x,back_y-3)), CAST['pants_dark'], 22)
    knee = (mix(141+dx,181+dx,(fx-151)/105), 567+dy*.32)
    stroke(d, (p(145,518),knee,(fx,fy-5)), CAST['pants'], 24)
    for x,y in ((back_x,back_y),(fx,fy)):
        round_box(d,(x-17,y-11,x+30,y+8),CAST['hair'],8)
        d.line((x-16,y+5,x+25,y+5),fill=PAPER,width=3)
        d.line((x+1,y-5,x+12,y-7),fill=PAPER,width=2)
    poly(d, tuple(p(x,y) for x,y in ((108,393),(147,393),(150,434),(108,438))),CAST['skin'])
    poly(d, tuple(p(x,y) for x,y in ((95,418),(148,419),(169,431),(173,495),(167,527),
                                    (116,535),(89,524),(86,449))),CAST['shirt'],width=4)
    poly(d, tuple(p(x,y) for x,y in ((90,437),(103,456),(105,507),(165,514),(163,526),(119,532),(91,523))),CAST['shirt_dark'],None)
    d.line((p(104,423),p(121,433),p(145,426)),fill=INK,width=3)
    hatch(d,102+dx,504+dy,6,CAST['shirt_dark'],space=7,length=13)
    image.paste(face,(73+round(dx),321+round(dy)),face)


def cat(d, x, y, n, paw, direction=1):
    phase = math.sin(n*.25) if paw else 0
    def p(a,b):
        return (x+a*direction, y+b)
    stroke(d,(p(-20,0),p(-39,-5),p(-47,-20+phase*7)), '#342837',7)
    oval(d,x,y,28,14,'#312a36')
    for a in (-17,14):
        stroke(d,(p(a,8),p(a+(-2 if a<0 else 6+paw*21),17-paw*19)), '#342837',5)
    poly(d,(p(14,-9),p(15,-29),p(25,-22),p(34,-22),p(43,-30),p(46,-9),p(42,2),p(22,4)), '#39303c')
    poly(d,(p(17,-25),p(20,-17),p(24,-20)), '#a67475',None)
    poly(d,(p(41,-26),p(35,-19),p(42,-17)), '#a67475',None)
    for a in (28,40):
        ex,ey=p(a,-11)
        oval(d,ex,ey,4,2,'#f0c275',None)
    d.line((p(29,0),p(39,-2)),fill='#80616e',width=2)


def key(d, x, y, angle=0, *, broken=0):
    def p(a,b):
        return (x+a*math.cos(angle)-b*math.sin(angle),y+a*math.sin(angle)+b*math.cos(angle))
    poly(d,(p(-1,-5),p(25,-5),p(26,1),p(23,2),p(23,7),p(18,7),p(17,2),p(8,3),p(-1,4)),BRASS)
    oval(d,x,y,11,11,BRASS)
    seal(d,x,y,6,'#765052')
    oval(d,x-1,y,3,3,SHADOW,None)
    d.line((p(6,-3),p(23,-3)),fill=LIGHT,width=2)
    if broken:
        d.line((p(12,-6),p(9,0),p(13,4)),fill=INK,width=3)
        d.line((p(32+broken*9,-4+broken*8),p(39+broken*9,1+broken*8)),fill=BRASS,width=5)


def drain(d, x, y):
    oval(d,x,y,56,18,'#534d56',INK,4)
    oval(d,x,y,46,13,INK,'#9b867e',2)
    for a in range(-37,46,10):
        d.line((x+a-3,y-8,x+a+3,y+8),fill='#827472',width=4)


def folded_map(d,x,y,angle):
    corners=[]
    for a,b in ((-44,-25),(3,-25),(37,-20),(43,22),(4,18),(-41,23)):
        corners.append((x+a*math.cos(angle)-b*math.sin(angle),y+a*math.sin(angle)+b*math.cos(angle)))
    poly(d,corners,'#f0d7a3')
    d.line((corners[1],corners[4]),fill='#a87f67',width=2)
    if abs(angle)<.25:
        d.line((x-34,y+11,x-14,y+4,x-18,y-6,x+12,y-7,x+21,y-3),fill='#923e54',width=2)
        seal(d,x+23,y-1,9)


def fingers(d,x,y,strength,*,from_left=False):
    if strength <= 0:
        return
    reach = 40 + strength*62
    side=-1 if from_left else 1
    def p(a,b):
        return (x+a*side,y+b)
    poly(d, (p(52,32),p(13,21),p(2,12),p(-reach*.54,4),p(-reach,-6),
             p(-reach+4,-13),p(-reach*.52,-1),p(-reach*.83,-23),p(-reach*.78,-28),
             p(-reach*.32,-7),p(-8,-20),p(2,-19),p(3,-7),p(20,1),p(64,5)), '#39263f', None)
    d.line((p(49,13),p(17,9),p(-4,4)),fill='#73516c',width=2)


def props(d, ep, n, retry, baked):
    i=ep.number-23
    x,y=baked['prop']
    a=baked['angle']
    flourish=smooth(n,STRIKE,85)*(1-smooth(n,104,136))
    if i == 0:
        if not retry and n >= 96:
            for k in range(6):
                d.line((303+k*3,599,294+k*5,585-flourish*20),fill='#b9dace',width=2)
        else:
            key(d,x,y,a)
    elif i == 1:
        if n<90 or retry:
            folded_map(d,x,y,a)
        if 49<n<123:
            for k in range(5):
                xa=266+22*k+64*flourish
                d.arc((xa,402+k*11,xa+50,425+k*11),190,343,fill=PAPER,width=2)
    elif i == 2:
        for anchor in (-33,33):
            stroke(d,((x+anchor+32,229),(x+anchor, y-16)), '#957777',3)
        points = ((x-54,y-21-a*23),(x+53,y-19+a*19),(x+54,y+18+a*19),(x-54,y+22-a*23))
        poly(d,points,'#bf8a63',width=4)
        hatch(d,x-45,y-8,12,'#98634d',space=7,length=12)
        seal(d,x,y,12,INK)
        if retry or n <= STRIKE:
            xx,yy=baked['arm'][-1]
            key(d,xx+6,yy-5,-.42)
        else:
            t=smooth(n,STRIKE,88)
            key(d,248+93*t,421-36*t+105*t**3,.73*t)
    elif i == 3:
        poly(d,((x-9,240+25*a),(414,253),(414,612),(x-22,612)), '#556d71',width=5)
        poly(d,((x+11,280+10*a),(392,286),(391,591),(x+1,593)), '#5f7b79', '#374b59',3)
        poly(d,((x+26,305+10*a),(377,310),(376,403),(x+24,405)), '#627d79', '#374b59',2)
        hatch(d,x+20,572,round((390-x)/7),'#374b59',space=7,length=14)
        oval(d,x-5,458,11,13,BRASS)
        key(d,x-13,457,2.9+a,broken=flourish if not retry else 0)
        if not retry and 48<n<90:
            fingers(d,x+65,434, .76*smooth(n,48,64)*(1-smooth(n,80,90)))
    elif i == 4:
        if retry and n>105:
            clock(d, 334, 361, 66, broken=True)
        left,right=cover_motion(n) if retry else (258,408)
        if not retry or n<146:
            round_box(d,(left,300,right,541),'#5d596f',min(32,(right-left)*.45),4)
            for ybar in range(345,536,33):
                d.line((left+9,ybar,right-9,ybar), fill='#81738c',width=2)
            round_box(d,(left-9,437,left+11,459),BRASS,6,3)
        d.line((327,236,x,y),fill=INK,width=9)
        d.line((325,237,x-2,y),fill=BRASS,width=3)
        oval(d,x,y,21,22,BRASS)
        d.arc((x-14,y-15,x+13,y+14),183,340,fill=LIGHT,width=2)
        if retry and n>179:
            wx,wy=baked['arm'][-1]
            clock(d, wx+5,wy-9, 15, broken=True)
    else:
        emerging=flourish if not retry else .21*baked['peek']
        clock(d,x,y,22,-.3*math.floor(n/9),broken=True)
        d.arc((x-18,y-30,x-4,y-16),175,484,fill=LIGHT,width=3)
        if emerging:
            fingers(d, x+35+43*emerging, y-11-21*emerging,emerging,from_left=True)
            d.line((x,y+1,x+29,y-7,x+68*emerging,y-12-16*emerging),fill=SHADOW,width=8)


def stamp(d, frame, ep, n):
    if ep.number <= 25:
        round_box(d, (46,112,137,144), INK, 5, 2, PAPER)
        active = frame < STRIKE or frame >= VISION+30
        fill = '#e07476' if active else '#76506b'
        poly(d,((55,122),(61,119),(66,123),(71,119),(77,122),(77,127),(66,135),(55,127)),fill,None)
        d.rectangle((83,123,128,132),fill='#9abf9e' if active else '#62435c')
    if ep.number >= 24 and (frame >= VISION+12 and frame < RETURN or CLUE+40<=frame<=CLUE+65):
        clock(d, 84,130,20, -.42*math.floor(n/5), broken=ep.number>=26)


def clue_panel(d, index, frame):
    if not 397 <= frame <= 482 or index not in (0,1,4):
        return
    x,y=342,226
    round_box(d, (254,164,431,284), INK,9,3, '#d2aa80')
    round_box(d, (262,172,423,276), '#bd967c' if index == 0 else '#8f7988',5,2)
    if index == 0:
        round_box(d,(x-3,y-7,x+58,y+7),BRASS,3)
        oval(d,x-24,y,31,31,BRASS,INK,3)
        seal(d,x-24,y,22,'#614251')
        oval(d,x-24,y,7,7,INK,None)
        d.arc((x-51,y-27,x+3,y+27),186,289,fill=LIGHT,width=3)
    elif index == 1:
        poly(d,((277,191),(397,186),(410,257),(284,263)), '#f3d9a5')
        d.line((293,245,317,237,304,215,340,215),fill='#9a4d55',width=3)
        seal(d,365,222,22,'#614251')
        oval(d,365,222,4,4,INK,None)
    else:
        clock(d,309,223,28,broken=True)
        clock(d,380,223,35,broken=True,case='#a17b65')


def shot(ep, frame, baked, heads):
    if frame == TOTAL-1:
        frame = 0
        baked = baked[0]
    else:
        baked = baked[frame]
    n, retry = cue_frame(frame)
    i = ep.number-23
    image = stage(ep).copy()
    d = ImageDraw.Draw(image)
    spooky = smooth(n,49,74)*(1-smooth(n,150,200)) if not retry else smooth(frame, CLUE, CLUE+38)
    if i < 5 and spooky:
        a = (401 if i < 3 else 402) - spooky*(21 if i < 2 else 55)
        fingers(d,a,559 if i<2 else 425,spooky*(.21 if i<2 else .94))

    leap = smooth(frame,CLUE-7,CLUE+33)
    cat_x = 400-(60*leap if i<2 else 37*smooth(frame,CLUE-21,CLUE+32))
    if i == 3:
        cat_x += 55 - 84*smooth(frame,CLUE-5,CLUE+53)
    if i == 5 and not retry:
        cat_x += 23*smooth(n,STRIKE,98)
    cat_y = 610 - ((156 if i == 0 else 151)*leap+33*math.sin(math.pi*leap) if i<2 else 0)
    cat_paw = smooth(frame,CLUE,CLUE+29)*(1-smooth(frame,CLUE+52,CLUE+90))
    cat(d,cat_x,cat_y,n,cat_paw,-1)

    mouth = 1 if not retry and STRIKE+6<n<126 else 2 if n>170 and i>0 else 0
    if retry and (n in range(142,146) or n in range(290,295)):
        mouth = 4
    if i == 0 or i == 5 and (not retry or n <= FORK+2):
        arm(d,baked['back'],far=True,palm=i==0)
    actor(image,d,baked,heads[mouth])
    if i in (0,2,5) or i == 4 and retry and n>179:
        arm(d,baked['arm'])
        props(d,ep,n,retry,baked)
    else:
        props(d,ep,n,retry,baked)
        arm(d,baked['arm'])
    if i == 5 and retry and n > FORK+2:
        arm(d,baked['back'],far=True,cover=True)
    if i == 3:
        fx, fy = baked['foot']
        if fx > 197:
            round_box(d,(fx-17,fy-11,fx+30,fy+8),CAST['hair'],8)
            d.line((fx-16,fy+5,fx+25,fy+5),fill=PAPER,width=3)
    if not retry and STRIKE+15<=n<=STRIKE+26:
        xx,yy=baked['prop']
        for a in range(6):
            angle=a*.50-.94
            d.line((xx+math.cos(angle)*30,yy+math.sin(angle)*26-8,
                    xx+math.cos(angle)*48,yy+math.sin(angle)*44-8),fill=LIGHT,width=2)
    if i == 5 and not retry:
        dark=.55*smooth(n,83,119)*(1-smooth(n,129,140))
        if dark:
            image=Image.blend(image,Image.new('RGB',(W,H),'#28212e'),dark)

    # A matched close-up carries both sides of the fork. The wide reveals the cat's clue.
    zoom = .30 * smooth(n, 9, 31) * (1 - smooth(n, 125, 162))
    if i in (0, 1, 5):
        zoom += (.21 if i<2 else .29) * smooth(frame,CLUE+37,CLUE+75)*(1-smooth(frame,NEXT-35,NEXT))
    if zoom:
        image=image.crop((round(224*zoom),round(410*zoom),W-round(291*zoom),H-round(515*zoom))).resize((W,H),R.BICUBIC)
    d=ImageDraw.Draw(image)
    if VISION-28 <= frame < VISION+12 and i >= 25-23:
        zone='#dac08a' if i<4 else '#c0a4cf'
        d.rectangle((30,87,510,793),outline=zone,width=3)
    if VISION<=frame<VISION+12:
        d.rectangle((25,84,515,797),outline='#a75366' if i<3 else '#c9a3c5',width=7)
    if VISION+12<=frame<VISION+30:
        if i < 3:
            rr,gg,bb=image.split()
            image=Image.merge('RGB',(ImageChops.offset(rr,4,0),gg,ImageChops.offset(bb,-4,0)))
            d=ImageDraw.Draw(image)
            for row in range(88+(frame%4),796,5):
                d.line((29,row,511,row),fill='#59455b',width=1)
            if i == 0:
                round_box(d,(207,112,333,150),INK,3,2,PAPER)
                d.text((270,132),'◀ RETRY',font=font(23),fill=PAPER,anchor='mm')
        else:
            grade=ImageOps.colorize(ImageOps.grayscale(image),'#30223f','#ffcbb0')
            image=Image.blend(image,grade,.45)
            d=ImageDraw.Draw(image)
            d.arc((41,101,499,807),185,351,fill='#f1b09c',width=4)
    d=ImageDraw.Draw(image)
    stamp(d,frame,ep,n)
    clue_panel(d,i,frame)
    # Ink panel borders occupy the social UI margin. They never cover the focal action.
    d.rectangle((0,0,W,64),fill=INK)
    d.rectangle((0,811,W,H),fill=INK)
    d.rectangle((0,64,20,811),fill=INK)
    d.rectangle((520,64,W,811),fill=INK)
    d.rectangle((24,72,516,802),outline='#b88e79',width=2)
    d.line((24,76,133,76),fill='#e6bf91',width=2)
    if frame >= NEXT:
        opening = (frame-NEXT)/(TOTAL-1-NEXT)
        return image, opening
    return image, None
