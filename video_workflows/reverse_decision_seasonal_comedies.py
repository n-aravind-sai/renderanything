"""Three local 18-second Reverse Decision comedies."""

import argparse
from functools import lru_cache
import math
from pathlib import Path
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFont

import master_audio
from one_bad_decision import mix_foley
from one_bad_decision_hybrid import EXPORT, GRID, SIZE, between, ramp, rect
from one_decision_episodes import cat
from render import encode, verify
from reverse_decision_batch_scenes import crop, disc, feet_at, pose, pulse
from reverse_decision_batch import label
from reverse_decision_quick_load import FAIL, FPS, MARKS, RETRY, ROOT, TOTAL, pictures


OUT = ROOT / 'renders' / 'previews' / 'reverse-decision' / 'seasonal-comedies'
DARK = '#263348'
GOLD = '#f4c875'
MINT = '#79d5ac'
PINK = '#e57182'


@lru_cache(maxsize=3)
def set_image(kind):
    colors = {'sale':('#c1c2a9','#6c9294','#535d70'), 'belt':('#a6bcc2','#598397','#556779'),
              'arcade':('#494162','#6a5079','#393853')}
    wall, beam, floor = colors[kind]
    im = Image.new('RGB',GRID,wall)
    d = ImageDraw.Draw(im)
    rect(d,0,108,180,8,beam)
    rect(d,0,237,180,83,floor)
    for x in range(-30,220,23):
        d.line((90+(x-90)*.56,238,x,320),fill=beam)
    for y in (249,269,300):
        d.line((0,y,180,y),fill=beam)
    for x in (12,55,99,143):
        rect(d,x,139,30,65,beam)
        rect(d,x+3,143,24,56,wall)
        rect(d,x+4,145,2,51,'#d0c4b2' if kind!='arcade' else '#866d93')
    if kind=='sale':
        for x,y in ((39,153),(147,157)):
            rect(d,x,y,19,12,'#a75e70')
            d.polygon([(x+12,y+2),(x+16,y+6),(x+12,y+10),(x+4,y+10),(x+4,y+2)],fill=GOLD)
    elif kind=='belt':
        for x in (21,67,113,159):
            rect(d,x,147,20,13,DARK)
            d.line((x+5,155,x+15,151),fill=MINT,width=2)
    else:
        for x in (32,71,153):
            rect(d,x,150,11,2,PINK)
            rect(d,x+5,153,2,2,GOLD)
    return im


def black_cat(parts,x,y,t,direction=1):
    cat(parts,x,y,t,direction)
    parts[-1] = parts[-1].replace('#695576','#292335').replace('#614c72','#4d4059')


def box(d,x,y,i,angle=0):
    if angle:
        tile=Image.new('RGBA',(34,20))
        box(ImageDraw.Draw(tile),2,1,i)
        return tile.rotate(angle,Image.Resampling.NEAREST,expand=True)
    colors=('#d1936f','#e3ae73','#ba775f','#e2a472')
    rect(d,x+2,y+3,28,15,'#63546c')
    rect(d,x,y,28,15,colors[i%4])
    rect(d,x,y,28,2,'#f5cea0')
    rect(d,x+13,y,4,14,'#9b685f')
    rect(d,x+19,y+7,6,4,'#fcdfaf')


