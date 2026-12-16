"""Inked character, sets, props and shadow composite for the single-shot proof."""

from functools import lru_cache
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


W,H = 720,1280
INK = '#231d29'
PAPER = '#ecdbb9'
SKIN, SKIN_HI, SKIN_SH = '#bd7858','#e5a681','#894e49'
SHIRT, SHIRT_HI, SHIRT_SH = '#b85851','#de8063','#7d3e47'
BRASS, GOLD_HI = '#c78f4d','#f4cf83'
LANCZOS = Image.Resampling.LANCZOS


def smooth(frame,a,b):
    t=min(1,max(0,(frame-a)/(b-a)))
    return t*t*(3-2*t)


def oval(d, x, y, rx, ry, color, edge=INK, width=3):
    d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=color,outline=edge,width=width)


def shape(d, points, fill, edge=INK, width=4):
    d.polygon(points,fill=fill)
    if edge is not None:
        d.line((*points,points[0]),fill=edge,width=width,joint='curve')


def bezier(start,bends):
    line=[start]
    for a,b,end in bends:
        prev=line[-1]
        for i in range(1,19):
            t=i/18
            s=1-t
            line.append(tuple(s**3*p+3*s*s*t*q+3*s*t*t*r+t**3*v for p,q,r,v in zip(prev,a,b,end,strict=True)))
    return line


def fill_curve(d, start, bends, color, edge=INK, width=4):
    shape(d,bezier(start,bends),color,edge,width)


def line_curve(d,start,bends,color,width=2):
    d.line(bezier(start,bends),fill=color,width=width,joint='curve')


def stroke(d, points, fill, size, edge=INK, swell=3):
    for tone,width in ((edge,size+swell*2),(fill,size)):
        d.line(points,fill=tone,width=width,joint='curve')
        for x,y in points:
            oval(d,x,y,width*.50,width*.50,tone,None)


def hatching(d,x,y,count,color,space=6,depth=12,angle=-.55):
    for i in range(count):
        v=x+i*space
        d.line((v,y+(i%4)*2,v+depth*angle,y+depth+(i%3)*2),fill=color,width=1+(i%3==2))


@lru_cache(maxsize=1)
def backplate():
    x,y=np.meshgrid(np.arange(W),np.arange(H))
    light=np.exp(-2.1*(((x-484)/430)**2+((y-452)/530)**2))
    corner=np.clip((x+y*.10)/800,.13,1)
    paper=np.random.default_rng(41).normal(0,2.3,size=(H,W,1))
    base=np.array([42,48,61])+corner[:,:,None]*np.array([12,6,3])
    canvas=Image.fromarray(np.clip(base+light[:,:,None]*np.array([120,88,52])+paper,0,255).astype(np.uint8))
    d=ImageDraw.Draw(canvas)
    d.line((0,154,720,126),fill='#5a514e',width=3)
    d.line((0,165,720,137),fill='#292735',width=5)
    for yy in (267,414,557,703):
        d.line((307,yy,719,yy-7),fill='#695b58',width=2)
        d.line((307,yy+3,718,yy-4),fill='#a5876f',width=1)
        for xx in (410+yy%39,619+yy%28):
            d.line((xx,yy+1,xx+3,yy+49),fill='#8b7260',width=1)
            hatching(d,xx+6,yy+4,4,'#796357',space=5,depth=10)
    shape(d,((0,662),(123,648),(118,943),(0,959)),'#39333f')
    d.line((19,685,60,689,51,937),fill='#58515a',width=3)
    hatching(d,24,911,16,'#272536',space=6,depth=16)
    # Window and shelves are drawn into the wall. The right-hand plaster stays readable.
    outer=((38,226),(217,201),(222,457),(38,487))
    shape(d,outer,'#322d3b',width=6)
    inner=((55,242),(198,222),(204,439),(55,468))
    shape(d,inner,'#586771')
    shape(d,((58,243),(197,224),(201,274),(55,329)),'#738184',None)
    shape(d,((56,364),(202,325),(203,440),(56,467)),'#4b5868',None)
    d.line((119,232,123,455),fill='#292634',width=12)
    d.line((57,345,200,319),fill='#292634',width=10)
    for xx,yy in ((72,281),(93,323),(163,260),(179,378),(85,420)):
        d.line((xx,yy,xx+2,yy+30),fill='#889797',width=1)
    shape(d,((28,480),(224,444),(236,461),(40,500)),'#645756')
    for xx in range(307,704,7):
        for yy in range(202+xx%7,811,10):
            if (xx*27+yy*11)%61 < (20 if xx>598 or yy>674 else 6):
                d.point((xx,yy),fill='#5f534f')
    # Low furniture and perspective lines, also visible through the sheet view.
    shape(d,((0,925),(720,922),(720,1280),(0,1280)),'#2b2839',None)
    shape(d,((0,929),(720,913),(720,941),(0,954)),'#4d404b',INK,4)
    for v in range(-300,1200,103):
        d.line((408+(v-408)*.42,940,v,1280),fill='#4b3a4a',width=2)
    for yy in (978,1044,1135,1244):
        d.line((0,yy,720,yy+19),fill='#463748',width=2)
    oval(d,209,1066,129,26,'#221f2d',None)
    return canvas, Image.fromarray(np.clip(67+94*light,0,255).astype(np.uint8))


