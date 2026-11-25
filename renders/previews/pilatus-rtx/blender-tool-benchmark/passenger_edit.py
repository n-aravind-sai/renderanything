"""Identical three-frame Pilatus edit invoked through either benchmark tool."""
from pathlib import Path
import math

import bpy
from mathutils import Vector

from pilatus_mcp_passenger import place
from pilatus_rtx import gpu_report


def render_passenger():
    scene = bpy.context.scene
    output = Path(bpy.data.filepath).parent
    head = bpy.data.objects['Look to the track']
    body = bpy.data.objects['Jacket and arms']
    hand = bpy.data.objects['Hand']
    upper = bpy.data.objects['Upper sleeve']
    lower = bpy.data.objects['Forearm sleeve']
    assert head.parent == body and hand.parent == body
    eyes = [bpy.data.objects[name] for name in ('Eye', 'Eye.001')]
    irises = [bpy.data.objects[name] for name in ('Iris', 'Iris.001')]
    assert all(obj.parent == head for obj in eyes + irises)
    for eye in eyes:
        eye.scale.z *= 0.83
    for iris in irises:
        iris.scale.z *= 0.84
        iris.location.x -= 0.012
        # Keep the enlarged visible part of the pupil on the sclera surface.
        iris.location.y -= 0.002

    scene.render.resolution_percentage = 55
    scene.eevee.taa_render_samples = 20
    previews = []
    for frame, yaw, pitch, bracing in (
        (265, 0.12, -0.06, 0.36),
        (278, 0.28, -0.12, 1.0),
        (329, 0.60, -0.21, 1.0),
    ):
        scene.frame_set(frame)
        head.rotation_euler.z = yaw
        head.rotation_euler.x = pitch
        bpy.context.view_layer.update()
        train = body.parent.parent
        contact = body.matrix_world.inverted() @ (train.matrix_world @ Vector((-.371, 4.074, 1.493)))
        shoulder = Vector((-.152, -.005, 1.155))
        end = Vector((-.197, -.097, .842)).lerp(contact, bracing)
        reach = end - shoulder
        bend = -reach.normalized().cross(Vector((0, -1, 0))).normalized()
        elbow = (shoulder + end) * 0.5 + bend * math.sqrt(max(.003, .294**2 - reach.length_squared * .25))
        place(upper, shoulder, elbow)
        place(lower, elbow, end)
        hand.location = end
        hand.rotation_euler = (0, math.radians(18) * bracing, math.radians(-24) * bracing)
        hand.scale = (.050, .043, .031)
        preview = output / f'frame-{frame}.png'
        scene.render.filepath = str(preview)
        bpy.ops.render.render(write_still=True)
        if not previews:
            device = gpu_report()
        assert preview.stat().st_size > 1000
        previews.append(preview.name)
    return {'frames': previews, 'device': device['renderer'], 'backend': device['backend']}
