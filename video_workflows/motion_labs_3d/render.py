"""Render numbered proof frames or final frames with the pinned Blender CLI."""
import argparse
import json
import math
import shutil
import subprocess
import sys

from episodes import EPISODES, ROOT, WORK


BENCHMARK = ROOT / 'renders/previews/pilatus-rtx/blender-tool-benchmark'
sys.path.insert(0,str(BENCHMARK))
from benchmark import blender_session, WINDOWS_IMPORTS


def gpu_used():
    value = subprocess.check_output(
        ['nvidia-smi','--query-gpu=name,memory.used,memory.total','--format=csv,noheader,nounits'],
        text=True,creationflags=subprocess.CREATE_NO_WINDOW)
    name,used,total = (piece.strip() for piece in value.splitlines()[0].split(','))
    if name!='NVIDIA GeForce RTX 4050 Laptop GPU':
        raise RuntimeError(f'Expected the RTX 4050 laptop GPU, got {name}.')
    return int(used),int(total)


def picks(plan, episode):
    beats=plan['beats']
    tagged={(b['frame']+round((b['stop']-b['frame']-1)*p))
            for b in beats for p in (0,.50,.88)}
    tagged.update((6,plan['count']-1))
    if episode=='chairlift':
        event=beats[2]['frame']+round(.94*(beats[2]['stop']-beats[2]['frame']))
        tagged.update(beats[5]['frame']+round(p*(beats[5]['stop']-beats[5]['frame']-1)) for p in (.25,.66,.96))
    else:
        event=beats[3]['frame']+round(.54*(beats[3]['stop']-beats[3]['frame']))
    tagged.update(range(event-15,event+16))
    return sorted(tagged)


def repair_frames(plan,episode,proof=False):
    b=plan['beats']
    if episode=='chairlift':
        if proof:
            return sorted(set([121,142,174,181,198,510,511,547,572,583,586,598,630,659,672,694,701]
                              +list(range(363,385))))
        return [*range(b[1]['frame'],b[1]['stop']),
                *range(b[4]['frame'],b[5]['frame']+math.ceil(.21*(b[5]['stop']-b[5]['frame'])))]
    if proof:
        return sorted({124,157,208,261,319,384,530,567,614,687,708,*range(454,475)})
    return list(range(b[1]['frame'],b[5]['frame']))


def render(episode, kind, percentage=None, samples=None):
    folder=WORK/episode
    plan=json.loads((folder/'timing.json').read_text(encoding='utf-8'))
    reviewing=kind.startswith('proof')
    if kind.startswith('proof-close'):
        numbers=[511,547,572,583,586,598,630,659,672]
    elif kind.endswith('-fixes'):
        numbers=repair_frames(plan,episode,reviewing)
    else:
        numbers=picks(plan,episode) if reviewing else list(range(plan['count']))
    percentage=percentage or (42 if reviewing else 100)
    samples=samples or (7 if reviewing else 12)
    _,total=gpu_used()
    limit=total-500
    run=folder/f'{kind}-cli'
    run.mkdir(exist_ok=True)
    source=BENCHMARK.parent/'passenger-mcp/pilatus-3d-passenger.blend'
    if not (run/'input.blend').exists():
        shutil.copyfile(source,run/'input.blend')
    with blender_session('cli',run) as (env,started):
        env['PYTHONPATH']=str(ROOT/'video_workflows/motion_labs_3d')+';'+env['PYTHONPATH']
        exe=[sys.executable,'-c',WINDOWS_IMPORTS+'from blender_cli.cli import main; main()','exec','-c']
        paths=[str(ROOT/'video_workflows/motion_labs_3d'),str(ROOT/'video_workflows')]
        def call(code):
            result=subprocess.run(exe+[code],env=env,capture_output=True,text=True,
                                  encoding='utf-8',errors='replace',timeout=280)
            sys.stdout.write(result.stdout)
            sys.stdout.flush()
            if result.returncode or 'Traceback (most recent call last)' in result.stdout:
                raise RuntimeError(result.stderr or result.stdout)
            return result.stdout
        call(f'import sys; sys.path[:0]={paths!r}; import picture; picture.initialize({episode!r},{kind!r},{percentage},{samples})')
        # Verify a frame on the explicitly selected device before starting the sequence.
        call(f'import picture; picture.frames({numbers[:1]!r})')
        report_path=folder/kind/'gpu.json'
        if not report_path.is_file():
            raise RuntimeError('The smoke frame did not return a Vulkan GPU report.')
        for begin in range(1,len(numbers),60):
            used,_=gpu_used()
            if used>limit:
                raise RuntimeError(f'VRAM use {used} MiB exceeds the {limit} MiB render budget.')
            batch=numbers[begin:begin+60]
            call(f'import picture; picture.frames({batch!r})')
    missing=[f for f in numbers if not (folder/kind/f'{f:04}.png').is_file()]
    if missing:
        raise RuntimeError(f'Missing Blender frames: {missing[:12]}')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('episode',choices=(*EPISODES,'both'))
    p.add_argument('kind',choices=('proof','proof-revised','proof-final','frames','proof-fixes','proof-close-clear','frames-fixes'))
    p.add_argument('--percent',type=int)
    p.add_argument('--samples',type=int)
    a=p.parse_args()
    for episode in EPISODES if a.episode=='both' else (a.episode,):
        render(episode,a.kind,a.percent,a.samples)