def shadow_extension(d,x,y,f):
    anticipation=smooth(f,143,152)*(1-smooth(f,153,158))
    reach=smooth(f,151,194)*(1-.13*smooth(f,207,229))
    extent=reach+.17*anticipation
    if not extent:
        return
    # The rim remains planted on the wall. The deformation grows out of that shadow.
    def p(a,b):
        return x+31+(a-31)*extent,y-14+(b+14)*extent
    bends=(
        ((49,-26),(58,-53),(65,-84)),
        ((70,-92),(54,-109),(63,-115)),
        ((69,-120),(79,-108),(84,-104)),
        ((94,-118),(106,-155),(121,-174)),
        ((128,-183),(138,-174),(132,-163)),
        ((126,-151),(117,-130),(117,-125)),
        ((130,-133),(142,-153),(147,-146)),
        ((154,-139),(140,-119),(137,-114)),
        ((147,-121),(157,-135),(161,-127)),
        ((165,-120),(155,-107),(151,-102)),
        ((161,-110),(168,-114),(169,-106)),
        ((168,-95),(153,-81),(145,-76)),
        ((126,-60),(106,-68),(92,-48)),
        ((73,-27),(63,-12),(30,3)),
    )
    fill_curve(d,p(31,-14),[tuple(p(*point) for point in curve) for curve in bends],255,None)


def wall_with_shadow(row,frame):
    plate,strength=backplate()
    cast=Image.new('L',(W,H),0)
    d=ImageDraw.Draw(cast)
    outer,crown,hole = row['cast']
    d.polygon(crown,fill=255)
    d.polygon(hole,fill=0)
    d.polygon(outer,fill=255)
    shadow_extension(d,*row['shadow_origin'],frame)
    cast=Image.composite(cast,Image.new('L',(W,H)),strength)
    cast=cast.filter(ImageFilter.GaussianBlur(2.4))
    # Multiplication keeps the plaster grain and joints visible under the shadow.
    return Image.composite(Image.blend(plate,Image.new('RGB',(W,H),'#211f2b'),.82),plate,cast)


