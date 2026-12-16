"""Mix, check and deliver the November 29 Motion LAB Shorts."""
import argparse
from bisect import bisect_right
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw

from mechanism_batch import FPS, SIZE, WORK
from mechanism_finish import (CYAN, DARK, GOLD, RATE, WHITE, Edit, add, check_voice_sync,
                              contact_sheet, cue_sound, encoded_review, file_hash, label, levels, make_movie,
                              master, measure, report, text, trim_audio, verify, write_wav)
from nov29_shorts import BOLT, CART, EPISODES, PILOT, PILOT_FULL


def arc_gauge(draw,value,caption,at):
    x,y=at
    r=66
    for i in range(9):
        a=math.radians(212-30*i)
        color=GOLD if i==4 else WHITE
        coords=((x+(r-11)*math.cos(a),y-(r-11)*math.sin(a)),
                (x+r*math.cos(a),y-r*math.sin(a)))
        draw.line(coords,fill=DARK,width=7)
        draw.line(coords,fill=color,width=3)
    angle=math.radians(92-138*max(0,min(.70,value-1)))
    end=(x+49*math.cos(angle),y-49*math.sin(angle))
    draw.line((x,y,*end),fill=DARK,width=11)
    draw.line((x,y,*end),fill=CYAN,width=5)
    draw.ellipse((x-7,y-7,x+7,y+7),fill=CYAN,outline=DARK,width=2)
    text(draw,caption,(x,y+64),29,CYAN)


class NovemberEdit(Edit):
    def graphics(self,draw,beat,u,info):
        if self.key==CART and beat==2:
            if info['jam']>.92:
                text(draw,'PIN CATCHES THE RING',(540,604),34,GOLD)
            elif u>.10:
                text(draw,'BOUNDARY SIGNAL',(540,590),34,CYAN)
        elif self.key==BOLT:
            if beat in (1,3):
                text(draw,'PLAIN WASHER',(275,650),29,WHITE)
                text(draw,'RAMPED WASHERS',(803,650),29,CYAN)
            elif beat==2 and info['ramps']>.82:
                arc_gauge(draw,info['force'],'CLAMP FORCE',(237,560))
        elif self.key==PILOT and info['reveal']:
            text(draw,'PILOT GAS FLOW' if info['flow']>.02 else 'GAS FLOW STOPPED',
                 (540,1437),34,CYAN if info['flow']>.02 else GOLD)
        elif self.key==PILOT_FULL:
            self.pilot_graphics(draw,beat,info)

    def pilot_graphics(self,draw,beat,info):
        points=info['points']
        frame=info['frame']
        events=self.plan['events']
        if info['call']:
            label(draw,'CALL FOR HEAT',(789,1117),points['control'],GOLD)
        if beat==1 and events['probe']-25<=frame<=events['probe']+16:
            label(draw,'THERMOCOUPLE',(680,713),points['probe'],GOLD)
        if beat==1 and info['reveal'] and frame>=events['open']-13:
            text(draw,'SAFETY VALVE HELD OPEN',(540,499),34,CYAN)
        if beat!=2:
            return
        if events['extinguish']+18<=frame<events['release']+3:
            text(draw,'COOLING TIME COMPRESSED',(540,478),34,WHITE)
        elif events['release']+3<=frame<events['seat']+10:
            label(draw,'SPRING',(251,597),points['spring'],CYAN)
            label(draw,'VALVE SEAT',(750,597),points['seat'],GOLD)
        if frame>=events['stop']-7:
            text(draw,'NO GAS TO EITHER BURNER',(540,1455),34,GOLD)
            for name,xy in (('PILOT',points['pilot_line']),('MAIN BURNER',points['burner_line'])):
                px,py,_=xy
                ox=-88 if name=='PILOT' else 120
                at=(px+ox,py-24)
                draw.line((px,py,px+ox*.57,py),fill=GOLD,width=4)
                text(draw,name,at,29,GOLD,'rs' if ox<0 else 'ls')

    @lru_cache(maxsize=2)
    def render(self,frame,layer=None,cover=False):
        with Image.open(self.frames/f'{frame:04}.jpg') as plate:
            picture=plate.convert('RGB')
        if picture.size!=SIZE:
            picture=picture.resize(SIZE,Image.Resampling.LANCZOS)
        draw=ImageDraw.Draw(picture)
        draw.line((73,132,123,132),fill=CYAN,width=5)
        text(draw,'THE MOTION LABS',(147,145),29,WHITE,'ls')
        if cover or frame<64:
            for i,line in enumerate(self.plan['cover'].splitlines()):
                text(draw,line,(73,255+i*67),61 if cover else 49,GOLD if i==0 else WHITE,'ls')
        if cover:
            return picture
        beat=bisect_right(self.beat_starts,frame)-1
        row=self.plan['beats'][beat]
        u=(frame-row['frame'])/(row['stop']-row['frame'])
        self.graphics(draw,beat,u,self.anchors[str(frame)])
        at=bisect_right(self.page_starts,frame)-1
        if at>=0:
            start,stop,words=self.pages[at]
            next_=self.page_starts[at+1] if at<len(self.pages)-1 else stop+3
            if start<=frame<min(next_,stop+3):
                text(draw,words,(540,1635),61)
        return picture

    def samples(self):
        available=sorted(map(int,self.anchors))
        want={0,self.plan['count']-1,*self.plan['events'].values()}
        for row in self.plan['beats']:
            a,b=row['frame'],row['stop']-1
            want.update((a,b,round((a+b)/2)))
        return sorted({min(available,key=lambda f:abs(f-t)) for t in want})


