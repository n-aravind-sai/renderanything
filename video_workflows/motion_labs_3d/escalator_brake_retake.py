"""Finish the closer brake replay and leave time to see the stop."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image

from episodes import FPS, SIZE
from escalator_rail import ESCALATOR, brake_span
from escalator_rail_finish import ShortEdit
from mechanism_finish import (CYAN, GOLD, WHITE, check_voice_sync, contact_sheet, encoded_review,
                              file_hash, label, make_movie, text, verify)


HOLD_FRAMES = 23
FADE_FRAMES = 12


class BrakeEdit(ShortEdit):
    def __init__(self, proof):
        super().__init__(ESCALATOR,closeup='frames-closeup')
        self.brake_images=self.work/('proof-brake' if proof else 'frames-brake')
        self.brake_rows=json.loads((self.brake_images/'anchors.json').read_text(encoding='utf-8'))
        self.count=self.plan['count']+HOLD_FRAMES
        self.dark=Image.new('RGB',SIZE,'#19252b')

    def frame_picture(self,frame,cover):
        row=self.brake_rows.get(str(frame))
        if row and not cover:
            return self.plate(self.brake_images,frame),row
        return super().frame_picture(frame,cover)

    def graphics(self,draw,frame,info):
        if not info.get('brake_detail'):
            return super().graphics(draw,frame,info)
        if info['zoom']<.99:
            text(draw,'REPLAY',(800,455),34,WHITE)
        else:
            label(draw,'BRAKE PAD',(771,521),info['anchors']['pad'],GOLD)
            label(draw,'ROTOR',(266,707),info['anchors']['rotor'],CYAN)

    def render(self,frame,layer=None,cover=False):
        picture=super().render(min(frame,self.plan['count']-1),layer,cover)
        fade_start=self.count-FADE_FRAMES
        if frame>=fade_start:
            u=(frame-fade_start)/(FADE_FRAMES-1)
            return Image.blend(picture,self.dark,u*u*(3-2*u))
        return picture


def validate(edit):
    span=brake_span(edit.plan)
    rows=[edit.brake_rows[str(f)] for f in span]
    first_seated=next(f for f,row in zip(span,rows,strict=True) if row['pad_gap']==0)
    first_stopped=next(f for f,row in zip(span,rows,strict=True) if row['stopped'])
    stopped=edit.brake_rows[str(first_stopped)]['travel']
    if (rows[0]['pad_gap']<=.02 or edit.brake_rows[str(first_seated)]['zoom']<.99 or
            first_seated>=first_stopped or any(edit.brake_rows[str(f)]['travel']!=stopped
                                              for f in range(first_stopped,span.stop))):
        raise RuntimeError('The brake push-in does not show pad contact followed by a steady stop.')
    return span.start,first_seated,first_stopped


def review(edit):
    start,seated,stopped=validate(edit)
    contact_sheet(edit,[start-1,start,start+19,seated,stopped,edit.count-13],edit.work/'brake-review.jpg')
    make_movie(edit,range(start-10,edit.count),(360,640),edit.work/'brake-muted-proof.mp4',software=True)


def finish(edit):
    start,seated,stopped=validate(edit)
    source=edit.work/f'{edit.plan["slug"]}-close-up.mp4'
    output=edit.work/f'{edit.plan["slug"]}-brake-close-up.mp4'
    pending=edit.work/'encoding-brake.mp4'
    audio=edit.work/'brake-hold-audio.m4a'
    duration=f'{edit.count/FPS:.9f}'
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(source),'-map','0:a:0','-af',
                    f'apad=whole_dur={duration}','-t',duration,'-c:a','aac','-b:a','192k',str(audio)],check=True)
    make_movie(edit,range(edit.count),SIZE,pending,audio,software=True)
    verify(pending,SIZE,FPS,edit.count)
    sync=check_voice_sync(pending,edit)
    encoded_review(pending,[start-1,start,start+19,seated,stopped,edit.count-13,edit.count-1],
                   edit.work/'encoded-brake-review.jpg',edit.count)
    qa={'frames':edit.count,'push_in_frame':start,'pad_seated_frame':seated,'stopped_frame':stopped,
        'fade_frame':edit.count-FADE_FRAMES,'narration_sync':sync,'full_decode':'pass'}
    (edit.work/'qa-brake.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    pending.replace(output)
    return output,qa


def deliver(source,qa,destination):
    target=destination/source.name
    if not target.exists():
        pending=target.with_name(target.name+'.pending')
        shutil.copyfile(source,pending)
        pending.replace(target)
    if file_hash(source)!=file_hash(target):
        raise RuntimeError('The delivered brake revision does not match the verified render.')
    page=destination/'YouTube Publishing.md'
    before=page.read_bytes()
    newline=b'\r\n' if b'\r\n' in before else b'\n'
    line=(f'- [MP4 with brake close-up](<{target.as_posix()}>) · Brake push-in at '
          f'{qa["push_in_frame"]/FPS:.2f}s, then a hold and fade. {qa["frames"]/FPS:.2f}s total. '
          'Full decode and narration sync passed.').encode('utf-8')
    if line not in before:
        start=before.index(b'## Why the Teeth on an Escalator Move'+newline)
        at=before.index(b'- [MP4 with close-up]',start)
        pending=page.with_name(page.name+'.pending')
        pending.write_bytes(before[:at]+line+newline+before[at:])
        pending.replace(page)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('review','finish'))
    parser.add_argument('--destination',type=Path,default=Path('C:/clipping/The motion lab'))
    args=parser.parse_args()
    if args.stage=='review':
        review(BrakeEdit(proof=True))
    else:
        source,qa=finish(BrakeEdit(proof=False))
        deliver(source,qa,args.destination)
