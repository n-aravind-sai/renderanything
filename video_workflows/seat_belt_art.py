"""Native-grid scenery and cutaway artwork for the seat belt episode."""

from functools import lru_cache
import math
import random

from PIL import Image, ImageDraw

from layout import fit_text

SIZE = (640, 360)
INK = "#172c35"
PAPER = "#fff1d4"
BLUE = "#79dfd4"
GOLD = "#ffcb68"
RED = "#f48765"
STEEL = "#9daead"
DEEP = "#253e46"
PILLAR_SHIFT = 99
BELT_GUIDE = (95 + PILLAR_SHIFT, 124)
REEL_IN_CAR = (91 + PILLAR_SHIFT, 272)
SENSOR_IN_CAR = (112 + PILLAR_SHIFT, 286)
BUCKLE = (391, 274)


@lru_cache(maxsize=512)
def label_face(value, size, width, anchor, mono):
    return fit_text(value, "consolab.ttf" if mono else "segoeuib.ttf", size, anchor, width, size + 4)[0]


def label(d, xy, value, size=15, color=PAPER, *, width=600, anchor="lt", mono=False):
    d.text(xy, value, font=label_face(value, size, width, anchor, mono), fill=color, anchor=anchor)


def line(d, points, color, width=1):
    d.line([tuple(map(round, p)) for p in points], fill=color, width=width, joint="curve")


def dot(d, xy, r, fill, edge=None, width=1):
    x, y = xy
    d.ellipse(tuple(map(round, (x-r, y-r, x+r, y+r))), fill=fill, outline=edge, width=width)


def polar(xy, radius, angle):
    return xy[0] + radius*math.cos(angle), xy[1] + radius*math.sin(angle)


def arrow(d, start, stop, color=GOLD, width=2):
    a = math.atan2(stop[1]-start[1], stop[0]-start[0])
    line(d, (start, stop), color, width)
    d.polygon((stop, polar(stop, 8, a+2.6), polar(stop, 8, a-2.6)), fill=color)


def pill(d, xy, value, color=PAPER, *, fill=INK, size=11, width=None):
    x, y = xy
    face = label_face(value, size, 600, "lt", True)
    w = width or math.ceil(face.getlength(value)) + 16
    d.rounded_rectangle((x, y, x+w, y+size+10), 6, fill=fill)
    d.text((x+8, y+5), value, font=face, fill=color, anchor="lt")


def pixel_tree(d, x, y, scale, palette):
    shadow, leaf, lit = palette
    d.rectangle((x-2*scale, y, x+2*scale, y+12*scale), fill="#4b5442")
    for dx, dy, w, h, color in ((-11,-19,24,22,shadow),(-16,-11,30,13,shadow),
                                 (-10,-21,17,11,leaf),(-14,-15,19,12,leaf),
                                 (-7,-24,9,7,lit),(-12,-18,9,5,lit),
                                 (4,-16,6,5,leaf),(-13,-7,5,3,lit)):
        d.rectangle((x+dx*scale,y+dy*scale,x+(dx+w)*scale,y+(dy+h)*scale), fill=color)


def pillar(points):
    return tuple((x + PILLAR_SHIFT, y) for x, y in points)


@lru_cache(maxsize=1)
def countryside():
    img = Image.new("RGB", (1280, 256), "#8ac6c5")
    d = ImageDraw.Draw(img)
    for y, color in ((48,"#99cfca"),(73,"#afd9cc"),(100,"#cce3c9"),(119,"#ece7bd")):
        d.rectangle((0,y,1279,255), fill=color)
    rng = random.Random(86)
    for x in range(0,1280,2):
        for y in range(42,123,3):
            if rng.randrange(10) == 0:
                d.point((x,y), "#d1e7d0")
    d.ellipse((411,37,456,82), fill="#ffdf95")
    for x, y in ((29,56),(236,53),(531,69),(806,55),(1058,65)):
        for dx,dy,w,h in ((0,12,88,5),(12,9,64,4),(25,5,28,4),(37,1,16,4),(61,7,24,4)):
            d.rectangle((x+dx,y+dy,x+dx+w,y+dy+h), fill="#f3e8c8")
    for level, palette, count in ((127,("#588d7b","#72a18a","#8eb69a"),63),
                                   (159,("#2e6e59","#488960","#78aa6a"),41),
                                   (184,("#245546","#397650","#68a465"),24)):
        d.polygon([(0,256),*((x, level + int(math.sin(x/83)*14) + rng.randrange(-4,5))
                            for x in range(0,1281,8)),(1280,256)], fill=palette[0])
        for x in sorted(rng.sample(range(8,1270),count)):
            y = level + rng.randint(-8,14) + int(13*math.sin(x/83))
            pixel_tree(d,x,y,rng.choice((1,1,2)),palette)
    for _ in range(425):
        x,y = rng.randrange(1280),rng.randrange(159,240)
        d.line((x,y,x+rng.randrange(1,7),y),fill=rng.choice(("#417f57","#36754f","#599262","#6b9e69")))
    return img


