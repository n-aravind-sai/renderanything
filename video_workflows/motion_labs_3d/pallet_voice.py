"""Record, align, and mix the approved Pallet Jack Short."""

import json
from pathlib import Path

import numpy as np

from canadair_voice import FPS, ROOT, InferenceSession, Kokoro, SessionOptions, align, make_take, write_wav
from audio_vnext import VOICE, VOICE_RATE
from blueprint_audio import srt_time
from channel_audio import RATE, build_mix


SLUG = 'why-this-pallet-jack-has-a-tiny-front-wheel'
WORK = ROOT / 'deliverables' / 'pallet-jack-raea'
BEATS = ('opening', 'problem', 'consequence', 'fix', 'proof', 'payoff')


def warehouse_ambience(path, duration):
    count = round(duration * RATE)
    rng = np.random.default_rng(8815)
    hz = np.fft.rfftfreq(count, 1 / RATE)
    air = np.fft.irfft(np.fft.rfft(rng.normal(size=count)) * hz / (hz + 75) * np.exp(-(hz / 950) ** 2), n=count)
    clock = np.arange(count) / count
    hum = .002 * np.sin(2 * np.pi * round(117 * duration) * clock)
    air *= .007 / air.std()
    stereo = np.column_stack((air + hum, .88 * air + .91 * hum + .12 * np.roll(air, 155)))
    write_wav(path, stereo, RATE)


def mix_picture():
    out = WORK / 'out'
    path = WORK / 'assets/timing.json'
    timing = json.loads(path.read_text(encoding='utf-8'))
    starts = timing['starts']
    events = dict(open_hit=30, control_hit=starts['consequence'] + 33,
                  roller_touch=starts['fix'] + 94, load_cross=starts['proof'] + 151,
                  loop=timing['frames'] - 28)
    timing['events'] = events
    path.write_text(json.dumps(timing, indent=2) + '\n', encoding='utf-8')
    cues = [dict(id=cue, seconds=frame / FPS, gain_db=gain) for cue, frame, gain in (
        ('bass-rumble-short', 4, -22), ('impact-heavy-firm', events['open_hit'], -8),
        ('bass-rumble-short', starts['consequence'] + 3, -22),
        ('impact-heavy-firm', events['control_hit'], -8),
        ('foley-wood-touch', events['roller_touch'], -7),
        ('foley-plastic-slide', starts['proof'] + 85, -14),
        ('impact-light-firm', events['load_cross'], -7),
        ('foley-wood-touch', starts['proof'] + 170, -12))]
    duration = timing['frames'] / FPS
    ambience = out / 'warehouse-room-tone.wav'
    warehouse_ambience(ambience, duration)
    build_mix(out / 'voice.wav', cues, duration, out, ambience=ambience)
    print(starts, events, timing['frames'], flush=True)


def prepare():
    brief = ROOT / 'docs/drafts' / f'{SLUG}-script-approval.md'
    rows = [row.split('|')[2].strip() for row in brief.read_text(encoding='utf-8').splitlines()
            if row.startswith(('| Opening |', '| Problem |', '| Consequence |', '| Fix and part name |',
                               '| Matched proof |', '| Payoff and loop |'))]
    if len(rows) != len(BEATS) or rows[0] != 'Why does this little board stop a whole pallet jack?':
        raise ValueError('Narration needs to match the approved opening B and five remaining beats.')
    assets = WORK / 'assets'
    out = WORK / 'out'
    assets.mkdir(parents=True, exist_ok=True)
    out.mkdir(exist_ok=True)
    store = Path.home() / 'AppData/Local/RenderAnything/kokoro'
    options = SessionOptions()
    options.intra_op_num_threads = 4
    session = InferenceSession(str(store / 'kokoro-v1.0.int8.onnx'), options, providers=['CPUExecutionProvider'])
    engine = Kokoro.from_session(session, str(store / 'voices-v1.0.bin'))
    pauses = (.15, .16, .3, .2, .15, .12)
    beats = [dict(id=name, narration=line, min_visual_sec=0, pad_after_sec=pause, sfx_events=[])
             for name, line, pause in zip(BEATS, rows, pauses)]
    take, signal = make_take(dict(beats=beats, audio=dict(voice=VOICE, speed=1.0, tail_pad_sec=1.05)), engine)
    write_wav(out / 'voice.wav', signal, VOICE_RATE)
    cache = Path.home() / '.cache/huggingface/hub/models--Systran--faster-whisper-small.en/snapshots'
    model = next(str(path) for path in cache.glob('*') if (path / 'model.bin').is_file())
    captions, _ = align(take, out, model)
    starts = {beat['id']: beat['frame'] for beat in take['beats']}
    pages = [dict(start=p[0].start, end=p[-1].end, text=' '.join(w.text for w in p)) for p in captions.pages]
    if ' '.join(page['text'] for page in pages) != ' '.join(rows):
        raise ValueError('The aligned narration differs from the approved script.')
    (assets / 'timing.json').write_text(json.dumps(dict(starts=starts, frames=take['count'],
                                                        pages=pages), indent=2) + '\n', encoding='utf-8')
    (out / f'{SLUG}.srt').write_text('\n\n'.join(
        f"{i}\n{srt_time(p['start'])} --> {srt_time(p['end'])}\n{p['text']}"
        for i, p in enumerate(pages, 1)) + '\n', encoding='utf-8')
    mix_picture()


if __name__ == '__main__':
    prepare()
