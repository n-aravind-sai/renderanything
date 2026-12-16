"""Render proof and delivery frames through the guarded NVIDIA Blender CLI."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from pushback_episode import FPS, ROOT, SIZE, WORK


def initialize(output, resolution, samples, reflected):
    import bpy
    from environment_lighting import screen_indirect
    from pushback_scene import Pushback

    global stage, target
    target = Path(output)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.fps = FPS
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = resolution
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 93
    scene.eevee.taa_render_samples = samples
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    if reflected:
        screen_indirect(scene, bounce_distance=2.8)
    plan = json.loads((target.parent/'timing.json').read_text(encoding='utf-8'))
    stage = Pushback(plan)
    scene.frame_start, scene.frame_end = 0, plan['count']-1
    stage.apply(0)
    print(f'{len(bpy.data.objects)} objects; {plan["count"]} frames', flush=True)


def batch(frames, alternative=False):
    import bpy
    from pilatus_rtx import gpu_report

    started = time.monotonic()
    scene = stage.scene
    anchors = {}
    contiguous = len(frames) > 1 and frames[-1]-frames[0]+1 == len(frames)
    if contiguous and not alternative:
        errors = []

        def update(scene, _depsgraph=None):
            try:
                anchors[str(scene.frame_current)] = stage.apply(scene.frame_current)
            except Exception as error:
                errors.append(error)

        handlers = bpy.app.handlers.frame_change_pre
        handlers.append(update)
        try:
            scene.frame_start, scene.frame_end = frames[0], frames[-1]
            scene.render.filepath = str(target/'#####')
            bpy.ops.render.render(animation=True)
        finally:
            handlers.remove(update)
        if errors:
            raise RuntimeError('Blender could not update the animated picture.') from errors[0]
    else:
        for frame in frames:
            scene.frame_set(frame)
            anchors[str(frame)] = stage.apply(frame, alternative)
            scene.render.filepath = str(target/f'{frame:05}.jpg')
            bpy.ops.render.render(write_still=True)
    missing_anchors = [frame for frame in frames if str(frame) not in anchors]
    if missing_anchors:
        raise RuntimeError(f'Blender did not evaluate frames {missing_anchors[:8]}.')
    anchors = {str(frame): anchors[str(frame)] for frame in frames}
    missing = [number for number in frames if not (target/f'{number:05}.jpg').is_file()]
    if missing:
        raise RuntimeError(f'Blender did not write {missing[:8]}')
    report = target/'gpu.json'
    if not report.is_file():
        report.write_text(json.dumps(gpu_report(), indent=2), encoding='utf-8')
    with (target/'anchors.jsonl').open('a', encoding='utf-8') as output:
        output.write(json.dumps(anchors,separators=(',',':'))+'\n')
    print(f'{frames[0]}–{frames[-1]} | {len(frames)} frames | {time.monotonic()-started:.1f}s', flush=True)


def render(kind, only, revision):
    from gpu_guard import sample_gpu
    from render import WINDOWS_IMPORTS, blender_session

    plan = json.loads((WORK/'timing.json').read_text(encoding='utf-8'))
    e = plan['events']
    frame = lambda t: round(t*FPS)
    bounds = [beat['frame'] for beat in plan['beats']]
    difference = [frame(e['lift']+1), frame(e['gap']+1), bounds[4]+94]
    if kind in ('compare', 'compare-plain'):
        numbers, scale, samples = difference, 100, 10
    elif kind == 'opening-b':
        numbers, scale, samples = list(range(0, 126, 4)), 37, 6
    elif kind == 'proof':
        windows = [(0, 6), (e['arms']-1.1, e['gap']+2.2), (e['touch']-1.0,e['unclamp']+1.6)]
        points = [*bounds, plan['count']-1, *(frame(e[name]) for name in e),
                  *(frame((b['frame']+b['stop'])/(2*FPS)) for b in plan['beats'])]
        numbers = sorted(set(points + [n for a,b in windows for n in range(frame(a), frame(b), 4)]))
        scale, samples = 37, 6
    else:
        numbers, scale, samples = list(range(plan['count'])), 100, 8
    if only:
        numbers = sorted(set(only))
    label = kind if revision is None else f'{kind}-{revision}'
    target = WORK/label
    target.mkdir(exist_ok=True)
    index = target/'anchors.jsonl'
    if index.is_file():
        confirmed = {int(key) for entry in index.read_text(encoding='utf-8').splitlines()
                     for key in json.loads(entry)}
        numbers = [n for n in numbers if n not in confirmed or not (target/f'{n:05}.jpg').is_file()]
    if not numbers:
        return
    folder = WORK/f'{label}-cli'
    folder.mkdir(exist_ok=True)
    paths = [str(ROOT/'video_workflows/motion_labs_3d'), str(ROOT/'video_workflows')]
    with blender_session('cli', folder) as (env, _):
        exe = [sys.executable,'-c',WINDOWS_IMPORTS+'from blender_cli.cli import main; main()','exec','-c']

        def call(code):
            result = subprocess.run(exe+[code], env=env, capture_output=True, text=True,
                                    encoding='utf-8',errors='replace',timeout=245)
            print(result.stdout.strip(), flush=True)
            if result.returncode or 'Traceback (most recent call last)' in result.stdout:
                raise RuntimeError(result.stderr or result.stdout)

        call(f'import sys; sys.path[:0]={paths!r}; import pushback_render as job; '
             f'job.initialize({str(target)!r},{scale},{samples},{kind == "compare"})')
        call(f'import pushback_render as job; job.batch({numbers[:1]!r},{kind == "opening-b"})')
        size = 96 if kind == 'frames' else 32
        for start in range(1,len(numbers),size):
            if kind == 'frames':
                while sample_gpu().temperature_c >= 68:
                    time.sleep(3)
            call(f'import pushback_render as job; job.batch({numbers[start:start+size]!r},{kind == "opening-b"})')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=('proof','opening-b','compare','compare-plain','frames'))
    parser.add_argument('--only', nargs='+', type=int)
    parser.add_argument('--revision', type=int)
    args = parser.parse_args()
    render(args.kind,args.only,args.revision)
