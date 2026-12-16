"""Run the guarded 777X picture, ComfyUI backdrop, and verified local handoff."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from episodes import FPS, ROOT, SIZE
from picture_review import require_picture_review
from takeoff_777x_voice import SLUG, TITLE, WORK


sys.path.insert(0, str(Path(__file__).resolve().parent))
COMFY_PLATE = WORK/'comfy_backplate'/'field-daylight.png'
PLATE = WORK/'comfy_backplate'/'field-balancing.png'
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')


def timing():
    return json.loads((WORK/'timing.json').read_text(encoding='utf-8'))


def blender(name, statements, timeout=1600):
    from gpu_guard import gpu_slot, watch_gpu

    folder = WORK/name
    folder.mkdir(exist_ok=True)
    imports = [str(Path(__file__).resolve().parent), str(ROOT/'video_workflows')]
    script = '; '.join([f'import sys; sys.path[:0]={imports!r}', 'import takeoff_777x_scene as shot', *statements])
    command = [str(BLENDER),'--background','--factory-startup','--gpu-backend','vulkan',
               '--debug-gpu-backend-no-fallback','--gpu-device','10de/28a1/0','--gpu-device-no-fallback',
               '--python-exit-code','1','--python-expr',script]
    print(f'Starting guarded Blender {name}',flush=True)
    with gpu_slot() as initial, (folder/'blender.log').open('w',encoding='utf-8') as log:
        process = subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
        with watch_gpu(process,folder,initial):
            try:
                completed = process.wait(timeout=timeout)
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=10)
    if completed:
        log = (folder/'blender.log').read_text(encoding='utf-8',errors='replace')
        raise RuntimeError('\n'.join(log.splitlines()[-25:]))
    print(f'Blender {name} verified',flush=True)


def guide():
    blender('guide-daylight-run',[
        f'shot.initialize({str(WORK)!r})',
        "shot.capture('smoke-daylight', [0, 43, 185, 335], 35)",
        'shot.guide()',
    ],timeout=160)


def backdrop():
    from blender_comfy_pilot import WORKFLOW_JSON
    from comfy_bridge import managed_server, run_prompt_guarded

    workflow = json.loads(WORKFLOW_JSON.read_text(encoding='utf-8'))
    workflow['9']['inputs']['text'] = (
        'Realistic daylight airport landscape photographed from the edge of Paine Field Everett Washington runway, '
        'wide photographic panorama, dense Douglas fir and evergreen tree line rising from the lower third, '
        'dry beige grass verge at the bottom, pale daylight blue sky above with soft white broken clouds, '
        'detailed naturally sunlit green trees, summer Pacific Northwest reference, background only, no airplanes')
    workflow['10']['inputs']['text'] = (
        'airplane, car, person, logos, lettering, painted lane lines, runway signs, mountains, city skyline, '
        'dramatic sunset, haze, oversaturation, toy, plastic, digital illustration, polygon forest')
    for key in ('6','7'):
        workflow[key]['inputs'].update(width=896,height=336)
    workflow['16']['inputs'].update(width=1536,height=576)
    workflow['11']['inputs'].update(strength=.36, end_percent=.74)
    workflow['12']['inputs'].update(denoise=.75, seed=911473, steps=22)
    PLATE.parent.mkdir(exist_ok=True)
    with managed_server(log_dir=PLATE.parent):
        _, report = run_prompt_guarded(workflow, [
            ('4','image',WORK/'room_base'/'field.png'),
            ('5','image',WORK/'room_depth'/'field.png'),
        ],'17',COMFY_PLATE,PLATE.parent,timeout=150)
    grade_backdrop()
    print(f'ComfyUI plane-free backdrop verified: {report}',flush=True)


def grade_backdrop():
    """Bring the ComfyUI blue sky into daylight while preserving the treeline and buildings."""
    import numpy as np
    from PIL import Image

    with Image.open(COMFY_PLATE) as img:
        pixels = np.asarray(img.convert('RGB'), dtype=np.float32)
    height = pixels.shape[0]
    row = np.arange(height, dtype=np.float32)[:, None] / height
    green, blue = (pixels[:, :, i] for i in (1,2))
    blue_dark = np.clip((blue-green+1)/7,0,1) * np.clip((80-pixels.max(axis=2))/42,0,1)
    upper = np.clip((.73-row)/.10,0,1)
    bottom = np.clip((.89-row)/.11,0,1)
    matte = (upper+(1-upper)*blue_dark*bottom)[:, :, None]
    lift = np.array([104,146,181])[None,None,:] + row[:, :, None]*np.array([72,61,44])[None,None,:]
    balanced = np.clip(pixels*(1-.53*matte)+lift*matte,0,255).astype(np.uint8)
    Image.fromarray(balanced).save(PLATE)


def reset_frame(plan):
    return round(plan['beats'][-1]['frame'] + .68*(plan['count']-plan['beats'][-1]['frame']))


def compare_frames(plan, step):
    start = plan['beats'][3]['frame']
    return sorted({*range(start,start+61,step),start+60})


def capture_picture(proof=False):
    plan = timing()
    start_compare = plan['beats'][3]['frame']
    reset = reset_frame(plan)
    if proof:
        main = sorted({*range(0,60,2), *range(60,start_compare,6), start_compare-1,
                       *range(reset-8,plan['count'],3),plan['count']-1})
        compare = compare_frames(plan,8)
        percent, kind = 38, 'proof-balanced'
    else:
        require_picture_review(WORK)
        main = [*range(start_compare),*range(reset-8,plan['count']+12)]
        compare = compare_frames(plan,2)
        percent, kind = 100, 'picture'
    if not PLATE.is_file():
        raise FileNotFoundError(PLATE)
    statements = [f'shot.initialize({str(WORK)!r}, {str(PLATE)!r}, save={not proof})']
    for name, frames, condition in ((kind, main, None),(f'{kind}-free',compare,'free'),
                                    (f'{kind}-holding',compare,'holding')):
        for i in range(0,len(frames),22):
            statements.append(f'shot.capture({name!r},{frames[i:i+22]!r},{percent},compare={condition!r})')
    blender(f'{kind}-run',statements)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('guide','backdrop','grade_backdrop','proof','picture'))
    stage = parser.parse_args().stage
    {'guide':guide,'backdrop':backdrop,'grade_backdrop':grade_backdrop,'proof':lambda: capture_picture(proof=True),
     'picture':capture_picture}[stage]()
