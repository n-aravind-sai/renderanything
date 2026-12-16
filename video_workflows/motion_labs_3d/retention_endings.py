"""Recut four approved endings from the archived Blender plates and locked audio."""

import argparse
from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.io import wavfile

from damper_hydrant import DAMPER, HYDRANT, WORK as UTILITY
from damper_hydrant_finish import UtilityEdit
from escalator_rail import ESCALATOR, WORK as TRANSIT
from escalator_rail_finish import ShortEdit
from induction_mode_a import record_mode_a
from mechanism_finish import (CYAN, GOLD, WHITE, Edit, check_voice_sync, contact_sheet,
                              encoded_review, levels, make_movie, master, measure, report,
                              stamp, text, trim_audio, verify, write_wav)
from episodes import FPS, ROOT, SIZE
from blueprint_audio import srt_time


OUT = ROOT/'renders/previews/motion-lab-retention-revisions'
GUARDRAIL = 'guardrail'
SOURCES = {
    HYDRANT: (UTILITY/HYDRANT, 'why-this-fire-hydrant-opens-a-valve-when-you-shut-it-off',
              'Watch the water level inside the barrel.', 546),
    DAMPER: (UTILITY/DAMPER, 'why-a-power-line-has-a-dumbbell-hanging-from-it',
             'Watch the middle of both wires.', 533),
    ESCALATOR: (TRANSIT/ESCALATOR, 'why-the-teeth-on-an-escalator-move-brake-close-up', '', 474),
    GUARDRAIL: (ROOT/'renders/previews/motion-lab-zipper-a320-guardrail/picture-revision/guardrail',
                'why-this-guardrail-has-a-box-that-eats-steel-revised',
                'Watch the strip coming out of the box.', 699),
}


def captions(path):
    for page in path.read_text(encoding='utf-8-sig').strip().split('\n\n'):
        _, span, *lines = page.splitlines()
        start, stop = map(stamp, span.split(' --> '))
        yield start, stop, ' '.join(lines)


def read_wave(path):
    rate, data = wavfile.read(path)
    if np.issubdtype(data.dtype,np.signedinteger):
        data = data.astype(np.float32)/(2**(data.dtype.itemsize*8-1))
    return rate, data.astype(np.float32,copy=False)


def ease(u):
    return u*u*(3-2*u)


def progress(frame, start, stop):
    return min(1.,max(0.,(frame-start)/(stop-start)))


class Guardrail(Edit):
    def graphics(self, draw, frame, info):
        if info['label']:
            text(draw,info['label'],(540,411),34,GOLD)
        if info['sub']:
            text(draw,info['sub'],(540,1435),34,CYAN)

    def frame_picture(self, frame, cover):
        with Image.open(self.frames/f'{frame:04}.jpg') as plate:
            return plate.convert('RGB'), self.anchors[str(frame)]


