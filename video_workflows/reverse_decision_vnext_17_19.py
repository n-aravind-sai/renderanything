"""Render Reverse Decision episodes 17–19 with the inked vNext workflow."""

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
    CLOSE, CORAL, CREAM, GOLD, INK, SWIPE, Episode, actor, black_cat, disc, line, new_scene,
    outline, poly, render_episode, spark,
)


OUT = ROOT / "renders" / "reverse-decision" / "vnext-episodes-17-19"
REVIEW = ROOT / "renders" / "previews" / "reverse-decision-vnext" / "episodes-17-19"
WIDE = crop(114, 221, 113)
WORK_INSERT = crop(115, 218, 67)
RAIN_INSERT = crop(112, 218, 71)
TEAL = "#619188"
MINT = "#a6c7aa"
WOOD = "#b58a75"
SKIN = "#c98a6c"


@lru_cache(maxsize=3)
def room(kind):
    wall, light, floor, seam = {
        "kitchen": ("#d8c7a7", "#efdebb", "#c39c83", "#896a6c"),
        "study": ("#a5aaa1", "#d0c8a9", "#9d8581", "#685a69"),
        "porch": ("#7e9ca4", "#adc5bf", "#8d969d", "#586975"),
    }[kind]
    image = Image.new("RGB", LAYER_SIZE, wall)
    d = Ink(image)
    d.polygon(((0,100),(85,116),(121,229),(0,231)),light)
    boards(d,floor,seam,WOOD if kind!="porch" else "#a6adb0")
    if kind == "kitchen":
        d.rectangle((0,183,179,231),"#b0b7a2")
        for y in (185,196,207,218,229):
            d.line(((0,y),(179,y)),"#e4d2b1",.49)
            for x in range((y%2)*5,180,17):
                d.line(((x,y),(x,y+11)),"#e4d2b1",.48)
        for x in (67,106):
            rim(d,(x,147,x+35,176),"#8ea08a")
            rim(d,(x+3,150,x+32,173),"#abb399")
            d.arc((x+15,162,x+22,168),0,180,fill="#6a6469",width=.8)
            hatches(d,x+3,173,12,"#777b71",reach=2.4)
        d.line(((150,160),(169,160)),"#665968",.75)
        for x in (153,163):
            d.line(((x,160),(x,176)),"#665968",.65)
            d.ellipse((x-3,173,x+3,183),"#c6a180",INK,.48)
    elif kind == "study":
        rim(d,(62,145,104,183),"#88716f")
        rim(d,(65,148,101,179),"#afc1bb")
        d.line(((82,149),(82,178)),"#dfc8a6",.78)
        d.line(((66,163),(100,163)),"#dfc8a6",.78)
        for i, color in enumerate(("#707c85","#a48376","#7c9d8c","#666676","#b0926c")):
            x=115+i*6
            rim(d,(x,167-i%3*4,x+5,188),color)
            d.line(((x+1,181),(x+4,181)),"#dec3a0",.48)
        rim(d,(110,187,151,192),"#a37d75")
        hatches(d,113,193,18,"#817d75")
    else:
        d.polygon(((102,181),(133,151),(179,144),(179,224),(102,238)),"#a9bace")
        for x,y in ((119,167),(146,151),(163,174)):
            d.polygon(((x-9,y+36),(x-1,y),(x+10,y+36)),"#7d9995")
        for y in (215,236):
            rim(d,(61,y,179,y+4),"#7e8589","#bdc5b8")
        for x in (67,96,125,154,179):
            rim(d,(x,213,x+3,248),"#888988","#c8c2b0")
        d.rectangle((59,142,66,252),"#766672",INK,.55)
        d.line(((64,146),(64,250)),"#ae9e9b",.65)
        d.ellipse((104,255,151,264),"#9db5b6","#758c9a",.54)
        d.arc((109,257,147,261),8,170,fill="#c2d7ce",width=.46)
    return ImageChops.multiply(image,paper())