def sale(n,retry):
    t=n/FPS
    dframe=Image.new('RGBA',GRID)
    d=ImageDraw.Draw(dframe)
    parts=[]
    fail=not retry and n>=FAIL
    pull=ramp(t,1.42,2)
    fall=ramp(t,2,2.80) if fail else 0
    taken=ramp(t,.85,2.18) if retry else 0
    return_box=ramp(t,5.40,6.20) if retry else 0
    settle=ramp(t,6.78,7.43) if retry else 0
    paw=pulse(t,6.38,6.74,6.82,7.10) if retry else 0
    shake=math.sin(t*46)*1.6*pulse(t,2,2.11,2.24,2.62) if fail else 0
    actor_x=91-18*fall
    crouch=pulse(t,2.06,2.52,3.22,4.12) if fail else 0
    actor_y=222+14*crouch
    reach=between((112,227),(121,233),pull)
    if retry:
        take=pulse(t,.13,.83,2.19,2.73)
        reach=between(reach,(123-14*taken,202+27*taken),take)
        reach=between(reach,(112,227),settle)
    elif fail:
        reach=between(reach,(actor_x+9,actor_y-12),fall)
    pose(parts,d,actor_x,actor_y,(actor_x-6,actor_y+8),reach,feet_at(actor_x),t*(1-settle),mood=6.5 if fail else 0)
    rect(d,117,247,47,5,'#546278')
    for i in range(4):
        # The bottom carton is offset from the other three, visibly loading the stack.
        start_x,start_y=121-i*3,232-i*15
        x=start_x+shake
        y=start_y
        if fail:
            p=ramp(t,2+i*.035,2.75+i*.16)
            x=start_x-((20+i*6)*p)
            y=start_y+(254-i*3-start_y)*p-9*math.sin(math.pi*p)
        elif retry:
            tilt=(1-paw)*ramp(t,0,.84)*(1-settle)
            x+=i*3*tilt
            if i==3:
                move=taken*(1-return_box)
                x,y=between((x,y),(100,230),move)
        if fail and i>0:
            tile=box(d,x,y,i,(15+12*i)*p*(-1)**i)
            if tile:
                dframe.alpha_composite(tile,(round(x+14-tile.width/2),round(y+8-tile.height/2)))
            else:
                box(d,x,y,i)
        else:
            box(d,x+7*paw if i==0 else x,y,i)
    if retry and 5.95<t<7.19:
        cx=169-13*pulse(t,5.95,6.73,6.82,7.18)
        black_cat(parts,cx,244,t,-1)
        if paw:
            d.line((round(cx-7),245,round(cx-7-10*paw),244),fill='#34253d',width=2)
    camera=crop(111,200,128+6*fall-3*paw)
    return set_image('sale'),dframe,camera,''.join(parts)


def suitcase(d,x,y,color,tag=False):
    rect(d,x+1,y+2,20,13,'#333549')
    rect(d,x,y,20,12,color)
    rect(d,x+4,y,1,11,'#eed1a0')
    rect(d,x+14,y,1,11,'#eed1a0')
    rect(d,x+6,y-3,7,3,DARK)
    rect(d,x+8,y-2,4,2,'#9cafb1')
    if tag:
        rect(d,x+15,y+4,5,3,GOLD)


def belt(n,retry):
    t=n/FPS
    props=Image.new('RGBA',GRID)
    d=ImageDraw.Draw(props)
    parts=[]
    fail=not retry and n>=FAIL
    pulled=ramp(t,1.20,2)
    spin=ramp(t,2,2.40) if fail else 0
    settle=ramp(t,6.99,7.44) if retry else 0
    stage=set_image('belt').copy()
    belt_draw=ImageDraw.Draw(stage)
    rect(belt_draw,110,250,56,7,'#52657b')
    belt_draw.ellipse((88,194,175,255),fill='#26394c',outline='#606e80',width=3)
    belt_draw.ellipse((102,204,161,242),fill='#759aa1',outline='#4e647a',width=2)
    phase=t*math.tau/(224/FPS)*2
    for i in range(14):
        a=i*math.tau/14+phase
        x,y=132+39*math.cos(a),225+26*math.sin(a)
        disc(belt_draw,x,y,1.6,.6,'#9db2ae')
    a=2.53-ramp(t,.17,2.26)*1.11 if retry else 2.53
    bags=[(a,'#c27787',True),(5.1+phase,'#678da1',False),(.48+phase,'#a48b72',False)]
    pickup=pulse(t,2.2,2.58,3.91,4.52) if retry else 0
    bx=132+35*math.cos(a)-8
    by=223+22*math.sin(a)-7
    carry=between((bx,by),(91,212),pickup)
    for i,(angle,color,is_mine) in enumerate(bags):
        px,py=132+35*math.cos(angle)-8,223+22*math.sin(angle)-7
        if is_mine and retry:
            if t>4.52:
                a2=2.53+ramp(t,6.0,7.43)*1.6-1.6
                px,py=132+35*math.cos(a2)-8,223+22*math.sin(a2)-7
            else:
                px,py=carry
        suitcase(d,px,py,color,is_mine)
    x,y=79,225
    if fail:
        travel=(t-2)*3.22
        x,y=between((79,225),(125-31*math.cos(travel),215+19*math.sin(travel)),spin)
    arm=between((100,223),(105,227),pulled)
    if fail:
        arm=between(arm,(x+14,y-10),spin)
    elif retry:
        arm=between((100,223),(carry[0]+9,carry[1]-2),pickup)
    limb_drop=25*spin
    pose(parts,d,x,y,(x-10,y-11 if spin else y+7),arm,
         ((x-6,263-limb_drop+(y-223)*spin),(x+6,263-limb_drop+(y-223)*spin)),
         t*(1-settle),mood=6.5 if fail else 0)
    if spin:
        for i in range(4):
            rect(d,x-19-i*3, y-13+i*5,5,1,GOLD)
    if retry and 3.7<t<6.3:
        black_cat(parts,145+10*math.sin(t*2),231+6*math.sin(t*4),t)
    return stage,props,crop(110,201,139),''.join(parts)


