"""Render the tablecloth, magnet, and copier Shorts using Reverse Decision vNext."""

import argparse
from functools import lru_cache
import math
from pathlib import Path

from PIL import Image, ImageChops

from one_bad_decision_hybrid import between, ramp
from reverse_decision_batch_scenes import crop, pulse
from reverse_decision_vnext import FPS, ROOT
from reverse_decision_vnext_audio import Foley
from reverse_decision_vnext_comic_art import LAYER_SIZE, Ink, boards, curve, hatches, paper, rim
from reverse_decision_vnext_next_three import (
    CLOSE, CREAM, GOLD, INK, SWIPE, Episode, actor, black_cat, disc, line, new_scene,
    outline, poly, render_episode, spark,
)


OUT = ROOT / "renders" / "reverse-decision" / "vnext-episodes-20-22"
REVIEW = ROOT / "renders" / "previews" / "reverse-decision-vnext" / "episodes-20-22"
WIDE = crop(115, 224, 114)
TABLE_CLOSE = crop(115, 230, 69)
MAGNET_CLOSE = crop(118, 223, 75)
COPIER_CLOSE = crop(123, 219, 70)
GARNET = "#ae5264"
STEEL = "#b1c3c5"
SKIN = "#c98a6c"


@lru_cache(maxsize=3)
def stage(kind):
    wall, sun, floor, seam, bounce = (
        ("#e4c7aa","#f3dbb1","#c69983","#8d606a","#d5ae91"),
        ("#a8ad99","#d4c9a0","#9e8c84","#6e6170","#b89e88"),
        ("#a8bcc1","#d2d8c4","#ac9a9f","#776475","#b9aaa6"),
    )[kind]
    image=Image.new("RGB",LAYER_SIZE,wall)
    d=Ink(image)
    poly(d,((0,104),(70,113),(133,228),(98,234),(0,212)),sun)
    boards(d,floor,seam,bounce)
    if kind==0:
        rim(d,(67,149,104,194),"#a67770")
        rim(d,(71,153,100,190),"#a6babe")
        for y in (156,166,176):
            d.line(((74,y+5),(94,y)),"#c4cebf",.45)
        d.line(((85.5,154),(85.5,189)),CREAM,1.05)
        d.line(((72,170),(99,170)),CREAM,1.05)
        d.line(((110,155),(159,155)),"#705565",.7)
        for x,y in ((117,157),(132,157),(147,157)):
            d.line(((x,y),(x,y+13)),"#705565",.55)
            d.ellipse((x-5,y+12,x+5,y+24),"#b58279",INK,.53)
            d.arc((x-3,y+14,x+3,y+22),55,260,fill="#e8b194",width=.48)
        rim(d,(149,196,175,231),"#86948a")
        rim(d,(151,199,171,222),"#a6ac91")
    elif kind==1:
        rim(d,(66,149,94,182),"#947b65")
        rim(d,(69,152,91,178),"#dec4a2")
        for y in (158,162,168,173):
            d.line(((72,y),(87,y)),"#817875",.45)
        rim(d,(109,149,161,192),"#929786")
        for y in range(154,190,6):
            for x in range(113,160,6):
                disc(d,x,y,.43,.44,"#62676d")
        curve(d,(113,180),(124,164),(125,163),(135,158),"#666d75",2.35)
        curve(d,(113,180),(124,164),(125,163),(135,158),"#b5b2a1",1.1)
        line(d,((141,159),(153,178)),INK,2.6)
        line(d,((141,159),(153,178)),"#be8a71",1.5)
        hatches(d,112,193,21,"#747b70",reach=3.2)
    else:
        rim(d,(63,146,103,183),"#778d95")
        rim(d,(66,150,100,179),"#8ab1b6")
        d.line(((83,150),(83,179)),CREAM,1.05)
        d.line(((67,166),(99,166)),CREAM,1.05)
        poly(d,((67,177),(70,167),(77,160),(82,174),(90,157),(99,178)),"#699194")
        for i in range(4):
            x=126+i*7
            rim(d,(x,161+i%2*2,x+6,186),("#824e68","#c2957c","#698a87","#7d7284")[i])
            d.line(((x+1,178),(x+5,178)),CREAM,.52)
        rim(d,(122,186,158,190),"#877584")
        rim(d,(145,207,174,234),"#a29191")
    if kind!=2:
        for x in (96,147):
            rim(d,(x,232,x+4,261),"#86656b")
            hatches(d,x+1,246,3,"#654a59",spacing=1.2,reach=4)
        poly(d,((91,224),(151,224),(155,228),(153,234),(93,234),(90,229)),"#b58571",INK)
        curve(d,(93,226),(119,225),(137,226),(153,228),"#e4b397",.65)
        for x in (97,114,133):
            curve(d,(x,231),(x+2,229),(x+8,233),(x+14,230),"#875d68",.43)
    return ImageChops.multiply(image,paper())


