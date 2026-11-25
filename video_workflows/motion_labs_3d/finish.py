"""Composite Canvas cels, picture, captions, and original frame-timed Foley."""
import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import re
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import av

from episodes import EPISODES, FPS, ROOT, SIZE, WORK


for source in (ROOT/'video_workflows',ROOT/'video_workflows/shorts_v2',
               ROOT/'video_workflows/motion_labs_vnext'):
    sys.path.insert(0,str(source))

from canvas_session import CanvasSession
from layout_constants import FPS as EXISTING_FPS
from master_audio import levels, master, measure, report
from pilatus_rtx_finish import contact_sheet, make_movie
from render import verify
from render_blueprint import trim_audio
from short_audio import RATE, add, cue_sound, write_wav


INK='#14272d'
WHITE='#fff7e7'
GOLD='#ffcd84'
MINT='#b1efdc'
FONT_FOLDER=Path('C:/Windows/Fonts')


def font(name,size):
    return ImageFont.truetype(str(FONT_FOLDER/f'{name}.ttf'),size)


TITLE=font('segoeuib',76)
CAPTION=font('segoeuib',61)
LABEL=font('segoeuib',32)
MARK=font('segoeuib',27)


def stamp(text):
    h,m,s,ms=map(int,re.split('[:,]',text))
    return round((h*3600+m*60+s+ms/1000)*FPS)


class Edit:
    def __init__(self,key,kind):
        assert EXISTING_FPS==FPS
        self.key,self.kind=key,kind
        self.work=WORK/key
        self.folder=self.work/kind
        self.plan=json.loads((self.work/'timing.json').read_text(encoding='utf-8'))
        self.anchors=json.loads((self.folder/'anchors.json').read_text(encoding='utf-8'))
        self.original_frames=self.work/'frames' if kind=='frames-fixes' else None
        if self.original_frames:
            self.anchors={**json.loads((self.original_frames/'anchors.json').read_text(encoding='utf-8')),**self.anchors}
        pages=(self.work/'captions.srt').read_text(encoding='utf-8-sig').strip().split('\n\n')
        self.pages=[(*map(stamp,p.splitlines()[1].split(' --> ')),p.splitlines()[2]) for p in pages]
        self.starts=[x[0] for x in self.pages]
        self.beat_starts=[b['frame'] for b in self.plan['beats']]

    def cast(self,selected):
        anchors=[(f,self.anchors[str(f)]['skier']) for f in selected if 'skier' in self.anchors[str(f)]]
        if not anchors:
            return {}
        cast={}
        chrome='C:/Program Files/Google/Chrome/Application/chrome.exe'
        with CanvasSession(chrome,Path(__file__).with_name('skier.js')) as browser:
            for start in range(0,len(anchors),18):
                cast.update(browser.paint(anchors[start:start+18],SIZE))
        return cast

    def plane_mask(self,art,layer,polygon):
        if polygon and all(p[2]>0 for p in polygon):
            alpha=art.getchannel('A')
            ImageDraw.Draw(alpha).polygon([(p[0]-layer.x,p[1]-layer.y) for p in polygon], fill=0)
            art.putalpha(alpha)

    def captions(self,d,f):
        i=bisect_right(self.starts,f)-1
        if i<0:
            return
        a,b,text=self.pages[i]
        next_start=self.starts[i+1] if i+1<len(self.starts) else b+3
        if not a<=f<min(next_start,b+4):
            return
        x,y=515,1501
        d.text((x,y-1),text,anchor='mm',font=CAPTION,fill=WHITE,stroke_width=4,stroke_fill=INK)

    @staticmethod
    def plate(d,text,x,y,color=WHITE):
        l,t,r,b=d.textbbox((x,y),text,font=LABEL,anchor='lm')
        d.rounded_rectangle((l-14,t-9,r+14,b+9),radius=9,fill=INK)
        d.text((x,y),text,font=LABEL,anchor='lm',fill=color)

    def render(self,f,layer=None,cover=False):
        path = self.folder/f'{f:04d}.png'
        if self.original_frames and not path.is_file():
            path=self.original_frames/path.name
        with Image.open(path) as source:
            out=source.convert('RGB')
        if out.size!=SIZE:
            out=out.resize(SIZE,Image.Resampling.LANCZOS)
        anchors=self.anchors[str(f)]
        if layer:
            with layer.open() as source:
                art=source.convert('RGBA')
            self.plane_mask(art,layer,anchors.get('mask'))
            out.paste(art,(layer.x,layer.y),art)
        d=ImageDraw.Draw(out)
        color=GOLD if self.key=='chairlift' else MINT
        d.text((78,123),'THE MOTION LABS',font=MARK,anchor='lt',fill=WHITE,stroke_width=2,stroke_fill=INK)
        if f<90 or cover:
            y = 208 if not cover else 245
            d.rounded_rectangle((78,y,143,y+5),radius=2,fill=color)
            d.multiline_text((78,y+27), EPISODES[self.key]['header'],font=TITLE,fill=WHITE,
                             spacing=-5,stroke_width=3,stroke_fill=INK)
        if cover:
            return out
        beat=bisect_right(self.beat_starts,f)-1
        if self.key=='chairlift' and f>=27 and beat==0:
            for x,y,z in anchors.get('rope_motion',[]):
                if 45<x<1030 and 338<y<1300 and z>0:
                    d.ellipse((x-4,y-4,x+4,y+4),fill=GOLD)
        if self.key=='washer' and beat==5:
            self.plate(d,'SIMULATION',79,198,MINT)
            self.plate(d,'LIQUID HELD EVEN',79,455)
            self.plate(d,'LIQUID FREE TO SHIFT',79,1021,MINT)
        self.captions(d,f)
        return out


