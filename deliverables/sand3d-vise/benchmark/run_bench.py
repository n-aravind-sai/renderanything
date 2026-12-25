"""Guarded GPU benchmark. Run inside renderanything with python run_bench.py cycles|eevee|probe smoke|run."""
import sys,os,subprocess,json,time,threading,ctypes,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=ROOT/'.cache/sand3d-study/bench'
sys.path.insert(0,str(ROOT/'renders/previews/pilatus-rtx/blender-tool-benchmark'))
from benchmark import blender_session,WINDOWS_IMPORTS

def monitor(pid,stop,folder):
    from ctypes import wintypes as w
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.OpenProcess.restype=w.HANDLE
    handle=k.OpenProcess(0x1000,False,pid)
    if not handle: raise ctypes.WinError(ctypes.get_last_error())
    def measure():
        i,a,b,c,d,e,f=[ctypes.c_ulonglong() for _ in range(7)]
        if not k.GetSystemTimes(*map(ctypes.byref,[i,a,b])):raise ctypes.WinError()
        if not k.GetProcessTimes(w.HANDLE(handle),*map(ctypes.byref,[c,d,e,f])):raise ctypes.WinError()
        return (time.time(),a.value+b.value,i.value,e.value+f.value)
    with (folder/'cpu.csv').open('w') as out:
        out.write('unix_s,blender_cpu_percent,system_cpu_percent\n')
        prev=measure()
        while True:
            finished=stop.wait(.5)
            sample=measure()
            dt,total,idle,process=[n-o for n,o in zip(sample,prev)]
            if total and dt>.05:
                out.write(f'{sample[0]:.5f},{process/(dt*1e5*os.cpu_count()):.3f},{100*(1-idle/total):.3f}\n')
                out.flush()
            prev=sample
            if finished:break
    k.CloseHandle(w.HANDLE(handle))

def run(engine,mode):
    assert engine in ('cycles','eevee','probe') and mode in ('smoke','run')
    folder=WORK/(engine+'-'+mode)
    folder.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(HERE.parent/'V100.blend',folder/'input.blend')
    with blender_session('cli',folder) as (env,elapsed):
        def execute(code):
            p=subprocess.run([sys.executable,'-c',WINDOWS_IMPORTS+'from blender_cli.cli import main; main()','exec','-c',code],env=env,timeout=300,text=True,capture_output=True,encoding='utf-8')
            print(p.stdout[-1800:],p.stderr[-1500:],flush=True)
            p.check_returncode()
            return p.stdout.strip()
        result=execute(f"import os,sys;sys.path.insert(0,{str(HERE)!r});import motionbench;result=motionbench.inspect()")
        if engine=='probe':return
        pid=json.loads(result.splitlines()[-1])['pid']
        stop=threading.Event()
        t=threading.Thread(target=monitor,args=(pid,stop,folder),daemon=True)
        t.start()
        gpu_file=(folder/'nvidia.csv').open('w')
        gpu=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,utilization.gpu,memory.used,temperature.gpu,power.draw','--format=csv,nounits','-lms','500'],stdout=gpu_file,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            execute(f"import motionbench;result=motionbench.prepare({str(folder)!r},{engine!r},{mode!r})")
            if not t.is_alive(): raise RuntimeError('CPU monitor failed')
            frames=([0,4,8,12,16,20,24,28,32,36,40,45,50,54,58,62,66,70,74,78,82,86,89] if mode=='smoke' else list(range(90)))
            for j in range(0,len(frames),90):
                execute(f"import motionbench;result=motionbench.batch({frames[j:j+90]!r})")
                if not t.is_alive():raise RuntimeError('CPU logger stopped')
        finally:
            stop.set()
            t.join(3)
            gpu.terminate()
            gpu.wait(timeout=5)
            gpu_file.close()
    print('Complete',folder,flush=True)
if __name__=='__main__': run(*sys.argv[1:])
