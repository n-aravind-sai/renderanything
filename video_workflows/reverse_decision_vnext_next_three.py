"""Render three Reverse Decision Shorts with the vNext picture and audio tools."""

import argparse
from dataclasses import dataclass
import math
from pathlib import Path
import tempfile
from typing import Callable

from PIL import Image, ImageChops, ImageDraw, ImageFont

from one_bad_decision_hybrid import between, ramp
from one_decision_episodes import cat
from render import encode, verify
from reverse_decision_batch_scenes import crop, feet_at, pose, pulse
from reverse_decision_vnext import EXPORT, FPS, ROOT, Timeline
from reverse_decision_vnext_audio import Foley, Motor, Note, mix_motion
from reverse_decision_vnext_comic_art import (
    INKED_SIZE, LAYER_SIZE, SMOOTH, Ink, bench_art, curve, draw_poses, finish_ink, hatches, inked_stage,
)


BASELINE = ROOT / "renders" / "reverse-decision" / "vnext-next-three"
INKED = BASELINE.with_name("vnext-next-three-inked")
OUT = INKED.with_name("vnext-next-three-contact-revision")
REVIEW = ROOT / "renders" / "previews" / "reverse-decision-vnext" / "next-three-contact-revision"
CAMERA = crop(117, 224, 114)
TASSEL_INSERT = crop(120, 244, 60)
HOOK_INSERT = crop(119, 216, 59)
INK = "#302737"
SHADOW = "#53516a"
GOLD = "#ffcc78"
CREAM = "#fff1d0"
CORAL = "#e16f77"
DRAG, SWIPE = 46, 202
CLOSE = 224


def outline(d, box, fill, edge=INK, shine=None):
    d.rectangle(box, fill=fill, outline=edge)
    x, y, right, _ = box
    if shine:
        curve(d, (x + 1,y + 1.5),(x + 2,y + .5),(right - 2,y + 1.2),(right - 1,y + 1.4),shine,.42)


def poly(d, vertices, fill, outline_color=None):
    d.polygon(vertices, fill=fill, outline=outline_color)


def line(d, vertices, fill, width=1):
    d.line(vertices, fill=fill, width=width * .73)


def rect(d, x, y, width, height, color):
    d.rectangle((x,y,x+width,y+height),fill=color)


def disc(d, x, y, rx, ry, fill, border=None):
    d.ellipse((x-rx,y-ry,x+rx,y+ry),fill,border)


def spark(d, x, y, size, fill=GOLD):
    pts = []
    for i in range(12):
        a = i * math.pi / 6
        r = size * (1 if i % 2 == 0 else .32)
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    poly(d, pts, fill)


def black_cat(parts, x, y, t=0, paw=None):
    cat(parts, x, y, t, -1)
    parts[-1] = parts[-1].replace("#695576", "#252031").replace("#614c72", "#453852")
    if paw:
        parts.append(f'<path d="M{x-5:.2f} {y+1:.2f} L{paw[0]:.2f} {paw[1]:.2f}" '
                     'stroke="#292238" stroke-width="2.6" fill="none"/>')


def actor(parts, d, x, y, t, left, right, shock=False, crouch=0):
    pose(parts, d, x, y, left, right, feet_at(x, height=4 + crouch), t,
         mood=6.5 if shock else 0, down=.21)


def new_scene():
    props = Image.new("RGBA", LAYER_SIZE)
    return props, Ink(props), []