def soundtrack(edit):
    duration=edit.plan['count']/FPS
    clock=np.arange(round(duration*RATE))/RATE
    rng=np.random.default_rng(291126)
    air=np.convolve(rng.uniform(-1,1,len(clock)),np.hanning(61)/30,mode='same')
    e=edit.plan['events']
    if edit.key==CART:
        bed=.14*air
        cues=[(e['turn']+1,'crunch',185,.19),(e['stop']+4,'catch',195,.25),
              (e['reach']-2,'thud',119,.16),(e['lock']-4,'metal',408,.19),(e['lift'],'crunch',189,.17)]
    elif edit.key==BOLT:
        bed=.035*air
        for a,b in ((0,e['tighten']-23),(e['tighten']+39,edit.beat_starts[2]),(edit.beat_starts[3],edit.plan['count'])):
            t=np.maximum(0,np.minimum(clock-a/FPS,b/FPS-clock))
            bed+=np.minimum(1,t*10)*(.014*np.sin(2*np.pi*114*clock)+.031*air)
        cues=[(e['tighten']+19,'catch',310,.20),(e['returns']+20,'crunch',154,.17),
              (e['rise']+4,'metal',330,.13),(e['stretch']+16,'bite',131,.12)]
    elif edit.key==PILOT:
        bed=.037*air
        cues=[(e['pilot']+3,'rise',83,.10),(e['release']-1,'catch',241,.13),(e['seat']+9,'metal',345,.20)]
    else:
        bed=.037*air
        since=np.maximum(0,clock-(e['ignite']-5)/FPS)
        until=np.maximum(0,(e['satisfied']+9)/FPS-clock)
        breath=np.minimum(1,np.minimum(since,until)*4)
        bed+=breath*(.075*air+.006*np.sin(2*np.pi*94*clock))
        cues=[(3,'catch',241,.075),(e['ignite']-3,'rise',83,.145),
              (e['satisfied']+6,'catch',206,.10),(e['extinguish']+8,'rise',116,.06),
              (e['seat']+7,'metal',345,.16),(e['recheck'],'catch',241,.075)]
    mix=np.stack((bed,np.roll(bed,48)*.94),axis=1)
    for f,name,pitch,gain in cues:
        add(mix,f/FPS,cue_sound(name,pitch,rng)*gain,.11)
    fade=np.linspace(0,1,round(RATE*.05))[:,None]
    mix[:len(fade)]*=fade
    mix[-len(fade):]*=fade[::-1]
    foley=edit.work/'foley.wav'
    write_wav(foley,mix,RATE)
    dest=edit.work/'delivery-audio.m4a'
    trim_audio(master(foley,edit.work/'voice.wav',edit.work,duration,control_foley=True),dest,duration)
    return dest


