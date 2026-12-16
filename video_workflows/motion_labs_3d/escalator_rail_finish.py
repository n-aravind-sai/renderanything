"""Finish, verify, and package the escalator and rail-sanding Shorts."""

import argparse
from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from episodes import FPS, SIZE
from escalator_rail import EPISODES, ESCALATOR, RAIL, WORK, closeup_span
from mechanism_finish import (CYAN, DARK, GOLD, RATE, WHITE, Edit, add, check_voice_sync, contact_sheet,
                              cue_sound, encoded_review, file_hash, label, levels, make_movie, master,
                              measure, report, text, trim_audio, verify, write_wav)


class ShortEdit(Edit):
    def __init__(self, key, proof=False, closeup=None, *, work=None, proof_mode='proof-reviewed'):
        super().__init__(key,proof_mode if proof else 'frames-main',work=work or WORK/key)
        self.kind = 'proof' if proof else 'final'
        self.control = self.work / ('proof-control' if proof else 'frames-control')
        self.control_frames = sorted(int(p.stem) for p in self.control.glob('[0-9]*.jpg'))
        self.indices = sorted(map(int,self.anchors))
        self.closeup = self.work / closeup if closeup else None
        self.detail = (json.loads((self.closeup/'anchors.json').read_text(encoding='utf-8'))
                       if self.closeup else {})

    def samples(self):
        desired = {0,49,self.plan['count']-1,*self.plan['events'].values()}
        for beat in self.plan['beats']:
            desired.update((beat['frame'],(beat['frame']+beat['stop'])//2,beat['stop']-1))
        return sorted({self.nearest(self.indices,n) for n in desired})

    @staticmethod
    def nearest(numbers, target):
        at = bisect_right(numbers,target)
        left = numbers[max(0,at-1)]
        right = numbers[min(at,len(numbers)-1)]
        return min((left,right),key=lambda n:abs(n-target))

    @staticmethod
    def plate(folder, frame):
        with Image.open(folder / f'{frame:04}.jpg') as source:
            picture=source.convert('RGB')
        if picture.size != SIZE:
            picture=picture.resize(SIZE,Image.Resampling.LANCZOS)
        return picture

    def stack(self, picture, frame):
        control=self.plate(self.control,self.nearest(self.control_frames,frame))
        out=Image.new('RGB',SIZE)
        crop=(0,576,1080,1536)
        out.paste(control.crop(crop),(0,0))
        out.paste(picture.crop(crop),(0,960))
        return out

    def graphics(self, draw, frame, info):
        events=self.plan['events']
        shot=info['shot']
        points=info['anchors']
        if self.key == ESCALATOR:
            if shot==1 and events['catch']-16<=frame<events['switch']-2:
                label(draw,'COMB PLATE',(294,586),points['comb'],GOLD)
            elif shot==2 and events['switch']-2<=frame<events['brake']-8:
                label(draw,'SAFETY SWITCH',(664,632),points['switch'],CYAN)
            elif shot==2 and events['brake']-8<=frame:
                label(draw,'BRAKE',(799,675),points['brake'],GOLD)
            elif shot==3:
                if info.get('closeup'):
                    text(draw,'REPLAY',(800,455),34,WHITE)
                else:
                    text(draw,'SAME LANDING · REPLAY',(540,558),34,WHITE)
        elif shot==3:
            text(draw,'SIMULATED COMPARISON',(540,181),34,WHITE)
            text(draw,'WITHOUT SAND',(78,318),49,WHITE,'ls')
            draw.rectangle((0,956,1080,964),fill=DARK)
            text(draw,'WITH SAND',(78,1278),49,GOLD,'ls')
        elif shot==2 and events['spray']-3<=frame<events['grains']+19:
            point=points['nozzle']
            label(draw,'SAND NOZZLE',(min(775,max(370,point[0]+150)),704),point,GOLD)
        elif shot==1 and events['film']<=frame<events['hopper']-10:
            label(draw,'WET LEAF FILM',(495,882),points['contact'],GOLD)

    def frame_picture(self, frame, cover):
        detail=self.detail.get(str(frame)) if not cover else None
        picture=self.plate(self.closeup if detail else self.frames,frame)
        row=detail or self.anchors[str(frame)]
        return picture,row

    @lru_cache(maxsize=4)
    def render(self, frame, layer=None, cover=False):
        picture,row=self.frame_picture(frame,cover)
        stacked=self.key==RAIL and row['shot']==3 and self.control_frames
        if stacked:
            picture=self.stack(picture,frame)
        draw=ImageDraw.Draw(picture)
        draw.line((72,132,119,132),fill=CYAN,width=5)
        text(draw,'THE MOTION LABS',(142,143),29,WHITE,'ls')
        if cover or frame<66:
            for i,line in enumerate(self.plan['cover'].splitlines()):
                text(draw,line,(72,255+i*67),61 if cover else 49,GOLD if i==0 else WHITE,'ls')
        if cover:
            return picture
        self.graphics(draw,frame,row)
        at=bisect_right(self.page_starts,frame)-1
        if at>=0:
            start,stop,words=self.pages[at]
            next_start=self.page_starts[at+1] if at<len(self.pages)-1 else stop+3
            if start<=frame<min(next_start,stop+3):
                text(draw,words,(516,1740 if stacked else 1620),61)
        return picture


def soundtrack(edit):
    e=edit.plan['events']
    duration=edit.plan['count']/FPS
    clock=np.arange(round(duration*RATE))/RATE
    rng=np.random.default_rng(29611)
    white=rng.uniform(-1,1,len(clock))
    air=np.convolve(white,np.hanning(41)/20,mode='same')
    if edit.key==ESCALATOR:
        slow=np.clip((e['stop']/FPS-clock)/max(.1,(e['stop']-e['brake'])/FPS),0,1)
        replay=edit.beat_starts[3]
        replay_stop=replay+round((edit.plan['count']-replay)*.66)
        replay_gate=np.clip((replay_stop/FPS-clock)/.4,0,1)*(clock>=replay/FPS)
        move=np.maximum(slow,.5*replay_gate)
        signal=.014*air+move*(.037*air+.014*np.sin(2*np.pi*96*clock))
        cues=[(e['catch'],'thud',160,.16),(e['slide']-10,'catch',183,.07),
              (e['switch'],'metal',605,.17),(e['brake']+4,'catch',195,.17),
              (replay+12,'thud',161,.10),(replay+40,'metal',526,.09)]
    else:
        soft_slip=np.clip((e['grip']/FPS-clock)/1.2,0,1)
        spray=np.clip(np.minimum((clock-e['spray']/FPS)/.12,(e['grip']/FPS+.8-clock)/.48),0,1)
        motor=.015*np.sin(2*np.pi*(72*clock+.09*clock**2))+.008*np.sin(2*np.pi*142*clock)
        vibration=np.sin(2*np.pi*7*clock)**2
        signal=.038*air+motor+soft_slip*(.026*air*vibration)+spray*(.067*white+.042*air)
        replay_spray=next((f for f in edit.indices
                           if f>=edit.beat_starts[3] and edit.anchors[str(f)]['spray']),edit.beat_starts[3]+16)
        cues=[(e['spray'],'rise',202,.075),(e['grains'],'bite',160,.079),
              (e['grip']+9,'landing',86,.080),(replay_spray,'rise',184,.065)]
    stereo=np.stack((signal,np.roll(signal,30)*.93),axis=1)
    for frame,name,pitch,gain in cues:
        add(stereo,frame/FPS,cue_sound(name,pitch,rng)*gain,-.13)
    ramp=np.linspace(0,1,round(RATE*.05))[:,None]
    stereo[:len(ramp)]*=ramp
    stereo[-len(ramp):]*=ramp[::-1]
    fx=edit.work/'foley.wav'
    write_wav(fx,stereo,RATE)
    (edit.work/'foley-cues.json').write_text(json.dumps([
        {'frame':frame,'seconds':round(frame/FPS,4),'cue':name} for frame,name,_,_ in cues
    ],indent=2),encoding='utf-8')
    delivery=edit.work/'delivery-audio.m4a'
    trim_audio(master(fx,edit.work/'voice.wav',edit.work,duration,control_foley=True),delivery,duration)
    return delivery


def validate_motion(edit):
    count=edit.plan['count']
    rows=[edit.anchors[str(f)] for f in range(count)]
    hold=[r for r in rows if r['shot']==2]
    if any(r['camera']!=hold[0]['camera'] for r in hold):
        raise RuntimeError('The mechanism view moved during the continuous proof.')
    if edit.key==ESCALATOR:
        if hold[0]['switch'] or hold[-1]['switch']!=1 or hold[-1]['brake']!=1 or not hold[-1]['stopped']:
            raise RuntimeError('The continuous escalator shot did not include switching and stopping.')
        if rows[-1]['slide']<.030 or rows[-1]['travel']!=hold[-1]['travel'] or not rows[-1]['stopped']:
            raise RuntimeError('The replay missed the escalator’s final stop state.')
        return {'continuous_proof_frames':len(hold),'comb_travel_m':rows[-1]['slide'],'steps_stopped':True}
    start=edit.beat_starts[3]
    with (edit.control/'anchors.json').open(encoding='utf-8') as handle:
        control=json.load(handle)
    same_camera=all(rows[f]['camera']==control[str(f)]['camera'] and rows[f]['elapsed']==control[str(f)]['elapsed']
                    for f in range(start,count))
    if not same_camera or rows[start]['advance']!=control[str(start)]['advance']:
        raise RuntimeError('The two traction runs have different comparison conditions.')
    if not any(r['spray'] for r in hold) or hold[-1]['speed']<=hold[0]['speed'] or hold[-1]['slip']>=hold[0]['slip']:
        raise RuntimeError('The wet-rail proof missed the spray, loss of wheelspin, or acceleration.')
    if rows[-1]['advance']<=control[str(count-1)]['advance'] or rows[-1]['slip']>=control[str(count-1)]['slip']:
        raise RuntimeError('The matched simulations do not distinguish the two results.')
    return {'continuous_proof_frames':len(hold),'sandbox_active':True,'matched_simulation':True,
            'remaining_slip_rad_per_sec':{'with_sand':rows[-1]['slip'],'without_sand':control[str(count-1)]['slip']}}


def finish(edit):
    count=edit.plan['count']
    motion=validate_motion(edit)
    audio=soundtrack(edit)
    pending=edit.work/'encoding.mp4'
    output=edit.work/f'{edit.plan["slug"]}.mp4'
    make_movie(edit,range(count),SIZE,pending,audio,software=True)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    lufs,peak=levels(measure(pending))
    report(lufs,peak)
    encoded_review(pending,edit.samples(),edit.work/'encoded-review.jpg',count)
    cover=42 if edit.key==ESCALATOR else edit.plan['events']['grains']
    edit.render(cover,cover=True).save(edit.work/'cover.png')
    gpu=json.loads((edit.frames/'gpu.json').read_text(encoding='utf-8'))
    qa={'frames':count,'seconds':count/FPS,'cover_frame':cover,'lufs':lufs,'dbtp':peak,'full_decode':'pass',
        'narration_sync':sync,'motion':motion,'gpu':gpu}
    (edit.work/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    pending.replace(output)


def preview(edit):
    contact_sheet(edit,edit.samples(),edit.work/'contact-sheet.jpg')
    frames=[edit.nearest(edit.indices,i) for i in range(edit.plan['count'])]
    make_movie(edit,frames,(360,640),edit.work/'proof-muted.mp4',software=True)
    make_movie(edit,frames,(360,640),edit.work/'proof-with-audio.mp4',soundtrack(edit),software=True)


def review_closeup(edit):
    frames=closeup_span(edit.key,edit.plan)
    first,last=frames[0],frames[-1]
    contact_sheet(edit,[first-1,first,first+len(frames)//3,last,last+1],edit.work/'closeup-review.jpg')
    make_movie(edit,range(first-12,last+13),(360,640),edit.work/'closeup-muted.mp4',software=True)


def audio_stream_hash(path):
    return subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0',
                                    '-c:a','copy','-f','hash','-hash','SHA256','-'],text=True).strip()


def finish_closeup(edit):
    run=closeup_span(edit.key,edit.plan)
    rows=[edit.detail[str(f)] for f in run]
    if not all(row['closeup'] for row in rows):
        raise RuntimeError('The retake missed a close-up frame.')
    if edit.key==ESCALATOR:
        start,end=rows[0],rows[-1]
        if end['slide']-start['slide']<.030 or any(r['anchors']['fixed']!=start['anchors']['fixed'] for r in rows):
            raise RuntimeError('The detail shot must show comb travel past a stationary mark.')
    else:
        fixed=[row for frame,row in zip(run,rows,strict=True) if frame<edit.beat_starts[1]]
        start,end=fixed[0],fixed[-1]
        if (end['spin']-start['spin']<6.28 or end['advance']-start['advance']>.16 or
                any(r['anchors']['track_mark']!=start['anchors']['track_mark'] for r in fixed)):
            raise RuntimeError('The detail shot must show the spinning wheel against a fixed reference.')

    count=edit.plan['count']
    slug=edit.plan['slug']
    approved=edit.work/f'{slug}.mp4'
    pending=edit.work/'encoding-closeup.mp4'
    output=edit.work/f'{slug}-close-up.mp4'
    make_movie(edit,range(count),SIZE,pending,approved,software=True)
    verify(pending,SIZE,FPS,count)
    soundtrack_hash=audio_stream_hash(approved)
    if audio_stream_hash(pending)!=soundtrack_hash:
        raise RuntimeError('The new picture did not preserve the approved AAC track.')
    sync=check_voice_sync(pending,edit)
    samples=(run[0]-1,run[0],run[len(run)//3],run[len(run)*2//3],run[-1],run[-1]+1)
    encoded_review(pending,samples,edit.work/'encoded-closeup-review.jpg',count)
    qa={'first_closeup_frame':run[0],'last_closeup_frame':run[-1],'count':count,'full_decode':'pass',
        'original_audio':soundtrack_hash,'narration_sync':sync}
    (edit.work/'qa-closeup.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    pending.replace(output)


def deliver_closeup(key,destination):
    ep=EPISODES[key]
    work=WORK/key
    qa=json.loads((work/'qa-closeup.json').read_text(encoding='utf-8'))
    source=work/f'{ep["slug"]}-close-up.mp4'
    target=destination/source.name
    if not target.exists():
        pending=target.with_name(target.name+'.pending')
        shutil.copyfile(source,pending)
        pending.replace(target)
    if file_hash(source)!=file_hash(target):
        raise RuntimeError(f'The close-up delivery copy did not verify: {target}')

    page=destination/'YouTube Publishing.md'
    before=page.read_bytes()
    newline=b'\r\n' if b'\r\n' in before else b'\n'
    title=f'## {ep["title"]}'.encode('utf-8')
    start=before.index(title+newline)
    line=(f'- [MP4 with close-up](<{target.as_posix()}>) · Picture revision at '
          f'{qa["first_closeup_frame"]/FPS:.2f}–{(qa["last_closeup_frame"]+1)/FPS:.2f}s. '
          'Original AAC and caption timing. Full decode passed.').encode('utf-8')
    if line not in before:
        body=before.index(b'- [MP4]',start)
        pending=page.with_name(page.name+'.pending')
        pending.write_bytes(before[:body]+line+newline+before[body:])
        pending.replace(page)


def deliver(key, destination, *, episode=None, workspace=None):
    ep=episode or EPISODES[key]
    work=workspace or WORK/key
    qa=json.loads((work/'qa.json').read_text(encoding='utf-8'))
    slug=ep['slug']
    movie=destination/f'{slug}.mp4'
    cover=destination/'thumbnails'/f'{slug}.png'
    captions=destination/'captions'/f'{slug}.srt'
    items=[('MP4',work/movie.name,movie),('Cover',work/'cover.png',cover),('English captions',work/'captions.srt',captions)]
    for _,source,target in items:
        if target.exists() and file_hash(source)!=file_hash(target):
            raise FileExistsError(f'Delivery destination already contains a different file: {target}')
    for _,source,target in items:
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            temporary=target.with_name(target.name+'.pending')
            shutil.copyfile(source,temporary)
            temporary.replace(target)
        if file_hash(source)!=file_hash(target):
            raise RuntimeError(f'Delivery copy did not verify: {target}')
    page=destination/'YouTube Publishing.md'
    source=page.read_bytes()
    title=f'## {ep["title"]}'
    if title.encode('utf-8') in source.splitlines():
        return
    links=' · '.join(f'[{label_}](<{path.as_posix()}>)' for label_,_,path in items)
    refs='\n'.join(f'- [{name}]({link})' for name,link in ep['refs'])
    section=(f'\n\n{title}\n\n{ep["description"]}\n\n{ep["tags"]} #MotionLAB\n\n'
             f'- {links}\n- Mode B, 9:16, {qa["seconds"]:.2f}s. Cover frame {qa["cover_frame"]} at '
             f'{qa["cover_frame"]/FPS:.2f}s. Editorial score {ep["editorial_score"]}.\n'
             '- Original Motion LAB Blender picture, caption layout, and Foley. Natural-speed Kokoro narration.\n'
             f'- RTX 4050 Vulkan picture. Full decode passed. Audio measured {qa["lufs"]:.2f} LUFS and '
             f'{qa["dbtp"]:.2f} dBTP.\n{refs}\n')
    newline='\r\n' if b'\r\n' in source else '\n'
    pending=page.with_name(page.name+'.pending')
    pending.write_bytes(source.rstrip(b'\r\n')+section.replace('\n',newline).encode('utf-8'))
    pending.replace(page)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=EPISODES)
    parser.add_argument('stage',choices=('preview','finish','deliver','review-closeup','finish-closeup','deliver-closeup'))
    parser.add_argument('--destination',type=Path,default=Path('C:/clipping/The motion lab'))
    args=parser.parse_args()
    if args.stage=='preview':
        preview(ShortEdit(args.episode,proof=True))
    elif args.stage=='finish':
        finish(ShortEdit(args.episode))
    elif args.stage=='review-closeup':
        review_closeup(ShortEdit(args.episode,closeup='proof-closeup'))
    elif args.stage=='finish-closeup':
        finish_closeup(ShortEdit(args.episode,closeup='frames-closeup'))
    elif args.stage=='deliver-closeup':
        deliver_closeup(args.episode,args.destination)
    else:
        deliver(args.episode,args.destination)
