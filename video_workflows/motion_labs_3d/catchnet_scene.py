"""Build the approved Teton Pass illustration as a Blender-native animated scene."""

import json
import math
from pathlib import Path
import random

import bpy
from mathutils import Vector

from episodes import FPS, SIZE
from nov29_scene_helpers import sun
from snowplow_scene import SnowplowTripEdge
from world import Mesh, Stage, area, box, clamp, cylinder, ease, empty, group, material, mix, surface


NET_X = .45
OUTLET_Y = -2.17
HEIGHTS = (.48, .67, .86, 1.05, 1.24)
Y_GRID = (-2.17, -1.70, -1.23, -.82, -.41, 0, .41, .82, 1.23, 1.70, 2.17)
PINS = (-1.42, -1.02, -.62, -.22)
AXLE = 2.07
BUMPER = 3.20
START = -4.14
STOP = 2.48
CONTACT = 19


def cable_mesh(rows, radius=.017):
    mesh = Mesh()
    for row in rows:
        for a, b in zip(row, row[1:]):
            mesh.rod(a, b, radius, 0, sides=7)
    return mesh


def net_geometry(station, pull):
    x = station + pull
    side = station + .37 * pull
    rows = []
    for height in HEIGHTS:
        rows.append([(x if abs(y) <= 1.23 else mix(x, side, (abs(y) - 1.23)/.94), y, height)
                     for y in Y_GRID])
    return [*rows, *[[row[i] for row in rows] for i in range(len(Y_GRID))]]


def keyed_shape(name, soft, loaded, alloy, owner):
    obj = surface(name, soft.vertices, soft.faces, alloy, owner)
    obj.shape_key_add(name='Rest')
    key = obj.shape_key_add(name='Loaded', from_mix=False)
    for vertex, point in zip(key.data, loaded.vertices, strict=True):
        vertex.co = point
    return key


def strip_y(x):
    if PINS[0] <= x <= PINS[-1]:
        return OUTLET_Y + .117 * math.cos(math.pi*(x - PINS[0])/.4)
    edge = PINS[0] if x < PINS[0] else PINS[-1]
    return OUTLET_Y + (.117 if x < PINS[0] else -.117) * (1 - ease(abs(x - edge)/.44))


def steel_ribbon(owner, alloy):
    internal = [(-1.79 + i * (2.02 / 96)) for i in range(97)]
    vertices, faces = [], []
    for x in internal + [.38]:
        y = strip_y(x)
        i = len(vertices)
        vertices.extend([(x, y-.013, .723), (x, y+.013, .723),
                         (x, y+.013, .925), (x, y-.013, .925)])
        if i:
            faces.extend([(i-4+k, i+k, i+(k+1)%4, i-4+(k+1)%4) for k in range(4)])
    faces.extend([(3, 2, 1, 0), tuple(range(len(vertices)-4, len(vertices)))])
    ribbon = surface('Steel strip through four staggered pins', vertices, faces, alloy, owner)
    ribbon.shape_key_add(name='Rest')
    deployed = ribbon.shape_key_add(name='Strip travel', from_mix=False)
    for v in list(deployed.data)[-4:]:
        v.co.x += 1.82
    bevel = ribbon.modifiers.new('Rolled tape edges', 'BEVEL')
    bevel.width, bevel.segments = .006, 2
    return deployed


def pine_stand(owner):
    rng = random.Random(60215)
    mesh = Mesh()
    barks = material('Pine trunk', '624a35', 0, .80)
    foliage = [material(f'Forest canopy {i}', c, 0, .92) for i, c in
               enumerate(('263e2d', '3f5633', '4b613e', '53654a'))]
    grass = material('Dry mountain grass', '777452', 0, .88)
    ridge = material('Weathered mountain rock', '85857b', 0, .94)
    land = Mesh()
    def terrain_position(r, c):
        x, y = (c-12.5)*2.3, 7+r*2.25
        return x, y, max(0, y-7)*(.31+.079*math.sin(x*.23)) + 1.1*math.sin(x*.12+y*.19)

    for r in range(16):
        for c in range(25):
            land.face([terrain_position(a,b) for a,b in ((r,c),(r,c+1),(r+1,c+1),(r+1,c))],
                      grass if (r+c)%4 else ridge)
    land.object('Roadside mountain contours', owner)
    for _ in range(126):
        x, y = rng.uniform(-29, 30), rng.uniform(7.1, 43)
        z = max(0, y-7)*(.31+.079*math.sin(x*.23)) + 1.1*math.sin(x*.12+y*.19)-.16
        height = rng.uniform(2.4, 6.6)
        mesh.rod((x, y, z), (x, y, z+height), .059, barks, sides=6)
        for tier in range(5):
            h = height*(.25+.135*tier)
            radius = height*(.24-.037*tier)
            phase = rng.random()*math.tau
            ring = [(x+radius*math.cos(phase+a*math.tau/9), y+radius*math.sin(phase+a*math.tau/9), z+h)
                    for a in range(9)]
            for a in range(9):
                mesh.face([ring[a], ring[(a+1)%9], (x, y, z+height*(.60+.1*tier))], foliage[tier%4])
    mesh.object('Wyoming hillside pines', owner)