def robot(d, x, y, active, tick):
    disc(d, x + .7, y + 3.5, 15, 5, "#55536a")
    disc(d, x, y + 1, 14, 6.4, "#393950", INK)
    disc(d, x, y - 1.3, 13.5, 5.8, "#8091a6", "#444d66")
    disc(d, x - 1, y - 2.8, 10, 3.6, "#a1b1b5")
    d.arc((x-12.4,y-6.2,x+11.4,y+2),184,326,fill="#d9ddd0",width=.53)
    d.arc((x-14,y-3,x+14,y+7),23,155,fill=INK,width=.55)
    hatches(d,x-7,y+2.4,7,"#2a3146",spacing=1.65,reach=2.4)
    disc(d, x + 2, y - 2, 2.4, 1.6, "#85efb1" if active else "#e88a83", "#51586f")
    rect(d, x - 8, y + 3, 5, 1, "#c1a2a4")
    if active:
        for i in range(2):
            spin = math.sin(tick * 1.5 + i * math.pi)
            line(d, ((x - 10, y + 2), (x - 14 + 2 * spin, y + 5 - spin)), "#e4c6aa")


def vacuum_scene(n, retry):
    t = n / FPS
    props, d, parts = new_scene()
    clean = retry and n != CLOSE
    release = ramp(n, 204, CLOSE) if clean else 0
    tuck = ramp(n, 34, DRAG) * (1 - release) if clean else 0
    press = pulse(n, 54, 72, 82, 105) if clean else pulse(n, 32, 60, 65, 83)
    fold = ramp(n, 62, 102) if not retry else 0
    wiggle = 1.8*math.sin(n*.54)*pulse(n,110,127,177,195) if fold else 0
    travel = pulse(n, 74, 139, 183, 223) if clean else 0
    vx, vy = 129 + 8 * travel, 250 - 14 * travel
    edge = 116 + 7 * fold
    bend = pulse(n, 12, 33, 78, 105) if clean else 0
    pull_fringe = pulse(n, 17, 32, 35, DRAG) if clean else 0
    ax = 87 + 16*fold + wiggle + 19*bend
    ay = 219 + 5*fold + 17*bend + 6*pull_fringe
    alert = (not retry and n < 60) or n == 0 or n == CLOSE
    tx = 122 - 10*tuck + 2*fold - 6*pull_fringe
    ty = 251 + 9*pull_fringe + 1.5*math.sin(tuck*math.pi) - 5*fold
    hand = between((108+7*bend,236+5*bend), (vx+2,vy-2), press)
    if clean:
        hand = between(hand, (tx+.8,ty-.4), pulse(n,22,34,DRAG,58))
    actor(parts, d, ax, ay, 0 if n in (0, CLOSE) else t, (ax-8,ay+7),
          hand if clean or not fold else (ax+5+wiggle, ay-6),
          shock=fold > .22, crouch=2 * fold)
    shadow = inked_stage(0).copy()
    sd = Ink(shadow)
    poly(sd, ((64+28*fold, 247), (edge-6, 244), (edge+5, 261), (64+29*fold, 266)), "#487b80", INK)
    for i in range(3):
        curve(sd,(66+29*fold,250+i*5),(75+25*fold,251+i*5),(edge-12,248+i*5),(edge,248+i*5),
              "#9ebc9d",.65)
    hatches(sd,69+29*fold,258,11,"#36586a",spacing=1.95,reach=3)
    if fold:
        roll = 11 * fold
        poly(d, ((ax-14,ay+1),(ax+14,ay+4),(ax+19,ay+10),(ax+17,ay+22),(ax-8,ay+24),(ax-15,ay+17)),
             "#4d8786", INK)
        disc(d, ax+15, ay+13, 3+roll*.46, 5+roll*.24, "#79aa97", INK)
        d.arc((ax+11,ay+8,ax+22,ay+17),210,550,fill="#355b70",width=.85)
        for i in range(3):
            line(d, ((ax-12+i,ay+6+i*5),(ax+9,ay+8+i*4)), "#a7c4a8")

    cat_run = pulse(n, 183, SWIPE, 207, CLOSE) if clean else 0
    cx, cy = 138-10*cat_run, 258-7*cat_run
    show_fringe = clean and 28 <= n < 60
    active = (60<=n<120 and not retry) or (72<=n<205 and clean)
    if show_fringe:
        robot(d, vx, vy, active, n)
    lift = pulse(n,34,41,46,53) if clean else 0
    if lift:
        hem = ((109,247),(116,247-4*lift),(118,255),(110,257))
        poly(d,hem,"#62918d",INK)
        line(d,((111,249),(115,248-4*lift),(117,254)),"#acd0ac")
    # The loose ends swing into view before following the hand beneath the hem.
    if tuck < .98:
        for i in range(3):
            start=(115+5*fold,248+i*2-2*lift)
            end=(tx+(i-1)*pull_fringe,ty+i*.95)
            bend1=(start[0]+2,start[1]-.8)
            bend2=(end[0]+1,end[1]+1)
            curve(d,start,bend1,bend2,end,INK,1.55)
            curve(d,start,bend1,bend2,end,GOLD,1.1)
    black_cat(parts, cx, cy, t if cat_run else 0, (tx+2,ty+2) if cat_run > .64 else None)
    if not show_fringe:
        robot(d, vx, vy, active, n)
    if clean and 33 <= n <= DRAG:
        # Keep the pinch in front of the rug edge, with the fringe below the fingers.
        disc(d,tx+.45,ty-.8,1.72,1.35,"#c48567",INK)
        curve(d,(tx-.7,ty-1),(tx-.4,ty-1.5),(tx+.45,ty-1.45),(tx+.9,ty-1.05),
              "#edb18c",.42)
    if alert:
        spark(d, 120, 241, 4, "#ffcd78")
    if 65 <= n <= 91 and not retry:
        spark(d, 119+4*fold, 244-10*fold, 6, "#ffedb5")
        line(d, ((78+22*fold,259),(87+22*fold,257)), "#e6c381")
    if clean and travel > .15:
        for i in range(3):
            dust = (n - i*7) % 25 / 25
            disc(d, vx-10-7*dust, vy-4-7*dust, 1.2, .8, "#dcccc3")
    camera = TASSEL_INSERT if clean and 28 <= n < 81 else CAMERA
    return shadow, props, camera, "".join(parts)