class Ending:
    def __init__(self,key):
        self.key=key
        self.source,self.slug,self.line,self.insert=SOURCES[key]
        self.work=OUT/key
        self.work.mkdir(parents=True,exist_ok=True)
        if key in (DAMPER,HYDRANT):
            self.original=UtilityEdit(key)
        elif key==ESCALATOR:
            self.original=ShortEdit(key,closeup='frames-closeup')
        else:
            self.original=Guardrail(key,'frames',work=self.source)
        original_plan=self.original.plan
        self.last=original_plan['count']-1
        self.tail=20
        self.new_clip=self.work/'pickup'
        self.added=0
        prior=list(captions(self.source/'captions.srt'))
        if self.line:
            take=json.loads((self.new_clip/'timing.json').read_text(encoding='utf-8'))
            self.added=take['count']
            if any(a<self.insert<b for a,b,_ in prior):
                raise RuntimeError(f'{key} would splice through a caption.')
        self.pages=[(a,b,t) if a<self.insert else (a+self.added,b+self.added,t) for a,b,t in prior]
        if self.line:
            self.pages.extend((a+self.insert,b+self.insert,t) for a,b,t in captions(self.new_clip/'captions.srt'))
        self.pages.sort()
        self.starts=[a for a,_,_ in self.pages]
        self.count=self.last+1+self.added+self.tail
        self.plan={'beats':[],'count':self.count}
        for beat in original_plan['beats']:
            row=beat.copy()
            if row['frame']>=self.insert:
                row['frame']+=self.added
            if row['voice_end']>self.insert:
                row['voice_end']+=self.added
            self.plan['beats'].append(row)
        if self.line:
            self.plan['beats'].append({'id':'watch cue','frame':self.insert,'voice_end':self.insert+take['beats'][0]['voice_end']})

    def cast(self,frames):
        return {}

    @lru_cache(maxsize=5)
    def plate(self,f,bare=False):
        if bare:
            return ShortEdit.plate(self.original.frames,f), self.original.anchors[str(f)]
        return self.original.frame_picture(f,False)

    def source_frame(self,f):
        if f<self.insert:
            return f
        if self.key==ESCALATOR:
            return min(f,self.last)
        if self.key==HYDRANT:
            # Let the original draining animation play through the pickup and the first old line.
            empty=591
            end=self.insert+self.added+28
            if f<end:
                return round(self.insert+(empty-self.insert)*progress(f,self.insert,end))
            return round(empty+(self.last-empty)*progress(f,end,self.last+self.added))
        if self.key==GUARDRAIL:
            end=self.insert+self.added+24
            if f<end:
                return round(self.insert+(730-self.insert)*progress(f,self.insert,end))
            return round(730+(self.last-730)*progress(f,end,self.last+self.added))
        return min(max(self.insert,f-self.added),self.last)

    def graphics(self,draw,f,s,row):
        if self.key!=ESCALATOR or f<self.insert:
            self.original.graphics(draw,s,row)
        if self.key==DAMPER and self.insert<=f<=self.last+self.added:
            for name in ('upper','lower'):
                x,y,_=row['anchors'][name]
                draw.line((x,y-84,x,y-25),fill=GOLD,width=6)
                draw.polygon(((x-13,y-39),(x+13,y-39),(x,y-19)),fill=GOLD)
        if self.key==ESCALATOR and self.insert<=f<=self.last:
            x,y,_=row['anchors']['comb']
            draw.ellipse((x-13,y-13,x+13,y+13),outline=GOLD,width=5)
            text(draw,'COMB PLATE REPLAY',(540,525),34,GOLD)

    def render(self,f,layer=None,cover=False):
        s=self.source_frame(f)
        in_tail=f>self.last+self.added
        bare=self.key==ESCALATOR and f>=self.insert
        picture,row=self.plate(s,bare)
        picture=picture.copy()
        marker=None
        if self.key==GUARDRAIL and f>=self.insert:
            tighten=ease(progress(f,self.insert+self.added-18,self.last+self.added))
            x1,y1=round(28*tighten),round(279*tighten)
            x2,y2=x1+round(1080*(1-.2375*tighten)),y1+round(1920*(1-.2375*tighten))
            picture=picture.crop((x1,y1,x2,y2)).resize(SIZE,Image.Resampling.LANCZOS)
            x,y,_=row['witness_screen']
            marker=((x-x1)*1080/(x2-x1),(y-y1)*1920/(y2-y1))
        if in_tail:
            u=ease(progress(f,self.count-self.tail,self.count-5))
            picture=Image.blend(picture,self.plate(0,True)[0],u)
        draw=ImageDraw.Draw(picture)
        if self.key!=GUARDRAIL:
            draw.line((72,132,119,132),fill=CYAN,width=5)
        text(draw,'THE MOTION LABS',(142,143) if self.key!=GUARDRAIL else (69,144),29,WHITE,'ls')
        if (f<66 or f>=self.count-5) and self.key!=GUARDRAIL:
            for i,line in enumerate(self.original.plan['cover'].splitlines()):
                text(draw,line,(72,255+i*67),49,GOLD if i==0 else WHITE,'ls')
        if not in_tail:
            self.graphics(draw,f,s,row)
            if marker and f<self.insert+self.added+18:
                x,y=marker
                draw.ellipse((x-14,y-14,x+14,y+14),outline=GOLD,width=5)
        elif f>=self.count-5 and self.key==GUARDRAIL:
            self.original.graphics(draw,0,self.original.anchors['0'])
        i=bisect_right(self.starts,f)-1
        if i>=0 and not cover:
            a,b,t=self.pages[i]
            next_start=self.starts[i+1] if i+1<len(self.pages) else b+3
            if a<=f<min(b+3,next_start):
                text(draw,t,(516,1620) if self.key!=GUARDRAIL else (540,1625),61)
        return picture

    def audio(self):
        rate,voice=read_wave(self.source/'voice.wav')
        rate_fx,foley=read_wave(self.source/'foley.wav')
        assert rate==24000 and rate_fx==48000
        if self.added:
            pickup_rate,pickup=read_wave(self.new_clip/'voice.wav')
            assert pickup_rate==rate and len(pickup)==self.added*rate//FPS
            a=self.insert*rate//FPS
            voice=np.concatenate((voice[:a],pickup,voice[a:]))
            b=self.insert*rate_fx//FPS
            # Keep the original effects at their shifted cues, including the matched tap.
            ambience=foley[b-rate_fx//6:b]*.52
            filler=np.tile(ambience,(1+self.added*6//FPS,1))[:self.added*rate_fx//FPS]
            foley=np.concatenate((foley[:b],filler,foley[b:]))
        voice=np.pad(voice,(0,self.tail*rate//FPS))
        foley=np.pad(foley,((0,self.tail*rate_fx//FPS),(0,0)))
        write_wav(self.work/'voice.wav',voice,rate)
        foley_path=self.work/'foley.wav'
        write_wav(foley_path,foley,rate_fx)
        audio=self.work/'delivery-audio.m4a'
        trim_audio(master(foley_path,self.work/'voice.wav',self.work,self.count/FPS,control_foley=True),audio,self.count/FPS)
        return audio

    def check_proof(self):
        rows=[self.original.anchors[str(self.source_frame(f))]
              for f in range(self.insert,self.last+self.added+1)]
        if self.key==HYDRANT:
            levels=[row['water_level'] for row in rows]
            assert levels[0] > .10 and levels[-1] < -1.48
            assert all(row['valve_gap']==0 for row in rows)
        elif self.key==DAMPER:
            assert max(abs(r['damped']) for r in rows[-35:]) < max(abs(r['bare']) for r in rows[-35:])
        elif self.key==ESCALATOR:
            assert rows[0]['slide']==0 and rows[-1]['slide']>.03
            assert rows[-1]['stopped'] and all(r['travel']==rows[-1]['travel'] for r in rows[-12:])
        else:
            travel=[r['travel'] for r in rows]
            assert travel[44]-travel[0] > .08 and travel[-1]-travel[-45] < .08


def finish(edit, preview):
    frames=list(range(edit.count))
    output=edit.work/f'{edit.slug}.mp4'
    first=edit.insert-5
    sample_frames=sorted({0,48,first,edit.insert,edit.insert+max(22,edit.added//2),
                          edit.insert+max(35,edit.added),edit.count-65,edit.count-28,edit.count-8,edit.count-1})
    if preview:
        contact_sheet(edit,sample_frames,edit.work/'review.jpg')
        make_movie(edit,frames[first:]+frames[:60],(360,640),edit.work/'muted-ending-loop.mp4',software=True)
        return
    edit.check_proof()
    assert np.array_equal(np.asarray(edit.render(0,cover=True)),np.asarray(edit.render(edit.count-1)))
    pending=edit.work/'encoding.mp4'
    make_movie(edit,frames,SIZE,pending,edit.audio(),software=True)
    verify(pending,SIZE,FPS,edit.count)
    sync=check_voice_sync(pending,edit)
    lufs,peak=levels(measure(pending))
    report(lufs,peak)
    encoded_review(pending,sample_frames,edit.work/'encoded-review.jpg',edit.count)
    (edit.work/'captions.srt').write_text('\n\n'.join(
        f'{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}' for i,(a,b,t) in enumerate(edit.pages,1)
    )+'\n',encoding='utf-8')
    (edit.work/'qa.json').write_text(json.dumps({'seconds':edit.count/FPS,'frames':edit.count,
        'lufs':lufs,'dbtp':peak,'voice_sync':sync,'full_decode':'pass','matched_loop_frame':True},indent=2),
        encoding='utf-8')
    pending.replace(output)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('record','preview','finish'))
    cli.add_argument('keys',nargs='*',metavar='episode')
    args=cli.parse_args()
    for key in args.keys or SOURCES:
        if key not in SOURCES:
            cli.error(f'Unknown episode {key}.')
        _,slug,line,_=SOURCES[key]
        if args.mode=='record':
            if line:
                record_mode_a(OUT/key/'pickup',slug,slug,'',(('watch',line,'Direct attention to the proof.'),),{},(.14,))
        else:
            finish(Ending(key),args.mode=='preview')
