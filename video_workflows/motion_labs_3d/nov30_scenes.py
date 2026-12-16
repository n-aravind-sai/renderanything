"""Original Blender sets and continuous proof shots for the November 30 batch."""
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import bpy
from mathutils import Vector

from nov30_batch import FPS, REVISION, SIZE, WORK
from world import Stage, clamp, ease, empty, group, material, mix, surface, tube


def smooth(obj):
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def oval(name, xyz, size, mat, owner, parent=None, segments=28):
    rings = max(8, segments//2)
    rx,ry,rz = size
    vertices = [(0,0,rz),(0,0,-rz)]
    faces = []
    angles = [i*math.tau/segments for i in range(segments)]
    for row in range(1,rings):
        a = row*math.pi/rings
        vertices.extend((rx*math.sin(a)*math.cos(theta), ry*math.sin(a)*math.sin(theta), rz*math.cos(a))
                        for theta in angles)
    for i in range(segments):
        j = (i+1)%segments
        last = 2+(rings-2)*segments
        faces.extend(((0,2+i,2+j), (1,last+j,last+i)))
        for row in range(rings-2):
            offset = 2+row*segments
            faces.append((offset+i,offset+i+segments,offset+j+segments,offset+j))
    obj = surface(name,vertices,faces,mat,owner,parent)
    obj.location = xyz
    return smooth(obj)


def bevel_edges(obj, width):
    if width:
        mod = obj.modifiers.new('Rounded edges','BEVEL')
        mod.width, mod.segments = width, 2
        mod.harden_normals = True
        obj.modifiers.new('Weighted normals','WEIGHTED_NORMAL')


def box(name, xyz, size, mat, owner, parent=None, bevel=.01):
    x,y,z = (length/2 for length in size)
    vertices = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    obj = surface(name,vertices,faces,mat,owner,parent)
    obj.location = xyz
    bevel_edges(obj,bevel)
    return obj


def cylinder(name, bottom, top, radius, mat, owner, parent=None, sides=24, bevel=0):
    a,b = Vector(bottom),Vector(top)
    depth = (b-a).length
    contour = [(radius*math.cos(i*math.tau/sides),radius*math.sin(i*math.tau/sides)) for i in range(sides)]
    vertices = [(x,y,z) for z in (-depth/2,depth/2) for x,y in contour]
    faces = [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
    faces.extend((tuple(reversed(range(sides))),tuple(range(sides,2*sides))))
    obj = surface(name,vertices,faces,mat,owner,parent)
    obj.location, obj.rotation_euler = (a+b)/2, (b-a).to_track_quat('Z','Y').to_euler()
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    bevel_edges(obj, bevel)
    return obj


def loft(name, rows, mat, owner, parent=None, side=None, samples=32):
    vertices, faces = [], []
    steps = samples if side is None else samples//2+1
    phase = -math.pi/2 if side in (None, 1) else math.pi/2
    for x, y, z, width, height in rows:
        for i in range(steps):
            angle = phase+math.tau*i/samples
            vertices.append((x, y+width*math.cos(angle), z+height*math.sin(angle)))
    for r in range(len(rows)-1):
        for i in range(samples if side is None else steps-1):
            j = (i+1)%steps
            faces.append((r*steps+i, r*steps+j, (r+1)*steps+j, (r+1)*steps+i))
    if side is None:
        faces += [tuple(reversed(range(steps))), tuple(range(len(vertices)-steps,len(vertices)))]
    return smooth(surface(name, vertices, faces, mat, owner, parent))


def profile(name, x0, x1, yz, mat, owner, parent, bevel=.012):
    n = len(yz)
    sides = [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    points = [(x,y,z) for x in (x0,x1) for y,z in yz]
    obj = surface(name, points, [tuple(reversed(range(n))),tuple(range(n,2*n)),*sides], mat, owner, parent)
    if bevel:
        mod = obj.modifiers.new('Edge rounding','BEVEL')
        mod.width, mod.segments = bevel, 2
        obj.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return obj


def weathered(name, color, metallic, roughness, scale, amount):
    mat = material(name, color, metallic, roughness)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    grain = nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = scale
    grain.inputs['Detail'].default_value = 2.0
    grain.inputs['Roughness'].default_value = .7
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = amount
    bump.inputs['Distance'].default_value = .02
    links.new(grain.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], nodes.get('Principled BSDF').inputs['Normal'])
    return mat


def glow(name, color, strength):
    mat = material(name, color, .12, .33)
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Emission Color'].default_value = shader.inputs['Base Color'].default_value
    shader.inputs['Emission Strength'].default_value = strength
    return mat


def message(name, value, pos, size, mat, owner, parent=None, rotation=(0,0,0)):
    mesh = bpy.data.curves.new(name, 'FONT')
    mesh.body, mesh.align_x, mesh.align_y, mesh.size = value, 'CENTER', 'CENTER', size
    obj = bpy.data.objects.new(name, mesh)
    owner.objects.link(obj)
    obj.parent, obj.location, obj.rotation_euler = parent, pos, rotation
    mesh.materials.append(mat)
    return obj


def wheel(name, x, y, z, radius, width, rubber, hub, owner, parent):
    root = empty(name, owner, parent)
    root.location = (x,y,z)
    cylinder('Rubber tread', (0,-width/2,0), (0,width/2,0), radius, rubber, owner, root, 36, .035)
    for side in (-1,1):
        off = side*(width/2+.007)
        cylinder('Metal wheel rim', (0,off,0), (0,off+side*.027,0), radius*.61, hub, owner, root, 28, .01)
        for i in range(5):
            angle = i*math.tau/5
            xx, zz = radius*.37*math.cos(angle), radius*.37*math.sin(angle)
            cylinder('Recessed wheel lug', (xx,off,zz), (xx,off+side*.033,zz),
                     radius*.063, rubber, owner, root, 10)
    return root


def visible(objects, state):
    for obj in objects:
        obj.hide_render = not state


class Set(Stage):
    def __init__(self, plan, ambient, sun_dir, sun_energy):
        super().__init__(plan, ambient)
        self.camera.data.clip_end = 2600
        self.scene.world.node_tree.nodes.get('Background').inputs[1].default_value = .58
        self.set = group('Environment')
        self.machine = group('Machine')
        self.cut = group('Mechanism')
        light = bpy.data.lights.new('Directional daylight', 'SUN')
        light.energy, light.angle, light.color = sun_energy, .135, (1,.90,.81)
        obj = bpy.data.objects.new(light.name, light)
        self.lighting.objects.link(obj)
        obj.rotation_euler = Vector(sun_dir).to_track_quat('-Z','Y').to_euler()
        palette = {
            'steel':('b0bbc3',.75,.29), 'dark':('233746',.30,.43), 'rubber':('20282d',.02,.68),
            'white':('dde7e9',.08,.35), 'yellow':('eab334',.26,.36), 'black':('1a242b',.06,.46),
            'glass':('314c5e',.33,.22), 'red':('ae432e',.20,.43), 'blue':('196f9c',.37,.34),
            'orange':('d88938',.57,.36), 'silver':('778b96',.63,.36), 'green':('657451',.05,.69),
        }
        self.m = {name:material(name,*props) for name, props in palette.items()}
        self.m['road'] = weathered('Textured pavement','343c41',.02,.86,82,.28)
        self.m['concrete'] = weathered('Weathered zinc and concrete','a5a9a4',.13,.72,38,.27)
        self.m['cyan'] = glow('Hydraulic fluid indicator','39bbed',3.0)
        self.m['amber'] = glow('Electrical power indicator','ffb842',2.0)
        self.m['taillight'] = glow('Red signal lens','cc2c25',1.2)

    def b(self, name, xyz, size, color, parent=None, *, owner=None, bevel=.025):
        return box(name, xyz, size, self.m[color], owner or self.machine, parent, bevel)

    def c(self, name, a, b, radius, color, parent=None, *, owner=None, sides=24):
        return cylinder(name,a,b,radius,self.m[color],owner or self.machine,parent,sides)

    def t(self, name, pts, radius, color, parent=None, *, owner=None):
        return tube(name, pts, radius, self.m[color], owner or self.machine, parent)

    def labels(self, label='', sub='', **state):
        return {'label':label, 'sub':sub, **state}


def main():
    import json
    import os
    from pilatus_rtx import gpu_report
    from nov30_vehicles import Airbus, Guardrail, Zipper

    key, mode = sys.argv[sys.argv.index('--')+1:]
    base = WORK/key
    out = base/mode
    plan = json.loads((base/'timing.json').read_text(encoding='utf-8'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.fps = FPS
    scene.render.threads_mode, scene.render.threads = 'FIXED', 5
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = {'stills':36, 'proof':27, 'frames':100}[mode]
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 94
    scene.eevee.taa_render_samples = (8 if REVISION else 6) if mode == 'frames' else (4 if REVISION else 3)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .35
    if REVISION:
        from nov30_revision_scenes import RevisedAirbus, RevisedGuardrail, RevisedZipper
        stages = {'zipper':RevisedZipper, 'a320':RevisedAirbus, 'guardrail':RevisedGuardrail}
    else:
        stages = {'zipper':Zipper, 'a320':Airbus, 'guardrail':Guardrail}
    stage = stages[key](plan)
    count = plan['count']
    if mode == 'stills':
        frames = sorted({round(b['frame'] + q*(b['stop']-b['frame']-1))
                         for b in plan['beats'] for q in (.02,.26,.56,.88)})
    elif mode == 'proof':
        frames = list(range(0, count, 3 if REVISION else 5))
    else:
        frames = list(range(count))
        stage.apply(0)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(base/'scene.blend'))
    anchors = {}
    anchor_file = out/'anchors.json'
    if anchor_file.exists():
        anchors = json.loads(anchor_file.read_text(encoding='utf-8'))

    def checkpoint():
        temp = out/'anchors.next'
        temp.write_text(json.dumps(anchors,separators=(',',':')), encoding='utf-8')
        os.replace(temp,anchor_file)

    def frame_update(current, _depsgraph=None):
        f = current.frame_current
        try:
            anchors[str(f)] = stage.apply(f)
        except Exception as error:
            errors.append(error)

    todo = [f for f in frames if str(f) not in anchors or not (out/f'{f:04}.jpg').is_file()]
    if not todo:
        return
    first, *todo = todo
    anchors[str(first)] = stage.apply(first)
    scene.render.filepath = str(out/f'{first:04}.jpg')
    bpy.ops.render.render(write_still=True)
    (out/'device.json').write_text(json.dumps(gpu_report()),encoding='utf-8')
    checkpoint()
    errors = []
    if mode in ('frames','proof'):
        from itertools import groupby
        step = 1 if mode=='frames' else 3 if REVISION else 5
        scene.frame_step=step
        bpy.app.handlers.frame_change_pre.append(frame_update)
        try:
            for _, run in groupby(enumerate(todo), lambda row: row[0]*step-row[1]):
                run = [f for _,f in run]
                for start in range(0,len(run),80):
                    numbers = run[start:start+80]
                    scene.frame_start, scene.frame_end = numbers[0], numbers[-1]
                    scene.render.filepath = str(out/'####')
                    bpy.ops.render.render(animation=True)
                    if errors:
                        raise errors[0]
                    checkpoint()
        finally:
            bpy.app.handlers.frame_change_pre.remove(frame_update)
    else:
        for f in todo:
            anchors[str(f)] = stage.apply(f)
            scene.render.filepath = str(out/f'{f:04}.jpg')
            bpy.ops.render.render(write_still=True)
        checkpoint()
    if any(str(f) not in anchors or not (out/f'{f:04}.jpg').is_file() for f in frames):
        raise RuntimeError(f'Missing output frames for {key}.')


if __name__ == '__main__':
    main()
