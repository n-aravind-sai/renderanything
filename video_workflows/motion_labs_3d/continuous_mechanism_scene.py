"""Three independent Blender sets with sustained, fixed mechanism views."""

import math

import bpy
from mathutils import Quaternion, Vector

from checkout_scanner_scene import lettering
from continuous_mechanisms import BRAKE, PHONE, SPACE
from mechanism_batch import phase
from world import Stage, area, box, cylinder, empty, group, material, mix, ring, surface, tube


def palette():
    surfaces = {
        'steel': ('b6c2c7', .75, .26), 'white': ('e8edf1', .27, .32),
        'dark': ('233342', .48, .37), 'rubber': ('20232a', .05, .68),
        'gold': ('d4933a', .59, .30), 'blue': ('327caf', .44, .29),
        'orange': ('c35425', .32, .34), 'red': ('c14d39', .50, .26),
        'green': ('24724b', .10, .43), 'floor': ('565c60', .05, .66),
        'wall': ('8ea7bb', .03, .75), 'glass': ('395e78', .48, .18),
    }
    return {name: material(name, *props) for name, props in surfaces.items()}


def line(obj, coords):
    for point, xyz in zip(obj.data.splines[0].points, coords, strict=True):
        point.co = (*xyz, 1)


def radial(radius, angle, z):
    return (radius * math.cos(angle), radius * math.sin(angle), z)


def sector(name, inner, outer, low, high, start, stop, mat, owner, parent=None):
    count = 48
    points = [radial(r, mix(start, stop, i / count), z) for i in range(count + 1)
              for r,z in ((inner,low),(outer,low),(outer,high),(inner,high))]
    faces = [(i*4+j,(i+1)*4+j,(i+1)*4+(j+1)%4,i*4+(j+1)%4)
             for i in range(count) for j in range(4)]
    faces.extend(((3,2,1,0), tuple(range(count*4,count*4+4))))
    obj = surface(name, points, faces, mat, owner, parent)
    for i, face in enumerate(obj.data.polygons[:-2]):
        face.use_smooth = i % 4 in (1, 3)
    return obj


def tripod(stage, target, scale=1):
    x,y,z = target
    area('Large warm key', (x-3*scale,y-4*scale,z+6*scale), target, 570*scale**2, 5*scale, (1,.87,.71), stage.lighting)
    area('Cool fill', (x+4*scale,y-1*scale,z+1*scale), target, 390*scale**2, 4*scale, (.70,.86,1), stage.lighting)
    area('Overhead reflection', (x+scale,y+4*scale,z+5*scale), target, 770*scale**2, 4*scale, (.81,.91,1), stage.lighting)


