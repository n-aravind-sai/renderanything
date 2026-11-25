"""Pixel staging and frame-addressable rewind for the Blockbuster pilot."""

from bisect import bisect_right
from functools import lru_cache
import math
from pathlib import Path
import random

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps


SIZE = (360, 640)
FPS = 30
CENTER = 165
INK = "#100f22"
WHITE = "#f9eee1"
GOLD = "#ffd779"
RED = "#e83053"
MINT = "#78efd0"
NAVY = "#1a315d"


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def ramp(t, start, end):
    return ease((t - start) / (end - start))


def mix(a, b, ratio):
    return round(a + (b - a) * ratio)


@lru_cache(maxsize=72)
def font(size, mono=False):
    return ImageFont.truetype(str(Path("C:/Windows/Fonts") / ("consolab.ttf" if mono else "arialbd.ttf")), size)


def title(d, words, y, size, color=WHITE, *, x=CENTER, width=274, mono=False, stroke=0):
    while d.textlength(words, font(size, mono)) > width:
        size -= 1
    d.text((x, y), words, fill=color, font=font(size, mono), anchor="mt",
           stroke_width=stroke, stroke_fill=INK)


def tag(d, words, y, color=GOLD, *, x=CENTER):
    w = math.ceil(d.textlength(words, font(14, True))) + 22
    left = x - w // 2
    d.polygon([(left, y), (left+w-5, y), (left+w, y+5), (left+w, y+26),
               (left+5, y+26), (left, y+21)], fill=INK)
    d.rectangle((left, y+3, left+2, y+22), fill=color)
    title(d, words, y+7, 14, color, x=x, mono=True)


def shade(d, y0, y1, first, last):
    for y in range(y0, y1, 4):
        p = (y - y0) / max(1, y1 - y0)
        d.rectangle((0, y, SIZE[0], min(y+3, y1)), fill=tuple(mix(a, b, p) for a, b in zip(first, last)))


def city(d, box, seed):
    x, y, right, bottom = box
    d.rectangle(box, fill="#21253f")
    for row in range(y, bottom, 4):
        k = (row-y) / (bottom-y)
        d.rectangle((x, row, right, min(row+3, bottom)), fill=(mix(34, 141, k), mix(37, 82, k), mix(64, 107, k)))
    rng = random.Random(seed)
    bx = x
    while bx < right:
        w, h = rng.randrange(8, 25), rng.randrange(16, 57)
        roof = bottom - h
        d.rectangle((bx, roof, min(bx+w, right), bottom), fill=rng.choice(("#1b1d37", "#29304c", "#302946")))
        for a in range(bx+3, min(bx+w-2, right-2), 5):
            for b in range(roof+5, bottom-3, 6):
                if rng.random() < .28:
                    d.rectangle((a, b, a+2, b+1), fill=rng.choice(("#a97272", "#b69874", "#596484")))
        bx += w+2


def pixel_texture(d, seed, y0, y1, colors):
    rng = random.Random(seed)
    for _ in range(195):
        x, y = rng.randrange(0, 360), rng.randrange(y0, y1)
        d.rectangle((x, y, x+rng.choice((1, 2, 4)), y), fill=rng.choice(colors))


@lru_cache(maxsize=1)
def boardroom():
    image = Image.new("RGB", SIZE)
    d = ImageDraw.Draw(image)
    shade(d, 0, 640, (16, 20, 43), (31, 25, 46))
    for x in (-10, 78, 306):
        d.rectangle((x, 121, x+6, 425), fill="#15182d")
        d.rectangle((x+8, 135, x+9, 398), fill="#343c55")
    d.rectangle((82, 146, 292, 284), fill="#13162e")
    city(d, (87, 151, 286, 280), 17)
    d.rectangle((149, 151, 153, 280), fill="#25283d")
    d.rectangle((219, 151, 224, 280), fill="#25283d")
    d.rectangle((87, 202, 286, 205), fill="#25283d")
    d.rectangle((76, 280, 296, 287), fill="#43415a")
    d.polygon([(105, 22), (242, 22), (263, 55), (84, 55)], fill="#212844")
    d.rectangle((85, 54, 262, 61), fill="#d3a783")
    d.rectangle((94, 56, 253, 58), fill="#ffe2a0")
    for x in (16, 319):
        d.rectangle((x, 206, x+23, 227), fill="#262840")
        d.rectangle((x+8, 215, x+17, 219), fill="#b48b77")
    return image


