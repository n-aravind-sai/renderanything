"""Parked aircraft, contact-wheel auto-leveler, and a fixed doorway comparison."""

import math

import bpy
from mathutils import Vector

from checkout_scanner_scene import lettering
from mechanism_batch import phase
from world import Mesh, Stage, area, box, cylinder, empty, group, material, mix, ring, surface, tube


DOOR_LEFT, DOOR_RIGHT = -6.22, -5.18
DOOR_X = (DOOR_LEFT + DOOR_RIGHT) / 2
BODY_Z, BODY_RADIUS = 3.47, 1.82
FLOOR = 2.81
DOOR_LOW, DOOR_HIGH = math.asin((FLOOR - BODY_Z) / BODY_RADIUS), .735
ARRIVAL_Y = -BODY_RADIUS * math.cos(DOOR_LOW)
SENSOR_X, SENSOR_Z, WHEEL = -6.46, 3.255, .094
RISE = .154
TERMINAL_Y = -18.2


def palette():
    specs = {
        'apron': ('87817c', .06, .78, ('706b66', '97928a', 5, .19)),
        'paint': ('dbae36', .07, .61), 'white': ('e8ebed', .16, .33),
        'pale': ('b8c8d2', .58, .29), 'navy': ('164772', .28, .36),
        'teal': ('27737c', .25, .38), 'glass': ('2b5871', .47, .21),
        'rim': ('d9e0e1', .62, .30), 'silver': ('aebfc8', .82, .21),
        'dim': ('3f5261', .44, .44), 'rubber': ('1d2630', 0, .71),
        'black': ('142029', .06, .73), 'luggage_blue': ('226380', .10, .50),
        'luggage_red': ('b34834', .09, .49), 'luggage_taupe': ('967756', .08, .56),
        'belt': ('282b30', .05, .75), 'cargo': ('626a68', .33, .50),
        'yellow': ('e6a638', .25, .39), 'floor': ('677986', .2, .59),
    }
    m = {name: material(name, *params) for name, params in specs.items()}
    m['light'] = material('Bridge ceiling strips', 'fff0d7', emission=1.5)
    return m


def atmosphere(stage):
    world = stage.scene.world
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    coords = nodes.new('ShaderNodeTexCoord')
    axis = nodes.new('ShaderNodeSeparateXYZ')
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .05
    ramp.color_ramp.elements[0].color = (.61, .70, .81, 1)
    ramp.color_ramp.elements[1].position = .57
    ramp.color_ramp.elements[1].color = (.10, .27, .55, 1)
    absolute = nodes.new('ShaderNodeMath')
    absolute.operation = 'ABSOLUTE'
    links.new(coords.outputs['Normal'], axis.inputs[0])
    links.new(axis.outputs['Z'], absolute.inputs[0])
    links.new(absolute.outputs[0], ramp.inputs[0])
    links.new(ramp.outputs[0], nodes['Background'].inputs[0])
    nodes['Background'].inputs[1].default_value = .64
    data = bpy.data.lights.new('Low afternoon sun', 'SUN')
    data.energy, data.angle, data.color = 2.64, math.radians(2.5), (1, .80, .58)
    sun = bpy.data.objects.new('Low afternoon sun', data)
    stage.lighting.objects.link(sun)
    sun.rotation_euler = Vector((.31, .84, -.45)).to_track_quat('-Z', 'Y').to_euler()
    area('Large cool sky fill', (-3.3, 3.5, 11.0), (-5, -1.34, 2.2), 560, 9,
         (.71, .86, 1), stage.lighting)
    area('Soft warm reflection from concrete', (-9.7, -8.4, 5.0), (-6.1, -1.82, 3.2), 330, 5.5,
         (1, .92, .82), stage.lighting)


