"""Produce the approved Union Square platform-gap Short."""

import argparse
import json
import shutil
import subprocess
import sys
import time
import wave

from episodes import FPS, ROOT

KEY = 'subway-gap'
WORK = ROOT / 'renders/previews/motion-lab-subway-gap' / KEY
TITLE = 'Why Two Doors on the Same Subway Car Have Different Gaps'
SLUG = 'why-two-doors-on-the-same-subway-car-have-different-gaps'
COVER = 'SAME TRAIN.\nDIFFERENT GAPS.'
SHOTS = (
    ('opening', 'Same car. At this door, you have to step a lot farther.',
     'Show both gaps beside the stopped car in one steep overhead view.'),
    ('geometry', 'The side of the car is straight. Here at Union Square, the platform curves away from it.',
     'Follow the straight sill and the curved yellow edge, then settle on the middle doorway.'),
    ('slide', 'After the train stops, a steel plate slides out of the platform.',
     'Expose the guide at one end and keep a fixed side view of the sliding plate and doorway.'),
    ('proof', 'Watch the yellow edge. It comes right up to the middle door.',
     'Slow the plate near the sill, open the door, hold the crossing, then close and retract into the loop.'),
)
MARKS = {
    'curve': ('geometry', 'the platform curves'),
    'slide': ('slide', 'slides out'),
    'watch': ('proof', 'watch the yellow edge'),
    'sill': ('proof', 'middle door'),
}


def phrase_captions():
    from blueprint_audio import srt_time

    phrases=(
        'Same car.', 'At this door,', 'you have to step', 'a lot farther.',
        'The side of the car', 'is straight.', 'Here at Union Square,',
        'the platform', 'curves away from it.',
        'After the train stops,', 'a steel plate', 'slides out of the platform.',
        'Watch the yellow edge.', 'It comes right up', 'to the middle door.',
    )
    words=json.loads((WORK/'words.json').read_text(encoding='utf-8'))
    if ' '.join(phrases)!=' '.join(item['word'] for item in words):
        raise RuntimeError('The caption phrases must match the locked take.')
    pages=[]
    index=0
    for phrase in phrases:
        end=index+len(phrase.split())
        first=srt_time(round(words[index]['start']*FPS))
        last=srt_time(round(words[end-1]['end']*FPS))
        pages.append(f'{len(pages)+1}\n{first} --> {last}\n{phrase}')
        index=end
    (WORK/'captions.srt').write_text('\n\n'.join(pages)+'\n',encoding='utf-8')


def prepare():
    from induction_mode_a import record_mode_a

    path=WORK/'timing.json'
    if not path.exists():
        record_mode_a(WORK,TITLE,SLUG,COVER,SHOTS,MARKS,(.95,1.75,4.5,8.0))
    plan=json.loads(path.read_text(encoding='utf-8'))
    frames=max(31*FPS,plan['count'],plan['events']['sill']+244)
    if frames>35*FPS:
        raise RuntimeError('The recorded take leaves inadequate room for the hold and loop within 35 seconds.')
    if not plan.get('picture_events'):
        audio=WORK/'voice.wav'
        with wave.open(str(audio),'rb') as source:
            params=source.getparams()
            samples=source.readframes(params.nframes)
        pad=round(params.framerate*frames/FPS)-params.nframes
        pending=audio.with_suffix('.pending.wav')
        with wave.open(str(pending),'wb') as target:
            target.setparams(params)
            target.writeframes(samples+bytes(pad*params.sampwidth*params.nchannels))
        pending.replace(audio)
        plan['count']=plan['beats'][-1]['stop']=frames
        plan['duration']=frames/FPS
        stop=plan['events']['sill']+15
        plan['picture_events']={
            'contact':stop,'door_open':stop+28,
            'hold_end':frames-124,'door_shut':frames-99,
            'plate_reset':frames-57,'last':frames-1,
        }
        if plan['picture_events']['hold_end']-plan['picture_events']['door_open']<2*FPS:
            raise RuntimeError('The finished doorway needs a two-second settled hold.')
        path.write_text(json.dumps(plan,indent=2,ensure_ascii=False),encoding='utf-8')
    phrase_captions()
    print(f'Picture and natural-paced voice budget {plan["count"]/FPS:.2f}s',flush=True)


def selection(plan, stills):
    event=plan['events']
    picture=plan['picture_events']
    count=plan['count']
    spots={0,23,59,76,event['curve'],event['slide'],event['watch'],*picture.values()}
    if stills:
        return sorted(spots)
    return sorted({*range(0,count,4),*range(0,60),*range(picture['contact']-12,picture['contact']+10),
                   *range(count-18,count),*spots})


def render_frames(run,plan):
    """Reuse full-resolution picture in the three perfectly still holds."""
    events=plan['events']
    picture=plan['picture_events']
    holds=((116,events['curve']+19),
           (plan['beats'][2]['frame'],events['slide']-7),
           (picture['door_open'],picture['hold_end']))
    run(KEY,'frames',[start for start,_ in holds])
    folder=WORK/'frames'
    checkpoints=folder/'anchors.json'
    anchors=json.loads(checkpoints.read_text(encoding='utf-8'))
    repeated=0
    for start,stop in holds:
        for frame in range(start+1,stop+1):
            target=folder/f'{frame:04}.jpg'
            if target.is_file() and str(frame) in anchors:
                continue
            staged=target.with_suffix('.pending')
            shutil.copyfile(folder/f'{start:04}.jpg',staged)
            staged.replace(target)
            anchors[str(frame)]=anchors[str(start)]
            repeated+=1
    if repeated:
        pending=checkpoints.with_suffix('.pending')
        pending.write_text(json.dumps(anchors,separators=(',',':')),encoding='utf-8')
        pending.replace(checkpoints)
        print(f'Reused {repeated} identical picture frames across settled holds.',flush=True)
    while run(KEY,'frames',frame_limit=42):
        time.sleep(2)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('prepare','stills','stills-retake','stills-lighting','proof',
                                          'proof-retake','proof-final','frames','finish','deliver',
                                          'review-proof','review-proof-retake','review-proof-final'))
    stage=parser.parse_args().stage
    if stage=='prepare':
        prepare()
    elif stage in ('frames','proof','proof-retake','proof-final') or stage.startswith('stills'):
        from mechanism_render import run

        plan=json.loads((WORK/'timing.json').read_text(encoding='utf-8'))
        if stage=='frames':
            render_frames(run,plan)
        else:
            stills=stage.startswith('stills')
            run(KEY,stage,selection(plan,stills))
            if not stills:
                subprocess.run([sys.executable,'-u',__file__,f'review-{stage}'],check=True)
    else:
        from subway_gap_finish import assemble, deliver

        if stage=='deliver':
            deliver()
        else:
            assemble('frames' if stage=='finish' else stage.removeprefix('review-'))


if __name__=='__main__':
    main()
