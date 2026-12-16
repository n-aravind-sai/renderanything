"""Bake the contact rig to orthographic drawing coordinates in Blender."""

import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


W, H = 540, 960
UNIT = 100


def world(point, depth=0):
    return Vector(((point[0] - W / 2) / UNIT, (H / 2 - point[1]) / UNIT, depth))


def marker(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_size = .045
    obj.parent = parent
    return obj


def bend(shoulder, fingertips, direction):
    # All sleeves have two fixed-length segments. The bend stays on the prop side.
    wrist = fingertips + Vector((-.10, -.014, 0))
    delta = wrist - shoulder
    distance = delta.length
    upper, lower = .63, .69
    if distance >= upper + lower or distance <= abs(upper - lower):
        raise ValueError(f'Unreachable wrist at {tuple(fingertips)} from {tuple(shoulder)}')
    unit = delta / distance
    along = (upper ** 2 - lower ** 2 + distance ** 2) / (2 * distance)
    rise = math.sqrt(upper ** 2 - along ** 2)
    elbow = shoulder + along * unit + direction * rise * Vector((unit.y, -unit.x, 0))
    assert math.isclose((elbow - shoulder).length, upper, abs_tol=1e-5)
    assert math.isclose((wrist - elbow).length, lower, abs_tol=1e-5)
    return elbow, wrist


def bake(source, destination):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    data = bpy.data.cameras.new('Vertical strip')
    camera = bpy.data.objects.new('Vertical strip', data)
    scene.collection.objects.link(camera)
    camera.location.z = 20
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = H / UNIT
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = W, H
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    prop = marker('Prop with contact sockets')
    socket = marker('Active grip socket', prop)
    second_socket = marker('Cover grip socket', prop)
    nodes = [marker(label) for label in ('Shoulder', 'Elbow', 'Wrist', 'Fingertips',
                                        'Far shoulder', 'Far elbow', 'Far wrist', 'Far fingertips', 'Foot')]

    def screen(position):
        p = world_to_camera_view(scene, camera, position)
        return round(p.x * W, 3), round((1 - p.y) * H, 3)

    outputs = {}
    for number, frames in json.loads(source.read_text()).items():
        baked = []
        for index, frame in enumerate(frames):
            prop.location = world(frame['prop'])
            prop.rotation_euler.z = -frame['angle']
            socket.location = Vector((0, 0, 0))
            second_socket.location = Vector((0, 0, 0))
            hand = world(frame['target'], .16)
            far_hand = world(frame['second'], .06)
            if frame['contact'] is not None:
                owner, x, y = frame['contact']
                socket.location = Vector((x / UNIT, -y / UNIT, .16))
                second_socket.location = Vector((.04, .03 + .26 * frame['peek'], .06))
                bpy.context.view_layer.update()
                if owner in ('main', 'both'):
                    hand = socket.matrix_world.translation
                if owner == 'second':
                    far_hand = socket.matrix_world.translation
                    far_hand.z = .06
                elif owner == 'both':
                    far_hand = second_socket.matrix_world.translation
            shoulder = world(frame['shoulder'], .16)
            far = world(frame['far'], .06)
            elbow, wrist = bend(shoulder, hand, 1)
            far_elbow, far_wrist = bend(far, far_hand, 1)
            points = (shoulder, elbow, wrist, hand, far, far_elbow, far_wrist, far_hand, world(frame['foot']))
            if int(number) == 23:
                for node, point in zip(nodes, points, strict=True):
                    node.location = point
                    node.keyframe_insert(data_path='location', frame=index + 1)
                prop.keyframe_insert(data_path='location', frame=index + 1)
                prop.keyframe_insert(data_path='rotation_euler', frame=index + 1)
            main = [screen(point) for point in points[:4]]
            back = [screen(point) for point in points[4:8]]
            # The active wrist stays on the exposed side of the torso in every pose.
            assert main[-2][0] - frame['walk'] >= 187, (number, index, main)
            baked.append({'prop': screen(prop.location), 'angle': frame['angle'], 'arm': main, 'back': back,
                          'foot': screen(points[-1]), 'duck': frame['duck'], 'walk': frame['walk'], 'peek': frame['peek']})
        outputs[number] = baked
    scene.frame_end = len(outputs.get('23', [])) or 540
    bpy.ops.wm.save_as_mainfile(filepath=str(destination.with_suffix('.blend')))
    destination.write_text(json.dumps(outputs, separators=(',', ':')))
    print(f'Baked {sum(map(len, outputs.values()))} frames across {len(outputs)} episodes', flush=True)


if __name__ == '__main__':
    bake(*(Path(value) for value in sys.argv[sys.argv.index('--') + 1:]))