def apron(owner, m):
    box('Cast concrete airport apron', (0, 0, -.07), (170, 150, .14), m['apron'], owner)
    mesh = Mesh()
    for axis in range(-25, 35, 5):
        mesh.box((axis, 0, .001), (.010, 32, .002), m['dim'])
        mesh.box((0, axis, .001), (32, .010, .002), m['dim'])
    mesh.box((0, 0, .007), (19.5, .057, .004), m['paint'])
    for y in (-7.9, -8.15):
        mesh.box((-2.2, y, .003), (14.1, .044, .003), m['paint'])
    for x in (-9.4, -8.8, -8.2):
        mesh.box((x, 0, .008), (.036, .84, .003), m['paint'])
    for x in range(-34, 35, 2):
        mesh.box((x, -20.1, 2.79), (.036, .068, 2.70), m['rim'])
        mesh.box((x, -20.2, 2.96), (.943, .064, 2.04), m['glass'])
    mesh.object('Apron markings and terminal panels', owner)
    box('Long terminal building', (0, -21.25, 3.1), (76, 2.0, 6.24), m['dim'], owner)
    box('Terminal overhang', (0, -20.55, 5.54), (76, 2.36, .30), m['white'], owner)
    box('Distant concourse beyond aircraft', (3.0, 24.0, 2.25), (34.0, 3.33, 4.5), m['pale'], owner)
    box('Distant concourse window band', (3.0, 22.30, 2.35), (33.8, .08, 1.84), m['glass'], owner)


# Fuselage stations are continuous through the passenger and forward cargo doors.
STATIONS = ((-12.78, .05, 3.12), (-12.54, .49, 3.19), (-12.13, .85, 3.29),
            (-11.61, 1.21, 3.42), (-10.93, 1.49, 3.49), (-10.1, 1.67, 3.48),
            (-9.25, 1.78, BODY_Z), (-8.37, BODY_RADIUS, BODY_Z), (-7.4, BODY_RADIUS, BODY_Z),
            (DOOR_LEFT, BODY_RADIUS, BODY_Z), (DOOR_RIGHT, BODY_RADIUS, BODY_Z),
            (-3.65, BODY_RADIUS, BODY_Z), (-3.49, BODY_RADIUS, BODY_Z), (-2.32, BODY_RADIUS, BODY_Z),
            (-2.07, BODY_RADIUS, BODY_Z), (2.8, BODY_RADIUS, BODY_Z), (7.15, 1.81, 3.51),
            (9.93, 1.56, 3.74), (11.67, 1.18, 4.03), (13.32, .70, 4.31),
            (14.72, .28, 4.44), (15.3, .045, 4.46))


def radius_at(x):
    for a, b in zip(STATIONS, STATIONS[1:]):
        if a[0] <= x <= b[0]:
            t = (x - a[0]) / (b[0] - a[0])
            return mix(a[1], b[1], t), mix(a[2], b[2], t)
    raise ValueError(x)


def skin_at(x, theta, offset=0):
    radius, z = radius_at(x)
    return (x, -(radius + offset) * math.cos(theta), z + (radius + offset) * math.sin(theta))


def painted_patch(name, points, m, owner, craft):
    return surface(name, [skin_at(x, a, .018) for x, a in points],
                   [tuple(range(len(points)))], m, owner, craft)


def windshield(name, points, mat, owner, craft):
    side = 8
    vertices = [skin_at(*mix(mix(points[0], points[1], i / side),
                              mix(points[3], points[2], i / side), j / side), .021)
                for j in range(side + 1) for i in range(side + 1)]
    width = side + 1
    faces = [(j*width+i, j*width+i+1, (j+1)*width+i+1, (j+1)*width+i)
             for j in range(side) for i in range(side)]
    obj = surface(name, vertices, faces, mat, owner, craft)
    for poly in obj.data.polygons:
        poly.use_smooth = True


