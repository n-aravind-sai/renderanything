"""Record, review, render and deliver the courthouse, drain and Hoover Dam Shorts."""
import argparse
from bisect import bisect_right
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from episodes import FPS, ROOT, SIZE


WORK = ROOT/'renders/previews/motion-lab-courthouse-drain-hoover-dam'
BRIEF = ROOT/'docs/motion-lab-courthouse-drain-hoover-dam-script-approval.md'
DEST = Path('C:/clipping/The motion lab')
ASSETS = ROOT/'assets/the-motion-lab/realism'
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')
SCENES = Path(__file__).with_name('courthouse_drain_dam_scenes.py')
EPISODES = {
    'court': ('why-this-courthouse-sits-on-steel-discs','THIS COURTHOUSE\nSITS ON STEEL DISCS',
              'A curved bearing lets a historic San Francisco courthouse move relative to its foundation.',
              '#EarthquakeEngineering #SanFrancisco #HowItWorks','9.5/10'),
    'drain': ('why-this-drain-has-a-steel-cone','AIR INSIDE\nA STEEL DRAIN',
              'A cone at a Columbus, Georgia, treatment facility uses swirling water to limit discharge.',
              '#Stormwater #FluidMechanics #HowItWorks','8.5/10'),
    'dam': ('why-a-steel-wall-rises-out-of-hoover-dam','THE GATE\nTHAT FLOATS UP',
            'A chamber of water floats a hinged drum gate upward at a Hoover Dam spillway.',
            '#HooverDam #CivilEngineering #HowItWorks','8.25/10'),
}
MARKS = {
    'court': {'jerk':('opening','ground jerks sideways'),'curve':('reveal','curved steel surface'),
              'rise':('reveal','column rises'),'return':('reveal','back toward the low point'),
              'shake':('proof','same shake')},
    'drain': {'air':('opening','hollow center'),'low':('reveal','low water level'),
              'spin':('reveal','starts spinning'),'core':('reveal','air core forms'),
              'compare':('proof','same water level')},
    'dam': {'edge':('opening','rises right out'),'fill':('reveal','fill that chamber'),
            'hinge':('reveal','on a hinge'),'cross':('proof','water crosses'),
            'raised':('proof','lift the gate')},
}


def brief(key):
    sections = re.split(r'(?m)^## \d\. ',BRIEF.read_text(encoding='utf-8'))[1:]
    block = sections[list(EPISODES).index(key)].split('\n## Picture review',1)[0]
    rows = re.findall(r'(?m)^\| (Opening|Setup|Reveal|Proof) \| “(.+)” \| (.+) \|$',block)
    if len(rows)!=4:
        raise ValueError(f'{key} approval brief must include four narration beats.')
    return block.splitlines()[0],tuple((name.lower(),voice,action) for name,voice,action in rows),tuple(
        dict.fromkeys(re.findall(r'\[([^\]]+)\]\((https?://[^)]+)\)',block)))


def record(key):
    from induction_mode_a import record_mode_a

    title,shots,_ = brief(key)
    slug,cover,*_ = EPISODES[key]
    record_mode_a(WORK/key,title,slug,cover,shots,MARKS[key],(.22,.24,.26,1.32))


def signature(work):
    paths = [BRIEF,work/'timing.json',Path(__file__),SCENES,
             Path(__file__).with_name('nov30_scenes.py'),
             Path(__file__).with_name('nov30_revision_scenes.py'),
             *sorted(ASSETS.glob('*.*'))]
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def proof_signature(work):
    source = signature(work)
    if (work/'proof/source.txt').read_text(encoding='ascii')!=source:
        raise RuntimeError('The proof needs to be rebuilt from its current scene inputs.')
    return hashlib.sha256(source.encode('ascii')+(work/'muted-proof.mp4').read_bytes()).hexdigest()


def require_review(work):
    path=work/'picture-review.json'
    if not path.is_file():
        raise RuntimeError('Full rendering is blocked until the moving picture review is recorded.')
    report=json.loads(path.read_text(encoding='utf-8'))
    if report.get('proof_signature')!=proof_signature(work):
        raise RuntimeError('The picture review refers to an older version.')
    for field in ('input_and_contact','effect','visible_motion','setting_and_materials'):
        entry=report.get(field,{})
        if entry.get('status')!='pass' or not entry.get('evidence'):
            raise RuntimeError(f'Full rendering is blocked by {field}.')
    if report.get('preview') != {'size':[288,512],'audio':False,'captions':False}:
        raise RuntimeError('Review the 288 × 512 picture with audio and captions off.')
    return report