def head(d, x, y, flip, skin, hair, blink, *, older=False):
    def poly(points, color):
        d.polygon([(x+flip*a, y+b) for a, b in points], fill=color)

    poly([(-19, -47), (11, -47), (22, -37), (22, -27), (28, -22), (28, -17),
          (22, -15), (22, -7), (14, 1), (-12, 1), (-21, -11), (-23, -32)], INK)
    poly([(-17, -43), (11, -43), (18, -35), (18, -26), (24, -21), (24, -19),
          (18, -16), (18, -8), (12, -3), (-10, -3), (-17, -12), (-19, -34)], skin[0])
    poly([(-17, -32), (-10, -32), (-8, -16), (2, -11), (17, -11), (12, -3),
          (-10, -3), (-17, -12)], skin[1])
    poly([(-22, -32), (-22, -43), (-16, -50), (9, -51), (19, -46), (22, -36),
          (13, -36), (7, -41), (-7, -36), (-10, -27), (-16, -27)], hair)
    poly([(-18, -45), (-12, -48), (9, -48), (13, -45), (-8, -44), (-17, -38)],
         "#757594" if older else "#664352")
    poly([(7, -31), (16, -31), (16, -29), (7, -29)], "#522e39")
    poly([(9, -26), (15, -26), (15, -25 if blink else -22), (9, -25 if blink else -22)], INK)
    if not blink:
        poly([(14, -26), (16, -26), (16, -24), (14, -24)], WHITE)
    poly([(10, -12), (18, -13), (18, -11), (10, -10)], "#74404d")


def executive(d, x, y, direction, t, *, netflix=False, action=0):
    x += round(direction*action*6)
    y += round(math.sin(t * 2.2) * 1.3 - action*2)
    skin = ("#e9a286", "#b86960") if netflix else ("#f4c29a", "#b97d73")
    top, shadow, glint = ("#a03054", "#5f2546", "#d6576d") if netflix else ("#2c4272", "#17274a", "#465e87")
    d.rectangle((x-33, y+1, x+33, y+59), fill="#0f142b")
    d.rectangle((x-28, y+6, x+28, y+12), fill="#343754")
    d.polygon([(x-9,y-2),(x+9,y-2),(x+31,y+13),(x+35,y+57),(x-35,y+57),(x-30,y+13)], fill=INK)
    d.polygon([(x-8,y-1),(x+9,y-1),(x+28,y+15),(x+30,y+52),(x-30,y+52),(x-27,y+15)], fill=top)
    d.polygon([(x-27,y+16),(x-15,y+12),(x-19,y+50),(x-31,y+50)], fill=shadow)
    d.line((x-26,y+15,x-13,y+8), fill=glint, width=2)
    d.polygon([(x-9,y+1),(x+10,y+1),(x+2,y+23)], fill="#f5d1ab" if netflix else "#dbdded")
    if not netflix:
        d.polygon([(x-3,y+7),(x+4,y+7),(x+6,y+29),(x+1,y+35),(x-3,y+30)], fill=GOLD)
        d.line((x-1,y+18,x+4,y+20), fill="#c48b53", width=2)
    blink = int(t*12+direction*3) % 45 == 16
    head(d, x, y, direction, skin, "#3d3953" if not netflix else "#34223a", blink, older=not netflix)


def reach(d, x, y, direction, p, *, netflix=False):
    reach_x = x + round(direction*(20+28*p))
    elbow = x + direction*10
    wrist = reach_x - direction*6
    sleeve = "#8e3152" if netflix else "#354d7a"
    # The forearm is in front of the counter. Its contact shadow is detached
    # from the palm so the hand still reads against the warm wood.
    d.line((elbow,y+6,reach_x,y+7), fill="#694454", width=3)
    joint = (x-4*direction,y-30, elbow,y-9, wrist,y-8)
    d.line(joint, fill=INK, width=15, joint="curve")
    d.line(joint, fill=sleeve, width=10, joint="curve")
    d.line((elbow,y-12,wrist,y-11), fill="#ba6178" if netflix else "#6182aa", width=2)
    d.rectangle((wrist-3,y-13,wrist+3,y-3), fill="#eee0cf", outline=INK)
    shape = [(-6,-11),(1,-13),(6,-11),(8,-8),(8,-4),(5,-1),(-3,-1),(-6,-4)]
    d.polygon([(reach_x+direction*a, y+b) for a,b in shape], fill="#f3b992", outline=INK, width=2)
    d.line((reach_x-2*direction,y-10,reach_x+3*direction,y-10), fill="#ffe0b3", width=2)
    d.line((reach_x+3*direction,y-7,reach_x+6*direction,y-7), fill="#aa625d")