def skin_mesh(owner, craft, m):
    lo_cargo, hi_cargo = -.94, -.53
    angles = sorted({*(-math.pi + math.tau * i / 100 for i in range(101)), DOOR_LOW, DOOR_HIGH,
                     lo_cargo, hi_cargo, -.47, -.405})
    vertices = [skin_at(x, a) for x, _, _ in STATIONS for a in angles]
    cross = len(angles)
    faces = []
    colors = []
    for index, (left, right) in enumerate(zip(STATIONS, STATIONS[1:])):
        x = (left[0] + right[0]) / 2
        for j, (a, b) in enumerate(zip(angles, angles[1:])):
            angle = (a + b) / 2
            if DOOR_LEFT < x < DOOR_RIGHT and DOOR_LOW < angle < DOOR_HIGH:
                continue
            if -3.49 < x < -2.32 and lo_cargo < angle < hi_cargo:
                continue
            faces.append((index * cross + j, (index + 1) * cross + j,
                          (index + 1) * cross + j + 1, index * cross + j + 1))
            colors.append('navy' if angle < -.47 or angle > math.pi - .47 else
                          'teal' if -.47 < angle < -.405 else 'white')
    hull = surface('Rounded narrow-body fuselage', vertices, faces, m['white'], owner, craft)
    for name in ('navy', 'teal'):
        hull.data.materials.append(m[name])
    for poly, name in zip(hull.data.polygons, colors, strict=True):
        poly.use_smooth = True
        poly.material_index = ('white', 'navy', 'teal').index(name)
    for i in range(31):
        x = -8.08 + i * .58
        if DOOR_LEFT - .22 < x < DOOR_RIGHT + .22:
            continue
        coords = [(x+.13*math.cos(k*math.tau/18), .295+.106*math.sin(k*math.tau/18)) for k in range(18)]
        painted_patch('Passenger window', coords, m['black'], owner, craft)
    for lo, hi in ((-12.01, -11.44), (-11.36, -10.85), (-10.78,-10.30)):
        windshield('Flight deck windshield', ((lo, .25), (hi, .32), (hi - .04, .71), (lo + .09, .59)),
                   m['glass'], owner, craft)
        windshield('Far flight deck windshield', ((lo, math.pi - .25), (hi, math.pi - .32),
                   (hi - .04, math.pi - .71), (lo + .09, math.pi - .59)), m['glass'], owner, craft)
    for x in (DOOR_LEFT, DOOR_RIGHT):
        tube('Polished doorway jamb', [skin_at(x, mix(DOOR_LOW, DOOR_HIGH, k / 17), .016) for k in range(18)],
             .023, m['rim'], owner, craft)
    for a in (DOOR_LOW, DOOR_HIGH):
        tube('Passenger doorway sill' if a < 0 else 'Passenger doorway header',
             [skin_at(DOOR_LEFT, a, .016), skin_at(DOOR_RIGHT, a, .016)], .018, m['rim'], owner, craft)
    box('Passenger floor at threshold', (DOOR_X, -1.22, FLOOR - .038), (1.03, 1.05, .076),
        m['floor'], owner, craft, .010)
    box('Passenger cabin interior', (DOOR_X, -.672, 3.71), (1.17, .08, 1.92),
        m['black'], owner, craft, .014)
    box('Forward cargo bay interior', (-2.901, -1.05, 2.25), (1.19, .07, .84), m['black'], owner, craft)
    box('Forward cargo sill', (-2.902, -1.17, 2.013), (1.19, .55, .091), m['pale'], owner, craft)
    for x in (-3.49, -2.32):
        tube('Cargo opening trim', [skin_at(x, mix(lo_cargo, hi_cargo, k / 8), .013) for k in range(9)],
             .014, m['rim'], owner, craft)
    lettering('Original aircraft registration', 'N702ML', (7.0, -1.81, 3.42), .20, m['navy'], owner, craft)


