"""Blender geometry, axle contact, and camera for the 777-9 illustrated takeoff."""

import json
import math
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from episodes import FPS, SIZE
from world import Mesh, Stage, area, box, clamp, cylinder, ease, empty, group, material, mix, ring, surface, tube


RADIUS = .6604
AXLES = (-2.93, -1.48, 0.0)
AXLE_SPREAD = 1.40
MAIN_Y = 6.375
TAIL_PROOF = Vector((26.75, 0, 5.22))
STATIONS = (
    (-46.95, .05, 4.95), (-46.65, .56, 5.10), (-46.0, 1.12, 5.35),
    (-44.8, 1.83, 5.47), (-43.0, 2.43, 5.65), (-40.5, 2.91, 5.66),
    (-37.6, 3.095, 5.65), (-30, 3.10, 5.65), (4.5, 3.10, 5.65),
    (11.0, 3.07, 5.66), (15.6, 2.86, 5.74), (20.0, 2.39, 5.96),
    (23.7, 1.69, 6.19), (26.75, .94, 6.16), (29.1, .43, 6.22), (29.75, .055, 6.21),
)


def palette():
    return {name: material(name, *params) for name, params in {
        'paint': ('ebeff2', .18, .32), 'gray': ('babfc5', .29, .44),
        'edge': ('535e6b', .48, .36), 'silver': ('aebac5', .65, .27),
        'bright': ('d3dfeb', .80, .23), 'glass': ('202c3a', .30, .24),
        'rubber': ('22262a', .0, .76, ('181c21', '2d3137', 45, .16)),
        'groove': ('161a20', 0, .8), 'gold': ('e9a723', .37, .31),
        'ground': ('666973', .03, .85, ('333740', '646b75', 26, .18)),
        'white': ('edece2', 0, .72), 'grass': ('96916a', .0, .94, ('77684d', 'a4a170', 8, .24)),
        'trees': ('38483e', 0, .92), 'sky': ('8daabb', 0, 1),
        'red': ('9a3830', .2, .39),
    }.items()}


def loft(name, rows, segments, mat, owner, parent, y=0):
    vertices = [(x, y + r*math.cos(a*math.tau/segments), z + r*math.sin(a*math.tau/segments))
                for x, r, z in rows for a in range(segments)]
    faces = [(i*segments+j, i*segments+(j+1)%segments,
              (i+1)*segments+(j+1)%segments, (i+1)*segments+j)
             for i in range(len(rows)-1) for j in range(segments)]
    faces += [tuple(reversed(range(segments))), tuple(range(len(vertices)-segments, len(vertices)))]
    obj = surface(name, vertices, faces, mat, owner, parent)
    for face in obj.data.polygons[:-2]:
        face.use_smooth = True
    return obj


def outline(name, vertices, mat, owner, parent, thickness):
    obj = surface(name, vertices, [tuple(range(len(vertices)))], mat, owner, parent)
    obj.modifiers.new('Skin thickness', 'SOLIDIFY').thickness = thickness
    edge = obj.modifiers.new('Rounded edges', 'BEVEL')
    edge.width, edge.segments = thickness*.44, 3
    return obj


def skin(x, angle, side, offset=.012):
    for (x0, r0, z0), (x1, r1, z1) in zip(STATIONS, STATIONS[1:]):
        if x0 <= x <= x1:
            u = (x-x0)/(x1-x0)
            r = mix(r0, r1, u) + offset
            return (x, side*r*math.cos(angle), mix(z0, z1, u) + r*math.sin(angle))
    raise ValueError(x)


def window_panels(owner, craft, m):
    windows = Mesh()
    for side in (-1, 1):
        for index in range(88):
            x = -36.7 + index*.653
            if any(abs(x-door) < .95 for door in (-37.3, -21.1, -.6, 12.6, 19.0)):
                continue
            patch = [skin(x+.155*math.cos(a*math.tau/10), .17+.049*math.sin(a*math.tau/10), side)
                     for a in range(10)]
            windows.face(patch if side > 0 else list(reversed(patch)), m['glass'])
        for x in (-37.3, -21.1, -.6, 12.6, 19.0):
            corners = [(x-.48, .46), (x+.48, .46), (x+.48, -.16), (x-.48, -.16)]
            tube('Passenger door seam', [skin(t, a, side, .020) for t,a in (*corners, corners[0])],
                 .013, m['edge'], owner, craft)
        for pane in [[(-45.18,.42),(-44.31,.49),(-43.98,.31),(-44.93,.26)],
                     [(-44.17,.48),(-42.92,.42),(-42.86,.29),(-43.93,.31)]]:
            points = [skin(x, a, side, .026) for x,a in pane]
            surface('Flight deck glazing', points, [(0,1,2,3)], m['glass'], owner, craft)
    windows.object('Two rows of passenger windows', owner, craft)