class CatchNet(Stage):
    def __init__(self, plan):
        super().__init__(plan, (.48, .65, .87))
        self.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .48
        self.scene.view_settings.view_transform = 'AgX'
        self.scene.view_settings.look = 'AgX - Medium High Contrast'
        self.scene.view_settings.exposure = .28
        sun(self, (-.63, .44, -.76), (1., .90, .77), 2.15)
        area('Cool ambient fill from the open sky', (5, -9, 11), (0, 0, 1), 1050, 11, (.73, .86, 1), self.lighting)
        self.environment = group('COL_Terrain')
        pine_stand(self.environment)
        lane = group('COL_Lane')
        vehicle = group('COL_Truck')
        mechanism = group('COL_Arrestor')
        m = SnowplowTripEdge.palette()
        m['orange'] = material('Safety orange truck enamel', 'ce621c', .22, .33,
                               ('bd5c27', 'd47231', 19, .07))
        m['glass'] = material('Reflected sky in truck glass', '214055', .48, .19)
        concrete = material('Formed concrete in daylight', 'b4aaa0', .02, .84,
                            ('898077', 'c8bfb0', 16, .16))
        tar = material('Paved mountain carriageway', '535b62', .03, .83, ('363b41','6f7173',13,.18))
        stripe = material('White enamel velocity reference', 'f0e9ce', .06, .54)
        cable = material('Dark galvanized net strands', '333d46', .52, .46)
        bright_cable = material('Tension lead with polished wear', '435e70', .33, .37)
        pin_steel = material('Blackened machined pins', '385165', .57, .34)
        tape = material('Brushed steel tape', 'e3b77c', .58, .30, ('90774c','ebc989',32,.11))
        case = material('Powder coated steel casing', '1f3d49', .46, .38)

        self.truck = empty('Travel of the truck', vehicle)
        self.wheels = SnowplowTripEdge.vehicle(self, vehicle, m)
        self.truck_mark = box('White rotation witness on front wheel', (.36,-.192,.10), (.12,.028,.060),
                              stripe, vehicle, self.wheels[0], .007)
        box('Continuous arrestor lane', (1, 0, -.092), (42, 4.64, .18), concrete, lane, bevel=.024)
        box('Wyoming highway adjoining the paved ramp', (2, 5.64, -.104), (70, 7.0, .18), tar, lane, bevel=.018)
        shoulder = material('Roadside compacted gravel', '8e8475', 0, .92, ('5e574d','9c9388',13,.15))
        box('Shoulder on camera side', (1, -9.46, -.16), (54, 14.43, .23), shoulder, lane)
        box('Ground continuing below the barrier', (0, -25, -.42), (70, 21, .63), shoulder, lane)
        for x in range(-24, 29, 4):
            box('Highway broken yellow center marking', (x, 5.72, .001), (1.95,.075,.007),
                m['plow'], lane, bevel=0)
        for x in range(-11, 16, 3):
            box('Visible red-white concrete divider seam', (x+.01, 2.41, .51), (.015,.24,.025),
                case, lane, bevel=0)
        for y in (2.40, -2.39):
            box('Low divider plinth', (1.0, y, .197), (36,.29,.40), concrete, lane)
        for x in (-9, -5, 6.4, 10.3, 14.2):
            box('Reinforced barrier segments', (x, 2.45, .52), (3.84,.42,1.02), concrete, lane, bevel=.038)
        for x in (-8.35, -3.95, 7.88, 12.2):
            box('Near-side barrier outside the cutaway', (x, -2.45, .48), (3.70,.42,.92), concrete, lane, bevel=.038)
        for x in (-.8, AXLE+STOP+.08):
            box('Fixed lane witness stripe', (x, -.78, .008), (.095,1.72,.016), stripe, lane, bevel=.003)
        for x in (7.8, 11.45):
            net = cable_mesh(net_geometry(x, 0))
            surface('Unloaded downstream net', net.vertices, net.faces, cable, mechanism)
        max_pull = STOP + BUMPER - NET_X
        self.net = keyed_shape('Deforming CatchNet cables', cable_mesh(net_geometry(NET_X, 0)),
                               cable_mesh(net_geometry(NET_X, max_pull)), cable, mechanism)
        self.lead = keyed_shape('Near net lead drawn out of the wall',
                                cable_mesh([[(-.005, OUTLET_Y, .822), (.38, OUTLET_Y, .822),
                                             (NET_X, OUTLET_Y, .86)]], .039),
                                cable_mesh([[(1.71, OUTLET_Y, .822), (2.24, OUTLET_Y, .822),
                                             (NET_X+.37*max_pull, OUTLET_Y, .86)]], .039),
                                bright_cable, mechanism)
        box('Absorber cradle and steel base', (-.81, OUTLET_Y, .535), (2.10,.57,.13), case, mechanism, bevel=.032)
        for y in (OUTLET_Y-.29, OUTLET_Y+.29):
            box('Longitudinal housing flange', (-.82, y, .631), (2.09,.075,.25), case, mechanism)
        for x in (-1.86, .235):
            for y in (OUTLET_Y-.23, OUTLET_Y+.23):
                cylinder('Housing anchor bolt', (x,y,.58), (x,y,.64), .04, m['steel'], mechanism, sides=8)
        for i, x in enumerate(PINS):
            y = OUTLET_Y
            cylinder(f'Fixed bending pin {i+1}', (x,y,.609), (x,y,.964), .102, pin_steel, mechanism, bevel=.012)
            cylinder(f'Machined cap on pin {i+1}', (x,y,.953), (x,y,.986), .076, m['steel'], mechanism, bevel=.008)
        self.ribbon = steel_ribbon(mechanism, tape)
        self.cover = box('Removable top of the wall-mounted housing', (-.82,OUTLET_Y,1.011),
                         (2.15,.67,.095), case, mechanism, bevel=.033)
        self.front = box('Housing face that reveals the pins', (-.82,OUTLET_Y-.32,.832),
                         (2.14,.084,.34), case, mechanism, bevel=.019)
        self.witness = [box('Stamped strip travel witness', (-1.65,OUTLET_Y,.931), (.044,.034,.012),
                            stripe, mechanism, bevel=.002) for _ in range(4)]
        self.view((10.67,-15,9.65), (1.37,-.70,1.02), 44, ortho=15.7)
        self.eye = self.camera.location.copy()
        # The foreground pier occludes the editorial reset.
        self.pier = box('Concrete pier used for the reset', (0,0,0), (13.6,.40,19.5), concrete, lane, bevel=.14)
        angles = self.camera.rotation_euler.to_quaternion()
        self.pier.rotation_euler = self.camera.rotation_euler.copy()
        self.pier.rotation_euler.rotate_axis('X', math.pi/2)
        self.pier_base = self.eye + angles @ Vector((0, 0, -1.25))
        self.right = angles @ Vector((1,0,0))

    def apply(self, frame):
        plan = self.plan
        travel_stop = plan['beats'][-1]['frame'] - 6
        u = clamp((frame - CONTACT)/(travel_stop - CONTACT))
        settle = .31 * (1-math.exp(-u*24)) + .69 * (1-(1-u)**2.0)
        if frame < CONTACT:
            distance = mix(START, NET_X-BUMPER, frame/CONTACT)
        else:
            distance = mix(NET_X-BUMPER, STOP, settle)
        amount = clamp((distance+BUMPER-NET_X)/(STOP+BUMPER-NET_X))
        self.truck.location.x = distance
        for wheel in self.wheels:
            wheel.rotation_euler.y = (distance-START)/.535
        self.net.value = self.lead.value = self.ribbon.value = amount
        for i, marker in enumerate(self.witness):
            x = -1.76 + (i*.53 + amount*3.25) % 2.12
            marker.location = (x, strip_y(x), .931)
        start = plan['beats'][1]['frame']
        reveal = ease((frame-start)/35)
        self.cover.scale.z = max(.001, 1-reveal)
        self.cover.location.z = 1.011 - reveal*.43
        self.front.scale.z = max(.001, 1-reveal)
        self.front.location.z = .832 - reveal*.26
        width = self.camera.data.ortho_scale*SIZE[0]/SIZE[1]
        if frame < 7:
            pier_x = mix(0, -1.76*width, ease(frame/7))
        elif frame >= plan['count'] - 11:
            pier_x = mix(1.67*width, 0, ease((frame-plan['count']+11)/10))
        else:
            pier_x = 2*width
        self.pier.location = self.pier_base + self.right*pier_x
        return distance, amount

    def bake(self):
        scene = self.scene
        count = self.plan['count']
        scene.frame_start, scene.frame_end = 1, count
        keys = {0, CONTACT, count-1, *range(1, 12), *range(0, count, 3), *range(count-12, count)}
        for frame in sorted(keys):
            scene.frame_set(frame+1)
            self.apply(frame)
            self.truck.keyframe_insert('location', frame=frame+1)
            for wheel in self.wheels:
                wheel.keyframe_insert('rotation_euler', frame=frame+1)
            for key in (self.net, self.lead, self.ribbon):
                key.keyframe_insert('value', frame=frame+1)
            for obj in (*self.witness, self.cover, self.front, self.pier):
                obj.keyframe_insert('location', frame=frame+1)
            self.cover.keyframe_insert('scale', frame=frame+1)
            self.front.keyframe_insert('scale', frame=frame+1)
        scene.frame_set(1)


