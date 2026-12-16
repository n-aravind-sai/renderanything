"""A runway landing and a registered cutaway of a cascade thrust reverser."""
import math

import bpy
from mathutils import Vector

from jet_bridge_scene import (DOOR_HIGH, DOOR_LEFT, DOOR_LOW, DOOR_RIGHT, aircraft,
                              atmosphere, palette, skin_at)
from mechanism_batch import phase
from nov29_scene_helpers import orthographic, show
from world import Mesh, Stage, area, box, cylinder, empty, group, material, mix, surface, tube


ENGINE_PIVOT = (-1.18, -4.19, 2.01)
MAX_TRAVEL = .58
DOOR_ANGLE = math.radians(71)


def shell(name, stations, mat, owner, parent, start=-math.pi/2, span=math.tau, segments=36):
    width = segments + 1
    coords = [(x,r*math.cos(start+span*i/segments),r*math.sin(start+span*i/segments))
              for x,r in stations for i in range(width)]
    faces = [(j*width+i,(j+1)*width+i,(j+1)*width+i+1,j*width+i+1)
             for j in range(len(stations)-1) for i in range(segments)]
    obj = surface(name,coords,faces,mat,owner,parent)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


class AirPath:
    def __init__(self, name, points, count, arrow_mat, owner, parent, size):
        self.points = tuple(map(Vector,points))
        self.segments = [(a,b,(b-a).length) for a,b in zip(self.points,self.points[1:])]
        self.length = sum(length for _,_,length in self.segments)
        tip, waist, tail = size,.39*size,-size
        mesh_coords = [(tip,0,0),(waist,0,-waist),(waist,0,-.12*size),
                       (tail,0,-.12*size),(tail,0,.12*size),(waist,0,.12*size),(waist,0,waist)]
        first = surface(name,mesh_coords,[tuple(range(len(mesh_coords)))],arrow_mat,owner,parent)
        self.markers = [first]
        for index in range(1,count):
            marker = bpy.data.objects.new(f'{name} {index+1}',first.data)
            owner.objects.link(marker)
            marker.parent = parent
            self.markers.append(marker)

    def place(self, frame, strength, speed):
        for i, marker in enumerate(self.markers):
            marker.hide_render = strength < .04
            if strength < .04:
                continue
            distance = (speed*frame + self.length*i/len(self.markers)) % self.length
            for a,b,length in self.segments:
                if distance <= length:
                    direction = b-a
                    marker.location = a.lerp(b,distance/length)
                    marker.rotation_euler = (0,-math.atan2(direction.z,direction.x),0)
                    break
                distance -= length
            marker.scale = (strength,)*3


