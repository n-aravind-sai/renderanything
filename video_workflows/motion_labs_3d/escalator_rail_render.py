"""Render the two Shorts with the pinned, VRAM-guarded Blender CLI."""

import argparse
import json
import subprocess
import sys
import time

from episodes import FPS, ROOT, SIZE
from escalator_rail import EPISODES, ESCALATOR, RAIL, WORK, brake_span, closeup_span
from damper_hydrant import DAMPER, HYDRANT, WORK as UTILITIES_WORK


def workspace(key):
    return (UTILITIES_WORK if key in (DAMPER,HYDRANT) else WORK)/key


def initialize(key, mode):
    import bpy

    import mechanism_render as renderer
    from environment_lighting import screen_indirect

    if key == ESCALATOR:
        from escalator_scene import EscalatorStage
        stage_type = EscalatorStage
    elif key == RAIL:
        from rail_sanding_scene import RailSandingStage
        stage_type = RailSandingStage
    elif key == DAMPER:
        from stockbridge_scene import StockbridgeStage
        stage_type = StockbridgeStage
    else:
        from dry_barrel_scene import DryBarrelStage
        stage_type = DryBarrelStage

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    bpy.ops.outliner.orphans_purge(do_recursive=True)

    work = workspace(key)
    plan = json.loads((work / 'timing.json').read_text(encoding='utf-8'))
    renderer.output = work / mode
    renderer.output.mkdir(exist_ok=True)
    evidence = renderer.output / 'anchors.json'
    renderer.anchors = json.loads(evidence.read_text(encoding='utf-8')) if evidence.exists() else {}

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.fps = FPS
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 6
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 36 if mode.startswith('proof') else 100
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 96
    scene.eevee.taa_render_samples = 8 if mode.startswith('proof') else (12 if key in (DAMPER,HYDRANT) else 16)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .30
    renderer.stage = stage_type(plan)
    renderer.stage.control = mode in ('proof-control', 'frames-control')
    renderer.stage.alternate = mode == 'proof-alt'
    renderer.stage.closeup = mode in ('proof-closeup', 'frames-closeup')
    renderer.stage.brake_detail = mode in ('proof-brake', 'frames-brake')
    if mode not in ('proof-no-gi', 'resolve-no-gi'):
        screen_indirect(scene, bounce_distance=3.0)
    renderer.stage.apply(0)
    if mode == 'frames-main':
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(work / 'scene.blend'))
    print(f'{key} | {mode} | {len(bpy.data.objects)} objects | {plan["count"]} frames', flush=True)


def run(key, mode, only):
    from gpu_guard import sample_gpu
    from render import WINDOWS_IMPORTS, blender_session

    work = workspace(key)
    plan = json.loads((work / 'timing.json').read_text(encoding='utf-8'))
    if only:
        frames = sorted(set(only))
    elif mode in ('proof-closeup', 'frames-closeup'):
        frames = list(closeup_span(key,plan))
    elif mode in ('proof-brake','frames-brake'):
        if key!=ESCALATOR:
            raise ValueError('The brake retake belongs to the escalator.')
        frames=list(brake_span(plan))
    elif mode in ('frames-control', 'proof-control'):
        if key != RAIL:
            raise ValueError('Only the train comparison has a control take.')
        start=plan['beats'][-1]['frame']
        frames = list(range(start, plan['count'], 1 if mode == 'frames-control' else 5))
    elif mode == 'frames-main':
        frames = list(range(plan['count']))
    else:
        frames = sorted({*range(0, plan['count'], 5), plan['count']-1, *plan['events'].values()})
    if not frames or not 0 <= frames[0] <= frames[-1] < plan['count']:
        raise ValueError('The selected frame range is outside the approved timeline.')
    target = work / mode
    ready = target / 'anchors.json'
    if ready.is_file() and (target / 'gpu.json').is_file():
        anchors = json.loads(ready.read_text(encoding='utf-8'))
        frames = [f for f in frames if str(f) not in anchors or not (target / f'{f:04}.jpg').is_file()]
    if not frames:
        return

    folder = work / f'{mode}-cli'
    folder.mkdir(exist_ok=True)
    paths = [str(ROOT / 'video_workflows/motion_labs_3d'), str(ROOT / 'video_workflows')]
    with blender_session('cli', folder) as (env, _):
        entry = WINDOWS_IMPORTS + 'from blender_cli.cli import main; main()'

        def call(code):
            result = subprocess.run([sys.executable, '-c', entry, 'exec', '-c', code], env=env,
                                    capture_output=True, encoding='utf-8', errors='replace', timeout=300)
            print(result.stdout.strip(), flush=True)
            log = (folder / 'blender.log').read_text(encoding='utf-8', errors='replace')
            if result.returncode or 'Traceback (most recent call last)' in result.stdout or 'VK_ERROR_DEVICE_LOST' in log:
                raise RuntimeError(result.stderr or result.stdout or log[-2000:])

        call(f'import sys; sys.path[:0]={paths!r}; import escalator_rail_render as shot; shot.initialize({key!r}, {mode!r})')
        call(f'import mechanism_render as job; job.batch({frames[:1]!r}, smoke=True)')
        batch_size=32 if mode.startswith('frames') else 45
        for at in range(1, len(frames), batch_size):
            if mode.startswith('frames') and sample_gpu().temperature_c>=69:
                while sample_gpu().temperature_c>64:
                    time.sleep(3)
            call(f'import mechanism_render as job; job.batch({frames[at:at+batch_size]!r})')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', choices=(*EPISODES,DAMPER,HYDRANT))
    parser.add_argument('mode', choices=('proof', 'proof-reviewed', 'proof-locked', 'proof-no-gi', 'proof-alt', 'proof-control', 'resolve-gi',
                                         'resolve-no-gi', 'proof-closeup', 'frames-closeup', 'proof-brake', 'frames-brake',
                                         'frames-main', 'frames-control'))
    parser.add_argument('--only', nargs='+', type=int)
    args = parser.parse_args()
    run(args.episode, args.mode, args.only)