def render(key,mode):
    from gpu_guard import gpu_slot, watch_gpu

    work=WORK/key
    if mode=='frames':
        require_review(work)
    out=work/mode
    source=signature(work)
    stamped=out/'source.txt'
    if out.exists() and (not stamped.is_file() or stamped.read_text(encoding='ascii')!=source):
        out.rename(work/f'{mode}-superseded-{time.time_ns()}')
    out.mkdir(parents=True,exist_ok=True)
    stamped.write_text(source,encoding='ascii')
    command=[str(BLENDER),'--background','--factory-startup','--gpu-backend','vulkan',
             '--debug-gpu-backend-no-fallback','--gpu-device','10de/28a1/0','--gpu-device-no-fallback',
             '--python-exit-code','1','--python',str(SCENES),'--',key,mode]
    with gpu_slot() as sample,(out/'blender.log').open('w',encoding='utf-8') as log:
        process=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
        with watch_gpu(process,out,sample):
            code=process.wait()
    if code or not (out/'anchors.json').is_file():
        raise RuntimeError((out/'blender.log').read_text(encoding='utf-8',errors='replace')[-6000:])
    if signature(work)!=source:
        raise RuntimeError('Scene inputs changed during the render.')
    if mode=='proof':
        frames=sorted(out.glob('[0-9][0-9][0-9][0-9].jpg'))
        target=work/'muted-proof.mp4'
        with subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','10',
                               '-i','-','-vf','scale=288:512','-an','-c:v','libx264',
                               '-pix_fmt','yuv420p',str(target)],stdin=subprocess.PIPE) as encoder:
            with encoder.stdin as stream:
                for frame in frames:
                    stream.write(frame.read_bytes())
            if encoder.wait():
                raise RuntimeError('The phone-size proof failed to encode.')
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True)


def make_audio(key,work,plan):
    import numpy as np
    from mechanism_finish import RATE, add, cue_sound, master, trim_audio, write_wav

    n=round(plan['count']/FPS*RATE)
    duration=n/RATE
    clock=np.arange(n)/RATE
    rng=np.random.default_rng(915)
    air=np.convolve(rng.uniform(-1,1,n),np.hanning(51)/25,mode='same')
    room={'court':.063,'drain':.103,'dam':.104}[key]
    bed=room*air+.007*np.sin(2*np.pi*{'court':48,'drain':79,'dam':36}[key]*clock)
    events=plan['events']
    effects={
        'court':[(6,'thud',88,.24),('rise','metal',155,.15),('return','catch',122,.12),('shake','thud',64,.20)],
        'drain':[(4,'glug',148,.14),('spin','rise',98,.13),('core','glug',122,.13),('compare','glug',147,.10)],
        'dam':[(8,'metal',97,.22),('fill','glug',104,.14),('hinge','rise',95,.14),('cross','glug',126,.13)],
    }
    mix=np.stack((bed,np.roll(bed,41)*.95),axis=1)
    for mark,kind,pitch,gain in effects[key]:
        frame=events[mark] if isinstance(mark,str) else mark
        add(mix,frame/FPS,cue_sound(kind,pitch,rng)*gain,.11)
    fade=np.linspace(0,1,round(RATE*.06))[:,None]
    mix[:len(fade)]*=fade
    mix[-len(fade):]*=fade[::-1]
    foley=work/'foley.wav'
    write_wav(foley,mix,RATE)
    target=work/'delivery-audio.m4a'
    trim_audio(master(foley,work/'voice.wav',work,duration,control_foley=True),target,duration)
    return target