def posed_time(n):
    return 0 if n in (0,CLOSE) else n/FPS


def pinch(d,x,y,direction=1):
    curve(d,(x-1.8*direction,y+.5),(x-1.2*direction,y-2),
          (x+1.1*direction,y-1.9),(x+1.9*direction,y-.35),INK,2.8)
    curve(d,(x-1.8*direction,y+.5),(x-1.2*direction,y-2),
          (x+1.1*direction,y-1.9),(x+1.9*direction,y-.35),SKIN,1.84)


def supper(d,x,y,tilt=0,spill=0):
    co,si=math.cos(tilt),math.sin(tilt)

    def at(u,v):
        return x+u*co-v*si,y+u*si+v*co

    poly(d,[at(u,v) for u,v in ((-15,1),(-13,-2),(11,-2),(15,0),(13,3),(-13,3))],"#9bad9d",INK)
    d.line((at(-12,1),at(12,1)),"#ebd2ac",.61)
    cup_x=-7*spill
    cup_y=12*spill-11*math.sin(math.pi*spill)
    poly(d,[at(u+cup_x,v+cup_y) for u,v in ((-9,-11),(-1,-11),(-2,-3),(-8,-3))],"#99b6b3",INK)
    a,b,c,d0=(at(u+cup_x,v+cup_y) for u,v in ((-9,-10),(-15,-14),(-14,-3),(-8,-5)))
    curve(d,a,b,c,d0,INK,1.75)
    curve(d,a,b,c,d0,"#aec2b2",.86)
    d.line((at(-9+cup_x,-11+cup_y),at(-1+cup_x,-11+cup_y)),"#f1d2a3",1.08)
    food_x=8*spill
    food_y=23*spill-19*math.sin(math.pi*spill)
    poly(d,[at(u+food_x,v+food_y) for u,v in ((2,-3),(9,-3),(6,-8),(3,-7))],"#d3a45f",INK)
    d.line((at(3+food_x,-5+food_y),at(8+food_x,-4.5+food_y)),"#8b7761",.56)


def cloth(d,dx,dy,sag):
    left,right=99+dx,138+dx
    poly(d,((left,222+dy),(right,222+dy),(right+3,228+dy),
            (right-2,243+dy+sag*.3),(left+3,245+dy+sag),(left-3,228+dy)),GARNET,INK)
    for offset in (7,16,25,34):
        x=left+offset
        curve(d,(x,223+dy),(x-1,229+dy),(x+2,237+dy+sag*.33),
              (x-.7,242+dy+sag*.5),"#cf8290",.62)
    for offset in (4,9,14,19):
        y=222+dy+offset
        curve(d,(left+.4,y),(left+12,y+1+sag*.24),(right-12,y-1),(right-.1,y-.3),
              "#dc9999",.64)
    for offset in (4,9,14,19,24,29,34):
        x=left+offset
        y=244+dy+sag*(1-offset/55)
        d.line(((x,y-1.2),(x-.4,y+1.4)),"#d3a495",.6)


