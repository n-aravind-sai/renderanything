"""Render the landscape episode through the pinned Blender CLI service."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

from ski_lift_script import FPS, ROOT, SIZE, WORK

stage = None
folder = None
anchors = None


def initialize(target,percent,samples):
    import bpy
    from ski_lift_scene import SkiLiftLongStage

    global stage,folder,anchors
    folder=WORK/target
    folder.mkdir(exist_ok=True)
    plan=json.loads((WORK/'timing.json').read_text(encoding='utf-8'))
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_EEVEE'
    scene.eevee.taa_render_samples=samples
    scene.render.threads_mode='FIXED'
    scene.render.threads=4 if target in REPAIR_PARTS else 5
    scene.render.resolution_x,scene.render.resolution_y=SIZE
    scene.render.resolution_percentage=percent
    scene.render.fps=FPS
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.quality=96
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.22
    stage=SkiLiftLongStage(plan)
    stage.apply(0)
    if target in ('frames','frames-a','repair-a'):
        bpy.context.preferences.filepaths.save_version=0
        name='ski-lift-landscape-revised.blend' if target=='repair-a' else 'ski-lift-landscape.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(WORK/name))
    path=folder/'anchors.json'
    anchors=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    print(f"Landscape lift: {plan['count']} frames, {len(bpy.data.objects)} objects",flush=True)


def render_frames(numbers):
    import bpy
    from pilatus_rtx import gpu_report

    start=time.perf_counter()
    stage.scene.render.use_file_extension=True
    gpu_verified=False
    for frame in numbers:
        name=folder/f'{frame:05}.jpg'
        if str(frame) in anchors and name.is_file() and (folder/'gpu.json').exists():
            continue
        stage.scene.frame_set(frame+1)
        anchors[str(frame)]=stage.apply(frame)
        stage.scene.render.filepath=str(name)
        bpy.ops.render.render(write_still=True)
        if not gpu_verified and not (folder/'gpu.json').exists():
            report=gpu_report()
            (folder/'gpu.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            gpu_verified=True
    staging=folder/'anchors.next'
    staging.write_text(json.dumps(anchors,separators=(',',':')),encoding='utf-8')
    os.replace(staging,folder/'anchors.json')
    print(f'{numbers[0]:05}-{numbers[-1]:05} | {time.perf_counter()-start:.1f}s',flush=True)


def render_sequence(numbers):
    """Use Eevee's animation path for contiguous ranges so it can retain render state."""
    import bpy

    start=time.perf_counter()
    scene=stage.scene
    visited=set()
    errors=[]

    def apply_frame(s,_depsgraph=None):
        frame=s.frame_current
        if numbers[0]<=frame<=numbers[-1]:
            try:
                anchors[str(frame)]=stage.apply(frame)
                visited.add(frame)
            except Exception as error:
                errors.append(error)

    handlers=bpy.app.handlers.frame_change_pre
    original=(scene.frame_start,scene.frame_end,scene.render.filepath)
    handlers.append(apply_frame)
    try:
        scene.frame_start=numbers[0]
        scene.frame_end=numbers[-1]
        scene.render.filepath=str(folder/'#####')
        bpy.ops.render.render(animation=True)
        if errors:
            raise RuntimeError('Picture update in the animation callback failed.') from errors[0]
        if visited!=set(numbers) or any(not (folder/f'{f:05}.jpg').exists() for f in numbers):
            raise RuntimeError('The animation callback or encoder missed a frame.')
    finally:
        handlers.remove(apply_frame)
        scene.frame_start,scene.frame_end,scene.render.filepath=original
    staging=folder/'anchors.next'
    staging.write_text(json.dumps(anchors,separators=(',',':')),encoding='utf-8')
    os.replace(staging,folder/'anchors.json')
    print(f'{numbers[0]:05}-{numbers[-1]:05} | {time.perf_counter()-start:.1f}s',flush=True)