def desk(kind):
    background=room(kind).copy()
    d=Ink(background)
    for x in (95,148):
        rim(d,(x,237,x+4,263),"#8a6668")
        hatches(d,x+1,250,3,"#624854",spacing=1.05,reach=4)
    d.polygon(((90,229),(149,229),(154,234),(151,240),(91,240),(88,236)),WOOD,INK,.85)
    curve(d,(91,232),(112,230),(136,232),(151,233),"#e5b994",.67)
    for x in (94,112,130):
        curve(d,(x,237),(x+7,234),(x+10,239),(x+15,236),"#856465",.39)
    return background


def pose_time(n):
    return 0 if n in (0,CLOSE) else n/FPS


def finger(d, x, y, angle=0):
    end=(x+1.8*math.cos(angle),y+1.8*math.sin(angle))
    curve(d,(x-1.7,y-.7),(x-.9,y-1.8),(end[0]-.2,end[1]-1.25),end,INK,2.5)
    curve(d,(x-1.7,y-.7),(x-.9,y-1.8),(end[0]-.2,end[1]-1.25),end,SKIN,1.45)


def cookie(d,x,y,r=3):
    disc(d,x,y,r,r*.86,"#ce975f",INK)
    d.arc((x-r+.35,y-r*.82,x+r-.35,y+r*.82),189,337,fill="#f4c48a",width=.52)
    for dx,dy in ((-.42,-.28),(.32,-.33),(.05,.35)):
        disc(d,x+dx*r,y+dy*r,r*.12,r*.11,"#624655")


def jar(d,x,y,angle,hand=None,remaining=3):
    co,si=math.cos(angle),math.sin(angle)

    def at(u,v):
        return x+u*co-v*si,y+u*si+v*co

    shell=((-9,-13),(-6,-17),(-6,-20),(6,-20),(6,-17),(9,-13),(10,7),(7,10),(-7,10),(-10,7))
    poly(d,[at(*p) for p in shell],"#a3bcb3",INK)
    poly(d,[at(*p) for p in ((-7,-11),(-4,-15),(4,-15),(7,-11),(8,6),(6,8),(-6,8),(-8,6))],
         "#d3d5b5")
    for u,v in ((-4,3),(3,4),(0,-2))[:remaining]:
        cx,cy=at(u,v)
        cookie(d,cx,cy,3)
    if hand:
        grip=(at(-3,-20),at(2,-15),at(1,-9))
        d.line(grip,INK,5)
        d.line(grip,SKIN,3.65)
        for u,v in ((-1,-9),(2,-9),(1,-6)):
            px,py=at(u,v)
            cookie(d,px,py,2.2)
    d.line((at(-7,-10),at(-7,4),at(-5,6)),"#fbecd1",.8)
    d.line((at(6,-9),at(7,4),at(5,7)),"#688d87",.62)
    d.line((at(-6,-20),at(6,-20)),INK,1.5)
    d.line((at(-5,-20.3),at(5,-20.3)),"#e5e6c9",.56)
    if hand:
        d.arc((x-6,y-22,x+6,y-18),12,160,fill="#f8ebcc",width=.65)
    return at(0,-20)


def cookie_scene(n,retry):
    props,d,parts=new_scene()
    background=desk("kitchen")
    fixed=retry and n not in (0,CLOSE)
    trapped=not retry and n>=60
    pour=pulse(n,21,55,118,156) if fixed else 0
    strain=ramp(n,63,87) if trapped else 0
    wobble=math.sin(n*.38)*pulse(n,77,105,175,213) if trapped else 0
    x,y=111-12*strain+2*wobble,218-10*strain-5*pour
    angle=1.56*pour-.36*strain+.12*wobble
    reach=pulse(n,24,60,237,267) if not retry else 0
    rim_x,rim_y=x+20*math.sin(angle),y-20*math.cos(angle)
    right=between((105,206),(rim_x-2,rim_y-2),reach)
    if fixed:
        right=between(right,(x-5,y+1),pulse(n,17,46,120,152))
    actor(parts,d,86-3*strain,217-2*wobble,pose_time(n),(80,216),right,shock=trapped)
    disc(d,133,230,11,2.8,"#6e757e",INK)
    disc(d,133,228.9,10,2.15,"#f0dfbb","#a48e89")
    drop=ramp(n,72,105) if fixed else 0
    take=pulse(n,183,SWIPE,209,CLOSE) if fixed else 0
    jar(d,x,y,angle,trapped,remaining=2 if fixed and n>=83 and n<215 else 3)
    if pour>.7:
        finger(d,x-6,y+.2)
    if drop and n<217:
        cx,cy=between((x+20,y-1),(133,226),drop)
        lift=pulse(n,SWIPE,210,213,217)
        cookie(d,cx+6*lift,cy-8*lift,3.9)
    cat_x,cat_y=140-1.8*take,257-33*take
    black_cat(parts,cat_x,cat_y,n/FPS if take else 0,(133,225) if take>.75 else None)
    if trapped and 72<=n<=95:
        spark(d,x+11,y-15,4.5)
    camera=WORK_INSERT if fixed and 28<=n<112 else WIDE
    return background,props,camera,"".join(parts)