@lru_cache(maxsize=1)
def cabin_trim():
    img = Image.new("RGBA", SIZE)
    d = ImageDraw.Draw(img)
    d.polygon(((0,0),(640,0),(640,76),(474,56),(238,56),(86,79),(0,112)), fill="#263c40")
    d.polygon(((0,0),(640,0),(640,26),(467,15),(222,23),(68,54),(0,78)), fill="#8f7961")
    d.polygon(((0,0),(640,0),(640,12),(458,6),(194,18),(48,38),(0,54)), fill="#c7a580")
    d.polygon(((0,191),(161,199),(540,181),(640,151),(640,360),(0,360)), fill="#8a7966", outline=INK, width=4)
    d.polygon(((0,207),(133,219),(444,210),(640,177),(640,227),(455,261),(98,264),(0,249)), fill="#ad9675")
    d.polygon(((0,246),(200,260),(492,253),(640,213),(640,360),(0,360)), fill="#4f5b54")
    line(d, ((0,208),(143,215),(485,200),(640,164)),"#ead0a1",3)
    line(d, ((0,245),(193,257),(452,250),(617,221)),"#cfb38a",2)
    d.polygon(((405,228),(525,220),(584,196),(550,221),(504,241),(427,250)), fill="#665747")
    d.polygon(((414,228),(507,221),(541,210),(527,224),(439,245),(415,243)), fill="#d1af83")
    d.rounded_rectangle((526,198,600,212),5,fill=INK)
    d.rounded_rectangle((533,201,592,206),3,fill="#d5c5a2")
    d.polygon(pillar(((50,250),(46,113),(64,61),(125,53),(140,62),(129,97),(113,119),(109,251),
                      (144,297),(135,321),(45,321),(28,294))), fill="#2a4144",outline=INK,width=5)
    d.polygon(pillar(((44,250),(47,112),(66,67),(119,60),(123,71),(90,97),(77,119),(76,251),
                      (102,298),(89,312),(47,312),(36,294))), fill="#a89275")
    d.polygon(pillar(((56,248),(59,119),(72,78),(107,71),(93,94),(73,122),(72,250),(87,294),
                      (52,288))), fill="#cdb08a")
    for y in range(132,248,5):
        line(d, pillar(((57,y),(66,y-2))), "#9f8e73")
    d.polygon(((228,286),(238,163),(253,132),(285,120),(338,132),(351,151),(352,218),(382,265),
               (433,279),(445,304),(426,330),(247,330)), fill="#344747",outline=INK,width=5)
    d.polygon(((246,283),(248,166),(263,144),(285,136),(325,143),(338,160),(335,219),(357,266),
               (333,292),(265,310)), fill="#b47256")
    d.polygon(((259,276),(264,177),(271,156),(290,148),(317,156),(326,177),(320,221),(335,274),
               (314,291)), fill="#ca8c67")
    d.rounded_rectangle((254,106,324,145),10,fill="#ba7e5e",outline=INK,width=4)
    d.rounded_rectangle((261,110,316,124),5,fill="#dba27a")
    d.polygon(((270,278),(337,268),(387,276),(423,290),(430,305),(406,318),(277,312)),
              fill="#ae7258",outline=INK,width=3)
    line(d,((274,284),(338,274),(394,284),(414,291)),"#eab58a",2)
    for x in range(268,311,3):
        for y in range(172+(x%3),266,5):
            d.rectangle((x,y,x+1,y+1), fill="#ad7658")
    d.polygon(((0,321),(151,312),(219,323),(428,326),(640,299),(640,360),(0,360)),fill="#293e42")
    for x in range(15,630,11):
        y=342 + (x*19)%13
        d.line((x,y,x+6,y),fill="#40544f")
    return img


