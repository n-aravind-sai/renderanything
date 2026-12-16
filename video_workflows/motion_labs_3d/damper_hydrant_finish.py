"""Finish the two Motion LAB utility Shorts with their aligned narration."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from damper_hydrant import DAMPER, EPISODES, HYDRANT, WORK
from episodes import FPS, SIZE
from escalator_rail_finish import ShortEdit, deliver
from mechanism_finish import (CYAN, DARK, GOLD, RATE, WHITE, add, check_voice_sync, contact_sheet,
                              cue_sound, encoded_review, label, levels, make_movie, master, measure,
                              text, trim_audio, verify, write_wav)


class UtilityEdit(ShortEdit):
    def __init__(self,key,proof=False):
        super().__init__(key,proof,work=WORK/key,proof_mode='proof-locked')
        self.dark=Image.new('RGB',SIZE,'#222b2f')

    def graphics(self,draw,frame,info):
        shot=info['shot']
        p=info['anchors']
        e=self.plan['events']
        if self.key==DAMPER:
            if shot==1 and frame>=e['flex']-16:
                label(draw,'SUPPORT CLAMP',(749,579),p['clamp'],GOLD)
            elif shot==2:
                if frame<e['bend']-8:
                    label(draw,'LAGGING WEIGHT',(765,565),p['mass'],GOLD)
                else:
                    label(draw,'FLEXING STEEL STRAND',(442,588),p['strand'],GOLD)
                text(draw,'MOTION SLOWED',(540,1373),29,WHITE)
            elif shot==3:
                text(draw,'SIMULATED TAP TEST',(540,299),42,WHITE)
                text(draw,'WITHOUT DAMPER',(154,round(p['upper'][1])-76),34,WHITE,'ls')
                text(draw,'WITH DAMPER',(154,round(p['lower'][1])-76),34,GOLD,'ls')
        elif shot==0 and frame>=e['closed']+11:
            text(draw,'OUTLET OFF',(854,630),34,WHITE)
        elif shot==1 and frame>=e['stem']-6:
            label(draw,'STAINLESS STEM',(598,551),p['stem'],CYAN)
        elif shot==2:
            if frame<e['drain']-10:
                label(draw,'MAIN VALVE',(684,581),p['valve'],GOLD)
            else:
                label(draw,'DRAIN PORTS',(561,596),p['right'],GOLD)
        elif shot==3:
            if info['water_level']> -1.46:
                text(draw,'DRAINING · TIME LAPSE',(540,430),34,WHITE)
            else:
                label(draw,'FROST LINE',(765,744),p['frost'],CYAN)

    def render(self,frame,layer=None,cover=False):
        picture=super().render(frame,layer,cover)
        fade_start=max(self.plan['count']-10,self.pages[-1][1]+2)
        if not cover and frame>fade_start:
            progress=(frame-fade_start)/(self.plan['count']-fade_start-1)
            return Image.blend(picture,self.dark,progress**2*(3-2*progress))
        return picture


def mix_foley(edit):
    duration=edit.plan['count']/FPS
    clock=np.arange(round(duration*RATE))/RATE
    rng=np.random.default_rng(11420)
    white=rng.uniform(-1,1,len(clock))
    air=np.convolve(white,np.hanning(81)/40,mode='same')
    grit=np.convolve(white,np.hanning(17)/8,mode='same')
    e=edit.plan['events']; beat=edit.beat_starts

    def span(first,last,edge):
        return np.clip(np.minimum((clock-first/FPS)/edge,(last/FPS-clock)/edge),0,1)

    if edit.key==DAMPER:
        breezy=span(-20,beat[3],.46)
        hum=span(beat[2]-12,beat[3],.28)*(.7+.3*np.sin(2*np.pi*2.26*clock))
        signal=.019*air+breezy*.16*air+hum*.009*np.sin(2*np.pi*111*clock)
        cues=[(e['tap']+5,'metal',330,.20)]
    else:
        nozzle=span(-10,e['closed']+4,.18)
        draining=span(e['closed']+5,beat[1],.35)+span(e['drain']-9,e['empty']+36,.45)
        signal=.072*air+(.18*grit+.043*white)*nozzle+(.117*grit+.018*white)*draining
        cues=[(e['closed']+6,'thud',156,.11),(e['seat']+53,'catch',178,.13),
              (e['drain']+4,'glug',221,.08)]
    stereo=np.stack((signal,np.roll(signal,40)*.95),axis=1)
    for frame,style,pitch,gain in cues:
        add(stereo,frame/FPS,cue_sound(style,pitch,rng)*gain,-.10)
    ramps=np.linspace(0,1,round(.12*RATE))[:,None]
    stereo[:len(ramps)]*=ramps
    stereo[-len(ramps):]*=ramps[::-1]
    foley=edit.work/'foley.wav'
    write_wav(foley,stereo,RATE)
    (edit.work/'foley-cues.json').write_text(json.dumps([
        {'frame':frame,'name':style} for frame,style,_,_ in cues
    ],indent=2),encoding='utf-8')
    audio=edit.work/'delivery-audio.m4a'
    trim_audio(master(foley,edit.work/'voice.wav',edit.work,duration,control_foley=True),audio,duration)
    return audio


def validate(edit):
    count=edit.plan['count']
    shots=[edit.anchors[str(frame)] for frame in range(count)]
    proof=[row for row in shots if row['shot']==2]
    if edit.key==DAMPER:
        decay=[row for row in shots[-45:] if row['shot']==3]
        raw=max(abs(row['bare']) for row in decay)
        reduced=max(abs(row['damped']) for row in decay)
        if max(row['flex'] for row in proof)<.035 or reduced>=raw*.7:
            raise RuntimeError('The damper motion or the matched impulse payoff is missing.')
        return {'flexing_strand':True,'matched_impulse':True,'remaining_relative_amplitude':round(reduced/raw,3)}
    if (len({tuple(tuple(v) if isinstance(v,list) else v for v in row['camera']) for row in proof})!=1 or
            proof[0]['valve_gap']<.065 or proof[-1]['valve_gap']!=0 or proof[-1]['drain']!=1 or
            proof[-1]['flow']<.9 or shots[-1]['water_level']>-1.48 or shots[-1]['flow']>.08):
        raise RuntimeError('The hydrant shot missed the isolation, drainage, or dry-barrel payoff.')
    return {'continuous_valve_proof_frames':len(proof),'supply_seated':True,'barrel_drained':True}


def preview(edit):
    contact_sheet(edit,edit.samples(),edit.work/'contact-sheet.jpg')
    samples=[edit.nearest(edit.indices,i) for i in range(edit.plan['count'])]
    make_movie(edit,samples,(360,640),edit.work/'muted-proof.mp4',software=True)


def finish(edit):
    count=edit.plan['count']
    motion=validate(edit)
    path=edit.work/'encoding.mp4'
    output=edit.work/f'{edit.plan["slug"]}.mp4'
    make_movie(edit,range(count),SIZE,path,mix_foley(edit),software=True)
    verify(path,SIZE,FPS,count)
    sync=check_voice_sync(path,edit)
    lufs,peak=levels(measure(path))
    encoded_review(path,edit.samples(),edit.work/'encoded-review.jpg',count)
    e=edit.plan['events']
    cover=e['bend'] if edit.key==DAMPER else e['closed']+30
    edit.render(cover,cover=True).save(edit.work/'cover.png')
    qa={'frames':count,'seconds':count/FPS,'cover_frame':cover,'lufs':lufs,'dbtp':peak,'full_decode':'pass',
        'motion':motion,'narration_sync':sync,'gpu':json.loads((edit.frames/'gpu.json').read_text(encoding='utf-8'))}
    (edit.work/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    path.replace(output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=EPISODES)
    parser.add_argument('stage',choices=('preview','finish','deliver'))
    parser.add_argument('--destination',type=Path,default=Path('C:/clipping/The motion lab'))
    args=parser.parse_args()
    if args.stage=='preview':
        preview(UtilityEdit(args.episode,proof=True))
    elif args.stage=='finish':
        finish(UtilityEdit(args.episode))
    else:
        deliver(args.episode,args.destination,episode=EPISODES[args.episode],workspace=WORK/args.episode)
