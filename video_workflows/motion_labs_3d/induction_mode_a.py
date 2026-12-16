"""Locked Mode A induction story and its word-timed production cues."""

import json
from pathlib import Path
import re

from mechanism_batch import FPS, SHORTS, WORK as BATCH_WORK


KEY='induction-mode-a-final'
WORK=BATCH_WORK/KEY
SLUG='why-an-induction-stove-ignores-one-pan-mode-a'
TITLE=SHORTS['induction']['title']
SHOTS=(
    ('hook', 'He turns the stove all the way up. It blinks at him. And the thing that gets dinner going is right there on the fridge.',
     'Open on a finger tapping the control. The pan detection display blinks beside the still water in the aluminum pan.'),
    ('test', 'He takes a fridge magnet and tries it on the bottom of his aluminum pan. It drops. On the steel pan, it snaps into place. So he swaps pans.',
     'Follow the hand to both cold pan bases. Hold the drop and click, then glide back with the steel pan onto the original burner.'),
    ('reveal', 'Under the glass, a copper coil makes a changing magnetic field. With the steel pan in place, that field drives loops of electric current through its base. The metal’s resistance turns that current into heat.',
     'Keep the pan registered as the camera lowers and the front of the cooktop opens. Show the field and then currents and heat in the steel base.'),
    ('proof', 'Look where the bubbles start. Right at the bottom. Same burner, same amount of water, and this time it boils. If you’re checking a pan at home, try a magnet on the cold base. A firm stick is a good sign.',
     'Show the bubbles rising from the steel base. Return to the original fully assembled burner angle, then hold the boil while the magnet tip plays.'),
)

MARKS={
    'blink':('hook','blinks at him'),
    'press':('hook','all the way up'),
    'magnet_al':('test','bottom of his aluminum pan'),
    'drop':('test','it drops'),
    'magnet_steel':('test','steel pan'),
    'click':('test','snaps into place'),
    'swap':('test','swaps pans'),
    'coil':('reveal','copper coil'),
    'field':('reveal','changing magnetic field'),
    'current':('reveal','drives loops'),
    'heat':('reveal','resistance turns'),
    'boil':('proof','bubbles start'),
    'whole':('proof','same burner'),
    'tip':('proof','if you’re checking'),
}


def record_mode_a(work,title,slug,cover,shots,marks,holds,speed=1.0,*,aligner=None):
    from voice import (InferenceSession, Kokoro, SessionOptions, VOICE_RATE, align,
                       check_silence, default_voice_assets, make_take, write_wav)
    from blueprint_audio import srt_time

    work.mkdir(parents=True,exist_ok=True)
    assets=Path(default_voice_assets())
    if not assets.is_dir():
        assets=Path.home()/'AppData/Local/RenderAnything/kokoro'
    options=SessionOptions()
    options.intra_op_num_threads=4
    session=InferenceSession(str(assets/'kokoro-v1.0.int8.onnx'),options,
                             providers=['CPUExecutionProvider'])
    synth=Kokoro.from_session(session,str(assets/'voices-v1.0.bin'))
    beats=[dict(id=name,narration=line,action=action,min_visual_sec=0,sfx_events=[],
                allow_pause=True,pad_after_sec=hold)
           for (name,line,action),hold in zip(shots,holds,strict=True)]
    story={'title':title,'slug':slug,'cover':cover,'beats':beats,
           'audio':{'speed':speed,'tail_pad_sec':.04}}
    plan,signal=make_take(story,synth)
    print(f'Locked take {plan["duration"]:.2f}s',flush=True)
    plan['tail_silence_sec']=check_silence(plan,signal)
    write_wav(work/'voice.wav',signal,VOICE_RATE)
    aligned,changes=(aligner or align)(plan,work,'small.en')
    plan['whisper_edit_groups']=changes
    words=aligned.words
    if ' '.join(w.text for w in words)!=' '.join(b['narration'] for b in beats):
        raise RuntimeError('The Mode A narration must match its approval.')
    pages=[]
    def normal(s):
        return re.findall(r'[a-z]+',s.casefold())
    plan['events']={}
    for beat in plan['beats']:
        within=[w for w in words if beat['frame']<=w.start<beat['stop']]
        page=[]
        for w in within:
            if page and (len(' '.join(v.text for v in page))+len(w.text)>25 or
                         page[-1].text.endswith(('.','?','!')) or len(page)>=4 or
                         w.start-page[-1].end>=9):
                pages.append(page)
                page=[]
            page.append(w)
        if page:
            pages.append(page)
        strings=[v for w in within for v in normal(w.text)]
        starts=[w.start for w in within for _ in normal(w.text)]
        for label,(section,phrase) in marks.items():
            if section!=beat['id']:
                continue
            parts=normal(phrase)
            at=next(i for i in range(len(strings)-len(parts)+1) if strings[i:i+len(parts)]==parts)
            plan['events'][label]=starts[at]
    (work/'captions.srt').write_text('\n\n'.join(
        f'{i}\n{srt_time(p[0].start)} --> {srt_time(p[-1].end)}\n'+' '.join(w.text for w in p)
        for i,p in enumerate(pages,1))+'\n',encoding='utf-8')
    (work/'timing.json').write_text(json.dumps(plan,indent=2,ensure_ascii=False),encoding='utf-8')
    print(plan['duration'],[(b['id'],b['frame'],b['stop']) for b in plan['beats']],plan['events'],flush=True)


if __name__=='__main__':
    record_mode_a(WORK,TITLE,SLUG,'WHY THIS PAN\nWON’T HEAT',SHOTS,MARKS,(1.55,1.60,1.52,.04),speed=.85)