def cat(d, x, y, t, paw=0):
    tail = round(math.sin(t*4)*5)
    d.line((x+11, y-6, x+20, y-8, x+25, y-18, x+24+tail, y-24), fill=INK, width=5)
    d.ellipse((x-9, y-18, x+16, y), fill="#100f20")
    d.line((x+5,y-17,x+16,y-14), fill="#55476b", width=2)
    d.polygon([(x-18,y-17),(x-18,y-31),(x-12,y-27),(x-5,y-28),(x+1,y-33),(x+1,y-17),
               (x-3,y-12),(x-15,y-12)], fill="#0d0d1b", outline="#675676")
    d.polygon([(x-16,y-28),(x-13,y-25),(x-16,y-24)], fill="#8c526f")
    d.polygon([(x-3,y-27),(x-1,y-30),(x-1,y-25)], fill="#8c526f")
    blink = round(t*12) % 33 == 19
    for eye in (x-15, x-7):
        d.rectangle((eye,y-21,eye+3,y-21 if blink else y-19), fill=GOLD)
    d.point((x-11,y-17), fill="#f0939a")
    if paw:
        px, py = x-17-round(15*paw), y-5-round(6*paw)
        d.line((x-1,y-4,px,py), fill=INK, width=5)
        d.rectangle((px-2,py-2,px+2,py+1), fill="#4d4261")