def proof(edit,motion):
    contact_sheet(edit,edit.samples(),edit.frames/'contact-sheet.jpg')
    if motion:
        available=sorted(map(int,edit.anchors))
        stepped=[min(available,key=lambda offered:abs(n-offered)) for n in range(0,edit.plan['count'],4)]
        timeline=[f for f in stepped for _ in range(4)][:edit.plan['count']]
        make_movie(edit,timeline,(432,768),edit.frames/'muted-review.mp4',software=True)


def check_scene(edit):
    count=edit.plan['count']
    if set(map(int,edit.anchors))!=set(range(count)):
        raise RuntimeError('The numbered Blender sequence is incomplete.')
    rows=[edit.anchors[str(f)] for f in range(count)]
    if edit.key==CART:
        section=[r for r in rows if r['shot']==2]
        if section[0]['jam']>.03 or section[-1]['jam']<.99 or abs(section[-1]['wheel_angle'])>.01:
            raise RuntimeError('The pin did not engage the rolling wheel.')
        if max(r['turn'] for r in rows if r['shot']==1)<.99:
            raise RuntimeError('The exterior cart pivot is missing.')
    elif edit.key==BOLT:
        section=[r for r in rows if r['shot']==2]
        if section[-1]['stretch']<=1.02 or section[-1]['force']<=1.2:
            raise RuntimeError('The wedge proof does not raise preload.')
        if rows[-1]['loose']<.8:
            raise RuntimeError('The matched playback lost the plain joint failure.')
    elif edit.key==PILOT:
        section=[r for r in rows if r['shot']==2]
        if section[0]['closing']>.05 or section[-1]['closing']<.99 or section[-1]['flow']>.01:
            raise RuntimeError('The valve sequence did not show complete shutoff.')
        if max(r['flame'] for r in rows if r['shot']==1)<.97:
            raise RuntimeError('The hot pilot state is missing.')
    else:
        e=edit.plan['events']
        section=[r for r in rows if r['shot']==2]
        before=rows[e['ignite']+22]
        after=rows[e['recheck']]
        dark_hot=rows[e['extinguish']+18]
        if (before['camera']!=after['camera'] or not (before['call'] and after['call'])
                or before['burner']<.99 or any(r['burner']>.01 or r['flow']>.02 for r in rows[e['recheck']:])):
            raise RuntimeError('The calls for heat do not show matched framing and opposite burner results.')
        if (dark_hot['flame']>.01 or dark_hot['cooling']>.08 or dark_hot['flow']<.99
                or dark_hot['closing']>.01):
            raise RuntimeError('The pilot outage does not show a hot probe and an open safety valve.')
        if (len({tuple(r['camera']) for r in section})!=1 or not all(r['reveal'] for r in section)
                or section[0]['seal_gap']<.09 or abs(section[-1]['seal_gap'])>.0001
                or section[-1]['spring_length']-section[0]['spring_length']<.09
                or section[-1]['pilot_flow']>.01 or section[-1]['main_flow']>.01):
            raise RuntimeError('The continuous cutaway is missing spring travel, seat contact, or gas shutoff.')
    return {'proof_frames':len(section)}


