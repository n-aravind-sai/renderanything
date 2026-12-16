"""Composite the approved landscape episode and verify the encoded master."""
from bisect import bisect_right
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys

import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ski_lift_script import FPS, ROOT, SIZE, SLUG, TITLE, WORK
from ski_lift_render import REPAIR_PARTS, repair_selection

for folder in (ROOT/'video_workflows',ROOT/'video_workflows/shorts_v2',
               ROOT/'video_workflows/motion_labs_vnext'):
    sys.path.insert(0,str(folder))

from canvas_session import CanvasSession
from finish import check_voice_sync
from master_audio import levels, master, measure
from pilatus_rtx_finish import make_movie
from render import verify
from render_blueprint import trim_audio
from short_audio import RATE, add, cue_sound, write_wav


IVORY='#fff9ec'
DARK='#142633'
GOLD='#ffd087'
BLUE='#82e5ed'
FONT_DIR=Path('C:/Windows/Fonts')
FONTS={size:ImageFont.truetype(str(FONT_DIR/'segoeuib.ttf'),size)
       for size in (23,27,32,38,44,54,71,91)}


def frame_at(stamp):
    h,m,s,ms=map(int,re.split('[:,]',stamp))
    return round((h*3600+m*60+s+ms/1000)*FPS)


def label(d,text,point,size=32,tint=IVORY,anchor='ls',stroke=3):
    d.text(point,text,font=FONTS[size],fill=tint,anchor=anchor,stroke_width=stroke,stroke_fill=DARK)


def leader(d,text,at,target,tint=IVORY):
    x,y,z=target
    if not (32<x<SIZE[0]-32 and 54<y<SIZE[1]-115 and z>.25):
        return
    start=(at[0]+18,at[1]+11)
    elbow=(start[0]+60 if x>start[0] else start[0]-60,start[1])
    d.line((start,elbow,(x,y)),fill=DARK,width=7,joint='curve')
    d.line((start,elbow,(x,y)),fill=tint,width=3,joint='curve')
    d.ellipse((x-6,y-6,x+6,y+6),fill=tint,outline=DARK,width=2)
    label(d,text,at,32,tint)