def envelope(d, x, y, width, height, wording="", *, mint=False):
    main, edge, line = ("#437e83", "#1f424f", "#83f3cd") if mint else ("#c52143", "#711b40", "#ff7d83")
    d.polygon([(x+2,y+4),(x+width+3,y+4),(x+width-2,y+height+7),(x-4,y+height+7)], fill="#1c152e")
    d.polygon([(x+4,y),(x+width-4,y),(x+width,y+4),(x+width,y+height-2),(x+width-3,y+height),
               (x,y+height),(x,y+4)], fill=edge)
    d.rectangle((x+3,y+3,x+width-3,y+height-4), fill=main)
    d.line((x+4,y+4,x+width//2,y+height//2,x+width-4,y+4), fill=edge, width=2)
    d.line((x+4,y+4,x+width-4,y+4), fill=line, width=2)
    if wording:
        title(d, wording, y+height//2-8, min(32, height-7), WHITE if not mint else MINT,
              x=x+width//2, width=width-13, stroke=1)


def offer(t, *, pilot=False, question=False, reject_at=2.7):
    image = boardroom().copy()
    d = ImageDraw.Draw(image)
    push = ramp(t, .02, .73)
    reject = 0 if pilot or question else ramp(t, reject_at, reject_at+.51)
    choose = ramp(t, .27, .93) if pilot else 0
    executive(d, 66, 298, 1, t, netflix=True, action=(.6+.4*push)*(1-reject))
    executive(d, 263, 298, -1, t, action=max(reject, choose))
    d.polygon([(70,327),(279,327),(376,472),(-16,472)], fill="#542d3f")
    d.polygon([(70,325),(279,325),(376,457),(-16,457)], fill="#9b5961")
    d.line((70,326,279,326), fill="#f6a579", width=3)
    d.line((0,456,360,456), fill="#c27868", width=4)
    for i in range(11):
        d.line((25-i*12, 397+i*4, 320+i*9, 381+i*5), fill="#a96265", width=1)
    left = mix(82, 115, push) - round(25*reject)
    width = 130
    caption = "PILOT" if pilot and choose > .78 else "$50 MILLION"
    if question:
        left = mix(16, 38, ramp(t, 0, .36))
        envelope(d, left, 353, 113, 58, "BUY IT?")
        envelope(d, mix(216, 175, ramp(t, 0, .45)), 353, 113, 58, "TEST IT?", mint=True)
        cat(d, 285, 343, t)
        tag(d, "YOUR CALL", 111)
        title(d, "THE $50M CHOICE", 154, 32)
        return image
    cat(d, 301, 344, t, paw=.32*math.sin(t*3)**2)
    # The sleeve crosses frame center. Forearms have a bounded, separate reach.
    envelope(d, left, 349, width, 59, caption, mint=pilot and choose > .78)
    reach(d, 75, 350, 1, .5*push*(1-reject), netflix=True)
    reach(d, 260, 349, -1, max(reject, choose))
    if pilot:
        tag(d, "WHAT IF?  /  2000", 110, MINT)
        title(d, "TRY A SMALL PILOT", 151, 30, MINT)
    else:
        tag(d, "NETFLIX'S OFFER  /  2000", 106)
        title(d, "BLOCKBUSTER", 145, 36)
        title(d, "SAID NO", 186, 35, GOLD)
        if reject > .88:
            d.line((84,416,219,416), fill="#f57e89", width=2)
            title(d, "OFFER DECLINED", 417, 13, "#ffc2bd", mono=True)
    return image


@lru_cache(maxsize=1)
def desktop():
    image = Image.new("RGB", SIZE)
    d = ImageDraw.Draw(image)
    shade(d, 0, 640, (21, 31, 59), (49, 35, 63))
    for x in range(0, 360, 27):
        d.line((x,90,x,440), fill="#232943")
        d.line((x+2,90,x+2,440), fill="#30304d")
    d.polygon([(0,380),(360,356),(360,477),(0,494)], fill="#5f414d")
    d.polygon([(0,380),(360,356),(360,455),(0,474)], fill="#9b6762")
    d.line((0,380,360,356), width=3, fill="#cf8e74")
    pixel_texture(d, 924, 480, 620, ("#463951", "#3d344d", "#6b435c"))
    return image


def crt(d, x, y, online):
    d.polygon([(x+10,y),(x+144,y),(x+181,y+15),(x+181,y+142),(x+151,y+154),
               (x+1,y+154),(x,y+16)], fill=INK)
    d.polygon([(x+142,y+5),(x+176,y+19),(x+176,y+140),(x+144,y+148)], fill="#7f6574")
    d.rectangle((x+6,y+7,x+149,y+145), fill="#dac1aa")
    d.rectangle((x+8,y+9,x+148,y+15), fill="#fff0d5")
    d.rectangle((x+13,y+21,x+140,y+131), fill="#51435e")
    d.rectangle((x+20,y+28,x+133,y+122), fill="#182d4e")
    d.rectangle((x+22,y+30,x+131,y+46), fill="#922842")
    title(d, "NETFLIX", y+33, 14, WHITE, x=x+77, mono=True)
    for i, color in enumerate(("#f69d66", "#79e0cb", "#cd9eff")):
        x0 = x+30+i*31
        d.rectangle((x0,y+59,x0+23,y+91), fill=color)
        d.rectangle((x0+3,y+63,x0+18,y+74), fill="#503c65")
        d.line((x0+3,y+81,x0+16,y+81), fill="#75485f", width=2)
    d.rectangle((x+32,y+101,x+118,y+115), fill=MINT if online else "#e6b58e")
    title(d, "QUEUED" if online else "ORDER DVD", y+103, 11, INK, x=x+75, mono=True)
    d.rectangle((x+76,y+147,x+102,y+157), fill="#a89188")
    d.rectangle((x+46,y+157,x+126,y+165), fill="#bca390")
    d.rectangle((x+123,y+136,x+133,y+138), fill=MINT)
    for line in range(y+32, y+119, 7):
        d.line((x+23,line,x+26,line), fill="#6c637d")


def mail(t, click, delivery):
    image = desktop().copy()
    d = ImageDraw.Draw(image)
    tag(d, "HOW DVD-BY-MAIL WORKED", 109)
    title(d, "CLICK. MAIL. WATCH.", 151, 30)
    u = ramp(t, click-.38, click)
    crt(d, 72, 192, t >= click)
    px, py = mix(203, 149, u), mix(319, 297, u)
    if t < click+.54:
        d.polygon([(px,py),(px+17,py+13),(px+9,py+13),(px+12,py+21),(px+8,py+23),
                   (px+5,py+16),(px,py+20)], fill=WHITE, outline=INK)
    d.polygon([(63,364),(203,358),(235,384),(85,393)], fill="#e5ceb6", outline=INK)
    for row in range(3):
        for col in range(14):
            x, y = 73 + col*10 + row*4, 368 + row*5 - col//3
            d.rectangle((x,y,x+6,y+2), fill="#705e72")
    d.rectangle((101,383,178,386), fill="#907986")
    s = ramp(t, delivery-.52, delivery+.25)
    if s > 0:
        x, y = mix(352, 173, s), mix(401, 346, s)
        reveal = ramp(t, delivery+.20, delivery+.82)
        if reveal > 0:
            cx, cy = x+49, y+13-round(32*reveal)
            d.ellipse((cx-26,cy-20,cx+26,cy+20), fill="#adc5dd", outline=INK, width=2)
            d.arc((cx-24,cy-19,cx+24,cy+19), 210, 335, fill=MINT, width=4)
            d.arc((cx-23,cy-17,cx+23,cy+17), 10, 110, fill="#eaabd5", width=3)
            d.ellipse((cx-5,cy-4,cx+5,cy+4), fill="#343553")
        envelope(d, x, y+4, 101, 52, "DVD")
    return image


@lru_cache(maxsize=1)
def street():
    image = Image.new("RGB", SIZE)
    d = ImageDraw.Draw(image)
    shade(d, 0, 640, (14, 18, 40), (33, 33, 65))
    city(d, (0, 159, 359, 339), 2006)
    d.rectangle((0, 404, 359, 636), fill="#22283f")
    d.polygon([(0,415),(360,442),(360,471),(0,439)], fill="#44405b")
    d.line((0,439,360,471), fill="#6d4e64", width=3)
    for i in range(7):
        y = 491+i*20
        d.line((0,y,359,y+28), fill="#302d46")
    pixel_texture(d, 14, 465, 640, ("#353554", "#414460", "#553d56"))
    return image


def storefront(t, darken, chapter=True):
    image = street().copy()
    d = ImageDraw.Draw(image)
    tag(d, "REAL HISTORY  /  2010", 105)
    lit = mix(19, 3, darken)
    for row in range(10):
        y = 471 + row*7
        x = 101 - row*5 + round(math.sin(t*4+row)*7)
        d.rectangle((x,y,x+125+row*4,y+1), fill=(37+lit+row,34+lit,57+lit))
    d.polygon([(40,227),(289,224),(323,244),(323,401),(40,418)], fill="#121630")
    d.rectangle((45,231,295,409), fill="#24375d")
    d.rectangle((45,232,295,283), fill="#304776")
    d.polygon([(65,239),(263,239),(275,251),(265,276),(66,276),(54,264),(54,249)], fill="#181b3e")
    title(d, "BLOCKBUSTER", 247, 24, "#ba9465" if darken > .71 else GOLD, width=193)
    for n in range(2):
        x = 56+120*n
        d.rectangle((x,287,x+106,397), fill="#0d142a")
        d.rectangle((x+6,293,x+100,392), fill="#453b58" if darken > .38 else "#9a6271")
        for j in range(5):
            shelf = 313+j*17
            d.rectangle((x+8,shelf,x+98,shelf+2), fill="#2d2b49")
            for k in range(12):
                offset = x+9+k*7
                colors = ("#4c4e69","#725571","#505473") if darken > .38 else ("#f5af80","#6e7292","#b76c77")
                d.rectangle((offset,shelf-10,offset+4,shelf-2), fill=colors[(n+j+k*7)%3])
        d.line((x+51,293,x+51,394), fill="#1e2946", width=3)
    drop = round(92*darken)
    if drop:
        d.rectangle((62,294,156,294+drop), fill="#525871")
        d.rectangle((182,294,276,294+drop), fill="#525871")
        for row in range(0, drop, 6):
            d.line((62,294+row,156,294+row), fill="#353b57")
            d.line((182,294+row,276,294+row), fill="#353b57")
        for x in (62, 182):
            d.line((x,294+drop,x+94,294+drop), fill="#a797a4", width=3)
    d.rectangle((40,282,300,288), fill="#bd846c" if darken < .75 else "#96716c")
    for x in range(20, 359, 19):
        y = (round(t*151)+x*79) % 510
        d.line((x,y,x-5,y+14), fill="#56617b")
    if chapter:
        title(d, "CHAPTER 11", 149, 37, GOLD)
        title(d, "BANKRUPTCY FILING", 194, 17, WHITE, mono=True)
    return image


@lru_cache(maxsize=1)
def rental_wall():
    image = Image.new("RGB", SIZE)
    d = ImageDraw.Draw(image)
    shade(d, 0, 640, (20, 32, 56), (37, 34, 58))
    rng = random.Random(820)
    for side in (12, 187):
        d.rectangle((side-5,199,side+150,374), fill="#141c34")
        for yy in (233, 268, 303, 338, 373):
            d.rectangle((side-2,yy,side+146,yy+4), fill="#52425f")
            d.line((side-2,yy,side+146,yy), fill="#896278")
            for x in range(side+1,side+141,9):
                color = rng.choice(("#6676a1", "#7f4c67", "#66627d", "#a26d72", "#4e707f"))
                top = yy-rng.randrange(17, 25)
                d.rectangle((x,top,x+6,yy-2), fill=color)
                d.line((x+2,top+4,x+4,top+4), fill="#ba9a8b")
    d.polygon([(14,403),(345,406),(360,511),(0,506)], fill="#231e35")
    d.line((0,512,359,523), fill="#3b354d")
    for x in range(-279, 748, 102):
        d.line((180,462,x,639), fill="#312a41")
    return image


def store_badge(d, x, y, enabled):
    color = MINT if enabled else "#b1acc3"
    d.rectangle((x-25,y,x+25,y+34), fill=INK)
    d.rectangle((x-18,y+10,x+18,y+27), fill=NAVY)
    d.polygon([(x-18,y+3),(x+18,y+3),(x+22,y+11),(x-22,y+11)], fill=color)
    for b in (-13, 4):
        d.rectangle((x+b,y+15,x+b+9,y+23), fill="#42596b" if not enabled else "#72998b")
    d.rectangle((x-3,y+14,x+2,y+25), fill="#303c54")
    if enabled:
        d.line((x+16,y+19,x+20,y+23,x+28,y+14), fill=color, width=3)


def return_desk(t, *, contact, order):
    image = rental_wall().copy()
    d = ImageDraw.Draw(image)
    tag(d, "WHAT IF?  /  2000", 107, MINT)
    title(d, "TRY THREE STORES", 148, 30)
    title(d, "BEFORE BUYING", 183, 26, MINT)
    for i, x in enumerate((103,165,227)):
        store_badge(d, x, 222, t > .24 + i*.15)
    executive(d, 64, 327, 1, t, netflix=True, action=.7*ramp(t, contact-.78, contact-.22))
    executive(d, 258, 327, -1, t, action=.16)
    d.polygon([(19,360),(308,360),(348,407),(32,413)], fill="#b7826f", outline=INK)
    d.polygon([(32,410),(348,405),(348,484),(32,499)], fill="#23395d", outline=INK)
    d.line((40,414,346,409), fill="#48809c", width=3)
    d.polygon([(64,427),(264,425),(259,467),(64,474)], fill="#20324f")
    d.line((66,431,261,429), fill="#3b5578")
    d.polygon([(209,352),(281,352),(281,383),(209,383)], fill="#243552", outline=INK)
    d.line((214,355,277,355), fill="#60809e", width=3)
    d.rectangle((214,374,276,380), fill="#101225")
    title(d, "RETURN", 359, 12, WHITE, x=245, mono=True)
    d.rectangle((87,344,137,376), fill="#1b213a")
    d.rectangle((90,346,133,372), fill="#e5bc9e")
    d.rectangle((94,350,129,366), fill="#2f445b")
    d.rectangle((101,354,125,363), fill=MINT if t >= order else "#8396aa")
    d.line((102,378,126,378), width=4, fill="#ca937c")
    x = mix(107, 198, ramp(t, contact-1.0, contact-.13))
    reach(d, 62, 378, 1, ramp(t, contact-1.24, contact-1.0) *
          (1-.62*ramp(t, contact-.92, contact-.50)), netflix=True)
    paw = ramp(t, contact-.38, contact) * (1-ramp(t, contact+.07, contact+.31))
    # The paw meets the sleeve's right edge before it disappears into the slot.
    travel = ramp(t, contact, contact+.50)
    x = mix(x, 225, travel)
    if travel < .95:
        envelope(d, x, mix(373, 374, travel), mix(57, 36, travel), mix(25, 7, travel))
    else:
        d.rectangle((214,374,276,378), fill="#263e49")
        d.rectangle((271,366,276,369), fill=MINT)
        title(d, "DVD RETURNED", 399, 13, MINT, mono=True)
    cat(d, 287, 382, t, paw=paw)
    return image


def pitch_insert(t):
    image = boardroom().copy()
    d = ImageDraw.Draw(image)
    shade(d, 290, 640, (152, 89, 99), (58, 43, 68))
    d.line((0,291,359,291), fill="#d4907b", width=4)
    for i in range(12):
        d.line((0,330+i*19,360,318+i*19), fill="#945c65")
    tag(d, "THE PITCH  /  2000", 108)
    title(d, "LET NETFLIX RUN", 150, 30)
    title(d, "ONLINE RENTALS", 185, 30, GOLD)
    # In this close angle the offer is opened to reveal the thing on sale.
    u = ramp(t, .02, .72)
    x, y = mix(74, 94, u), mix(359, 321, u)
    d.ellipse((x-15,y+65,x+156,y+91), fill="#674158")
    pop = ramp(t, 1.28, 2.15)
    if pop:
        cx, cy = x+65, y+15-round(pop*65)
        d.ellipse((cx-47,cy-41,cx+47,cy+41), fill="#a8bed4", outline=INK, width=3)
        d.arc((cx-45,cy-39,cx+45,cy+39), 185, 308, fill="#ddedff", width=8)
        d.arc((cx-43,cy-37,cx+43,cy+37), 345, 123, fill="#d89dd0", width=9)
        d.arc((cx-41,cy-35,cx+41,cy+35), 42, 125, fill="#88ccbf", width=5)
        d.ellipse((cx-10,cy-9,cx+10,cy+9), fill="#303756", outline="#d5d9e5", width=2)
    envelope(d, x, y+13, 144, 60, "DVD BY MAIL")
    return image


def historical_receipt(t, contact):
    image = desktop().copy()
    d = ImageDraw.Draw(image)
    tag(d, "REAL HISTORY  /  2006", 107)
    title(d, "BLOCKBUSTER", 149, 35)
    title(d, "TOTAL ACCESS", 187, 30, GOLD)
    d.rectangle((49,251,281,405), fill=INK)
    d.rectangle((52,254,278,402), fill="#243a60")
    for i, at in enumerate((81, 245)):
        d.rectangle((at-21,264,at+21,270), fill=("#ad4760","#bd995c")[i])
    store_badge(d, 237, 295, t > contact+.25)
    d.line((115,315,203,315), fill="#728aa3", width=2)
    d.polygon([(201,309),(209,315),(201,321)], fill="#728aa3")
    at = mix(62, 203, ramp(t, contact-.44, contact+.41))
    envelope(d, at, 293, 50, 33)
    title(d, "BY MAIL", 347, 15, WHITE, x=95, mono=True)
    title(d, "IN STORE", 347, 15, WHITE, x=231, mono=True)
    for x, year in ((78,"2000"), (253,"2006")):
        d.rectangle((x-2,380,x+2,385), fill=GOLD)
        title(d, year, 370, 14, GOLD, x=x, mono=True)
    length = mix(78, 253, ramp(t, contact+.35, contact+1.2))
    d.line((78,391,length,391), fill=GOLD, width=2)
    return image


def wipe(old, new, ratio):
    if ratio >= 1:
        return new
    edge = mix(-59, 373, ratio)
    mask = Image.new("L", SIZE)
    m = ImageDraw.Draw(mask)
    m.polygon([(-60,0),(edge,0),(edge+45,640),(-60,640)], fill=255)
    image = Image.composite(new, old, mask)
    d = ImageDraw.Draw(image)
    d.line((edge,0,edge+45,640), fill="#19172f", width=9)
    d.line((edge-5,0,edge+40,640), fill="#db6f75", width=2)
    return image


def push_in(image, amount):
    inset = round(11*amount)
    if not inset:
        return image
    height = round(inset*640/360)
    crop = (inset, height, 360-inset, 640-height)
    return image.crop(crop).resize(SIZE, Image.Resampling.NEAREST)


def controls(image, frame, bar_y=286):
    gray = ImageOps.colorize(ImageOps.grayscale(image), "#101425", "#e5f0f0")
    if frame < 12:
        return Image.blend(image, gray, ramp(frame, 0, 11))
    d = ImageDraw.Draw(gray)
    if frame >= 24:
        for idx in range(5):
            y = (frame*19 + idx*99) % 623
            sliver = image.crop((0,y,360,y+2+(idx%2)))
            # The tracking lines move independently of the scene underneath.
            gray.paste(ImageChops.offset(sliver, (-1)**idx*(6+idx*4), 0), (0,y))
            d.line((0,y+4,360,y+4), fill="#897690")
    d.rectangle((25,bar_y,305,bar_y+60), fill="#15142b", outline="#9299ac", width=2)
    if frame < 24:
        for x in (44,54):
            d.rectangle((x,bar_y+21,x+5,bar_y+41), fill="#ff7186")
        title(d, "TIME STOPPED", bar_y+15, 24, WHITE, x=179, mono=True)
    else:
        for x in (44,55):
            d.polygon([(x,bar_y+32),(x+10,bar_y+22),(x+10,bar_y+42)], fill="#ff7186")
        title(d, "REWIND", bar_y+15, 27, WHITE, x=174, mono=True)
        progress = (frame-24)/50
        d.rectangle((37,bar_y+51,293,bar_y+52), fill="#523c57")
        d.rectangle((37,bar_y+51,mix(37,293,progress),bar_y+52), fill="#ff7186")
    return gray


class Picture:
    def __init__(self, story, captions):
        self.beats = story["beats"]
        self.starts = [beat["frame"] for beat in self.beats]
        self.count = story["count"]
        self.captions = captions
        self.events = {
            "reject": self.local("It passed", 0),
            "click": self.local("movie online", 2),
            "by_mail": self.local("in the mail", 2),
            "shutter": self.local("Chapter Eleven", 3),
            "pilot_stores": self.local("Start with three", 5),
            "pilot_order": self.local("Order online", 5),
            "pilot_return": self.local("at the counter", 5),
            "real_return": self.local("store returns", 6),
        }

    def local(self, phrase, beat):
        return (self.captions.word_frame(phrase, phrase) - self.starts[beat]) / FPS

    def art(self, shot, t):
        if shot == 0:
            return push_in(offer(t, reject_at=self.events["reject"]), ramp(t, .65, 3.2))
        if shot == 1:
            return push_in(pitch_insert(t), ramp(t, .14, 4.0))
        if shot == 2:
            return mail(t, self.events["click"], self.events["by_mail"])
        if shot == 3:
            start = self.events["shutter"]-.32
            return storefront(t, ramp(t, start, start+.83))
        if shot == 4:
            step = round(t*FPS)
            if step < 24:
                frozen = self.art(3, (self.beats[3]["count"]-1)/FPS)
                return controls(frozen, step)
            # Sample the same forward actions in reverse, with a visual jump
            # between eras and a deliberate landing pose at the open offer.
            if step < 39:
                scene, moment = 3, (self.beats[3]["count"]-1)/FPS * (39-step)/15
            elif step < 53:
                scene, moment = 2, (self.beats[2]["count"]-1)/FPS * (53-step)/14
            else:
                scene, moment = 0, (self.events["reject"]+.55) * (75-step)/22
            rewind = controls(self.art(scene, moment), step)
            if step >= 68:
                rewind = Image.blend(rewind, offer(0, pilot=True), ramp(step, 68, 74))
            return rewind
        if shot == 5:
            cut = max(1.02, self.events["pilot_stores"]-.24)
            if t < cut:
                return offer(t, pilot=True)
            desk = return_desk(t-cut, contact=self.events["pilot_return"]-cut, order=self.events["pilot_order"]-cut)
            desk = push_in(desk, .7*ramp(t-cut, 1.35, 4.85))
            return wipe(offer(cut, pilot=True), desk, ramp(t, cut, cut+.27))
        if shot == 6:
            return historical_receipt(t, self.events["real_return"])
        return offer(t, question=True)

    def frame(self, frame, captions=True):
        shot = bisect_right(self.starts, frame)-1
        t = (frame-self.starts[shot])/FPS
        image = self.art(shot, t)
        if t < .27 and shot in (1, 2, 3, 6, 7):
            previous = self.art(shot-1, (self.beats[shot-1]["count"]-1)/FPS)
            image = wipe(previous, image, ramp(t, 0, .27))
        if captions:
            self.caption(image, frame)
        return image

    def caption(self, image, frame):
        words, active = self.captions.caption(frame)
        if not words:
            return
        d = ImageDraw.Draw(image)
        size = 21
        while d.textlength(" ".join(words), font(size)) > 262:
            size -= 1
        ff = font(size)
        w = sum(d.textlength(word, ff) for word in words) + (len(words)-1)*d.textlength(" ", ff)
        x = CENTER - w / 2
        d.rectangle((round(x)-8, 432, round(x+w)+8, 461), fill=INK)
        for idx, word in enumerate(words):
            d.text((round(x), 436), word, font=ff, fill=GOLD if idx == active else WHITE, anchor="lt")
            x += d.textlength(word+" ", ff)


def sample_sheet(rows, path):
    width, height = 180, 320
    sheet = Image.new("RGB", (width*4, (height+24)*len(rows)), INK)
    d = ImageDraw.Draw(sheet)
    for i, row in enumerate(rows):
        for j, (name, image) in enumerate(row):
            x, y = j*width, i*(height+24)
            d.text((x+7,y+5),name,font=font(12,True),fill=WHITE)
            sheet.paste(image.resize((width,height), Image.Resampling.NEAREST), (x,y+24))
    sheet.save(path)


def review(picture, folder):
    s = picture.starts
    mark = [0, 16, s[1]-4, s[1]+41, s[3]-8, s[4]-8,
            s[4]+18, s[4]+52, s[5]+26, s[6]-14, s[7]-18, picture.count-10]
    frames = [(f"{frame/FPS:.2f}s", picture.frame(frame)) for frame in mark]
    sample_sheet([frames[i:i+4] for i in range(0,len(frames),4)], folder/"picture-review.png")
    other = storefront(.16, .86)
    d = ImageDraw.Draw(other)
    title(d, "$50M OFFER", 323, 32, WHITE, stroke=2)
    sample_sheet([[("A / 0.00", picture.frame(0)), ("A / 0.53", picture.frame(16)),
                   ("A / rejection", picture.frame(s[1]-4)), ("B / consequence", other)]], folder/"opening-review.png")
    contact = s[5] + round(picture.events["pilot_return"]*FPS)
    taps = [(f"{frame/FPS:.2f}s", picture.frame(frame)) for frame in (contact-11, contact, contact+6, contact+15)]
    sample_sheet([taps], folder/"cat-contact.png")
    reject = round(picture.events["reject"]*FPS)
    grips = (reject-3, reject+4, reject+11, contact-26)
    sample_sheet([[(f"{frame/FPS:.2f}s", picture.frame(frame)) for frame in grips]], folder/"hands-review.png")
