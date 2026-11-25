"""Blender construction and projection shared by the two 3D Shorts."""
import math

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from episodes import FPS, SIZE
from pilatus_rtx_assets import Mesh, material


def clamp(value):
    return min(1., max(0., value))


def ease(value):
    u = clamp(value)
    return u * u * (3 - 2 * u)


def mix(a, b, u):
    if isinstance(a, (list, tuple, Vector)):
        return tuple(mix(left, right, u) for left, right in zip(a, b))
    return a + (b - a) * u


def group(name):
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    return collection


def in_group(obj, owner, parent=None):
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    owner.objects.link(obj)
    obj.parent = parent
    return obj


def empty(name, owner, parent=None):
    obj = bpy.data.objects.new(name, None)
    owner.objects.link(obj)
    obj.parent = parent
    return obj


def box(name, pos, dim, mat, owner, parent=None, bevel=.01):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.dimensions = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.name = name
    obj.location = pos
    obj.data.materials.append(mat)
    if bevel:
        rounder = obj.modifiers.new('Rounded edges', 'BEVEL')
        rounder.width = bevel
        rounder.segments = 3
        rounder.harden_normals = True
        obj.modifiers.new('Weighted face normals', 'WEIGHTED_NORMAL')
    return in_group(obj, owner, parent)


def cylinder(name, bottom, top, radius, mat, owner, parent=None, sides=32, bevel=0):
    a, b = Vector(bottom), Vector(top)
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=(b-a).length)
    obj = bpy.context.object
    obj.name = name
    obj.location = (a+b) / 2
    obj.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = len(polygon.vertices) == 4
    if bevel:
        edges = obj.modifiers.new('Machined edges', 'BEVEL')
        edges.width = bevel
        edges.segments = 2
        edges.harden_normals = True
        obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    return in_group(obj, owner, parent)


def tube(name, points, radius, mat, owner, parent=None):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 1
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    curve.use_fill_caps = True
    line = curve.splines.new('POLY')
    line.points.add(len(points)-1)
    for point, xyz in zip(line.points, points):
        point.co = (*xyz, 1)
    obj = bpy.data.objects.new(name, curve)
    curve.materials.append(mat)
    owner.objects.link(obj)
    obj.parent = parent
    return obj


def surface(name, vertices, faces, mat, owner, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    data.materials.append(mat)
    obj = bpy.data.objects.new(name, data)
    owner.objects.link(obj)
    obj.parent = parent
    return obj


def ring(name, inner, outer, bottom, top, mat, owner, parent, segments=80):
    coords = []
    for i in range(segments):
        angle = i * math.tau / segments
        coords.extend((r*math.cos(angle), r*math.sin(angle), z)
                      for r,z in ((inner,bottom),(outer,bottom),(outer,top),(inner,top)))
    faces = [(4*i+j, 4*((i+1)%segments)+j, 4*((i+1)%segments)+(j+1)%4, 4*i+(j+1)%4)
             for i in range(segments) for j in range(4)]
    obj = surface(name, coords, faces, mat, owner, parent)
    for i,p in enumerate(obj.data.polygons):
        p.use_smooth = i%4 in (1,3)
    return obj


def fade(mat, opacity):
    mat.surface_render_method = 'DITHERED'
    mat.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value = opacity


def area(name, position, target, power, size, color, owner):
    light = bpy.data.lights.new(name, 'AREA')
    light.energy, light.shape, light.size, light.color = power, 'DISK', size, color
    obj = bpy.data.objects.new(name, light)
    owner.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj


class Stage:
    def __init__(self, plan, sky):
        self.plan = plan
        self.scene = bpy.context.scene
        self.lighting = group('Lighting')
        world = bpy.data.worlds.new('Ambient sky')
        self.scene.world = world
        world.use_nodes = True
        background = world.node_tree.nodes.get('Background')
        background.inputs[0].default_value = (*sky, 1.)
        background.inputs[1].default_value = .37
        camera = bpy.data.cameras.new('Portrait lens')
        camera.sensor_fit, camera.sensor_height = 'VERTICAL', 32
        camera.clip_end = 350
        self.camera = bpy.data.objects.new('Shot camera', camera)
        self.lighting.objects.link(self.camera)
        self.scene.camera = self.camera

    def view(self, eye, target, lens, ortho=None):
        self.camera.location = eye
        self.camera.rotation_euler = (Vector(target)-self.camera.location).to_track_quat('-Z','Y').to_euler()
        self.camera.data.type = 'ORTHO' if ortho else 'PERSP'
        self.camera.data.lens = lens
        if ortho:
            self.camera.data.ortho_scale = ortho

    def project(self, point):
        p = world_to_camera_view(self.scene, self.camera, Vector(point))
        return [round(p.x*SIZE[0], 2), round((1-p.y)*SIZE[1],2), round(p.z,3)]

    def shot(self, frame):
        for index, b in enumerate(self.plan['beats']):
            if frame < b['stop']:
                return index, (frame-b['frame']) / (b['stop']-b['frame'])
        raise IndexError(frame)

    def seconds(self, frame):
        return frame / FPS