def build_airframe(owner, craft, m):
    loft('777-9 fuselage', STATIONS, 80, m['paint'], owner, craft)
    window_panels(owner, craft, m)
    outline('Swept vertical stabilizer', [(14,0,7.4),(24,0,18.9),(27.9,0,18.9),
            (29,0,7.1),(26.8,0,6.2)], m['paint'], owner, craft, .25)
    for sign in (-1, 1):
        row = [(x, sign*y, z) for x,y,z in [(-15.4,2.7,5.55),(-8.1,10,4.62),
               (6.1,27.7,5.75),(13.9,35.9,7.55),(15.2,35.9,7.55),(9.6,26,5.66),
               (4.7,10,4.1),(3.4,3,3.72)]]
        outline('Extended swept wing', row, m['paint'], owner, craft, .38)
        row = [(x, sign*y, z) for x,y,z in [(17.5,.5,6.6),(24.4,10.8,8.3),
               (27,10.8,8.3),(27.8,1.0,6.5)]]
        outline('Horizontal stabilizer', row, m['paint'], owner, craft, .21)
        y = sign*9.45
        outline('Engine pylon', [(-15.4,y,4.65),(-9,y,4.56),(-7.4,y,3.25),(-14.8,y,3.18)],
                m['gray'], owner, craft, .53)
        loft('GE9X nacelle', [(-16.6,1.68,3.1),(-16.42,1.84,3.1),(-15.6,1.99,3.12),
             (-13.5,2.00,3.14),(-10.2,1.65,3.20),(-8.6,1.32,3.23),(-8.18,1.31,3.23)],
             68, m['paint'], owner, craft, y)
        lip = ring('Inlet ring', 1.50, 1.74, -.10, .11, m['bright'], owner, craft, segments=64)
        lip.location, lip.rotation_euler.y = (-16.62,y,3.10), math.pi/2
        cylinder('Dark fan face', (-16.77,y,3.10), (-16.76,y,3.10), 1.52, m['glass'], owner, craft, sides=64)
        cylinder('Turbine exhaust', (-8.25,y,3.23), (-7.75,y,3.23), 1.08, m['edge'], owner, craft, sides=56)
        cylinder('Cone spinner', (-16.84,y,3.10), (-16.77,y,3.10), .33, m['gray'], owner, craft, sides=38)
        fan = Mesh()
        for i in range(18):
            a = i*math.tau/18
            fan.face([(-16.82, y+r*math.cos(a+t), 3.10+r*math.sin(a+t))
                      for r,t in ((.25,0),(1.48,.22),(1.45,.32),(.26,.11))], m['edge'])
        fan.object('Fan blades', owner, craft)
        cylinder('Tail position light', (29.7,0,6.21),(29.81,0,6.21), .049, m['white'], owner, craft)


def wheel(owner, parent, x, y, m, radius=RADIUS, width=.533):
    rotor = empty('Rolling tire and rim', owner, parent)
    rotor.location = (x,y,0)
    cylinder('Round-shoulder radial tire', (0,-width/2,0),(0,width/2,0),radius,
             m['rubber'], owner, rotor, sides=58, bevel=.074)
    for s in (-1, 1):
        face = s*width/2
        cylinder('Aluminum wheel rim', (0,face,0),(0,face+s*.024,0),radius*.55,
                 m['silver'], owner, rotor, sides=38, bevel=.011)
        cylinder('Recessed brake hub', (0,face+s*.025,0),(0,face+s*.031,0),radius*.43,
                 m['edge'], owner, rotor, sides=38)
        cylinder('Axle cap', (0,face+s*.032,0),(0,face+s*.058,0),radius*.146,
                 m['bright'], owner, rotor, sides=28, bevel=.006)
        bolts = Mesh()
        for index in range(10):
            a = math.tau*index/10
            bx,bz = radius*.34*math.sin(a), radius*.34*math.cos(a)
            bolts.box((bx,face+s*.040,bz),(.037,.022,.037),m['bright'])
        bolts.object('Hub bolts', owner, rotor)
    return rotor