def make_foley(key,edit):
    count=edit.plan['count']
    boundaries=[b['frame']/FPS for b in edit.plan['beats']]+[count/FPS]
    duration=count/FPS
    t=np.arange(round(duration*RATE))/RATE
    rng=np.random.default_rng(1029 if key=='chairlift' else 432)
    fx=np.zeros((t.size,2),dtype=np.float64)
    n=rng.normal(0,1,t.size)
    soft=np.convolve(n,np.hanning(129)/64,mode='same')
    events=[]
    if key=='chairlift':
        wind=.021*soft*(.85+.15*np.sin(math.tau*.23*t))
        station=.023*(np.sin(math.tau*57*t)+.24*np.sin(math.tau*119*t))
        station*=.61+.39*np.cos(math.tau*.26*t)**2
        fx[:,0]=wind+station
        fx[:,1]=np.roll(wind,117)+station*.88
        def cue(beat,progress,style,pitch,level,pan):
            a,b=boundaries[beat:beat+2]
            events.append((a+(b-a)*progress,style,pitch,level,pan))
        cue(1,.49,'metal',710,.34,-.28)
        cue(1,.73,'catch',194,.17,.12)
        cue(2,.942,'crunch',105,.22,-.09)
        cue(2,.963,'thud',133,.33,.06)
        cue(4,.51,'metal',730,.48,.18)
        cue(4,.52,'catch',285,.30,.16)
        a,b=boundaries[2:4]
        for when in np.arange(a+.14,b,.407):
            events.append((when,'metal',345,.10,.21))
        a,b=boundaries[3:5]
        drive=np.clip(np.minimum((t-a)/.6,(b-t)/.46),0,1)
        fx[:,1]+=drive*.043*np.sin(math.tau*(74*t+4.5*np.clip(t-a,0,b-a)**2))
    else:
        active=np.ones_like(t)
        a,b=boundaries[3:5]
        active[(t>=a)&(t<b)]=.40
        motor=.061*active*(np.sin(math.tau*(49*t+1.1*np.sin(t*.7)))+
                           .19*np.sin(math.tau*96*t))
        fx[:,0]=motor+.028*soft
        fx[:,1]=motor*.96+.028*np.roll(soft,61)
        for when in np.arange(.03,boundaries[3],.307):
            progress=np.clip((when-boundaries[1])/(boundaries[3]-boundaries[1]),0,1)
            events.append((when,'thud',116,.42-.19*progress,.03))
        for when in np.arange(boundaries[3]+.44,boundaries[5],.67):
            progress=(when-boundaries[3])/(boundaries[5]-boundaries[3])
            events.append((when,'glug',174,.16*(1-.62*progress),-.13))
        for when in np.arange(boundaries[5]+.04,duration,.38):
            events.append((when,'thud',106,.34,-.02))
    for when,style,pitch,gain,pan in events:
        add(fx,when,cue_sound(style,pitch,rng)*gain,pan)
    # Keep ambience running across the loop while avoiding a sample step at the splice.
    ramp=np.linspace(.5,1,round(RATE*.014))
    fx[:len(ramp)]*=ramp[:,None]
    fx[-len(ramp):]*=ramp[::-1,None]
    work=edit.work
    score=work/'foley.wav'
    write_wav(score,fx,RATE)
    (work/'foley-cues.json').write_text(json.dumps(
        [{'seconds':round(s,4),'frame':round(s*FPS),'cue':name} for s,name,*_ in sorted(events)],indent=2),encoding='utf-8')
    mixed=master(score,work/'voice.wav',work,duration,control_foley=True)
    exact=work/'delivery-audio.m4a'
    trim_audio(mixed,exact,duration)
    return exact


