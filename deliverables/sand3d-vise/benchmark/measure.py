"""Summarize render-only data and copy raw records for independent inspection."""
from pathlib import Path
import json,statistics,csv,shutil
import numpy as np
from PIL import Image

HERE=Path(__file__).parent
CACHE=HERE.resolve().parents[2]/'.cache/sand3d-study/bench'
def metrics(engine):
    folder=CACHE/(engine+'-run')
    logs=HERE/'measurements'/engine
    logs.mkdir(parents=True,exist_ok=True)
    for name in ['cpu.csv','nvidia.csv','time.jsonl','gpu-safety.json','settings.json']:
        shutil.copyfile(folder/name,logs/name)
    rows=[json.loads(line) for line in (folder/'time.jsonl').read_text().splitlines()]
    assert [r['frame'] for r in rows]==list(range(90))
    a=rows[0]['start']
    b=rows[-1]['start']+rows[-1]['seconds']
    cpu=np.loadtxt(folder/'cpu.csv',delimiter=',',skiprows=1)
    cpu=cpu[(cpu[:,0]>=a)&(cpu[:,0]<b)]
    dt=[r['seconds'] for r in rows]
    g=json.loads((folder/'gpu-safety.json').read_text())
    assert not g['trip']
    def frame(i):
        with Image.open(folder/'frames'/f'{i:03}.png') as im:
            assert im.size==(960,640)
            return np.array(im.convert('RGB'),dtype=np.float32)
    start=frame(0)
    last=start
    floor=[]
    held=[]
    for i in range(1,90):
        cur=frame(i)
        diff=abs(cur-last)
        floor.append(float(diff[446:594,45:185].mean()))
        if 41<=i<=49: held.append(float(diff.mean()))
        last=cur
    return dict(total=sum(dt),elapsed=b-a,first=dt[0],steady=statistics.mean(dt[1:]),mean=statistics.mean(dt),
                proc=100*sum(r['cpu_seconds'] for r in rows)/(12*sum(dt)),system=cpu[:,2].mean(),
                peak_proc=cpu[:,1].max(),peak_system=cpu[:,2].max(),
                cpu_after=100*sum(r['cpu_seconds'] for r in rows[1:])/(12*sum(dt[1:])),
                peak_temp=g['peak_temperature_c'],peak_vram=g['peak_used_mib'],start_temp=g['initial']['temperature_c'],
                seam=float(abs(start-last).mean()),floor_change=statistics.mean(floor),pause_change=statistics.mean(held))
if __name__=='__main__':
    scores={k:metrics(k) for k in ['cycles','eevee']}
    out=json.dumps(scores,indent=2)
    print(out)
    (HERE/'measurements'/'summary.json').write_text(out)