def cake_art(d, x, y, smudge=False):
    if smudge:
        for ox, oy, r in ((0, 0, 5), (-4,-3,2.2), (3,-5,2.1), (5,3,2.0)):
            disc(d, x+ox, y+oy, r, r*.65, "#ed89a1", "#925a78")
        rect(d, x+1, y-2, 2, 1, CREAM)
        return
    outline(d, (x-6,y-4,x+7,y+4), "#bd7777", INK)
    outline(d, (x-7,y-6,x+8,y-2), "#ed9aae", "#814969", "#ffc1c3")
    curve(d,(x-6,y-3),(x-1,y-1),(x+3,y-4),(x+7,y-3),"#f5c3be",.6)
    hatches(d,x-4,y+1.8,6,"#995b69",spacing=1.55,reach=1.4)
    line(d, ((x-5,y+1),(x+5,y+1)), "#f6c6a8")
    rect(d, x, y-9, 2, 4, "#eeac76")
    rect(d, x+2, y-10, 1, 1, GOLD)


def coil(d, start, end):
    (x,y),(ex,ey)=start,end
    dx,dy=ex-x,ey-y
    norm=max(1,math.hypot(dx,dy))
    pts=[start]
    for i in range(1,11):
        s=(-1 if i%2 else 1)*2
        pts.append((x+dx*i/11-dy/norm*s,y+dy*i/11+dx/norm*s))
    pts.append(end)
    line(d, pts, "#51455e", 2)
    line(d, pts[1:-1], "#dfb686")


