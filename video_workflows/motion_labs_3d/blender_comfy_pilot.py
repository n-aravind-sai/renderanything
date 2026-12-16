"""Pilot runner for Motion Labs 3D Workflow Blender + ComfyUI."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

from comfy_bridge import managed_server, run_prompt_guarded
from mechanism_batch import FPS, ROOT, SIZE


WORKFLOW_JSON = Path(__file__).with_name('comfy_workflows') / 'depth_backplate_sd15.json'
EPISODE_PATHS = {
    'dry-pipe-valve': ROOT / 'renders/previews/motion-lab-dry-pipe-valve/dry-pipe-valve',
}


def _parse_frames(spec):
    out = []
    for part in spec.split(','):
        a, _, b = part.partition('-')
        start = int(a)
        stop = int(b) if b else start
        out.extend(range(start, stop + 1))
    return sorted(set(out))


def _call_blender(cli_dir, statements):
    from render import BENCHMARK, WINDOWS_IMPORTS, blender_session

    cli_dir.mkdir(parents=True, exist_ok=True)
    seed = cli_dir / 'input.blend'
    if not seed.exists():
        source = BENCHMARK.parent / 'passenger-mcp/pilatus-3d-passenger.blend'
        if source.exists():
            shutil.copyfile(source, seed)

    paths = [str(ROOT / 'video_workflows/motion_labs_3d'), str(ROOT / 'video_workflows')]
    exe = [sys.executable, '-c', WINDOWS_IMPORTS + 'from blender_cli.cli import main; main()', 'exec', '-c']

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

        run_code(f'import sys; sys.path[:0]={paths!r}; import blender_comfy_passes as p')
        for stmt in statements:
            run_code(stmt)


def stage_export(episode, out_dir, frames, ref_frame=0):
    """Export Truth RGBA PNGs, Alpha masks, and Room Base + Depth PNGs from Blender."""
    cli_dir = out_dir / 'export-cli'
    stmts = [
        f'import blender_comfy_passes as p; p.initialize({episode!r}, {str(out_dir)!r})',
        f'import blender_comfy_passes as p; p.export_room_guide({ref_frame})',
    ]
    batch_size = 30
    for start in range(0, len(frames), batch_size):
        chunk = frames[start:start + batch_size]
        stmts.append(f'import blender_comfy_passes as p; p.export_truth({chunk!r})')
    _call_blender(cli_dir, stmts)

    mask_dir = out_dir / 'mask'
    mask_dir.mkdir(parents=True, exist_ok=True)
    for f in frames:
        with Image.open(out_dir / 'truth' / f'{f:04}.png') as img:
            img.getchannel('A').save(mask_dir / f'{f:04}.png')
    print(f'Saved {len(frames)} alpha masks to {mask_dir}', flush=True)


def stage_comfy(out_dir, ref_frame=0):
    """Generate the Depth-guided photoreal backplate in isolated ComfyUI under gpu_slot()."""
    workflow = json.loads(WORKFLOW_JSON.read_text(encoding='utf-8'))
    base_img = out_dir / 'room_base' / f'{ref_frame:04}.png'
    depth_img = out_dir / 'room_depth' / f'{ref_frame:04}.png'
    if not base_img.is_file() or not depth_img.is_file():
        raise FileNotFoundError(f'Missing room guide passes at {out_dir}. Run export first.')

    dest = out_dir / 'comfy_backplate' / f'{ref_frame:04}.png'
    with managed_server(log_dir=out_dir):
        _, status = run_prompt_guarded(
            workflow,
            uploads=[('4', 'image', base_img), ('5', 'image', depth_img)],
            output_node_id='17',
            dest_path=dest,
            log_dir=out_dir,
        )
    print(
        f'ComfyUI generated {dest} | peak {status["peak_used_mib"]} MiB, '
        f'{status["peak_temperature_c"]} °C | after /free: {status.get("after_free_mib")} MiB',
        flush=True,
    )
    return dest


def _encode_mp4(frames_dir, pattern, out_mp4):
    cmd = [
        'ffmpeg', '-y', '-framerate', str(FPS),
        '-start_number', '0',
        '-i', str(frames_dir / pattern),
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
        '-movflags', '+faststart',
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def stage_composite(episode, out_dir, frames, ref_frame=0):
    """Project ComfyUI backplate in 3D, composite pixel-locked Truth, verify integrity, and encode muted MP4."""
    backplate = out_dir / 'comfy_backplate' / f'{ref_frame:04}.png'
    if not backplate.is_file():
        raise FileNotFoundError(f'Missing ComfyUI backplate {backplate}. Run comfy first.')

    cli_dir = out_dir / 'project-cli'
    stmts = [f'import blender_comfy_passes as p; p.initialize({episode!r}, {str(out_dir)!r})']
    batch_size = 30
    for start in range(0, len(frames), batch_size):
        chunk = frames[start:start + batch_size]
        stmts.append(f'import blender_comfy_passes as p; p.render_projected_room({chunk!r}, {str(backplate)!r}, {ref_frame})')
    _call_blender(cli_dir, stmts)

    comp_dir = out_dir / 'composite'
    comp_dir.mkdir(parents=True, exist_ok=True)
    max_diff = 0
    total_opaque = 0
    for f in frames:
        with Image.open(out_dir / 'room_projected' / f'{f:04}.png') as bg_im:
            bg = bg_im.convert('RGBA')
        with Image.open(out_dir / 'truth' / f'{f:04}.png') as fg_im:
            fg = fg_im.convert('RGBA')
        merged = Image.alpha_composite(bg, fg).convert('RGB')
        merged.save(comp_dir / f'{f:04}.png')

        fg_arr = np.asarray(fg, dtype=np.uint8)
        comp_arr = np.asarray(merged, dtype=np.uint8)
        opaque = fg_arr[:, :, 3] == 255
        if opaque.any():
            diff = np.abs(comp_arr[opaque].astype(np.int16) - fg_arr[opaque, :3].astype(np.int16))
            max_diff = max(max_diff, int(diff.max()))
            total_opaque += int(opaque.sum())

    integrity = {
        'frames_checked': len(frames),
        'opaque_truth_pixels_checked': total_opaque,
        'max_abs_rgb_diff': max_diff,
        'pixel_locked': max_diff == 0,
    }
    (out_dir / 'proof_integrity.json').write_text(json.dumps(integrity, indent=2), encoding='utf-8')
    if not integrity['pixel_locked']:
        raise RuntimeError(f'Proof-integrity check failed: max RGB diff = {max_diff}')

    mp4_path = out_dir / 'pilot-muted.mp4'
    _encode_mp4(comp_dir, '%04d.png', mp4_path)

    orig_path = EPISODE_PATHS[episode] / 'frames' / f'{ref_frame:04}.jpg'
    if orig_path.is_file():
        with Image.open(orig_path) as left_im, Image.open(comp_dir / f'{ref_frame:04}.png') as right_im:
            left = left_im.convert('RGB').resize(SIZE, Image.Resampling.LANCZOS)
            right = right_im.convert('RGB').resize(SIZE, Image.Resampling.LANCZOS)
        sheet = Image.new('RGB', (SIZE[0] * 2 + 24, SIZE[1] + 72), (18, 22, 26))
        sheet.paste(left, (0, 72))
        sheet.paste(right, (SIZE[0] + 24, 72))
        draw = ImageDraw.Draw(sheet)
        draw.text((24, 22), 'ORIGINAL EEVEE FRAME 0000', fill=(235, 240, 245))
        draw.text((SIZE[0] + 48, 22), 'BLENDER TRUTH + COMFYUI DEPTH BACKPLATE', fill=(143, 232, 255))
        sheet.save(out_dir / 'pilot-before-after.jpg', quality=92)

    print(f'Composite verified ({total_opaque} truth pixels pixel-locked) -> {mp4_path}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('export', 'comfy', 'composite', 'all'))
    parser.add_argument('--episode', default='dry-pipe-valve', choices=tuple(EPISODE_PATHS))
    parser.add_argument('--frames', default='0-59')
    parser.add_argument('--ref-frame', type=int, default=0)
    args = parser.parse_args()

    out_dir = EPISODE_PATHS[args.episode] / 'comfy-pilot'
    frames = _parse_frames(args.frames)
    if args.stage in ('export', 'all'):
        stage_export(args.episode, out_dir, frames, args.ref_frame)
    if args.stage in ('comfy', 'all'):
        stage_comfy(out_dir, args.ref_frame)
    if args.stage in ('composite', 'all'):
        stage_composite(args.episode, out_dir, frames, args.ref_frame)


if __name__ == '__main__':
    main()
