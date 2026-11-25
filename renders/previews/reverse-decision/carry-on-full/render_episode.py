"""Picture for Reverse Decision's first widescreen episode."""

from argparse import ArgumentParser
from bisect import bisect_right
from collections import OrderedDict
from functools import lru_cache
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "carry-on-board"))

from render_board import (CHROME, GOLD, GRID, INK, PALETTE, TEAL, draw_comic_cat,
                          room, shirt, suitcase, tag_at, terminal)
from render_board_v3 import (ACTION, GAUGE_CROP, HOME_TITLE, carry_on, cradle_back,
                            cradle_front, gauge)
import one_bad_decision_comic as comic
from one_bad_decision_hybrid import joint

FPS = 24
LEN = 270 * FPS
SIZE = (768, 432)
PIXELS = Image.Resampling.NEAREST
ART = Image.Resampling.BILINEAR
FLOOR = 253
ATLAS_SCALE = 2
ATLAS_BATCH = 180
HOLD, REVERSE, FORK = 82 * FPS, 85 * FPS, 105 * FPS
LOOK_BACK = ((85,81.9583333333),(91,78.5),(96,44),(100,23),(104.35,3.4),(105,3))
CUE_FRAMES = (
    (1906, "KLANG", 13, (.73,.20)),
    (1920, "SKRREE", 16, (.73,.24)),
    (1949, "KRRIP", 12, (.68,.17)),
    (1961, "FWISH", 19, (.67,.08)),
    (3408, "TUK", 17, (.70,.28)),
)

comic.ATLAS_COLUMNS = 12
comic.CELL_W = GRID[0] * ATLAS_SCALE
comic.CELL_H = (comic.BOTTOM - comic.TOP) * ATLAS_SCALE


def cap(v):
    return max(0, min(1, v))


def tween(t, start, end):
    v = cap((t-start)/(end-start))
    return v*v*(3-2*v)


def mix(a, b, v):
    return a+(b-a)*v


def pulse(t, start, peak, end):
    return tween(t,start,peak)*(1-tween(t,peak,end))


def camera(cx=90, cy=218, w=160):
    h = w*9/16
    x = max(0, min(GRID[0]-w, cx-w/2))
    return (x, cy-h/2, x+w, cy+h/2)


@lru_cache(maxsize=32)
def face_font(size, filename="segoeuib.ttf"):
    return ImageFont.truetype(filename, size)


def scene(place):
    bg = room("chair").copy() if place == "home" else terminal()
    fg = Image.new("RGBA", GRID)
    return bg, ImageDraw.Draw(bg), fg, ImageDraw.Draw(fg), []


def traveler(parts, draw, x, t, *, y=216, grip=None, other=None, eye=.28, mood=2.,
             pace=0., face=1, uniform=None, raise_foot=0., seated=0.):
    """Art and IK from the channel character. Utensils use the same grip coordinates."""
    step = math.sin(pace)
    lift = abs(step)*1.7 if pace else 0.
    y -= lift
    right = grip or (x+8+step*3, y+15)
    left = other or (x-8-step*3, y+14)
    stance = seated * 8
    feet = ((x-8+step*7+stance,FLOOR-max(0,step)*4),
            (x+5-step*7+stance,FLOOR-max(0,-step)*4-raise_foot))
    # Mirror the entire rig, including the hand targets, for a left-facing shot.
    if face < 0:
        left = 2*x-left[0], left[1]
        right = 2*x-right[0], right[1]
    eyes = .71
    if min((t+.95)%4.37,4.37-(t+.95)%4.37) < .058:
        eyes = 1.18
    art = []
    def head(hx,hy,*args):
        piece = comic.head_at(hx,hy,eyes,mood,clean_nose=True,look_down=eye)
        if uniform:
            piece += (f'<path d="M{hx-5:.2f} {hy-21:.2f}h5m1 0h5m-1 0l1 2" '
                      'stroke="#514149" fill="none" stroke-width="1"/>')
        return piece
    comic.draw_comic_pose(art, draw, x, y, left, right, feet, t, mood, face=head)
    result = "".join(art)
    if uniform:
        palettes = {
            "agent": ("#46566f","#283449","#7385a0"),
            "other": ("#688d93","#3f6979","#9bb3ac"),
            "honey": ("#c79961","#8e5e42","#ebba80"),
        }
        for old,new in zip(("shirt","shirt_dark","shirt_light"),palettes[uniform]):
            result = result.replace(PALETTE[old], new)
    if face < 0:
        result = f'<g transform="translate({2*x:.3f} 0) scale(-1 1)">{result}</g>'
    parts.append(result)