def proof_frames(edit):
    tagged=[0,6]
    for b in edit.plan['beats']:
        tagged.extend(b['frame']+round((b['stop']-b['frame']-1)*p) for p in (.50,.88))
    tagged.append(edit.plan['count']-1)
    if edit.key=='chairlift':
        b=edit.plan['beats'][2]
        tagged.extend(b['frame']+round((b['stop']-b['frame']-1)*p) for p in (.94,.98))
        b=edit.plan['beats'][5]
        tagged.extend(b['frame']+round((b['stop']-b['frame']-1)*p) for p in (.25,.66,.96))
    return sorted({i for i in tagged if str(i) in edit.anchors})


def preview(edit):
    folder=edit.work
    frames=sorted(map(int,edit.anchors))
    runs=[]
    for i in frames:
        if not runs or i!=runs[-1][-1]+1:
            runs.append([])
        runs[-1].append(i)
    clip=max(runs,key=len)
    if edit.kind=='proof-fixes':
        selected=[121,142,174,181,198,370,376,383,510,511,547,572,583,586,598,630,672,701] if edit.key=='chairlift' else [124,157,208,261,319,384,454,474,530,567,614,687,708]
        destination=edit.folder
    else:
        selected=proof_frames(edit)
        destination=folder
    make_movie(edit,clip,(432,768),destination/'motion-proof.mp4')
    contact_sheet(edit,selected,destination/'contact-sheet.jpg')


def encoded_review(movie, selected, destination, count):
    """Inspect the exported H.264 frames rather than re-compositing source stills."""
    selected=set(selected)
    width,height=216,384
    sheet=Image.new('RGB',(width*5,408*math.ceil(len(selected)/5)),INK)
    draw=ImageDraw.Draw(sheet)
    shown=0
    with av.open(str(movie)) as media:
        for i,frame in enumerate(media.decode(video=0)):
            if frame.time is None or abs(float(frame.time)-i/FPS)>.001:
                raise RuntimeError(f'Video timestamp discontinuity at output frame {i}.')
            if i not in selected:
                continue
            tile=frame.to_image().resize((width,height),Image.Resampling.LANCZOS)
            if max(high for _,high in tile.getextrema())<28:
                raise RuntimeError(f'Output frame {i} is blank.')
            x,y=shown%5*width,shown//5*408
            sheet.paste(tile,(x,y+23))
            draw.text((x+7,y+6),f'{i/FPS:05.2f}s / {i:04d}',fill=WHITE)
            shown+=1
    if shown!=len(selected) or i+1!=count:
        raise RuntimeError('The decoded sequence lost frames.')
    sheet.save(destination,quality=94)


def write_shot_plan(edit):
    chair=[
        ('Incoming chair and cable','Approach the return terminal with the orange end panel in view.'),
        ('Lever, jaw and support rollers','Open the spring-biased grip while the support track carries the chair.'),
        ('Conveyor tires, boots and seat','Follow the tire line to the skier. Hold the planted boots through seating.'),
        ('Chair and cable side by side','Follow the tire drive to the exit as the occupied chair gains speed.'),
        ('Spring and jaw','Hold the contact and show the support track ending after the jaw closes.'),
        ('Boarding chair and uphill chair','Compare both speeds in one frame. Return to the incoming-chair angle for the loop.'),
    ]
    washer=[
        ('Cabinet edge and wall seam','Start in the laundry room with the washer thumping.'),
        ('Towel and basket axis','Reveal the attached load and its orbit in an aligned cutaway.'),
        ('Sealed ring and basket rim','Follow the attached ring into an overhead view.'),
        ('Liquid band opposite towel','Slow the same spin to show the liquid layer thickening across the ring.'),
        ('Towel and liquid band','Hold the view as they rotate on opposite sides of the basket.'),
        ('Matching cabinet edges','Replay the same load and spin speed with the fluid held even and free to shift.'),
    ]
    events=json.loads((edit.work/'foley-cues.json').read_text(encoding='utf-8'))
    record=[]
    for beat,(focal,action) in zip(edit.plan['beats'],chair if edit.key=='chairlift' else washer,strict=True):
        record.append({
            'shot':beat['id'],'frame_start':beat['frame'],'frame_end_exclusive':beat['stop'],
            'voice_end_frame':beat['voice_end'],'narration':beat['narration'],'focal_part':focal,
            'action':action,'foley':[e for e in events if beat['frame']<=e['frame']<beat['stop']],
        })
    (edit.work/'shot-plan.json').write_text(json.dumps(record,indent=2),encoding='utf-8')


