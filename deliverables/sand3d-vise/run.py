"""Run from this repository with python deliverables/sand3d-vise/run.py [check|proof|studio]."""
import sys, subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / '.cache/sand3d-study'
sys.path.insert(0, str(ROOT/'renders/previews/pilatus-rtx/blender-tool-benchmark'))
from benchmark import blender_session, WINDOWS_IMPORTS
mode = sys.argv[1] if len(sys.argv)>1 else 'proof'
assert mode in ('check','proof','studio','angles','scene','verify')
with blender_session('cli', CACHE) as (env,elapsed):
    src = f"""import sys, bpy
sys.path[:0] = {[str(CACHE/'site'),str(HERE)]!r}
import sand3d
print(sand3d.__version__, bpy.app.version_string)"""
    if mode == 'verify':
        src += f"""
with bpy.data.libraries.load({str(HERE/'V100.blend')!r}) as (data, dest):
    dest.scenes = list(data.scenes)
    dest.workspaces = [n for n in data.workspaces if n=='Layout']
scn=dest.scenes[0]
space=next(a.spaces.active for w in dest.workspaces for screen in w.screens for a in screen.areas if a.type=='VIEW_3D')
assert abs(space.region_3d.view_distance-425)<.01
assert scn.camera and scn.objects.get('Lead screw') and scn.objects.get('Carriage')
result=dict(camera=scn.camera.name,objects=len(scn.objects),scale=scn.unit_settings.scale_length)"""
    elif mode != 'check':
        src += f'\nimport vise\nresult=vise.main({mode!r})'
    proc = subprocess.run([sys.executable,'-c', WINDOWS_IMPORTS+'from blender_cli.cli import main; main()', 'exec','-c',src],env=env,timeout=300)
    sys.exit(proc.returncode)
