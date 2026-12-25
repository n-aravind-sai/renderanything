"""Workshop benchmark on the V100. Frame zero is the first exposed frame."""
import bpy,math,time,json,os
from pathlib import Path
from operator_rig import *
HERE=Path(__file__).resolve().parent
def smooth(i,a,b):
    f=max(0,min(1,(i-a)/(b-a)));return f*f*(3-2*f)
def stroke(i):
    # Gentle initial take-up, steady rotation, then increasing resistance.
    t=max(0,min(1,(i-34)/77))
    f=.18
    return (t*t/(2*f) if t<f else 1-f-(1-t)**2/(2*f) if t>1-f else t-f/2)/(1-f)
def animate():
    carriage=sc.objects['Moving parts']
    drive=sc.objects['Screw and handle']
    axis=group('Spindle axis',(0,0,57),carriage)
    drive.parent=axis;drive.location.z=-57
    free=group('Revolving grip')
    cyl('Clamp collar',(0,0,0),11,20,steel,1,free,'X')
    cyl('Grip journal',(16,0,0),6.5,15,brass,.5,free,'X')
    cyl('Handle core',(82,0,0),14.5,122,pad,3,free,'X')
    for x in [23,142]:
        cyl('Handle ferrule',(x,0,0),15.1,5,amber,1.4,free,'X')
    cyl('Button head',(145,0,0),9,3,steel,1,free,'X')
    cyl('Key socket',(146.5,0,0),5,1,insert,.15,free,'X',6)
    stock=group('44 mm stock')
    billet=mat('Milled aluminium','a5aeb6',.355,.89,'dbe1e2',(.3,.3,6),.025)
    box('Machined blank',(0,0,-61.5),(44,86,123),billet,1.35,stock)
    # Black scribe marks and center punch on the workpiece.
    for z in [-25,-38]:
        box('Scribed line',(0,-43.03,z),(40,.1,.32),iron,0,stock)
    box('Layout line',(4,-43.04,-31),( .35,.1,47),iron,0,stock)
    cyl('Punch mark',(4,-43.05,-25),1.2,.15,iron,.05,stock,axis='Y')
    coat=body()
    grip,w1=glove('Left • crank',True)
    place,w2=glove('Right • seating',False)
    left=arm('Left',1);right=arm('Right',-1)
    sc.frame_start=0;sc.frame_end=149
    for i in range(150):
        t=stroke(i);dx=-8*t;theta=-4*pi*t
        carriage.location.x=dx;key(carriage,i)
        axis.rotation_euler.x=theta;key(axis,i,True)
        phi=radians(42)-theta
        free.location=(204.5+dx,49*sin(phi),57+49*cos(phi))
        key(free,i)
        grip.location=free.location+V((84,0,0))
        grip.rotation_euler.x=.145*cos(phi)-.052
        key(grip,i,True)
        # Stock rests across the tops of the steel ways. Take up the slack only once seated.
        drop=99*(1-smooth(i,1,29))
        stock.location=(-64,0,157+drop);key(stock,i)
        check=smooth(i,114,122)-smooth(i,123,133)
        lift=smooth(i,134,149)
        place.location=stock.location+V((0,-3*check+4*lift,4*check+58*lift))
        place.rotation_euler.x=.115*check-.05*lift
        key(place,i,True)
        coat.location.z=-12*smooth(i,0,40)+4*sin(i*.048)+7*check
        key(coat,i)
        left(i,grip.location+grip.rotation_euler.to_matrix()@w1,V((304,350,405+coat.location.z)))
        right(i,place.location+place.rotation_euler.to_matrix()@w2,V((-99,350,405+coat.location.z)))
    for i in range(150):
        sc.frame_set(i)
        assert (free.matrix_world.translation-(sc.objects['Handle'].matrix_world@V((0,0,49)))).length<.002
        assert abs(carriage.location.x+8*stroke(i))<.001
        assert abs(stock.location.z-157)<.002 if i>=29 else stock.location.z>=157
    sc.frame_set(0)

def prepare(directory,mode,resume):
    global folder,config
    folder=Path(directory)
    cp=bpy.context.preferences.addons['cycles'].preferences
    cp.compute_device_type='OPTIX';cp.refresh_devices()
    for d in cp.devices:d.use=d.type=='OPTIX' and 'RTX 4050' in d.name
    gpu=[d.name for d in cp.devices if d.use];assert len(gpu)==1
    workshop()
    animate()
    r=sc.render
    r.resolution_x,r.resolution_y={'proof':(432,768),'preview':(270,480),'inspect':(540,960),'sample':(1080,1920),'full':(1080,1920)}[mode]
    r.resolution_percentage=100;r.fps=30;r.fps_base=1;r.engine='CYCLES'
    r.use_persistent_data=True;r.use_motion_blur=False
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.compression=15
    sc.cycles.device='GPU';sc.cycles.samples={'preview':4,'proof':8}.get(mode,16)
    sc.cycles.use_adaptive_sampling=False;sc.cycles.use_denoising=True;sc.cycles.denoiser='OPTIX'
    sc.cycles.max_bounces=6
    cfg=config=dict(device=gpu,blender=bpy.app.version_string,engine=r.engine,denoiser=sc.cycles.denoiser,samples=sc.cycles.samples,size=[r.resolution_x,r.resolution_y],fps=30,objects=len(sc.objects),cpu=os.cpu_count(),fstop=sc.camera.data.dof.aperture_fstop)
    (folder/'frames').mkdir(exist_ok=True)
    (folder/'settings.json').write_text(json.dumps(cfg,indent=2))
    if not resume:(folder/'time.jsonl').write_text('')
    if mode=='full' and not resume:
        bpy.context.preferences.filepaths.save_version=0
        r.filepath='//frames/'
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'V100-workshop.blend'),compress=True)
    return cfg
def batch(frames):
    with (folder/'time.jsonl').open('a') as log:
        for i in frames:
            start=time.time();clock=time.perf_counter();cpu=time.process_time()
            sc.frame_set(i)
            sc.render.filepath=str(folder/'frames'/f'{i:03d}.png')
            assert sc.cycles.device=='GPU'
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            dt=time.perf_counter()-clock
            proc=time.process_time()-cpu
            log.write(json.dumps(dict(frame=i,start=start,seconds=dt,cpu_seconds=proc,blender_cpu=100*proc/(dt*os.cpu_count()),gap=52-8*stroke(i)))+'\n')
            log.flush()
    return dict(last=i,seconds=dt)
