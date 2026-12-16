"""Build the Motion LAB technician from the local Quaternius cast library."""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

from field_technician_motion import RUN, WALK, bake_gaits
from world import area, box, cylinder, group, material, surface, tube


ROOT=Path(__file__).resolve().parents[2]
PACK=ROOT/'assets/models/Ultimate Modular Men Pack-glb'
OUT=ROOT/'deliverables/motion-lab-field-technician'
FACE=Vector((0,-.043,1.581))
SOURCE='https://quaternius.com/packs/ultimatemodularcharacters.html'


def import_model(name):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(PACK/f'{name}.glb'))
    objects=set(bpy.data.objects)-before
    rig=next(o for o in objects if o.type=='ARMATURE')
    rig.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
    bpy.context.view_layer.update()
    return rig,objects


def attach(obj,parent,bone=None):
    bpy.context.view_layer.update()
    transform=obj.matrix_world.copy()
    obj.parent=parent
    if bone:
        obj.parent_type='BONE'
        obj.parent_bone=bone
    obj.matrix_parent_inverse.identity()
    bpy.context.view_layer.update()
    obj.matrix_parent_inverse=(obj.matrix_world@obj.matrix_basis.inverted()).inverted()
    obj.matrix_basis=transform
    bpy.context.view_layer.update()
    if (obj.matrix_world.translation-transform.translation).length>1e-4:
        raise RuntimeError(f'Character detail moved while attaching {obj.name}.')
    return obj


def shades():
    specs={
        'jacket':('Petrol blue work jacket','216274',.04,.62),
        'trim':('Graphite canvas trim','23414E',.02,.76),
        'stripe':('Muted amber stitching and patches','E29A44',.08,.51),
        'zip':('Brushed nickel pull','C5DADF',.57,.37),
        'skin':('Warm terracotta skin','B97754',0,.68),
        'pants':('Graphite work trousers','374955',.0,.74),
        'knee':('Slate reinforced knee panels','445866',.03,.72),
        'boot':('Dark leather work boots','40342F',.04,.53),
        'sole':('Molded rubber soles','252D35',.0,.69),
        'hair':('Soft black hair','2C2126',.02,.56),
        'white':('Ivory eyes','F5E5C9',0,.43),
        'iris':('Warm brown iris','603B2B',.04,.46),
        'pupil':('Dark pupils','201B23',0,.39),
        'mouth':('Warm brown mouth line','603933',0,.61),
        'lip':('Muted terracotta lower lip','A65D50',0,.67),
    }
    colors={key:material(*params) for key,params in specs.items()}
    for key,scale,variation,strength in (
        ('jacket',80,.14,.12),('pants',88,.12,.11),('knee',95,.15,.09),
        ('boot',56,.18,.09),('skin',62,.04,.035),
    ):
        surface_finish(colors[key],'UV',scale,variation,strength)
    return colors


def surface_finish(mat,coordinate,scale,variation,strength):
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    shader=nodes.get('Principled BSDF')
    tex=nodes.new('ShaderNodeTexCoord')
    noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=2
    links.new(tex.outputs[coordinate],noise.inputs['Vector'])
    tint=nodes.new('ShaderNodeValToRGB')
    base=shader.inputs['Base Color'].default_value[:]
    for item,adjustment in zip(tint.color_ramp.elements,(-variation,variation),strict=True):
        item.color=tuple(min(1,c*(1+adjustment)) for c in base[:3])+(1,)
    links.new(noise.outputs['Fac'],tint.inputs['Fac'])
    links.new(tint.outputs['Color'],shader.inputs['Base Color'])
    rough=nodes.new('ShaderNodeMapRange')
    midpoint=shader.inputs['Roughness'].default_value
    rough.inputs['To Min'].default_value=midpoint-.07
    rough.inputs['To Max'].default_value=midpoint+.07
    links.new(noise.outputs['Fac'],rough.inputs['Value'])
    links.new(rough.outputs['Result'],shader.inputs['Roughness'])
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=strength
    bump.inputs['Distance'].default_value=.002 if coordinate=='UV' else .012
    links.new(noise.outputs['Fac'],bump.inputs['Height'])
    links.new(bump.outputs['Normal'],shader.inputs['Normal'])


