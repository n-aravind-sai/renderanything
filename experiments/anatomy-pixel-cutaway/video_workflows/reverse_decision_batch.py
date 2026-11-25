"""Direction, previews and verified local exports for the Reverse Decision batch."""

import argparse
from functools import lru_cache
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont, ImageOps

import master_audio
from one_bad_decision_comic import ATLAS_COLUMNS, ATLAS_ROWS, CHROME, composite, rasterize_atlas
from one_bad_decision_hybrid import EXPORT, FPS, SIZE, ramp
from render import encode, verify
from reverse_decision_batch_foley import render_foley
from reverse_decision_batch_scenes import SCENES


STOP = 13.75
REWIND = 15.
FORK = 20.
CORRECT = 21.33
DECISION = .5
SECONDS = 31
CAPACITY = ATLAS_COLUMNS * ATLAS_ROWS

TITLES = {
    'skipped-lid': ('SKIP THE LID?', 'LID FIRST.', 7.50, 'SMOOTHIE EVERYWHERE.'),
    'rolling-chair-shortcut': ('USE THE ROLLING CHAIR?', 'GET THE STEP STOOL.', 8.16, 'THE CHAIR GOT AWAY.'),
    'one-red-sock': ('ONE RED SOCK WON’T HURT.', 'SORT IT FIRST.', 11.46, 'HIS WHITE SHIRT IS PINK.'),
}


@lru_cache(maxsize=4)
def font(size):
    return ImageFont.truetype('arialbd.ttf', size)


def label(picture, text, strength, *, y=154, dark=False, icon=None):
    if strength <= .001:
        return picture
    overlay = picture.copy()
    draw = ImageDraw.Draw(overlay)
    family = font(31 if len(text) < 21 else 27)
    width = round(draw.textlength(text, font=family))
    icon_width = 34 if icon else 0
    x = (SIZE[0] - width - icon_width)//2 - 11
    # The slight slide rides the same easing as the opacity.
    y -= round((1-strength)*9)
    box = (x-13, y-5, x+width+icon_width+13, y+38)
    draw.rounded_rectangle(box, radius=4, fill='#1e1e28' if dark else '#f7e6b6')
    color = '#f4f1e7' if dark else '#382d38'
    if icon == 'pause':
        draw.rectangle((x+4,y+7,x+8,y+26), fill=color)
        draw.rectangle((x+13,y+7,x+17,y+26), fill=color)
    elif icon == 'rewind':
        for dx in (0, 12):
            draw.polygon(((x+dx,y+17),(x+dx+11,y+8),(x+dx+11,y+26)), fill=color)
    draw.text((x+icon_width,y+1), text, font=family, fill=color)
    return Image.blend(picture, overlay, strength)


def reverse_time(t):
    # The first half retraces quickly. The last half eases back to the hand pose.
    p = ramp(t, REWIND, FORK)
    return STOP - (STOP-DECISION)*p


def source(t):
    if t < STOP:
        return t, False
    if t < REWIND:
        return STOP, False
    if t < FORK:
        return round(reverse_time(t)*12)/12, False
    if t < CORRECT:
        return DECISION, False
    return DECISION+t-CORRECT, True


def grade(picture, amount):
    if amount <= .001:
        return picture
    monochrome = ImageOps.autocontrast(ImageOps.grayscale(picture), cutoff=.65).convert('RGB')
    return Image.blend(picture, monochrome, amount)