def webbing(d, start, end, phase=0, thickness=14):
    a = math.atan2(end[1]-start[1],end[0]-start[0])
    line(d,(start,end),INK,thickness+5)
    line(d,(start,end),"#9f835b",thickness)
    side = polar((0,0),thickness*.34,a+math.pi/2)
    for sign in (-1, 1):
        line(d, (tuple(p+k*sign for p,k in zip(start,side)),
                 tuple(p+k*sign for p,k in zip(end,side))), "#e1bf84", 1)
    length = math.dist(start,end)
    for index in range(3,int(length)-3,6):
        pos = polar(start,3+(index+phase)%(length-3),a)
        line(d,(polar(pos,thickness*.29,a-math.pi/2),polar(pos,thickness*.29,a+math.pi/2)),"#b69a6a")


def passenger(d, lean, displacement):
    sin_a, cos_a = math.sin(.27*lean), math.cos(.27*lean)
    skin, shade, hair = "#dcad86", "#b17a63", "#45332f"
    jacket, lit, dark = "#48857c", "#79af96", "#305a5d"

    def point(x, y):
        # The torso leans around the pelvis, with the feet and buckle in place.
        return (round(345+(x-345)*cos_a-(y-259)*sin_a),
                round(259+(x-345)*sin_a+(y-259)*cos_a))

    def shape(points, fill, stroke=0):
        d.polygon([point(x,y) for x,y in points], fill=fill, outline=INK if stroke else None, width=stroke or 1)

    def ink(points, fill=INK, width=1):
        line(d, [point(x,y) for x,y in points], fill, width)

    d.polygon(((355,247),(407,249),(453,258),(482,267),(493,278),(498,312),
               (481,315),(464,288),(447,281),(378,276),(352,269)), fill="#32484f",outline=INK,width=3)
    d.polygon(((328,254),(356,248),(397,259),(447,266),(466,279),(471,293),(477,316),
               (480,322),(460,323),(447,297),(442,287),(414,288),(366,281),(343,284),
               (326,275)),fill="#536a74",outline=INK,width=3)
    line(d,((343,265),(360,262),(402,272),(442,276),(455,287),(462,307)),"#849491",2)
    line(d,((378,279),(410,285),(443,284)),"#374f5c",2)
    d.polygon(((450,313),(473,313),(481,319),(498,323),(502,328),(497,333),
               (465,333),(455,328)),fill="#634e48",outline=INK,width=3)
    line(d,((462,328),(490,329),(497,327)),"#a38a70",2)

    shape(((354,166),(372,173),(382,191),(393,218),(413,228),(421,238),
           (410,245),(382,237),(370,223),(356,203)), dark, 3)
    shape(((325,167),(343,159),(358,161),(373,172),(378,193),(367,214),(365,238),
           (372,257),(355,267),(331,267),(314,258),(306,231),(308,202),(316,184)),jacket,3)
    shape(((316,208),(320,184),(333,174),(341,178),(332,197),(327,220),(326,244),
           (332,259),(318,254),(311,232)),lit)
    shape(((362,193),(366,185),(373,183),(368,209),(359,233),(362,253),(353,262),
           (343,262),(343,249),(353,225)), dark)
    ink(((318,247),(327,250),(334,250)), "#aac2a5")
    ink(((331,246),(349,246),(356,241)), dark)

    shape(((332,149),(360,151),(362,166),(352,179),(341,172),(330,166)), skin, 2)
    shape(((337,151),(358,151),(359,163),(351,171),(344,167)),shade)
    shape(((321,171),(331,162),(343,173),(338,183),(330,176)),dark,1)
    shape(((363,167),(369,172),(357,183),(348,178),(357,174)),dark,1)
    shape(((326,123),(335,111),(352,107),(369,111),(377,120),(378,131),(385,140),
           (384,144),(377,146),(377,154),(370,161),(359,163),(349,159),(341,153),
           (335,152),(327,143)),skin,2)
    shape(((330,122),(341,113),(354,110),(366,112),(376,120),(373,126),(363,123),
           (356,127),(351,140),(343,136),(337,145),(339,150),(331,148),(325,137)),hair,2)
    ink(((331,126),(340,118),(352,115),(362,116)),"#765244",2)
    shape(((342,139),(350,137),(353,143),(350,149),(344,149),(341,145)),skin,1)
    ink(((345,142),(349,142),(348,146)),shade)
    shape(((367,138),(375,136),(379,140),(374,144),(368,145),(365,150),(371,155),
           (365,159),(356,157),(358,151),(362,147)),"#c99173")
    ink(((367,130),(371,129),(375,130)),hair,2)
    ink(((368,135),(373,135)),INK)
    ink(((373,151),(377,151)),"#81584a")
    ink(((361,157),(367,158)),shade)

    shoulder=point(323,173)
    lap_anchor,hip=(318,281),(345,266)
    webbing(d,lap_anchor,hip,displacement*33,10)
    webbing(d,hip,BUCKLE,displacement*33,11)
    webbing(d,BELT_GUIDE,shoulder,displacement*80,12)
    webbing(d,shoulder,BUCKLE,displacement*80,13)
    d.rounded_rectangle((383,268,402,285),3,fill=INK,outline="#b9ae94",width=1)
    d.rectangle((390,271,398,274),fill=RED)
    d.line((387,275,391,275),fill="#e5cfaa",width=2)

    shape(((340,183),(349,180),(361,187),(365,201),(361,221),(367,230),
           (391,230),(407,231),(409,241),(398,249),(369,250),(353,245),
           (346,233),(345,216),(340,200)),jacket,2)
    ink(((348,186),(354,188),(359,198),(355,213),(356,228),(365,236),(385,237)),lit,2)
    ink(((352,236),(361,245),(372,246),(394,245)),dark,2)
    shape(((397,231),(410,230),(419,235),(424,240),(423,246),(416,245),(411,242),
           (402,246),(397,241)),skin,2)
    ink(((413,236),(418,238),(421,241)),shade)
    return shoulder


