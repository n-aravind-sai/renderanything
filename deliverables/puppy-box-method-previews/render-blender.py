import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import numpy as np


FOLDER = Path(__file__).resolve().parent
PROFILES = json.loads((FOLDER / 'profiles.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def rgba(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb) + (1,)


def ink_material(name, *colors):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    emit = nodes.new('ShaderNodeEmission')
    link = mat.node_tree.links.new
    link(emit.outputs[0], output.inputs['Surface'])
    if len(colors) == 1:
        emit.inputs[0].default_value = rgba(colors[0])
        return mat
    normal = nodes.new('ShaderNodeNewGeometry')
    dot = nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = Vector((-.39, .52, .76)).normalized()
    link(normal.outputs['Normal'], dot.inputs[0])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].position = 0
    ramp.color_ramp.elements[1].position = .47
    ramp.color_ramp.elements.new(.84)
    for element, color in zip(ramp.color_ramp.elements, colors):
        element.color = rgba(color)
    link(dot.outputs['Value'], ramp.inputs['Fac'])
    link(ramp.outputs['Color'], emit.inputs[0])
    return mat


ink = ink_material('Brown-black contour', '271B17')
coat = ink_material('Chestnut cell bands', '805030', '945A37', 'A86B46')
leg = ink_material('Chestnut in shadow', '77472B', '8C5331', 'A26942')
head = ink_material('Muzzle chestnut', '824D2E', 'A16742', 'B37851')
ear = ink_material('Ear ochre', '623A24', '80512B', '8C5731')
blue = ink_material('Collar blue', '235197', '316CB7', '397CCB')
pink = ink_material('Belly details', 'C38A70')


def xyz(x, y, z):
    return ((x - 270) / 100, (480 - y) / 100, z)


def mesh_object(name, vertices, faces, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(material)
    return obj


def line(name, xyz_points, material=ink, thickness=.008, closed=False):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = thickness
    curve.bevel_resolution = 2
    spline = curve.splines.new('POLY')
    spline.points.add(len(xyz_points) - 1)
    for point, pos in zip(spline.points, xyz_points):
        point.co = (*pos, 1)
    spline.use_cyclic_u = closed
    obj = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(obj)
    curve.materials.append(material)


def inside_grid(boundary, spacing):
    x1, y1 = boundary.min(axis=0)
    x2, y2 = boundary.max(axis=0)
    a, b = boundary, np.roll(boundary, -1, axis=0)
    interior = []
    for y in np.arange(y1 + spacing * .5, y2, spacing):
        crossings = np.sort([ax + (y - ay) * (bx - ax) / (by - ay)
                             for (ax, ay), (bx, by) in zip(a, b)
                             if (ay < y) != (by < y)])
        for l, r in zip(crossings[::2], crossings[1::2]):
            interior.extend((x, y) for x in np.arange(l + spacing * .6, r - spacing * .4, spacing))
    return interior


def sculpt(name, profile, base, rise, falloff, material, transform=None):
    boundary = np.asarray(PROFILES[profile])
    if transform:
        x, y, angle, sx, sy = transform
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        boundary = (boundary * [sx, sy]) @ [[c, s], [-s, c]] + [x, y]
    segment = np.roll(boundary, -1, axis=0) - boundary
    seg_length2 = np.sum(segment ** 2, axis=1)

    def surface_height(x, y):
        rel = np.array([x, y]) - boundary
        r = np.clip(np.sum(rel * segment, axis=1) / seg_length2, 0, 1)
        distance = np.min(np.linalg.norm(rel - r[:, None] * segment, axis=1))
        return float(base + rise * (1 - math.exp(-distance / falloff)) ** .72)

    n = len(boundary)
    source = [Vector((x, -y)) for x, y in [*boundary.tolist(), *inside_grid(boundary, 4.8)]]
    pts, _, triangles, _, _, _ = delaunay_2d_cdt(source, [], [list(range(n))], 1, .0001, False)
    top = [xyz(x, -y, surface_height(x, -y)) for x, y in pts]
    bottom = [(x, y, base - .012) for x, y, _ in top]
    count = len(top)
    edges = {}
    for i, j, k in triangles:
        for u, v in ((i, j), (j, k), (k, i)):
            key = tuple(sorted((u, v)))
            edges[key] = None if key in edges else (u, v)
    side = [(v, u, u + count, v + count) for edge in edges.values() if edge for u, v in [edge]]
    faces = [*triangles, *(tuple(j + count for j in reversed(t)) for t in triangles), *side]
    obj = mesh_object(name, top + bottom, faces, material)
    for face in obj.data.polygons[:len(triangles)]:
        face.use_smooth = True
    line(f'{name} ink', [xyz(x, y, base + .006) for x, y in boundary], closed=True)
    return surface_height


# Angle the box surfaces while keeping their projected edges fixed in the review camera.
setting = ink_material('Painted box and bedding', 'FFFFFF')
texture = setting.node_tree.nodes.new('ShaderNodeTexImage')
texture.image = bpy.data.images.load(str(FOLDER / 'setting.png'))
setting.node_tree.links.new(texture.outputs[0], next(node for node in setting.node_tree.nodes if node.type == 'EMISSION').inputs[0])


def set_panel(name, points):
    obj = mesh_object(name, [xyz(*point) for point in points], [(3, 2, 1, 0)], setting)
    uv_layer = obj.data.uv_layers.new(name='Projected drawing')
    for loop in obj.data.loops:
        x, y, _ = points[loop.vertex_index]
        uv_layer.data[loop.index].uv = (x / 540, 1 - y / 960)


set_panel('Wall', [(0, 0, -.60), (540, 0, -.60), (540, 135, .12), (0, 41, .12)])
set_panel('Back boards', [(0, 41, .12), (540, 135, .12), (540, 312, .01), (0, 212, .01)])
set_panel('Bedding', [(0, 212, .01), (540, 312, .01), (540, 960, .01), (0, 783, .01)])
set_panel('Front boards', [(0, 783, .01), (540, 960, .01), (540, 961, .11), (0, 961, .11)])

sculpt('Far foreleg', 'far-front', .09, .17, 12, leg)
sculpt('Far hindleg', 'far-hind', .09, .19, 14, leg)
head_height = sculpt('Head', 'head', .25, .30, 15, head)
sculpt('Ear', 'ear', .56, .10, 11, ear)
sculpt('Collar', 'collar', .52, .13, 4, blue)
body_height = sculpt('Body and near limbs', 'body', .55, .54, 24, coat)


def surface_detail(name, points, height, material=ink, thickness=.007, extra=.009):
    line(name, [xyz(x, y, height(x, y) + extra) for x, y in points], material, thickness)


def spot(name, x, y, rx, ry, height, material, border=ink):
    points = [(x + rx * math.cos(i * math.tau / 24), y + ry * math.sin(i * math.tau / 24)) for i in range(24)]
    rim = [xyz(px, py, height(px, py) + .015) for px, py in points]
    mesh_object(name, [xyz(x, y, height(x, y) + .018), *rim],
                [(0, (j + 1) % 24 + 1, j + 1) for j in range(24)], material)
    line(f'{name} outline', rim, border, thickness=.005, closed=True)


spot('Nose', 28.5, 250, 3.5, 4.5, head_height, ink)
surface_detail('Muzzle', [(40, 261), (53, 258), (69, 257), (88, 257), (108, 259)], head_height)
for index, (x, y) in enumerate([(309, 330), (332, 336), (355, 341), (378, 346), (401, 351),
                                (311, 370), (333, 375), (355, 380), (377, 384), (397, 389)]):
    spot('Belly spot', x, y, 5.3, 5.2 if index < 5 else 2.8, body_height, pink)

for index, (transform, colors, mark) in enumerate([
    ((32, 362, 35, .94, .94), ('C5A777', 'E3CA9B', 'F0D9AD'), [(44, 367), (47, 370), (47, 374)]),
    ((286, 383, 0, .87, .96), ('583E30', '694A34', '77523D'), [(292, 384), (295, 388), (295, 392)]),
    ((330, 384, 0, 1, 1.11), ('624733', '76523A', '886046'), [(338, 387), (341, 391), (339, 395)]),
    ((371, 389, 4, 1.19, 1.25), ('2F2C32', '3D3B43', '494751'), [(381, 394), (384, 398), (381, 402)]),
    ((416, 400, 6, 1.17, 1.24), ('C2A472', 'E0C48E', 'F0D7A5'), [(425, 405), (428, 409), (425, 414)]),
]):
    material = ink_material(f'Puppy {index + 1} coat', *colors)
    height = sculpt(f'Puppy {index + 1}', 'pup', .21 if index == 0 else .41, .30, 7, material, transform)
    surface_detail('Puppy ear', mark, height, thickness=.005)

cam_data = bpy.data.cameras.new('Matched portrait camera')
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 9.6
cam = bpy.data.objects.new('Matched portrait camera', cam_data)
scene.collection.objects.link(cam)
cam.location = (0, 0, 14)
scene.camera = cam
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 12
scene.cycles.use_denoising = False
scene.render.threads_mode = 'FIXED'
scene.render.threads = 5
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'
scene.render.filepath = str(FOLDER / 'blender-clean.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(FOLDER / 'blender-preview.blend'))
bpy.ops.render.render(write_still=True)
