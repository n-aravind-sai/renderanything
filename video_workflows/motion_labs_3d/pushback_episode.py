"""Record the approved Motion LAB pushback episode and lock its word timing."""

import json
from pathlib import Path
import sys
import wave


ROOT = Path(__file__).resolve().parents[2]
SLUG = 'how-a-tiny-tug-moves-a-whole-airliner'
TITLE = 'How a Tiny Tug Moves a Whole Airliner'
WORK = ROOT / 'renders/previews/motion-lab-pushback-long'
SIZE = (1920, 1080)
FPS = 30

SHOTS = (
    ('gate', 15, 'The jet bridge pulls away, and a little tractor rolls up to the airliner. It turns around and backs right under the nose. In a moment, it’s going to move the whole plane. What does it grab?'),
    ('approach', 18, 'Look between the tractor’s rear wheels. There’s an opening in the frame, with a steel cradle down near the pavement. As the tractor backs in, the plane’s two front tires slide into view between the arms. Now watch the rubber at ground level.'),
    ('pickup', 22, 'The arms close against the tires and draw them onto the cradle. Then hydraulic cylinders raise the cradle with the tires held in place. There’s the giveaway: daylight under both tires. The plane’s nose is resting on the tractor now, and they’re ready to move together.'),
    ('traction', 22, 'Look back under the wings. The main wheels are still on the pavement, carrying most of the plane’s weight. The force that gets it rolling starts at the tractor’s own tires. It travels through the frame and the cradle into the nose gear. The rest of the plane rolls along behind that connection.'),
    ('turn', 25, 'Now the tractor starts to curve. Keep your eye on the main wheels. As they roll, the nose follows the tractor around the turn. The tail swings out on the other side. From above, you can see why a small move at the front can sweep out so much room at the back.'),
    ('stop', 21, 'Once the plane is lined up, the tractor slows down. The plane still has momentum, so the force through that connection changes as it comes to a stop. Some tugs measure the load at the cradle and can warn the driver if the nose gear is being stressed too hard.'),
    ('release', 20, 'Watch that gap under the tires one last time. The cradle comes down, and the nose tires take the weight again. They settle against the pavement. Then the arms open, the tractor rolls clear, and the whole airplane is back on its own wheels.'),
    ('outro', 13, 'From the terminal window, it looks like the tractor just pushed the plane. Down at the wheels, you can see what really happened. For that one turn, the tractor carried the nose.'),
)

MARKS = {
    'bridge': ('gate', 'bridge pulls away'), 'reverse': ('gate', 'backs right under'),
    'enter': ('approach', 'front tires slide'), 'arms': ('pickup', 'arms close'),
    'cradle': ('pickup', 'draw them onto'), 'lift': ('pickup', 'cylinders raise'),
    'gap': ('pickup', 'daylight under'), 'roll': ('traction', 'gets it rolling'),
    'force': ('traction', 'frame and the cradle'), 'curve': ('turn', 'starts to curve'),
    'tail': ('turn', 'tail swings'), 'slow': ('stop', 'tractor slows down'),
    'at_rest': ('stop', 'comes to a stop'), 'sensor': ('stop', 'measure the load'),
    'lower': ('release', 'cradle comes down'), 'touch': ('release', 'settle against'),
    'unclamp': ('release', 'arms open'), 'depart': ('release', 'tractor rolls clear'),
}


def record():
    for directory in ('', 'shorts_v2', 'motion_labs_vnext'):
        sys.path.insert(0, str(ROOT / 'video_workflows' / directory))

    from audio_vnext import VOICE_RATE, align, make_take, write_wav
    from kokoro_onnx import Kokoro
    from onnxruntime import InferenceSession, SessionOptions
    from short_audio import default_voice_assets

    assets = Path(default_voice_assets())
    if not assets.is_dir():
        assets = Path.home() / 'AppData/Local/RenderAnything/kokoro'
    options = SessionOptions()
    options.intra_op_num_threads = 4
    session = InferenceSession(str(assets / 'kokoro-v1.0.int8.onnx'), options,
                               providers=['CPUExecutionProvider'])
    engine = Kokoro.from_session(session, str(assets / 'voices-v1.0.bin'))
    structure = {
        'slug': SLUG, 'title': TITLE, 'audio': {'speed': 1.0, 'tail_pad_sec': 1.0},
        'beats': [{'id': beat, 'narration': line, 'min_visual_sec': minimum, 'sfx_events': []}
                  for beat, minimum, line in SHOTS],
    }
    timing, signal = make_take(structure, engine)
    WORK.mkdir(parents=True, exist_ok=True)
    write_wav(WORK / 'voice.wav', signal, VOICE_RATE)
    print([(b['id'], round(b['frame']/FPS, 2), round(b['voice_end']/FPS, 2),
            round(b['stop']/FPS, 2)) for b in timing['beats']], flush=True)
    align(timing, WORK, 'small.en')
    (WORK/'voice.wav').replace(WORK/'raw-voice.wav')
    (WORK/'words.json').replace(WORK/'raw-words.json')
    (WORK / 'raw-timing.json').write_text(json.dumps(timing, indent=2), encoding='utf-8')
    pace()