def tablecloth_scene(n,retry):
    props,d,parts=new_scene()
    fixed=retry and 0<n<CLOSE
    wrong=not retry and n>=60
    pull=ramp(n,60,87) if wrong else 0
    surprise=pulse(n,69,82,110,136) if wrong else 0
    kick=math.sin((n-60)*.34)*pulse(n,62,76,106,128) if wrong else 0
    lift=pulse(n,16,46,85,113) if fixed else 0
    slide=pulse(n,69,94,SWIPE,CLOSE) if fixed else 0
    cat_hop=pulse(n,180,SWIPE,208,CLOSE) if fixed else 0
    ax,ay=89+7*lift-4*surprise,220-3*surprise
    right=between((107,214),(104,228),pulse(n,26,60,64,83)) if not retry else (107,214)
    if wrong:
        right=between(right,(ax+8,ay-4),pull)
    if fixed:
        right=between(right,(104+4*lift,222-15*lift),pulse(n,18,43,107,126))
    left=between((ax-7,ay+6),(100-14*slide,230),pulse(n,51,72,103,122)) if fixed else (ax-7,ay+6)
    actor(parts,d,ax,ay,posed_time(n),left,right,shock=surprise>.12 or wrong and n>90)
    cloth(d,-24*slide-19*pull,-10*kick,6*slide+4*kick)
    tx,ty=118+4*lift-28*pull,221-15*lift-14*math.sin(math.pi*pull)+16*pull
    supper(d,tx,ty,1.15*pull+.13*kick,ramp(n,70,109) if wrong else 0)
    if fixed and 36<=n<=108:
        pinch(d,tx-13,ty+1)
    if wrong and pull>.35:
        for i in range(8):
            f=ramp(n,72+i,105+i*3)
            disc(d,91+(i-3)*4.3*f,204-22*math.sin(f*math.pi)+i*3.4*f,
                 .8+i%3*.21,.8+i%2*.37,"#b98365","#996776")
    if wrong and 70<=n<88:
        spark(d,102,203,4.1)
    cat_x,cat_y=139-12*cat_hop,257-24*cat_hop
    black_cat(parts,cat_x,cat_y,posed_time(n) if cat_hop else 0)
    if cat_hop>.72:
        tip=(138-24*slide,236)
        curve(d,(cat_x-4,cat_y+2),(cat_x-8,cat_y+5),(tip[0]+3,tip[1]-1),tip,INK,2.35)
    camera=TABLE_CLOSE if fixed and 30<=n<114 else WIDE
    return stage(0),props,camera,"".join(parts)


def magnet_art(d,x,y,angle):
    co,si=math.cos(angle),math.sin(angle)

    def at(u,v):
        return x+u*co-v*si,y+u*si+v*co

    start,c1,c2,end=at(-6,5),at(-7,-9),at(7,-9),at(6,5)
    curve(d,start,c1,c2,end,INK,7.6)
    curve(d,start,c1,c2,end,"#b9596a",6.1)
    curve(d,at(-7.1,1),at(-5.5,-8),at(5.1,-8),at(6.7,0),"#e49b99",.78)
    for sign in (-1,1):
        p,q=at(sign*6,1),at(sign*6,5)
        d.line((p,q),INK,6.5)
        d.line((p,q),"#a9bbb8",4.9)


def clip_art(d,x,y):
    d.arc((x-3.6,y-1.9,x+3.1,y+1.9),198,528,fill=INK,width=1.7)
    d.arc((x-3.6,y-1.9,x+3.1,y+1.9),198,528,fill=GOLD,width=1.05)
    d.arc((x-2,y-1.22,x+2.6,y+1.22),12,290,fill="#c58b60",width=.71)


def hardware(d,x,y,i,angle):
    co,si=math.cos(angle),math.sin(angle)

    def at(u,v):
        return x+u*co-v*si,y+u*si+v*co

    if i%3==0:
        disc(d,x,y,3.15,2.55,STEEL,INK)
        disc(d,x,y,1.35,1.02,"#626c75",INK)
        return
    if i%3==1:
        start,end=at(-5,0),at(5,0)
        d.line((start,end),INK,2.7)
        d.line((start,end),"#a7b8b8",1.55)
        line(d,(at(3,0),at(6,-2),at(7,-.85)),"#c0cebf",1.65)
        line(d,(at(3,0),at(6,1.7),at(7,1)),"#c0cebf",1.65)
        return
    d.line((at(-5,0),at(2,0)),INK,3.1)
    d.line((at(-5,0),at(2,0)),"#c1b1a4",1.75)
    disc(d,*at(2.6,0),2.28,2.64,STEEL,INK)


