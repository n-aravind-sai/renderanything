"""Render the mechanism batch on the pinned NVIDIA Blender service."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

from mechanism_batch import FPS, ROOT, SHORTS, SIZE, WORK
from approved_short_revisions import EPISODES as REVISIONS, WORK as REVISION_WORK
from checkout_scanner import KEY as CHECKOUT, SLUG as CHECKOUT_SLUG
from continuous_mechanisms import EPISODES as CONTINUOUS, SPACE, PHONE, BRAKE
from induction_mode_a import KEY as MODE_A, SLUG as MODE_A_SLUG
from landing_plow import EPISODES as LANDING_PLOW, JET, PLOW
from movie_mechanisms import FILMS
from nov29_shorts import EPISODES as NOV29, BOLT, CART, PILOT, PILOT_FULL
from parade_balloon import KEY as PARADE, SLUG as PARADE_SLUG
from tire_mode_a import KEY as TIRE_A, SLUG as TIRE_A_SLUG
from sorter_jet_bridge import EPISODES as TRANSPORT, SORTER, BRIDGE
from truck_chains import KEY as CHAIN, WORK as CHAIN_WORK
from subway_gap import KEY as SUBWAY, WORK as SUBWAY_WORK
from dry_pipe_valve import KEY as DRY_PIPE, WORK as DRY_PIPE_WORK

REALISM_DIRECTORY = 'pilatus-realism-revision'
REALISM_RANGES = ('proof-realism', 'proof-realism-contact', 'proof-realism-retake', 'frames-realism')

def selections(plan):
    stills=set()
    clips=[]
    for beat in plan['beats']:
        start,end=beat['frame'],beat['stop']
        stills.update(start+round((end-start-1)*u) for u in (.02,.25,.49,.68,.87,.98))
        center=start+round((end-start-1)*.53)
        clips.append(range(max(start,center-20),min(end,center+24)))
    if plan['slug'] in {episode['slug'] for episode in CONTINUOUS.values()}:
        middle = plan['beats'][1]
        stills.update((0, middle['frame'], middle['stop']-1, plan['count']-1))
        clips = [range(max(middle['frame'], middle['frame'] + offset-8),
                       min(middle['stop'], middle['frame'] + offset+13))
                 for offset in (0, (middle['stop']-middle['frame'])//2,
                                middle['stop']-middle['frame']-16)]
    elif plan['slug']==MODE_A_SLUG:
        cue=plan['events']
        points=(0,17,36,62,plan['beats'][1]['frame'],cue['press'],cue['drop'],cue['click'],
                cue['swap']+14,cue['coil']-23,cue['coil']+26,cue['field']+25,cue['current']+33,
                cue['boil']+29,cue['whole']+39,plan['count']-1)
        stills.update(i for i in points if 0<=i<plan['count'])
        clips=[range(0,74),range(cue['drop']-8,cue['drop']+19),range(cue['click']-8,cue['click']+19),
               range(cue['coil']-29,cue['coil']+49),range(cue['boil']-3,cue['boil']+28),
               range(cue['whole']-11,cue['whole']+30)]
    elif plan['slug']==TIRE_A_SLUG:
        cue=plan['events']
        points=(0,19,cue['past'],cue['grooves']+8,cue['cuts']+14,cue['sipes']+12,
                cue['flex']+19,cue['pull']+22,cue['edges']+18,cue['replay']+100,
                cue['stop']+14,plan['count']-1)
        stills.update(points)
        clips=[range(cue[name]-12,cue[name]+28) for name in ('past','grooves','cuts','flex','pull')]
        clips.append(range(cue['replay']+52,cue['replay']+110))
    elif plan['slug']==PARADE_SLUG:
        cue=plan['events']
        stills.update((0,18,cue['ropes']+9,cue['drag']+20,cue['fifteen']+16,
                       cue['thirty']+19,cue['four']+13,cue['gauge']+8,cue['ground']+12,plan['count']-1))
        clips=[range(0,48),range(cue['drag']-9,cue['drag']+21),
               range(cue['thirty']-11,cue['thirty']+28),range(cue['ground']-41,cue['ground']-4)]
    elif plan['slug']==CHECKOUT_SLUG:
        cue=plan['events']
        stills.update((0, 27, 72, 144, 249, 270, 292, 316, 352, 392, 426,
                       cue['replay'], cue['sweep']+19, cue['return']+24, plan['count']-1))
        clips=[range(0,42),range(plan['beats'][2]['frame']+9,plan['beats'][2]['frame']+52),
               range(cue['sweep']+4,cue['sweep']+39),range(cue['return']+11,plan['count'])]
    elif plan['slug']==TRANSPORT[SORTER]['slug']:
        cue=plan['events']
        stills.update((0,21,44,72,cue['pin'],cue['switch']+21,cue['diagonal']+10,
                       cue['contact']+6,plan['beats'][3]['frame']+36,plan['count']-1))
        clips=[range(0,46),range(cue['pin']-9,cue['pin']+13),
               range(cue['diagonal']-10,cue['diagonal']+20),
               range(cue['contact']-11,cue['contact']+20)]
    elif plan['slug']==TRANSPORT[BRIDGE]['slug']:
        cue=plan['events']
        stills.update((0,27,66,cue['struts']+18,cue['wheel']+14,cue['rolls']+12,
                       cue['lift']+12,cue['first']+12,cue['follow']+15,plan['count']-1))
        clips=[range(0,48),range(cue['struts']-9,cue['struts']+24),
               range(cue['rolls']-10,cue['rolls']+22),range(cue['follow']-10,cue['follow']+22)]
    return sorted(stills),clips


def initialize(key,kind):
    import bpy
    from checkout_scanner_scene import CheckoutStage
    from induction_scene import InductionStage
    from induction_mode_a_scene import InductionModeAStage
    from parade_balloon_scene import ParadeStage
    from tire_scene import TireStage
    from tire_mode_a_scene import TireModeAStage
    from wing_scene import WingStage

    global stage,output,anchors
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    work={CHAIN:CHAIN_WORK,SUBWAY:SUBWAY_WORK,DRY_PIPE:DRY_PIPE_WORK}.get(
        key,(REVISION_WORK if key in REVISIONS else WORK)/key)
    old_plan=json.loads((work/'timing.json').read_text(encoding='utf-8'))
    whole=kind in ('proof-whole','frames-whole')
    if whole:
        work=work/'whole-scene-revision'
    realism=kind in REALISM_RANGES
    if realism:
        work=work/REALISM_DIRECTORY
    output=work/kind
    output.mkdir(exist_ok=True)
    plan=json.loads((work/'timing.json').read_text(encoding='utf-8')) if whole else old_plan
    scene=bpy.context.scene
    scene.render.engine='BLENDER_EEVEE'
    scene.render.fps=FPS
    scene.render.threads_mode='FIXED'
    scene.render.threads=4
    scene.render.resolution_x,scene.render.resolution_y=SIZE
    full=kind.startswith('frames')
    scene.render.resolution_percentage=100 if full else 44
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=96
    scene.eevee.taa_render_samples=(10 if key in (MODE_A,TIRE_A,PARADE,CHECKOUT) else 8) if full else 6
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.32
    if key==SUBWAY:
        from subway_gap_scene import UnionSquare
        scene.eevee.taa_render_samples=8 if full else 7
        stage=UnionSquare(plan)
        scene.eevee.use_raytracing=kind=='stills-lighting'
    elif key==DRY_PIPE:
        from dry_pipe_valve_scene import DryPipeStage
        scene.eevee.taa_render_samples=10 if full else 7
        stage=DryPipeStage(plan)
        scene.eevee.use_raytracing=kind=='stills-lighting'
    elif key==CHAIN:
        from truck_chains_scene import ChainTruck
        scene.eevee.taa_render_samples=14 if full else 8
        stage=ChainTruck(plan)
        if kind=='proof-lighting':
            scene.eevee.use_raytracing=True
    elif key in REVISIONS:
        from approved_revision_scenes import STAGES
        scene.eevee.taa_render_samples=16 if full else 10
        stage=STAGES[key](plan)
    elif key in FILMS:
        from movie_mechanism_scene import STAGES
        stage = STAGES[key](plan)
        if kind in ('proof-entry','frames-lighting'):
            stage.indirect()
    elif realism:
        from landing_plow_realism import STAGES
        scene.eevee.taa_render_samples=18 if full else 10
        stage=STAGES[key](plan)
    elif whole:
        from whole_scene_revision_scene import STAGES
        stage = STAGES[key](plan,old_plan)
    elif key == CART:
        from cart_wheel_scene import CartWheel
        stage = CartWheel(plan)
    elif key == BOLT:
        from wedge_bolt_scene import WedgeBolt
        stage = WedgeBolt(plan)
    elif key == PILOT:
        from pilot_valve_scene import PilotValve
        stage = PilotValve(plan)
    elif key == PILOT_FULL:
        from pilot_valve_full_cycle import PilotValveFullCycle
        stage = PilotValveFullCycle(plan)
    elif key == JET:
        from thrust_reverser_scene import ThrustReverser
        stage = ThrustReverser(plan)
    elif key == PLOW:
        from snowplow_scene import SnowplowTripEdge
        stage = SnowplowTripEdge(plan)
    elif key in CONTINUOUS:
        from continuous_mechanism_scene import STAGES
        stage = STAGES[key](plan)
    elif key == SORTER:
        from package_sorter_scene import PackageSorter
        stage = PackageSorter(plan)
    elif key == BRIDGE:
        from jet_bridge_scene import JetBridge
        stage = JetBridge(plan)
    else:
        stage={'induction':InductionStage,'wing':WingStage,'tires':TireStage,
               MODE_A:InductionModeAStage,TIRE_A:TireModeAStage,PARADE:ParadeStage,
               CHECKOUT:CheckoutStage}[key](plan)
    stage.apply(0)
    path=output/'anchors.json'
    anchors=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    if kind in ('frames','frames-a','frames-gust','frames-whole','frames-realism'):
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(work/'scene.blend'))
    print(f'{key} | {len(bpy.data.objects)} objects | {plan["count"]} output frames',flush=True)


def batch(numbers, smoke=False):
    import bpy
    from pilatus_rtx import gpu_report

    started=time.perf_counter()
    scene=stage.scene
    contiguous=len(numbers)>1 and numbers[-1]-numbers[0]+1==len(numbers)
    if contiguous:
        errors=[]
        visited=set()

        def update(scene,_depsgraph=None):
            try:
                index=scene.frame_current
                anchors[str(index)]=stage.apply(index)
                visited.add(index)
            except Exception as error:
                errors.append(error)

        handlers=bpy.app.handlers.frame_change_pre
        handlers.append(update)
        try:
            scene.frame_start,scene.frame_end=numbers[0],numbers[-1]
            scene.render.filepath=str(output/'####')
            bpy.ops.render.render(animation=True)
        finally:
            handlers.remove(update)
        if errors:
            raise RuntimeError('Motion could not be evaluated during render.') from errors[0]
        if not set(numbers)<=visited:
            raise RuntimeError('Blender skipped an animation frame.')
    else:
        for frame in numbers:
            scene.frame_set(frame+1)
            anchors[str(frame)]=stage.apply(frame)
            scene.render.filepath=str(output/f'{frame:04}.jpg')
            bpy.ops.render.render(write_still=True)
    if any(not (output/f'{f:04}.jpg').is_file() for f in numbers):
        raise RuntimeError('Blender did not write all frames in the batch.')
    gpu_path=output/'gpu.json'
    if smoke or not gpu_path.exists():
        gpu_path.write_text(json.dumps(gpu_report(),indent=2),encoding='utf-8')
    temp=output/'anchors.next'
    temp.write_text(json.dumps(anchors,separators=(',',':')),encoding='utf-8')
    os.replace(temp,output/'anchors.json')
    print(f'{numbers[0]}–{numbers[-1]} | {len(numbers)} frames | {time.perf_counter()-started:.1f}s',flush=True)


def run(key,kind,only=None,*,frame_limit=None):
    from render import BENCHMARK, WINDOWS_IMPORTS, blender_session

    work={CHAIN:CHAIN_WORK,SUBWAY:SUBWAY_WORK,DRY_PIPE:DRY_PIPE_WORK}.get(
        key,(REVISION_WORK if key in REVISIONS else WORK)/key)
    if kind in ('proof-whole','frames-whole'):
        if key not in CONTINUOUS:
            raise ValueError('The exterior revision only applies to the continuous-mechanism Shorts.')
        work=work/'whole-scene-revision'
    elif kind in REALISM_RANGES:
        if key not in LANDING_PLOW:
            raise ValueError('The realism revision applies to the jet and snowplow.')
        work=work/REALISM_DIRECTORY
        work.mkdir(exist_ok=True)
        for name in ('timing.json','captions.srt','voice.wav','delivery-audio.m4a'):
            original=work.parent/name
            if not (work/name).is_file():
                shutil.copyfile(original,work/name)
    plan=json.loads((work/'timing.json').read_text(encoding='utf-8'))
    if kind in ('proof-whole','frames-whole'):
        ranges=[(b['frame'],b['stop']) for b in (plan['beats'][0],plan['beats'][2])]
        step=1 if kind=='frames-whole' else 3
        frames=sorted({f for start,stop in ranges for f in (*range(start,stop,step),stop-1)})
    elif kind in ('frames','frames-realism'):
        frames=list(range(plan['count']))
    elif kind in ('frames-a','frames-b'):
        at=plan['count']//2
        frames=list(range(at) if kind=='frames-a' else range(at,plan['count']))
    elif kind=='frames-gust':
        if key!=PARADE:
            raise ValueError('The gust retake is only for the parade-balloon episode.')
        frames=list(range(plan['beats'][1]['stop']))
    else:
        frames,clips=selections(plan)
        frames=sorted({*frames,*(f for clip in clips for f in clip)})
    if only:
        full_range_required=(kind=='frames' and key!=SUBWAY
                             or kind in ('frames-a','frames-b','frames-gust','frames-realism'))
        if min(only)<0 or max(only)>=plan['count'] or full_range_required:
            raise ValueError('Selective frames must be inside a proof or retake timeline.')
        frames=sorted(set(only))
    elif kind=='frames-retake':
        raise ValueError('Supply the specific full-resolution frames to retake.')
    target=work/kind
    saved=target/'anchors.json'
    if saved.exists() and (target/'gpu.json').exists():
        ready=json.loads(saved.read_text(encoding='utf-8'))
        frames=[f for f in frames if str(f) not in ready or not (target/f'{f:04}.jpg').is_file()]
    more=frame_limit is not None and len(frames)>frame_limit
    if more:
        frames=frames[:frame_limit]
    if not frames:
        return False
    folder=work/f'{kind}-cli'
    folder.mkdir(exist_ok=True)
    seed=folder/'input.blend'
    if not seed.exists():
        source=BENCHMARK.parent/'passenger-mcp/pilatus-3d-passenger.blend'
        if source.exists():
            shutil.copyfile(source,seed)
    paths=[str(ROOT/'video_workflows/motion_labs_3d'),str(ROOT/'video_workflows')]
    with blender_session('cli',folder) as (env,_):
        exe=[sys.executable,'-c',WINDOWS_IMPORTS+'from blender_cli.cli import main; main()','exec','-c']

        def call(code):
            result=subprocess.run(exe+[code],env=env,capture_output=True,text=True,
                                  encoding='utf-8',errors='replace',timeout=270)
            print(result.stdout.strip(),flush=True)
            log=folder/'blender.log'
            if log.exists() and 'VK_ERROR_DEVICE_LOST' in log.read_text(encoding='utf-8',errors='replace'):
                raise RuntimeError('Blender lost Vulkan device access during this batch.')
            if result.returncode or 'Traceback (most recent call last)' in result.stdout:
                raise RuntimeError(result.stderr or result.stdout)

        call(f'import sys; sys.path[:0]={paths!r}; import mechanism_render as job; job.initialize({key!r},{kind!r})')
        call(f'import mechanism_render as job; job.batch({frames[:1]!r}, smoke=True)')
        batch_size = 48
        for start in range(1,len(frames),batch_size):
            if start > 1:
                time.sleep(5)
            call(f'import mechanism_render as job; job.batch({frames[start:start+batch_size]!r})')
    return more


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=(*SHORTS,MODE_A,TIRE_A,PARADE,CHECKOUT,SORTER,BRIDGE,*CONTINUOUS,*NOV29,*LANDING_PLOW,*FILMS,*REVISIONS,CHAIN,SUBWAY,DRY_PIPE))
    parser.add_argument('kind',choices=('proof','proof-retake','proof-transfer','proof-contact','proof-entry',
                                        'frames','frames-a','frames-b','frames-gust','frames-retake',
                                        'proof-whole','frames-whole','frames-lighting',*REALISM_RANGES))
    parser.add_argument('--only',nargs='+',type=int)
    args=parser.parse_args()
    run(args.episode,args.kind,args.only)
