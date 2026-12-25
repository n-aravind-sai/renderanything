"""Summarize V100 render statistics. Windows nvidia-smi reports the host's local time."""
from pathlib import Path
from datetime import datetime
import sys,csv,json,statistics,shutil,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[2]/'.cache/sand3d-study/workshop/full'
def samples(name):
    rows=[]
    for f in sorted(WORK.glob('*'+name)):
        with f.open() as src:
            for r in list(csv.reader(src))[1:]:
                if not r:continue
                ts=float(r[0]) if name=='cpu.csv' else datetime.strptime(r[0],'%Y/%m/%d %H:%M:%S.%f').timestamp()
                rows.append([ts]+[float(v) for v in r[1:]])
    return sorted(rows)
def summarize(save=False):
    frames=[json.loads(s) for s in (WORK/'time.jsonl').read_text().splitlines() if s.strip()]
    cpu=samples('cpu.csv');gpu=samples('nvidia.csv')
    segments=[]
    for frame in frames:
        start=frame['start'];end=start+frame['seconds']
        if segments and start-segments[-1][1]<.1:segments[-1][1]=end
        else:segments.append([start,end])
    def sel(items):
        return [r for r in items if any(a<=r[0]<b for a,b in segments)]
    cpu=sel(cpu);gpu=sel(gpu)
    def stats(vals):
        assert vals
        return dict(mean=round(statistics.mean(vals),3),peak=max(vals),median=round(statistics.median(vals),3),p95=sorted(vals)[math.ceil(len(vals)*.95)-1])
    times=[r['seconds'] for r in frames]
    dur=sum(times)
    out=dict(count=len(frames),total=dur,first=times[0],wall=segments[-1][1]-segments[0][0],time=stats(times),
             after_start=statistics.mean(times[1:]),fps=len(frames)/dur,
             cpu=stats([r[1] for r in cpu]),system=stats([r[2] for r in cpu]),
             gpu=stats([r[1] for r in gpu]),memory=stats([r[2] for r in gpu]),
             temp=stats([r[3] for r in gpu]),power=stats([r[4] for r in gpu]),
             temp_first=gpu[0][3],cpu_readings=len(cpu),gpu_readings=len(gpu),active_periods=len(segments))
    out['cpu']['mean']=sum(r['cpu_seconds'] for r in frames)*100/(dur*12)
    out['stages']=[]
    for a,b,desc in [(0,29,'Seat the blank'),(30,111,'Tighten two turns'),(112,149,'Check and release the hand')]:
        t=times[a:b+1]
        if t:out['stages'].append(dict(name=desc,first=a,last=b,seconds=sum(t),average=sum(t)/len(t)))
    per=[]
    for i,f in enumerate(frames):
        a=f['start'];b=a+f['seconds']
        def avg(items,k):
            vals=[r[k] for r in items if a<=r[0]<b]
            return round(statistics.mean(vals),3) if vals else None
        per.append(dict(index=i,clip_seconds=round(i/30,4),render_seconds=round(f['seconds'],4),
            jaw_mm=round(f['gap'],2),blender_cpu_pct=round(f['blender_cpu'],3),system_cpu_pct=avg(cpu,2),
            gpu_pct=avg(gpu,1),vram_mib=avg(gpu,2),gpu_c=avg(gpu,3),power_w=avg(gpu,4)))
    if save:
        assert len(frames)==150 and [r['frame'] for r in frames]==list(range(150))
        assert all(all(v is not None for v in r.values()) for r in per)
        assert len(cpu)>dur*1.8 and len(gpu)>dur*1.8
        target=HERE/'measurements'
        target.mkdir(exist_ok=True)
        for pattern in ('*cpu.csv','*nvidia.csv','*gpu-safety.json','settings.json','time.jsonl'):
            for file in WORK.glob(pattern):shutil.copyfile(file,target/file.name)
        (target/'summary.json').write_text(json.dumps(out,indent=2))
        with (target/'per-frame.csv').open('w',newline='') as dest:
            writer=csv.DictWriter(dest,fieldnames=list(per[0]))
            writer.writeheader();writer.writerows(per)
    return out,per
if __name__=='__main__':
    stats,frames=summarize('--save' in sys.argv)
    print(json.dumps(stats,indent=2))
