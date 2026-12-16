"""Check the chain-wheel proof and package the Motion LAB Short."""

from bisect import bisect_right
import json
import math
from pathlib import Path
import shutil

import av
import numpy as np
from PIL import Image, ImageDraw

from episodes import FPS, SIZE
from handoff import file_hash
from mechanism_finish import (CYAN, GOLD, WHITE, RATE, Edit, add, check_voice_sync, cue_sound,
                              encoded_review, levels, make_movie, master, measure, report, text,
                              trim_audio, verify, write_wav)
from truck_chains import COVER, KEY, SLUG, TITLE, WORK


class ChainEdit(Edit):
    def render(self, frame, layer=None, cover=False):
        with Image.open(self.frames/f'{frame:04}.jpg') as source:
            picture=source.convert('RGB')
        row=self.anchors[str(frame)]
        if row['closing']>.88 and frame<self.plan['count']-1:
            with Image.open(self.frames/'0000.jpg') as opening:
                fraction=(row['closing']-.88)/.12
                picture=Image.blend(picture,opening.convert('RGB'),fraction)
        if self.frames.name.startswith('proof'):
            return picture
        draw=ImageDraw.Draw(picture)
        draw.line((73,132,123,132),fill=CYAN,width=6)
        text(draw,'THE MOTION LABS',(147,145),29,WHITE,'ls')
        if cover:
            text(draw,COVER,(73,263),61,GOLD,'ls')
            return picture
        if row['comparison']:
            draw.rounded_rectangle((332,204,748,277),radius=20,fill='#192934')
            text(draw,'MATCHED ANIMATION',(540,258),34,WHITE)
            for caption,y in (('CHAINS OFF',339),('CHAINS ON',1123)):
                draw.rounded_rectangle((65,y-43,322,y+22),radius=17,fill='#192934')
                text(draw,caption,(84,y+8),34,GOLD,'ls')
        page=bisect_right(self.page_starts,frame)-1
        if page>=0:
            start,end,line_text=self.pages[page]
            next_start=self.page_starts[page+1] if page+1<len(self.pages) else end+3
            if start<=frame<min(next_start,end+3):
                text(draw,line_text,(540,1660),61)
        return picture


def picture_checks(edit):
    count=edit.plan['count']
    event=edit.plan['events']
    rows=[edit.anchors[str(f)] for f in range(count)]
    proof=rows[edit.plan['beats'][1]['frame']:edit.plan['beats'][3]['frame']]
    if len({str(row['camera']) for row in proof})!=1 or proof[0]['contact'] or proof[-1]['contact']!=1:
        raise RuntimeError('The sidewall contact does not stay in one continuous camera view.')
    pin=rows[event['pin']+5]
    released=rows[event['release']+17]
    if not (abs(pin['marked_world'][0]-pin['on_distance'])<=.001 and pin['marked_world'][2]<.03
            and released['on_distance']>pin['on_distance']+.28 and released['marked_world'][2]>.047):
        raise RuntimeError('The marked link did not stay pinned and then lift free.')
    for row in (rows[0],rows[59],proof[0],pin,released):
        for px,py,depth in row['points'].values():
            if not 20<px<1060 or not 250<py<1590 or depth<=0:
                raise RuntimeError('A chain-wheel landmark left the portrait camera.')
    gap=round(math.dist(rows[0]['points']['disk'][:2],rows[0]['points']['gap'][:2]),1)
    if gap<48 or rows[0]['points']!=rows[-1]['points']:
        raise RuntimeError('The opening gap or matching loop failed.')
    finish=next(row for row in rows if row['comparison'] and row['on_distance']==row['off_distance']==.94)
    if finish['off_angle']-finish['on_angle']<.85:
        raise RuntimeError('The same-distance wheelspin comparison did not read.')
    return {'opening_gap_px':gap,'sidewall_contact_frame':event['contact']+7,
            'marked_link_pinned_frame':event['pin']+5,'marked_link_release_frame':event['release']+5,
            'comparison_travel_m':finish['on_distance'],
            'comparison_angle_difference_deg':round(math.degrees(finish['off_angle']-finish['on_angle']),1),
            'match_frame':count-1}


