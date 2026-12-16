"""Create the locked landscape narration, word clock, and English captions."""
import json
from pathlib import Path
import sys

from ski_lift_script import CHAPTERS, FPS, ROOT, TITLE, WORK

for folder in (ROOT/'video_workflows',ROOT/'video_workflows/shorts_v2',
               ROOT/'video_workflows/motion_labs_vnext'):
    sys.path.insert(0,str(folder))

from audio_vnext import VOICE_RATE, align, make_take, write_wav
from blueprint_audio import srt_time
from kokoro_onnx import Kokoro
from onnxruntime import InferenceSession, SessionOptions
from short_audio import default_voice_assets


def main():
    WORK.mkdir(parents=True,exist_ok=True)
    assets=Path(default_voice_assets())
    if not assets.is_dir():
        assets=Path.home()/'AppData/Local/RenderAnything/kokoro'
    options=SessionOptions()
    options.intra_op_num_threads=5
    session=InferenceSession(str(assets/'kokoro-v1.0.int8.onnx'), options,
                             providers=['CPUExecutionProvider'])
    engine=Kokoro.from_session(session,str(assets/'voices-v1.0.bin'))
    boundaries={'approach','handoff','boarding','close'}
    beats=[dict(id=key,chapter=chapter,narration=narration,action=action,
                min_visual_sec=0,sfx_events=[],pad_after_sec=.44 if key in boundaries else .19)
           for chapter,lines in CHAPTERS for key,narration,action in lines]
    locked,signal=make_take({'title':TITLE,'beats':beats,'audio':{'speed':.96,'tail_pad_sec':.23}},engine)
    print(f'Locked narration: {locked["duration"]:.2f}s ({locked["count"]} frames).',flush=True)
    write_wav(WORK/'voice.wav',signal,VOICE_RATE)
    captions,edits=align(locked,WORK,'small.en')
    locked['whisper_edit_groups']=edits
    words=captions.words
    expected=' '.join(b['narration'] for b in beats)
    assert ' '.join(word.text for word in words)==expected
    for beat in locked['beats']:
        beat['words']=[dict(text=w.text,frame=w.start,end=w.end) for w in words
                       if beat['frame']<=w.start<beat['stop']]
    (WORK/'timing.json').write_text(json.dumps(locked,indent=2,ensure_ascii=False),encoding='utf-8')
    pages=[]
    for beat in locked['beats']:
        page=[]
        for word in beat['words']:
            if page and (len(' '.join(w['text'] for w in page))+len(word['text'])>52 or
                         len(page)>=8 or page[-1]['text'].endswith(('.','!','?')) or
                         word['frame']-page[-1]['end']>=12 or word['frame']-page[0]['frame']>=82):
                pages.append(page)
                page=[]
            page.append(word)
        if page:
            pages.append(page)
    cue=[f'{i}\n{srt_time(p[0]["frame"])} --> {srt_time(p[-1]["end"])}\n'
         + ' '.join(w['text'] for w in p) for i,p in enumerate(pages,1)]
    (WORK/'captions.srt').write_text('\n\n'.join(cue)+'\n',encoding='utf-8')
    print([(b['id'],round(b['frame']/FPS,2)) for b in locked['beats']],flush=True)


if __name__=='__main__':
    main()