def paint(obj,table,colors):
    for i,current in enumerate(obj.data.materials):
        base=current.name.split('.')[0]
        if base in table:
            obj.data.materials[i]=colors[table[base]]


def shape_head(point):
    delta=point-FACE
    return FACE+Vector((delta.x*1.14,delta.y*1.04,delta.z*1.08))


def front_surface(obj,x,z,depth):
    inverse=obj.matrix_world.inverted()
    hit,local,*_=obj.ray_cast(inverse@Vector((x,-.40,z)),inverse.to_3x3()@Vector((0,1,0)))
    if not hit:
        raise ValueError(f'No surface under {obj.name} detail at {x:.3f}, {z:.3f}.')
    return obj.matrix_world@local+Vector((0,-depth,0))


def eye_patch(head,owner,name,center,radii,depth,mat,look=None):
    rings=(.28,.60,.80,1.)
    segments=24
    rx,rz=radii
    offsets=[(rx*math.cos(i*math.tau/segments)*r,rz*math.sin(i*math.tau/segments)*r)
             for r in rings for i in range(segments)]
    offsets.insert(0,(0.,0.))
    first=[(0,1+i,1+(i+1)%segments) for i in range(segments)]
    for r in range(len(rings)-1):
        near=1+r*segments
        far=near+segments
        for i in range(segments):
            j=(i+1)%segments
            first.append((near+i,far+i,far+j,near+j))
    points=[front_surface(head,center[0]+dx,center[1]+dz,depth) for dx,dz in offsets]
    obj=surface(name,points,first,mat,owner)
    if look:
        obj.shape_key_add(name='Rest gaze')
        changed=obj.shape_key_add(name='Inspect gaze')
        for k,(dx,dz) in enumerate(offsets):
            changed.data[k].co=front_surface(head,center[0]+dx+look[0],center[1]+dz+look[1],depth)
        return obj,changed
    return obj,None


def build_mouth(head,rig,owner,colors):
    steps=27
    for name,mat,depth,half_width,top,bottom in (
        ('Lower lip',colors['lip'],.0046,.031,.002,-.009),
        ('Mouth opening',colors['mouth'],.0058,.033,.0038,-.0045),
    ):
        points=[]
        for edge in (bottom,top):
            for i in range(steps):
                u=2*i/(steps-1)-1
                center=1.624+.010*u*u+.001*u
                height=edge*max(.13,1-u*u)**.55
                points.append(front_surface(head,half_width*u,center+height,depth))
        faces=[(i,i+1,steps+i+1,steps+i) for i in range(steps-1)]
        attach(surface(name,points,faces,mat,owner),rig,'Head')


