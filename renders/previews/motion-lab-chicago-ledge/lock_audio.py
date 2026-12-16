"""Conform the continuous Chicago take and preserve time to read the rail proof."""

import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import wave

import numpy as np


WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[2]
PROTOTYPE = Path(os.environ.get('MOTION_LAB_PIPELINE_ROOT', ROOT.parent / 'image_gen testing'))
sys.path[:0] = [str(PROTOTYPE), str(ROOT / 'video_workflows' / 'motion_labs_3d')]
from pipeline.audio_captions import align_captions
from pipeline.config import JobSpec, discover_toolchain
from channel_audio import build_mix


def main():
    job = JobSpec.from_file(WORK / 'job.json')
    tools = discover_toolchain()
    source = WORK / 'sound' / 'original-take'
    source.mkdir(parents=True, exist_ok=True)
    for name in ('voice.wav', 'timing.json', 'words.json'):
        if not (source / name).exists():
            shutil.copy2(WORK / name, source / name)
    original_timing = json.loads((source / 'timing.json').read_text(encoding='utf-8'))
    words = json.loads((source / 'words.json').read_text(encoding='utf-8'))
    tempo = 0.72
    holds = {'floor': 0.38, 'walls': 0.42, 'ceiling': 2.35}
    # Quiet crossings measured in the tempo-conformed take. Whisper's word ends
    # can precede the last audible syllable, particularly the R in “floor.”
    quiet_crossings = {'floor': 11.74, 'walls': 13.84, 'ceiling': 18.97}
    rate = 24000
    audio = subprocess.check_output([
        str(tools.ffmpeg_exe), '-v', 'error', '-i', str(source / 'voice.wav'),
        '-af', f'atempo={tempo}', '-ac', '1', '-ar', str(rate), '-f', 's16le', '-',
    ])
    audio = np.frombuffer(audio, dtype='<i2').copy()
    ratio = (len(audio) / rate) / original_timing['duration']
    crossfade = np.linspace(0, 1, round(rate * 0.005))
    inserts = []
    for beat, following in zip(original_timing['beats'], original_timing['beats'][1:]):
        if beat['id'] in holds:
            moment = 0.5 * (beat['speech_end_sec'] + following['start_sec'])
            first_following_word = next((word['start'] for word in words if word['start'] >= following['start_sec']), moment)
            moment = min(moment, first_following_word - 0.009)
            inserts.append((moment, holds[beat['id']], quiet_crossings[beat['id']]))

    def remap(second):
        shifted = second * ratio + sum(extra for moment, extra, _ in inserts if second >= moment)
        return round(shifted, 5)

    parts = []
    previous = 0
    for _, extra, crossing in inserts:
        index = round(crossing * rate)
        n = len(crossfade)
        audio[index - n:index] = audio[index - n:index] * crossfade[::-1]
        audio[index:index + n] = audio[index:index + n] * crossfade
        parts.extend((audio[previous:index], np.zeros(round(extra * rate), dtype='<i2')))
        previous = index
    parts.extend((audio[previous:], np.zeros(round(0.64 * rate), dtype='<i2')))
    conformed = np.concatenate(parts)
    duration = len(conformed) / rate
    count = math.ceil(duration * job.fps)

    with wave.open(str(WORK / 'voice.wav'), 'wb') as stream:
        stream.setparams((1, 2, rate, 0, 'NONE', ''))
        stream.writeframes(conformed.tobytes())
    for word in words:
        for key in ('start', 'end'):
            word[key] = remap(word[key])
            word[f'{key}_frame'] = round(word[key] * job.fps)
    beats = original_timing['beats']
    for beat in beats:
        for key in ('start', 'speech_end', 'end'):
            beat[f'{key}_sec'] = remap(beat[f'{key}_sec'])
            if key != 'speech_end':
                beat[f'{key}_frame'] = round(beat[f'{key}_sec'] * job.fps)
    beats[-1]['end_frame'] = count
    beats[-1]['end_sec'] = round(duration, 5)
    timing = {**original_timing, 'duration': round(duration, 5), 'frame_count': count, '_cached_words': words}
    align_captions(job, tools, timing)
    (WORK / 'timing.json').write_text(json.dumps(timing, indent=2) + '\n', encoding='utf-8')

    tone = WORK / 'sound' / 'observation-deck-tone.wav'
    tone_rate = 48000
    tone_size = round(duration * tone_rate)
    rng = np.random.default_rng(84132)
    freqs = np.fft.rfftfreq(tone_size, 1 / tone_rate)
    band = np.exp(-((freqs - 230) / 152) ** 2) * (freqs / (freqs + 110))
    air = np.fft.irfft(np.fft.rfft(rng.standard_normal(tone_size)) * band, n=tone_size)
    air = np.round(air / np.std(air) * 35).astype('<i2')
    with wave.open(str(tone), 'wb') as stream:
        stream.setparams((1, 2, tone_rate, 0, 'NONE', ''))
        stream.writeframes(air.tobytes())
    starts = {beat['id']: beat['start_sec'] for beat in beats}
    cues = [dict(seconds=round(starts[cue['beat']] + cue['offset_sec'], 4),
                 id=cue['id'], gain_db=cue['gain_db']) for cue in job.raw['sfx']['cues']]
    (WORK / 'sound' / 'resolved-cues.json').write_text(json.dumps(cues, indent=2) + '\n', encoding='utf-8')
    mix = build_mix(WORK / 'voice.wav', cues, duration, WORK, ambience=tone, voice_eq=job.voice['eq'])
    subprocess.run([str(tools.ffmpeg_exe), '-v', 'error', '-y', '-i', str(mix),
                    '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', str(WORK / 'audio_master.wav')], check=True)
    print(f'{duration:.3f}s, {count} frames, {len(words)} words aligned, {len(cues)} Foley cues')


if __name__ == '__main__':
    main()
