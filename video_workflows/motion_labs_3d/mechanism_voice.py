"""Record the three approved narration takes and lock the picture clock."""

import json
from pathlib import Path

from voice import InferenceSession, Kokoro, SessionOptions, VOICE_RATE, align, check_silence, default_voice_assets, make_take, write_wav
from mechanism_batch import SHORTS, WORK


def main():
    assets = Path(default_voice_assets())
    if not assets.is_dir():
        assets = Path.home() / 'AppData/Local/RenderAnything/kokoro'
    options = SessionOptions()
    options.intra_op_num_threads = 4
    session = InferenceSession(str(assets/'kokoro-v1.0.int8.onnx'), options,
                               providers=['CPUExecutionProvider'])
    engine = Kokoro.from_session(session, str(assets/'voices-v1.0.bin'))
    for key, episode in SHORTS.items():
        work = WORK/key
        work.mkdir(parents=True, exist_ok=True)
        beats = [{'id':name, 'narration':line, 'min_visual_sec':0, 'action':action,
                  'sfx_events':[], 'allow_pause':True}
                 for name, seconds, line, action in episode['shots']]
        story = {**episode, 'beats':beats, 'audio':{'speed':.82, 'tail_pad_sec':.08}}
        plan, signal = make_take(story, engine)
        print(key, round(plan['duration'],2), [(b['id'], b['frame'], b['stop']) for b in plan['beats']], flush=True)
        if not 28 <= plan['duration'] <= 40:
            raise RuntimeError(f'{key} voice runs {plan["duration"]:.2f} seconds.')
        plan['tail_silence_sec'] = check_silence(plan, signal)
        write_wav(work/'voice.wav', signal, VOICE_RATE)
        captions, edits = align(plan, work, 'small.en')
        plan['whisper_edit_groups'] = edits
        plan['caption_count'] = len(captions.pages)
        (work/'timing.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding='utf-8')
        print(key, plan['duration'], [(b['id'], b['frame'], b['stop']) for b in plan['beats']], flush=True)


if __name__ == '__main__':
    main()