def sheet(d,x,y,width,angle=0):
    co,si=math.cos(angle),math.sin(angle)

    def at(u,v):
        return x+u*co-v*si,y+u*si+v*co

    poly(d,[at(*p) for p in ((-width/2,-4),(width/2,-4),(width/2+1,2),(width/2-2,4),(-width/2,4))],
         "#f4e6c7",INK)
    line(d,(at(-width*.33,-1),at(width*.24,-1)),"#ad9990",.65)
    line(d,(at(-width*.33,1),at(width*.10,1)),"#ad9990",.6)


def fan_art(d,x,y,blade_time,active):
    outline(d,(x-8,y+13,x+9,y+17),"#647b82",INK,"#9ab7a7")
    outline(d,(x-2,y+7,x+3,y+14),TEAL)
    disc(d,x,y,12.2,12.7,"#557e83",INK)
    disc(d,x-1,y,10.2,10.7,"#b0c7b8",INK)
    for i in range(4):
        a=blade_time+i*math.pi/2
        vector=(math.cos(a),math.sin(a))
        d.line(((x-1,y),(x-1+8*vector[0],y+8*vector[1])),"#56727f",2.2)
    for size in (5.3,8.1):
        d.ellipse((x-1-size,y-size,x-1+size,y+size),None,"#71948f",.48)
    disc(d,x-1,y,2.8,2.8,"#426673",INK)
    disc(d,x-5,y+15.2,1.7,1.0,"#93dbaa" if active else "#e88a86",INK)


def fan_scene(n,retry):
    props,d,parts=new_scene()
    background=desk("study")
    fixed=retry and n not in (0,CLOSE)
    wrong=not retry and n>=60
    turn_on=pulse(n,25,60,63,87) if not retry else pulse(n,49,72,79,96)
    weigh=pulse(n,19,46,199,215) if fixed else 0
    fan_on=(60<=n<116) if not retry else 72<=n<197
    whirl=ramp(n,61,100) if wrong else 0
    strain=math.sin(n*.19)*pulse(n,104,119,161,195) if wrong else 0
    ax,ay=92+10*turn_on-5*whirl,220-2*strain
    right=between((109,220),(123,228),turn_on)
    left=between((ax-6,ay+7),(108,226),pulse(n,25,46,52,62)) if fixed else (ax-7,ay+8)
    actor(parts,d,ax,ay,pose_time(n),left,right,shock=whirl>.28)
    steal=pulse(n,SWIPE,215,218,CLOSE) if fixed else 0
    for i in range(5):
        start=(105+i*1.2,228-i*.82)
        if wrong:
            a=(n-59)*(.09+i*.003)+i*1.5
            endpoint=(ax+math.cos(a)*17,ay-8+math.sin(a)*22)
            sx,sy=between(start,endpoint,whirl)
            sheet(d,sx,sy,13+i%2*3,a*whirl)
        elif i<4 or not steal:
            sheet(d,*start,15-i*.7,-.04+i*.035)
        else:
            sx,sy=between(start,(135,217),steal)
            sheet(d,sx,sy,15,-.23*steal)
    if wrong and whirl>.4:
        sheet(d,ax+3,ay-20,19,.12+strain*.15)
    swat=pulse(n,182,SWIPE,209,CLOSE) if fixed else 0
    bx,by=between((122,232),(108,223),weigh)
    outline(d,(bx-6,by-2,bx+6,by+3),"#a06774",INK,"#cc8c89")
    line(d,((bx-4,by+1),(bx+4,by+1)),CREAM,.85)
    fan_art(d,128,213,((n-60)*.67 if fan_on else .53),fan_on)
    if n<100 and turn_on>.9:
        finger(d,123,227.8)
    if fixed and n==46:
        finger(d,106,222.2)
    if fan_on:
        for i in range(5):
            slide=(n+i*8)%25
            wx=126-.65*slide
            wy=199+3.1*i
            curve(d,(wx,wy),(wx-2,wy-.7),(wx-4,wy+.5),(wx-7,wy+.7),"#73847d",.5)
    black_cat(parts,140-11*swat,257-29*swat,n/FPS if swat else 0,(bx+5,by) if swat>.74 else None)
    camera=WORK_INSERT if fixed and 29<=n<93 else WIDE
    return background,props,camera,"".join(parts)