def build_character():
    import bmesh

    rig,hoodie=import_model('Hoodie Character')
    worker,workwear=import_model('Worker')
    owner=group('Motion LAB | Field technician')
    colors=shades()
    kept={o.name.partition('.')[0]:o for o in hoodie if o.type=='MESH' and o.parent}
    boots={}
    for o in workwear:
        if o.type=='MESH' and o.name.startswith(('Worker_Feet','Worker_Legs')):
            transform=o.matrix_world.copy()
            transform.translation.z-=.0065
            o.parent=rig
            o.matrix_world=transform
            for deformer in o.modifiers:
                if deformer.type=='ARMATURE':
                    deformer.object=rig
            boots[o.name.partition('.')[0]]=o
    for obj in (hoodie|workwear)-{rig,kept['Casual_Body'],kept['Casual_Head'],*boots.values()}:
        bpy.data.objects.remove(obj,do_unlink=True)
    head,body=kept['Casual_Head'],kept['Casual_Body']
    for obj,name in ((rig,'Technician armature'),(head,'Head and sculpted hair'),(body,'Jacket and hands'),
                     (boots['Worker_Feet'],'Work boots'),(boots['Worker_Legs'],'Work trousers')):
        obj.name=name
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        owner.objects.link(obj)
    rig.show_in_front=True
    rig['Source']=SOURCE
    rig['Model parts']='Quaternius Hoodie Character and Worker (CC0), adapted for The Motion LAB'
    owner.asset_mark()
    owner.asset_data.description='Motion LAB field technician. Editable hand, body and eye poses.'
    paint(body,{'Purple':'jacket','Skin':'skin'},colors)
    paint(boots['Worker_Feet'],{'Black':'sole','Grey':'boot'},colors)
    paint(boots['Worker_Legs'],{'Brown':'pants','Brown2':'knee'},colors)

    bpy.context.view_layer.update()
    inverse=head.matrix_world.inverted()
    for vertex in head.data.vertices:
        vertex.co=inverse @ shape_head(head.matrix_world@vertex.co)
    base=bmesh.new()
    base.from_mesh(head.data)
    original_face_ids={i for i,m in enumerate(head.data.materials)
                       if m.name.split('.')[0] in {'Eye','Eyebrows'}}
    bmesh.ops.delete(base,geom=[f for f in base.faces if f.material_index in original_face_ids],
                     context='FACES')
    base.to_mesh(head.data)
    base.free()
    paint(head,{'Skin':'skin','Hair':'hair'},colors)
    for poly in head.data.polygons:
        poly.use_smooth=poly.material_index==0
    for poly in body.data.polygons:
        poly.use_smooth=True

    expressions=[]
    for sign,suffix in ((-1,'R'),(1,'L')):
        center=shape_head(Vector((sign*.043,-.151,1.690)))
        x,z=center.x,center.z
        look=(-.004,-.005)
        for name,offset,radii,depth,tint,moving in (
            ('Eye rim',(0,0),(.026,.024),.002,'hair',None),
            ('Ivory eye',(0,0),(.0225,.0205),.004,'white',None),
            ('Brown iris',(.002,0),(.0112,.0155),.006,'iris',look),
            ('Pupil',(.002,0),(.0068,.0108),.008,'pupil',look),
            ('Catchlight',(-.002,.0055),(.0026,.003),.009,'white',look),
        ):
            obj,shape=eye_patch(head,owner,f'{name} {suffix}',(x+offset[0],z+offset[1]),
                                radii,depth,colors[tint],moving)
            attach(obj,rig,'Head')
            if shape:
                expressions.append(shape)
        points=[front_surface(head,x+u,z+.041+h,.0022)
                for u,h in ((-.023,-.002),(-.011,.004),(.002,.006),(.014,.003),(.023,-.001))]
        attach(tube(f'Eyebrow {suffix}',points,.0035,colors['hair'],owner),rig,'Head')
    build_mouth(head,rig,owner,colors)

    for label,x,z,dx,dz,finish in (
        ('Chest pocket',.080,1.327,.083,.072,'trim'),
        ('Reflective pocket tab',.080,1.358,.074,.012,'stripe'),
        ('Equipment loop',-.103,1.366,.023,.038,'stripe'),
    ):
        depth=.004 if finish=='trim' else .008
        points=[front_surface(body,x+dx*(i/4-.5),z+dz*(j/4-.5),depth)
                for j in range(5) for i in range(5)]
        quads=[(i,i+1,i+6,i+5) for i in range(20) if i%5!=4]
        attach(surface(label,points,quads,colors[finish],owner),rig,'Chest')
    zipper=[front_surface(body,0,1.266+f*.012,.003) for f in range(16)]
    attach(tube('Short jacket zipper',zipper,.0037,colors['trim'],owner),rig,'Chest')
    clasp=box('Zipper pull',front_surface(body,0,1.429,.0075),(.015,.012,.024),
              colors['zip'],owner,bevel=.004)
    attach(clasp,rig,'Chest')
    return rig,owner,expressions


def world_joint(rig,name):
    return rig.matrix_world@rig.pose.bones[name].head


