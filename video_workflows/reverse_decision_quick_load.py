"""Render the 18-second mute-comedy verification cut using the legacy comic atlas."""

from pathlib import Path
import math
import tempfile

from PIL import Image, ImageDraw, ImageChops, ImageFont

import master_audio
from one_bad_decision import mix_foley
from one_bad_decision_comic import ATLAS_COLUMNS, ATLAS_ROWS, CHROME, composite, rasterize_atlas
from one_bad_decision_hybrid import EXPORT, GRID, SIZE, between, ramp, rect
from one_decision_episodes import cat
from render import encode, verify
from reverse_decision_batch import grade, label
from reverse_decision_batch_scenes import blender, crop, disc, feet_at, lid_shape, pose, pulse, room

FPS = 30
FAIL, LOAD, RETRY, TOTAL = 60, 270, 315, 540
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'renders' / 'previews' / 'reverse-decision' / 'quick-load-verification'
NAME = 'reverse-decision-quick-load-blender'
MARKS = (0, 59, 60, 76, 269, 270, 292, 314, 315, 375, 453, 510, 518, 531, 539)


def scene(number, retry=False):
    t = number / FPS
    props = Image.new('RGBA', GRID)
    d = ImageDraw.Draw(props)
    parts = []
    splash = not retry and number >= FAIL
    hit = t - 2
    shock = pulse(t, 2, 2.25, 2.48, 3.24) if splash else 0
    turned = pulse(t, 3.33, 3.85, 5.15, 6.35) if splash else 0
    settle = ramp(t, 6.72, 7.43) if retry else 0
    press = pulse(t, 1.42, 2, 2.04, 2.50) if not retry else pulse(t, 2.25, 2.56, 2.68, 2.99)
    x = 94-9*shock-2*turned
    y = 223+3*shock
    right = between((113-6*shock,219-12*shock), (118,232), press)
    left = (x-5-4*shock, y+9-25*shock)
    mount = ramp(t,.71,1.66) if retry else 0
    knock = ramp(t,6.65,7.19) if retry else 0
    lid = mount*(1-knock)
    lx, ly = between((103,226),(128,195),lid)
    ly -= 12*math.sin(math.pi*mount)*(1-knock) + 9*math.sin(math.pi*knock)
    if retry:
        reach = pulse(t,.18,.70,1.66,2.04)
        right = between(right, (lx-5,ly-1), reach)
        if 5.48 < t < 7.20:
            jump = pulse(t, 5.76, 6.53, 6.69, 7.17)
            approach = ramp(t,5.48,6.53)*(1-ramp(t,6.72,7.20))
            cx, cy = 168-24*approach, 257-60*jump
            cat(parts,cx,cy,t,-1)
            parts[-1] = parts[-1].replace('#695576','#252031').replace('#614c72','#453852')
            if 6.45 < t < 6.82:
                paw = pulse(t,6.45,6.65,6.72,6.82)
                parts.append(f'<path d="M{cx-7:.1f} {cy+2:.1f} L{cx-8-10*paw:.1f} {cy-2*paw:.1f}" stroke="#312638" stroke-width="2.4" fill="none"/>')
        right = between(right, (113,219), settle)

    animation_t = t*(1-settle) if retry else t
    pose(parts,d,x,y,left,right,feet_at(x),animation_t,mood=6.5 if splash and hit<.95 else 13.95 if splash else 0,
         down=.27*(1-turned),glasses=True)
    motor = 2.56 <= t < 4.75 if retry else 2 <= t < 3.28
    level = .68*(1-.83*ramp(t,2,2.62)) if splash else .68
    blender(d,t,motor,level,0,0)
    # Draw an exposed rim and a separate solid lid to make the risky shortcut readable.
    disc(d,128,196,11,2.6,'#465658','#e3ead4')
    lid_shape(d,lx,ly,round(5*math.sin(math.pi*knock)))
    rect(d,117,231,5,4,'#fa635d' if motor else '#b94449')
    if splash:
        for i in range(18):
            elapsed = hit - i*.016
            if elapsed < 0:
                continue
            dx = i*5-43
            end_y = 229+i%4 if i>6 else 254+i%4
            p = min(1,elapsed/(.81+i%4*.11))
            sx = 128+dx*p
            sy = 195+(end_y-195)*p-((27+i%6*6)*math.sin(math.pi*p))
            disc(d,sx,sy,1.6+i%3*.65,2 if p<1 else 1,'#dc6581' if p<1 else '#b64e72')
        amount=ramp(t,2.22,2.45)
        if amount:
            disc(d,x+7,y-22,4,3,'#b95374')
            disc(d,x+11,y-31,3,2,'#e3788e')
            rect(d,x+4,y-9,5,8,'#b95374')
            drip = (t-2.45)%1.55
            if drip < .60:
                disc(d,x+13,y-10+drip*24,1.2,1.8,'#da7891')
    camera = crop(108,199,116 + 5*shock)
    return room('lid'),props,camera,''.join(parts)