def magnet_scene(n,retry):
    props,d,parts=new_scene()
    fixed=retry and 0<n<CLOSE
    wrong=not retry and n>=60
    scatter=ramp(n,62,91) if wrong else 0
    wobble=math.sin(n*.28)*pulse(n,91,111,182,223) if wrong else 0
    slide=pulse(n,22,46,190,CLOSE) if fixed else 0
    pick=pulse(n,61,72,107,167) if fixed else pulse(n,33,60,82,100)
    suck=pulse(n,148,155,181,195) if fixed else 0
    cat_play=pulse(n,178,SWIPE,209,CLOSE) if fixed else 0
    cx=114-11*slide
    mx=116-11*slide+3*pick-12*scatter+1.5*wobble
    my=206+11*pick+4*scatter+1.2*wobble
    ax,ay=92-4*scatter+slide,220+wobble
    left=between((ax-7,ay+6),(cx,223.1),pulse(n,20,39,46,58)) if fixed else (ax-7,ay+6)
    actor(parts,d,ax,ay,posed_time(n),left,(mx-3,my-3),shock=scatter>.27)
    outline(d,(125,223,146,229),"#778080",INK,"#adae9c")
    piles=((127,223),(132,222),(137,223),(142,221),(143,225),(135,225))
    for i,(x,y) in enumerate(piles):
        move=ramp(n,62+i*2,89+i*3) if wrong else cat_play if not i else 0
        target=(mx+((i*7)%20)-9,my-8+((i*11)%19))
        hx,hy=between((x,y),target,move)
        hy-=math.sin(math.pi*move)*(5+i%3*3)
        hardware(d,hx,hy,i,.18*i+(i+2)*move)
        if .16<move<.72:
            line(d,((hx+3,hy+1),(hx+6,hy+2)),"#d8aa7e",.9)
    magnet_art(d,mx,my,.24*scatter-.1*slide)
    clip_x,clip_y=between((cx,225),(mx-5,my+7.9),max(suck,scatter,pick*.96 if fixed else 0))
    clip_art(d,clip_x,clip_y)
    pinch(d,mx-2.7,my-4)
    if fixed and 37<=n<=46:
        pinch(d,cx,223.2)
    if wrong and 69<=n<88:
        spark(d,mx+9,my-7,4.3)
    black_cat(parts,140-16*cat_play,257-29*cat_play,posed_time(n) if cat_play else 0,
              (125-21*cat_play,219) if cat_play>.69 else None)
    camera=MAGNET_CLOSE if fixed and 27<=n<109 else WIDE
    return stage(1),props,camera,"".join(parts)


def image_mark(d,x,y,size,kind):
    if kind=="hand":
        disc(d,x,y+.7*size,.9*size,.75*size,"#557181")
        for i,height in enumerate((1.0,1.42,1.2,.89)):
            dx=(i-1.55)*.49*size
            d.line(((x+dx,y-.08*size),(x+dx,y-height*size)),"#557181",.29*size)
        d.line(((x+.58*size,y+.8*size),(x+1.12*size,y-.05*size)),"#557181",.29*size)
    elif kind=="paw":
        disc(d,x,y+.54*size,.78*size,.55*size,"#76596d")
        for i in range(4):
            disc(d,x+(i-1.5)*.5*size,y-(.5+.23*(i%2))*size,.2*size,.24*size,"#76596d")
    else:
        poly(d,((x-1.3*size,y+size),(x-.48*size,y-.58*size),(x+.1*size,y+.31*size),
                (x+.74*size,y-.56*size),(x+1.38*size,y+size)),"#769a93")
        disc(d,x+.63*size,y-.88*size,.31*size,.31*size,"#d0a069")


def copy_sheet(d,x,y,w,kind):
    poly(d,((x-w/2,y-5),(x+w/2,y-5),(x+w/2+1,y+5),(x-w/2+1,y+6)),"#f5e9cf",INK)
    image_mark(d,x,y,w*.145,kind)


