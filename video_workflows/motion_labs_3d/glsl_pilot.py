"""Isolated pilot test integrating gokayfem/glsl-studies without touching production workflows."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

from glsl_pbr_baker import bake_pbr_sets, render_standalone_study
from mechanism_batch import FPS, ROOT, SIZE


EPISODE_WORK = ROOT / 'renders/previews/motion-lab-dry-pipe-valve/dry-pipe-valve'
PILOT_DIR = EPISODE_WORK / 'glsl-pilot'


def _parse_frames(spec):
    out = []
    for part in spec.split(','):
        a, _, b = part.partition('-')
        start = int(a)
        stop = int(b) if b else start
        out.extend(range(start, stop + 1))
    return sorted(set(out))


def _find_ffmpeg():
    gpl = Path.home() / 'AppData/Local/Microsoft/WinGet/Packages/yt-dlp.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe'
    for candidate in gpl.glob('*/bin/ffmpeg.exe'):
        return str(candidate)
    return 'ffmpeg'


def _encode_mp4(frames_dir, pattern, out_mp4, fps=FPS):
    cmd = [
        _find_ffmpeg(), '-y', '-framerate', str(fps),
        '-start_number', '0',
        '-i', str(frames_dir / pattern),
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
        '-movflags', '+faststart',
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def stage_bake():
    tex_dir = PILOT_DIR / 'textures'
    bake_pbr_sets(tex_dir, size=1024)
    vfx_dir = PILOT_DIR / 'vfx_frames'
    render_standalone_study('vfx_realistic/lib/11_bent_duct_smoke.glsl', vfx_dir, width=960, height=540, frames=60, fps=FPS)
    _encode_mp4(vfx_dir, '%04d.png', PILOT_DIR / 'glsl-vfx-preview.mp4', fps=FPS)
    print(f'Baked PBR maps in {tex_dir} and encoded glsl-vfx-preview.mp4', flush=True)


def stage_render(frames):
    from render import BENCHMARK, WINDOWS_IMPORTS, blender_session

    cli_dir = PILOT_DIR / 'render-cli'
    cli_dir.mkdir(parents=True, exist_ok=True)
    seed = cli_dir / 'input.blend'
    if not seed.exists():
        source = BENCHMARK.parent / 'passenger-mcp/pilatus-3d-passenger.blend'
        if source.exists():
            shutil.copyfile(source, seed)

    paths = [str(ROOT / 'video_workflows/motion_labs_3d'), str(ROOT / 'video_workflows')]
    exe = [sys.executable, '-c', WINDOWS_IMPORTS + 'from blender_cli.cli import main; main()', 'exec', '-c']
    tex_dir = PILOT_DIR / 'textures'

    with blender_session('cli', cli_dir) as (env, _):
        def run_code(code):
            res = subprocess.run(exe + [code], env=env, capture_output=True, text=True,
                                 encoding='utf-8', errors='replace', timeout=270)
            if res.stdout.strip():
                print(res.stdout.strip(), flush=True)
            log = cli_dir / 'blender.log'
            if log.exists() and 'VK_ERROR_DEVICE_LOST' in log.read_text(encoding='utf-8', errors='replace'):
                raise RuntimeError('Blender lost Vulkan device access during this batch.')
            if res.returncode or 'Traceback (most recent call last)' in res.stdout:
                raise RuntimeError(res.stderr or res.stdout)

        run_code(f'import sys; sys.path[:0]={paths!r}; import glsl_pilot_passes as p; p.initialize({str(PILOT_DIR)!r}, {str(tex_dir)!r})')
        batch_size = 30
        for start in range(0, len(frames), batch_size):
            chunk = frames[start:start + batch_size]
            run_code(f'import glsl_pilot_passes as p; p.render_batch({chunk!r})')


def stage_verify(frames):
    frames_dir = PILOT_DIR / 'frames'
    out_mp4 = PILOT_DIR / 'glsl-pilot-muted.mp4'
    _encode_mp4(frames_dir, '%04d.png', out_mp4, fps=FPS)

    ref_f = frames[0]
    orig_path = EPISODE_WORK / 'frames' / f'{ref_f:04}.jpg'
    new_path = frames_dir / f'{ref_f:04}.png'
    if orig_path.is_file() and new_path.is_file():
        with Image.open(orig_path) as left_im, Image.open(new_path) as right_im:
            left = left_im.convert('RGB').resize(SIZE, Image.Resampling.LANCZOS)
            right = right_im.convert('RGB').resize(SIZE, Image.Resampling.LANCZOS)
        sheet = Image.new('RGB', (SIZE[0] * 2 + 24, SIZE[1] + 72), (18, 22, 26))
        sheet.paste(left, (0, 72))
        sheet.paste(right, (SIZE[0] + 24, 72))
        draw = ImageDraw.Draw(sheet)
        draw.text((24, 22), f'PRODUCTION EEVEE FRAME {ref_f:04}', fill=(235, 240, 245))
        draw.text((SIZE[0] + 48, 22), f'GLSL-STUDIES PBR PILOT FRAME {ref_f:04}', fill=(143, 232, 255))
        sheet.save(PILOT_DIR / 'pilot-before-after.jpg', quality=92)
    print(f'Verified {out_mp4}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('bake', 'render', 'verify', 'all'))
    parser.add_argument('--frames', default='0-59')
    args = parser.parse_args()

    frames = _parse_frames(args.frames)
    if args.stage in ('bake', 'all'):
        stage_bake()
    if args.stage in ('render', 'all'):
        stage_render(frames)
    if args.stage in ('verify', 'all'):
        stage_verify(frames)


if __name__ == '__main__':
    main()
