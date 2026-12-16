"""Composite the two Mode B Shorts, verify their physical proof, and deliver."""
import argparse
import json
from pathlib import Path
import shutil

import numpy as np

from landing_plow import EPISODES, JET, PLOW
from mechanism_batch import FPS, SIZE, WORK
from mechanism_render import REALISM_DIRECTORY, REALISM_RANGES
from mechanism_finish import (CYAN, GOLD, RATE, WHITE, add, cue_sound, encoded_review,
                              file_hash, label, levels, make_movie, master, measure,
                              report, text, trim_audio, verify, check_voice_sync, write_wav)
from nov29_finish import NovemberEdit, proof, publication, replace_master


class LandingPlowEdit(NovemberEdit):
    def graphics(self, draw, beat, _, state):
        frame, points, e = state['frame'], state['points'], self.plan['events']
        if self.key==JET:
            if beat==0 and e['opens']-10<=frame<=e['opens']+31:
                label(draw,'ENGINE SLEEVE',(740,720),points['engine'],GOLD)
            if beat==1 and frame<e['fan']+23:
                text(draw,'RUNWAY REPLAY',(540,499),34,WHITE)
            if beat==1 and frame>=e['bypass']-12:
                text(draw,'FAN AIR FLOWS BACK',(540,1405),34,CYAN)
            if beat==2:
                if e['deploy']<=frame<e['vanes']-10:
                    label(draw,'SLIDING SLEEVE',(793,673),points['sleeve'],GOLD)
                elif e['vanes']-10<=frame<=e['doors']+12:
                    label(draw,'ANGLED VANES',(376,666),points['vanes'],CYAN)
                    label(draw,'BLOCKER DOOR',(821,692),points['doors'],GOLD)
                elif e['core']-7<=frame<=e['forward']-24:
                    text(draw,'CORE EXHAUST STILL FLOWS BACK',(540,1405),34,GOLD)
                elif frame>=e['forward']-23:
                    text(draw,'FAN AIR TURNS TOWARD THE NOSE',(540,1405),34,CYAN)
        else:
            if beat==0 and 31<=frame<=e['watch']-9:
                label(draw,'RAISED COVER',(824,921),points['cover'],GOLD)
            if beat==1:
                if frame<=e['hinge']+46:
                    text(draw,'AT THE CUTTING EDGE',(540,499),34,WHITE)
                elif frame<e['springs']-2:
                    label(draw,'HINGE PIN',(402,752),points['hinge'],GOLD)
                else:
                    label(draw,'COMPRESSION SPRING',(339,745),points['spring'],CYAN)
            if beat==2 and e['squeezes']-37<=frame<=e['squeezes']+34:
                label(draw,'SPRING COMPRESSES',(380,744),points['spring'],CYAN)
            if beat==3 and e['restored']-8<=frame<=e['restored']+17:
                text(draw,'EDGE BACK ON THE ROAD',(540,1403),34,GOLD)