def cabin(displacement, sky, xray=0, revealed=False, lean=None):
    img = Image.new("RGB",SIZE,"#9fcbb6")
    offset = round(sky)%640
    img.paste(countryside().crop((offset,0,offset+640,251)),(0,27))
    img.paste(cabin_trim(),(0,0),cabin_trim())
    d = ImageDraw.Draw(img)
    guide = BELT_GUIDE
    if xray:
        overlay = img.copy()
        od = ImageDraw.Draw(overlay)
        od.polygon(pillar(((54,131),(111,131),(119,239),(147,291),(137,314),(49,314),(39,290))),
                   fill="#385b5c",outline=BLUE,width=2)
        line(od, pillar(((65,144),(64,243),(54,282),(68,304),(129,304))),"#739890",2)
        webbing(od,guide,(REEL_IN_CAR[0]+4,251),displacement*80,10)
        od.rounded_rectangle(pillar(((60,244),(127,293))),6,fill=INK,outline="#d1dac2",width=2)
        if revealed:
            wheel(od,REEL_IN_CAR,19,displacement*4)
            coil=[polar((67+PILLAR_SHIFT,272),2+i*.075,i*.37) for i in range(62)]
            line(od,coil,"#d2bd83")
            line(od,pillar(((119,287),(111,290),(105,282))),STEEL,3)
        else:
            ghost(od,REEL_IN_CAR,18,"#688180")
        img = Image.blend(img,overlay,xray)
        d = ImageDraw.Draw(img)
    d.rounded_rectangle(pillar(((76,111),(113,137))),6,fill="#d9c6a1",outline=INK,width=3)
    d.rounded_rectangle(pillar(((80,117),(109,127))),3,fill=INK)
    if lean is not None:
        end = passenger(d, lean, displacement)
    else:
        end = (237+118*displacement,181+50*displacement)
        webbing(d,guide,end,displacement*94)
        d.rounded_rectangle((end[0]-6,end[1]-8,end[0]+19,end[1]+12),4,fill=STEEL,outline=INK,width=3)
        d.rectangle((end[0]+7,end[1]-3,end[0]+14,end[1]+6),fill=INK)
        d.rounded_rectangle((393,268,414,300),4,fill=INK,outline="#bdaf88",width=1)
        d.rectangle((399,272,409,277),fill=RED)
    return img, end