def pace():
    import re

    import numpy as np

    timing = json.loads((WORK/'raw-timing.json').read_text(encoding='utf-8'))
    voice = WORK/'voice.wav'
    raw_voice = WORK/'raw-voice.wav'
    raw_words = WORK/'raw-words.json'
    with wave.open(str(raw_voice),'rb') as f:
        params = f.getparams()
        signal = np.frombuffer(f.readframes(f.getnframes()), dtype='<i2').copy()
    rate = params.framerate
    clock = rate // FPS
    words = json.loads(raw_words.read_text(encoding='utf-8'))
    pieces = []
    for beat in timing['beats']:
        start,stop = beat['frame']/FPS, beat['stop']/FPS
        end = beat['voice_end']/FPS
        spoken = [word for word in words if start <= word['start'] < stop]
        # Move part of the open picture hold into actual pauses in the same voice take.
        seams = [(i,word) for i,word in enumerate(spoken[:-1]) if word['word'].endswith(('.', '?', '!'))]
        budget = max(0,stop-end-(1.25 if beat['id']=='outro' else 1.75))
        delay = min(1.56,budget / max(1,len(seams)))
        prior, shift = round(start*rate), 0
        changes = []
        for index,word in seams:
            following = spoken[index+1]
            center = round((word['end'] + following['start'])*rate/2)
            margins = round(.11*rate)
            possible = [at for at in range(max(prior+1,center-margins),center+margins,120)
                        if at+240 < len(signal)]
            cut = min(possible, key=lambda at: np.mean(np.abs(signal[at-60:at+60].astype(np.float64))))
            if np.mean(np.abs(signal[cut-60:cut+60].astype(np.float64))) > 240:
                continue
            samples = round(delay*rate)
            pieces.extend((signal[prior:cut],np.zeros(samples,dtype='<i2')))
            prior,shift = cut,shift+samples
            changes.append((index+1,shift/rate))
        pieces.append(signal[prior:beat['stop']*clock-shift])
        for index,word in enumerate(spoken):
            offset = next((amount for first,amount in reversed(changes) if index>=first),0)
            for edge in ('start','end'):
                word[edge] = round((word[edge]+offset)*FPS)/FPS
        beat['voice_end'] += shift/clock
    with wave.open(str(voice),'wb') as f:
        f.setparams(params)
        f.writeframes(np.concatenate(pieces).tobytes())
    (WORK/'words.json').write_text(json.dumps(words,indent=2),encoding='utf-8')

    words = json.loads((WORK / 'words.json').read_text(encoding='utf-8'))
    normalized = [re.sub(r'[^a-z]+', '', word['word'].lower()) for word in words]
    ranges = {beat['id']: (beat['frame'], beat['stop']) for beat in timing['beats']}
    events = {}
    for name, (beat_id, phrase) in MARKS.items():
        tokens = phrase.split()
        first, last = ranges[beat_id]
        match = next(round(word['start'] * FPS) for index, word in enumerate(words)
                     if first <= round(word['start'] * FPS) < last
                     and normalized[index:index + len(tokens)] == tokens)
        events[name] = match / FPS
    timing['events'] = events
    (WORK / 'timing.json').write_text(json.dumps(timing, indent=2), encoding='utf-8')
    print(f'Locked {timing["duration"]:.2f}s with {len(words)} words', flush=True)


if __name__ == '__main__':
    pace() if sys.argv[1:] == ['pace'] else record()