def audio_track(edit):
    duration=edit.plan['count']/FPS
    stamp=np.arange(round(duration*RATE))/RATE
    rng=np.random.default_rng(20261129)
    noise=np.convolve(rng.uniform(-1,1,len(stamp)),np.hanning(49)/24,mode='same')
    beat=edit.beat_starts
    e=edit.plan['events']
    if edit.key==JET:
        jet=np.clip((stamp-e['touch']/FPS)/.85,0,1)*np.clip((duration-stamp)/3.9,0,1)
        reverse=np.clip((stamp-e['deploy']/FPS)/2.6,0,1)*np.clip((duration-stamp)/2.5,0,1)
        bed=(.038+.031*jet+.042*reverse)*noise + .007*jet*np.sin(2*np.pi*102*stamp)
        cues=[(e['touch']-2,'thud',85,.19),(e['opens']-8,'rise',130,.14),
              (e['doors']+12,'catch',216,.11),(e['forward']-30,'rise',104,.17)]
    else:
        skim=.006*np.sin(2*np.pi*53*stamp)+.010*np.sin(2*np.pi*92*stamp)
        bed=.105*noise + skim
        cues=[(e['watch']-14,'metal',197,.13),(e['hits']-1,'catch',157,.17),
              (e['squeezes']-27,'crunch',164,.13),(e['restored']+6,'metal',204,.125),
              (e['scrape']-2,'crunch',115,.17)]
    mix=np.column_stack((bed,np.roll(bed,37)*.96))
    for frame,name,tone,gain in cues:
        add(mix,frame/FPS,cue_sound(name,tone,rng)*gain,.12)
    cross=np.linspace(0,1,round(RATE*.06))[:,None]
    mix[:len(cross)]*=cross
    mix[-len(cross):]*=cross[::-1]
    effects=edit.work/'foley.wav'
    write_wav(effects,mix,RATE)
    output=edit.work/'delivery-audio.m4a'
    trim_audio(master(effects,edit.work/'voice.wav',edit.work,duration,control_foley=True),output,duration)
    return output


def point_visible(point, margin=25):
    return margin<point[0]<SIZE[0]-margin and margin<point[1]<SIZE[1]-margin and point[2]>0


def check_picture(edit):
    n=edit.plan['count']
    if len(edit.anchors)!=n or set(map(int,edit.anchors))!=set(range(n)):
        raise RuntimeError('An output frame or its verification record is missing.')
    frames=[edit.anchors[str(f)] for f in range(n)]
    e=edit.plan['events']
    if edit.key==JET:
        normal=frames[e['bypass']]
        reversed_=frames[e['forward']]
        section=frames[e['deploy']-3:e['forward']+1]
        keypoints=('sleeve','doors','vanes','forward','core')
        if any(not row['section'] or row['close']<.999 or
               not all(point_visible(row['points'][k]) for k in keypoints) for row in section):
            raise RuntimeError('A moving reverser part or airflow path is obscured in the section.')
        if (normal['aft_flow']<.97 or normal['reverse_flow']>.02
                or reversed_['reverse_flow']<.97 or reversed_['aft_flow']>.02
                or any(row['core_flow']!=1 for row in section)
                or reversed_['sleeve_travel']<.56 or reversed_['door_angle']<1.20
                or any(b['fan_angle']<=a['fan_angle'] for a,b in zip(section,section[1:]))):
            raise RuntimeError('The cutaway failed to show the linked sleeve, door, and airflow change.')
        wide=(frames[0],frames[e['touch']],frames[-1])
        if (any(not all(point_visible(p) for p in row['airframe'].values()) for row in wide)
                or frames[e['touch']]['altitude']>.001
                or frames[-1]['travel']>=frames[0]['travel']
                or frames[-1]['speed']>=.50*frames[e['touch']]['speed']):
            raise RuntimeError('The full airframe did not land and slow in view.')
        return {'proof_frames':len(section),'sleeve_m':reversed_['sleeve_travel'],
                'fan_flow':'aft to forward','core_flow':'aft'}

    hit, clear, rest=e['hits']-1,e['clear']-3,e['restored']+6
    section=frames[hit:rest+1]
    compressed=frames[e['squeezes']+10]
    critical=('cover','hinge','edge','spring')
    if any(row['camera']!=section[0]['camera'] or row['zoom']<.999 or
           not all(point_visible(row['points'][k]) for k in critical) for row in section):
        raise RuntimeError('The cover, hinge, spring, and edge must stay in the same view.')
    if (abs(section[0]['edge_x']+.36)>.001 or frames[clear]['edge_z']<.125
            or section[0]['spring_length']-compressed['spring_length']<.075
            or abs(section[-1]['spring_length']-section[0]['spring_length'])>.001
            or abs(section[-1]['edge_z']-section[0]['edge_z'])>.001
            or any(row['upper_blade_angle']!=0 for row in section)):
        raise RuntimeError('The cutting edge must clear the cover and return after spring compression.')
    if (min(b['travel']-a['travel'] for a,b in zip(section,section[1:]))<-.001
            or any(not all(point_visible(p) for p in row['vehicle'].values())
                   for row in (frames[0],frames[e['watch']],frames[-1]))):
        raise RuntimeError('The truck travel or wide comparison is wrong.')
    return {'proof_frames':len(section),'spring_initial_m':section[0]['spring_length'],
            'spring_tripped_m':compressed['spring_length'],'cutting_edge_return':'pass'}


