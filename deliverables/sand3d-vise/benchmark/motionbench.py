import bpy,os,json,time,math
from pathlib import Path
from mathutils import Vector

def displacement(i):
    # 40 frame intervals each way, with a nine-interval pause. Cosine ease on both strokes.
    u=min(1,i/40,(89-i)/40)
    return -4*(1-math.cos(math.pi*u))

def animate(sc):
    carriage=sc.objects['Moving parts']
    drive=sc.objects['Screw and handle']
    axis=bpy.data.objects.new('Spindle axis',None)
    sc.collection.objects.link(axis)
    axis.parent=carriage
    axis.location.z=57
    drive.parent=axis
    drive.location.z=-57
    sc.frame_start=0
    sc.frame_end=89
    for i in range(90):
        x=displacement(i)
        carriage.location.x=x
        axis.rotation_euler.x=x*math.pi/2
        carriage.keyframe_insert(data_path='location',index=0,frame=i)
        axis.keyframe_insert(data_path='rotation_euler',index=0,frame=i)
    for o in [axis,carriage]:
        o.animation_data.action.name='AN_V100_'+o.name
    for i in range(90):
        sc.frame_set(i)
        x=displacement(i)
        assert abs(carriage.location.x-x)<1e-4 and abs(axis.rotation_euler.x-x*math.pi/2)<1e-4
        assert (sc.objects['Handle'].matrix_world.translation-Vector((204.5+x,0,57))).length<.002
        assert abs(sc.objects['Index'].matrix_world.translation.x-(-25+x))<.002
    sc.frame_set(0)

def prepare(directory,engine,mode):
    global folder,scene,config
    folder=Path(directory)
    sc=scene=bpy.context.scene
    animate(sc)
    r=sc.render
    r.resolution_percentage=100
    r.resolution_x,r.resolution_y=(480,320) if mode=='smoke' else (960,640)
    r.fps=30
    r.fps_base=1
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.compression=15
    r.use_motion_blur=False
    r.use_persistent_data=True
    r.film_transparent=False
    r.filepath='//frames/'
    if engine=='cycles':
        r.engine='CYCLES'
        cp=bpy.context.preferences.addons['cycles'].preferences
        cp.compute_device_type='OPTIX'
        for d in cp.devices:
            d.use=d.type=='OPTIX' and 'RTX 4050' in d.name
        devs=[d.name for d in cp.devices if d.use]
        assert len(devs)==1,devs
        sc.cycles.device='GPU'
        sc.cycles.samples=16
        sc.cycles.use_adaptive_sampling=False
        sc.cycles.use_denoising=True
        sc.cycles.denoiser='OPTIX'
        config=dict(engine=engine,samples=16,device=devs[0],backend='OPTIX',denoiser='OPTIX',adaptive=False)
    else:
        r.engine='BLENDER_EEVEE'
        ee=sc.eevee
        ee.taa_render_samples=32
        ee.use_raytracing=True
        ee.ray_tracing_method='SCREEN'
        ee.ray_tracing_options.resolution_scale='1'
        config=dict(engine=engine,samples=32,tracing=ee.ray_tracing_method,raytracing=ee.use_raytracing,trace_scale=ee.ray_tracing_options.resolution_scale)
    config.update(size=[r.resolution_x,r.resolution_y],fps=r.fps,blender=bpy.app.version_string,threads=os.cpu_count(),mode=mode)
    if mode=='run':
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).parent/('V100-'+engine+'.blend')),compress=True)
    (folder/'frames').mkdir(exist_ok=True)
    (folder/'time.jsonl').write_text('')
    return config

def batch(frames):
    import gpu
    with (folder/'time.jsonl').open('a') as log:
        for i in frames:
            path=folder/'frames'/f'{i:03d}.png'
            start=time.time()
            clock=time.perf_counter()
            cpu=time.process_time()
            scene.frame_set(i)
            scene.render.filepath=str(path)
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            dt=time.perf_counter()-clock
            proc=time.process_time()-cpu
            rec=dict(frame=i,start=start,seconds=dt,cpu_seconds=proc,blender_cpu=100*proc/(dt*os.cpu_count()),gap=52+displacement(i))
            log.write(json.dumps(rec)+'\n')
            log.flush()
            if i==0:
                if config['engine']=='eevee':
                    config.update(device=gpu.platform.renderer_get(),backend=str(gpu.platform.backend_type_get()),vendor=gpu.platform.vendor_get())
                    assert 'RTX 4050' in config['device'] and config['backend']=='VULKAN', config
                else:
                    assert scene.cycles.device=='GPU'
                (folder/'settings.json').write_text(json.dumps(config,indent=2))
    return dict(last=i,seconds=dt,device=config['device'])

def inspect():
    sc=bpy.context.scene
    cp=bpy.context.preferences.addons['cycles'].preferences
    cp.compute_device_type='OPTIX'
    cp.refresh_devices()
    return dict(pid=os.getpid(),devices=[(d.name,d.type) for d in cp.devices],blender=bpy.app.version_string,ray=[p for p in dir(sc.eevee) if 'ray' in p],objects=[(o.name,o.parent.name if o.parent else None,tuple(o.location),tuple(o.rotation_euler)) for o in sc.objects if o.name in ('Screw and handle','Carriage','Lead screw','Moving parts','Handle','V100')])
