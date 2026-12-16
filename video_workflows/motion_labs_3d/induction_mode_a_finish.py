"""Composite, audit, and deliver the revised Mode A induction Short."""

import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw

from induction_mode_a import KEY, SLUG, TITLE, WORK
from mechanism_batch import FPS, SHORTS, SIZE, phase
from mechanism_finish import (CORAL, CYAN, DARK, GOLD, RATE, WHITE, Edit, add, check_voice_sync,
                              contact_sheet, cue_sound, encoded_review, file_hash, label, levels,
                              make_movie, master, measure, report, text, trim_audio, verify, write_wav)
from mechanism_render import selections
from canvas_session import CanvasSession


class Revision(Edit):
    def __init__(self,kind,key=KEY):
        if kind=='split':
            super().__init__(key,'frames-a')
            first,second=self.frames,self.work/'frames-b'
            self.folders=(first,second)
            rest=json.loads((second/'anchors.json').read_text(encoding='utf-8'))
            self.anchors.update(rest)
            self.plates={int(f):folder for folder in self.folders
                         for f in json.loads((folder/'anchors.json').read_text(encoding='utf-8'))}
        else:
            super().__init__(key,kind)
            self.folders=(self.frames,)
            self.plates={int(f):self.frames for f in self.anchors}

    def cast(self,selected):
        frames=[(f,self.anchors[str(f)]['hand']) for f in selected if 'hand' in self.anchors[str(f)]]
        result={}
        browser='C:/Program Files/Google/Chrome/Application/chrome.exe'
        if frames:
            with CanvasSession(browser,Path(__file__).with_name('induction_hand.js')) as painter:
                for i in range(0,len(frames),24):
                    result.update(painter.paint(frames[i:i+24],SIZE))
        return result

    def picture(self,frame,layer):
        with Image.open(self.plates[frame]/f'{frame:04}.jpg') as src:
            picture=src.convert('RGB')
        if picture.size!=SIZE:
            picture=picture.resize(SIZE,Image.Resampling.LANCZOS)
        if layer:
            with layer.open() as drawing:
                cel=drawing.convert('RGBA')
                picture.paste(cel,(layer.x,layer.y),cel)
        return picture

    def render(self,frame,layer=None,cover=False):
        picture=self.picture(frame,layer)
        draw=ImageDraw.Draw(picture)
        draw.line((73,132,123,132),fill=CYAN,width=6)
        text(draw,'THE MOTION LABS',(147,145),29,WHITE,'ls')
        if cover or frame<72:
            for i,line in enumerate(self.plan['cover'].splitlines()):
                text(draw,line,(73,267+i*76),77 if cover else 61,GOLD if i==0 else WHITE,'ls')
        if cover:
            return picture
        beat=bisect_right(self.beat_starts,frame)-1
        row=self.plan['beats'][beat]
        u=(frame-row['frame'])/(row['stop']-row['frame'])
        at=self.anchors[str(frame)]
        timings=self.plan['events']
        if beat==0:
            if frame>=timings['blink']-4:
                label(draw,'PAN NOT DETECTED',(395,1375),at['points']['cooktop'],CORAL)
        elif beat==1 and u>.28 and frame<timings['click']+21:
            text(draw,'MAGNET TEST  /  COLD PANS',(540,480),42)
            text(draw,'PLAIN ALUMINUM',(267,1393),34,CORAL)
            text(draw,'STEEL BASE',(792,1393),34,CYAN)
        elif beat==2 and at['release']>.67:
            if frame<timings['current']-7:
                label(draw,'COPPER COIL',(292,1365),at['points']['coil'],GOLD)
            elif frame<timings['heat']-3:
                label(draw,'INDUCED CURRENT',(456,537),at['points']['base'],CYAN)
            else:
                label(draw,'HEAT IN THE PAN BASE',(493,537),at['points']['base'],GOLD)
        elif beat==3:
            if frame>=timings['tip']:
                text(draw,'TEST A COLD PAN',(540,1425),34,CYAN)
            elif frame>=timings['whole']:
                text(draw,'SAME BURNER  •  SAME WATER',(540,1425),34,CYAN)
        page=bisect_right(self.page_starts,frame)-1
        if page>=0:
            start,end,line=self.pages[page]
            next_start=self.page_starts[page+1] if page+1<len(self.pages) else end+3
            if start<=frame<min(next_start,end+3):
                text(draw,line,(540,1640),61)
        return picture