def umbrella_art(d,x,y,lean,opened,flipped):
    co,si=math.cos(lean),math.sin(lean)

    def at(u,v):
        return x+u*co-v*si,y+u*si+v*co

    handle=(at(0,-28),at(0,5),at(-3,7),at(-5,5))
    d.line(handle,INK,2.0)
    d.line(handle,"#be977e",.9)
    if opened < .2:
        fold=[at(*p) for p in ((0,-34),(-2.6,-27),(-2.2,-16),(.1,-11),(2.5,-17),(2,-27))]
        poly(d,fold,"#547b91",INK)
        d.line((at(-1.7,-19),at(1.9,-19)),"#ce8c91",1.35)
    spread=3+17*opened
    edge_y=-25+7*opened-12*flipped
    shell=[(-spread,edge_y),(-.69*spread,-27-4*opened),(-.3*spread,-30-5*opened),
           (0,-33-5*opened),(.34*spread,-30-5*opened),(.75*spread,-27-4*opened),(spread,edge_y)]
    if flipped:
        shell=[(u,v-15*flipped*abs(u)/spread) for u,v in shell]
        shell[3]=(0,-27)
    scallop=[(u*spread,edge_y-1.8*opened*(i%2)) for i,u in enumerate((1,.72,.42,.14,-.15,-.46,-.74,-1))]
    if flipped:
        outer=[(-spread,-34),(-.71*spread,-30),(-.4*spread,-25),(0,-21),
               (.39*spread,-25),(.73*spread,-30),(spread,-34)]
        inner=[(spread,-34),(.6*spread,-27),(0,-25),(-.58*spread,-27),(-spread,-34)]
        bent=[between(a,b,flipped) for a,b in zip(shell,outer,strict=True)]
        lip=[between(a,b,flipped) for a,b in zip(scallop[:5],inner,strict=True)]
        poly(d,[at(*p) for p in (*bent,*lip)],"#ad697d",INK)
        for u in (-.78,-.35,.35,.78):
            d.line((at(0,-22),at(u*spread,-29)), "#e2a8a2",.65)
    else:
        poly(d,[at(*p) for p in (*shell,*scallop)],"#547b91",INK)
        for u,v in ((-.67,edge_y-1),(.05,edge_y),(.66,edge_y-1)):
            curve(d,at(0,shell[3][1]),at(u*spread*.3,-31),at(u*spread*.73,v-5),at(u*spread,v),
                  "#a5b5bd",.66)
    disc(d,*at(0,shell[3][1]),1.05,1.25,GOLD,INK)
    return at(0,0),at(0,-5)