def gift_scene(n, retry):
    t=n/FPS
    props,d,parts=new_scene()
    background=inked_stage(1).copy()
    bench_art(Ink(background), "#bb8c72")
    turn = ramp(n, 13, DRAG) * (1-ramp(n, 207, CLOSE)) if retry else 0
    strike = ramp(n, 60, 77) if not retry else 0
    serve = ramp(n, 72, 103) * (1-ramp(n, 205, CLOSE)) if retry else 0
    begin, end = (111,220), (136,226)
    mouth=between(begin,(119,222),turn)
    hero_x, hero_y=88-3*strike, 218-2*strike
    contact=between((109,217),(108,219),turn)
    reach = pulse(n, 25, 60, 64, 88) if not retry else pulse(n, DRAG, 72, 76, 91)
    wipe=pulse(n,125,142,159,173) if strike else 0
    actor(parts,d,hero_x,hero_y,0 if n in (0,CLOSE) else t,(hero_x-8,hero_y+8),
          between((105,215),contact,reach) if strike<.3 else between((99,208),(93,199),wipe),
          shock=strike>.26)
    disc(d,135,230,11,2.6,"#6c6d80",INK)
    disc(d,135,229,10,2,"#e9d9b9","#a994a1")
    bx,by=111,224
    length=12+5*turn
    half_height=7-2*turn
    outline(d,(bx-length/2,by-half_height,bx+length/2,by+6),"#479388",INK,"#91c4a3")
    hatches(d,bx-length/2+2,by+2,5,"#355b65",spacing=1.65,reach=2.7)
    outline(d,(bx-2,by-half_height,bx+1,by+6), "#c36372","#9b596e","#f09793")
    if turn:
        disc(d,bx+length/2,by+1,1+2*turn,4*turn,"#4f6875",INK)
    if strike or serve:
        cp=between(mouth,(hero_x+8,hero_y-19),strike) if strike else between(mouth,end,serve)
        coil(d,mouth,cp)
        cake_art(d,*cp,smudge=strike>.88)
    else:
        outline(d,(110-7*(1-turn),215,117+turn,218),"#6bb09d",INK,"#b0d3a0")
        curve(d,(110,216),(101,216),(103,207),(110,216),INK,1.85)
        curve(d,(110,216),(112,206),(119,209),(110,216),INK,1.85)
        curve(d,(110,216),(101,216),(103,207),(110,216),CORAL,1.05)
        curve(d,(110,216),(112,206),(119,209),(110,216),CORAL,1.05)
        line(d,((110,215),(107,219),(104,221)),CORAL,1.55)
        if n < 60 and not retry or n in (0,CLOSE):
            spark(d,113,205,2.2, GOLD)
    if strike:
        for i in range(5):
            x=hero_x+6+(i-2)*5*strike
            y=hero_y-13+i*1.8-8*math.sin(strike*math.pi)
            disc(d,x,y,1,.8,"#f29bac")
    cat_hop=pulse(n,181,SWIPE,208,CLOSE) if retry else 0
    paw=(136,220) if cat_hop>.66 else None
    black_cat(parts,140-1.5*cat_hop,257-33*cat_hop, t if cat_hop else 0,paw)
    if paw and n>SWIPE:
        disc(d,133,219,1.6,1.1,"#e9a7ab")
    return background,props,CAMERA,"".join(parts)


def tape_line(d, points):
    line(d,points,INK,4)
    line(d,points,GOLD,2)
    for i in range(2,len(points),4):
        x,y=points[i]
        rect(d,x,y-1,1,1,"#a67463")