def sound(edit):
    length=edit.plan['duration']
    t=np.arange(round(RATE*length),dtype=np.float32)/RATE
    rng=np.random.default_rng(724)
    air=np.convolve(rng.uniform(-1,1,len(t)).astype(np.float32),np.hanning(137)/68,mode='same')
    e=edit.plan['events']
    dissolve=np.interp(t,(0.,e['boil']/FPS,e['boil']/FPS+.75,length),(0,0,1,1))
    boil=np.convolve(rng.uniform(-1,1,len(t)).astype(np.float32),np.hanning(31)/15,mode='same')
    bed=.057*air+.056*boil*dissolve*(.79+.14*np.sin(math.tau*13.1*t))
    track=np.stack((bed,.89*np.roll(bed,61)),axis=1)
    cues=[(e['press']-1,'bell',666,.08),(e['blink'],'catch',274,.12),
          (e['drop']+12,'thud',159,.33),
          (e['click']-1,'metal',884,.45),(e['coil']-21,'catch',228,.23),
          (e['coil']-19,'rise',192,.08),(e['boil']+12,'bubble',225,.13),
          (e['boil']+36,'glug',212,.19),(e['whole']+47,'glug',205,.19)]
    for frame,cue,pitch,gain in cues:
        add(track,frame/FPS,cue_sound(cue,pitch,rng)*gain,.13 if cue=='metal' else -.11)
    fade=np.linspace(.55,1,round(RATE*.018))[:,None]
    track[:len(fade)]*=fade
    track[-len(fade):]*=fade[::-1]
    path=WORK/'foley.wav'
    write_wav(path,track,RATE)
    mix_path=master(path,WORK/'voice.wav',WORK,length,control_foley=True)
    output=WORK/'delivery-audio.m4a'
    trim_audio(mix_path,output,length)
    (WORK/'foley-cues.json').write_text(json.dumps(
        [{'frame':f,'cue':name} for f,name,_,_ in cues],indent=2),encoding='utf-8')
    return output


def proof(edit):
    stills,clips=selections(edit.plan)
    contact_sheet(edit,stills,edit.frames/'contact-sheet.jpg')
    make_movie(edit,[i for clip in clips for i in clip],(432,768),edit.frames/'movement-review.mp4',software=True)


def audit(edit):
    count=edit.plan['count']
    if set(edit.plates)!=set(range(count)):
        raise RuntimeError('The render is missing picture frames.')
    anchors=[edit.anchors[str(f)] for f in range(count)]
    shots=edit.plan['beats']
    reveal=anchors[shots[2]['frame']:shots[3]['frame']]
    if anchors[-1]['boil']<.99 or any(a['boil']>0. for a in anchors[:shots[3]['frame']]):
        raise RuntimeError('Boiling must begin only after the pan swap and heat reveal.')
    if max(a['release'] for a in reveal)<.99 or anchors[-1]['release']>.01:
        raise RuntimeError('The pan and cooker did not finish their registered transition.')
    closed=[a['pan_contact_gap'] for a in anchors if a['release']<.0001]
    if min(closed)<0 or max(closed)>.002:
        raise RuntimeError('The pan no longer rests on the assembled glass.')
    if anchors[edit.plan['events']['press']].get('hand',{}).get('kind')!='press':
        raise RuntimeError('The opening is missing the touch-control contact.')
    positions=np.array([a['eye'] for a in anchors])
    angles=np.unwrap(np.array([a['angle'] for a in anchors]),axis=0)
    steps=np.linalg.norm(np.diff(positions,axis=0),axis=1)
    turns=np.linalg.norm(np.diff(angles,axis=0),axis=1)
    accelerations=np.linalg.norm(np.diff(positions,n=2,axis=0),axis=1)
    if steps.max()>.09 or turns.max()>.06:
        raise RuntimeError(f'An abrupt camera move remains: {steps.max():.3f}, {turns.max():.3f}.')
    previously=None
    worst=(0.,0)
    most_flicker=0.
    for f in range(count):
        with Image.open(edit.plates[f]/f'{f:04}.jpg') as still:
            crop=np.asarray(still.convert('L').resize((90,160)),dtype=np.int16)
        if np.ptp(crop)<13:
            raise RuntimeError(f'Blank or flattened picture at frame {f}.')
        if previously is not None:
            value=float(np.abs(crop-previously).mean())
            worst=max(worst,(value,f))
            if steps[f-1]<.0002 and turns[f-1]<.0002:
                backdrop=np.abs(crop[:40,:]-previously[:40,:])
                most_flicker=max(most_flicker,float(backdrop.mean()))
            if value>23.:
                raise RuntimeError(f'A picture jump remains at frame {f} ({value:.2f} luma change).')
        previously=crop
    return {'max_camera_step':round(float(steps.max()),5),
            'max_camera_turn_radians':round(float(turns.max()),5),
            'max_camera_acceleration':round(float(accelerations.max()),5),
            'max_frame_luma_change':round(worst[0],4),'max_luma_change_frame':worst[1],
            'max_stationary_backdrop_luma_change':round(most_flicker,4),
            'assembled_pan_clearance':max(closed)}


