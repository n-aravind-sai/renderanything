"""Run a single guarded V100 workshop test. Usage: python run.py proof|preview|full|resume"""
from pathlib import Path
import time,sys,os,threading,shutil,json,subprocess
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'benchmark'))
from run_bench import monitor,blender_session,WINDOWS_IMPORTS,ROOT
WORK=ROOT/'.cache/sand3d-study/workshop'
mode=sys.argv[1]
assert mode in ['proof','preview','full','resume','sample','inspect']
job='full' if mode=='resume' else mode
folder=WORK/job
folder.mkdir(parents=True,exist_ok=True)
shutil.copyfile(HERE.parent/'V100.blend',folder/'input.blend')
if mode=='resume':
    for name in ('gpu-safety.json','cpu.csv','nvidia.csv','blender.log'):
        if (folder/name).exists():shutil.copyfile(folder/name,folder/(str(int(time.time()))+'-'+name))
with blender_session('cli',folder) as (env,elapsed):
    def run(code):
        p=subprocess.run([sys.executable,'-c',WINDOWS_IMPORTS+'from blender_cli.cli import main; main()','exec','-c',code],env=env,timeout=300,text=True,capture_output=True,encoding='utf-8')
        print(p.stdout[-1000:],p.stderr[-1200:],flush=True)
        p.check_returncode()
        return p.stdout.strip()
    pid=int(run(f"import sys,os;sys.path[:0]={[str(HERE),str(HERE.parent/'benchmark')]!r}; result=os.getpid()").splitlines()[-1])
    stop=threading.Event()
    cpu=threading.Thread(target=monitor,args=(pid,stop,folder),daemon=True)
    cpu.start()
    gf=(folder/'nvidia.csv').open('w')
    proc=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,utilization.gpu,memory.used,temperature.gpu,power.draw','--format=csv,nounits','-lms','500'],stdout=gf,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        run(f"import workshop as w;result=w.prepare({str(folder)!r},{job!r},{mode=='resume'!r})")
        frames=dict(proof=[0,45,76,128],preview=list(range(0,150,3))+[149],sample=[0,38,59,83,117,149],full=list(range(150)),inspect=[42])[job]
        if mode=='resume':
            from PIL import Image
            done=set()
            for l in (folder/'time.jsonl').read_text().splitlines():
                i=json.loads(l)['frame']
                with Image.open(folder/'frames'/f'{i:03d}.png') as im:
                    assert im.size==(1080,1920)
                    im.verify()
                done.add(i)
            frames=[i for i in frames if i not in done]
        if not cpu.is_alive() or proc.poll() is not None: raise RuntimeError('Monitoring failed')
        for i in range(0,len(frames),25):
            run(f"import workshop as w;result=w.batch({frames[i:i+25]!r})")
            if not cpu.is_alive() or proc.poll() is not None:raise RuntimeError('Monitoring interrupted')
    finally:
        stop.set()
        cpu.join(3)
        proc.terminate()
        proc.wait(timeout=5)
        gf.close()
