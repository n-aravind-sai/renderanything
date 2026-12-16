"""Record the approved CatchNet narration and rotate the continuous loop sentence."""

import json
from pathlib import Path

import numpy as np

from episodes import FPS, ROOT


WORK = ROOT / 'renders/previews/motion-lab-catchnet'
APPROVAL = ROOT / 'docs/drafts/how-a-cable-net-stops-a-runaway-truck-script-approval.md'
TITLE = 'How a Cable Net Stops a Runaway Truck'
SLUG = 'how-a-cable-net-stops-a-runaway-truck'
IDS = ('opening', 'box', 'pins', 'force', 'proof', 'loop')


def approval_lines():
    rows = [line.split('|')[2].strip() for line in APPROVAL.read_text(encoding='utf-8').splitlines()
            if line.startswith('| 0:')]
    if len(rows) != len(IDS) or not rows[0].startswith('The brakes fail.'):
        raise ValueError('The CatchNet approval table has changed.')
    return rows


def prepare():
    from dataclasses import replace
    from voice import InferenceSession, Kokoro, SessionOptions, align, default_voice_assets, make_take, write_wav
    from audio_vnext import Captions, VOICE_RATE
    from blueprint_audio import srt_time

    samples_per_frame = VOICE_RATE // FPS

    lines = approval_lines()
    script = [lines[-1] + ' ' + lines[0][0].lower() + lines[0][1:], *lines[1:-1]]
    WORK.mkdir(parents=True, exist_ok=True)
    assets = Path(default_voice_assets())
    if not (assets/'kokoro-v1.0.int8.onnx').is_file():
        assets = Path.home()/'AppData/Local/RenderAnything/kokoro'
    options = SessionOptions()
    options.intra_op_num_threads = 4
    session = InferenceSession(str(assets/'kokoro-v1.0.int8.onnx'), options, providers=['CPUExecutionProvider'])
    engine = Kokoro.from_session(session, str(assets/'voices-v1.0.bin'))
    beats = [dict(id=key, narration=line, min_visual_sec=0, pad_after_sec=.07, sfx_events=[])
             for key, line in zip(IDS, script)]
    speed = 1.0
    source, pcm = make_take(dict(beats=beats, audio={'speed': speed, 'tail_pad_sec': .38,
                                                    'max_phrase_pause_sec': .28}), engine)
    if source['count'] > 35 * FPS:
        raise ValueError(f'The natural-paced narration exceeds 35.00 seconds ({source["duration"]:.2f}).')

    original = WORK/'continuous-take'
    original.mkdir(exist_ok=True)
    write_wav(original/'voice.wav', pcm, VOICE_RATE)
    aligned, corrections = align(source, original, 'small.en')
    n = len(lines[-1].split())
    marker = aligned.words[n]
    assert marker.text.lower() == 'the'
    guess = marker.start * samples_per_frame
    low = max(aligned.words[n - 1].start * samples_per_frame, guess - int(.10 * VOICE_RATE))
    high = min(aligned.words[n + 1].start * samples_per_frame, guess + int(.035 * VOICE_RATE))
    # Choose the lowest speech energy close to the aligned word boundary.
    candidates = np.arange(low, high, 24)
    cost = [np.mean(pcm[i-72:i+72] ** 2) + 4e-5 * ((i-guess)/samples_per_frame)**2 for i in candidates]
    split = int(candidates[int(np.argmin(cost))])
    samples = np.concatenate((pcm[split:], pcm[:split]))
    assert len(samples) == source['count'] * samples_per_frame and samples[-1] == pcm[split - 1]
    write_wav(WORK/'voice.wav', samples, VOICE_RATE)

    ends = [0, *(round(b['frame'] - split / samples_per_frame) for b in source['beats'][1:]),
            round((len(pcm) - split) / samples_per_frame), source['count']]
    plan = dict(title=TITLE, count=source['count'], duration=source['duration'], split_sample=split,
                voice_speed=speed, whisper_edit_groups=corrections,
                beats=[dict(id=key, narration=line, frame=a, stop=b)
                       for key, line, a, b in zip(IDS, lines, ends, ends[1:])])
    words = []
    for old_index in [*range(n, len(aligned.words)), *range(n)]:
        item = aligned.words[old_index]
        offset = -split / samples_per_frame + (source['count'] if old_index < n else 0)
        text = 'The' if old_index == n else item.text
        words.append(replace(item, text=text, start=max(0, round(item.start + offset)),
                             end=min(source['count'], round(item.end + offset))))
    assert ' '.join(w.text for w in words) == ' '.join(lines)
    pages = Captions(words, plan).pages
    (WORK/'captions.srt').write_text('\n\n'.join(
        f'{i}\n{srt_time(p[0].start)} --> {srt_time(p[-1].end)}\n' + ' '.join(w.text for w in p)
        for i, p in enumerate(pages, 1))+'\n', encoding='utf-8')
    (WORK/'words.json').write_text(json.dumps([
        dict(word=w.text, start=w.start / FPS, end=w.end / FPS) for w in words], indent=2), encoding='utf-8')
    (WORK/'timing.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    print(f'{plan["duration"]:.2f} s at native voice setting {speed}; sample-contiguous loop at {split}',
          [(b['id'], b['frame']) for b in plan['beats']], flush=True)


if __name__ == '__main__':
    prepare()
