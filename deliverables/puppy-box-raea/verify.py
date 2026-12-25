"""Verify the raea export's frame alignment, audio copy and complete decode."""

import argparse
import json
from pathlib import Path
import subprocess

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parent
FRAMES = 10088
LANDMARKS = (0, 36, 736, 1300, 2888, 4494, 5096, 6126, 6846, 7299, 8154,
             8988, 8989, 9320, 9649, 10056, 10057, 10082, 10087)


def read_frame(cap, index):
    cap.set(cv2.CAP_PROP_POS_FRAMES, index)
    ok, frame = cap.read()
    if not ok:
        raise RuntimeError(f'Could not read frame {index}')
    return frame


def measured_delta(old, new):
    def down(frame):
        return cv2.resize(frame, (180, 320), interpolation=cv2.INTER_AREA)

    return round(float(cv2.absdiff(down(old), down(new)).mean()), 3)


def make_sheet(samples, output):
    thumb_w, thumb_h = 180, 320
    pad = 14
    title_space = 28
    sheet = np.full((2 * (thumb_h + title_space) + pad, 5 * (thumb_w + pad) + pad), 238, dtype=np.uint8)
    sheet = cv2.cvtColor(sheet, cv2.COLOR_GRAY2BGR)
    for i, (index, frame) in enumerate(samples):
        y = pad + (i // 5) * (thumb_h + title_space)
        x = pad + (i % 5) * (thumb_w + pad)
        sheet[y:y + thumb_h, x:x + thumb_w] = cv2.resize(frame, (thumb_w, thumb_h), interpolation=cv2.INTER_AREA)
        minute, sec = divmod(index / 60, 60)
        cv2.putText(sheet, f'{int(minute)}:{sec:06.3f}', (x + 1, y + thumb_h + 18),
                    cv2.FONT_HERSHEY_SIMPLEX, .46, (38, 33, 29), 1, cv2.LINE_AA)
    if not cv2.imwrite(str(output), sheet):
        raise RuntimeError(f'Could not write {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--ffmpeg', required=True)
    options = parser.parse_args()
    ffmpeg = options.ffmpeg
    ffprobe = str(Path(ffmpeg).with_name('ffprobe.exe'))
    source = ROOT / 'media' / 'reference.mp4'
    movie = options.file.resolve()

    def stream_probe(path):
        raw = subprocess.check_output([ffprobe, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)])
        return json.loads(raw)

    def audio_hash(path):
        return subprocess.check_output([ffmpeg, '-v', 'error', '-i', str(path), '-map', '0:a:0',
                                       '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-'], text=True).strip()

    probe = stream_probe(movie)
    video = next(stream for stream in probe['streams'] if stream['codec_type'] == 'video')
    audio = next(stream for stream in probe['streams'] if stream['codec_type'] == 'audio')
    assert (video['width'], video['height'], video['avg_frame_rate'], int(video['nb_frames'])) == (1080, 1920, '60/1', FRAMES), video
    assert abs(float(video['duration']) - FRAMES / 60) < .002, video['duration']
    source_audio = next(stream for stream in stream_probe(source)['streams'] if stream['codec_type'] == 'audio')
    assert abs(float(audio['duration']) - float(source_audio['duration'])) < .002, audio['duration']
    assert abs(float(audio['start_time']) - float(source_audio['start_time'])) < .002, audio['start_time']
    track_hash = audio_hash(movie)
    assert track_hash == audio_hash(source), 'Original AAC payload differs'
    print('1080x1920, 60 fps, 10,088 frames. Source audio packets and timing match.', flush=True)

    a = cv2.VideoCapture(str(source))
    b = cv2.VideoCapture(str(movie))
    select = {0, 1300, 2888, 4494, 5096, 7299, 8989, 9649, 10082, 10087}
    deltas = {}
    samples = []
    source_edges = []
    for index in LANDMARKS:
        before = read_frame(a, index)
        after = read_frame(b, index)
        deltas[index] = measured_delta(before, after)
        if index in select:
            samples.append((index, after))
        if index in (0, FRAMES - 1):
            source_edges.append(before)
    a.release()
    b.release()
    loop_expected = measured_delta(*source_edges)
    loop_actual = measured_delta(samples[0][1], samples[-1][1])
    assert max(deltas.values()) < 5, deltas
    assert abs(loop_actual - loop_expected) < 2, (loop_expected, loop_actual)
    make_sheet(samples, ROOT / 'review.png')
    print(f'All {len(deltas)} sampled frames aligned. Maximum mean color difference {max(deltas.values())}/255.', flush=True)

    subprocess.run([ffmpeg, '-v', 'error', '-xerror', '-threads', '6', '-i', str(movie),
                    '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], check=True)
    report = dict(frame_count=FRAMES, video_seconds=float(video['duration']), audio_seconds=float(audio['duration']),
                  audio_hash=track_hash, mean_rgb_byte_error=deltas,
                  loop_source_delta=loop_expected, loop_output_delta=loop_actual, decode='complete')
    (ROOT / 'checks' / 'verified.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('Complete video and audio decode passed.', flush=True)


if __name__ == '__main__':
    main()