def tape_scene(n, retry):
    t=n/FPS
    props,d,parts=new_scene()
    background=inked_stage(2).copy()
    bench_art(Ink(background), "#a37d83")
    recoil=ramp(n,60,84) if not retry else 0
    wobble=1.6*math.sin(n*.48)*pulse(n,96,114,163,192) if recoil else 0
    grab=pulse(n,20,DRAG,106,115) if retry else 0
    lean=pulse(n,14,42,75,103) if retry else 0
    extend=(1 - ramp(n,72,106) + ramp(n,204,CLOSE)) if retry else 1
    hookx=111+24*extend
    hooky=223-10*extend
    latch=pulse(n,52,72,77,99) if retry else 0
    hand=between((105+17*lean,212), (hookx+.2,hooky-.85),grab)
    if not retry:
        hand=between((105,212),(109,218),pulse(n,23,60,64,88))
    actor(parts,d,88-2*recoil+20*lean,218,0 if n in (0,CLOSE) else t,
          between((80+20*lean,224),(108,216),latch),hand,
          shock=recoil>.1)
    if recoil:
        pts=[]
        for i in range(35):
            a=i*.32
            spread=1-i*.009
            pts.append(between((111+i*.68,223-i*.29),
                               (87+(17*spread+wobble)*math.cos(a),219+(21*spread)*math.sin(a)),recoil))
        tape_line(d, [(111,223),*pts])
        rect(d,pts[-1][0]-2,pts[-1][1]-1,3,1,"#afc0bc")
    else:
        hookx += 4 * pulse(n,177,SWIPE,206,217) if retry else 0
        pts=[(111+(hookx-111)*i/14,223+(hooky-223)*i/14) for i in range(15)]
        tape_line(d,pts)
        hook=((hookx,hooky-2.4),(hookx,hooky+2.1),(hookx-2,hooky+2.1))
        line(d,hook,INK,2.5)
        line(d,hook,"#b1c0c5",1.3)
        if grab > .86:
            # The metal lip remains below the fingertips while the hand travels with it.
            disc(d,hookx+.25,hooky-1.4,1.6,1.05,"#bc7e65",INK)
            curve(d,(hookx-1.1,hooky-1.6),(hookx-.4,hooky-2.2),
                  (hookx+.6,hooky-2.05),(hookx+1.1,hooky-1.65),"#edb18c",.38)
    outline(d,(103,218,116,229),CORAL,INK,"#f6a297")
    disc(d,110,224,3.2,2.8,"#7d5a77","#ac7280")
    d.arc((107.5,221.5,112.5,226.5),216,522,fill="#d3a5a5",width=.36)
    hatches(d,105,225.5,6,"#743c58",spacing=1.34,reach=2)
    rect(d,106,216+(n==60 or retry and n==72),5,2,"#e8af69")
    play=pulse(n,181,SWIPE,208,CLOSE) if retry else 0
    h=between((137,228),(hookx,hooky+3),play)
    disc(d,*h,3.6,1.8,"#ac8aa3",INK)
    disc(d,h[0]+2,h[1]-2,1.2,1.2,"#c4a6b1")
    line(d,((h[0]-3,h[1]),(h[0]-6,h[1]+1)),"#6d5575")
    black_cat(parts,140-1.5*play,257-30*play,t if play else 0,(h[0]+1,h[1]) if play>.7 else None)
    if 60<=n<=80 and not retry:
        spark(d,115,214,4,"#f2c387")
    camera = HOOK_INSERT if retry and 28 <= n < 111 else CAMERA
    return background,props,camera,"".join(parts)


@dataclass(frozen=True)
class Episode:
    slug: str
    title: str
    scene: Callable
    rewind: tuple[int, int, int, int]
    fail_cues: tuple[Foley, ...]
    retry_cues: tuple[Foley, ...]
    notes: tuple[int, int, int]
    description: str
    motor: bool = False
    review_frames: tuple[int, ...] = ()
    cover_frame: int | None = None