def link_pose(obj, a, b):
    a, b = Vector(a), Vector(b)
    obj.location = (a+b)/2
    obj.rotation_euler = (b-a).to_track_quat('Z','Y').to_euler()
    obj.scale.z = (b-a).length


class Takeoff(Stage):
    def __init__(self, plan, plate):
        super().__init__(plan, (.52,.65,.79))
        self.camera.data.clip_end = 510
        self.camera.data.sensor_fit = 'VERTICAL'
        self.plan = plan
        self.open, self.open_end, self.contact, self.proof, self.loop = [b['frame'] for b in plan['beats']]
        self.owner = group('777-9 airframe and mechanism')
        self.ground = group('Paine Field runway')
        self.distant = group('Distant background')
        self.body = empty('Body rotates about rear axle', self.owner)
        self.m = m = palette()
        build_airframe(self.owner,self.body,m)
        self.wheels, self.bogies, self.links = [], [], []
        for y in (-MAIN_Y, MAIN_Y):
            bogie = empty('Three-axle bogie', self.owner, self.body)
            self.bogies.append(bogie)
            bogie.location = (AXLES[1],y,0)
            box('Bogie beam', (0,0,.18),(3.24,.40,.27),m['edge'],self.owner,bogie,.067)
            for x in AXLES:
                local_x = x-AXLES[1]
                cylinder('Axle tube', (local_x,-.96,0),(local_x,.96,0),.105,
                         m['silver'],self.owner,bogie,sides=30,bevel=.012)
                for side in (-1,1):
                    self.wheels.append(wheel(self.owner,bogie,local_x,side*AXLE_SPREAD/2,m))
            x = AXLES[1]
            cylinder('Polished oleo piston',(x,y,.22),(x,y,2.41),.168,m['bright'],self.owner,self.body,sides=44)
            cylinder('Upper main strut',(x,y,1.28),(x,y,4.05),.27,m['gray'],self.owner,self.body,sides=44,bevel=.035)
            cylinder('Drag brace',(x+.14,y,1.24),(x-2.25,y*.77,3.35),.129,
                     m['silver'],self.owner,self.body,sides=32,bevel=.026)
            for z in (1.35,1.46,1.74):
                cylinder('Strut collar',(x,y,z),(x,y,z+.075),.292,m['edge'],self.owner,self.body,sides=38)
            upper, end = (x-.22,y-.1,1.87), (AXLES[0]+.16,y-.1,.32)
            finish = m['gold'] if y < 0 else m['silver']
            shell = cylinder('Semi-lever actuator barrel',(0,0,-.5),(0,0,.5),.097,finish,
                             self.owner,self.body,sides=36,bevel=.010)
            rod = cylinder('Semi-lever actuator rod',(0,0,-.5),(0,0,.5),.053,m['bright'],
                           self.owner,self.body,sides=30,bevel=.005)
            self.links.append((bogie,shell,rod,upper,end))
            tube('Hydraulic hose',[(x+.16,y-.12,2.72),(x+.27,y-.16,2.22),(x+.22,y-.20,1.98),
                 (upper[0]+.14,upper[1],upper[2]-.03)],.025,m['edge'],self.owner,self.body)
        x = -33.81
        nose = empty('Nose gear',self.owner,self.body)
        nose.location = (x,0,-.114)
        for y in (-.39,.39):
            self.wheels.append(wheel(self.owner,nose,0,y,m,radius=.546,width=.38))
        cylinder('Nose oleo',(x,0,-.1),(x,0,2.9),.14,m['silver'],self.owner,self.body,sides=32)
        self.panel = outline('Near gear inspection panel',
                             [(-2.91,-MAIN_Y-.39,.48),(-.91,-MAIN_Y-.39,.72),
                              (-.98,-MAIN_Y-.39,2.92),(-2.96,-MAIN_Y-.39,2.62)],
                             m['paint'],self.owner,self.body,.055)
        self.panel_default = self.panel.location.copy()
        self.set_runway(plate)
        self.set_light()

    def set_runway(self, plate):
        m = self.m
        box('Runway pavement',(0,0,-.09),(380,47,.18),m['ground'],self.ground,bevel=0)
        box('Dry summer grass',(0,0,-.27),(660,318,.33),m['grass'],self.ground,bevel=0)
        marks = Mesh()
        for x in range(-170,171,12):
            marks.box((x,-8.10,.008),(5.65,.23,.007),m['white'])
            marks.box((x,0,.008),(5.65,.25,.007),m['white'])
        marks.box((0,22.95,.008),(340,.25,.007),m['white'])
        marks.object('Painted runway stripes', self.ground)
        self.sky_plane = surface('Distant Paine Field background',
             [(-135,108,-11),(135,108,-11),(135,108,90),(-135,108,90)],
             [(0,1,2,3)],m['sky'],self.distant)
        uv = self.sky_plane.data.uv_layers.new(name='Camera-aligned scenery')
        for corner, coords in zip(uv.data, ((0,0),(1,0),(1,1),(0,1))):
            corner.uv = coords
        if plate:
            img = bpy.data.images.load(str(plate),check_existing=True)
            img.colorspace_settings.name = 'sRGB'
            mat = bpy.data.materials.new('ComfyUI distant forest projection')
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            tex = nodes.new('ShaderNodeTexImage')
            tex.image = img
            tex.extension = 'EXTEND'
            emission = nodes.new('ShaderNodeEmission')
            mat.node_tree.links.new(tex.outputs['Color'], emission.inputs['Color'])
            mat.node_tree.links.new(emission.outputs[0], nodes.get('Material Output').inputs['Surface'])
            self.sky_plane.data.materials[0] = mat
        else:
            terrain = Mesh()
            for i in range(120):
                x = (i-60)*2.4
                height = 8.5 + 7.7*math.sin(i*2.194)**2 + 2.4*math.sin(i*.43)
                for spread, bottom, top in ((3.0,-1,.65),(2.5,.20,.85),(1.85,.40,1.0)):
                    low = bottom if bottom < 0 else bottom*height
                    terrain.face([(x-spread,104,low),(x+spread,104,low),(x+.14,104,height*top)],m['trees'])
            terrain.object('Distant tree composition guide',self.distant)

    def set_light(self):
        self.scene.view_settings.view_transform = 'AgX'
        self.scene.view_settings.look = 'AgX - Medium High Contrast'
        sun = bpy.data.lights.new('Warm Paine Field sun','SUN')
        sun.energy, sun.angle, sun.color = 2.65, .037, (1,.88,.76)
        obj = bpy.data.objects.new('Sun',sun)
        self.lighting.objects.link(obj)
        obj.rotation_euler = Vector((.42,.58,-.67)).to_track_quat('-Z','Y').to_euler()
        area('Cool edge from sky',(0,5,10),(0,-6,2),2300,15,(.69,.82,1),self.lighting)
        area('Runway bounce',(-11,-17,4),(0,-6,1.5),1350,14,(.90,.94,1),self.lighting)
        self.scene.world.node_tree.nodes.get('Background').inputs[1].default_value = .66

    def primary_clock(self, frame):
        if frame >= self.loop:
            # Keep the comparison on screen into the final line, then replay cleanly into frame zero.
            p = clamp((frame - self.loop)/(self.plan['count']-self.loop))
            return mix(-20, 0, ease((p-.63)/.37))
        return frame

    def apply(self, frame, compare=None):
        f = self.primary_clock(frame)
        close = ease((f-self.open_end)/26)
        peel = ease((f-self.open_end-24)/12)
        if compare:
            p = ease((frame-self.proof)/60)
            pitch = math.radians(mix(5.5,9.5,p))
            distance = -21 - 2.9*p
            lift = 0.
        else:
            pitch = math.radians(.42 + 5.17*ease(f/53) +
                                 1.6*ease((f-60)/max(1,self.contact-60)) +
                                 3.20*ease((f-self.contact)/76))
            distance = -.104*f
            lift = 1.36*ease((f-self.contact-52)/42)
        free = compare == 'free'
        x_center = AXLES[1]
        height = RADIUS + lift + (x_center*math.sin(pitch) if free else 0)
        self.body.location = (distance,0,height)
        self.body.rotation_euler.y = pitch
        for bogie, shell, rod, top, end in self.links:
            bogie.rotation_euler.y = -pitch if free else 0
            y = bogie.location.y
            point = Vector((end[0]-x_center,-.1,end[2]))
            point.rotate(bogie.rotation_euler)
            point += Vector((x_center,y,0))
            join = Vector(top).lerp(point,.58)
            link_pose(shell,top,join)
            link_pose(rod,join,point)
        for index, rotor in enumerate(self.wheels):
            rotor.rotation_euler.y = -distance/(RADIUS if index<12 else .546)
        self.panel.location = self.panel_default + Vector((-.12*peel,-.78*peel,1.65*peel))
        self.panel.rotation_euler.x = -.88*peel
        self.panel.hide_render = bool(compare or peel>.985)

        if compare:
            self.view((distance+25.3,-43,4.15),(distance+25.3,0,2.66),74,ortho=6.15)
        else:
            target_x = distance + mix(-4.31,-1.80,close)
            target_z = mix(3.18,2.25,close) + lift*.62
            self.view((target_x+mix(7.8,3.9,close),-54,mix(4.0,3.8,close)+lift*.65),
                      (target_x,-5.8,target_z),mix(77,138,close))
        bpy.context.view_layer.update()
        if compare:
            tail = self.body.matrix_world @ TAIL_PROOF
            land = Vector((tail.x,tail.y,0))
            return [[round(v.x,6),round(1-v.y,6)] for v in (
                world_to_camera_view(self.scene,self.camera,tail),world_to_camera_view(self.scene,self.camera,land))]
        return None