def shadow(draw,x,y,w=31):
    draw.ellipse((x-w/2,y-1,x+w/2,y+2),fill="#71887b")


def tote(draw,x,y,*,tag=False,big=False,swing=0.,handle=0.,cover=0.):
    """Top handle stays on screen through every take/put and wheel move."""
    suitcase(draw,x,y,wide=30 if big else 28,bulge=big)
    hx, hy = x+14, y-5-handle
    if handle:
        draw.line((hx-4,y-3,hx-4,hy),fill=INK)
        draw.line((hx+4,y-3,hx+4,hy),fill=INK)
        draw.line((hx-4,hy,hx+4,hy),fill=INK,width=2)
    if tag and cover < .92:
        tag_at(draw, x+18+swing*(1-cover), y+2)
    return hx,hy


def phone(draw,x,y,*,green=False):
    draw.rounded_rectangle((x-3,y-6,x+3,y+6), radius=1, fill="#383647",outline=INK)
    draw.rectangle((x-2,y-5,x+2,y+3),fill="#f4dba3" if not green else "#a6da8b")
    draw.line((x-1,y-1,x+1,y-1),fill=INK)


def fabric(draw,x,y,tint=0.,small=False):
    if small:
        draw.polygon([(x-3,y-2),(x+1,y-4),(x+3,y-1),(x+2,y+3),(x-4,y+3)],
                     fill="#eddab1",outline=INK)
    else:
        shirt(draw,x,y,tint)


def cat(parts,draw,x,t,*,sit=0., sleeping=False):
    if sleeping:
        z = .31*math.sin(t*2.8)
        parts.append(
            f'<g transform="translate({x:.2f} {251+z:.2f})" stroke="{INK}" stroke-width=".78">'
            '<path d="M-4 3Q-12 5-12 1Q-12-2-7-3" fill="none" stroke="#514351" stroke-width="2"/>'
            '<path d="M-8 0Q-7-6 1-6Q8-6 10-2L10 3Q1 6-8 2Z" fill="#665369"/>'
            '<path d="M-2 0Q-5-4-3-6L-3-9L0-6L4-7L6-10L8-6Q11-1 6 2Q1 4-2 0Z" fill="#715c6e"/>'
            '<path d="m0-2 2 1 2-1m1-1 1 1 2-1m-3 3 2-.2" fill="none" stroke="#e0bb91"/>'
            '<path d="M3 2Q9 2 10 4" fill="none" stroke="#715c6e" stroke-width="2"/></g>')
        return
    art = []
    draw_comic_cat(art,draw,x,t%4.37)
    if sit:
        parts.append(f'<g transform="translate(0 {sit:.2f})">'+"".join(art)+"</g>")
    else:
        parts.extend(art)


def bench(draw):
    draw.rectangle((88,233,125,249),fill="#806b71",outline=INK)
    draw.rectangle((86,231,127,234),fill="#ba9179",outline=INK)


def mound(draw, x=106, y=250):
    draw.ellipse((x-25,y-9,x+24,y+11),fill="#a67976",outline=INK)
    draw.arc((x-22,y-4,x+4,y+9),170,343,fill="#d0a18b",width=2)
    draw.arc((x+2,y-5,x+22,y+6),12,176,fill="#d0a18b",width=2)
    draw.rounded_rectangle((x+12,y+3,x+25,y+8),radius=2,fill="#76636a",outline=INK)