def finish_frame(episode, picture, t, memory):
    if t < 2.13:
        return label(picture, TITLES[episode][0], ramp(t,-.12,.15)*(1-ramp(t,1.73,2.13)))
    if STOP <= t < REWIND:
        picture = grade(picture, ramp(t,STOP,STOP+.32))
        return label(picture,'TIME STOPPED',ramp(t,STOP+.11,STOP+.28)*(1-ramp(t,REWIND-.14,REWIND)),
                     icon='pause', dark=True)
    if REWIND <= t < FORK:
        remaining = int(reverse_time(t))
        picture = grade(picture, 1)
        return label(picture,f'REWIND   00:{remaining:02d}',ramp(t,REWIND,REWIND+.16)*(1-ramp(t,FORK-.24,FORK)),
                     icon='rewind', dark=True)
    if FORK <= t < CORRECT:
        picture = grade(picture, 1-ramp(t,FORK,FORK+.27))
        amount = ramp(t,FORK+.17,FORK+.43)*(1-ramp(t,CORRECT-.27,CORRECT))
        overlay = picture.copy()
        x, y = (SIZE[0]-memory.width)//2-8, 214-round(12*(1-amount))
        draw = ImageDraw.Draw(overlay)
        draw.rounded_rectangle((x-5,y-5,x+memory.width+5,y+memory.height+5), radius=8, fill='#36333d')
        overlay.paste(memory,(x,y))
        picture = Image.blend(picture,overlay,amount)
        return label(picture,'I REMEMBER.',amount)
    if CORRECT <= t < CORRECT+2.4:
        return label(picture,TITLES[episode][1],ramp(t,CORRECT+.04,CORRECT+.29)*(1-ramp(t,CORRECT+1.94,CORRECT+2.4)))
    return picture


def styled_frames(episode, work):
    scene = SCENES[episode]
    memory_data = scene(TITLES[episode][2],False)
    memory_atlas = rasterize_atlas([memory_data[3]], work, CHROME, -1)
    memory_full = composite(memory_data,memory_atlas,0,0,())
    memory = grade(memory_full.crop((92,353,501,638)),1).resize((296,206),Image.Resampling.LANCZOS)
    poses = [i/FPS for i in range(0, SECONDS*FPS, 2)]
    for start in range(0,len(poses),CAPACITY):
        batch = poses[start:start+CAPACITY]
        shots = [scene(*source(t)) for t in batch]
        atlas = rasterize_atlas([d[3] for d in shots],work,CHROME,start)
        for i,(data,t) in enumerate(zip(shots,batch)):
            picture = composite(data,atlas,i,t,())
            yield finish_frame(episode,picture,t,memory)
            yield finish_frame(episode,picture,t+1/FPS,memory)


def opening(episode, output, work):
    # Left is the choice-first opening. Right leads with the consequence and eases back to the same setup.
    scene = SCENES[episode]
    times = [i/12 for i in range(42)]
    still = scene(TITLES[episode][2],False)
    still_atlas = rasterize_atlas([still[3]],work,CHROME,-1)
    consequence = composite(still,still_atlas,0,0,())
    command = ['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','540x480',
               '-framerate','12','-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p',str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as job:
        for start in range(0,len(times),CAPACITY):
            batch = times[start:start+CAPACITY]
            shots = [scene(t,False) for t in batch]
            atlas = rasterize_atlas([row[3] for row in shots],work,CHROME,start)
            for i,(data,t) in enumerate(zip(shots,batch)):
                opener = composite(data,atlas,i,t,())
                a = label(opener,TITLES[episode][0],1-ramp(t,1.73,2.13))
                b = Image.blend(opener,consequence,1-ramp(t,.35,.86))
                b = label(b,TITLES[episode][3] if t < .60 else TITLES[episode][0],1-ramp(t,1.73,2.13))
                sheet = Image.new('RGB',(540,480))
                sheet.paste(a.resize((270,480),Image.Resampling.LANCZOS),(0,0))
                sheet.paste(b.resize((270,480),Image.Resampling.LANCZOS),(270,0))
                job.stdin.write(sheet.tobytes())
        job.stdin.close()
        if job.wait():
            raise RuntimeError('Opening comparison encoding failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=SCENES)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--openings',action='store_true')
    args = parser.parse_args()
    output = args.output.resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        work = Path(scratch)
        video = work / 'export.mp4'
        if args.openings:
            opening(args.episode,video,work)
        else:
            audio = render_foley(args.episode,work,SECONDS,stop=STOP,rewind=REWIND,fork=FORK,
                                 corrected=CORRECT,decision=DECISION)
            mix = master_audio.master(audio,None,work,SECONDS,control_foley=True)
            encode(video,mix,styled_frames(args.episode,work),SIZE,EXPORT,FPS)
            verify(video,EXPORT,FPS,SECONDS*FPS)
        video.replace(output)


if __name__ == '__main__':
    main()