def desk(d):
    shape(d,((278,830),(329,841),(310,1082),(280,1088)), '#5c4144',width=5)
    shape(d,((591,869),(650,863),(632,1094),(601,1097)), '#4c3742',width=5)
    shape(d,((293,863),(618,907),(610,924),(294,890)), '#533942',width=4)
    shape(d,((305,744),(581,741),(666,842),(238,859)), '#a27358',width=6)
    shape(d,((238,859),(666,842),(661,866),(241,885)), '#62434a',width=5)
    shape(d,((254,858),(657,844),(652,851),(253,873)),'#8d5a50',None)
    line_curve(d,(311,752),[((347,750),(367,756),(449,750)),((480,747),(525,748),(573,748))],'#ddaa77',3)
    for x,y,hi in ((300,784,79),(403,800,125),(342,837,93),(488,766,97),(526,820,102)):
        line_curve(d,(x,y),[((x+hi*.29,y-6),(x+hi*.7,y+3),(x+hi,y-4))],'#7d5550',2)
    hatching(d,283,868,39,'#452e3a',space=8,depth=10)
    # A bound notebook holds the pocket watch upright at the start.
    shape(d,((335,727),(409,723),(451,744),(366,758)), '#66817b')
    shape(d,((366,758),(451,744),(449,751),(366,767)), '#e2c197')
    d.line((372,761,445,749),fill='#8f755e',width=2)
    d.line((345,735,398,729),fill='#aac0a5',width=2)


def lamp(d):
    oval(d,291,839,54,12,'#48343d',None)
    oval(d,281,833,44,12,'#3f555b',INK,4)
    d.arc((245,826,312,838),192,348,fill='#8ca39a',width=2)
    stroke(d,((279,829),(284,803),(273,785),(254,778)),'#67827d',10,swell=2)
    fill_curve(d,(216,776),[((220,754),(245,740),(263,754)),((269,761),(275,770),(284,782)),
                         ((262,796),(233,792),(216,776))],'#68837d',INK,4)
    d.line((224,771,233,761,250,755),fill='#a9b7a0',width=3)
    oval(d,256,783,29,7,'#ebbf7d',INK,3)
    d.arc((235,780,275,790),10,163,fill='#ffdfa0',width=3)


def legs(d,lean):
    rear=[(172,833),(148,950),(140,1031)]
    near=[(202,832),(218-6*lean,946),(216,1032)]
    stroke(d,rear,'#33384a',51)
    stroke(d,near,'#465160',52)
    d.line((210,880,212,936,209,1010),fill='#6d7480',width=3)
    for x,y in ((140,1044),(216,1048)):
        fill_curve(d,(x-26,y+13),[((x-34,y-4),(x-23,y-22),(x-13,y-19)),((x+1,y-16),(x+12,y-11),(x+36,y-9)),
                                ((x+46,y-5),(x+45,y+12),(x+32,y+13)),((x+15,y+19),(x-9,y+16),(x-26,y+13))], '#362a37')
        d.line((x-23,y+10,x+38,y+10),fill='#bca889',width=5)
        d.line((x+9,y-9,x+25,y-9),fill='#8c7a76',width=3)


def hero(image,d,row,heads,f):
    breath=row['body_y']
    dx=7*row['effort']-8*row['lean']
    dy=breath
    def p(x,y): return x+dx,y+dy
    legs(d,row['lean'])
    fill_curve(d,p(122,623),[(p(136,603),p(182,601),p(210,616)),(p(234,624),p(240,665),p(229,706)),
                             (p(219,746),p(247,811),p(218,855)),(p(190,865),p(137,865),p(112,849)),
                             (p(99,824),p(111,789),p(110,754)),(p(103,716),p(104,648),p(122,623))],SHIRT,INK,6)
    fill_curve(d,p(112,651),[(p(126,669),p(127,743),p(134,769)),(p(142,810),p(149,831),p(216,842)),
                             (p(196,863),p(137,862),p(112,847)),(p(101,810),p(110,660),p(112,651))],SHIRT_SH,None)
    shape(d,[p(140,591),p(180,589),p(189,624),p(160,641),p(140,619)],SKIN,INK,4)
    shape(d,[p(135,608),p(159,633),p(152,656),p(127,632),p(122,624)],SHIRT_HI,INK,3)
    shape(d,[p(184,611),p(167,633),p(179,655),p(202,630),p(202,623)],SHIRT_HI,INK,3)
    d.line((p(167,647),p(170,683),p(166,779),p(172,849)),fill='#854048',width=3)
    d.line((p(183,694),p(205,691),p(209,708),p(192,713)),fill='#743944',width=2)
    for y in (696,738,783,827):
        x,q=p(170,y)
        oval(d,x,q,3,3,'#cf9270',INK,1)
    hatching(d,*p(125,817),7,'#81444d',space=6,depth=15)

    if f < 10:
        view=0
    elif f < 20:
        view=1
    elif f < 27:
        view=5
    elif 41 <= f <= 43:
        view=7
    elif f < 154:
        view=2
    elif f < 171:
        view=3
    elif f < 176:
        view=6
    elif 207 <= f <= 209:
        view=8
    else:
        view=4
    head=heads[view]
    tilt=3*smooth(f,12,37)-10*smooth(f,144,176)
    head=head.rotate(tilt,resample=Image.Resampling.BICUBIC,center=(89,154))
    image.paste(head,(round(68+dx),round(440+dy)),head)


