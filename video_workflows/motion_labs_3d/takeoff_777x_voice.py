"""Record and align the approved 777X narration on one looping frame clock."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
import wave

import numpy as np

from episodes import FPS, ROOT
from voice import InferenceSession, Kokoro, SessionOptions, align, default_voice_assets, make_take, write_wav
from audio_vnext import Captions, VOICE_RATE
from blueprint_audio import srt_time


SLUG = 'why-the-777x-pivots-on-its-last-pair-of-wheels'
TITLE = 'Why the 777X Pivots on Its Last Pair of Wheels'
WORK = ROOT / 'renders/previews/motion-lab-777x'
BRIEF = ROOT / 'docs/drafts' / f'{SLUG}-script-approval.md'
BEATS = ('opening', 'cutaway', 'contact', 'proof', 'loop')


def prepare():
    lines = [row.split('|')[2].strip() for row in BRIEF.read_text(encoding='utf-8').splitlines()
             if row.startswith('| 0:')]
    if len(lines) != 5 or not lines[0].startswith('You can see') or not lines[-1].endswith('and'):
        raise ValueError('Unexpected 777X narration in the approved beat table.')
    opening = lines[0].replace('777', 'triple seven')
    recording = [lines[-1] + ' ' + opening[0].lower() + opening[1:], *lines[1:-1]]
    assets = Path(default_voice_assets())
    if not (assets/'kokoro-v1.0.int8.onnx').is_file():
        assets = Path.home()/'AppData/Local/RenderAnything/kokoro'
    options = SessionOptions()
    options.intra_op_num_threads = 3
    session = InferenceSession(str(assets/'kokoro-v1.0.int8.onnx'), options, providers=['CPUExecutionProvider'])
    engine = Kokoro.from_session(session, str(assets/'voices-v1.0.bin'))
    beats = [dict(id=key, narration=line, min_visual_sec=0, pad_after_sec=gap, sfx_events=[])
             for key, line, gap in zip(BEATS, recording, (.13, .14, .34, .15))]

    candidates = []
    for speed in (1.0, .93, .89, .86):
        take, samples = make_take(dict(beats=beats, audio={
            'speed': speed, 'tail_pad_sec': .14, 'max_phrase_pause_sec': .42}), engine)
        folder = WORK / 'audio-auditions'
        folder.mkdir(parents=True, exist_ok=True)
        write_wav(folder/f'voice-{speed:.2f}.wav', samples, VOICE_RATE)
        candidates.append((take, samples, speed))
        print(f'Voice audition {speed:.2f}: {take["duration"]:.2f}s', flush=True)

    take, samples, speed = min(candidates, key=lambda item: abs(item[0]['duration'] - 27.3))
    if take['count'] > 35 * FPS:
        raise ValueError('Approved take and loop exceed the Short limit.')
    folder = WORK/'continuous-take'
    folder.mkdir(exist_ok=True)
    write_wav(folder/'voice.wav', samples, VOICE_RATE)
    aligned, corrections = align(take, folder, 'small.en')
    lead_count = len(lines[-1].split())
    if aligned.words[lead_count].text.lower() != 'you':
        raise ValueError('Alignment could not locate the start of the loop sentence.')
    spf = VOICE_RATE // FPS
    approx = aligned.words[lead_count].start * spf
    left = max(round(aligned.words[lead_count-1].start * spf), approx - int(.10 * VOICE_RATE))
    right = min(round(aligned.words[lead_count+1].start * spf), approx + int(.035 * VOICE_RATE))
    choices = range(int(left), int(right), 16)
    split = min(choices, key=lambda at: np.mean(samples[at-64:at+64] ** 2) + 4e-5*((at-approx)/spf)**2)
    rotated = np.concatenate((samples[split:], samples[:split]))
    assert rotated[-1] == samples[split-1] and rotated[0] == samples[split]
    write_wav(WORK/'voice.wav', rotated, VOICE_RATE)
    write_wav(WORK/'narration-loop-check.wav',
              np.concatenate((rotated[-VOICE_RATE*2:], rotated[:VOICE_RATE*2])), VOICE_RATE)

    count = take['count']
    bounds = [0, *(round(b['frame'] - split/spf) for b in take['beats'][1:]),
              round((len(samples) - split)/spf), count]
    plan = dict(title=TITLE, count=count, duration=count/FPS, split_sample=split,
                voice_speed=speed, whisper_edit_groups=corrections,
                beats=[dict(id=key, narration=line, frame=a, stop=b)
                       for key, line, a, b in zip(BEATS, lines, bounds, bounds[1:])])
    words = []
    for index in [*range(lead_count, len(aligned.words)), *range(lead_count)]:
        item = aligned.words[index]
        offset = -split/spf + (count if index < lead_count else 0)
        words.append(replace(item, text='You' if index == lead_count else item.text,
                             start=max(0, round(item.start + offset)), end=min(count, round(item.end + offset))))
    rendered = ' '.join(item.text for item in words)
    if rendered != ' '.join(lines).replace('777', 'triple seven'):
        raise RuntimeError(f'Narration alignment differs from the approved words: {rendered}')
    for index, item in enumerate(words[:-1]):
        if item.text != 'triple' or not words[index+1].text.startswith('seven'):
            continue
        next_word = words[index+1]
        words[index:index+2] = [replace(item, text=next_word.text.replace('seven', '777', 1), end=next_word.end)]
        break
    pages = Captions(words, plan).pages
    (WORK/'captions.srt').write_text('\n\n'.join(
        f'{i}\n{srt_time(p[0].start)} --> {srt_time(p[-1].end)}\n' + ' '.join(w.text for w in p)
        for i, p in enumerate(pages, 1))+'\n', encoding='utf-8')
    (WORK/'words.json').write_text(json.dumps([
        dict(word=w.text, start=w.start/FPS, end=w.end/FPS) for w in words], indent=2), encoding='utf-8')
    (WORK/'timing.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    print(f'Locked {plan["duration"]:.2f}s, {speed:.2f} voice, speaking across sample {split}.', flush=True)


def rephase(seconds):
    """Move a reviewed phonetic boundary without changing the locked picture frame clock."""
    plan_path = WORK/'timing.json'
    words_path = WORK/'words.json'
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    words = json.loads(words_path.read_text(encoding='utf-8'))
    split = round(seconds*VOICE_RATE)
    difference = (split-plan['split_sample'])/VOICE_RATE
    if not difference:
        return
    if abs(difference) > .2:
        raise ValueError('This adjustment is limited to the local loop splice.')
    with wave.open(str(WORK/'continuous-take'/'voice.wav')) as original:
        parameters = original.getparams()
        assert parameters.nchannels == 1 and parameters.sampwidth == 2 and parameters.framerate == VOICE_RATE
        raw = original.readframes(parameters.nframes)
    boundary = split*parameters.sampwidth
    rotated = raw[boundary:]+raw[:boundary]
    for output, data in [('voice.wav',rotated),
                         ('narration-loop-check.wav',rotated[-4*VOICE_RATE:]+rotated[:4*VOICE_RATE])]:
        with wave.open(str(WORK/output),'wb') as writer:
            writer.setparams(parameters)
            writer.writeframes(data)
    for word in words:
        word['start'] = max(0,word['start']-difference)
        word['end'] = max(word['start'],word['end']-difference)
    words[-1]['end'] = plan['duration']
    words_path.write_text(json.dumps(words,indent=2),encoding='utf-8')
    pages = []
    current = []
    for word in words:
        if current and (len(current)>=4 or current[-1]['word'].endswith(('.', '?'))
                        or word['start']-current[-1]['end']>.24):
            pages.append(current)
            current = []
        current.append(word)
    pages.append(current)
    (WORK/'captions.srt').write_text('\n\n'.join(
        f'{i}\n{srt_time(round(p[0]["start"]*FPS))} --> {srt_time(round(p[-1]["end"]*FPS))}\n'
        + ' '.join(w['word'] for w in p) for i,p in enumerate(pages,1))+'\n',encoding='utf-8')
    plan['split_sample'] = split
    plan['loop_boundary_adjustment_s'] = difference
    plan_path.write_text(json.dumps(plan,indent=2),encoding='utf-8')
    print(f'Confirmed loop splice at {seconds:.3f}s. The picture frame clock is unchanged.',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--loop-at',type=float)
    splice = parser.parse_args().loop_at
    prepare() if splice is None else rephase(splice)