class Picture:
    def __init__(self,target):
        self.work=WORK
        self.plan=json.loads((WORK/'timing.json').read_text(encoding='utf-8'))
        self.folder=WORK/target
        original=(WORK/'frames-a',WORK/'frames-b')
        self.picture_folders=(original if target=='split' else
                              (*original,*(WORK/key for key in REPAIR_PARTS)) if target=='repair'
                              else (self.folder,))
        self.anchors={}
        self.paths={}
        for folder in self.picture_folders:
            rows=json.loads((folder/'anchors.json').read_text(encoding='utf-8'))
            if target=='repair' and folder.name in REPAIR_PARTS:
                expected=repair_selection(self.plan,folder.name)
                if any(str(i) not in rows or not (folder/f'{i:05}.jpg').is_file() for i in expected):
                    raise RuntimeError(f'The revised picture is incomplete in {folder.name}.')
            self.anchors.update(rows)
            self.paths.update({int(i):folder/f'{int(i):05}.jpg' for i in rows})
        pages=(WORK/'captions.srt').read_text(encoding='utf-8').strip().split('\n\n')
        self.pages=[(*map(frame_at,p.splitlines()[1].split(' --> ')),p.splitlines()[2]) for p in pages]
        self.page_starts=[a for a,_,_ in self.pages]
        self.shots=self.plan['beats']
        self.starts=[b['frame'] for b in self.shots]

    def cast(self,selected):
        draws={}
        visible=[(i,self.anchors[str(i)]['skier']) for i in selected if 'skier' in self.anchors[str(i)]]
        if not visible:
            return draws
        browser='C:/Program Files/Google/Chrome/Application/chrome.exe'
        with CanvasSession(browser,Path(__file__).with_name('skier.js')) as canvas:
            for index in range(0,len(visible),24):
                draws.update(canvas.paint(visible[index:index+24],SIZE))
                if index and index%480==0:
                    print(f'Canvas character cels {index}/{len(visible)}',flush=True)
        return draws

    def composite_skier(self,back,layer,info):
        with layer.open() as source:
            ink=source.convert('RGBA')
        polygon=info.get('mask')
        if polygon and all(p[2]>0 for p in polygon):
            alpha=ink.getchannel('A')
            ImageDraw.Draw(alpha).polygon([(x-layer.x,y-layer.y) for x,y,_ in polygon],fill=0)
            ink.putalpha(alpha)
        back.paste(ink,(layer.x,layer.y),ink)

    def comparison(self,d,info):
        d.line((60,585,1860,585),fill='#6b8792',width=1)
        label(d,'FIXED GRIP',(98,104),38,GOLD)
        label(d,'DETACHABLE GRIP',(98,615),38,BLUE)
        label(d,'SIMULATED ELAPSED TIME',(1823,100),23,IVORY,'rs')
        label(d,f'{info["clock"]:0.1f} s',(1825,155),54,IVORY,'rs')
        for index,ticks in enumerate(info['ticks']):
            tint=(GOLD,BLUE)[index]
            start=ticks[0][0]
            stop=ticks[-1][0]
            end=start+(stop-start)*info['distance'][index]/20
            y=(570,924)[index]
            d.line((start,y,stop,y),fill='#617b87',width=2)
            d.line((start,y,end,y),fill=tint,width=5)
            if info['distance'][index]>.03:
                d.ellipse((end-6,y-6,end+6,y+6),fill=tint)
            for metres,(x,y,_) in zip((0,5,10,15,20),ticks):
                label(d,'Boarding mark' if metres==0 else f'{metres} m',(x,y+17),23,IVORY,'ms',2)
            if info['clock']>=6.48:
                x, y, _=info['comparisons'][index]
                label(d,f'{info["distance"][index]:.1f} m',(x-94,y-21),38,tint,'ms')

    def render(self,f,layer=None,cover=False):
        with Image.open(self.paths[f]) as source:
            back=source.convert('RGB')
        if back.size!=SIZE:
            back=back.resize(SIZE,Image.Resampling.LANCZOS)
        info=self.anchors[str(f)]
        if layer:
            self.composite_skier(back,layer,info)
        d=ImageDraw.Draw(back)
        b=self.shots[bisect_right(self.starts,f)-1]
        step=b['id']
        u=(f-b['frame'])/(b['stop']-b['frame'])
        label(d,'THE MOTION LABS',(98,57),23,IVORY,'ls',2)
        if cover:
            d.rectangle((97,135,186,140),fill=GOLD)
            label(d,'SLOW CHAIRS.',(96,241),91,GOLD,stroke=5)
            label(d,'FAST CABLE.',(96,344),91,IVORY,stroke=5)
            return back
        if f<4*FPS:
            d.rectangle((98,126,151,130),fill=GOLD)
            label(d,'How a ski lift slows down',(96,205),71,stroke=4)
            label(d,'without slowing the cable',(96,278),71,stroke=4)
        if step in ('opening','ending') and (.36<u<.89 if step=='opening' else .22<u<.90):
            leader(d,'BOARDING SPEED',(98,670),info['slow_chair'],GOLD)
            leader(d,'LINE SPEED',(1490,327),info['fast_chair'],BLUE)
        elif step=='support' and .26<u<.77:
            points=[(x,y) for x,y,z in info['load_path'] if z>0]
            if len(points)>1:
                d.line(points,fill=DARK,width=11,joint='curve')
                d.line(points,fill=GOLD,width=4,joint='curve')
                for x,y in (points[0],points[-1]):
                    d.ellipse((x-7,y-7,x+7,y+7),fill=GOLD,outline=DARK,width=2)
            label(d,'LOAD PATH',(98,166),32,GOLD)
        elif step=='release' and 'coil_length' in info:
            if u<.28:
                leader(d,'OPERATING LEVER',(98,181),info['lever'],BLUE)
            elif u<.47:
                leader(d,'SPRING COMPRESSES',(1460,670),info['spring'],GOLD)
            elif u<.60 or info['cable_gap']<.155:
                leader(d,'LOWER JAW OPENS',(98,769),info['jaw'],GOLD)
            elif u<.96:
                leader(d,'CABLE CLEAR OF GRIP',(98,720),info['cable'],BLUE)
                leader(d,'OPEN JAW',(1340,820),info['jaw'],GOLD)
        elif step=='close' and 'coil_length' in info and .12<u<.54:
            if info['coil_length']<.292:
                leader(d,'SPRING EXTENDS',(1320,624),info['spring'],GOLD)
            else:
                leader(d,'GRIP CLOSED',(98,747),info['jaw'],GOLD)
        elif step=='release' and u<.82:
            if u<.39:
                leader(d,'OPERATING LEVER',(98,220),info['lever'],GOLD)
            else:
                leader(d,'LOWER JAW',(98,770),info['jaw'],GOLD)
        elif step=='tires' and .06<u<.57:
            leader(d,'DRIVE PLATE',(98,772),info['plate'],GOLD)
        elif step=='return':
            if u>.25:
                label(d,'MOVING CABLE',(100,163),32,BLUE)
            if u>.47:
                label(d,'CHAIR TRACK',(100,209),32,GOLD)
        elif step=='accelerate':
            label(d,'CHAIR MARK',(99,163),32,GOLD)
            label(d,'CABLE MARK',(99,209),32,BLUE)
        elif 'clock' in info:
            self.comparison(d,info)
        i=bisect_right(self.page_starts,f)-1
        if i>=0:
            a,z,text=self.pages[i]
            next_frame=self.page_starts[i+1] if i+1<len(self.page_starts) else z+4
            if a<=f<min(next_frame,z+4):
                label(d,text,(SIZE[0]//2,1016),44,IVORY,'ms',4)
        return back


def write_audio(plan):
    duration=plan['count']/FPS
    t=np.arange(round(duration*RATE),dtype=np.float32)/RATE
    rng=np.random.default_rng(719)
    air=rng.normal(0,1,t.size).astype(np.float32)
    air=np.convolve(air,np.hanning(161).astype(np.float32)/80,mode='same')
    movement=.67+.20*np.cos(math.tau*.06*t)+.09*np.cos(math.tau*.21*t)
    wind=.096*movement*air
    drive=(np.sin(math.tau*56.7*t)+.25*np.sin(math.tau*119.3*t))*.018
    location=np.full(t.shape,.38,dtype=np.float32)
    lines={b['id']:b for b in plan['beats']}
    for key,gain in (('support',.56),('release',.68),('handoff',.84),('tires',1.),
                     ('accelerate',1.1),('close',.70),('fixed',.11),('detachable',.13)):
        beat=lines[key]
        a,b=(round(beat[c]*RATE/FPS) for c in ('frame','stop'))
        location[a:b]=np.interp(np.arange(b-a),[0,7200,b-a-7201,b-a-1],[.38,gain,gain,.38])
    fx=np.stack((wind+location*drive,np.roll(wind,131)*.87+location*drive*.89),axis=1)
    cues=[]
    effects=(
        ('support','these little rollers','metal',370,.31,-.23),
        ('release','presses the roller','metal',578,.38,.1),
        ('release','lower jaw swings','catch',226,.41,.17),
        ('handoff','something else','metal',327,.18,-.23),
        ('tires','from tire to tire','metal',281,.25,.18),
        ('boarding','seat takes','thud',141,.48,.05),
        ('boarding','both skis leave','crunch',113,.41,.07),
        ('close','spring closes','metal',743,.47,.16),
        ('close','around the cable','catch',323,.46,.17),
        ('close','rollers run out','metal',411,.23,-.16),
    )
    for key,phrase,sound,pitch,gain,pan in effects:
        w=lines[key]['words']
        words=[x['text'].casefold().strip(',.!?') for x in w]
        target=phrase.split()
        at=next(w[i]['frame'] for i in range(len(w)) if words[i:i+len(target)]==target)
        add(fx,at/FPS,cue_sound(sound,pitch,rng)*gain,pan)
        cues.append(dict(shot=key,frame=at,cue=sound,spoken_marker=phrase))
    (WORK/'sound-cues.json').write_text(json.dumps(cues,indent=2),encoding='utf-8')
    write_wav(WORK/'foley.wav',fx,RATE)
    mastered=master(WORK/'foley.wav',WORK/'voice.wav',WORK,duration,control_foley=True)
    trim_audio(mastered,WORK/'delivery-audio.m4a',duration)


def sheet_from_images(images,dest,columns=3):
    tile=(480,270)
    count=len(images)
    sheet=Image.new('RGB',(tile[0]*columns,(tile[1]+26)*math.ceil(count/columns)),DARK)
    d=ImageDraw.Draw(sheet)
    for index,(frame,im) in enumerate(images):
        x,y=tile[0]*(index%columns),(tile[1]+26)*(index//columns)
        d.text((x+12,y+4),f'{frame/FPS:06.2f}s   /   {frame:05}',fill=IVORY,font=FONTS[23])
        sheet.paste(im.resize(tile,Image.Resampling.LANCZOS),(x,y+26))
    sheet.save(dest,quality=92)


def proof(edit):
    groups=json.loads((WORK/'proof-clips.json').read_text(encoding='utf-8'))
    selected=[f for group in groups.values() for f in group]
    make_movie(edit,selected,(960,540),WORK/'motion-proof.mp4')
    important=[]
    for beat in edit.shots:
        start,stop=beat['frame'],beat['stop']-1
        important.extend([round(start+(stop-start)*p) for p in (.12,.55,.87)])
    anchors=edit.cast(important)
    for start in range(0,len(important),12):
        items=important[start:start+12]
        sheet_from_images([(f,edit.render(f,anchors.get(f))) for f in items],
                          WORK/f'{edit.folder.name}-{start//12+1:02}.jpg')


def verify_picture_clock(edit):
    if set(edit.paths)!=set(range(edit.plan['count'])):
        raise RuntimeError('The landscape picture is missing approved timeline frames.')
    beats={b['id']:b for b in edit.shots}
    def frames(name):
        return range(beats[name]['frame'],beats[name]['stop'])

    for i in frames('boarding'):
        pose=edit.anchors[str(i)]['skier']
        across=np.subtract(pose['kneeRight'][:2],pose['kneeLeft'][:2])
        skis=np.subtract(pose['bootRight'][:2],pose['bootLeft'][:2])
        if np.dot(across,skis)<=0:
            raise RuntimeError(f'Boarding leg alignment crossed at frame {i}.')
    start,end=frames('fixed').start,frames('detachable').stop
    samples=[edit.anchors[str(i)] for i in range(start,end)]
    elapsed=np.array([row['clock'] for row in samples])
    distances=np.array([row['distance'] for row in samples])
    projected=np.array([row['comparisons'] for row in samples])
    for i,row in enumerate(projected,start):
        if not np.all((row[:,0]>80)&(row[:,0]<1840)&(row[:,1]>100)&(row[:,1]<955)&(row[:,2]>0)):
            raise RuntimeError(f'A comparison chair was outside its view at frame {i}.')
    initial=distances[elapsed<=1.]
    if (not np.allclose(initial[:,0],initial[:,1]) or np.any(np.diff(distances,axis=0)<0) or
            not np.allclose(distances[0],0.) or not 3<distances[-1,1]/distances[-1,0]<4):
        raise RuntimeError('The matched comparison lost its shared start or expected outcome.')
    return {'elapsed_sec':elapsed[-1],'fixed_distance_m':round(distances[-1,0],2),
            'detachable_distance_m':round(distances[-1,1],2),'boarding_frame_count':len(frames('boarding'))}


def audio_packets(path):
    digest=hashlib.sha256()
    with av.open(str(path)) as container:
        for packet in container.demux(audio=0):
            digest.update(bytes(packet))
    return digest.hexdigest()


def check_grip_motion(edit):
    release,close=([edit.anchors.get(str(i),{}) for i in range(b['frame'],b['stop'])]
                   for b in edit.shots if b['id'] in ('release','close'))
    release=[a for a in release if 'coil_length' in a]
    close=[a for a in close if 'coil_length' in a]
    if not release or not close:
        raise RuntimeError('No revised mechanism frames were rendered.')
    contracted=min(row['coil_length'] for row in release)
    clear=release[-1]
    gap=math.dist(clear['cable'][:2],clear['jaw'][:2])
    if release[0]['coil_length']-contracted<.115 or close[-1]['coil_length']<.300 or gap<95:
        raise RuntimeError('The revised compression, return, or separated cable did not read at delivery size.')
    return {'relaxed_coil_length':release[0]['coil_length'],'compressed_coil_length':contracted,
            'separated_cable_and_jaw_pixels':round(gap,1)}


def repair_proof(edit):
    selected=sorted(map(int,edit.anchors))
    showed=[i for i in (54,55,56,1360,1430,1470,1515,1554,1600,1660,3700,3715,
                         3730,3765,3830,3900) if i in selected]
    sheet_from_images([(f,edit.render(f)) for f in showed[:10]],edit.folder/'mechanism-1.jpg')
    sheet_from_images([(f,edit.render(f)) for f in showed[10:]],edit.folder/'mechanism-2.jpg')
    if edit.folder.name=='repair-proof':
        motion=[i for i in selected if i>=1300]
        make_movie(edit,motion,(960,540),edit.folder/'mechanism-proof.mp4')


def final(edit):
    count=edit.plan['count']
    comparison=verify_picture_clock(edit)
    fixing=edit.folder.name=='repair'
    prior=WORK/f'{SLUG}.mp4'
    destination=WORK/'revision' if fixing else WORK
    destination.mkdir(exist_ok=True)
    grip_motion=check_grip_motion(edit) if fixing else None
    audio=prior if fixing else WORK/'delivery-audio.m4a'
    if not audio.exists():
        write_audio(edit.plan)
    output=destination/f'{SLUG}.mp4'
    pending=destination/'encoding.mp4'
    make_movie(edit,list(range(count)),SIZE,pending,audio)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    loudness,peak=levels(measure(pending))
    if fixing and audio_packets(pending)!=audio_packets(prior):
        raise RuntimeError('The revision changed audio packets from the approved cut.')
    selected={0,count-1}
    selected.update((b['frame']+b['stop'])//2 for b in edit.shots)
    if fixing:
        selected.update((55,1430,1494,1600,1660,3730,3765,3850,4984))
    images=[]
    with av.open(str(pending)) as container:
        for i,frame in enumerate(container.decode(video=0)):
            if abs(float(frame.time)-i/FPS)>.001:
                raise RuntimeError(f'Frame-timing discontinuity at {i}.')
            if i in selected:
                image=frame.to_image()
                if max(hi for _,hi in image.getextrema())<28:
                    raise RuntimeError(f'Blank selected frame {i}.')
                images.append((i,image))
    if i+1!=count:
        raise RuntimeError('Full decoded frame count differs.')
    for index in range(0,len(images),8):
        sheet_from_images(images[index:index+8],destination/f'encoded-review-{index//8+1}.jpg',columns=2)
    cover_at=round(edit.shots[0]['stop']*.23)
    edit.render(cover_at,edit.cast([cover_at]).get(cover_at),cover=True).save(destination/'cover.png')
    cues=json.loads((WORK/'sound-cues.json').read_text(encoding='utf-8'))
    (destination/'shot-plan.json').write_text(json.dumps(
        [{**{k:v for k,v in b.items() if k!='words'},
          'foley':[c for c in cues if c['shot']==b['id']]} for b in edit.shots],indent=2,ensure_ascii=False),encoding='utf-8')
    (destination/'qa.json').write_text(json.dumps({
        'duration_sec':count/FPS,'resolution':SIZE,'fps':FPS,'frames':count,
        'integrated_lufs':loudness,'true_peak_dbtp':peak,'audio_sample_rate':RATE,'audio_channels':2,
        'full_decode':'pass','encoded_voice_sync':sync,
        'matched_comparison':comparison,
        'grip_motion':grip_motion,'audio_bit_identical_to_original':fixing,
        'blender_gpu':json.loads((edit.picture_folders[-1]/'gpu.json').read_text(encoding='utf-8')),
        'cover_frame':cover_at,'canvas_cels':sum('skier' in a for a in edit.anchors.values()),
    },indent=2),encoding='utf-8')
    pending.replace(output)
    print(output,flush=True)


def deliver_repair():
    revised=WORK/'revision'
    qa=json.loads((revised/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode']!='pass' or not qa['audio_bit_identical_to_original'] or not qa['grip_motion']:
        raise RuntimeError('The corrected master is not verified.')
    destination=Path('C:/clipping/The motion lab')
    def digest(path):
        with path.open('rb') as f:
            return hashlib.file_digest(f,'sha256').hexdigest()
    sources=((f'{SLUG}.mp4',destination/f'{SLUG}.mp4'),
             ('cover.png',destination/'thumbnails'/f'{SLUG}.png'))
    if digest(destination/'captions'/f'{SLUG}.srt')!=digest(WORK/'captions.srt'):
        raise RuntimeError('The delivered English captions differ from the approved timing.')
    if any(digest(target) not in (digest(WORK/name),digest(revised/name)) for name,target in sources):
        raise RuntimeError('A current delivery file was changed outside this render.')
    for name,target in sources:
        if digest(target)!=digest(revised/name):
            pending=target.with_name(target.name+'.pending')
            shutil.copy2(revised/name,pending)
            if digest(pending)!=digest(revised/name):
                raise RuntimeError(f'The staged copy of {name} was incomplete.')
            pending.replace(target)
    notes=destination/'YouTube Publishing.md'
    entry='### Ski-lift long-form picture revision'
    if entry not in notes.read_text(encoding='utf-8-sig').splitlines():
        with notes.open('a',encoding='utf-8') as stream:
            stream.write(f'\n\n{entry}\n\n'
                         'Rebuilt the mountain snowlines, animated the separate lever and spring, '
                         'and clarified the cable release and regrip. The revised master uses the '
                         'approved audio and caption timing.\n')
    print(sources[0][1],flush=True)


def deliver():
    target=Path('C:/clipping/The motion lab')
    qa=json.loads((WORK/'qa.json').read_text(encoding='utf-8'))
    plan=json.loads((WORK/'timing.json').read_text(encoding='utf-8'))
    if qa['full_decode']!='pass' or any(abs(b['offset_ms'])>1000/FPS for b in qa['encoded_voice_sync']):
        raise RuntimeError('The landscape master needs QA before delivery.')
    names=[(f'{SLUG}.mp4',target/f'{SLUG}.mp4'),('cover.png',target/'thumbnails'/f'{SLUG}.png'),
           ('captions.srt',target/'captions'/f'{SLUG}.srt')]
    def digest(path):
        with path.open('rb') as source:
            return hashlib.file_digest(source,'sha256').hexdigest()
    for name,destination in names:
        if destination.exists() and digest(destination)!=digest(WORK/name):
            raise RuntimeError(f'Another deliverable already exists at {destination}')
    for name,destination in names:
        if not destination.exists():
            destination.parent.mkdir(parents=True,exist_ok=True)
            staged=destination.with_name(destination.name+'.pending')
            shutil.copy2(WORK/name,staged)
            if digest(staged)!=digest(WORK/name):
                raise RuntimeError(f'Incomplete file copy to {destination}.')
            staged.replace(destination)
    times=[]
    seen=set()
    for beat in plan['beats']:
        name=beat['chapter']
        if name not in seen:
            minutes,seconds=divmod(beat['frame']//FPS,60)
            times.append(f'{minutes}:{seconds:02} {name}')
            seen.add(name)
    metadata=f"""## {TITLE}

See how one ski lift can board slowly while its cable keeps moving uphill at full speed. Follow an orange chair through the station, from the rollers that catch it to the tires that speed it up and the spring that closes its grip. A matched comparison shows what changes when the chair stays attached to the cable.

{chr(10).join(times)}

#SkiLift #Engineering #HowItWorks #3DAnimation #MotionLAB

- [MP4](<{names[0][1].as_posix()}>) · [Cover](<{names[1][1].as_posix()}>) · [English captions](<{names[2][1].as_posix()}>)
- Long-form 16:9, 1920 × 1080, 30 fps, {qa['duration_sec']:.2f} seconds, H.264 and 48 kHz stereo AAC.
- Cover frame {qa['cover_frame']} at {qa['cover_frame']/FPS:.2f}s. Pitch score carried forward from the chairlift concept, 9.75/10.
- Full decode passed. Audio measured {qa['integrated_lufs']:.2f} LUFS and {qa['true_peak_dbtp']:.2f} dBTP.
- Original Motion LAB Blender scenes and Canvas 2D cels. Approved narration voiced with local Kokoro. Original synthesized Foley. The distance comparison is a labeled simulation.

### Research references

- [Detachable grip terminal](https://patents.google.com/patent/CA1205036A/en)
- [Spring, jaw, lever and drive plate](https://patents.google.com/patent/US5226368A/en)
- [Fixed and detachable ropeway operation](https://www.leitner.com/en/company/knowledge)
- [Doppelmayr detachable grip video reference](https://www.youtube.com/watch?v=vlxFBe606yQ)
"""
    (WORK/'publishing.md').write_text(metadata,encoding='utf-8')
    publishing=target/'YouTube Publishing.md'
    if f'## {TITLE}' not in publishing.read_text(encoding='utf-8-sig').splitlines():
        with publishing.open('a',encoding='utf-8') as notes:
            notes.write('\n\n'+metadata)
    print(names[0][1],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target',choices=('audio','proof','proof-retake','frames','split','deliver',
                                         'repair-check','repair-proof','repair','deliver-repair'))
    key=parser.parse_args().target
    if key=='audio':
        write_audio(json.loads((WORK/'timing.json').read_text(encoding='utf-8')))
    elif key=='deliver':
        deliver()
    elif key=='deliver-repair':
        deliver_repair()
    elif key in ('repair-check','repair-proof'):
        repair_proof(Picture(key))
    else:
        (proof if key.startswith('proof') else final)(Picture(key))