def home_pack(t, second=False):
    bg,d,fg,fd,parts = scene("home")
    bench(d)
    if not second and 10 <= t < 16:
        tag_delta = 5*math.sin((t-11.9)*8)*tween(t,11.8,12.1)*(1-tween(t,13.2,15.2))
        suitcase(d,91,226,wide=29)
        cat(parts,d,mix(56,80,tween(t,10.05,11.9))-.6*math.sin(t*4),t*1.8)
        fd.line((109,224,98+tag_delta,241),fill=INK)
        tag_at(fd,98+tag_delta,241)
        if 11.5 < t < 12.2:
            reach = pulse(t,11.5,11.93,12.2)
            parts.append(f'<path d="M85 255Q90 255 {90+reach*6:.2f} {255-reach*11:.2f}" fill="none" '
                         f'stroke="#716074" stroke-width="1.8" stroke-linecap="round"/>')
        return bg,fg,camera(94,236,113),parts

    b = t if not second else 3.
    lunge = .65*math.sin(b*2.3) + 1.15*pulse(b,0.,.75,2.5)
    closure = tween(b,16.4,22)
    release = tween(t,107.45,111.5) if second else 0.
    unpack = tween(t,111,115.2) if second else 0.
    repack = tween(t,119.3,123.1) if second else 0.
    if second:
        closure = repack
        if unpack > .98:
            mound(d,73,250)
    was_forcing = (1-release)*(1-closure*.24)
    bx, by = 92, 207
    w = round(32 - 6*repack)
    bow = max(.25,was_forcing)
    suitcase(d,bx,by,wide=w,bulge=bow > .35,tag=True)
    # Compression changes the pillow-shaped shell and the fabric at the opening.
    gap = (1-closure)*mix(4,11,release)
    rot = mix(-2,3,closure)
    d.polygon([(93,210),(101,208-gap),(119,210-gap*.66),
               (bx+w-1,213+rot),(108,214),(94,215)],
              fill="#638a89", outline=INK)
    d.line((95,213,109,212-gap*.32,bx+w-2,215+rot),fill=INK,width=1)
    zipper = 99+21*closure
    zy = 211+gap*.15+3*closure
    d.rectangle((zipper-1,zy-1,zipper+2,zy+1),fill="#f0985b",outline="#a65545")
    if closure < .89:
        fabric(d,116,203+3*closure,.8,small=True)
    phone(d,135,230,green=False)
    if not second or t < 114.9:
        for i in range(3):
            d.rectangle((132-i*2,243-i*2,146-i*2,247-i*2),fill=("#aa7775","#d09d81","#e4bd94")[i],outline=INK)
    if second and .03 < unpack < .98:
        sweater_x=mix(111,74,unpack)
        sweater_y=mix(207,247,unpack)-8*math.sin(math.pi*unpack)
        fabric(fd,sweater_x,sweater_y,.81)
        grip=sweater_x-2,sweater_y-5
    else:
        reach = tween(t,107.35,108.6)*(1-tween(t,118,119.3)) if second else (1-tween(b,0,3))*.6
        grip = zipper-reach*7, zy-1-reach*2
    look = .67-.43*pulse(b,5.6,7.3,9.6) + .22*closure
    strength = 6.1 if was_forcing > .45 else 2.
    traveler(parts,d,79-7*release,t,y=208-lunge*was_forcing+(1-release)*.6,
             grip=(grip[0],grip[1]-1.8),other=(89-8*release,217+6*release),eye=look,mood=strength,
             raise_foot=19*was_forcing)
    if (not second or not .03 < unpack < .98) and closure < .89:
        fd.line((zipper+2,zy,zipper+4,zy+2),fill="#522f33",width=2)
        fd.line((zipper+2,zy,zipper+4,zy+2),fill="#f8b668")
    close = tween(b,15.8,18.)*(1-tween(b,21.7,23.2)) if not second else tween(t,117,119)
    opening = b < 5 or second and t < 109
    width = (150 if opening else 146) - 17*close
    return bg,fg,camera(99,213 if opening else 216,width),parts


def walking(t,start,end,*,at_home=False,slim=False,exit_view=False):
    bg,d,fg,fd,parts = scene("home" if at_home else "airport")
    walk = cap((t-start)/(end-start))
    if at_home:
        bench(d)
        if slim:
            mound(d,97,250)
        drop = tween(t,start,start+1.9)
        x = mix(79,161,tween(walk,.18,1))
        bx = mix(109,x+17,drop)
        by = mix(207,226,drop)+(.8*math.sin(t*9) if not slim else .2*math.sin(t*7))
    else:
        drop = 1.
        x = mix(29,85,tween(walk,.0,1))
        bx,by = x+17, 226+(.75*math.sin(t*11) if not slim else .18*math.sin(t*7))
        if not exit_view:
            cradle_back(d)
            cradle_front(fd)
        else:
            bridge(d,141)
    handle = 11*drop
    shadow(d,bx+13,254)
    grip = tote(d,bx,by,tag=True,big=not slim,swing=math.sin(t*4)*2*drop,handle=handle)
    motion = walk > .05 and walk < .98
    p = (x*math.pi/7) if motion else 0.
    traveler(parts,d,x,t,grip=(grip[0]-5,grip[1]+2),pace=p,eye=.15 if motion else .48)
    view = camera(91,218,160)
    if at_home:
        wheel = tween(walk,.7,1.)
        view = camera(mix(100,bx+7,wheel),mix(216,242,wheel),mix(162,91,wheel))
    elif walk < .24:
        wheel = tween(walk,0,.24)
        view = camera(mix(bx+6,90,wheel),mix(242,218,wheel),mix(91,160,wheel))
    return bg,fg,view,parts