class CargoCapture(Stage):
    def __init__(self, plan):
        super().__init__(plan, (.025,.034,.054))
        self.set = group('Cygnus rendezvous and Canadarm2')
        self.events = plan['events']
        m = self.m = palette()
        solar = material('Blue photovoltaic cells', '29579e', .52, .25)
        tripod(self, (0,0,.4), 1.3)
        sun = bpy.data.lights.new('Orbital sunlight', 'SUN')
        sun.energy, sun.angle = 2.7, .055
        obj = bpy.data.objects.new(sun.name, sun)
        self.lighting.objects.link(obj)
        obj.rotation_euler = Vector((.14,.64,-.70)).to_track_quat('-Z','Y').to_euler()
        self.earth()
        self.arm = empty('End effector and arm wrist', self.set)
        shell = empty('Near half of end effector shell', self.set, self.arm)
        self.shell = shell
        for parent, a, b in ((shell,math.pi,math.tau),(self.arm,0,math.pi)):
            sector('Cast aluminum outer barrel', .78,.92,-1.18,.03,a,b,m['white'],self.set,parent)
            sector('Grip nose seating rim', .72,.95,-.08,.01,a,b,m['steel'],self.set,parent)
        cylinder('Wrist collar', (0,0,-1.62),(0,0,-1.09),.79,m['dark'],self.set,self.arm, bevel=.055)
        cylinder('Wrist hinge', (-.51,0,-1.75),(.51,0,-1.75),.51,m['white'],self.set,self.arm,bevel=.045)
        self.links = [cylinder('Rigid composite arm link',(0,0,0),(0,0,length),.29,m['white'],self.set, bevel=.025)
                      for length in (2.60,2.75)]
        self.elbow = cylinder('Articulated elbow',(0,-.34,0),(0,.34,0),.43,m['dark'],self.set,bevel=.045)
        cylinder('Arm station pivot', (-3.72,-.48,-5.08),(-3.72,.48,-5.08),.62,m['steel'],self.set,bevel=.06)
        for x in (-5.5,-4.4,-3.3):
            box('Station truss module', (x,.7,-5.75), (1.06,.93,.91), m['white'], self.set, bevel=.06)
        self.carriage = empty('Retracting snare carriage', self.set, self.arm)
        self.rotor = empty('Cable drive ring', self.set, self.carriage)
        ring('Cable drive ring base', .66,.76,-.33,-.25,m['gold'],self.set,self.rotor,segments=64)
        ring('Fixed cable anchor ring', .70,.78,-.55,-.47,m['dark'],self.set,self.carriage,segments=64)
        for i in range(3):
            a = i*math.tau/3
            x,y,_ = radial(.72,a,0)
            cylinder('Fixed snare anchor post', (x,y,-.48),(x,y,-.18),.036,m['steel'],self.set,self.carriage)
            x,y,_ = radial(.72,a+1.08,0)
            cylinder('Drive ring cable anchor', (x,y,-.31),(x,y,-.11),.061,m['gold'],self.set,self.rotor,bevel=.01)
        self.cables = [tube('Individual braided steel snare', [(0,0,0)] * 9, .029, m['steel'],
                            self.set,self.carriage) for _ in range(3)]
        self.ship = empty('Cygnus XL and grapple fixture', self.set)
        cylinder('Grapple fixture mounting plate', (0,0,0),(0,0,.16),.95,m['white'],self.set,self.ship,bevel=.022)
        cylinder('Grapple shaft', (0,0,-.68),(0,0,.15),.118,m['steel'],self.set,self.ship, bevel=.01)
        cylinder('Rounded capture tip', (0,0,-.73),(0,0,-.62),.148,m['gold'],self.set,self.ship, bevel=.035)
        cylinder('Cygnus pressurized cargo module', (0,.50,.15),(0,.50,4.42),1.48,m['white'],self.set,self.ship,bevel=.18)
        cylinder('Cygnus berthing collar', (0,.50,4.36),(0,.50,4.65),.91,m['steel'],self.set,self.ship,bevel=.06)
        cylinder('Aft service module', (0,.50,.17),(0,.50,.91),1.54,m['dark'],self.set,self.ship,bevel=.075)
        for z in (1.0,4.15):
            collar = empty('Thermal blanket seam',self.set,self.ship)
            collar.location = (0,.50,z)
            ring('Narrow radial skin seam',1.481,1.502,-.023,.023,m['steel'],self.set,collar,segments=64)
        for x in (-.78,.78):
            box('Cargo shell thermal blanket panel',(x,-.794,2.54),(.21,.034,2.60),m['steel'],self.set,self.ship,.017)
        for side in (-1,1):
            x = 2.55*side
            cylinder('Solar array support', (0,.64,.8),(x,.64,.8),.09,m['steel'],self.set,self.ship)
            for i in range(16):
                a, b = i*math.tau/16,(i+1)*math.tau/16
                p = lambda angle: (x+.99*math.cos(angle),.64,.8+.99*math.sin(angle))
                surface('Solar array photovoltaic panel', [(x,.64,.8),p(a),p(b)],[(0,1,2)],solar,self.set,self.ship)
                tube('Solar array radial hinge', [(x,.629,.8),p(a)],.012,m['blue'],self.set,self.ship)
            cylinder('Solar array hub', (x,.59,.8),(x,.69,.8),.16,m['steel'],self.set,self.ship)

    def earth(self):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=24, location=(1.4,19.5,-22.9))
        globe = bpy.context.object
        globe.name = 'Sunlit Earth limb'
        mat = material('Oceans and clouds', '215d99', .02, .85)
        globe.data.materials.append(mat)
        for polygon in globe.data.polygons:
            polygon.use_smooth = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 7.2
        noise.inputs['Detail'].default_value = 5
        colors = nodes.new('ShaderNodeValToRGB')
        colors.color_ramp.elements[0].position = .25
        colors.color_ramp.elements[0].color = (.008,.047,.13,1)
        colors.color_ramp.elements[1].position = .68
        colors.color_ramp.elements[1].color = (.63,.79,.91,1)
        colors.color_ramp.elements.new(.54).color = (.036,.24,.48,1)
        links.new(noise.outputs['Fac'], colors.inputs[0])
        links.new(colors.outputs[0], nodes['Principled BSDF'].inputs['Base Color'])

    def apply(self, frame):
        shot,u = self.shot(frame)
        e = self.events
        entry = phase(frame,e['enter']-4,e['turn']-8)
        close = phase(frame,e['turn']-4,e['snares']+25)
        seat = phase(frame,e['seat']-6,e['seat']+25)
        move = phase(frame,e['move']-3,self.plan['count']-8)
        if shot == 0:
            push = phase(u,.48,1)
            self.view(mix((5.0,-12.7,4.4),(2.00,-6.4,2.27),push),
                      mix((0,0,1.65),(0,0,.09),push),42,mix(9.65,3.1,push))
            gap = mix(1.17,.67,phase(u,0,.92))
        else:
            self.view((2.00,-6.4,2.27),(0,0,.09),42,3.10)
            gap = mix(.67,.31,entry) * (1-seat)
        if shot == 2:
            self.view(mix((2.00,-6.4,2.27),(5.7,-14.5,4.6),phase(u,0,.65)),
                      mix((0,0,.09),(-1.65,0,-.40),phase(u,0,.65)),42,3.10+9.4*phase(u,0,.65))
        self.pose_arm((-1.14*move, .21*move, -.33*move))
        self.ship.location = Vector(self.arm.location) + Vector((.085*(1-close),0,gap))
        for part in self.shell.children:
            part.hide_render = shot == 1
        self.rotor.rotation_euler.z = 1.23*close
        self.carriage.location.z = -.31*seat
        for i,cable in enumerate(self.cables):
            a = i*math.tau/3
            start = Vector(radial(.72,a,-.20))
            end = Vector(radial(.72,a+1.08+1.23*close,-.13))
            guide = Vector(radial(mix(.66,.137,close),a+1.07,-.17))
            line(cable, [start.lerp(guide,j/4) if j <= 4 else guide.lerp(end,(j-4)/4) for j in range(9)])
        bpy.context.view_layer.update()
        return {'shot':shot,'camera':camera_state(self),'travel':[entry,close,seat,move],
                'points':{'pin':self.project(Vector(self.ship.location)+Vector((0,0,-.42)))}}

    def pose_arm(self, position):
        self.arm.location = position
        arm_joint = Vector(self.arm.location) + Vector((0,0,-1.78))
        support = Vector((-3.7,0,-5.1))
        reach = arm_joint-support
        along = (reach.length_squared + 2.60**2 - 2.75**2) / (2*reach.length)
        normal = Vector((reach.z,0,-reach.x)).normalized()
        elbow = support + reach.normalized()*along + normal*math.sqrt(2.60**2-along**2)
        self.elbow.location = elbow
        for link,start,stop in zip(self.links,(support,elbow),(elbow,arm_joint),strict=True):
            link.location = (start+stop)/2
            link.rotation_euler = (stop-start).to_track_quat('Z','Y').to_euler()