def kart(d,x,y,trail=False):
    if trail:
        d.polygon([(x-3,y+5),(x+3,y+5),(x,y+18)],fill=GOLD)
    for sx in (-5,4):
        rect(d,x+sx,y-3,3,8,'#202535')
    rect(d,x-4,y-5,9,9,'#ed846f')
    rect(d,x-2,y-4,5,4,'#ffcf90')
    rect(d,x-3,y+3,7,2,'#ba5570')


def arcade(n,retry):
    t=n/FPS
    stage=set_image('arcade').copy()
    props=Image.new('RGBA',GRID)
    d=ImageDraw.Draw(stage)
    parts=[]
    fail=not retry and n>=FAIL
    touch=pulse(t,1.45,2,2.08,2.47) if not retry else pulse(t,3.57,3.88,4.07,4.46)
    settle=ramp(t,6.91,7.43) if retry else 0
    # Draw the same TV/controller composition for both timelines.
    rect(d,99,154,67,76,'#7e708d')
    rect(d,96,158,67,72,'#32263f')
    rect(d,101,163,57,59,'#384e4c')
    d.line((128,219,128,186,150,186,150,171),fill='#2b323f',width=19,joint='curve')
    d.line((128,219,128,186,150,186,150,171),fill='#56616d',width=14,joint='curve')
    d.line((119,214,119,190,123,180,144,180),fill='#bd8b88',width=2)
    squish=pulse(t,2.13,2.32,2.43,2.63) if fail else 0
    for i in range(4):
        rect(d,117+i*5,175-4*squish,4,4+4*squish,'#df92a8')
    vx,vy=128,207+4*math.sin(t*5)*(1-settle)
    turbo=False
    if fail:
        p=ramp(t,2,2.30)
        vy=207-36*p+5*pulse(t,2.32,2.53,2.73,3.21)
        turbo=t<2.30
    if retry:
        bend=ramp(t,.9,2.24)*(1-settle)
        vx=128+21*ramp(t,2.24,3.36)*(1-settle)
        vy=207-21*bend-14*ramp(t,3.68,4.21)*(1-settle)
        turbo=3.87<t<4.57
    kart(d,round(vx),round(vy),turbo)
    if fail and t<4.7:
        scatter=ramp(t,2.10,3.25)
        for i in range(8):
            x=128+18*math.cos(i*2)*scatter
            y=173+13*math.sin(i*2)*scatter
            rect(d,x,y,2,2,GOLD if i%2 else PINK)
    rect(d,94,229,69,12,'#644762')
    rect(d,106,228,18,8,'#9d7796')
    disc(d,117,230,4,2,'#f97f78' if touch>.9 else '#d66071')
    x,y=90,225
    d=ImageDraw.Draw(props)
    shocked=pulse(t,2.12,2.38,2.9,3.59) if fail else 0
    arm=between((110,223),(117,230),touch)
    pose(parts,d,x-4*shocked,y+4*shocked,(x-5,y+5),arm,feet_at(x-4*shocked),t*(1-settle),mood=6.5 if fail else 0)
    if retry and 6.0<t<7.25:
        q=pulse(t,6.0,6.79,6.83,7.24)
        black_cat(parts,155-27*q,230,t,-1)
        if q>.7:
            d.line((round(143-25*q),233,117,231),fill='#342640',width=2)
            disc(d,117,230,4,2,'#ffab78')
    return stage,props,crop(117,195,125),''.join(parts)


