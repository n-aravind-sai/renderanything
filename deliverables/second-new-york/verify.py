"""Check the final file's duration, audio, decode, and selected story frames."""

import argparse
import json
from pathlib import Path
import re
import subprocess

import cv2


ROOT = Path(__file__).resolve().parent
TIMELINE = json.loads((ROOT / 'timeline.json').read_text(encoding='utf8'))
REFERENCE_FRAMES = (138, 640, 1194, 2730, 3984, 5805, 9560, 10380, 10932, 12085, 12960, 14802, 15300)


def frame_at(cap, index):
    cap.set(cv2.CAP_PROP_POS_FRAMES, index)
    ok, image = cap.read()
    if not ok:
        raise RuntimeError(f'Failed to decode review frame {index}')
    return image


def story_review(path):
    capture = cv2.VideoCapture(str(path))
    changes = []
    errors = []
    try:
        for grid_index, frame in enumerate(REFERENCE_FRAMES):
            reference = cv2.imread(str(ROOT / 'review' / 'film-frames' / f'frame-{grid_index:05}.png'))
            actual = frame_at(capture, frame)
            ref_reduced = cv2.resize(reference, (384, 216), interpolation=cv2.INTER_AREA)
            out_reduced = cv2.resize(actual, (384, 216), interpolation=cv2.INTER_AREA)
            errors.append(float(cv2.absdiff(ref_reduced, out_reduced).mean()))

        for shot, following in zip(TIMELINE['shots'], TIMELINE['shots'][1:]):
            start, end = shot['at'], following['at']
            first = round((start + (end - start) * .24) * TIMELINE['fps'])
            second = round((start + (end - start) * .76) * TIMELINE['fps'])
            a = cv2.resize(frame_at(capture, first), (320, 180), interpolation=cv2.INTER_AREA)
            b = cv2.resize(frame_at(capture, second), (320, 180), interpolation=cv2.INTER_AREA)
            changes.append(float(cv2.absdiff(a, b).mean()))
    finally:
        capture.release()
    if max(errors) > 7.5:
        raise RuntimeError(f'Final picture differs from the reviewed raea frames: {errors}')
    if min(changes) < .18:
        raise RuntimeError(f'An active shot looks frozen: {changes}')
    return round(max(errors), 3), round(min(changes), 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--ffmpeg', type=Path, required=True)
    args = parser.parse_args()
    ffprobe = args.ffmpeg.with_name('ffprobe.exe')
    probe = json.loads(subprocess.check_output([
        str(ffprobe), '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(args.video),
    ]))
    video = next(stream for stream in probe['streams'] if stream['codec_type'] == 'video')
    audio = next(stream for stream in probe['streams'] if stream['codec_type'] == 'audio')
    frames = TIMELINE['seconds'] * TIMELINE['fps']
    assert (video['codec_name'], video['width'], video['height'], video['avg_frame_rate'], int(video['nb_frames'])) == (
        'h264', 1920, 1080, '60/1', frames,
    )
    assert (audio['codec_name'], audio['sample_rate'], audio['channels']) == ('aac', '48000', 2)
    assert abs(float(audio['duration']) - TIMELINE['seconds']) < .035
    assert abs(float(probe['format']['duration']) - TIMELINE['seconds']) < .035
    print(f'Format passed: {frames} frames at 60 fps, 1920 × 1080, 260 seconds, 48 kHz stereo AAC.', flush=True)

    max_error, min_change = story_review(args.video)
    print(f'All {len(REFERENCE_FRAMES)} review frames match. Every active shot changes in motion.', flush=True)

    checked = subprocess.run([
        str(args.ffmpeg), '-hide_banner', '-nostats', '-xerror', '-threads', '6', '-i', str(args.video),
        '-map', '0:v:0', '-map', '0:a:0', '-af', 'ebur128=peak=true', '-f', 'null', '-',
    ], text=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True)
    summary = checked.stderr.rsplit('Summary:', 1)[-1]
    lufs = float(re.search(r'\bI:\s*(-?[\d.]+) LUFS', summary)[1])
    peak = float(re.search(r'Peak:\s*(-?[\d.]+) dBFS', summary)[1])
    assert -18 <= lufs <= -14 and peak <= -.8, (lufs, peak)
    report = {
        'seconds': TIMELINE['seconds'], 'frames': frames, 'fps': TIMELINE['fps'], 'width': 1920, 'height': 1080,
        'audio': 'AAC stereo 48000 Hz', 'integrated_lufs': lufs, 'true_peak_dbtp': peak,
        'sampled_reference_frames': len(REFERENCE_FRAMES), 'max_mean_rgb_error': max_error,
        'min_sampled_motion_difference': min_change, 'full_decode': 'pass',
    }
    (ROOT / 'review' / 'verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(f'Full video and audio decode passed. {lufs:.1f} LUFS, {peak:.1f} dBTP.', flush=True)


if __name__ == '__main__':
    main()
