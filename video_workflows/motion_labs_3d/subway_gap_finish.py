"""Finish and deliver the approved Union Square Short."""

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
from mechanism_finish import (RATE, Edit, add, check_voice_sync, cue_sound, encoded_review,
                              levels, make_movie, master, measure, report, trim_audio, verify,
                              write_wav)
from motion_lab_type import caption, cover_title, wordmark
from subway_gap import COVER, KEY, SLUG, TITLE, WORK


class SubwayEdit(Edit):
    def styled(self, picture, frame, cover=False):
        draw=ImageDraw.Draw(picture)
        wordmark(draw)
        if cover:
            cover_title(draw,COVER.splitlines())
            return picture
        page=bisect_right(self.page_starts,frame)-1
        if page>=0:
            start,end,words=self.pages[page]
            following=self.page_starts[page+1] if page+1<len(self.pages) else end+3
            if start<=frame<min(following,end+3):
                caption(draw,words)
        return picture

    def render(self, frame, layer=None, cover=False):
        with Image.open(self.frames/f'{frame:04}.jpg') as source:
            picture=source.convert('RGB')
        wide_end=self.plan['events']['curve']+19
        if 116<frame<wide_end:
            # A small push keeps the comparison moving while both gaps share one composition.
            phase=math.pi*(frame-116)/(wide_end-116)
            margin=math.sin(phase)**2*.022
            x,y=round(picture.width*margin),round(picture.height*margin)
            picture=picture.crop((x,y,picture.width-x,picture.height-y)).resize(picture.size,
                                                                             Image.Resampling.LANCZOS)
        if self.frames.name.startswith('proof'):
            return picture
        return self.styled(picture,frame,cover)


def proof_checks(edit):
    count=edit.plan['count']
    p=edit.plan['picture_events']
    rows=[edit.anchors[str(n)] for n in range(count)]
    evidence={}
    for frame in (0,59,edit.plan['events']['curve']):
        pts=rows[frame]['points']
        for name in ('middle_sill','end_sill','nose','end_platform'):
            x,y,z=pts[name]
            if not 50<x<1030 or not 250<y<1580 or z<=0:
                raise RuntimeError(f'The two gaps left the phone-size opening crop at frame {frame}.')
        wide=math.dist(pts['middle_sill'][:2],pts['nose'][:2])
        narrow=math.dist(pts['end_sill'][:2],pts['end_platform'][:2])
        if wide<90 or wide<3*narrow:
            raise RuntimeError('The two boarding gaps are too similar in the opening.')
        if frame==0:
            evidence['opening_wide_gap_px']=round(wide,1)
            evidence['opening_narrow_gap_px']=round(narrow,1)
    start=edit.plan['beats'][2]['frame']
    if any(row['camera_mix']!=1 for row in rows[start:p['hold_end']]):
        raise RuntimeError('The camera must stay in place until the finished gap has been held.')
    if rows[start]['travel'] or rows[p['contact']]['travel']!=1 or rows[p['contact']]['door']:
        raise RuntimeError('The platform must reach the closed doorway before it opens.')
    hold=p['hold_end']-p['door_open']
    if hold<2*FPS or any(row['door']!=1 or row['travel']!=1
                        for row in rows[p['door_open']:p['hold_end']]):
        raise RuntimeError('The open doorway needs at least two seconds of finished crossing.')
    if rows[-1]['points']!=rows[0]['points'] or rows[-1]['door'] or rows[-1]['travel']:
        raise RuntimeError('The platform and door must return to the exact opening composition.')
    evidence.update(closure_frame=p['contact'],door_open_frame=p['door_open'],
                    hold_seconds=round(hold/FPS,2),remaining_gap_m=rows[p['contact']]['gap_m'])
    return evidence