def gate_props(draw, *, boarding=False, scanner_active=0.):
    draw.rectangle((0,190,179,210),fill="#c3d0c2")
    draw.rectangle((7,195,83,197),fill="#859f9a")
    draw.rounded_rectangle((115,172,171,187),radius=2,fill="#344d5b",outline=INK)
    draw.line((119,184,165,184),fill="#8aa49c")
    draw.rectangle((112,189,116,245),fill="#657b81",outline=INK)
    draw.rectangle((145,190,149,245),fill="#627881",outline=INK)
    draw.rounded_rectangle((143,206,159,214),radius=2,fill="#334d63",outline=INK)
    draw.polygon([(145,208),(155,208),(155,212),(145,212)],
                 fill="#9ee08d" if scanner_active else "#97b2a6")
    draw.line((154,217,154,246),fill="#485f6b",width=3)
    draw.line((149,246,160,246),fill=INK,width=2)
    draw.rectangle((0,192,84,193),fill="#d8e0c9")
    if not boarding:
        draw.polygon([(126,178),(129,176),(137,177),(142,174),(143,177),(140,181),(126,181)],
                     fill="#d7debb")


def bridge(draw,hall=142):
    draw.rectangle((hall,177,178,246),fill="#576e78",outline=INK)
    draw.rectangle((hall+3,180,178,246),fill="#acbbb4",outline=INK)
    draw.polygon([(hall+3,180),(178,195),(178,235),(hall+3,246)],fill="#c7d1c9")
    draw.line((hall+3,246,178,236),fill="#667e80",width=2)
    draw.line((hall+3,203,178,211),fill="#7c979b",width=2)


def benches(draw):
    for x in (54,81,108):
        draw.rounded_rectangle((x-13,209,x+11,230),radius=3,fill="#718e92",outline=INK)
        draw.rounded_rectangle((x-15,226,x+13,233),radius=2,fill="#90a7a3",outline=INK)
        draw.line((x-10,233,x-12,246),fill="#536b72",width=2)
        draw.line((x+8,232,x+11,246),fill="#536b72",width=2)


def queue(t,correct=False):
    if correct:
        s = t-101
    else:
        s = t
    bg,d,fg,fd,parts = scene("airport")
    cradle_back(d)
    cradle_front(fd)
    if s < 36.95:
        return walking(t,30 if not correct else 131,37 if not correct else 138,
                       slim=correct)
    # Neighbor demonstrates the same gauge, then clears to the right.
    guide = tween(s,36.95,39.1)*(1-tween(s,41.3,43.9))
    if not correct and s < 44:
        passenger_x = 83+65*tween(s,42,44)
        top = 182+35*guide
        if s < 42:
            carry_on(d, top,.0,0,slim=True)
            traveler(parts,d,91,t,y=203+(top-182)*.49,grip=(108,top-3),uniform="honey",eye=.6)
        else:
            other_grip = tote(d,passenger_x+16,226,handle=7)
            traveler(parts,d,passenger_x,t,grip=(other_grip[0]-4,other_grip[1]),uniform="honey",pace=passenger_x*.44)
        shadow(d,59,253)
        h=tote(d,48,226,tag=True,big=True,handle=7)
        traveler(parts,d,32,t,grip=(h[0]-6,h[1]),eye=mix(.08,.68,tween(s,41,43)))
        return bg,fg,camera(101,216,158),parts
    if correct:
        return gauge_pass(t)
    point = pulse(s,43.7,47.95,54.5)
    second_point = pulse(s,54,57,61.1)
    if s < 69.8:
        traveler(parts,d,147,t,y=210,grip=(140-27*max(point,second_point),208+8*point),
                 uniform="agent",face=-1,eye=.36)
    approach=tween(s,44,50.9)
    stage=tween(s,50.9,65.3)
    lift=tween(s,66,78.44)
    x=mix(52,89,approach)+.7*math.sin(s*2.3)*stage*(1-lift)
    bx=mix(x+14,103,lift+(.07*math.sin(s*2.5)*stage*(1-lift)))
    by=mix(226,183,lift)+2*pulse(s,57.9,59.4,64.5)
    if s > 76:
        # Blend directly into the first pose of the approved gauge proof.
        left, right = 104,131
        carry_on(d,by,0,0)
        hand=(108,by-4)
    else:
        h=tote(d,bx,by,tag=True,big=True,handle=6*(1-lift),swing=2*math.sin(s*7)*stage*(1-lift))
        hand=h[0]-5, h[1]
    y=mix(216,201,lift)
    other=(x-10+14*pulse(s,64.3,67.5,72),y+10-5*pulse(s,64.3,67.5,72))
    traveler(parts,d,x,t,y=y,grip=hand,other=other,eye=.55+.2*stage-.08*lift,mood=mix(2,6.2,lift))
    w=mix(171,160,tween(s,44.2,51.1))
    if 58<s<67:
        w -= 22*pulse(s,58,62.4,67)
    return bg,fg,camera(100,214,w),parts