def sleeve(d,row):
    s,e,w=(tuple(row[k]) for k in ('shoulder','elbow','wrist'))
    dx,dy=w[0]-e[0],w[1]-e[1]
    length=math.hypot(dx,dy)
    axis=(dx/length,dy/length)
    normal=(-axis[1],axis[0])
    sx,sy=s
    ex,ey=e
    wx,wy=w
    inside=(ex+.30*(sx-ex),ey+.30*(sy-ey))
    outside=(ex+.33*(wx-ex),ey+.33*(wy-ey))
    center = [s,*bezier(inside,[(e,e,outside)]),w]
    seams=([],[])
    for i,(x,y) in enumerate(center):
        a,b=center[max(0,i-1)],center[min(len(center)-1,i+1)]
        vx,vy=b[0]-a[0],b[1]-a[1]
        radius=22-6*i/(len(center)-1)
        norm=radius/math.hypot(vx,vy)
        seams[0].append((x-vy*norm,y+vx*norm))
        seams[1].append((x+vy*norm,y-vx*norm))
    shape(d,(*seams[0],*reversed(seams[1])),SHIRT)
    oval(d,sx,sy,21,21,SHIRT, None)
    d.arc((sx-22,sy-22,sx+22,sy+22),180,350,fill=INK,width=4)
    warm = [center[11],*seams[1][11:-1],(wx-normal[0]*13,wy-normal[1]*13),(wx,wy)]
    shape(d,warm,SHIRT_HI,None)
    line_curve(d,(sx-11,sy-8),[((sx-11,sy+17),(ex-12,ey-9),(ex-11,ey+4))],'#dd8a6e',3)
    d.line((ex+4,ey+9,wx+normal[0]*9,wy+normal[1]*9),fill='#9d4b4d',width=3)
    for a in (-4,2):
        px,py=wx+axis[0]*a,wy+axis[1]*a
        d.line((px-normal[0]*14,py-normal[1]*14,px+normal[0]*14,py+normal[1]*14),fill='#633441',width=2)


def grip(d,row,top=False):
    x,y=row['tip']
    wx,wy=row['wrist']
    t=row['grip']
    if top:
        if t<.995:
            return
        fill_curve(d,(x-13,y+6),[((x-8,y+1),(x-1,y-1),(x+3,y+2)),((x+6,y+7),(x+1,y+10),(x-5,y+8)),
                                ((x-9,y+9),(x-12,y+9),(x-13,y+6))],SKIN_HI,INK,2)
        return
    s=11-8*t
    fill_curve(d,(wx-8,wy-1),[((wx-3,wy-9),(x-16,y+9),(x-13,y+1)),((x-9,y-3),(x-1,y-s),(x+2,y-1)),
                             ((x+6,y+2),(x+2,y+8),(x-3,y+9)),((x-1,y+15),(x-10,y+20),(x-17,y+17)),
                             ((x-24,y+16),(wx-11,wy+2),(wx-8,wy-1))],SKIN_HI,INK,3)
    d.line((x-14,y+12,x-9,y+14,x-5,y+12),fill=SKIN_SH,width=2)