def aim(rig,bone,direction):
    current=bone.tail-bone.head
    desired=rig.matrix_world.inverted().to_3x3()@direction
    turn=current.rotation_difference(desired)
    bone.matrix=Matrix.Translation(bone.head)@turn.to_matrix().to_4x4()@Matrix.Translation(-bone.head)@bone.matrix
    bpy.context.view_layer.update()


def arm_pose(rig,side,target,fingertip=None):
    upper,lower,wrist=(rig.pose.bones[f'{name}.{side}'] for name in ('UpperArm','LowerArm','Wrist'))
    start,elbow,hand=(rig.matrix_world@p.head for p in (upper,lower,wrist))
    a,b=(elbow-start).length,(hand-elbow).length
    direction=(target-start).normalized()
    reach=min((target-start).length,a+b-.001)
    projection=(a*a+reach*reach-b*b)/(2*reach)
    hint=Vector((-.55 if side=='R' else .55,.51,-.83))
    bend=(hint-direction*hint.dot(direction)).normalized()
    joint=start+direction*projection+bend*math.sqrt(max(0.,a*a-projection*projection))
    aim(rig,upper,joint-start)
    aim(rig,lower,target-world_joint(rig,lower.name))
    endpoint=rig.pose.bones[f'Index4.{side}'].tail
    origin=rig.matrix_world@wrist.head
    target_direction=fingertip-origin if fingertip is not None else Vector((0,-.07,-.216))
    requested=rig.matrix_world.inverted().to_3x3()@target_direction
    turn=(endpoint-wrist.head).rotation_difference(requested)
    move=Matrix.Translation(wrist.head)
    wrist.matrix=move@turn.to_matrix().to_4x4()@move.inverted()@wrist.matrix
    bpy.context.view_layer.update()


def act(rig,expressions,frame,inspection):
    bpy.context.scene.frame_set(frame)
    for b in rig.pose.bones:
        b.rotation_mode='QUATERNION'
        b.matrix_basis.identity()
    bpy.context.view_layer.update()
    right=Vector((-.248,-.124,1.034)).lerp(Vector((-.280,-.347,1.188)),inspection)
    left=Vector((.246,-.118,1.031)).lerp(Vector((.280,-.157,1.069)),inspection)
    arm_pose(rig,'R',right,Vector((-.284,-.640,1.124)) if inspection else None)
    arm_pose(rig,'L',left)
    for side in ('R','L'):
        for digit in ('Index','Middle','Ring','Pinky'):
            for joint in (2,3):
                b=rig.pose.bones[f'{digit}{joint}.{side}']
                curl=.24+(.33*inspection if side=='R' else 0)
                if digit=='Index':
                    curl=.18*(1-inspection) if side=='R' else .18
                b.rotation_quaternion=Matrix.Rotation(curl,3,'X').to_quaternion()
    head=rig.pose.bones['Head']
    head.rotation_quaternion=Matrix.Rotation(.11*inspection,3,'X').to_quaternion()
    for b in rig.pose.bones:
        if b.name.startswith(('UpperArm','LowerArm','Wrist','Index','Middle','Ring','Pinky',
                              'UpperLeg','LowerLeg','Foot')) or b.name in ('Head','Body','Torso','Chest'):
            b.keyframe_insert('rotation_quaternion',frame=frame,group=b.name)
        if b.name=='Body' or b.name.startswith('Foot.'):
            b.keyframe_insert('location',frame=frame,group=b.name)
    for shape in expressions:
        shape.value=inspection
        shape.keyframe_insert('value',frame=frame)


