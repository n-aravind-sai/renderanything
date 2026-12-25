"""Studio stills for the V100 assembly. Blender units are millimetres here."""
from math import sin,cos,radians
import bpy
from mathutils import Vector

def aim(obj,p):
    obj.rotation_euler=(Vector(p)-obj.location).to_track_quat('-Z','Y').to_euler()

def capture(mode,out):
    scene_only=mode=='scene'
    if scene_only:
        mode='studio'
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.001
    scene.unit_settings.length_unit='MILLIMETERS'
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples={'proof':7,'studio':36,'angles':4}[mode]
    scene.cycles.max_bounces=6
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.035
    scene.render.resolution_x={'proof':960,'studio':1920,'angles':480}[mode]
    scene.render.resolution_y=scene.render.resolution_x*2//3
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new('Soft grey surround')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.29,.34,.42,1)
    scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.42
    # Subtle foundry texture for paint, fine grain for steel. Keep the GLB standard PBR.
    for mat in list(bpy.data.materials):
        if not mat.node_tree: continue
        cast='painted_metal #0b' in mat.name or 'painted_metal #14' in mat.name
        if not cast and 'brushed_steel' not in mat.name: continue
        nt=mat.node_tree
        bsdf=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        tex=nt.nodes.new('ShaderNodeTexCoord')
        tex.location=(-880,-270)
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.location=(-620,-270)
        noise.inputs['Scale'].default_value=1.75 if cast else 5
        noise.inputs['Detail'].default_value=2
        nt.links.new(tex.outputs['Object'],noise.inputs[0])
        bump=nt.nodes.new('ShaderNodeBump')
        bump.location=(-350,-270)
        bump.inputs['Strength'].default_value=.5 if cast else .19
        bump.inputs['Distance'].default_value=.135 if cast else .027
        nt.links.new(noise.outputs[0],bump.inputs['Height'])
        nt.links.new(bump.outputs[0],bsdf.inputs['Normal'])
    bpy.ops.mesh.primitive_plane_add(size=6000,location=(0,0,-.025))
    floor=bpy.context.object
    floor.name='Slate sweep'
    m=bpy.data.materials.new('Warm graphite')
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs[0].default_value=(.026,.035,.046,1)
    bs.inputs['Roughness'].default_value=.77
    bs.inputs['Specular IOR Level'].default_value=.15
    floor.data.materials.append(m)
    rig=bpy.data.collections.new('Studio')
    scene.collection.children.link(rig)
    def softbox(name,p,w,h,power,color,target=(0,0,38)):
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.shape='RECTANGLE'
        lamp.size=w
        lamp.size_y=h
        lamp.energy=power*1e6
        lamp.color=color
        obj=bpy.data.objects.new(name,lamp)
        rig.objects.link(obj)
        obj.location=p
        aim(obj,target)
    softbox('Key',(-145,-195,350),340,170,2.65,(1,.94,.85))
    softbox('Silver strip',(60,195,250),370,53,3.6,(.74,.86,1))
    softbox('Face',(305,-210,130),65,200,1.12,(1,.88,.74))
    softbox('Edge',(-355,65,177),90,165,.85,(.74,.86,1))
    cam=bpy.data.objects.new('Product view',bpy.data.cameras.new('85 mm'))
    rig.objects.link(cam)
    scene.camera=cam
    cam.data.lens=85
    cam.data.clip_end=6000
    for angle in (range(0,360,45) if mode=='angles' else [31]):
        target=Vector((40,0,48))
        cam.location=target+Vector((sin(radians(angle)),-cos(radians(angle)),.56)).normalized()*(1130 if mode=='angles' else 1020)
        aim(cam,target)
        file=out/'V100.png' if mode=='studio' else out.parents[1]/'.cache/sand3d-study'/f'{mode}-{angle}.png'
        scene.render.filepath=str(file)
        if mode=='studio':
            bpy.ops.object.select_all(action='DESELECT')
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type!='VIEW_3D': continue
                    space=area.spaces.active
                    space.clip_end=6000
                    space.clip_start=.2
                    space.overlay.show_overlays=False
                    space.shading.color_type='MATERIAL'
                    space.shading.show_cavity=True
                    space.region_3d.view_distance=425
                    space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                    space.region_3d.view_location=target
            for mat in bpy.data.materials:
                if mat.node_tree:
                    shader=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
                    if shader: mat.diffuse_color=shader.inputs['Base Color'].default_value
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(out/'V100.blend'),compress=True)
            if scene_only: return
        bpy.ops.render.render(write_still=True)