def umbrella_scene(n,retry):
    props,d,parts=new_scene()
    fixed=retry and n not in (0,CLOSE)
    wet=not retry and n>=60
    gust=ramp(n,70,102) if wet else 0
    snag=math.sin(n*.36)*pulse(n,95,120,203,240) if wet else 0
    brace=pulse(n,20,46,203,CLOSE) if fixed else 0
    opened=(ramp(n,72,83)*(1-ramp(n,SWIPE,CLOSE)) if fixed else ramp(n,60,69))
    if retry and not fixed:
        opened=0
    ux,uy=112-20*gust+3*snag,219-16*gust
    angle=.02+.47*brace-.48*gust+.09*snag
    right=between((110,219),(96,215),gust)
    left=between((80,226),(110,213),brace)
    actor(parts,d,91+3*brace-3*gust,221,pose_time(n),left,right,shock=wet and gust>.24)
    umbrella_art(d,ux,uy,angle,opened,gust)
    if not gust:
        finger(d,112,219)
    if brace>.88:
        finger(d,114,214)
    time=0 if n in (0,CLOSE) else n
    for i in range(18):
        x=68+(i*13+time*(2 if wet else 1)*(-1))%85
        y=158+(i*19+time*3)%101
        if fixed and opened>.5 and 82<x<127 and y>182:
            continue
        line(d,((x,y),(x-2.4,y+6.4)),"#bddee2",.66)
    if wet and gust>.3:
        for i in range(7):
            dx=((i*5)%18)-9
            dy=(n*2+i*7)%34
            disc(d,92+dx,204+dy,1.2,1.7,"#b8dbdf","#6d8c9b")
    paw=pulse(n,181,SWIPE,207,CLOSE) if fixed else 0
    black_cat(parts,138-12*paw,256-30*paw,n/FPS if paw else 0,(115,219) if paw>.7 else None)
    if paw>.7:
        curve(d,(115,219),(122,221),(122,223),(126,225),"#bd847d",.9)
    if wet and 72<=n<=88:
        spark(d,110-12*gust,202-8*gust,3.8)
    camera=RAIN_INSERT if fixed and 27<=n<90 else WIDE
    return room("porch"),props,camera,"".join(parts)


EPISODES=(
    Episode("17-the-cookie-jar-got-him","The Cookie Jar Got Him",cookie_scene,(89,73,60,39),
            (Foley(60,"foley-glass-touch",-11,.16),Foley(73,"foley-glass-slide",-16,.12),
             Foley(89,"notification-failure-wobble",-14),Foley(128,"foley-glass-touch",-20,-.08,.8)),
            (Foley(46,"foley-glass-slide",-15,.18),Foley(72,"swish-soft",-18,.13),
             Foley(105,"impact-light-firm",-12,.22),Foley(SWIPE,"click-tap-firm",-13,.25)),
            (53,57,60),"His fist wedges in the cookie jar. On retry he tips a cookie onto a plate, and the black cat claims it.",
            review_frames=(350,370,389,420,525)),
    Episode("18-the-fan-ate-his-homework","The Fan Ate His Homework",fan_scene,(101,85,64,35),
            (Foley(60,"click-toggle-on-firm",-10,.2),Foley(64,"foley-paper-slide",-12,.12,1.2),
             Foley(85,"foley-paper-touch",-11,-.22),Foley(101,"notification-failure-pluck",-15)),
            (Foley(46,"impact-light-firm",-12,-.10),Foley(72,"click-toggle-on-soft",-10,.19),
             Foley(197,"click-toggle-off-soft",-16,.18),Foley(SWIPE,"foley-paper-slide",-12,.15)),
            (57,62,64),"He switches on the fan and his homework goes airborne. One quick-load and a book keep the pages on the desk, until the cat takes an interest.",True,
            review_frames=(349,357,361,387,407,525)),
    Episode("19-the-wind-stole-his-umbrella","The Wind Stole His Umbrella",umbrella_scene,(101,83,64,35),
            (Foley(60,"click-latch-firm",-11,.18),Foley(69,"foley-fabric-slide",-12,.13,1.25),
             Foley(83,"whoosh-fast-medium",-10,-.12),Foley(101,"props-splash",-12,-.14),
             Foley(142,"foley-fabric-touch",-21,.08)),
            (Foley(46,"foley-fabric-touch",-16,.08),Foley(72,"click-latch-medium",-11,.17),
             Foley(83,"foley-fabric-slide",-15,.14),Foley(127,"pop-small-bubble",-21,.22),
             Foley(SWIPE,"click-latch-soft",-11,.19),Foley(216,"foley-fabric-touch",-20,.10)),
            (52,55,59),"A gust turns his umbrella inside out. On retry he braces it with both hands, until the cat pulls the release.",
            review_frames=(72,83,350,360,378,398,407,525),cover_frame=83),
)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review",action="store_true")
    parser.add_argument("--episode",choices=[ep.slug for ep in EPISODES])
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    for ep in EPISODES:
        if args.episode is None or ep.slug==args.episode:
            render_episode(ep,(args.output or (REVIEW if args.review else OUT)).resolve(),args.review)


if __name__=="__main__":
    main()