def finish(key):
    from PIL import Image, ImageDraw
    from mechanism_finish import (CYAN, GOLD, WHITE, Edit, check_voice_sync, encoded_review,
                                  file_hash, levels, make_movie, measure, report, text, verify)

    work=WORK/key
    picture=require_review(work)
    title,_,refs=brief(key)
    slug,_,description,tags,score=EPISODES[key]

    class Composite(Edit):
        def render(self,frame,layer=None,cover=False):
            with Image.open(self.frames/f'{frame:04}.jpg') as source:
                plate=source.convert('RGB')
            draw=ImageDraw.Draw(plate)
            text(draw,'THE MOTION LABS',(73,147),29,WHITE,'ls')
            if cover:
                for row,line in enumerate(self.plan['cover'].splitlines()):
                    text(draw,line,(73,282+72*row),61,GOLD if row==0 else WHITE,'ls')
                return plate
            for value,x,y in self.anchors[str(frame)]['labels']:
                text(draw,value,(x,y),34,CYAN if y>950 else GOLD)
            index=bisect_right(self.page_starts,frame)-1
            if index>=0:
                start,stop,line=self.pages[index]
                edge=self.page_starts[index+1] if index+1<len(self.pages) else stop+3
                if start<=frame<min(stop+3,edge):
                    text(draw,line,(540,1630),61)
            return plate

    edit=Composite(key,'frames',work=work)
    count=edit.plan['count']
    if set(map(int,edit.anchors))!=set(range(count)):
        raise RuntimeError('The rendered timeline is incomplete.')
    audio=work/'delivery-audio.m4a'
    if not audio.is_file():
        audio=make_audio(key,work,edit.plan)
    pending=work/'encoding.mp4'
    make_movie(edit,list(range(count)),SIZE,pending,audio,software=True)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    lufs,peak=levels(measure(pending))
    report(lufs,peak)
    cover_frame={'court':16,'drain':18,'dam':25}[key]
    edit.render(cover_frame,cover=True).save(work/'cover.png')
    picks=sorted({0,cover_frame,count-1,*edit.beat_starts,*edit.plan['events'].values()})
    encoded_review(pending,picks,work/'encoded-review.jpg',count)
    safety=json.loads((work/'frames/gpu-safety.json').read_text(encoding='utf-8'))
    if safety['trip']:
        raise RuntimeError(safety['trip'])
    qa={'frames':count,'duration_sec':count/FPS,'phone_picture_review':picture,
        'full_decode':'pass','lufs':lufs,'dbtp':peak,'voice_sync':sync,'gpu_guard':safety}
    (work/'qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf-8')
    movie=work/f'{slug}.mp4'
    os.replace(pending,movie)
    items=(('MP4',movie,DEST/f'{slug}.mp4'),('Cover',work/'cover.png',DEST/'thumbnails'/f'{slug}.png'),
           ('English captions',work/'captions.srt',DEST/'captions'/f'{slug}.srt'))
    for _,source,target in items:
        if target.exists() and file_hash(source)!=file_hash(target):
            raise RuntimeError(f'Delivery path already contains a different file: {target}')
    for _,source,target in items:
        if not target.exists():
            staged=target.with_suffix(target.suffix+'.pending')
            shutil.copyfile(source,staged)
            if file_hash(staged)!=file_hash(source):
                raise RuntimeError(f'Incomplete delivery: {target}')
            os.replace(staged,target)
    page=DEST/'YouTube Publishing.md'
    if f'## {title}' not in page.read_text(encoding='utf-8-sig').splitlines():
        links=' · '.join(f'[{label}](<{dest.as_posix()}>)' for label,_,dest in items)
        if key=='dam':
            refs=(*refs,('USGS National Map orthoimagery','https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer'),
                  ('Mapzen elevation tiles','https://registry.opendata.aws/terrain-tiles/'))
        with page.open('a',encoding='utf-8') as out:
            out.write(f'\n\n## {title}\n\n{description}\n\n{tags} #MotionLAB\n\n- {links}'
                      f'\n- {count/FPS:.2f}s. Cover at {cover_frame/FPS:.2f}s. Editorial score {score}.'
                      f'\n- Phone-size picture review and complete decode passed. {lufs:.1f} LUFS, {peak:.1f} dBTP.'
                      '\n- Original Blender animation and Foley. Kokoro narration. '
                      '[CC0 surfaces and lighting](https://polyhaven.com/license).\n'
                      +''.join(f'- [{name}]({url})\n' for name,url in refs))
    print(items[0][2],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('record','stills','proof','frames','audio','finish'))
    parser.add_argument('episodes',choices=EPISODES,nargs='+')
    args=parser.parse_args()
    for key in args.episodes:
        if args.mode=='record':
            record(key)
        elif args.mode=='finish':
            finish(key)
        elif args.mode=='audio':
            work=WORK/key
            print(make_audio(key,work,json.loads((work/'timing.json').read_text(encoding='utf-8'))),flush=True)
        else:
            render(key,args.mode)
            time.sleep(1)