def studio():
    stage=group('Review only | Stage and lighting')
    scene=bpy.context.scene
    scene.world=bpy.data.worlds.new('Soft studio fill')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.24,.38,.57,1)
    bg.inputs[1].default_value=.30
    ground=material('Warm weathered concrete','8A7A68',.02,.85)
    surface_finish(ground,'Object',5.0,.10,.08)
    nodes,links=ground.node_tree.nodes,ground.node_tree.links
    shader=nodes.get('Principled BSDF')
    color=shader.inputs['Base Color'].links[0].from_socket
    camera_depth=nodes.new('ShaderNodeCameraData')
    falloff=nodes.new('ShaderNodeMapRange')
    falloff.inputs['From Min'].default_value=5.8
    falloff.inputs['From Max'].default_value=12.6
    falloff.inputs['To Max'].default_value=.90
    links.new(camera_depth.outputs['View Distance'],falloff.inputs['Value'])
    depth_mix=nodes.new('ShaderNodeMixRGB')
    depth_mix.inputs[2].default_value=(.057,.111,.147,1)
    links.new(falloff.outputs['Result'],depth_mix.inputs[0])
    links.new(color,depth_mix.inputs[1])
    links.new(depth_mix.outputs['Color'],shader.inputs['Base Color'])
    base=material('Powder-coated slate pedestal','344D52',.16,.66)
    box('Stage floor',(0,0,-.104),(200,200,.10),ground,stage,bevel=0)
    cylinder('Low presentation base',(0,0,-.061),(0,0,-.012),.59,base,stage,sides=80,bevel=.018)
    light=bpy.data.lights.new('Low warm sun','SUN')
    light.color=(1.,.73,.48)
    light.energy=2.1
    light.angle=math.radians(2.8)
    sun=bpy.data.objects.new(light.name,light)
    stage.objects.link(sun)
    sun.rotation_euler=Vector((.68,.69,-.38)).to_track_quat('-Z','Y').to_euler()
    area('Cool open sky',(.3,-.6,6.8),(0,0,1.05),700,8.0,(.66,.81,1.),stage)
    area('Warm concrete bounce',(1.4,-3.4,.48),(0,0,1.3),70,4.7,(1.,.85,.66),stage)
    area('Sky from behind',(1.8,4.9,3.8),(0,0,1.15),210,5.4,(.58,.78,1.),stage)
    cam=bpy.data.objects.new('Character review lens',bpy.data.cameras.new('Character review lens'))
    stage.objects.link(cam)
    cam.data.type='ORTHO'
    scene.camera=cam
    return cam


def inspection_prop(rig):
    scene=bpy.context.scene
    scene.frame_set(60)
    tip=rig.matrix_world@rig.pose.bones['Index4.R'].tail
    owner=group('Review only | Instrument stand')
    surface=material('Instrument housing','263844',.25,.39)
    silver=material('Instrument bezel','D2D9D9',.55,.30)
    warm=material('Amber test button','F3A452',.12,.34)
    normal=Vector((-.65,.76,0)).normalized()
    center=tip-.096*normal
    case=box('Instrument case',center,(.23,.144,.185),surface,owner,bevel=.019)
    case.rotation_euler.z=math.atan2(-normal.x,normal.y)
    cylinder('Test button surround',tip-.028*normal,tip-.009*normal,.039,silver,owner,sides=48,bevel=.005)
    cylinder('Amber test button',tip-.013*normal,tip,.032,warm,owner,sides=48,bevel=.006)
    box('Instrument stand',(center.x,center.y,.54),(.065,.080,1.07),surface,owner,bevel=.012)
    box('Stand base',(center.x,center.y,-.027),(.28,.26,.042),silver,owner,bevel=.014)
    owner.hide_render=True
    owner.hide_viewport=True
    return owner,tip


def frame(cam,eye,target,scale):
    cam.location=eye
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale


