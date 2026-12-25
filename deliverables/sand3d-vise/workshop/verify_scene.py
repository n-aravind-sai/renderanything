"""Reopen the saved animation through the workstation guard and check the delivered timeline."""
from pathlib import Path
import sys,shutil,json,subprocess
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'benchmark'))
from run_bench import blender_session,WINDOWS_IMPORTS,ROOT
dir=ROOT/'.cache/sand3d-study/workshop/verify'
dir.mkdir(parents=True,exist_ok=True)
shutil.copyfile(HERE/'V100-workshop.blend',dir/'input.blend')
with blender_session('cli',dir) as (env,_):
    code="""import bpy,math
from mathutils import Vector
sc=bpy.context.scene
assert sc.frame_start==0 and sc.frame_end==149 and sc.render.fps==30
assert (sc.render.resolution_x,sc.render.resolution_y)==(1080,1920)
assert sc.cycles.device=='GPU' and sc.cycles.denoiser=='OPTIX' and sc.cycles.samples==16
o=sc.objects
poses=[]
for i in range(150):
    sc.frame_set(i)
    angle=o['Spindle axis'].rotation_euler.x
    shift=o['Moving parts'].location.x
    assert abs(angle-1.57079632679*shift)<.0001
    center=o['Handle'].matrix_world@Vector((0,0,49))
    grip=o['Revolving grip'].matrix_world.translation
    assert (center-grip).length<.002
    assert abs(o['44 mm stock'].location.z-157)<.001 if i>=29 else o['44 mm stock'].location.z>=157
    assert abs(o['Product view'].data.lens-40.5)<.001
    if i in [0,29,34,72,111,122,149]:
        poses.append(dict(frame=i,jaw_mm=round(52+shift,3),turns=round(-angle/(math.pi*2),3),stock_z=round(o['44 mm stock'].location.z,2)))
assert poses[0]['jaw_mm']==52 and poses[-1]['jaw_mm']==44 and poses[-1]['turns']==2
result=dict(poses=poses,verified_frames=150,grip_registration_mm=0.002)"""
    r=subprocess.run([sys.executable,'-c', WINDOWS_IMPORTS+'from blender_cli.cli import main;main()','exec','-c',code],env=env,capture_output=True,text=True,timeout=90)
    print(r.stdout,r.stderr)
    r.check_returncode()
    (HERE/'measurements').mkdir(exist_ok=True)
    (HERE/'measurements/scene-check.json').write_text(json.dumps(json.loads(r.stdout.strip().splitlines()[-1]),indent=2))