class Nacelle:
    def __init__(self, owner, plane, m, side):
        self.base = empty('Engine attached beneath wing',owner,plane)
        self.base.location = (ENGINE_PIVOT[0],side*abs(ENGINE_PIVOT[1]),ENGINE_PIVOT[2])
        self.sleeve = empty('Thrust reverser sleeve sliding aft',owner,self.base)
        front = ((-1.68,.658),(-1.73,.703),(-1.67,.770),(-1.49,.806),(-.29,.787),
                 (-.247,.775),(-.247,.695),(-1.53,.681),(-1.68,.658))
        moving = ((-.254,.687),(-.254,.769),(-.165,.787),(.61,.736),(1.01,.617),
                  (1.04,.590),(.97,.572),(.61,.654),(-.254,.687))
        self.sectionable = []
        for i, angle in enumerate((-math.pi/2,math.pi/2)):
            main_ = shell('Intake cowl' if i==0 else 'Near intake cowl',front,m['white'],
                          owner,self.base,angle,math.pi)
            sleeve_ = shell('Translating sleeve' if i==0 else 'Near translating sleeve',
                            moving,m['white'],owner,self.sleeve,angle,math.pi)
            seam = shell('Reverser sleeve bright rim',((-.260,.772),(-.242,.779),(-.209,.784)),
                         m['silver'],owner,self.sleeve,angle,math.pi)
            if i:
                self.sectionable.extend((main_,sleeve_,seam))
        shell('Intake machined lip',((-1.69,.697),(-1.738,.704),(-1.675,.766)),
              m['silver'],owner,self.base,segments=72)
        shell('Engine core jacket',((-1.40,.192),(-1.12,.278),(-.45,.320),
                                    (.56,.320),(1.14,.306),(1.41,.229)),
              m['core'],owner,self.base,segments=52)
        shell('Hot exhaust centre nozzle',((.97,.313),(1.13,.305),(1.14,.230),(1.46,.204),
                                           (1.51,.181),(1.17,.238)),
              m['silver'],owner,self.base,segments=48)
        cylinder('Fan spinner',(-1.79,0,0),(-1.26,0,0),.169,m['core'],owner,self.base,
                 sides=44,bevel=.055)

        self.fan = empty('Front fan maintains its direction of rotation',owner,self.base)
        fan = Mesh()
        for j in range(18):
            a=j*math.tau/18
            fan.face([(x,r*math.cos(a+t),r*math.sin(a+t))
                      for x,r,t in ((-1.42,.155,.00),(-1.48,.354,.052),
                                     (-1.56,.656,.105),(-1.47,.660,.210),
                                     (-1.35,.288,.177),(-1.33,.158,.11))],m['silver'] if j%2 else m['dim'])
        fan_body = fan.object('Swept titanium fan blades',owner,self.fan)
        fan_body.modifiers.new('Blade thickness','SOLIDIFY').thickness = .017

        cascade = Mesh()
        for j in range(38):
            a = j*math.tau/38
            if abs((a+math.pi) % math.tau-math.pi) < .16:
                continue
            for i in range(6):
                x=-.229+.087*i
                cascade.face([(x+dx,r*math.cos(a+t),r*math.sin(a+t))
                              for dx,r,t in ((.044,.661,-.052),(-.055,.730,-.052),
                                             (-.074,.736,.052),(.052,.661,.052))],m['vanes'])
            cascade.rod((-.28,.716*math.cos(a),.716*math.sin(a)),
                        (.32,.716*math.cos(a),.716*math.sin(a)),.011,m['dim'],sides=6)
        vanes = cascade.object('Angled cascade vanes under translating sleeve',owner,self.base)
        vanes.modifiers.new('Vane thickness','SOLIDIFY').thickness = .010
        shell('Forward cascade frame',((-.257,.760),(-.232,.780),(-.216,.777)),
              m['dim'],owner,self.base,segments=64)

        self.doors = []
        for sign in (-1,1):
            hinge = empty('Bypass blocker door hinge',owner,self.sleeve)
            hinge.location = (.565,.102,sign*.681)
            box('Bypass blocker door',(-.192,-.088,0),(.393,.54,.040),m['door'],
                owner,hinge,.016)
            cylinder('Blocker door hinge pin',(0,-.347,0),(0,.181,0),.032,m['dim'],
                     owner,hinge,sides=24,bevel=.005)
            self.doors.append((sign,hinge))
        self.section_rims = [
            shell('Section edge on the moving sleeve',
                  ((-.248,.762),(-.220,.771),(.38,.733),(.68,.696)),
                  m['cut_edge'],owner,self.sleeve,start=angle,span=.052,segments=5)
            for angle in (-math.pi/2,math.pi/2)
        ]

        box('Nacelle wing pylon',(-.15,0,.89),(1.23,.34,.46),m['pale'],
            owner,self.base,.15)

    def set_state(self, frame, deployed, section):
        self.sleeve.location.x = MAX_TRAVEL*deployed
        for sign, hinge in self.doors:
            hinge.rotation_euler.y = -sign*DOOR_ANGLE*deployed
        self.fan.rotation_euler.x = frame*.087
        show(self.sectionable,not section)
        show(self.section_rims,section)