def camera_state(stage):
    return [round(v,5) for v in (*stage.camera.location,*stage.camera.rotation_euler,stage.camera.data.ortho_scale)]


class LensShift(Stage):
    def __init__(self, plan):
        super().__init__(plan, (.31,.41,.54))
        self.set = group('Optical stabilization test')
        m = self.m = palette()
        tripod(self,(0,0,.3))
        self.camera_test = empty('Tilting phone camera housing',self.set)
        for x in (-.68,.68):
            box('Phone cut edge', (x,.14,.17),(.15,.79,.21),m['steel'],self.set,self.camera_test,.035)
        box('Exposed dark circuit board', (0,.13,.045),(1.43,.88,.07),m['green'],self.set,self.camera_test,.045)
        box('Image sensor', (0,.35,.47),(.51,.09,.35),m['glass'],self.set,self.camera_test,.015)
        box('Motion sensor chip',(-.43,-.39,.16),(.17,.15,.11),m['dark'],self.set,self.camera_test,.014)
        self.motion_light = material('Motion indicator', '45a7cb', emission=.1)
        box('Motion sensor marker',(-.43,-.39,.216),(.058,.058,.012),self.motion_light,self.set,self.camera_test,.003)
        for x in (-.47,.47):
            cylinder('Actuator magnetic rails',(x,-.33,.49),(x,.29,.49),.053,m['steel'],self.set,self.camera_test)
            box('Actuator coil block',(x,-.15,.36),(.18,.44,.17),m['gold'],self.set,self.camera_test,.025)
        self.slide = empty('Lens carriage shifts left and right',self.set,self.camera_test)
        box('Lens carriage rectangular edges',(0,-.10,.408),(.68,.32,.14),m['dark'],self.set,self.slide,.026)
        cylinder('Lens barrel',(0,-.26,.52),(0,.09,.52),.26,m['dark'],self.set,self.slide,bevel=.025)
        cylinder('Blue anti-reflective lens',(0,-.302,.52),(0,-.246,.52),.22,m['glass'],self.set,self.slide,bevel=.025)
        box('Fixed lens travel reference', (0,-.354,.091), (.49,.064,.016), m['dark'], self.set, self.camera_test,.003)
        for x in (-.154,0,.154):
            box('Witness mark on fixed travel reference',(x,-.354,.104),(.032,.048,.009),
                m['orange'],self.set,self.camera_test,.002)
        box('Moving lens witness mark',(0,-.29,.758),(.034,.06,.018),m['gold'],self.set,self.slide,.003)
        box('Optics bench',(0,0,-.16),(25,20,.27),m['floor'],self.set,bevel=.04)
        box('Daylight workshop wall',(0,5.0,2.25),(22,.35,4.7),m['wall'],self.set)
        for x in (-4.4,-2.9,2.9,4.4):
            box('Workshop windows',(x,4.80,3.1),(1.24,.06,1.68),m['glass'],self.set)
        self.street()

    def street(self):
        m = self.m
        owner = group('Lucent street sign target')
        tripod(self,(40,0,1.6),2)
        box('Sidewalk',(40,1,-.13),(20,18,.24),m['floor'],owner)
        brick = material('Warm facade', 'a47b60',0,.84)
        box('Street-facing facade',(40,3.8,3.50),(13,.60,7),brick,owner)
        for x in (35,37,39,41,43,45):
            for z in (1.7,4.1,6.4):
                box('Sash stone trim',(x,3.43,z),(1.32,.09,1.69),m['white'],owner,bevel=.025)
                box('Blue glass window',(x,3.36,z),(1.11,.08,1.47),m['glass'],owner)
                box('Window mullion',(x,3.30,z),(.030,.03,1.49),m['steel'],owner)
        cylinder('Street sign pole',(40,0,0),(40,0,3.80),.045,m['steel'],owner,sides=18)
        box('Enamel sign frame',(40,-.063,3.53),(1.62,.053,.46),m['white'],owner,bevel=.025)
        box('Park Avenue sign',(40,-.097,3.53),(1.55,.026,.39),m['green'],owner,bevel=.025)
        lettering('Text on the sign','PARK AVE',(40,-.113,3.53),.24,m['white'],owner)

    def apply(self, frame):
        shot,u = self.shot(frame)
        e = self.plan['events']
        if shot == 1:
            elapsed = frame-self.plan['beats'][1]['frame']
            rate_progress = min(1, max(0, (frame-e['tilt']+13)/33))
            speed_change = phase(frame,e['tilt']-13,e['tilt']+20)
            integral = 33*(rate_progress**3 - .5*rate_progress**4) + max(0, frame-e['tilt']-20)
            tempo = .083*elapsed - .057 * integral
            shake = math.sin(tempo) * phase(elapsed,2,25)
            shift = phase(frame,e['shift']-12,e['shift']+7)
            self.view((.39,-3.65,2.08),(0,0,.38),55,2.20)
        else:
            elapsed = frame-self.plan['beats'][shot]['frame']
            shake = math.sin(elapsed*.144+.1)
            shift, speed_change = 1, 0
            self.view((40,-7,3.53),(40,0,3.53),47,5.6)
        self.camera_test.rotation_euler.z = .108 * shake
        self.slide.location.x = -.168 * shake * shift
        self.motion_light.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = (
            .18 + .71 * abs(shake) if shot == 1 else .2)
        bpy.context.view_layer.update()
        return {'shot':shot,'camera':camera_state(self),'travel':[shake,shift,speed_change],
                'points':{'lens':self.project(self.slide.matrix_world @ Vector((0,-.32,.57))),
                          'sensor':self.project(self.camera_test.matrix_world @ Vector((-.43,-.39,.22)))}}