def finish(edit):
    checks=check_picture(edit)
    count=edit.plan['count']
    pending=edit.work/'encoding.mp4'
    audio=edit.work/'delivery-audio.m4a' if edit.frames.name=='frames-realism' else audio_track(edit)
    make_movie(edit,list(range(count)),SIZE,pending,audio,software=True)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    integrated,peak=levels(measure(pending))
    report(integrated,peak)
    encoded_review(pending,edit.samples(),edit.work/'encoded-review.jpg',count)
    cover=edit.plan['events']['touch' if edit.key==JET else 'watch']
    edit.render(cover,cover=True).save(edit.work/'cover.png')
    gpu=json.loads((edit.work/f'{edit.frames.name}-cli'/'gpu-safety.json').read_text(encoding='utf-8'))
    qa={'full_decode':'pass','mode':'B','frames':count,'duration_sec':count/FPS,
        'cover_sec':cover/FPS,'lufs':integrated,'dbtp':peak,'voice_sync':sync,
        'picture':checks,'gpu_guard':gpu}
    (edit.work/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    pending.replace(edit.work/f'{edit.plan["slug"]}.mp4')


def deliver(key,*,realism=False):
    ep=EPISODES[key]
    source,root=WORK/key,Path('C:/clipping/The motion lab')
    if realism:
        source=source/REALISM_DIRECTORY
    qa=json.loads((source/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode']!='pass' or qa['gpu_guard']['trip']:
        raise RuntimeError('Delivery requires the completed integrity and render guard checks.')
    slug=ep['slug']
    items=(
        ('MP4',source/f'{slug}.mp4',root/f'{slug}.mp4'),
        ('Cover',source/'cover.png',root/'thumbnails'/f'{slug}.png'),
        ('English captions',source/'captions.srt',root/'captions'/f'{slug}.srt'),
    )
    page=root/'YouTube Publishing.md'
    if realism:
        replace_master(items,page,ep,qa,'Pilatus realism revision. Reuses the approved narration and Foley.')
        print(items[0][2],flush=True)
        return
    for _,original,target in items:
        if not original.is_file() or target.exists() and file_hash(original)!=file_hash(target):
            raise RuntimeError(f'Delivery conflict at {target}.')
    for _,original,target in items:
        if not target.exists():
            pending=target.with_suffix(target.suffix+'.pending')
            shutil.copyfile(original,pending)
            if file_hash(original)!=file_hash(pending):
                raise RuntimeError(f'Incomplete copy of {original.name}.')
            pending.replace(target)
    header=f'## {ep["title"]}'
    if header not in page.read_text(encoding='utf-8-sig').splitlines():
        with page.open('a',encoding='utf-8') as output:
            output.write('\n\n'+publication(ep,qa,items,'First master.'))
    print(items[0][2],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=EPISODES)
    parser.add_argument('stage',choices=('proof-contact','proof-retake','frames','deliver','deliver-realism',*REALISM_RANGES))
    args=parser.parse_args()
    if args.stage in ('deliver','deliver-realism'):
        deliver(args.episode,realism=args.stage=='deliver-realism')
    else:
        work=WORK/args.episode/REALISM_DIRECTORY if args.stage in REALISM_RANGES else None
        cut=LandingPlowEdit(args.episode,args.stage,work=work)
        if args.stage.startswith('frames'):
            finish(cut)
        else:
            proof(cut,True)