STATE = None


def initialize(root, plate=None, save=False):
    global STATE
    root = Path(root)
    plan = json.loads((root/'timing.json').read_text(encoding='utf-8'))
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    stage = Takeoff(plan, plate)
    scene = stage.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.fps = FPS
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 8
    scene.eevee.taa_render_samples = 6
    scene.eevee.use_raytracing = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    scene.frame_start, scene.frame_end = 1, plan['count'] + 12
    stage.apply(0)
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'scene.blend'))
    STATE = stage, root


def capture(name, frames, percent=100, compare=None):
    from pilatus_rtx import gpu_report

    stage, root = STATE
    scene = stage.scene
    out = root/name
    out.mkdir(exist_ok=True)
    scene.render.resolution_x, scene.render.resolution_y = (1080,600) if compare else SIZE
    scene.render.resolution_percentage = percent
    anchors = {}
    for frame in frames:
        scene.frame_set(frame+1)
        points = stage.apply(frame,compare)
        if points:
            anchors[str(frame)] = points
        path = out/f'{frame:04d}.png'
        if not path.is_file() or path.stat().st_size < 2048:
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
    (out/'gpu.json').write_text(json.dumps(gpu_report()),encoding='utf-8')
    if anchors:
        path = out/'anchors.json'
        prior = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
        path.write_text(json.dumps(prior | anchors),encoding='utf-8')
    print(f'{name}: {frames[0]}–{frames[-1]} ({len(frames)} frames)',flush=True)


