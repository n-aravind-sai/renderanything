import bpy,gpu,time
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE'
s.eevee.taa_render_samples=24
s.render.resolution_x=1080
s.render.resolution_y=1920
s.render.resolution_percentage=100
s.render.filepath="//gpu-test.png"
t=time.time()
bpy.ops.render.render()
print('RENDER_BACKEND',gpu.platform.backend_type_get(),gpu.platform.renderer_get(),gpu.platform.vendor_get(),round(time.time()-t,2),flush=True)