def gauge_pass(t):
    bg,d,fg,fd,parts = scene("airport")
    cradle_back(d)
    if t < 142:
        y = mix(183,217,tween(t,138.5,142))
    else:
        y = mix(217,183,tween(t,143.45,145))
    carry_on(d,y,0,0,slim=True)
    x = 90
    traveler(parts,d,x,t,y=200+(y-183)*.54,grip=(108,y-4),eye=.59-.5*pulse(t,142.15,142.9,144),mood=2.)
    cradle_front(fd)
    return bg,fg,GAUGE_CROP,parts


def gate(t):
    bg,d,fg,fd,parts = scene("airport")
    board = t>=159
    scan = pulse(t,182.8,183.05,183.6)+pulse(t,237.6,237.95,238.55)
    gate_props(d,boarding=board,scanner_active=scan)
    word = "BOARDING" if board else "GATE  4"
    fd.text((120,174),word,fill="#f1dfae",font=face_font(7))
    if t < 173.2:
        benches(d)
    if t < 159:
        p = tween(t,145,151.7)
        a = mix(29,72,p)
        b = 108
        bag_a,bag_b = mix(46,95,p),38
        a_grip = tote(d,bag_a,226,tag=True,handle=9*(1-tween(t,151.1,153.5)),
                      swing=1.8*math.sin(t*6)*(1-tween(t,151.1,154)))
        b_grip = tote(d,bag_b,226)
        a_sit=tween(t,151.6,153.1)
        traveler(parts,d,a,t,y=mix(216,226,a_sit),grip=(a_grip[0]-5-9*a_sit,a_grip[1]-4+8*a_sit),
                 pace=a*.44*(1 if t<151.7 else 0),seated=a_sit,eye=.55)
        traveler(parts,d,b,t,y=226,seated=1,uniform="other",face=-1,eye=.5,
                 grip=(b-9,231))
        return bg,fg,camera(89,220,mix(170,138,tween(t,152,155))),parts
    if t < 173:
        stand_b = tween(t,159.8,162)
        tagged = tween(t,168.1,172.8)
        grab=tween(t,165,168.1)
        a=72
        b=108+27*tagged
        ax,bx=95+39*tagged,38
        h=tote(d,ax,226,handle=8*tween(t,168.3,169.8))
        tote(d,bx,226)
        phone_up=tween(t,163,166.5)
        phone_x,phone_y = 84, mix(229,218,phone_up)
        traveler(parts,d,a,t,y=226-4*tween(t,164.1,168.2),seated=1,
                 eye=mix(.4,-.15,pulse(t,159.4,161.4,166.4))+.35*phone_up,
                 grip=(phone_x-2,phone_y+3))
        if phone_up > .1:
            phone(fd,phone_x,phone_y)
        reach=(mix(101,h[0]-3,grab),mix(230,h[1],grab))
        traveler(parts,d,b,t,y=mix(226,216,stand_b),seated=1-stand_b,uniform="other",
                 face=-1 if t<168.5 else 1,eye=.62,
                 grip=reach,pace=b*.42 if tagged and tagged<.99 else 0.)
        # The hanging face crosses in front of the right hip as the other traveler pulls away.
        tag_at(fd,ax+23+2*math.sin(t*9)*grab,231)
        return bg,fg,camera(mix(96,108,tagged),mix(218,225,grab),mix(155,163,grab)),parts
    if t < 194:
        walk=tween(t,175.5,183.6)
        a=mix(63,91,walk)
        b=mix(135,146,tween(t,173,182.3))
        bx=mix(38,110,walk)
        ax=mix(134,146,tween(t,173,181))
        h_a=tote(d,bx,226,handle=7*tween(t,174.9,177.2))
        h_b=tote(d,ax,226,handle=8,tag=True,swing=2*math.sin(t*5)*tween(t,173,174.4))
        touch=2.8*math.sin((t-188)*3)*pulse(t,187,189.3,192.8)
        traveler(parts,d,a,t,grip=(h_a[0]-5+touch,h_a[1]+touch*.4),
                 eye=.20+.6*tween(t,183.5,187)-.62*tween(t,191.35,192.2),
                 mood=2.1+4*pulse(t,186.7,191.6,193.5),pace=a*.44*(1 if 175.5<t<182.5 else 0))
        traveler(parts,d,b,t,uniform="other",grip=(h_b[0]-9,h_b[1]),eye=.08,
                 other=(b-4,208-5*scan))
        if t < 188:
            phone(fd,a+4,212-2*pulse(t,175,179,184))
        return bg,fg,camera(mix(104,115,tween(t,187,193)),220,mix(168,121,tween(t,187,193))),parts
    if t < 215:
        enter = tween(t,194,206)
        turn = tween(t,200.8,204)
        stop=tween(t,194,200.5)*(1-tween(t,202,210))
        b=147-4*tween(t,205,210)
        a=mix(75,94,enter)
        case_a = mix(99,97,tween(t,207,214))
        case_b = mix(145,128,tween(t,200.8,213.8))
        h_b=tote(d,case_b,226,tag=True,handle=5,swing=3*math.sin(t*4)*pulse(t,194,197,201))
        h_a=tote(d,case_a,226,handle=5)
        wave = 8*pulse(t,199.0,201.6,205.0)
        traveler(parts,d,a,t,grip=(h_a[0]-6,h_a[1]),
                 other=(a+9+wave,218-wave),eye=.22+.47*tween(t,205,214),mood=2.,
                 pace=a*.43 if 194<t<205 else 0.)
        traveler(parts,d,b,t,uniform="other",face=-1 if turn>.47 else 1,
                 grip=(h_b[0]+2,h_b[1]),eye=.05+.62*turn,
                 other=(b+2+4*stop,211))
        return bg,fg,camera(mix(137,116,enter),220,mix(110,150,enter)),parts
    if t < 236:
        raise_plain = pulse(t,220.5,223.8,226.7)
        slide = tween(t,222,226.5)
        leave = tween(t,229,235.8)
        ax,bx = mix(128,99,slide),mix(97,132,slide)+leave*36
        a=mix(94,84,slide)
        b=mix(143,149,slide)+leave*28
        elevate=3*pulse(t,221.9,224,226.6)
        h_a=tote(d,ax,226-elevate,tag=True,handle=6,swing=2*math.sin(t*5)*tween(t,222,225))
        h_b=tote(d,bx,226-28*raise_plain,handle=6)
        ax_old = h_b[0]-7
        bx_old = h_a[0]+3
        change=tween(t,220.6,222.1)
        hand_a=(mix(ax_old,h_a[0]-6,change),mix(h_b[1],h_a[1],change))
        hand_b=(mix(bx_old,h_b[0]-3,change),mix(h_a[1],h_b[1],change))
        show_tag = pulse(t,216.8,218.8,220.7)
        react = pulse(t,217.8,219.25,220.9)
        traveler(parts,d,a,t,y=216-1.6*pulse(t,229,230,232),grip=hand_a,
                 other=(a+10+12*show_tag,215+3*show_tag),eye=.54-.45*tween(t,226,232),mood=2.)
        traveler(parts,d,b,t,y=216-react,grip=hand_b,uniform="other",
                 other=(b-10-11*react,221-9*react),face=-1 if leave<.13 else 1,
                 pace=b*.45 if leave>.06 else 0.,eye=.47-.4*leave-.24*react)
        return bg,fg,camera(mix(116,116,leave),222,mix(141,166,leave)),parts
    x=mix(88,146,tween(t,236,246.4))
    if t>245.5:
        bridge(d,143)
        x = mix(121,160,tween(t,245.5,250))
    h=tote(d,x-28 if t>243.6 else x+7,226,tag=True,swing=2*math.sin(t*8)*tween(t,239,244),handle=8)
    traveler(parts,d,x,t,grip=(h[0]+(5 if t>243.6 else -4),h[1]),pace=x*.46,
             eye=mix(.5,.05,tween(t,239,243)),other=(mix(x+11,151,scan),211))
    if t<242.4:
        phone(fd,mix(x+7,150,scan),mix(210,205,scan),green=bool(scan>.2))
    return bg,fg,camera(121,218,mix(137,172,tween(t,242,247))),parts