def guide():
    stage, root = STATE
    scene = stage.scene
    stage.owner.hide_render = True
    stage.camera.data.sensor_fit = 'HORIZONTAL'
    stage.view((0,-28,39.5),(0,108,39.5),44,ortho=270)
    scene.render.resolution_x, scene.render.resolution_y = 1536, 576
    rgb, depth = root/'room_base',root/'room_depth'
    rgb.mkdir(exist_ok=True)
    depth.mkdir(exist_ok=True)
    scene.render.filepath = str(rgb/'field.png')
    bpy.ops.render.render(write_still=True)
    bpy.context.view_layer.use_pass_z = True
    graph = bpy.data.node_groups.new('Paine Field depth', 'CompositorNodeTree')
    graph.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    scene.compositing_node_group = graph
    scene.use_nodes = True
    layers = graph.nodes.new('CompositorNodeRLayers')
    norm = graph.nodes.new('CompositorNodeNormalize')
    invert = graph.nodes.new('CompositorNodeInvert')
    out = graph.nodes.new('NodeGroupOutput')
    graph.links.new(layers.outputs['Depth'],norm.inputs['Value'])
    graph.links.new(norm.outputs['Value'],invert.inputs['Color'])
    graph.links.new(invert.outputs[0],out.inputs[0])
    scene.view_settings.view_transform = 'Raw'
    scene.view_settings.look = 'None'
    scene.render.image_settings.color_mode = 'BW'
    scene.render.filepath = str(depth/'field.png')
    bpy.ops.render.render(write_still=True)