def aerofoil(name, sections, reflect, m, owner, craft):
    coords = []
    for x0, x1, y, z, t in sections:
        coords.extend(((x0,y*reflect,z), (x0+.36*(x1-x0),y*reflect,z+t), (x1,y*reflect,z),
                       (x0+.42*(x1-x0),y*reflect,z-.42*t)))
    quads = []
    for index in range(len(sections)-1):
        quads.extend((4*index+j, 4*(index+1)+j, 4*(index+1)+(j+1)%4, 4*index+(j+1)%4) for j in range(4))
    quads.append(tuple(range(len(coords)-4,len(coords))))
    surface(name, coords, quads, m, owner, craft)


def aircraft(owner, m):
    craft = empty('Parked aircraft airframe', owner)
    skin_mesh(owner, craft, m)
    for direction in (-1, 1):
        aerofoil('Swept wing', ((-2.18,4.8,1.25,2.64,.33),(-.37,5.23,5.85,2.80,.20),
                              (3.85,6.32,13.5,3.16,.078),(4.54,6.12,15.42,3.42,.055)),
                 direction, m['pale'], owner, craft)
        y = direction * 4.19
        cylinder('Engine nacelle', (-2.52,y,2.00), (.28,y,2.00), .777, m['white'], owner, craft, sides=52, bevel=.095)
        lip = ring('Engine inlet lip', .652, .755, -.131, .004, m['silver'], owner, craft, segments=58)
        lip.location = (-2.51,y,2.00)
        lip.rotation_euler.y = math.pi / 2
        cylinder('Recessed fan cavity', (-2.602,y,2.00), (-2.592,y,2.00), .651, m['black'], owner, craft, sides=48)
        wheel = Mesh()
        for i in range(14):
            a = i*math.tau/14
            wheel.face([(-2.607, y + r*math.cos(a + k), 2 + r*math.sin(a + k))
                        for r,k in ((.13,0),(.61,.18),(.60,.26),(.14,.10))], m['dim'])
        wheel.object('Stationary fan blades', owner, craft)
        cylinder('Fan spinner', (-2.655,y,2.00), (-2.599,y,2.00), .125, m['silver'], owner, craft,
                 sides=32, bevel=.014)
        aerofoil('Horizontal tailplane', ((10.71,14.77, .3,4.48,.17),(12.8,15.02, 4.20,4.98,.05)),
                 direction, m['pale'], owner, craft)
    fin = [(9.4,0,4.69),(13.95,0,4.68),(13.65,0,8.23),(12.48,0,8.1)]
    tail = surface('Blue vertical tail fin', fin, [(0,1,2,3)], m['navy'], owner, craft)
    tail.modifiers.new('Tail fin thickness','SOLIDIFY').thickness = .19
    return craft


def undercarriage(owner, m, craft):
    gear = ((-9.82, 0, .366, .25), (.62, -1.38, .514, .35), (.62, 1.38, .514, .35))
    for x, y, r, spread in gear:
        for sign in (-1, 1):
            yc = y + spread * sign
            cylinder('Aircraft tire on apron', (x,yc-.101,r), (x,yc+.101,r), r, m['rubber'], owner,
                     sides=52, bevel=.057)
            for side in (-1, 1):
                cy = yc + side * .102
                cylinder('Machined wheel hub', (x,cy-.011,r), (x,cy+.011,r), .505*r,
                         m['silver'], owner, sides=34, bevel=.005)
        cylinder('Grounded wheel axle', (x,y-spread,r), (x,y+spread,r), .066, m['dim'], owner, bevel=.010)
        cylinder('Exposed polished shock strut', (x,y,r+.035), (x,y,1.70), .081, m['silver'], owner,
                 sides=32, bevel=.009)
        cylinder('Upper shock strut barrel', (x,y,1.00 if r>.4 else .82), (x,y,2.35), .13,
                 m['pale'], owner, craft, sides=32, bevel=.011)
        for dz in (-.024, .057):
            t = (1.0 if r>.4 else .82) + dz
            cylinder('Strut wiper ring', (x,y,t-.023), (x,y,t+.023), .139, m['dim'], owner, craft,
                     sides=28, bevel=.003)
        for sign in (-1,1):
            box('Wheel chock', (x + sign * .93*r, y-spread, .056), (.21,.34,.112), m['yellow'], owner, bevel=.022)