def end_cat(t):
    bg,d,fg,fd,parts = scene("home")
    mound(d,106,250)
    if t < 258:
        approach=tween(t,250.7,255.8)
        turn=math.sin((t-255)*3)*pulse(t,255,256.15,258)
        cat(parts,d,mix(51,103,approach)+turn*3,t*1.2,sit=-3*approach)
    else:
        cat(parts,d,106,t,sleeping=True)
    return bg,fg,camera(mix(96,106,tween(t,250,261)),mix(228,242,tween(t,250,263)),
                        mix(144,99,tween(t,250,263))),parts


def trial(t):
    if t < 23:
        return home_pack(t)
    if t < 30:
        return walking(t,23,30,at_home=True)
    if t < 78.5:
        return queue(t)
    bg,fg,view,markup = gauge(t-78.5)
    return bg,fg,view,[markup]


def corrected(t):
    if t < 107.4:
        if 105.46 <= t < 105.79:
            return trial(80.8)
        if 106.24 <= t < 106.55:
            return trial(81.46)
        return trial(3)
    if t < 124:
        return home_pack(t,True)
    if t < 131:
        return walking(t,124,131,at_home=True,slim=True)
    if t < 138:
        return walking(t,131,138,slim=True)
    if t < 145:
        return gauge_pass(t)
    if t < 250:
        return gate(t)
    return end_cat(t)


