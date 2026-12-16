"""The same aircraft and gate, with an animated towbarless pickup and release."""

import math

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

from environment_lighting import daylight
from jet_bridge_scene import (DOOR_HIGH, DOOR_LEFT, DOOR_LOW, DOOR_RIGHT, JetBridge,
                              aircraft, apron, painted_patch, palette, skin_at)
from pushback_episode import FPS, SIZE
from world import Stage, box, clamp, cylinder, ease, empty, fade, group, material, mix, surface, tube


NOSE = -9.82
MAIN = .62
RADIUS = .366
PICKUP = -.12
DRAW = .46
RISE = .27


def step(time, begin, end):
    return ease((time - begin) / max(.05, end - begin))


def turn_xy(x, y, yaw):
    return x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw)


def steering(distance):
    return step(distance, 6.0, 9.8) * (1 - step(distance, 20.6, 25.5)) / 21


def push_path():
    x = y = yaw = 0.
    result = [(x, y, yaw)]
    for i in range(320):
        curve = steering((i + .5) / 10)
        heading = yaw + curve * .05
        x += math.cos(heading) * .1
        y += math.sin(heading) * .1
        yaw += curve * .1
        result.append((x, y, yaw))
    return result


def visible_sky(world):
    tree = world.node_tree
    link = tree.links.new
    coordinates = tree.nodes.new('ShaderNodeTexCoord')
    separate = tree.nodes.new('ShaderNodeSeparateXYZ')
    absolute = tree.nodes.new('ShaderNodeMath')
    absolute.operation = 'ABSOLUTE'
    gradient = tree.nodes.new('ShaderNodeValToRGB')
    gradient.color_ramp.elements[0].color = (.71,.79,.84,1)
    gradient.color_ramp.elements[1].position = .65
    gradient.color_ramp.elements[1].color = (.105,.33,.63,1)
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 4.7
    noise.inputs['Detail'].default_value = 3.4
    clouds = tree.nodes.new('ShaderNodeValToRGB')
    clouds.color_ramp.elements[0].position = .55
    clouds.color_ramp.elements[1].position = .73
    clouds.color_ramp.elements[1].color = (.54,.54,.54,1)
    color = tree.nodes.new('ShaderNodeMixRGB')
    color.inputs[2].default_value = (.92,.93,.93,1)
    for src, dst in ((coordinates.outputs['Normal'],separate.inputs[0]),
                     (separate.outputs['Z'],absolute.inputs[0]),(absolute.outputs[0],gradient.inputs[0]),
                     (coordinates.outputs['Normal'],noise.inputs['Vector']),
                     (noise.outputs['Fac'],clouds.inputs[0]),(clouds.outputs[0],color.inputs[0]),
                     (gradient.outputs[0],color.inputs[1])):
        link(src,dst)
    background = tree.nodes.new('ShaderNodeBackground')
    link(color.outputs[0],background.inputs[0])
    mix_ray = tree.nodes.new('ShaderNodeMixShader')
    rays = tree.nodes.new('ShaderNodeLightPath')
    link(rays.outputs['Is Camera Ray'],mix_ray.inputs[0])
    link(tree.nodes['Background'].outputs[0],mix_ray.inputs[1])
    link(background.outputs[0],mix_ray.inputs[2])
    link(mix_ray.outputs[0],tree.nodes['World Output'].inputs[0])


def wheel(name, radius, width, owner, parent, m, sides=40):
    root = empty(name, owner, parent)
    cylinder(name + ' · tire', (0, -width / 2, 0), (0, width / 2, 0), radius, m['rubber'],
             owner, root, sides=sides, bevel=.20 * width)
    for sign in (-1, 1):
        face = width / 2 * sign
        cylinder(name + ' · wheel rim', (0, face, 0), (0, face + sign * .018, 0), .60 * radius,
                 m['silver'], owner, root, sides=30, bevel=.01)
        cylinder(name + ' · bearing cap', (0, face, 0), (0, face + sign * .032, 0), .26 * radius,
                 m['dim'], owner, root, sides=18, bevel=.008)
        for i in range(5):
            angle = i * math.tau / 5
            x, z = .385 * radius * math.cos(angle), .385 * radius * math.sin(angle)
            cylinder(name + ' · lug', (x, face + sign * .017, z), (x, face + sign * .027, z),
                     .064 * radius, m['dim'], owner, root, sides=7)
    return root