def check_voice_sync(movie, edit):
    """Compare a speech window in each encoded shot with the locked narration."""
    rate=24000
    with wave.open(str(edit.work/'voice.wav'),'rb') as voice:
        assert voice.getframerate()==rate and voice.getnchannels()==1
        reference=np.frombuffer(voice.readframes(voice.getnframes()),dtype='<i2').astype(np.float64)
    with av.open(str(movie)) as media:
        resample=av.AudioResampler(format='s16',layout='mono',rate=rate)
        decoded=np.concatenate([out.to_ndarray().ravel() for in_frame in media.decode(audio=0)
                                for out in resample.resample(in_frame)]).astype(np.float64)
    reference=np.diff(reference)
    decoded=np.diff(decoded)
    matches=[]
    for beat in edit.plan['beats']:
        start=round(beat['frame']*rate/FPS)+rate//14
        stop=round(beat['voice_end']*rate/FPS)-rate//14
        window=round(.36*rate)
        candidates=range(start,stop-window+1,rate//15)
        left=max(candidates,key=lambda at: float(np.linalg.norm(reference[at:at+window])))
        right=left+window
        sample=reference[left:right]
        sample=sample-np.mean(sample)
        energy=np.linalg.norm(sample)
        scores=[]
        for shift in range(-1200,1201,24):
            current=decoded[left+shift:right+shift]
            current=current-np.mean(current)
            score=float(np.dot(sample,current)/(energy*np.linalg.norm(current)))
            scores.append((score,shift))
        score,shift=max(scores)
        if score<.86 or abs(shift)>rate/FPS:
            raise RuntimeError(f'The {beat["id"]} voice is out of sync in {movie.name}.')
        matches.append({'shot':beat['id'],'offset_ms':shift*1000/rate,'correlation':round(score,3)})
    return matches


def finish(edit):
    work=edit.work
    count=edit.plan['count']
    fixing=edit.kind=='frames-fixes'
    release=work/'revision' if fixing else work
    release.mkdir(exist_ok=True)
    movie=release/f'{edit.plan["slug"]}.mp4'
    pending=release/'encoding.mp4'
    original=work/f'{edit.plan["slug"]}.mp4'
    track=original if fixing else make_foley(edit.key,edit)
    make_movie(edit,list(range(count)),SIZE,pending,track)
    verify(pending,SIZE,FPS,count)
    loudness,peak=levels(measure(pending))
    report(loudness,peak)
    sync=check_voice_sync(pending,edit)
    shot = 31 if edit.key=='chairlift' else edit.beat_starts[4]+37
    edit.render(shot,edit.cast([shot]).get(shot),cover=True).save(release/'cover.png')
    grades=[0,shot,count-1]+[b['frame']+(b['stop']-b['frame'])//2 for b in edit.plan['beats']]
    if fixing:
        grades += [181,370,376,383,586,708] if edit.key=='chairlift' else [208,530,567,708,788]
        def audio_digest(filename):
            with av.open(str(filename)) as media:
                from hashlib import sha256
                content=sha256()
                for packet in media.demux(audio=0):
                    content.update(bytes(packet))
                return content.hexdigest()
        if audio_digest(pending)!=audio_digest(original):
            raise RuntimeError('The revision changed the approved AAC audio stream.')
    else:
        write_shot_plan(edit)
    encoded_review(pending,grades,release/'encoded-review.jpg',count)
    pending.replace(movie)
    qa={
        'video':movie.name,'frames':count,'fps':FPS,'duration_sec':count/FPS,'resolution':SIZE,
        'audio_lufs':loudness,'true_peak_dbtp':peak,'aac_sample_rate':RATE,'channels':2,
        'tail_silence_sec':edit.plan['tail_silence_sec'],'whisper_edit_groups':edit.plan['whisper_edit_groups'],
        'canvas_character_frames':sum('skier' in a for a in edit.anchors.values()),
        'blender_gpu':json.loads((edit.folder/'gpu.json').read_text(encoding='utf-8')),
        'encoded_voice_sync':sync,
        'full_decode':'pass',
    }
    if fixing:
        qa['audio_bit_identical_to_original']=True
        qa['revised_3d_frames']=sum(p.suffix=='.png' for p in edit.folder.iterdir())
    (release/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    print(movie,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('episode',choices=tuple(EPISODES))
    p.add_argument('kind',choices=('proof','proof-revised','proof-final','frames','proof-fixes','frames-fixes'))
    args=p.parse_args()
    edit=Edit(args.episode,args.kind)
    (preview if args.kind.startswith('proof') else finish)(edit)