@lru_cache(maxsize=1)
def bench_plate():
    img = Image.new("RGB", SIZE,"#28484b")
    d = ImageDraw.Draw(img)
    d.rectangle((0,0,639,71),fill="#213b42")
    d.rectangle((0,246,639,359), fill="#263a41")
    d.polygon(((0,79),(401,68),(522,121),(640,130),(640,232),(520,244),(435,267),(0,258)),fill="#416365")
    for y in range(81,259,9):
        for x in range(6+(y%2)*4,640,11):
            if (x*31+y*19)%13<6:
                d.rectangle((x,y,x+2,y),fill="#527673")
    for p in (((0,77),(412,65),(523,119),(640,127)),((0,266),(402,276),(520,250),(640,242))):
        line(d,p,"#79928a",2)
    d.rounded_rectangle((61,87,383,281),20,fill="#436166",outline="#192c33",width=5)
    d.rounded_rectangle((68,94,375,274),17,fill="#345056",outline="#7e9a94",width=2)
    for x,y in ((79,106),(362,107),(82,261),(361,260)):
        dot(d,(x,y),5,STEEL,INK,2)
        line(d,((x-2,y+2),(x+2,y-2)),INK,1)
    return img


CENTER = (222, 179)
BALL = (251, 249)
# The ratchet has a tooth at 36 degrees when the yellow contact mark stops.
LOCK_ANGLE = math.pi/5
CONTACT = polar(CENTER, 62, LOCK_ANGLE)
LOCK_PIVOT = (322, 239)


def wheel(d, xy, radius, theta, *, mark=False):
    body = [polar(xy,radius if i%4 in (1,2) else radius*.91,theta+(i-1.5)*math.tau/80)
            for i in range(80)]
    d.polygon(body,fill=STEEL,outline=INK,width=2)
    dot(d,xy,radius*.79,"#526d70","#d1dbca",2)
    dot(d,xy,radius*.60,"#8d7755","#c4a977",2)
    for r in (.45,.50,.55):
        dot(d,xy,radius*r,None,"#a49167")
    dot(d,xy,radius*.15,STEEL,INK,2)
    line(d,(polar(xy,radius*.25,theta),polar(xy,radius*.56,theta)),GOLD,4)
    if mark:
        a = LOCK_ANGLE + theta
        line(d,(polar(xy,radius*.90,a),polar(xy,radius*.99,a)),GOLD,5)


def ghost(d, xy, radius, color):
    for i in range(18):
        theta=i*math.tau/18
        line(d,(polar(xy,radius,theta),polar(xy,radius,theta+.13)),color,2)


def housing(d, listed, focus, theta, lag, travel, catch, rotation, bar, *, highlight=False):
    cx,cy = CENTER
    cup = BALL
    old = "#506d72"
    if "spring" in listed:
        x,y=113,178
        dot(d,(x,y),30,"#243d44","#82a098",2)
        coil = [polar((x,y), 5+i*.185, i*.263-theta*.4) for i in range(126)]
        line(d,coil, GOLD if focus=="spring" else "#b39b6a",2)
        line(d,((145,y),(160,y)),STEEL,9)
    if "reel" in listed:
        webbing(d,(cx-23,cy-19),(cx-24,69),theta*14,17)
        wheel(d,CENTER,62,theta,mark=True)
    elif "fly" not in listed and "ball" not in listed and "spring" not in listed:
        ghost(d,CENTER,62,old)
    if "fly" in listed:
        r=30
        color=BLUE if focus in ("fly","trip","all") else "#8ab5ac"
        dot(d,CENTER,r,"#335e65",color,2)
        line(d,(polar(CENTER,8,theta),polar(CENTER,r-13,theta)),GOLD,4)
        line(d,(polar(CENTER,18,theta-lag),polar(CENTER,r-5,theta-lag)),color,4)
        dot(d,polar(CENTER,r-5,theta-lag),4,color,INK)
        dot(d,CENTER,6,STEEL,INK,2)
    tooth = polar(CENTER,44+20*catch, -.66+theta*.18)
    if "ring" in listed:
        angles = [(i*math.tau/60 + rotation) for i in range(61)]
        for index,a in enumerate(angles[:-1]):
            if math.pi/7 < (a % math.tau) < math.pi/1.68:
                continue
            line(d,(polar(CENTER,69,a),polar(CENTER,69,angles[index+1])),"#b77950",4)
            if index%3==0:
                line(d,(polar(CENTER,64,a),polar(CENTER,70,a)),"#d69559",3)
        cam = polar(CENTER,69, .48 + rotation)
        d.polygon((polar(cam,9,-1),polar(cam,12,.16),polar(cam,9,1.4),polar(cam,5,3.7)),fill=RED,outline=INK)
    if "trip" in listed:
        pivot = polar(CENTER,34,-.84+theta*.18)
        line(d,(pivot,tooth),INK,12)
        line(d,(pivot,tooth),GOLD,7)
        dot(d,pivot,4,STEEL,INK)
    if "ball" in listed:
        x,y=cup
        d.polygon(((x-24,y-8),(x-15,y+7),(x+15,y+7),(x+24,y-8),(x+28,y-6),
                   (x+20,y+13),(x-20,y+13),(x-28,y-6)), fill="#b1916e",outline=INK,width=2)
        bp=(x+17*travel,y-2-8*travel)
        dot(d,bp,8,STEEL,INK,2)
        dot(d,(bp[0]-2,bp[1]-3),2,"#f5eee1")
    tip = (280,221-13*travel)
    if "lever" in listed:
        arm=((227,231),(253,232-4*travel),(268,230-9*travel),tip)
        line(d,arm,INK,7)
        line(d,arm,BLUE,3)
        dot(d,(227,231),4,STEEL,INK)
    hook=(CONTACT[0],CONTACT[1]+20*(1-bar))
    if "bar" in listed:
        line(d,(LOCK_PIVOT,(301,245-14*bar),hook),INK,17)
        line(d,(LOCK_PIVOT,(301,245-14*bar),hook),"#c6d8cc",10)
        dot(d,LOCK_PIVOT,7,STEEL,INK,2)
        if highlight:
            dot(d,CONTACT,9,None,GOLD,2)
    return {"reel":(cx-18,cy-46),"spring":(113,178),"fly":polar(CENTER,23,theta-lag),
            "trip":tooth,"ring":polar(CENTER,68,-.39+rotation),"lock":hook,
            "ball":(cup[0]+17*travel,cup[1]-2-8*travel),"lever":tip,"all":CONTACT}


