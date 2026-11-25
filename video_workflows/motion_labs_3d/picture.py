"""Run inside the pinned Blender CLI service."""
import json
import os
from pathlib import Path
import time

import bpy

from chairlift import ChairliftStage
from episodes import FPS, SIZE, WORK
from pilatus_rtx import gpu_report
from washer import WasherStage


stage = None
folder = None
anchors = None


def initialize(episode, kind, percent, samples):
    global stage, folder, anchors
    plan = json.loads((WORK / episode / 'timing.json').read_text(encoding='utf-8'))
    folder = WORK / episode / kind
    folder.mkdir(parents=True, exist_ok=True)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = samples
    scene.render.resolution_x,scene.render.resolution_y=SIZE
    scene.render.resolution_percentage=percent
    scene.render.fps=FPS
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.compression=3
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.13 if episode=='washer' else .02
    stage = (ChairliftStage if episode=='chairlift' else WasherStage)(plan)
    stage.apply(0)
    anchors_path = folder / 'anchors.json'
    anchors = json.loads(anchors_path.read_text(encoding='utf-8')) if anchors_path.exists() else {}
    if kind in ('frames','frames-fixes'):
        bpy.context.preferences.filepaths.save_version=0
        label='scene-fixes.blend' if kind=='frames-fixes' else 'scene.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(folder.parent/label))
    print(f"{episode}: {plan['count']} frames; {len(bpy.data.objects)} scene objects")


def frames(numbers):
    started=time.perf_counter()
    scene = stage.scene
    for f in numbers:
        filename = folder / f'{f:04}.png'
        if filename.is_file() and str(f) in anchors:
            continue
        scene.frame_set(f+1)
        anchors[str(f)] = stage.apply(f)
        scene.render.filepath = str(filename)
        bpy.ops.render.render(write_still=True)
        if not (folder/'gpu.json').is_file():
            report=gpu_report()
            (folder/'gpu.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    pending=folder/'anchors.next'
    pending.write_text(json.dumps(anchors,separators=(',',':')),encoding='utf-8')
    os.replace(pending, folder/'anchors.json')
    print(f'{numbers[0]:04d}–{numbers[-1]:04d} | {time.perf_counter()-started:.1f}s',flush=True)