EPISODES = (
    Episode("the-vacuum-ate-the-rug", "The Vacuum Ate the Rug", vacuum_scene, (103, 79, 62, 33),
        (Foley(60,"click-toggle-on-firm",-11,.18), Foley(65,"foley-fabric-slide",-10,-.12),
         Foley(83,"foley-fabric-slide",-15,.23,1.4), Foley(103,"notification-failure-wobble",-13),
         Foley(127,"foley-fabric-touch",-21),Foley(172,"foley-fabric-touch",-25,.12,.85)),
        (Foley(DRAG,"foley-fabric-touch",-15), Foley(72,"click-toggle-on-soft",-11,.19),
         Foley(138,"notification-success-soft",-19), Foley(SWIPE,"foley-fabric-slide",-10,.2,1.25)),
        (55, 58, 62), "A robot vacuum catches a loose tassel and rolls up an entire rug. On retry he tucks the fringe away, until the black cat fishes it back out.", True),
    Episode("the-cake-box-had-a-spring", "The Cake Box Had a Spring", gift_scene, (78, 69, 59, 31),
        (Foley(60,"props-box-open",-11,.08,1.35), Foley(65,"move-spring",-13,.08,1.45),
         Foley(77,"props-splash",-9,-.2,1.4), Foley(78,"notification-failure-pluck",-14),
         Foley(142,"foley-fabric-touch",-22,-.15)),
        (Foley(DRAG,"foley-card-slide",-15), Foley(72,"click-clip-soft",-13),
         Foley(103,"foley-glass-touch",-15,.23,1.32), Foley(SWIPE,"click-tap-firm",-11,.19)),
        (60, 64, 67), "A spring-loaded gift launches cake into his face. He rewinds and aims it at a plate, and the black cat gets first dibs on the icing."),
    Episode("the-tape-measure-fought-back", "The Tape Measure Fought Back", tape_scene, (84, 73, 61, 34),
        (Foley(60,"click-latch-firm",-11,.17), Foley(62,"props-zip",-10,.14,1.5),
         Foley(73,"reverse-whoosh-short-soft",-14,-.09,1.2), Foley(84,"impact-light-soft",-13,-.14),
         Foley(114,"move-spring",-22,-.12,1.7)),
        (Foley(DRAG,"click-clip-soft",-15), Foley(72,"click-latch-medium",-13,.16),
         Foley(79,"props-zip",-17,.12,.8), Foley(106,"click-latch-soft",-15), Foley(SWIPE,"click-clip-medium",-10,.21)),
        (52, 56, 59), "He lets a tape measure snap back and gets wrapped up. On retry he guides it with his hand, and the black cat reels in a toy mouse."),
)


def source_frames(ep, timeline):
    failed = tuple(f.frame for f in ep.fail_cues)
    retry = tuple(f.frame for f in ep.retry_cues)
    return [timeline.source(f,failed,retry) for f in range(timeline.total)]


def review_sheet(path, images, frames):
    width,height=135,240
    columns=5
    sheet=Image.new("RGB",(columns*width, math.ceil(len(frames)/columns)*(height+24)),"#242437")
    d=ImageDraw.Draw(sheet)
    for i,(f,image) in enumerate(zip(frames,images,strict=True)):
        x,y=i%columns*width,i//columns*(height+24)
        d.text((x+6,y+4),f"f{f:03d} / {f/FPS:.2f}s",fill=CREAM,font=ImageFont.load_default(size=12))
        sheet.paste(image.resize((width,height),SMOOTH),(x,y+24))
    sheet.save(path)


def audio_for(ep, work, timeline, sources):
    r=timeline.retry
    load=timeline.load
    jumps=[f for f in range(load+12,load+30) if f==load+12 or sources[f]!=sources[f-1]]
    foley=(*ep.fail_cues, *(Foley(r+cue.frame,cue.sound,cue.db,cue.pan,cue.speed) for cue in ep.retry_cues),
           Foley(load,"digital-power-down",-13),Foley(load+12,"digital-glitch-clear",-14),
           Foley(load+30,"notification-success-soft",-15),Foley(timeline.total-1,"click-clip-soft",-14))
    a,b,c=ep.notes
    notes=(Note(0,a,15,-20),Note(24,b,14,-23),Note(47,c,12,-18),Note(60,a-12,13,-17,"chip"),
           Note(ep.rewind[0],a-12,19,-16,"chip"),Note(119,b-12,26,-24),Note(163,a,23,-23),
           Note(212,b-12,27,-25),Note(load,a-12,10,-17,"chip"),
           *(Note(f,p,4,-17,"chip") for f,p in zip(jumps,(a,b,c,c+4),strict=True)),
           Note(load+30,c+7,16,-15,"bell"),Note(r+11,a,15,-21),Note(r+DRAG,c,14,-20),
           Note(r+72,b,12,-18),Note(r+104,c+5,20,-19,"bell"),Note(r+149,c,18,-22),
           Note(r+SWIPE,c+12,7,-16,"chip"),Note(r+215,a,8,-20),Note(539,a+4,1,-20))
    motors=(Motor(60,116,((0,70),(.23,200),(.5,232),(1,65))),
            Motor(r+72,r+197,((0,72),(.19,146),(.65,170),(1,118)))) if ep.motor else ()
    return mix_motion(work,timeline.total,FPS,foley,notes,motors,r+SWIPE)


