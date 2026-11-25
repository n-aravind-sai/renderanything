"""Render the shared Pilatus cabin and export the registration points for Canvas."""
import json
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from pilatus_rtx import gpu_report


def render_backplate():
    scene = bpy.context.scene
    output = Path(bpy.data.filepath).parent
    actor = bpy.data.collections['3D passenger – MCP test']
    base = actor.objects['Passenger standing on the saloon floor']
    floor_to_world = base.matrix_world.copy()
    train = base.parent.matrix_world.copy()
    actor.hide_render = True

    # Recreate only the floor contact shadows, in the cabin's coordinate system.
    vertices = [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]
    blob = bpy.data.meshes.new('Soft floor contact shape')
    blob.from_pydata(vertices, [], [(0, 1, 2, 3)])
    uv = blob.uv_layers.new()
    for loop, xy in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = xy
    matte = bpy.data.materials.new('Soft floor contact shadow')
    matte.use_nodes = True
    matte.surface_render_method = 'DITHERED'
    nodes, links = matte.node_tree.nodes, matte.node_tree.links
    nodes.clear()
    coord = nodes.new('ShaderNodeTexCoord')
    distance = nodes.new('ShaderNodeVectorMath')
    distance.operation = 'DISTANCE'
    distance.inputs[1].default_value = (.5, .5, 0)
    links.new(coord.outputs['UV'], distance.inputs[0])
    fade = nodes.new('ShaderNodeMapRange')
    fade.interpolation_type = 'SMOOTHERSTEP'
    fade.inputs['From Min'].default_value = .04
    fade.inputs['From Max'].default_value = .48
    fade.inputs['To Min'].default_value = .40
    fade.inputs['To Max'].default_value = 0
    links.new(distance.outputs['Value'], fade.inputs['Value'])
    mix = nodes.new('ShaderNodeMixShader')
    links.new(fade.outputs[0], mix.inputs[0])
    links.new(nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    dark = nodes.new('ShaderNodeEmission')
    dark.inputs[0].default_value = (.024, .036, .040, 1)
    links.new(dark.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    blob.materials.append(matte)
    feet = ((-.094, -.045, .012), (.094, -.065, .012))
    for i, foot in enumerate(feet):
        obj = bpy.data.objects.new(f'Boot contact {i + 1}', blob)
        scene.collection.objects.link(obj)
        obj.matrix_world = floor_to_world
        obj.location = floor_to_world @ Vector(foot)
        obj.scale = (.107, .143, 1)

    width, height = 1080, 1920

    def project(point):
        coords = world_to_camera_view(scene, scene.camera, point)
        assert coords.z > 0
        return [round(coords.x * width, 2), round((1 - coords.y) * height, 2)]

    anchors = {
        'feet': [project(floor_to_world @ Vector(point)) for point in feet],
        'cap': project(floor_to_world @ Vector((0, 0, 1.55))),
        'hand': project(train @ Vector((-.371, 4.074, 1.493))),
    }
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = 40
    scene.render.filepath = str(output / 'cabin.png')
    bpy.ops.render.render(write_still=True)
    (output / 'anchors.json').write_text(json.dumps(anchors), encoding='utf-8')
    return {'gpu': gpu_report()['renderer'], **anchors}
