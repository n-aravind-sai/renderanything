"""Bake a two-bone Blender armature and a point-light cast shadow for the ink pass."""

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector, geometry


WIDTH, HEIGHT, FPS, FRAMES = 720, 1280, 30, 240
UPPER, FOREARM = .82, .85
GRIP, LIFT, HOLD, BREAK = 71, 77, 109, 143
LAMP = (256, 783, 2.70)
WALL_NORMAL = Vector((0, 0, 1))


def world(x, y, z):
    return Vector(((x-WIDTH/2)/100, (HEIGHT/2-y)/100, z))


def screen(v):
    return [round(v.x*100+WIDTH/2, 3), round(HEIGHT/2-v.y*100, 3)]


def eased(frame, a, b):
    t = min(1, max(0, (frame-a)/(b-a)))
    return t*t*(3-2*t)


def empty(label):
    obj = bpy.data.objects.new(label, None)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def camera_and_light():
    scene = bpy.context.scene
    camera_data = bpy.data.cameras.new('Proof camera')
    camera_data.type = 'ORTHO'
    camera_data.ortho_scale = HEIGHT/100
    camera = bpy.data.objects.new('Proof camera', camera_data)
    scene.collection.objects.link(camera)
    camera.location.z = 20
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_end = FRAMES
    data = bpy.data.lights.new('Desk lamp', 'POINT')
    data.color = (1, .66, .35)
    data.energy = 260
    data.shadow_soft_size = .025
    lamp = bpy.data.objects.new('Desk lamp', data)
    scene.collection.objects.link(lamp)
    lamp.location = world(*LAMP)
    bpy.ops.mesh.primitive_plane_add(size=18)
    wall = bpy.context.object
    wall.name = 'Plaster wall shadow receiver'
    return lamp, wall


def make_arm():
    data = bpy.data.armatures.new('Hero proportions')
    arm = bpy.data.objects.new('Hero reach', data)
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    upper = data.edit_bones.new('Upper arm')
    upper.head, upper.tail = (0,0,0), (0,UPPER,0)
    lower = data.edit_bones.new('Forearm')
    lower.head, lower.tail = upper.tail, (0,UPPER+FOREARM,0)
    lower.parent = upper
    lower.use_connect = True
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm


def orient(bone, base, end):
    # Bone length is carried by the rest armature. This matrix changes the angle only.
    rotation = (end-base).to_track_quat('Y','Z').to_matrix().to_4x4()
    bone.rotation_mode = 'QUATERNION'
    bone.matrix = Matrix.Translation(base) @ rotation
    bpy.context.view_layer.update()


def solve(shoulder,wrist):
    vector = wrist-shoulder
    reach = vector.length
    assert .7 < reach < (UPPER+FOREARM)*.98, f'Out-of-range wrist {reach:.3f}'
    unit = vector/reach
    along = (UPPER**2-FOREARM**2+reach**2)/(2*reach)
    rise = math.sqrt(UPPER**2-along**2)
    angle = math.degrees(math.acos((UPPER**2+FOREARM**2-reach**2)/(2*UPPER*FOREARM)))
    assert 48 < angle < 155, angle
    return shoulder+unit*along+Vector((unit.y,-unit.x,0))*rise


def ring(center, u, v, rx, ry):
    return [center+u*(rx*math.cos(i*math.tau/72))+v*(ry*math.sin(i*math.tau/72)) for i in range(72)]


def watch_geometry(root):
    bpy.ops.mesh.primitive_cylinder_add(vertices=72,radius=.216,depth=.028)
    body=bpy.context.object
    body.name='Watch body · opaque light blocker'
    body.parent=root
    body.location=(0,0,0)
    body.scale.y=.226/.216
    bpy.ops.mesh.primitive_torus_add(major_segments=72,minor_segments=16,major_radius=.0685,minor_radius=.0195)
    crown=bpy.context.object
    crown.name='Watch crown · open light blocker'
    crown.parent=root
    crown.location=(0,.267,0)


def proof(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lamp, wall = camera_and_light()
    arm = make_arm()
    hand_target = empty('Pinch target attached to watch')
    watch = empty('Pocket watch rigid transform')
    watch_geometry(watch)
    hand_target.parent = watch
    hand_target.location = (-.168,.015,0)
    output = []
    upper, lower = arm.pose.bones
    for f in range(FRAMES):
        effort = eased(f,31,65)*(1-eased(f,102,127))
        breath = math.sin(f*.055)*1.2
        lean = eased(f,146,175)
        shoulder = world(218+10*effort-5*lean,637+2*effort+breath,1.65)
        raised = eased(f,LIFT,HOLD)
        x = 346 + 3*raised
        y = 729 - 73*raised
        # A small turn settles before the shadow breaks away.
        roll = .24*eased(f,84,113)-.19*eased(f,114,134)
        watch.location = world(x,y,1.65)
        watch.rotation_euler.z = roll
        watch.keyframe_insert(data_path='location',frame=f+1)
        watch.keyframe_insert(data_path='rotation_euler',frame=f+1)
        bpy.context.view_layer.update()
        contact = hand_target.matrix_world.translation.copy()
        reach = eased(f,34,GRIP)
        rest = world(248,759+breath,1.65)
        tip = rest.lerp(contact,reach)
        wrist = tip+Vector((-.138,-.085,0))
        elbow = solve(shoulder,wrist)
        orient(upper,shoulder,elbow)
        orient(lower,elbow,wrist)
        assert (upper.tail-elbow).length < .00025, (f,tuple(upper.tail),tuple(elbow))
        assert (lower.tail-wrist).length < .00025, (f,tuple(lower.tail),tuple(wrist))
        if f >= GRIP:
            assert (tip-contact).length < 1e-6
        for joint in (upper,lower):
            joint.keyframe_insert(data_path='location',frame=f+1)
            joint.keyframe_insert(data_path='rotation_quaternion',frame=f+1)

        # Cast the solid watch and the cutout in its crown onto the actual wall plane.
        def cast(points):
            return [screen(geometry.intersect_line_plane(lamp.location,p,wall.location,WALL_NORMAL)) for p in points]
        center = watch.location
        u = Vector((math.cos(roll),math.sin(roll),0))
        v = Vector((-math.sin(roll),math.cos(roll),0))
        crown = center+v*.267
        output.append({'shoulder':screen(upper.head),'elbow':screen(lower.head),'wrist':screen(lower.tail),
                       'tip':screen(tip),'watch':screen(center),'roll':roll,'lean':lean,'effort':effort,
                       'body_y':breath,'grip':reach,'cast':[cast(ring(center,u,v,.216,.226)),
                       cast(ring(crown,u,v,.088,.088)),cast(ring(crown,u,v,.049,.050))],
                       'shadow_origin':cast([center])[0]})
    shadow_start = output[BREAK]['watch']
    assert all(row['watch']==shadow_start for row in output[BREAK:])
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'proof-stage.blend'))
    (out/'poses.json').write_text(json.dumps(output,separators=(',',':')),encoding='utf-8')
    print(f'Checked {len(output)} fixed-length Blender poses, {FRAMES-GRIP} locked grip frames, and a still watch for the shadow reveal.',flush=True)


if __name__=='__main__':
    proof(Path(sys.argv[sys.argv.index('--')+1]))