EPISODES={
 '11-the-bottom-box':(sale,((2,'foley-card-slide',.75,-.2),(2.17,'impact-medium-soft',1.2,.2),(2.68,'foley-card-touch',.65,.1),(3.31,'impact-light-soft',.46,-.18),(11.38,'foley-card-touch',.52,.15),(12.43,'foley-card-slide',.68,.1),(17.22,'foley-card-slide',.61,-.17))),
 '12-the-baggage-carousel-shortcut':(belt,((2,'foley-fabric-touch',.72,-.22),(2.26,'impact-medium-soft',1.06,.12),(3.31,'foley-plastic-slide',.52,.22),(5.10,'foley-plastic-slide',.48,-.15),(12.75,'foley-plastic-touch',.67,.15),(13.14,'impact-light-soft',.52,.14),(16.8,'click-tap-soft',.32,.15))),
 '13-he-hit-turbo-too-early':(arcade,((2,'click-tap-firm',.78,0),(2.11,'swish-medium',.71,.15),(2.25,'impact-medium-soft',1.06,.12),(11.87,'click-tap-soft',.4,.13),(14.37,'click-tap-firm',.69,.12),(14.43,'swish-medium',.78,.19),(17.28,'click-tap-firm',.57,-.15))),
}


def create(key):
    shot,foley=EPISODES[key]
    marks=tuple(sorted(set(MARKS + (362,415,476,525))))
    out=OUT/key
    out.mkdir(parents=True,exist_ok=True)
    extras=((2.16,'notification-failure-deflate',.67,0),(9,'digital-glitch-clear',.51,0),
            (9.49,'reverse-whoosh-short-soft',.38,0),(10.18,'notification-success-soft',.53,0))
    events=foley+extras
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work=Path(tmp)
        audio=work/'foley.wav'
        mix_foley(audio,{str(i):a for i,(a,*_) in enumerate(events)},
                  [(str(i),s,g,p) for i,(_,s,g,p) in enumerate(events)],18)
        mix=master_audio.master(audio,None,work,18,control_foley=True)
        stills={}
        export=work/'master.mp4'
        frames=pictures(work,stills,shot,marks)
        def finished():
            for n,frame in enumerate(frames):
                if shot is belt and 411<=n<500:
                    frame=label(frame,'1 HP',min(ramp(n,410,416),1-ramp(n,490,500)),y=128,dark=True)
                    if n in marks:
                        stills[n]=frame
                yield frame
        encode(export,mix,finished(),SIZE,EXPORT,FPS)
        verify(export,EXPORT,FPS,TOTAL)
        for i in (RETRY-1,RETRY,TOTAL-1):
            assert ImageChops.difference(stills[0],stills[i]).getbbox() is None
        sheet=Image.new('RGB',(900,340*math.ceil(len(marks)/5)),'#1d202b')
        d=ImageDraw.Draw(sheet)
        for i,n in enumerate(marks):
            x,y=i%5*180,i//5*340
            d.text((x+6,y+4),f'{n/FPS:.2f}s / f{n}',fill='#fff3d2',font=ImageFont.truetype('consolab.ttf',12))
            sheet.paste(stills[n].resize((180,320),Image.Resampling.LANCZOS),(x,y+20))
        sheet.save(out/'contact-review.png')
        stills[0].resize(EXPORT,Image.Resampling.NEAREST).save(out/f'{key}-cover.png')
        export.replace(out/f'{key}.mp4')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',nargs='?',choices=EPISODES)
    selected=parser.parse_args().episode
    for key in ([selected] if selected else EPISODES):
        create(key)