def finish(edit):
    count=edit.plan['count']
    scene_check=check_scene(edit)
    pending=edit.work/'encoding.mp4'
    make_movie(edit,list(range(count)),SIZE,pending,soundtrack(edit),software=True)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    integrated,peak=levels(measure(pending))
    report(integrated,peak)
    encoded_review(pending,edit.samples(),edit.work/'encoded-review.jpg',count)
    cover={CART:30,BOLT:54,PILOT:12,PILOT_FULL:51}[edit.key]
    edit.render(cover,cover=True).save(edit.work/'cover.png')
    gpu=json.loads((edit.work/'frames-cli/gpu-safety.json').read_text(encoding='utf-8'))
    qa={'full_decode':'pass','mode':EPISODES[edit.key]['mode'],'frames':count,
        'duration_sec':count/FPS,'cover_sec':cover/FPS,'lufs':integrated,'dbtp':peak,
        'voice_sync':sync,'picture':scene_check,'gpu_guard':gpu}
    (edit.work/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    pending.replace(edit.work/f'{edit.plan["slug"]}.mp4')


def publication(ep,qa,items,version):
    links=' · '.join(f'[{label}](<{target.as_posix()}>)' for label,_,target in items)
    refs='\n'.join(f'- [{name}]({url})' for name,url in ep['refs'])
    return (f'## {ep["title"]}\n\n{ep["description"]}\n\n{ep["tags"]} #MotionLAB\n\n'
            f'- {links}\n- Mode {ep["mode"]}, {qa["duration_sec"]:.2f}s. Cover frame at {qa["cover_sec"]:.2f}s.\n'
            f'- {version} Original Blender picture and Foley. Natural-speed Kokoro narration. '
            f'Score {ep["editorial_score"]}.\n'
            f'- Audio measured {qa["lufs"]:.1f} LUFS and {qa["dbtp"]:.1f} dBTP. Full decode passed.\n{refs}\n')


def replace_master(items,page,ep,qa,version):
    before=page.read_bytes()
    title=re.escape(f'## {ep["title"]}'.encode('utf-8'))
    section=rb'^'+title+rb'\r?\n.*?(?=^## |\Z)'
    revision=publication(ep,qa,items,version).encode('utf-8')+b'\n'
    after,count=re.subn(section,lambda _:revision,before,flags=re.M|re.S)
    if count!=1:
        raise RuntimeError(f'Expected one entry for {ep["title"]} in the publishing notes.')
    with TemporaryDirectory(prefix='.master-revision-',dir=page.parent) as temp:
        work=Path(temp)
        notes=work/'publishing.md'
        notes.write_bytes(after)
        ready=[]
        for i,(_,source,target) in enumerate((*items,('Publishing notes',notes,page))):
            pending,backup=work/f'pending-{i}',work/f'backup-{i}'
            shutil.copyfile(source,pending)
            shutil.copyfile(target,backup)
            digest=file_hash(pending)
            if digest!=file_hash(source):
                raise RuntimeError(f'Incomplete staged copy of {source.name}.')
            ready.append((pending,backup,target,digest))
        if page.read_bytes()!=before or any(file_hash(backup)!=file_hash(target)
                                             for _,backup,target,_ in ready):
            raise RuntimeError('A channel file changed while the replacement was prepared.')
        committed=[]
        try:
            for pending,backup,target,digest in ready:
                pending.replace(target)
                committed.append((backup,target))
                if file_hash(target)!=digest:
                    raise RuntimeError(f'Replacement verification failed at {target}.')
        except (OSError,RuntimeError):
            for backup,target in reversed(committed):
                backup.replace(target)
            raise


def deliver(key):
    ep,work=EPISODES[key],WORK/key
    qa=json.loads((work/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode']!='pass' or qa['gpu_guard']['trip']:
        raise RuntimeError('The export must pass verification before delivery.')
    slug=ep['slug']
    root=Path('C:/clipping/The motion lab')
    items=(('MP4',work/f'{slug}.mp4',root/f'{slug}.mp4'),
           ('Cover',work/'cover.png',root/'thumbnails'/f'{slug}.png'),
           ('English captions',work/'captions.srt',root/'captions'/f'{slug}.srt'))
    page=root/'YouTube Publishing.md'
    if key==PILOT_FULL:
        replace_master(items,page,ep,qa,'Full-cycle revision with matched thermostat calls.')
        print(items[0][2],flush=True)
        return
    for _,source,target in items:
        if not source.is_file() or target.exists() and file_hash(source)!=file_hash(target):
            raise RuntimeError(f'Delivery conflict at {target}.')
    for _,source,target in items:
        if not target.exists():
            pending=target.with_suffix(target.suffix+'.pending')
            shutil.copyfile(source,pending)
            if file_hash(source)!=file_hash(pending):
                raise RuntimeError(f'Incomplete copy of {source.name}.')
            pending.replace(target)
    header=f'## {ep["title"]}'
    if header not in page.read_text(encoding='utf-8-sig').splitlines():
        with page.open('a',encoding='utf-8') as out:
            out.write('\n\n'+publication(ep,qa,items,'First master.'))
    print(items[0][2],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=EPISODES)
    parser.add_argument('stage',choices=('proof-entry','proof-retake','proof-contact','proof-transfer','frames','deliver'))
    args=parser.parse_args()
    if args.stage=='deliver':
        deliver(args.episode)
    else:
        edit=NovemberEdit(args.episode,args.stage)
        if args.stage=='frames':
            finish(edit)
        else:
            proof(edit,args.stage=='proof-contact')
