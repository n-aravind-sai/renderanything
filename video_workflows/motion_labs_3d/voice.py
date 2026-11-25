"""Record the approved lines and align captions before building picture."""

import json
from pathlib import Path
import sys

from episodes import EPISODES, ROOT, WORK


for folder in (ROOT / 'video_workflows', ROOT / 'video_workflows/shorts_v2',
               ROOT / 'video_workflows/motion_labs_vnext'):
    sys.path.insert(0, str(folder))

from audio_vnext import VOICE_RATE, align, check_silence, make_take, write_wav
from kokoro_onnx import Kokoro
from onnxruntime import InferenceSession, SessionOptions
from short_audio import default_voice_assets


def main():
    assets = Path(default_voice_assets())
    if not assets.is_dir():
        assets = Path.home() / 'AppData/Local/RenderAnything/kokoro'
    options = SessionOptions()
    options.intra_op_num_threads = 4
    session = InferenceSession(str(assets / 'kokoro-v1.0.int8.onnx'), options,
                               providers=['CPUExecutionProvider'])
    engine = Kokoro.from_session(session, str(assets / 'voices-v1.0.bin'))
    for key, episode in EPISODES.items():
        folder = WORK / key
        folder.mkdir(parents=True, exist_ok=True)
        beats = [{'id': scene, 'narration': line, 'min_visual_sec': 0, 'sfx_events': [],
                  'allow_pause': scene=='proof'}
                 for scene, line in episode['beats']]
        # The chair reaches the seat and grip contact; the washer shows the liquid distribution.
        holds = {'boarding': .58, 'grip': .66, 'brine': .99, 'counterweight': 1.12}
        for beat in beats:
            if beat['id'] in holds:
                beat.update(pad_after_sec=holds[beat['id']], allow_pause=True)
        story = {**episode, 'beats': beats, 'audio': {'speed': .85, 'tail_pad_sec': .08}}
        locked, signal = make_take(story, engine)
        print(key, f'{locked["duration"]:.2f}s', flush=True)
        if not 28 <= locked['duration'] <= 40:
            print('Approval needed for this take length. Saved candidate audio only.', flush=True)
            write_wav(folder / 'candidate-voice.wav', signal, VOICE_RATE)
            continue
        locked['tail_silence_sec'] = check_silence(locked, signal)
        write_wav(folder / 'voice.wav', signal, VOICE_RATE)
        captions, edits = align(locked, folder, 'small.en')
        locked['whisper_edit_groups'] = edits
        locked['caption_count'] = len(captions.pages)
        (folder / 'timing.json').write_text(json.dumps(locked, indent=2), encoding='utf-8')
        print([(b['id'], b['frame'], b['stop']) for b in locked['beats']], flush=True)


if __name__ == '__main__':
    main()
