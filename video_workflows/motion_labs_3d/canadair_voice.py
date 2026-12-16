"""Record the approved Canadair narration on the shared 30 fps clock."""

from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from episodes import FPS, ROOT
from voice import InferenceSession, Kokoro, SessionOptions, align, make_take, write_wav
from audio_vnext import Captions, VOICE, VOICE_RATE
from blueprint_audio import srt_time
from narration import transcribe


SLUG = 'this-plane-fills-its-tanks-without-a-pump'
TITLE = 'This Plane Fills Its Tanks Without a Pump'
WORK = ROOT / 'renders/previews/motion-lab-canadair'
BRIEF = ROOT / 'docs/drafts' / f'{SLUG}-script-approval.md'
BEATS = ('opening', 'up', 'cue', 'contact', 'fill', 'climb', 'loop')
SPF = VOICE_RATE // FPS


def prepare():
    lines = [row.split('|')[2].strip() for row in BRIEF.read_text(encoding='utf-8').splitlines()
             if row.startswith('| 0:')]
    if len(lines) != len(BEATS) or not lines[0].startswith('Why ') or not lines[-1].endswith('yourself'):
        raise ValueError('Canadair narration differs from the approved beat table.')
    WORK.mkdir(parents=True, exist_ok=True)
    original = WORK / 'continuous-take'
    original.mkdir(exist_ok=True)
    assets = Path('C:/Users/aravi/AppData/Local/RenderAnything/kokoro')
    options = SessionOptions()
    options.intra_op_num_threads = 4
    session = InferenceSession(str(assets / 'kokoro-v1.0.int8.onnx'), options,
                               providers=['CPUExecutionProvider'])
    engine = Kokoro.from_session(session, str(assets / 'voices-v1.0.bin'))
    bridge = lines[-1] + '. ' + lines[0]
    input_lines = [bridge, *lines[1:-1]]
    gaps = (.16, .32, .13, .15, .14, .23)
    beats = [dict(id=name, narration=line, min_visual_sec=0, pad_after_sec=gap, sfx_events=[])
             for name, line, gap in zip(BEATS, input_lines, gaps)]
    speed = .94
    take, signal = make_take(dict(beats=beats, audio=dict(voice=VOICE, speed=speed, tail_pad_sec=.23,
                                                         max_phrase_pause_sec=.47)), engine)
    write_wav(original / 'voice.wav', signal, VOICE_RATE)
    cache = Path.home() / '.cache/huggingface/hub/models--Systran--faster-whisper-small.en/snapshots'
    model = next((str(path) for path in cache.glob('*') if (path / 'model.bin').is_file()), 'small.en')
    heard = transcribe(original / 'voice.wav', FPS, model)
    normalized = []
    for word in heard:
        if word.text == ',000' and normalized and normalized[-1].text == '6':
            normalized[-1] = replace(normalized[-1], text='six')
            normalized.append(replace(word, text='thousand'))
        elif word.text == '6,000':
            middle = max(word.start + 1, (word.start + word.end) // 2)
            normalized.extend((replace(word, text='six', end=middle),
                               replace(word, text='thousand', start=middle)))
        elif word.text.lower() == 'line' and normalized and normalized[-1].text.lower() == 'water':
            normalized[-1] = replace(normalized[-1], text='waterline', end=word.end)
        else:
            normalized.append(word)
    aligned, edits = align(take, original, model, heard=normalized)
    prefix = len(lines[-1].split())
    marker = aligned.words[prefix]
    if marker.text.lower() != 'why':
        raise ValueError(f'Expected the opening question at the seam, got {marker.text}.')
    estimate = marker.start * SPF
    first = max(aligned.words[prefix - 1].end * SPF, estimate - int(.075 * VOICE_RATE))
    first = min(first, estimate)
    split = min(range(first, estimate + SPF // 2, 12),
                key=lambda at: np.mean(signal[at - 32:at + 32] ** 2) + 1e-7 * abs(at - estimate))
    count = take['count']
    waveform = np.concatenate((signal[split:], signal[:split]))
    write_wav(WORK / 'voice.wav', waveform, VOICE_RATE)
    write_wav(WORK / 'loop-audition.wav', np.concatenate((waveform[-3 * VOICE_RATE:], waveform[:5 * VOICE_RATE])), VOICE_RATE)
    bounds = [0, *(round(b['frame'] - split / SPF) for b in take['beats'][1:]),
              round((len(signal) - split) / SPF), count]
    words = []
    for index in [*range(prefix, len(aligned.words)), *range(prefix)]:
        word = aligned.words[index]
        offset = -split / SPF + (count if index < prefix else 0)
        words.append(replace(word, text=word.text.rstrip('.') if index == prefix - 1 else word.text,
                             start=max(0, round(word.start + offset)), end=min(count, round(word.end + offset))))
    if ' '.join(w.text for w in words) != ' '.join(lines):
        raise ValueError('Voiced words differ from the approved narration.')
    cues = dict(hull_touch=39, scoop_start=bounds[3]-11, scoop_wet=bounds[3]+16,
                full=bounds[5]+9, wide_exit=bounds[5]+43)
    cues['wide_exit'] = min(cues['wide_exit'], bounds[6]-2)
    plan = dict(title=TITLE, duration=count / FPS, count=count, voice=VOICE, speed=speed, events=cues,
                split_sample=split, alignment_edit_groups=edits,
                beats=[dict(id=name, narration=line, frame=a, stop=b)
                       for name, line, a, b in zip(BEATS, lines, bounds, bounds[1:])])
    if not 20 < plan['duration'] <= 35:
        raise ValueError('Narration and proof must fit within the approved Short limit.')
    pages = Captions(words, plan).pages
    (WORK / 'captions.srt').write_text('\n\n'.join(
        f'{i}\n{srt_time(p[0].start)} --> {srt_time(p[-1].end)}\n' + ' '.join(w.text for w in p)
        for i, p in enumerate(pages, 1)) + '\n', encoding='utf-8')
    (WORK / 'words.json').write_text(json.dumps([dict(word=w.text, start=w.start, end=w.end)
                                                 for w in words], indent=2), encoding='utf-8')
    (WORK / 'timing.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    print(plan['duration'], dict(zip(BEATS, bounds)), flush=True)


if __name__ == '__main__':
    prepare()