class SpringBrake(Stage):
    def __init__(self, plan):
        super().__init__(plan,(.37,.45,.51))
        self.set = group('Truck wheel brake test stand')
        m = self.m = palette()
        tripod(self,(0,0,1.1))
        box('Garage floor',(0,0,-.16),(27,29,.25),m['floor'],self.set)
        box('Garage wall',(0,4.8,2.45),(21,.26,5.2),m['wall'],self.set)
        for x in (-4,-2,2,4):
            box('Wall panel seam',(x,4.64,2.3),(.042,.042,4.4),m['steel'],self.set)
        box('Steel test stand base',(0,.4,.148),(3.2,1.65,.29),m['blue'],self.set,bevel=.05)
        box('Axle mounting pedestal',(.52,.64,.70),(.57,.54,1.06),m['dark'],self.set,bevel=.04)
        cylinder('Truck axle',(.64,-.25,1.22),(.64,1.16,1.22),.19,m['dark'],self.set,bevel=.025)
        self.wheel = empty('Wheel and full rotating drum',self.set)
        self.wheel.location = (.64,.22,1.22)
        self.wheel.rotation_mode = 'QUATERNION'
        self.tire = ring('Truck rubber tire',.555,.905,-.22,.16,m['rubber'],self.set,self.wheel)
        self.shell = ring('Brake drum outer surface',.575,.621,-.12,.17,m['steel'],self.set,self.wheel)
        self.demo_wheel = empty('Cutaway drum rear section',self.set)
        self.demo_wheel.location = (.64,.22,1.22)
        self.demo_wheel.rotation_mode = 'QUATERNION'
        d = self.demo_wheel
        ring('Cut drum inner brake track',.574,.628,-.15,.13,m['steel'],self.set,d)
        cylinder('Wheel hub with rotation marks',(0,0,-.22),(0,0,-.06),.197,m['blue'],self.set,d,bevel=.018)
        self.beauty_hub = cylinder('Road wheel face',(0,0,-.045),(0,0,.185),.556,m['steel'],self.set,self.wheel,bevel=.041)
        for i in range(10):
            a = i*math.tau/10
            for p,r in ((self.wheel,.28),(d,.135)):
                x,y,_ = radial(r,a,0)
                cylinder('Wheel fastener',(x,y,-.112),(x,y,.202 if p==self.wheel else -.050),.037,m['dark'],self.set,p, sides=8,bevel=.003)
            x,y,_ = radial(.76,a,0)
            box('Tire reference stripe',(x,y,.165),(.066,.066,.01),m['dark'],self.set,self.wheel,.002)
        x,y,_ = radial(.605,1.0,0)
        box('Drum rotation witness mark',(x,y,-.055),(.059,.052,.021),m['gold'],self.set,d,.003)
        self.shoes = []
        for side in (-1,1):
            root = empty('Brake shoe hinged near bottom', self.set)
            root.location = (.64 + .23*side,.214,.79)
            carrier = empty('Brake shoe arc',self.set,root)
            carrier.location = (-.23*side,0,.43)
            carrier.rotation_euler.x = math.pi/2
            a = -1.12 if side == 1 else math.pi-1.12
            sector('Steel brake shoe',.391,.517,.10,.20,a,a+2.22,m['dark'],self.set,carrier)
            sector('Friction lining',.512,.552,.10,.20,a,a+2.22,m['orange'],self.set,carrier)
            self.shoes.append(root)
        self.cam = empty('S-cam turned by slack adjuster',self.set)
        self.cam.location = (.64,-.012,1.62)
        cylinder('Cam shaft',(0,-.13,0),(0,.19,0),.067,m['steel'],self.set,self.cam,bevel=.007)
        tube('Cam lobes',[(.14,.055,-.08),(.073,.055,-.03),(0,.055,0),
                          (-.073,.055,.03),(-.14,.055,.08)],.055,m['gold'],self.set,self.cam)
        self.lever = tube('Slack adjuster lever',[(0,0,0),(0,0,0)],.042,m['blue'],self.set)
        self.spring = tube('Power spring',[(0,0,0)]*109,.036,m['gold'],self.set)
        self.rod = tube('Brake chamber pushrod',[(0,0,0),(0,0,0)],.038,m['steel'],self.set)
        self.piston = cylinder('Moving spring piston',(-.8,-.07,1.31),(-.73,-.07,1.31),.232,m['steel'],self.set,bevel=.014)
        self.chamber = empty('Spring canister cutaway', self.set)
        self.chamber.location = (-1.05,-.07,1.31)
        self.chamber.rotation_euler.y = math.pi/2
        self.near = sector('Near steel chamber shell',.245,.284,-.50,.51,math.pi,math.tau,m['dark'],self.set,self.chamber)
        sector('Rear half of spring chamber',.245,.284,-.50,.51,0,math.pi,m['dark'],self.set,self.chamber)
        cylinder('Fixed end spring seat',(-1.58,-.07,1.31),(-1.50,-.07,1.31),.279,m['dark'],self.set,bevel=.025)
        tube('Air line from gauge to chamber',[(-1.19,.16,2.01),(-1.19,.16,1.86),(-.94,.20,1.63),(-.93,.12,1.50)],.027,m['blue'],self.set)
        self.gauge_x, self.gauge_y, self.gauge_z = -1.17,-.24,2.08
        x,y,z = self.gauge_x,self.gauge_y,self.gauge_z
        cylinder('Pressure dial steel surround',(x,y+.10,z),(x,y-.003,z),.275,m['dark'],self.set,bevel=.019)
        cylinder('Gauge face',(x,y-.013,z),(x,y-.022,z),.231,m['white'],self.set)
        for i in range(11):
            a = mix(math.radians(-31),math.radians(211),i/10)
            tube('Pressure tick',[(x+.183*math.cos(a),y-.03,z+.183*math.sin(a)),(x+.215*math.cos(a),y-.03,z+.215*math.sin(a))],
                 .009, m['red'] if i>=8 else m['dark'],self.set)
        self.needle = tube('Air pressure needle',[(x,y-.049,z),(x,y-.049,z)],.014,m['red'],self.set)

    def apply(self, frame):
        shot,u = self.shot(frame)
        e = self.plan['events']
        if shot == 0:
            loss = phase(u,.09,.70)
            extend = phase(u,.53,.68)
            braking = phase(u,.62,.93)
            braking_time = min(.35,max(0.,u-.58))
            spin = 9 * (min(u,.58) + braking_time - braking_time**2/.70)
            self.view((1.1,-7.0,3.3),(-.12,.12,1.25),46,5.92)
        else:
            loss = .74*phase(frame,e['drop']-19,e['spring']+4) + .26*phase(frame,e['spring']+4,e['contact']+19)
            extend = .62*phase(frame,e['spring']-8,e['cam']+11) + .38*phase(frame,e['cam']-6,e['contact']+4)
            braking = phase(frame,e['contact']-4,e['contact']+20)
            elapsed = frame-self.plan['beats'][1]['frame']
            stop_start = e['contact']-4-self.plan['beats'][1]['frame']
            braking_time = min(24,max(0,elapsed-stop_start))
            spin = .075*(min(elapsed,stop_start) + braking_time - braking_time**2/48)
            self.view((.25,-6.75,2.84),(-.05,-.10,1.32),58,5.82)
        rotation = Quaternion((1,0,0),math.pi/2) @ Quaternion((0,0,1),spin)
        self.wheel.rotation_quaternion = rotation
        self.demo_wheel.rotation_quaternion = rotation
        self.near.hide_render = shot == 1
        for obj in self.wheel.children:
            obj.hide_render = shot == 1
        for obj in self.demo_wheel.children:
            obj.hide_render = shot == 0
        for root,side in zip(self.shoes,(-1,1),strict=True):
            root.rotation_euler.y = side*.04512*extend
        self.cam.rotation_euler.y = -.51*extend
        spring_tip = -.99 + .24*extend
        self.piston.location.x = spring_tip
        line(self.spring, [(mix(-1.47,spring_tip,j/108),-.07+.174*math.cos(j*math.tau/12),
                             1.31+.174*math.sin(j*math.tau/12)) for j in range(109)])
        pivot = (.64,-.13,1.62)
        clevis = (.45+.19*extend,-.13,1.28-.038*extend)
        line(self.lever,[pivot,clevis])
        line(self.rod,[(spring_tip,-.07,1.31),clevis])
        a = mix(math.radians(12),math.radians(207),loss)
        x,y,z = self.gauge_x,self.gauge_y,self.gauge_z
        line(self.needle,[(x,y-.054,z),(x+.184*math.cos(a),y-.054,z+.184*math.sin(a))])
        bpy.context.view_layer.update()
        return {'shot':shot,'camera':camera_state(self),'travel':[loss,extend,braking],
                'points':{'spring':self.project((-1.14,-.12,1.36)),
                          'gauge':self.project((x,y-.06,z)),
                          'cam':self.project(pivot),'drum':self.project((1.1,-.01,1.2))}}


STAGES = {SPACE:CargoCapture, PHONE:LensShift, BRAKE:SpringBrake}