def watch(d, row, f):
    x,y=row['watch']
    a=row['roll']
    def p(u,v):
        return x+u*math.cos(a)+v*math.sin(a),y-u*math.sin(a)+v*math.cos(a)
    lx,ly=p(0,-27)
    oval(d,lx,ly,9,9,BRASS,INK,3)
    oval(d,lx,ly,5,5,None,INK,2)
    oval(d,x,y,21.6,22.6,BRASS,INK,4)
    oval(d,x,y,16.9,17.9,'#f5db9f', '#53404a',2)
    d.arc((x-19,y-19,x+19,y+19),187,290,fill=GOLD_HI,width=3)
    for i in range(12):
        n=i*math.tau/12
        d.line((p(math.sin(n)*13,math.cos(n)*13),p(math.sin(n)*15,math.cos(n)*15)),fill='#8b684e',width=1)
    n=.5+.09*min(5, f//20)
    d.line((p(-6,4),p(0,0),p(math.sin(n)*12,-math.cos(n)*12)),fill='#382936',width=2)
    d.line((p(-11,-13),p(-5,-2),p(-1,-3),p(2,5),p(4,7),p(8,14)),fill='#674853',width=2)
    d.line((p(0,1),p(7,-3),p(13,-1)),fill='#866158',width=1)


def cat(d,f):
    x,y=558,795
    lift=smooth(f,143,173)
    line_curve(d,(x+25,y+4),[((x+49,y+10),(x+59,y-8),(x+55,y-22-lift*6))],INK,14)
    line_curve(d,(x+27,y+3),[((x+49,y+7),(x+55,y-9),(x+55,y-21-lift*6))],'#524150',6)
    oval(d,x,y,39,17,'#39303c',INK,4)
    oval(d,x-29,y+12,20,7,'#39303c',INK,3)
    hx,hy=x-20,y-22-13*lift
    fill_curve(d,(hx-24,hy-4),[((hx-25,hy-11),(hx-22,hy-18),(hx-21,hy-28)),
                             ((hx-15,hy-28),(hx-10,hy-15),(hx-9,hy-14)),
                             ((hx,hy-19),(hx+4,hy-16),(hx+9,hy-15)),
                             ((hx+14,hy-26),(hx+20,hy-29),(hx+22,hy-28)),
                             ((hx+26,hy-17),(hx+25,hy-8),(hx+24,hy-4)),
                             ((hx+28,hy+21),(hx-21,hy+17),(hx-24,hy-4))],'#403440')
    shape(d,((hx-20,hy-23),(hx-14,hy-15),(hx-21,hy-11)),'#9b6a70',None)
    shape(d,((hx+21,hy-24),(hx+16,hy-16),(hx+23,hy-12)),'#9b6a70',None)
    oval(d,hx-12,hy-1-4*lift,5,2.7,'#dfb672',None)
    oval(d,hx+7,hy-2-4*lift,5,2.7,'#dfb672',None)
    d.line((hx-5,hy+7,hx,hy+8,hx+3,hy+6),fill='#a47a75',width=2)


def scene(row,heads,f):
    image=wall_with_shadow(row,f)
    d=ImageDraw.Draw(image)
    hero(image,d,row,heads,f)
    desk(d)
    cat(d,f)
    lamp(d)
    sleeve(d,row)
    grip(d,row)
    watch(d,row,f)
    grip(d,row,top=True)
    # Keep the prop and its shadow in the same frame through the entire reveal.
    push=smooth(f,0,69)*14
    if push:
        image=image.crop((round(push*.30),round(push*.55),W-round(push*.45),H-round(push*.80))).resize((W,H),LANCZOS)
    return image


def fonts():
    directory=Path('C:/Windows/Fonts')
    return tuple(ImageFont.truetype(str(directory/name),size) for name,size in (('bahnschrift.ttf',42),('bahnschrift.ttf',25),('consola.ttf',19)))