def finish(edit):
    continuity=audit(edit)
    pending=WORK/'encoding.mp4'
    count=edit.plan['count']
    make_movie(edit,list(range(count)),SIZE,pending,sound(edit),software=True)
    verify(pending,SIZE,FPS,count)
    sync=check_voice_sync(pending,edit)
    integrated,peak=levels(measure(pending))
    report(integrated,peak)
    shots,clips=selections(edit.plan)
    encoded_review(pending,sorted({*shots,0,count-1}),WORK/'encoded-review.jpg',count)
    cover=38
    edit.render(cover,edit.cast([cover]).get(cover),cover=True).save(WORK/'cover.png')
    qa={'duration_sec':count/FPS,'frames':count,'fps':FPS,'resolution':SIZE,'mode':'A',
        'audio_lufs':integrated,'true_peak_dbtp':peak,'cover_frame':cover,'full_decode':'pass',
        'continuity':continuity,'encoded_voice_sync':sync,
        'canvas_character_frames':sum('hand' in a for a in edit.anchors.values()),
        'gpu':[json.loads((folder/'gpu.json').read_text(encoding='utf-8')) for folder in edit.folders]}
    (WORK/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    pending.replace(WORK/f'{SLUG}.mp4')
    print(WORK/f'{SLUG}.mp4',flush=True)


def deliver():
    qa=json.loads((WORK/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode']!='pass' or not 50<=qa['duration_sec']<=62:
        raise RuntimeError('The Mode A revision has not passed delivery verification.')
    root=Path('C:/clipping/The motion lab')
    paths=((WORK/f'{SLUG}.mp4',root/f'{SLUG}.mp4'),
           (WORK/'cover.png',root/'thumbnails'/f'{SLUG}.png'),
           (WORK/'captions.srt',root/'captions'/f'{SLUG}.srt'))
    for source,target in paths:
        if not source.is_file() or (target.exists() and file_hash(source)!=file_hash(target)):
            raise RuntimeError(f'Conflict in the channel folder: {target}')
    for source,target in paths:
        if not target.exists():
            staged=target.with_name(target.name+'.pending')
            shutil.copy2(source,staged)
            if file_hash(staged)!=file_hash(source):
                raise RuntimeError(f'Incomplete copy of {source}.')
            staged.replace(target)
    entry='## Why an Induction Stove Ignores One Pan (Mode A revision)'
    notes=root/'YouTube Publishing.md'
    if entry not in notes.read_text(encoding='utf-8-sig').splitlines():
        media=' · '.join(f'[{label}](<{p.as_posix()}>)'
                         for label,(_,p) in zip(('MP4','Cover','English captions'),paths))
        with notes.open('a',encoding='utf-8') as stream:
            stream.write(f'\n\n{entry}\n\n'
                'A choice between two pans turns a failed attempt to boil water into a test of how induction works. '
                'Follow the magnet, copper coil, and changing magnetic field through one kitchen set.\n\n'
                '#InductionCooking #Engineering #Physics #HowItWorks #MotionLAB\n\n'
                f'- {media}\n'
                f'- Mode A, {qa["duration_sec"]:.2f}s, 1080 × 1920 at 30 fps. '
                f'Cover at {qa["cover_frame"]/FPS:.2f}s. Editorial concept score {SHORTS["induction"]["score"]}/10.\n'
                f'- Original Blender animation, Canvas 2D hand cels, Kokoro narration and Foley. '
                f'Full decode passed. Audio at {qa["audio_lufs"]:.1f} LUFS and {qa["true_peak_dbtp"]:.1f} dBTP.\n'
                '- [Golden Temple lighting and camera reference](https://github.com/Leonxlnx/golden-temple/blob/main/docs/ARCHITECTURE.md)\n'
                '- [Anatomy cutaway and clearance reference](https://github.com/wheresryan22/anatomy)\n'
                '- [EPRI induction mechanism](https://restservice.epri.com/publicdownload/000000000001008976/0/Product)\n')
    print(paths[0][1],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('proof','proof-retake','frames','split','deliver'))
    args=parser.parse_args()
    if args.stage=='deliver':
        deliver()
    else:
        edit=Revision(args.stage)
        (proof if args.stage.startswith('proof') else finish)(edit)