def build(blend_only=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    OUT.mkdir(parents=True,exist_ok=True)
    rig,owner,expressions=build_character()
    cam=studio()
    scene=bpy.context.scene
    scene.render.engine='BLENDER_EEVEE'
    scene.eevee.taa_render_samples=64
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.20
    scene.render.resolution_x,scene.render.resolution_y=770,920
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.fps=30
    scene.frame_start,scene.frame_end=1,108
    for index,weight in ((1,0),(23,0),(60,1),(78,1),(108,0)):
        act(rig,expressions,index,weight)
    rig.animation_data.action.name='Technician | Watch, reach and return'
    bake_gaits(rig,arm_pose,aim)
    for name,index in (('Rest',1),('Inspect',60),('Hold',78),('Return',108)):
        scene.timeline_markers.new(name,frame=index)
    prop,contact=inspection_prop(rig)
    frame(cam,(3.0,-5.4,2.62),(0,0,.91),2.24)
    scene.frame_set(1)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    for screen in bpy.data.screens:
        for display in screen.areas:
            if display.type=='VIEW_3D':
                viewport=display.spaces.active
                viewport.region_3d.view_perspective='CAMERA'
                viewport.shading.color_type='MATERIAL'
                viewport.overlay.show_overlays=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'field-technician.blend'))
    if not blend_only:
        for name,eye,target,scale,pose in (
            ('three-quarter',(3.0,-5.4,2.62),(0,0,.91),2.24,1),
            ('front',(0,-6.0,2.05),(0,0,.91),2.24,1),
            ('profile',(5.3,-.36,1.94),(0,-.02,.92),2.24,1),
            ('back',(1.6,5.5,2.10),(0,0,.91),2.24,1),
            ('face',(-1.4,-6,1.95),(0,-.050,1.665),.51,1),
            ('inspection',(-5.5,-1.72,2.70),(-.17,-.28,1.28),1.55,65),
        ):
            prop.hide_render=pose!=65
            prop.hide_viewport=pose!=65
            scene.frame_set(pose)
            frame(cam,eye,target,scale)
            scene.render.filepath=str(OUT/f'{name}.png')
            bpy.ops.render.render(write_still=True)
    print(json.dumps({'model':str(OUT/'field-technician.blend'),'meshes':sum(o.type=='MESH' for o in owner.objects),
                      'test_button':list(contact),
                      'bones':len(rig.pose.bones),'visible_at_frame':1}),flush=True)


def render_motion():
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'field-technician.blend'))
    scene=bpy.context.scene
    prop=bpy.data.collections['Review only | Instrument stand']
    prop.hide_render=False
    prop.hide_viewport=False
    frame(scene.camera,(-5.5,-1.72,2.70),(-.16,-.24,1.21),1.75)
    scene.eevee.taa_render_samples=20
    scene.render.resolution_x,scene.render.resolution_y=540,660
    stage=ROOT/'renders/previews/motion-lab-field-technician/motion'
    stage.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(stage/'####')
    bpy.ops.render.render(animation=True)


def render_gaits():
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'field-technician.blend'))
    scene=bpy.context.scene
    rig=bpy.data.objects['Technician armature']
    bpy.data.objects['Low presentation base'].hide_render=True
    bpy.data.objects['Stage floor'].location.z+=.041
    ground=group('Review only | Walkway')
    marker=material('Faded concrete-groove color','3E4C4D',0,.83)
    for i in range(-18,5):
        for x in (-.80,.80):
            box('Walkway joint marker',(x,i*.50,-.0125),(.29,.019,.001),marker,ground,bevel=0)
    for obj in bpy.data.collections['Motion LAB | Field technician'].objects:
        if obj.type=='MESH' and obj.data.shape_keys:
            obj.data.shape_keys.animation_data_clear()
            obj.data.shape_keys.key_blocks['Inspect gaze'].value=0
    scene.eevee.taa_render_samples=32
    scene.render.resolution_x,scene.render.resolution_y=680,830
    root=rig.location.copy()
    for gait in (WALK,RUN):
        rig.animation_data.action=bpy.data.actions[f'Technician | {gait.name} in place']
        stage=ROOT/'renders/previews/motion-lab-field-technician'/gait.name.lower()
        stage.mkdir(parents=True,exist_ok=True)
        for f in range(gait.frames*2):
            scene.frame_set(f%gait.frames+1)
            travel=-gait.speed*f/30
            rig.location=root+Vector((0,travel,0))
            frame(scene.camera,(-5.4,-2.8+travel,2.44),(0,-.01+travel,.91),2.24)
            scene.render.filepath=str(stage/f'{f:04}.png')
            bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blend-only',action='store_true')
    parser.add_argument('--motion',action='store_true')
    parser.add_argument('--gaits',action='store_true')
    options=parser.parse_args(args)
    if options.motion:
        render_motion()
    elif options.gaits:
        render_gaits()
    else:
        build(options.blend_only)