class ThrustReverser(Stage):
    def __init__(self, plan):
        super().__init__(plan,(.28,.42,.58))
        self.scene.view_settings.exposure = .24
        self.e = plan['events']
        m = palette()
        m.update(core=material('Turbofan dark core jacket','303d4c',.49,.35),
                 vanes=material('Metal cascade vane grid','8f9da5',.58,.37),
                 door=material('Gold blocker doors','c48332',.55,.31),
                 cut_edge=material('Blue painted sleeve edge','2e729f',.52,.32),
                 blue_air=material('Fan air highlight','20cbe8',.05,.33,emission=1.5),
                 hot_air=material('Core exhaust highlight','ff9d4d',.05,.42,emission=1.1))
        owner = group('Runway and daylight background')
        plane = group('Landing aircraft with working reversers')
        atmosphere(self)
        self.runway(owner,m)
        self.body = aircraft(plane,m)
        old_engines = ('Engine nacelle','Engine inlet lip','Recessed fan cavity',
                       'Stationary fan blades','Fan spinner')
        for obj in self.body.children:
            if obj.name.startswith(old_engines):
                obj.hide_render = True
        self.close_doors(plane,m)
        self.engines = [Nacelle(plane,self.body,m,side) for side in (-1,1)]
        fill = area('Daylight bounce under the wing',(-10,-17,10),ENGINE_PIVOT,1880,12,
                    (.84,.92,1),self.lighting)
        fill.parent = self.body
        self.wheels = self.landing_gear(plane,m)
        base = self.engines[0].base
        self.flow = []
        for sign in (-1,1):
            z = sign*.515
            near = -.13
            path = ((-1.92,near,z),(-.84,near,z),(1.20,near,sign*.498),(1.75,near,sign*.431))
            reverse = ((-1.92,near,z),(-.68,near,z),(.37,near,z),
                       (.23,near,sign*.807),(-.15,near,sign*1.12),(-.74,near,sign*1.26))
            self.flow.append((AirPath('Fan air flowing back',path,10,m['blue_air'],plane,base,.075),
                              AirPath('Fan air bent forward',reverse,11,m['blue_air'],plane,base,.080)))
        self.core = AirPath('Core exhaust exits the rear',
                            ((1.17,-.17,0),(1.97,-.17,0),(2.31,-.17,0)),
                            5,m['hot_air'],plane,base,.074)

    def runway(self, owner, m):
        runway = material('Dry runway charcoal asphalt','424b55',.055,.68,('353c43','505962',6,.11))
        grass = material('Late-autumn airfield grass','6b7547',.02,.79,('515e37','8f935a',4,.18))
        white = material('Airport runway paint','efede0',.03,.62)
        box('Runway',(-625,0,-.10),(2100,43,.20),runway,owner,bevel=0)
        box('Wide airfield grounds',(-625,0,-.39),(2160,285,.64),grass,owner,bevel=0)
        ground = Mesh()
        for y in (-20.7,20.7):
            ground.box((-625,y,.006),(1047.5,.155,.004),white)
        for x in range(-1644,410,26):
            ground.box((x,0,.008),(6.5,.39,.005),white)
            for y in (-22,22):
                ground.box((x,y,.034),(.09,.09,.032),m['rim'])
        for x in (15,-3):
            for y in (-1,1):
                ground.box((x,4.4*y,.012),(4,.5,.0045),white)
                ground.box((x,7.4*y,.012),(4,.5,.0045),white)
        ground.object('Runway stripes and low edge lights',owner)
        for i in range(14):
            x,y,z = -53-i*109,65+(i%3)*8,3.3+(i%3)*.6
            box('Far airport hangar',(x,y,z/2),(27,12,z),m['pale'],owner,bevel=.13)
            box('Hangar glazing',(x,y-6.05,z*.47),(22,.10,z*.55),m['glass'],owner,bevel=.06)

    def close_doors(self, owner, m):
        for name,x0,x1,lo,hi,mat in (
            ('Closed passenger door',DOOR_LEFT,DOOR_RIGHT,DOOR_LOW,DOOR_HIGH,m['white']),
            ('Closed lower hold door',-3.49,-2.32,-.94,-.53,m['navy']),
        ):
            coords = [skin_at(x,mix(lo,hi,i/12),.009) for x in (x0,x1) for i in range(13)]
            faces = [(i,i+1,14+i,13+i) for i in range(12)]
            surface(name,coords,faces,mat,owner,self.body)

    def landing_gear(self, owner, m):
        wheels = []
        for x, y, r, spread in ((-9.82,0,.366,.25),(.62,-1.43,.514,.35),(.62,1.43,.514,.35)):
            cylinder('Main shock strut',(x,y,r),(x,y,2.42),.083,m['silver'],owner,self.body,
                     sides=32,bevel=.009)
            cylinder('Upper strut barrel',(x,y,1.20),(x,y,2.56),.129,m['dim'],owner,
                     self.body,sides=32,bevel=.010)
            cylinder('Wheel axle',(x,y-spread,r),(x,y+spread,r),.074,m['dim'],owner,self.body,
                     sides=24,bevel=.005)
            for sign in (-1,1):
                wheel = empty('Runway wheel',owner,self.body)
                wheel.location = (x,y+spread*sign,r)
                cylinder('Aircraft tire',(0,-.109,0),(0,.109,0),r,m['rubber'],owner,
                         wheel,sides=48,bevel=.060)
                cylinder('Machined wheel hub',(0,-.116,0),(0,.116,0),.51*r,m['silver'],
                         owner,wheel,sides=36,bevel=.011)
                for j in range(8):
                    a=j*math.tau/8
                    px,pz=.33*r*math.cos(a),.33*r*math.sin(a)
                    cylinder('Wheel hub fastener',(px,-.126,pz),(px,.126,pz),.037*r,m['dim'],
                             owner,wheel,sides=8,bevel=.001)
                wheels.append((wheel,r))
        return wheels

    def apply(self, frame):
        shot,_ = self.shot(frame)
        e = self.e
        beats = self.plan['beats']
        end = self.plan['count']-1
        t = frame/30
        duration = end/30
        touchdown_speed, taxi_speed = 63, 11
        deceleration = (touchdown_speed-taxi_speed)/duration
        x = -touchdown_speed*t + deceleration*t*t/2
        velocity = touchdown_speed-deceleration*t
        touch = max(7,e['touch']-2)
        descent = .52*(1-phase(frame,0,touch))
        pitch = math.radians(3.4)*(1-phase(frame,touch,touch+57))
        self.body.location = (x,0,descent+.62*math.sin(pitch)+.514*(1-math.cos(pitch)))
        self.body.rotation_euler.y = pitch
        touch_seconds = touch/30
        touch_position = -touchdown_speed*touch_seconds+deceleration*touch_seconds**2/2
        for wheel,r in self.wheels:
            wheel.rotation_euler.y = min(0,x-touch_position)/r

        enter = phase(frame,32,beats[1]['frame']+31)
        exit_ = phase(frame,beats[3]['frame'],beats[3]['frame']+43)
        close = enter-exit_
        section = beats[1]['frame']-5 <= frame <= beats[3]['frame']+17
        if shot == 0:
            deployed = phase(frame,max(touch+4,e['opens']-12),e['opens']+20)
        elif shot == 1:
            deployed = 1-phase(frame,beats[1]['frame'],beats[1]['frame']+17)
        else:
            deployed = phase(frame,e['deploy']-3,e['doors']+26)
        if shot == 3:
            deployed *= 1-phase(frame,end-65,end-8)
        for i, engine in enumerate(self.engines):
            engine.set_state(frame,deployed,section and i==0)

        normal = (1-phase(deployed,.16,.58)) if section else 0
        reverse = phase(deployed,.24,.70) if section else 0
        for aft,turned in self.flow:
            aft.place(frame,normal,.048)
            turned.place(frame,reverse,.052)
        self.core.place(frame,1 if section else 0,.072)

        bpy.context.view_layer.update()
        engine_base = self.engines[0].base.matrix_world
        close_focus = engine_base @ Vector((.06,-.05,.10))
        wide_focus = Vector((x+1.1,-.24,3.25))
        wide_direction = Vector((-.50,-1,.36))
        close_direction = Vector((-.17,-1,.12))
        self.place_camera(frame,close,wide_focus,close_focus,wide_direction,close_direction)
        bpy.context.view_layer.update()
        return {
            'shot':shot,'frame':frame,'travel':x,'speed':velocity,'altitude':descent,
            'deployment':deployed,'sleeve_travel':MAX_TRAVEL*deployed,
            'door_angle':DOOR_ANGLE*deployed,'fan_angle':self.engines[0].fan.rotation_euler.x,
            'aft_flow':normal,'reverse_flow':reverse,'core_flow':int(section),
            'close':close,'section':section,
            'points': {name:self.project(engine_base@Vector(point)) for name,point in {
                'fan':(-1.53,-.15,.18),'sleeve':(.58+MAX_TRAVEL*deployed,-.69,.42),
                'doors':(.553+MAX_TRAVEL*deployed,-.13,.51),
                'vanes':(.05,-.12,.84),'forward':(-.64,-.13,1.19),
                'core':(1.54,-.12,.03),'engine':(.04,-.74,.04),
            }.items()},
            'airframe': {name:self.project(self.body.matrix_world@Vector(point)) for name,point in {
                'nose':(-12.78,0,3.12),'tail':(14.85,0,4.46),
                'tail_top':(12.7,0,8.16),'near_tip':(5.67,-15.42,3.44),
                'far_tip':(5.67,15.42,3.44),'ground':(.62,-1.43,0),
            }.items()},
        }

    def place_camera(self,frame,close,wide_focus,close_focus,wide_direction,close_direction):
        focus = wide_focus.lerp(close_focus,close)
        direction = wide_direction.lerp(close_direction,close) * 37
        orthographic(self,focus+direction,focus,mix(56,8.75,close))