def assemble(kind):
    edit=SubwayEdit(KEY,kind,work=WORK)
    count=edit.plan['count']
    if kind.startswith('proof'):
        available=sorted(map(int,edit.anchors))
        repeat=[available[bisect_right(available,i)-1] for i in range(count)]
        out=WORK/f'{kind}-muted.mp4'
        make_movie(edit,repeat,(432,768),out,software=True)
        with av.open(str(out)) as video:
            if video.streams.audio or sum(1 for _ in video.decode(video=0))!=count:
                raise RuntimeError('The muted movement preview did not decode.')
        return
    evidence=proof_checks(edit)
    p=edit.plan['picture_events']
    events=edit.plan['events']
    rng=np.random.default_rng(1442)
    clock=np.arange(round(count*RATE/FPS))/RATE
    noise=np.convolve(rng.uniform(-1,1,len(clock)),np.hanning(193)/96,mode='same')
    tone=(.026*noise + .007*np.sin(math.tau*117*clock))*np.sin(math.pi*clock/(count/FPS))**.15
    bed=np.stack((tone,.94*np.roll(tone,14)),axis=1)
    cues=((events['slide'],'catch',180,.23),
          (p['contact'],'thud',168,.29),
          (p['door_open']-16,'metal',225,.16),
          (p['door_shut'],'catch',219,.14),
          (p['plate_reset'],'metal',170,.14))
    for f,sample,pitch,gain in cues:
        add(bed,f/FPS,cue_sound(sample,pitch,rng)*gain,-.03)
    ramp=np.linspace(0,1,round(.05*RATE))[:,None]
    bed[:len(ramp)]*=ramp
    bed[-len(ramp):]*=ramp[::-1]
    foley=WORK/'foley.wav'
    audio=WORK/'delivery-audio.m4a'
    write_wav(foley,bed,RATE)
    (WORK/'foley-cues.json').write_text(json.dumps(
        [{'frame':f,'cue':cue} for f,cue,_,_ in cues],indent=2),encoding='utf-8')
    trim_audio(master(foley,WORK/'voice.wav',WORK,count/FPS,control_foley=True),audio,count/FPS)
    output=WORK/'encoding.mp4'
    make_movie(edit,range(count),SIZE,output,audio,software=True)
    verify(output,SIZE,FPS,count)
    sync=check_voice_sync(output,edit)
    lufs,peak=levels(measure(output))
    report(lufs,peak)
    cover_frame=23
    edit.render(cover_frame,cover=True).save(WORK/'cover.png')
    encoded_review(output,[0,59,events['curve'],events['slide'],p['contact'],p['door_open'],count-1],
                   WORK/'encoded-review.jpg',count)
    gpu=json.loads((edit.frames/'gpu.json').read_text(encoding='utf-8'))
    (WORK/'qa.json').write_text(json.dumps({'full_decode':'pass','duration':count/FPS,'frames':count,
                                         'lufs':lufs,'dbtp':peak,'voice_sync':sync,'picture':evidence,
                                         'gpu':gpu,'cover_sec':cover_frame/FPS},indent=2),
                                encoding='utf-8')
    output.replace(WORK/f'{SLUG}.mp4')


def deliver():
    target=Path('C:/clipping/The motion lab')
    qa=json.loads((WORK/'qa.json').read_text(encoding='utf-8'))
    if not (qa['full_decode']=='pass' and qa['duration']<=35 and abs(qa['lufs']+14)<=1
            and qa['dbtp']<=-1 and qa['gpu']['renderer']=='NVIDIA GeForce RTX 4050 Laptop GPU'):
        raise RuntimeError('The master did not pass its delivery checks.')
    files=((WORK/f'{SLUG}.mp4',target/f'{SLUG}.mp4'),(WORK/'cover.png',target/'thumbnails'/f'{SLUG}.png'),
           (WORK/'captions.srt',target/'captions'/f'{SLUG}.srt'))
    for source,destination in files:
        if destination.exists() and file_hash(source)!=file_hash(destination):
            raise RuntimeError(f'Delivery already exists at {destination}.')
    for source,destination in files:
        if not destination.exists():
            staged=destination.with_suffix(destination.suffix+'.pending')
            shutil.copyfile(source,staged)
            if file_hash(source)!=file_hash(staged):
                raise RuntimeError(f'Copy verification failed for {source.name}.')
            staged.replace(destination)

    links=' · '.join(f'[{label}](<{destination.as_posix()}>)' for label,(_,destination) in
                     zip(('MP4','Cover','English captions'),files,strict=True))
    packet=f"""## {TITLE}

Two doors on the same subway car sit different distances from the curved platform at 14th Street–Union Square. Follow the yellow edge to see how a moving section of the platform closes the wider boarding gap.

#NYCSubway #Engineering #HowItWorks #MotionLAB

- {links}
- Mode B. {qa['duration']:.2f}s at 1080 × 1920 and 30 fps. Cover at {qa['cover_sec']:.2f}s. Editorial pitch score 9.2/10.
- Full decode and narration sync passed. Mix {qa['lufs']:.1f} LUFS and {qa['dbtp']:.1f} dBTP.
- Original Blender animation, local Kokoro narration, and synthesized station Foley. Captions and cover use the updated Bahnschrift typography.
- Pinned comment draft. Have you ever stepped onto a moving platform at Union Square?
- [FRA platform-gap study](https://railroads.dot.gov/sites/fra.dot.gov/files/fra_net/18508/Study_Platform_Gaps.pdf#page=41)
- [Union Square express footage](https://www.youtube.com/watch?v=FL_pZSn_PCM)
"""
    notes=target/'YouTube Publishing.md'
    existing=notes.read_bytes()
    if f'## {TITLE}'.encode('utf-8') not in existing.splitlines():
        pending=notes.with_suffix('.md.pending')
        pending.write_bytes(existing.rstrip()+b'\n\n'+packet.encode('utf-8'))
        if notes.read_bytes()!=existing:
            raise RuntimeError('The publishing log changed while preparing the handoff.')
        pending.replace(notes)
    (WORK/'publishing.md').write_text(packet,encoding='utf-8')
    print(files[0][1],flush=True)