def build(path):
    path = Path(path)
    plan = json.loads((path.parent/'timing.json').read_text(encoding='utf-8'))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    stage = CatchNet(plan)
    scene = stage.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.fps = FPS
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.eevee.taa_render_samples = 8
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.compression = 10
    stage.bake()
    bpy.ops.wm.save_as_mainfile(filepath=str(path))


def capture(folder, frames, percent=100, truth=False, indirect=False):
    from pilatus_rtx import gpu_report

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.resolution_percentage = percent
    scene.eevee.use_raytracing = indirect
    scene.render.film_transparent = truth
    bpy.data.collections['COL_Terrain'].hide_render = truth
    scene.render.image_settings.color_mode = 'RGBA' if truth else 'RGB'
    for f in frames:
        path = folder / f'{f:04}.png'
        if path.is_file() and path.stat().st_size > 4096:
            continue
        scene.frame_set(f+1)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
    (folder/'gpu.json').write_text(json.dumps(gpu_report()), encoding='utf-8')


def guide(folder):
    folder = Path(folder)
    (folder/'room_base').mkdir(parents=True, exist_ok=True)
    (folder/'room_depth').mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.frame_set(31)
    for name in ('COL_Lane', 'COL_Truck', 'COL_Arrestor'):
        bpy.data.collections[name].hide_render = True
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.filepath = str(folder/'room_base'/'catchnet-rgb.png')
    bpy.ops.render.render(write_still=True)

    bpy.context.view_layer.use_pass_z = True
    comp = bpy.data.node_groups.new('Room guide depth compositor', 'CompositorNodeTree')
    comp.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    scene.compositing_node_group = comp
    scene.use_nodes = True
    layers = comp.nodes.new('CompositorNodeRLayers')
    normalize = comp.nodes.new('CompositorNodeNormalize')
    invert = comp.nodes.new('CompositorNodeInvert')
    invert.inputs['Invert Alpha'].default_value = False
    out = comp.nodes.new('NodeGroupOutput')
    comp.links.new(layers.outputs['Depth'], normalize.inputs['Value'])
    comp.links.new(normalize.outputs['Value'], invert.inputs['Color'])
    comp.links.new(invert.outputs[0], out.inputs[0])
    scene.view_settings.view_transform = 'Raw'
    scene.view_settings.look = 'None'
    scene.render.image_settings.color_mode = 'BW'
    scene.render.filepath = str(folder/'room_depth'/'catchnet-depth.png')
    bpy.ops.render.render(write_still=True)
