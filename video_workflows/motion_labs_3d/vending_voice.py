"""Record and align the approved vending-machine lines on the episode frame clock."""

import json
import re
from pathlib import Path

import numpy as np

from canadair_voice import FPS, ROOT, InferenceSession, Kokoro, SessionOptions, align, make_take, write_wav
from audio_vnext import VOICE, VOICE_RATE


TITLE = 'Why This Vending Machine Gives the Bag One More Push'
SLUG = 'why-this-vending-machine-gives-the-bag-one-more-push'
WORK = ROOT / 'renders/previews/motion-lab-vending'
BRIEF = ROOT / 'docs/drafts' / f'{SLUG}-script-approval.md'
IDS = ('opening', 'turn', 'hang', 'sensor', 'replay', 'jog', 'drop')
EVENTS = dict(first_motion=124, first_contact=256, sensor=378, repeat_motion=522,
              witness=625, jog=737, release=814, beam=870, land=907, loop=940)


def prepare():
    brief = BRIEF.read_text(encoding='utf-8')
    rows = re.findall(r'^\| 0:(\d+(?:\.\d+)?)–0:(\d+(?:\.\d+)?) \| (.+?) \|', brief, re.M)
    assert len(rows) == 8 and rows[-1][2] == '*Silent hold.*'
    beats = []
    for name, (start, end, line) in zip(IDS, rows):
        beats.append(dict(id=name, narration=line, min_visual_sec=0, pad_after_sec=.09,
                          frame=round(float(start)*FPS), stop=round(float(end)*FPS)))
    assert sum(len(beat['narration'].split()) for beat in beats) == 65
    opts = SessionOptions()
    opts.intra_op_num_threads = 4
    assets = Path.home() / 'AppData/Local/RenderAnything/kokoro'
    session = InferenceSession(str(assets/'kokoro-v1.0.int8.onnx'), opts, providers=['CPUExecutionProvider'])
    engine = Kokoro.from_session(session, str(assets/'voices-v1.0.bin'))
    count = round(float(rows[-1][1])*FPS)
    spf = VOICE_RATE // FPS
    signal = np.zeros(count*spf, dtype=np.float32)
    for beat in beats:
        take, spoken = make_take(dict(beats=[dict(beat)], audio=dict(voice=VOICE, speed=1.0)), engine)
        duration = round(take['beats'][0]['voice_end']*spf)
        start = beat['frame']*spf + round(.055*VOICE_RATE)
        end = start+duration
        if end > beat['stop']*spf:
            raise ValueError(f"Native-speed {beat['id']} ends at {end/VOICE_RATE:.2f}s")
        signal[start:end] = spoken[:duration]
        beat['voice_end'] = end/spf
    WORK.mkdir(parents=True, exist_ok=True)
    write_wav(WORK/'voice.wav', signal, VOICE_RATE)
    plan = dict(title=TITLE, duration=count/FPS, count=count, beats=beats, events=EVENTS,
                voice=VOICE, speed=1.0)
    cache = Path.home()/'.cache/huggingface/hub/models--Systran--faster-whisper-small.en/snapshots'
    model = next(str(path) for path in cache.glob('*') if (path/'model.bin').is_file())
    captions, edits = align(plan, WORK, model)
    assert ' '.join(word.text for word in captions.words) == ' '.join(b['narration'] for b in beats)
    plan['alignment_edit_groups'] = edits
    (WORK/'timing.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    print([(beat['id'], round(beat['voice_end']/FPS, 2)) for beat in beats], flush=True)


if __name__ == '__main__':
    prepare()