def car(d, x, y, p, braking=False):
    d.ellipse((x-113,y+24,x+118,y+44),fill="#303f45")
    shape=((x-113,y+15),(x-109,y-6),(x-95,y-19),(x-61,y-24),(x-28,y-55),(x+32,y-57),
           (x+68,y-24),(x+105,y-15),(x+117,y+1),(x+113,y+23),(x+77,y+31),
           (x-78,y+31),(x-105,y+24))
    d.polygon(shape,fill="#c36349",outline=INK,width=3)
    d.polygon(((x-99,y-11),(x-59,y-18),(x-25,y-48),(x+30,y-50),(x+65,y-17),(x+101,y-9),
               (x+109,y+1),(x-104,y+1)),fill="#e49a6e")
    for pane in (((-51,-17),(-24,-44),(2,-45),(2,-18)),((10,-45),(28,-45),(59,-18),(10,-18))):
        d.polygon(tuple((x+dx,y+dy) for dx,dy in pane),fill="#427074",outline=INK,width=2)
    line(d,((x-30,y-31),(x-17,y-42),(x-11,y-42)),"#97ccc2",2)
    line(d,((x+28,y-43),(x+52,y-19)),"#97ccc2",2)
    d.rectangle((x-108,y-3,x-97,y+6),fill="#ff7156" if braking else "#963d3b")
    d.rectangle((x+105,y-1,x+114,y+7),fill=GOLD)
    line(d,((x-56,y+19),(x+45,y+19)),"#8a4740",3)
    line(d,((x+37,y-11),(x+52,y-11)),"#6a463c",2)
    for dx in (-69,72):
        center = (x+dx,y+24)
        dot(d,center,21,INK,"#101f29",2)
        dot(d,center,12,"#6d8583",STEEL,2)
        for i in range(4):
            line(d,(center,polar(center,9,p+i*math.pi/2)),STEEL,2)
        dot(d,center,3,INK)


def road(offset, a, b=None):
    img = Image.new("RGB",SIZE,"#405456")
    start=round(offset)%640
    img.paste(countryside().crop((start,0,start+640,210)), (0,0))
    d=ImageDraw.Draw(img)
    d.rectangle((0,172,639,199), fill="#d1b484")
    for i in range(26):
        x = (i*29-round(offset*.68))%640
        line(d,((x,177+i%6),(x+6,177+i%6)),"#ae906d")
    for y in (201,278):
        line(d,((0,y),(639,y)), "#e8d0a0",3)
    for i in range(-1,12):
        x = 69*i-round(offset)%69
        d.rectangle((x,251,x+34,254),fill="#dabd81")
    for p,rank in ((a,0), (b,1)):
        if p is not None:
            x=135+round(p[0]*(305 if b is None else 151))+rank*296
            car(d,x,229,p[1],p[2])
    return img