class JetBridge(Stage):
    def __init__(self, plan):
        super().__init__(plan, (.26,.39,.57))
        self.scene.view_settings.exposure = .08
        self.e = plan['events']
        m = palette()
        self.set = group('Airport apron in afternoon daylight')
        self.plane = group('Parked aircraft and gear')
        self.bridge = group('Auto-leveling passenger bridge')
        self.shell = group('Cab inspection cutaway')
        self.near_cab = group('Near cab wall for sill visibility')
        atmosphere(self)
        apron(self.set, m)
        self.body = aircraft(self.plane, m)
        undercarriage(self.plane, m, self.body)
        self.build_bridge(m)
        self.build_loader(m)

    def build_bridge(self, m):
        owner = self.bridge
        self.span = empty('Telescoping span anchored to terminal', owner)
        self.span.location = (DOOR_X, TERMINAL_Y, FLOOR)
        span_length = -3.07 - TERMINAL_Y
        self.span_length = span_length
        for z in (0,2.30):
            box('Bridge deck' if not z else 'Bridge roof', (0,span_length/2,z), (2.52,span_length,.16),
                m['floor'] if not z else m['pale'], owner, self.span, .035)
        for side in (-1,1):
            x = 1.25*side
            for z in (.23,2.09):
                box('Bridge horizontal frame', (x,span_length/2,z), (.085,span_length,.11),
                    m['rim'], owner, self.span, .012)
            for j in range(8):
                y = span_length/8 * (j+.5)
                box('Reflective bridge window', (x, y, 1.16), (.047,span_length/8-.041,1.81),
                    m['glass'], owner, self.span, .005)
                tube('Truss diagonal', [(x+side*.037,y-.92,.23 if j%2 else 2.09),
                                       (x+side*.037,y+.92,2.09 if j%2 else .23)], .045,
                     m['rim'], owner, self.span)
                box('Bridge window upright', (x,y-.90,1.14), (.106,.069,2.0), m['rim'], owner, self.span)
                box('Overhead interior strip', (.36*side,y,2.204), (.11,1.24,.031), m['light'], owner, self.span)
        self.cab = empty('Bridge cab and moving threshold', owner)
        self.cab.location = (DOOR_X, 0, 0)
        box('Cab floor', (0,-2.57,FLOOR-.064), (2.29,1.69,.128), m['floor'], owner, self.cab, .025)
        box('Cab edge plate', (0, ARRIVAL_Y-.065,FLOOR-.019), (1.22,.122,.038), m['yellow'], owner, self.cab, .007)
        self.shell_root = empty('Cab wall and roof or cutaway', self.shell)
        self.shell_root.location = (DOOR_X, 0, 0)
        box('Canopy and cab roof', (0,-2.56,FLOOR+2.307), (2.42,1.82,.174), m['pale'],
            self.shell, self.shell_root, .07)
        for y in (-3.22,-2.94,-2.65,-2.30,-2.01,-1.88):
            for x in (-1.08,1.08):
                box('Folded docking canopy side', (x,y,FLOOR+1.16), (.14,.076,2.24), m['black'],
                    self.near_cab if x < 0 else self.shell, self.shell_root, .029)
        for side in (-1,1):
            owner_for_side = self.near_cab if side < 0 else owner
            parent = self.shell_root if side < 0 else self.cab
            box('Painted cab side', (side*1.083,-2.68,FLOOR+1.12), (.085,1.37,2.14), m['rim'],
                owner_for_side,parent,.022)
            box('Tinted cab window', (side*1.135,-2.83,FLOOR+1.38), (.024,.84,.91), m['glass'],
                owner_for_side,parent,.019)
        self.wheel = empty('Rubber contact wheel', owner)
        cylinder('Contact roller rubber tread', (-.039,0,0), (.039,0,0), WHEEL, m['rubber'],
                 owner,self.wheel,sides=42,bevel=.010)
        cylinder('Roller hub seen from apron', (-.046,0,0), (-.039,0,0), .056, m['silver'],
                 owner,self.wheel,sides=30,bevel=.003)
        box('Paint mark to make wheel rotation visible', (-.049,0,.047), (.003,.014,.046), m['yellow'],
            owner,self.wheel,.002)
        self.arm = tube('Auto-leveler contact arm', [(0,0,0),(0,0,1)], .038, m['silver'], owner)
        self.sensor_housing = box('Contact arm sensor housing', (SENSOR_X,-2.18,SENSOR_Z-.16),
                                  (.133,.250,.141), m['dim'], owner, bevel=.019)
        self.rods = empty('Moving hydraulic chrome rods', owner)
        for x in (DOOR_X-.93, DOOR_X+.93):
            y = -5.1
            cylinder('Hydraulic lifting column', (x,y,.44),(x,y,2.211),.14,m['white'],owner,
                     sides=36,bevel=.011)
            cylinder('Upper column bearing sleeve', (x,y,2.11),(x,y,2.23),.157,m['dim'],owner,
                     sides=36,bevel=.008)
            cylinder('Telescoping rod polished section', (x,y,1.70),(x,y,2.683),.090,m['silver'],
                     owner,self.rods,sides=36,bevel=.004)
            box('Lift rod attachment', (x,y,2.665), (.279,.264,.125), m['rim'], owner,self.rods,.012)
            for wheel_x in (x-.15,x+.15):
                cylinder('Bridge bogie solid rubber wheel', (wheel_x-.071,y,.263),(wheel_x+.071,y,.263),
                         .263,m['rubber'],owner,sides=38,bevel=.034)
                cylinder('Bridge bogie hub', (wheel_x-.080,y,.263),(wheel_x+.08,y,.263),
                         .106,m['rim'],owner,sides=28,bevel=.006)
        box('Fixed bogie axle carrier', (DOOR_X,-5.1,.431), (2.42,.39,.289),m['dim'],owner,bevel=.024)

    def build_loader(self, m):
        owner = self.set
        self.loader_x = -2.90
        self.top = Vector((self.loader_x,-1.409,2.035))
        self.bottom = Vector((self.loader_x,-5.22,.718))
        axis = self.top - self.bottom
        center = self.top.lerp(self.bottom,.5)
        slope = math.atan2(axis.z,axis.y)
        for dx in (-.373,0,.373):
            frame = box('Baggage loader belt' if dx == 0 else 'Baggage belt aluminum edge',
                        tuple(center + Vector((dx,0,-.044))),
                        (.73 if dx == 0 else .061,axis.length,.091), m['belt'] if dx == 0 else m['pale'],owner,bevel=.014)
            frame.rotation_euler.x = slope
        box('Baggage loader chassis', (self.loader_x,-4.37,.39), (1.02,2.41,.442), m['yellow'],owner,bevel=.048)
        for y in (-5.08,-3.53):
            for s in (-1,1):
                x = self.loader_x + .49*s
                cylinder('Baggage loader tire', (x-.104,y,.272),(x+.104,y,.272),.272,
                         m['rubber'],owner,sides=30,bevel=.028)
        self.bags = []
        for i,key in enumerate(('luggage_red','luggage_blue','luggage_taupe','luggage_blue')):
            bag = empty('Checked bag traveling down loader', owner)
            bag.rotation_euler.x = slope
            box('Molded luggage shell', (0,0,.13), (.43,.54,.244),m[key],owner,bag,.042)
            for x in (-.139,.139):
                box('Luggage seam grip', (x,0,.243), (.011,.44,.020),m['black'],owner,bag,.005)
            tube('Carry handle', [(-.085,.019,.264),(-.06,.019,.292),(.061,.019,.292),(.085,.019,.264)],
                 .011,m['black'],owner,bag)
            self.bags.append(bag)

    def motion(self, frame, shot):
        start = self.plan['beats'][shot]['frame']
        end = self.plan['beats'][shot]['stop']
        if shot == 0:
            return (RISE * phase(frame,start+13,end-2), RISE * .24 * phase(frame,start+66,end-2))
        if shot == 1:
            rise = RISE * phase(frame,self.e['struts']-12,self.e['struts']+39)
            return rise, .0
        if shot == 2:
            rise = RISE * phase(frame,self.e['rolls']-32,self.e['rolls']+26)
            follow = RISE * phase(frame,self.e['lift']-13,end-9)
            return rise, follow
        rise = RISE * phase(frame,self.e['first']-9,self.e['first']+39)
        follow = RISE * phase(frame,self.e['follow']-7,self.e['line_up']+6)
        return rise, follow

    def camera_pose(self, frame, shot):
        if shot == 0:
            self.view((-15.6,-14.8,2.12),(-7.49,-1.50,2.92),22)
        elif shot == 1:
            slide = phase(frame,self.plan['beats'][1]['frame'],self.e['struts']+28)
            self.view(mix((4.06,-5.32,1.65),(2.95,-3.83,1.48),slide),(.57,-1.37,1.13),49,
                      mix(3.99,2.67,slide))
        elif shot == 2:
            track = phase(frame,self.e['rolls']+26,self.e['lift']+11)
            self.view(mix((-9.06,-4.91,3.94),(-10.10,-8.53,3.51),track),
                      mix((SENSOR_X,-1.96,3.16),(-6.43,-4.64,1.94),track),53,mix(1.88,4.28,track))
        else:
            self.view((-9.18,-3.88,3.040),(-5.84,-1.86,3.040),54,1.99)

    def apply(self, frame):
        shot, _ = self.shot(frame)
        rise, follow = self.motion(frame, shot)
        self.camera_pose(frame, shot)
        self.body.location.z = rise
        self.cab.location.z = follow
        self.shell_root.location.z = follow
        self.shell.hide_render = shot >= 2
        self.near_cab.hide_render = shot != 1
        self.span.rotation_euler.x = math.atan2(follow,self.span_length)
        self.rods.location.z = follow
        z = SENSOR_Z + follow
        surface_y = -math.sqrt(BODY_RADIUS**2 - (z - BODY_Z - rise)**2)
        self.wheel.location = (SENSOR_X, surface_y - WHEEL, z)
        self.wheel.rotation_euler.x = (rise-follow)/WHEEL
        self.sensor_housing.location.z = SENSOR_Z - .16 + follow
        arm_points = self.arm.data.splines[0].points
        arm_points[0].co = (SENSOR_X,-2.115,SENSOR_Z-.143+follow,1)
        arm_points[1].co = (SENSOR_X,self.wheel.location.y,z,1)
        for index, bag in enumerate(self.bags):
            position = (frame * .0093 + index * .265 + .15) % 1.11
            bag.location = self.top.lerp(self.bottom,position)
            if position > 1.0:
                bag.location.z -= 12
        bpy.context.view_layer.update()
        return {
            'shot': shot, 'rise': round(rise, 7), 'follow': round(follow, 7),
            'gap': round(rise - follow, 7), 'wheel_turn': round(self.wheel.rotation_euler.x, 7),
            'wheel_contact_error': round(abs(self.wheel.location.y + WHEEL - surface_y),7),
            'camera': [round(v,6) for v in (*self.camera.location, *self.camera.rotation_euler,
                                            self.camera.data.ortho_scale)],
            'points': {name: self.project(pos) for name,pos in (
                ('plane_floor',(DOOR_LEFT + .047,ARRIVAL_Y-.011,FLOOR+rise)),
                ('bridge_floor',(DOOR_LEFT + .047,ARRIVAL_Y-.098,FLOOR+follow)),
                ('wheel',self.wheel.location),('strut',(.62,-1.38,.99+rise)),
                ('lift',(DOOR_X-.93,-5.1,2.33+follow)))},
        }