def render_episode(ep, output, review_only):
    timeline=Timeline(rewind=ep.rewind)
    sources=source_frames(ep,timeline)
    r=timeline.retry
    cover_frame=ep.rewind[0] if ep.cover_frame is None else ep.cover_frame
    marks={0,59,60,ep.rewind[0],269,270,287,300,r,r+DRAG,r+72,r+106,r+SWIPE,r+214,539,
           cover_frame,*ep.review_frames}
    if ep.scene in (vacuum_scene,tape_scene):
        marks.update({r+28,r+34,r+40,r+52,r+82,r+94,r+114})
    marks=sorted(marks)
    destination=output/ep.slug
    destination.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination) as temp:
        work=Path(temp)
        subset={sources[n] for n in marks} if review_only else set(sources)
        opening=ep.scene(0,False)
        shared=((True,0),(True,CLOSE))
        for _,number in shared:
            candidate=ep.scene(number,True)
            if candidate[2:]!=opening[2:] or any(a.tobytes()!=b.tobytes()
                                                  for a,b in zip(candidate[:2],opening[:2],strict=True)):
                raise RuntimeError(f"{ep.slug} does not return to the opening composition at pose {number}")
        subset.difference_update(shared)
        poses=draw_poses(ep.scene,subset,work)
        for source in shared:
            poses[source]=poses[False,0]
        preview=[finish_ink(poses[sources[f]],f,timeline) for f in marks]
        for f in (300,r,539):
            if ImageChops.difference(preview[0],preview[marks.index(f)]).getbbox():
                raise RuntimeError(f"{ep.slug} differs from the opening at frame {f}")
        if review_only:
            review_sheet(destination/"contact-review.png",preview,marks)
            return
        previous=INKED/ep.slug/f"{ep.slug}.mp4"
        if not previous.is_file():
            previous=BASELINE/ep.slug/f"{ep.slug}.mp4"
        audio=previous if previous.is_file() else audio_for(ep,work,timeline,sources)
        movie=work/f"{ep.slug}.mp4"
        frames=(finish_ink(poses[sources[f]],f,timeline) for f in range(timeline.total))
        encode(movie,audio,frames,INKED_SIZE,EXPORT,FPS,scaling="lanczos")
        verify(movie,EXPORT,FPS,timeline.total)
        cover=preview[marks.index(cover_frame)].resize(EXPORT,SMOOTH)
        cover.save(work/"cover.png")
        review_sheet(work/"contact-review.png",preview,marks)
        (work/"upload-notes.md").write_text(
            f"# {ep.title}\n\n{ep.description}\n\n#ReverseDecision #ComicAnimation #Shorts\n\n"
            f"Cover frame {cover_frame}. Cat contact at frame {r+SWIPE}. "
            "Original procedural score. Foley from SFX Kit by Wyzowl (CC0).\n\n"
            "18-second H.264 short at 1080 × 1920 and 30 fps with stereo AAC.\n",
            encoding="utf-8")
        for item in (movie,work/"cover.png",work/"contact-review.png",work/"upload-notes.md"):
            item.replace(destination/item.name)
    print(destination,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review",action="store_true",help="Render numbered mute review frames.")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--episode",choices=[ep.slug for ep in EPISODES])
    args=parser.parse_args()
    for ep in EPISODES:
        if args.episode is None or ep.slug==args.episode:
            render_episode(ep,(args.output or (REVIEW if args.review else OUT)).resolve(),args.review)


if __name__=="__main__":
    main()