def contact_shadow_material():
    material = bpy.data.materials.new('Soft tire contact occlusion')
    material.use_nodes = True
    material.surface_render_method = 'BLENDED'
    tree = material.node_tree
    nodes, links = tree.nodes, tree.links
    uv = nodes.new('ShaderNodeTexCoord')
    distance = nodes.new('ShaderNodeVectorMath')
    distance.operation = 'DISTANCE'
    distance.inputs[1].default_value = (.5,.5,0)
    links.new(uv.outputs['UV'],distance.inputs[0])
    fade = nodes.new('ShaderNodeValToRGB')
    ramp = fade.color_ramp
    ramp.elements[0].color = (.49,.49,.49,1)
    ramp.elements[1].position = .48
    ramp.elements[1].color = (0,0,0,1)
    ramp.interpolation = 'EASE'
    links.new(distance.outputs['Value'],fade.inputs[0])
    shader = nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (.010,.013,.017,1)
    shader.inputs['Roughness'].default_value = .95
    links.new(fade.outputs[0],shader.inputs['Alpha'])
    return material


class Pushback(Stage):
    def __init__(self, plan):
        super().__init__(plan, (.28, .46, .64))
        self.camera.data.sensor_fit = 'HORIZONTAL'
        self.camera.data.sensor_width = 36
        self.scene.view_settings.exposure = -.12
        self.e = plan['events']
        self.bounds = [beat['frame'] / FPS for beat in plan['beats']]
        self.path = push_path()
        m = palette()
        m.update({
            'paint': material('Warm safety markings', 'eab140', .06, .60),
            'tug': material('Pearl cream enamel', 'ece7da', .22, .32),
            'arm': material('Satin ochre pickup arms', 'ed9d32', .32, .39),
            'lift': material('Teal cradle steel', '2a7681', .45, .32),
            'shell': material('Near-side painted fender', 'ece7da', .22, .32),
            'amber': material('Amber running light lens', 'ffa647', emission=2.6),
            'lamp': material('Off-white daytime running lamps', 'f9f6e1', emission=1.1),
            'apron': material('Concrete with weathered aggregate', '88837a', .01, .83,
                              ('726e65', 'a8a195', 21, .15)),
        })
        self.m = m
        self.set = group('Airport gate and apron')
        self.plane = group('Same narrow-body aircraft from the jet-bridge Short')
        self.tug = group('Towbarless tractor and functional pickup')
        self.bridge = group('Retracting passenger bridge')
        self.shell = group('Bridge cab roof and side')
        self.near_cab = group('Bridge cab near side')
        daylight(self, azimuth_degrees=-105, elevation_degrees=39, sun_energy=2.8, sky_strength=.62,
                 sun_color=(1., .91, .79), angular_degrees=3.15)
        visible_sky(self.scene.world)
        bounce = bpy.data.lights.new('Open sky reflected off the apron', 'SUN')
        bounce.energy, bounce.color, bounce.use_shadow = .88, (.80,.89,1.), False
        sky_fill = bpy.data.objects.new(bounce.name, bounce)
        self.lighting.objects.link(sky_fill)
        sky_fill.rotation_euler = Vector((.22,-.86,-.36)).to_track_quat('-Z','Y').to_euler()
        apron(self.set, m)
        self.dress_airport()
        JetBridge.build_bridge(self, m)
        self.wheel.hide_render = True
        for child in self.wheel.children:
            child.hide_render = True
        self.arm.hide_render = self.sensor_housing.hide_render = True
        self.body = aircraft(self.plane, m)
        for i in range(31):
            x = -8.08 + i*.58
            window = [(x+.125*math.cos(k*math.tau/18),math.pi-(.295+.103*math.sin(k*math.tau/18)))
                      for k in range(18)]
            painted_patch('Starboard passenger window',window,m['black'],self.plane,self.body)
        for angle_low, angle_high, left, right in ((DOOR_LOW, DOOR_HIGH, DOOR_LEFT, DOOR_RIGHT),
                                                  (-.94, -.53, -3.49, -2.32)):
            verts = [skin_at(mix(left, right, i / 8), mix(angle_low, angle_high, j / 13), .006)
                     for i in range(9) for j in range(14)]
            faces = [(i*14+j, (i+1)*14+j, (i+1)*14+j+1, i*14+j+1)
                     for i in range(8) for j in range(13)]
            door = surface('Closed aircraft door', verts, faces, m['white'] if left == DOOR_LEFT else m['navy'],
                           self.plane, self.body)
            for face in door.data.polygons:
                face.use_smooth = True
        self.build_landing_gear()
        self.build_tug()
        self.last_fade = None

    def dress_airport(self):
        m, owner = self.m, self.set
        trim = material('Brushed gate trim and concrete joint', '67686c', .32, .54)
        blue_gray = material('Reflected concourse glass', '6f9cb4', .37, .27)
        for i in range(-5, 9):
            x = 4.5 * i
            box('Terminal glazing mullion', (x, -20.045, 3.20), (.06, .063, 4.13), m['silver'], owner)
            box('Terminal roof support', (x, -19.51, 2.78), (.28, .34, 5.55), m['pale'], owner, bevel=.025)
        box('Continuous terminal glazing transom', (1.2, -20.074, 3.89), (73, .080, .078), m['silver'], owner)
        for i in range(17):
            x = -13 + 2*i
            box('Concourse window division', (x,22.23,2.35), (.055,.053,1.75), m['rim'], owner, bevel=0)
            if i % 3 == 1:
                box('Sky reflecting in a concourse pane', (x+.96,22.243,2.36), (1.89,.039,1.69), blue_gray, owner, bevel=0)
        box('Distant building overhang', (3,22.245,3.70), (34.1,.67,.17), m['rim'], owner, bevel=.025)
        box('Concourse concrete foundation', (3,22.159,.33), (33.9,.22,.66), trim, owner, bevel=.004)
        for x in (-35,-27,22,28,39,45):
            for i in range(2):
                root = empty('Ground service equipment parked at neighboring stand', owner)
                root.location = (x,.78*i+19.0 + .5*(x%2),0)
                box('Baggage cart side body',(0,0,.62),(2.0,.99,.61), m['pale'] if i else m['navy'], owner, root,.035)
                box('Baggage cart bumper',(0,0,.33),(2.05,1.07,.13), trim, owner, root,.023)
                for k in (-1,1):
                    cylinder('Parked cart wheel',(.68*k,-.60,.196),(.68*k,.60,.196),.197,m['rubber'],owner,root,sides=16)
        for x in (-26.3, -16.2, -8.2, 5.1, 9.1, 16.2, 22.1, 28.11, 36.1, 42.3, 49.1):
            box('Concrete slab expansion joint', (x,0,.0021), (.028,43,.0021), trim, owner, bevel=0)
        for x in (-18, -6, 9, 26, 42):
            tube('Apron lighting mast', [(x, 21.4, 0), (x, 21.4, 10)], .095, m['dim'], owner)
            box('Apron light rail', (x, 21.4, 10), (2.38, .28, .16), m['pale'], owner, bevel=.03)
            for dx in (-.82, .82):
                box('Apron floodlight', (x+dx, 21.17, 9.87), (.62, .55, .22), m['glass'], owner, bevel=.04)
        for x in range(-16, 50, 4):
            box('Apron service lane dash', (x, 16.2, .006), (1.9, .11, .004), m['white'], owner, bevel=0)
        for i in range(76):
            distance = i * .42
            x, y, yaw = self.path[min(320, round(distance * 10))]
            line = box('Painted pushback guide', (MAIN + x, y, .012), (.48, .084, .004), m['paint'],
                       owner, bevel=0)
            line.rotation_euler.z = yaw

    def build_landing_gear(self):
        m, owner = self.m, self.plane
        self.nose_root = empty('Nose gear steering pivot', owner)
        self.nose_wheels = []
        for sign in (-1, 1):
            wheel_root = wheel('Nose tire', RADIUS, .214, owner, self.nose_root, m, 56)
            wheel_root.location.y = .25 * sign
            self.nose_wheels.append(wheel_root)
        cylinder('Nose gear axle', (0,-.258,0), (0,.258,0), .068, m['dim'], owner, self.nose_root, bevel=.008)
        cylinder('Nose oleo sliding piston', (0,0,.015), (0,0,1.54), .081, m['silver'], owner, self.nose_root,
                 sides=40, bevel=.008)
        cylinder('Nose gear housing', (NOSE,0,.96), (NOSE,0,2.45), .135, m['pale'], owner, self.body, bevel=.013)
        for y in (-.111, .111):
            tube('Nose steering torque link', [(0,y,.10), (-.22,y,.36), (0,y,.62)], .039, m['dim'], owner,
                 self.nose_root)
        self.main_root = empty('Grounded main landing gear', owner)
        self.main_wheels = []
        shadow_material = contact_shadow_material()
        for side in (-1, 1):
            y = 1.38 * side
            cylinder('Main shock strut', (0,y,.51), (0,y,2.49), .135, m['silver'], owner, self.main_root,
                     sides=32, bevel=.010)
            tube('Main gear side brace', [(0,y,.72),(1.05,y*.69,2.29)], .072, m['dim'], owner, self.main_root)
            for spread in (-.29, .29):
                center = y + spread
                wheel_root = wheel('Main landing gear tire', .514, .265, owner, self.main_root, m)
                wheel_root.location = (0,center,.514)
                self.main_wheels.append(wheel_root)
                shadow = surface('Main tire contact patch',
                                 [(-.32,center-.21,.019),(.32,center-.21,.019),
                                  (.32,center+.21,.019),(-.32,center+.21,.019)],
                                 [(0,1,2,3)],shadow_material,owner,self.main_root)
                uv = shadow.data.uv_layers.new().data
                for loop, point in zip(uv,((0,0),(1,0),(1,1),(0,1))):
                    loop.uv = point

    def build_tug(self):
        m, owner = self.m, self.tug
        root = self.tug_root = empty('Towbarless tug chassis', owner)
        box('Engine cover and chassis', (-2.07,0,.64), (2.39,2.79,.68), m['tug'], owner, root, .13)
        box('Front bumper', (-3.37,0,.46), (.26,2.87,.35), m['black'], owner, root, .069)
        box('Cab roof', (-2.37,0,1.78), (1.37,2.20,.16), m['tug'], owner, root, .085)
        box('Cab front glass', (-3.03,0,1.35), (.081,1.96,.74), m['glass'], owner, root, .035)
        box('Cab rear glass', (-1.73,0,1.35), (.087,1.96,.74), m['glass'], owner, root, .035)
        for side in (-1, 1):
            box('Cab side glass', (-2.38,side*.985,1.37), (1.14,.066,.65), m['glass'], owner, root, .045)
            for x in (-3.0,-1.76):
                box('Cab pillar', (x,side*1.052,1.37), (.095,.117,.80), m['tug'], owner, root, .028)
            box('Side step with tread', (-2.4,side*1.35,.28), (.79,.34,.085), m['dim'], owner, root,.023)
            box('Running lamp', (-3.285,.92*side,.73), (.104,.41,.142), m['lamp'], owner, root,.03)
        cylinder('Rotating amber beacon', (-2.72,-.80,1.84), (-2.72,-.80,2.015), .103, m['amber'], owner, root,
                 bevel=.020)
        for y in (-.30,-.18,-.06,.06,.18,.30):
            box('Bumper grille', (-3.294,y,.94), (.032,.047,.163), m['black'], owner, root,.007)
        for i in range(11):
            stripe = box('Amber bumper diagonal', (-3.508,-1.2+i*.237,.46), (.017,.11,.24),
                         m['paint'], owner, root,.003)
            stripe.rotation_euler.x = .38

        self.cut_parts, self.tug_wheels = [], []
        for side in (-1, 1):
            y = side * 1.15
            panel = box('Pickup side cheek', (-.20,y,.56), (1.86,.59,.64),
                        m['shell'] if side < 0 else m['tug'], owner, root,.105)
            cap = box('Pickup fender top', (-.23,y,.94), (1.78,.59,.135),
                      m['shell'] if side < 0 else m['tug'], owner, root,.05)
            if side < 0:
                self.cut_parts += [panel, cap]
            for x in (-2.51, .08):
                tire = wheel('Tractor drive tire', .436, .35, owner, root, m)
                tire.location = (x,side*1.258,.436)
                self.tug_wheels.append(tire)
                if side < 0 and x > 0:
                    self.cut_parts += tire.children

        self.cradle = empty('Lift cradle with carrier plate', owner, root)
        box('Supporting cradle platform', (-.432,0,.023), (.884,1.16,.044), m['lift'], owner, self.cradle,.009)
        ramp = ((-.02,-.58,.043),(-.02,.58,.043),(.25,.58,.003),(.25,-.58,.003),
                (-.02,-.58,.003),(-.02,.58,.003))
        surface('Thin tapered entry ramp', ramp, ((0,3,2,1),(0,4,3),(1,2,5),(0,1,5,4)), m['lift'], owner,
                self.cradle)
        for y in (-.49, .49):
            box('Reinforced plate rib', (-.50,y,.047), (.47,.065,.03), m['dim'], owner,self.cradle,.006)
        self.arms, self.piston_rods = [], []
        for side in (-1, 1):
            y = side * .62
            arm = empty('Hinged and sliding wheel capture arm', owner, self.cradle)
            box('Capture arm forged beam', (0,side*.39,.21), (.157,.73,.138), m['arm'], owner, arm,.032)
            box('Tire contact pad', (0,0,.21), (.17,.214,.195), m['black'], owner, arm,.027)
            cylinder('Arm pivot pin', (0,side*.59,.12), (0,side*.59,.32), .076, m['silver'], owner, arm, bevel=.009)
            self.arms.append((side, arm))
            cylinder('Longitudinal pickup arm guide',(-.79,side*.68,.195),(.89,side*.68,.195),.032,m['dim'],
                     owner,self.cradle,sides=24,bevel=.006)
            cylinder('Lift cylinder body', (-.63,y,.07), (-.63,y,.344), .097, m['dim'], owner, root, bevel=.011)
            rod = cylinder('Lift cylinder chrome rod', (-.63,y,.166), (-.63,y,.442), .056, m['silver'], owner,
                           root, bevel=.005)
            self.piston_rods.append(rod)
            box('Cradle lift lug', (-.63,y,.433), (.24,.17,.114), m['lift'], owner, self.cradle,.024)

    def camera_for(self, t, nose, tug_yaw, alternative=False):
        a, b, c, d, f, g, h = self.bounds[1:]
        close_eye, close_target = (-8.36,-4.56,1.49), (-10.54,.035,.74)
        if alternative:
            self.view((nose.x+1.51,nose.y-4.08,1.41), (nose.x-.31,nose.y,.64), 47)
        elif t < c:
            u = step(t, a - 4.5, b - 2.0)
            wide_eye = mix((-23.7,-17.4,15.9), (-22.5,-17.1,14.3), step(t,0,a-2))
            eye = mix(wide_eye, (-12.0,-5.64,2.28), u)
            target = mix((-.95,-.75,3.41),(-10.44,0,.87),u)
            detail = step(t,b,b+5.5)
            self.view(mix(eye,close_eye,detail),mix(target,close_target,detail),mix(23.2,46,u))
        elif t < d:
            u = step(t,c,c+6.15)
            wide = (nose.x-12.20,nose.y+16.85,5.25)
            waypoint = (nose.x-22.5,nose.y-6.9,4.12)
            eye = mix(mix(close_eye,waypoint,u),mix(waypoint,wide,u),u)
            target = mix(close_target,(nose.x+9.8,nose.y+.2,3.08),u)
            self.view(eye,target,mix(46,23.3,u))
        elif t < f:
            self.view((12.6,-29,44.7),(16.3,2.75,1.9),28.5)
        elif t < g:
            self.view((35.0,-25,12.4),(26.25,6.7,3.65),27)
        elif t < h:
            offset = turn_xy(1.85,-4.64,tug_yaw)
            self.view((nose.x+offset[0],nose.y+offset[1],1.46),(nose.x-.28,nose.y,.70),47)
        else:
            v = step(t,h,self.plan['duration']-1)
            self.view((37.8+1.55*v,-22.6,10.75+1.05*v),(27.9,7.5,3.8),28)

    def project(self, point):
        projected = world_to_camera_view(self.scene, self.camera, Vector(tuple(point)))
        return [round(projected.x*SIZE[0],2), round((1-projected.y)*SIZE[1],2), round(projected.z,3)]

    def apply(self, frame, alternative=False):
        real_time = frame / FPS
        e = self.e
        t = e['lift'] + (real_time - .8) * 1.35 if alternative else real_time
        a, b, c, d, f, g, h = self.bounds[1:]
        retract = 2.28 * step(t, e['bridge']-.43, e['bridge']+4.9)
        self.span.scale.y = 1 - retract / self.span_length
        for part in (self.cab,self.shell_root):
            part.location.y = -retract

        clamp_in = step(t,e['arms']-.20,e['cradle']+.20)
        draw = step(t,e['cradle']-.18,e['lift']-.55)
        rise = step(t,e['lift']-.33,e['gap']+.40)
        lower = step(t,e['lower']-.15,e['touch']+.25)
        release = step(t,e['unclamp']-.12,e['unclamp']+1.08)
        raise_amount = RISE * rise * (1-lower)
        setdown_shift = DRAW * step(t,e['lower']+1.22,e['touch']+.25)
        relative_tire = PICKUP + DRAW*(1-draw) + setdown_shift
        if lower:
            # Retract the lowered ramp under the retained tires as they reach the apron.
            plate_support = .044*clamp((.25-relative_tire)/.27)
        else:
            plate_support = .044*draw
        height = raise_amount + plate_support

        start = e['roll']-.85
        curve = d+.35
        brake = e['slow']-.22
        stop = e['at_rest']+.27
        cruise = 19.2 / (brake-curve)
        lead = max(.10, 2*(curve-start-6.0/cruise))
        elapsed = min(curve-start,max(0,t-start))
        straight = cruise*(elapsed*elapsed/(2*lead) if elapsed < lead else elapsed-lead/2)
        mid = cruise*min(brake-curve,max(0,t-curve))
        u = clamp((t-brake) / (stop-brake))
        travel = straight+mid+cruise*(stop-brake)*(u-.5*u*u)
        pivot = travel * 10
        ix = min(319,int(pivot))
        px, py, yaw = mix(self.path[ix], self.path[ix+1], pivot-ix)
        px += MAIN - DRAW*draw
        steer = math.atan((NOSE-MAIN)*steering(travel))
        pitch = math.asin(height / (MAIN-NOSE))
        pose = Matrix.Rotation(yaw,4,'Z') @ Matrix.Rotation(pitch,4,'Y')
        pivot_world = Vector((px,py,.514))
        self.body.matrix_world = Matrix.Translation(pivot_world) @ pose @ Matrix.Translation((-MAIN,0,-.514))
        self.main_root.location = (px,py,0)
        self.main_root.rotation_euler.z = yaw
        for wheel_root in self.main_wheels:
            wheel_root.rotation_euler.y = (travel - DRAW*draw - wheel_root.location.y*yaw) / .514
        nose = pivot_world + pose @ Vector((NOSE-MAIN,0,RADIUS-.514))
        self.nose_root.location = nose
        self.nose_root.rotation_euler.z = yaw + steer
        for wheel_root in self.nose_wheels:
            wheel_root.rotation_euler.y = -DRAW*draw/RADIUS

        closest = NOSE - (PICKUP+DRAW)
        depart = 7.2*step(t,e['depart']-.20,h+7.1)
        if t < e['enter']+1.7:
            approach = step(t,e['reverse']-1.7,e['enter']+1.7)
            arrival = step(t,e['bridge']+1.45,e['reverse']-1.65)
            tug_x = mix(-22.7,-16.2,arrival)
            tug_x = mix(tug_x,closest,approach)
            tug_y = mix(-9.20,-.75,arrival)*(1-approach)
            tug_yaw = mix(-2.31,0.0,step(t,e['bridge']+3.0,e['reverse']+.40))
            tug_distance = 14.1*arrival - 6.0*approach
        else:
            tug_yaw = yaw + steer
            dx,dy = turn_xy(relative_tire+depart,0,tug_yaw)
            tug_x,tug_y = nose.x-dx,nose.y-dy
            tug_distance = 8.1-travel+setdown_shift+depart
        self.tug_root.location = (tug_x,tug_y,0)
        self.tug_root.rotation_euler.z = tug_yaw
        for tire in self.tug_wheels:
            tire.rotation_euler.y = -tug_distance/.436

        self.cradle.location.z = raise_amount
        for side, arm in self.arms:
            arm.location = (.76-DRAW*draw+setdown_shift,side*mix(.76,.25,clamp_in*(1-release)),0)
        for rod in self.piston_rods:
            rod.location.z = .304 + raise_amount
        fade_amount = 1-step(t,b-.32,b+.74)+step(t,c,c+1.35)
        if g <= t < h:
            fade_amount = step(t,h-2.35,h-.55)
        if alternative:
            fade_amount = 0
        if self.last_fade != fade_amount:
            fade(self.m['shell'],clamp(fade_amount))
            for obj in self.cut_parts:
                obj.hide_render = fade_amount < .035 if self.m['shell'] in obj.data.materials[:] else fade_amount < .52
            self.last_fade = fade_amount

        self.camera_for(t,nose,tug_yaw,alternative)
        bpy.context.view_layer.update()
        tug_at = self.tug_root.matrix_world
        highlighted_side = 1 if c <= t < d else -1
        projected = {name: self.project(location) for name,location in {
            'nose': nose, 'gap': (nose.x,nose.y,nose.z-RADIUS), 'ground': (nose.x,nose.y,.015),
            'near_nose': self.nose_root.matrix_world @ Vector((0,-.25,0)),
            'tail': self.body.matrix_world @ Vector((14.35,0,4.45)),
            'main': self.main_root.matrix_world @ Vector((0,-1.38,.514)),
            'drive': tug_at @ Vector((-2.51,1.24*highlighted_side,.39)),
            'frame': tug_at @ Vector((-1.45,.70*highlighted_side,.52)),
            'cradle': tug_at @ Vector((-.38,.49*highlighted_side,.047+raise_amount)),
        }.items()}
        return {'points':projected, 'height':round(height,4), 'travel':round(travel,4),
                'braking':round((1-u) * step(t,brake-.05,brake+.50),3), 'yaw':round(yaw,5)}
