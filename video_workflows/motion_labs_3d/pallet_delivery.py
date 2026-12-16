"""Render the approved Raea picture, attach the locked mix, and check delivery."""

import argparse
import json
import os
import subprocess

from channel_audio import levels, measure
from pallet_voice import SLUG, WORK
from picture_review import require_picture_review


OUT = WORK / 'out'


def run(*args, env=None):
    subprocess.run([str(arg) for arg in args], cwd=WORK, env=env, check=True)


def render(output, *options):
    # This Windows Raea build's separate goal runner lacks child_process.spawn.
    # The native picture checks still run. The picture gate and export QA run separately below.
    run('raea', 'render', 'pallet-jack.tsx', '--composition', 'pallet-jack', *options, '-o', OUT / output,
        env={**os.environ, 'RAEA_GOAL_RENDER': 'off'})


def attach_audio(picture, movie):
    run('ffmpeg', '-hide_banner', '-v', 'error', '-y', '-i', OUT / picture, '-i', OUT / 'mastered.m4a',
        '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy', '-movflags', '+faststart', OUT / movie)


def preview():
    render('phone-muted.mp4', '--scale', '.35', '--quality', 'draft', '--props', '{"muteGraphics":true}')
    render('phone-picture.mp4', '--scale', '.35', '--quality', 'draft')
    attach_audio('phone-picture.mp4', 'phone-timed.mp4')


def verify(movie, frames):
    data = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', movie]))
    picture, audio = [next(s for s in data['streams'] if s['codec_type'] == kind) for kind in ('video', 'audio')]
    assert (picture['width'], picture['height'], picture['avg_frame_rate'], picture['codec_name']) == (1080,1920,'30/1','h264')
    assert int(picture['nb_frames']) == frames
    assert (audio['codec_name'], audio['sample_rate'], audio['channels']) == ('aac', '48000', 2)
    assert abs(float(picture['duration']) - float(audio['duration'])) <= 1 / 30
    run('ffmpeg', '-v', 'error', '-xerror', '-i', movie, '-f', 'null', '-')
    loudness, peak = levels(measure(movie))
    assert abs(loudness + 14) <= 1 and peak <= -1
    result = dict(frames=frames, duration=frames / 30, loudness_lufs=loudness, true_peak_dbtp=peak, decoded=True)
    (OUT / 'qa.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(result, flush=True)


def assemble():
    require_picture_review(OUT)
    timing = json.loads((WORK / 'assets/timing.json').read_text(encoding='utf-8'))
    movie = f'{SLUG}.mp4'
    attach_audio('picture-master.mp4', movie)
    verify(OUT / movie, timing['frames'])
    run('raea', 'check', OUT / movie, '--platform', 'shorts', '--manifest', OUT / 'master-picture.json',
        '--words', OUT / 'words.json', '-o', OUT / 'shorts-check.json')
    render(f'{SLUG}-cover.png', '--frame', str(timing['starts']['proof'] + 97), '--props', '{"cover":true}')


def finish():
    require_picture_review(OUT)
    render('picture-master.mp4', '--quality', 'master', '--manifest', OUT / 'master-picture.json')
    assemble()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('preview', 'finish'))
    {'preview': preview, 'finish': finish}[parser.parse_args().stage]()