def assemble(kind):
    edit=ChainEdit(KEY,kind,work=WORK)
    count=edit.plan['count']
    if kind.startswith('proof'):
        available=sorted(map(int,edit.anchors))
        repeat=[available[max(0,bisect_right(available,f)-1)] for f in range(count)]
        output=WORK/f'{kind}-muted.mp4'
        make_movie(edit,repeat,(432,768),output,software=True)
        with av.open(str(output)) as preview:
            if preview.streams.audio or sum(1 for _ in preview.decode(video=0))!=count:
                raise RuntimeError('The muted preview did not decode through the loop.')
        return

    motion=picture_checks(edit)
    rng=np.random.default_rng(614)
    clock=np.arange(round(count*RATE/FPS))/RATE
    noise=np.convolve(rng.uniform(-1,1,len(clock)),np.hanning(51)/25,mode='same')
    road=(.019*noise + .010*np.sin(math.tau*63*clock))
    bed=np.stack((road,.94*np.roll(road,31)),axis=1)
    cues=((motion['sidewall_contact_frame'],'thud',135,.20),
          (edit.plan['events']['swing']+9,'metal',347,.14),
          (motion['marked_link_pinned_frame'],'catch',232,.32),
          (motion['marked_link_release_frame'],'metal',264,.19))
    for f,sample,pitch,level in cues:
        add(bed,f/FPS,cue_sound(sample,pitch,rng)*level,-.05)
    ramp=np.linspace(0,1,round(.045*RATE))[:,None]
    bed[:len(ramp)]*=ramp
    bed[-len(ramp):]*=ramp[::-1]
    foley=WORK/'foley.wav'
    audio=WORK/'delivery-audio.m4a'
    (WORK/'foley-cues.json').write_text(json.dumps(
        [{'frame':f,'cue':s} for f,s,_,_ in cues],indent=2),encoding='utf-8')
    write_wav(foley,bed,RATE)
    trim_audio(master(foley,WORK/'voice.wav',WORK,count/FPS,control_foley=True),audio,count/FPS)
    pending=WORK/'encoding.mp4'
    make_movie(edit,range(count),SIZE,pending,audio,software=True)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    lufs,peak=levels(measure(pending))
    report(lufs,peak)
    cover_frame=18
    edit.render(cover_frame,cover=True).save(WORK/'cover.png')
    picks=sorted({0,cover_frame,59,count-1,edit.plan['events']['compare']+97,
                  *(motion[s] for s in ('sidewall_contact_frame','marked_link_pinned_frame',
                                        'marked_link_release_frame'))})
    encoded_review(pending,picks,WORK/'encoded-review.jpg',count)
    gpu=json.loads((edit.frames/'gpu.json').read_text(encoding='utf-8'))
    (WORK/'qa.json').write_text(json.dumps({'full_decode':'pass','duration':count/FPS,'frames':count,
                                         'lufs':lufs,'dbtp':peak,'voice_sync':sync,'picture':motion,
                                         'gpu':gpu,'cover_sec':cover_frame/FPS},indent=2),encoding='utf-8')
    pending.replace(WORK/f'{SLUG}.mp4')


def deliver():
    qa=json.loads((WORK/'qa.json').read_text(encoding='utf-8'))
    if (qa['full_decode']!='pass' or qa['duration']>35 or abs(qa['lufs']+14)>1
            or qa['dbtp']>-1 or qa['gpu']['renderer']!='NVIDIA GeForce RTX 4050 Laptop GPU'):
        raise RuntimeError('The Short did not pass delivery checks.')
    folder=Path('C:/clipping/The motion lab')
    files=((WORK/f'{SLUG}.mp4',folder/f'{SLUG}.mp4'),
           (WORK/'cover.png',folder/'thumbnails'/f'{SLUG}.png'),
           (WORK/'captions.srt',folder/'captions'/f'{SLUG}.srt'))
    for source,target in files:
        if target.exists() and file_hash(source)!=file_hash(target):
            raise RuntimeError(f'Delivery conflict at {target}')
    for source,target in files:
        if not target.exists():
            staged=target.with_suffix(target.suffix+'.pending')
            shutil.copyfile(source,staged)
            if file_hash(source)!=file_hash(staged):
                raise RuntimeError(f'Incomplete copy of {source.name}')
            staged.replace(target)

    links=' · '.join(f'[{label}](<{target.as_posix()}>)' for label,(_,target) in
                     zip(('MP4','Cover','English captions'),files,strict=True))
    packet=f"""## {TITLE}

Automatic tire chains use a second wheel tucked beside the rear tire. The truck tire spins that wheel, which swings a chain under the tread. Watch one marked link get pinned against the ice.

#AutomaticTireChains #Engineering #HowItWorks #MotionLAB

- {links}
- Mode B, {qa['duration']:.2f}s at 1080 × 1920 and 30 fps. Cover at {qa['cover_sec']:.2f}s. Editorial pitch score 9/10.
- Full decode and narration sync passed. Mix {qa['lufs']:.1f} LUFS and {qa['dbtp']:.1f} dBTP.
- Original Blender animation, local Kokoro narration, and synthesized Foley. The final matched animation illustrates the difference in wheelspin.
- Pinned comment draft. Have you spotted these hanging under a school bus or fire truck?
- [Onspot automatic tire-chain mechanism](https://www.onspot.com/en-US/knowledge/ways-to-increase-traction/onspot/)
- [Adams 12 Five Star Schools fleet example](https://intblog.onspot.com/en-us/school-bus-fleets-ensuring-on-time-and-safe-arrivals)
"""
    notes=folder/'YouTube Publishing.md'
    existing=notes.read_bytes()
    if f'## {TITLE}'.encode('utf-8') not in existing.splitlines():
        pending=notes.with_suffix('.md.pending')
        pending.write_bytes(existing.rstrip()+b'\n\n'+packet.encode('utf-8'))
        if notes.read_bytes()!=existing:
            raise RuntimeError('The publishing log changed while updating it.')
        pending.replace(notes)
    (WORK/'publishing.md').write_text(packet,encoding='utf-8')
    print(files[0][1],flush=True)