def mapping(number):
    if number < LOAD:
        return number, False
    if number < RETRY:
        return round((LOAD-1)*(RETRY-1-number)/(RETRY-LOAD-1)), False
    return number-RETRY, True


def finish(image, number):
    if LOAD <= number < RETRY:
        step=number-LOAD
        if step == RETRY-LOAD-1:
            return image
        image=grade(image, 1-ramp(step,34,44))
        for index in range(3):
            y=(step*19+index*249)%SIZE[1]
            track=image.crop((0,y,SIZE[0],min(SIZE[1],y+4)))
            image.paste(ImageChops.offset(track,(-1)**index*(9+index*4),0),(0,y))
        return label(image,'RETRY',1-ramp(step,36,44),y=114,dark=True,icon='rewind')
    if FAIL <= number < LOAD:
        image=label(image,'0 HP',1,y=128,dark=True)
        if number < FAIL+4:
            image=Image.blend(image,Image.new('RGB',SIZE,'#f78d9a'),.25*(1-(number-FAIL)/4))
    return image


def pictures(work, stills, shot=scene, marks=MARKS):
    capacity=ATLAS_COLUMNS*ATLAS_ROWS
    shared_pose = (RETRY-1, RETRY, TOTAL-1)
    for start in range(0,TOTAL,capacity):
        batch=range(start,min(start+capacity,TOTAL))
        jobs=[number for number in batch if number not in shared_pose]
        shots=[shot(*mapping(number)) for number in jobs]
        atlas=rasterize_atlas([row[3] for row in shots],work,CHROME,start)
        for number in batch:
            if number in shared_pose:
                frame=stills[0]
            else:
                index=jobs.index(number)
                frame=finish(composite(shots[index],atlas,index,number/FPS,()),number)
            if number in marks:
                stills[number]=frame
            yield frame


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    assert RETRY-LOAD == 45 and TOTAL == 18*FPS
    assert mapping(314) == (0,False) and mapping(315) == (0,True)
    first=scene(0)
    for number in (RETRY-1, RETRY, TOTAL-1):
        candidate=scene(*mapping(number))
        assert candidate[2:] == first[2:]
        assert ImageChops.difference(candidate[1],first[1]).getbbox(alpha_only=False) is None
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work=Path(tmp)
        events=(
            (2,'click-tap-firm',.65,.16),(2,'props-splash',1.1,.19),
            (2.11,'notification-failure-deflate',.75,0),(3.25,'pop-small-bubble',.33,-.15),
            (4.8,'pop-small-bubble',.24,.12),(6.7,'foley-plastic-touch',.26,-.12),
            (9,'digital-glitch-clear',.46,0),(9.49,'reverse-whoosh-short-soft',.36,0),
            (10.18,'notification-success-soft',.52,0),(11.22,'foley-plastic-touch',.43,-.16),
            (12.16,'click-tap-firm',.57,.17),(13.07,'click-tap-medium',.64,.2),
            (15.25,'click-toggle-off-soft',.47,.2),(17.15,'foley-plastic-slide',.6,-.19),
            (17.60,'impact-light-firm',.48,-.15),
        )
        audio=work/'foley.wav'
        mix_foley(audio,{str(i):a for i,(a,*_) in enumerate(events)},
                  [(str(i),effect,gain,pan) for i,(_,effect,gain,pan) in enumerate(events)],18)
        mix=master_audio.master(audio,None,work,18,control_foley=True)
        stills={}
        export=work/'master.mp4'
        encode(export,mix,pictures(work,stills),SIZE,EXPORT,FPS)
        verify(export,EXPORT,FPS,TOTAL)
        assert ImageChops.difference(stills[0],stills[314]).getbbox() is None
        assert ImageChops.difference(stills[0],stills[315]).getbbox() is None
        assert ImageChops.difference(stills[0],stills[539]).getbbox() is None
        sheet=Image.new('RGB',(900,1020),'#1d202b')
        d=ImageDraw.Draw(sheet)
        for i,number in enumerate(MARKS):
            x,y=i%5*180,i//5*340
            d.text((x+6,y+4),f'{number/FPS:.2f}s / f{number}',fill='#fff3d2',font=ImageFont.truetype('consolab.ttf',12))
            sheet.paste(stills[number].resize((180,320),Image.Resampling.LANCZOS),(x,y+20))
        sheet.save(OUT/'contact-review.png')
        stills[76].resize(EXPORT,Image.Resampling.NEAREST).save(OUT/f'{NAME}-cover.png')
        export.replace(OUT/f'{NAME}.mp4')


if __name__=='__main__':
    main()