def source_index(i):
    if i < HOLD:
        return i
    if i < REVERSE:
        return HOLD-1
    if i >= FORK:
        return i
    t = i/FPS
    index = bisect_right([k[0] for k in LOOK_BACK],t)-1
    t0,a = LOOK_BACK[index]
    t1,b = LOOK_BACK[index+1]
    v = (t-t0)/(t1-t0)
    return min(HOLD-1,round(mix(a,b,v)*FPS))


def pose_index(i):
    # Work on twos except for fast cloth and gauge moves, where every frame is authored.
    if round(78.5*FPS)<=i<HOLD or 138*FPS<=i<145*FPS:
        return i
    return (i//2)*2


def native(entry, atlas, n):
    bg, fg, view, _ = entry
    m = ATLAS_SCALE
    x = (n % comic.ATLAS_COLUMNS) * comic.CELL_W
    y = (n // comic.ATLAS_COLUMNS) * comic.CELL_H
    art = atlas.crop((x,y,x+comic.CELL_W,y+comic.CELL_H))
    img = bg.resize((GRID[0]*m,GRID[1]*m),PIXELS)
    img.paste(art,(0,comic.TOP*m),art)
    fg = fg.resize(img.size,PIXELS)
    img.paste(fg,(0,0),fg)
    return img.crop(tuple(round(v*m) for v in view)).resize(SIZE,ART)


def composited(source_ids, work):
    entries = []
    for i in source_ids:
        value=trial(i/FPS) if i<HOLD else corrected(i/FPS)
        entries.append(value)
    markup = ["".join(e[3]) for e in entries]
    atlas = comic.rasterize_atlas(markup,work,CHROME,source_ids[0])
    return {i:native(e,atlas,n) for n,(i,e) in enumerate(zip(source_ids,entries))}


def plate(picture,text,is_dark=True,icon=None):
    draw=ImageDraw.Draw(picture)
    font=face_font(27)
    x,y=38,25
    n=36 if icon else 0
    width=draw.textlength(text,font=font)+n
    draw.rounded_rectangle((x,y,x+width+30,y+49),radius=7,fill=INK if is_dark else "#fff0ca")
    color="white" if is_dark else INK
    if icon=="pause":
        for dx in (0,11):
            draw.rectangle((x+14+dx,y+13,x+19+dx,y+34),fill=color)
    if icon=="rewind":
        for dx in (0,11):
            draw.polygon([(x+13+dx,y+24),(x+24+dx,y+14),(x+24+dx,y+34)],fill=color)
    draw.text((x+14+n,y+5),text,font=font,fill=color)


@lru_cache(maxsize=32)
def lettering(word,size,angle):
    font=face_font(size,"segoeuiz.ttf")
    bb=font.getbbox(word,stroke_width=3)
    label=Image.new("RGBA",(bb[2]-bb[0]+13,bb[3]-bb[1]+13))
    d=ImageDraw.Draw(label)
    color="#ffd67e" if word=="SKRREE" else "#fff2bc"
    d.text((6-bb[0],5-bb[1]),word,font=font,fill=color,stroke_width=3,stroke_fill="#362b38")
    return label.rotate(angle,expand=True,resample=Image.Resampling.BICUBIC)


def graphic(base,i,source,alt=False):
    t = i/FPS
    memory = 105.46<=t<105.79 or 106.24<=t<106.55
    picture = ImageOps.grayscale(base).convert("RGB") if HOLD<=i<FORK or memory else base.copy()
    if i<4.5*FPS:
        draw=ImageDraw.Draw(picture)
        draw.rounded_rectangle((31,25,184,96),radius=7,fill="#fff0ca")
        draw.text((43,29),"ONE WEEK.",font=face_font(23),fill=INK)
        draw.text((43,59),"ONE CARRY-ON.",font=face_font(17),fill=INK)
    if HOLD<=i<REVERSE:
        plate(picture,"TIME STOPPED",icon="pause")
    if REVERSE<=i<FORK:
        src=source//FPS
        plate(picture,f"{src//60:02}:{src%60:02}",icon="rewind")
    for onset,word,length,position in CUE_FRAMES:
        if onset<=i<onset+length:
            fraction=(i-onset)/length
            size=40 if word!="TUK" else 32
            size+=round(5*math.sin(min(1.,fraction*3)*math.pi))
            sfx=lettering(word,size,9 if word=="FWISH" else 6)
            x,y=round(position[0]*SIZE[0]),round(position[1]*SIZE[1])
            picture.paste(sfx,(x,y+round(3*fraction)),sfx)
    if t>269:
        picture=Image.blend(picture,Image.new("RGB",SIZE,INK),tween(t,269,269.96))
    return picture


def render(destination, ranges, *, alternate=False):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg was not found")
    command=[ffmpeg,"-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","768x432",
             "-r","24","-i","-","-an","-vf","scale=1920:1080:flags=bicubic",
             "-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p",
             "-movflags","+faststart",str(destination)]
    output_frames = [i for start,end in ranges for i in range(start,end)]
    sources = [source_index(i) for i in output_frames]
    if alternate:
        sources=[round(mix(80.5,81.14,tween(i/FPS,0,3.1))*FPS) if i<round(3.2*FPS)
                 else round(mix(2.3,4.95,tween(i/FPS,3.2,5))*FPS) for i in output_frames]
    poses=[pose_index(i) for i in sources]
    # Save the handful of frames the rewind uses while the forward pass is already in memory.
    rewind_ids={pose_index(source_index(i)) for i in range(HOLD,FORK)}
    work_frames=OrderedDict()
    with tempfile.TemporaryDirectory(dir=HERE,prefix="picture-") as scratch:
        with subprocess.Popen(command,stdin=subprocess.PIPE) as encode:
            start=0
            while start<len(output_frames):
                end=min(len(output_frames),start+ATLAS_BATCH*2)
                while len(set(poses[start:end]))>ATLAS_BATCH:
                    end-=1
                required=sorted(set(poses[start:end])-work_frames.keys())
                work_frames.update(composited(required,Path(scratch)) if required else {})
                for i,source,pose in zip(output_frames[start:end],sources[start:end],poses[start:end]):
                    final=graphic(work_frames[pose],i,source,alternate)
                    encode.stdin.write(final.tobytes())
                retained={p for p in work_frames if p in rewind_ids or p==poses[end-1]}
                # Rewind images can be dropped after the fork.
                if not output_frames[end-1]<FORK:
                    retained={poses[end-1]}
                work_frames=OrderedDict((p,img) for p,img in work_frames.items() if p in retained)
                start=end
                if len(output_frames)>1000:
                    print(f"{start}/{len(output_frames)} frames",flush=True)
            encode.stdin.close()
            if encode.wait():
                raise RuntimeError("Video encoding failed")


def main():
    args=ArgumentParser(description=__doc__)
    args.add_argument("--mode",choices=("full","opening","gauge","review","payoff"),default="full")
    args.add_argument("--output",type=Path)
    options=args.parse_args()
    mode=options.mode
    if mode=="opening":
        render(HERE/"opening-a.mp4",[(0,5*FPS)])
        render(HERE/"opening-b.mp4",[(0,5*FPS)],alternate=True)
    elif mode=="gauge":
        render(HERE/"gauge-review.mp4",[(78*FPS,92*FPS),(138*FPS,145*FPS)])
    elif mode=="review":
        render(HERE/"motion-review.mp4",[(0,5*FPS),(78*FPS,92*FPS),(137*FPS,146*FPS),
                 (165*FPS,175*FPS),(197*FPS,204*FPS),(220*FPS,231*FPS),(251*FPS,260*FPS)])
    elif mode=="payoff":
        render(options.output or HERE/"payoff-v2-review.mp4",[(165*FPS,174*FPS),
                 (217*FPS,228*FPS)])
    else:
        render(options.output or HERE/"picture-only.mp4",[(0,LEN)])


if __name__ == "__main__":
    main()