def copier_scene(n,retry):
    props,d,parts=new_scene()
    fixed=retry and 0<n<CLOSE
    wrong=not retry and n>=60
    print_run=ramp(n,67,142) if wrong else 0
    settle=pulse(n,24,46,181,CLOSE) if fixed else 0
    print_ok=pulse(n,76,106,184,CLOSE) if fixed else 0
    paw=pulse(n,182,SWIPE,208,CLOSE) if fixed else 0
    feed_paw=pulse(n,SWIPE,214,218,CLOSE) if fixed else 0
    close=pulse(n,35,58,155,185) if fixed else 0
    fire=pulse(n,47,60,65,87) if not retry else pulse(n,58,72,78,95)
    ax,ay=91+4*settle-6*print_run,221
    right=between((110,207),(120,205),pulse(n,20,54,82,119)) if not retry else (110+6*settle,207-6*settle)
    actor(parts,d,ax,ay,posed_time(n),between((ax-7,ay+7),(108,214),fire),right,shock=print_run>.19)
    outline(d,(111,237,146,260),"#748187",INK,"#acb39c")
    outline(d,(108,210,147,237),"#7d9699",INK,"#b9c6b5")
    outline(d,(113,219,143,225),"#4f6372",INK)
    outline(d,(112,206,148,213),"#91afb1",INK,"#c4d2be")
    if close<.92:
        copy_sheet(d,125,207.2,14,"scene")
    hl=14*(1-close)
    poly(d,((112,205-hl),(144,205-hl*.86),(148,207),(112,210)),"#91a5a5",INK)
    line(d,((115,206-hl),(143,206-hl*.86)),"#d0d8c4",.66)
    outline(d,(106,212,112,217),"#668087",INK)
    disc(d,109,213.3,1.65,.97,"#e2bf75" if fire>.85 else "#adcf9f",INK)
    if fire>.7:
        pinch(d,108.3,213.2)
    if not retry and 54<=n<82:
        pinch(d,121,207.2)
    if print_run:
        for i in range(6):
            p=ramp(n,67+i*9,95+i*12)
            if p:
                x,y=between((131,224),(91+(i%3-1)*6,223+(i//2)*8),p)
                copy_sheet(d,x,y-8*math.sin(math.pi*p),15+(i%2)*2,"hand")
    elif print_ok:
        y=222+10*print_ok
        copy_sheet(d,130,y,19,"scene")
    if feed_paw:
        copy_sheet(d,132,222+11*feed_paw,18,"paw")
    if wrong and 64<=n<76:
        spark(d,124,207,3.5,"#ffffdc")
    cat_x,cat_y=138-5*paw,257-65*paw
    black_cat(parts,cat_x,cat_y,posed_time(n) if paw else 0)
    if paw>.72:
        curve(d,(cat_x-2,cat_y+.4),(cat_x-4,cat_y+6),(129,204),(128,208),INK,2.35)
    camera=COPIER_CLOSE if fixed and 27<=n<98 else WIDE
    return stage(2),props,camera,"".join(parts)


EPISODES=(
    Episode("20-the-tablecloth-took-dinner","The Tablecloth Took Dinner",tablecloth_scene,(83,72,60,37),
            (Foley(60,"foley-fabric-slide",-11,.05),Foley(72,"swish-medium",-12,-.12),
             Foley(83,"foley-glass-touch",-10,-.12),Foley(99,"impact-light-soft",-16,-.10)),
            (Foley(46,"foley-glass-touch",-15,.10),Foley(72,"foley-fabric-slide",-11,.12),
             Foley(113,"impact-light-firm",-12,.14),Foley(SWIPE,"foley-fabric-slide",-12,.19)),
            (54,57,62),"He yanks the tablecloth and sends dinner flying. He quick-loads and lifts the tray first. Then the black cat gets hold of the cloth.",
            review_frames=(336,345,361,387,409,428,525),cover_frame=83),
    Episode("21-the-magnet-took-every-tool","The Magnet Took Every Tool",magnet_scene,(91,76,63,37),
            (Foley(60,"click-clip-firm",-10,.18),Foley(71,"whoosh-fast-medium",-16,.1),
             Foley(76,"click-latch-firm",-11,.15),Foley(91,"impact-light-hard",-11,-.08),
             Foley(102,"notification-failure-wobble",-16)),
            (Foley(46,"foley-plastic-slide",-13,-.12),Foley(72,"click-clip-medium",-11,.10),
             Foley(110,"notification-success-soft",-21),Foley(SWIPE,"click-clip-firm",-11,.16)),
            (51,55,60),"The magnet catches the paper clip and a whole heap of hardware. He slides the clip away on retry. The cat sends one more piece his way.",
            review_frames=(342,354,361,387,421,525),cover_frame=91),
    Episode("22-the-copier-printed-his-hand","The Copier Printed His Hand",copier_scene,(108,82,62,36),
            (Foley(60,"click-toggle-on-firm",-10,.16),Foley(67,"foley-paper-slide",-13,.22,1.1),
             Foley(82,"props-zip",-11,-.10,1.28),Foley(108,"foley-paper-touch",-11,-.14),
             Foley(142,"notification-failure-pluck",-18)),
            (Foley(46,"foley-paper-touch",-14,.13),Foley(58,"foley-plastic-touch",-13,.17),
             Foley(72,"click-toggle-on-soft",-11,.16),Foley(106,"foley-paper-slide",-12,.21),
             Foley(SWIPE,"click-tap-firm",-10,.23),Foley(214,"foley-paper-slide",-14,.19)),
            (56,60,65),"He presses copy with his hand on the glass and gets a mountain of handprints. On retry he pulls his hand away and shuts the lid. The cat makes its own copy.",
            review_frames=(350,361,373,387,421,529),cover_frame=108),
)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review",action="store_true")
    parser.add_argument("--episode",choices=[ep.slug for ep in EPISODES])
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    output=(args.output or (REVIEW if args.review else OUT)).resolve()
    for ep in EPISODES:
        if args.episode is None or ep.slug==args.episode:
            print(ep.title,flush=True)
            render_episode(ep,output,args.review)


if __name__=="__main__":
    main()