def critical_points(plan):
    beats=plan['beats']
    labels={
        'support':'these little rollers','release':'lower jaw swings','boarding':'seat takes',
        'accelerate':'the gap stops','close':'spring closes','detachable':'in the same time',
    }
    points={}
    for beat in beats:
        words=[w['text'].casefold().strip(',.!?') for w in beat['words']]
        match=labels.get(beat['id'],'').split()
        index=next((i for i in range(len(words)) if match and words[i:i+len(match)]==match),None)
        points[beat['id']]=(beat['words'][index]['frame'] if index is not None
                            else (beat['frame']+beat['stop'])//2)
    return points


def proof_selection(plan):
    points=critical_points(plan)
    stills={0,plan['count']-1}
    for beat in plan['beats']:
        a,b=beat['frame'],beat['stop']-1
        stills.update(round(a+(b-a)*u) for u in (.12,.55,.87))
    clips={}
    for name in ('opening','release','boarding','close','detachable'):
        f=points[name]
        clips[name]=list(range(f-21,f+31))
        stills.update(clips[name])
    return sorted(stills),clips


REPAIR_PARTS=('repair-a','repair-b','repair-c','repair-d')


def repair_selection(plan,target):
    beats={b['id']:b for b in plan['beats']}
    if target in REPAIR_PARTS:
        affected=[*range(beats['fixed']['frame']),*range(beats['ending']['frame'],plan['count'])]
        # Keep the two running partitions intact and share the remaining third.
        last_third=len(affected)*2//3
        cuts=(0,len(affected)//3,last_third,(last_third+len(affected))//2,len(affected))
        i=REPAIR_PARTS.index(target)
        return affected[cuts[i]:cuts[i+1]]
    if target=='repair-check':
        return [54,55,56,1360,1430,1470,1515,1554,1600,1660,
                3700,3715,3730,3765,3830,3900]
    points=critical_points(plan)
    clips={
        'mountains':list(range(54,70)),
        'release':list(range(points['release']-39,points['release']+51,2)),
        'close':list(range(points['close']-31,points['close']+65,2)),
    }
    extra=[1360,1430,1470,1515,1554,1600,1660,3700,3715,3730,3765,3830,3900]
    return sorted({*extra,*(f for clip in clips.values() for f in clip)})


def run(target,percent,samples,frames_per_batch):
    from render import BENCHMARK, WINDOWS_IMPORTS, blender_session, gpu_used

    work=WORK/f'{target}-cli'
    work.mkdir(exist_ok=True)
    if not (work/'input.blend').exists():
        shutil.copyfile(BENCHMARK.parent/'passenger-mcp/pilatus-3d-passenger.blend',work/'input.blend')
    plan=json.loads((WORK/'timing.json').read_text(encoding='utf-8'))
    if target.startswith('repair-'):
        numbers=repair_selection(plan,target)
    elif target.startswith('proof'):
        numbers,clips=proof_selection(plan)
        (WORK/'proof-clips.json').write_text(json.dumps(clips),encoding='utf-8')
    elif target=='benchmark':
        b=plan['beats'][7]
        numbers=list(range(b['frame']+70,b['frame']+107))
    elif target=='frames-a':
        numbers=list(range(plan['count']//2))
    elif target=='frames-b':
        numbers=list(range(plan['count']//2,plan['count']))
    else:
        numbers=list(range(plan['count']))
    artifacts=WORK/target
    if (artifacts/'anchors.json').exists() and (artifacts/'gpu.json').exists():
        done=json.loads((artifacts/'anchors.json').read_text(encoding='utf-8'))
        remaining=[i for i in numbers if str(i) not in done or not (artifacts/f'{i:05}.jpg').exists()]
    else:
        remaining=numbers
    if not remaining:
        return
    _,total=gpu_used()
    paths=[str(ROOT/'video_workflows/motion_labs_3d'),str(ROOT/'video_workflows')]
    with blender_session('cli',work) as (env,_):
        exe=[sys.executable,'-c',WINDOWS_IMPORTS+'from blender_cli.cli import main; main()','exec','-c']
        def call(code):
            result=subprocess.run(exe+[code],env=env,capture_output=True,text=True,encoding='utf-8',
                                  errors='replace',timeout=275)
            if result.returncode or 'Traceback (most recent call last)' in result.stdout:
                raise RuntimeError('\n'.join((result.stderr,result.stdout)))
            print(result.stdout.strip(),flush=True)
        call(f'import sys; sys.path[:0]={paths!r}; import ski_lift_render as lift; lift.initialize({target!r},{percent},{samples})')
        call(f'import ski_lift_render as lift; lift.render_frames({remaining[:1]!r})')
        if not (artifacts/'gpu.json').exists():
            raise RuntimeError('Smoke frame did not verify NVIDIA Vulkan.')
        for i in range(1,len(remaining),frames_per_batch):
            used,_=gpu_used()
            if used>=total-500:
                raise RuntimeError(f'VRAM consumption {used} MiB exceeds the render budget.')
            batch=remaining[i:i+frames_per_batch]
            routine=('render_sequence' if (target=='benchmark' or target.startswith('frames') or target in REPAIR_PARTS) and
                     batch[-1]-batch[0]+1==len(batch) else 'render_frames')
            call(f'import ski_lift_render as lift; lift.{routine}({batch!r})')
    missing=[i for i in numbers if not (artifacts/f'{i:05}.jpg').is_file()]
    if missing:
        raise RuntimeError(f'Missing frames {missing[:12]}.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('target',choices=('proof','proof-retake','benchmark','frames','frames-a','frames-b',
                                    'repair-check','repair-proof',*REPAIR_PARTS))
    p.add_argument('--percent',type=int)
    p.add_argument('--samples',type=int)
    args=p.parse_args()
    proof=args.target.startswith('proof') or args.target in ('repair-check','repair-proof')
    run(args.target,args.percent or (40 if proof else 100),args.samples or (4 if proof else 5),120)
