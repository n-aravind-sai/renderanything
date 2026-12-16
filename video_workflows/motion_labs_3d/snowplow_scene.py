"""A compression-spring trip edge crossing a fixed raised manhole."""
import math
import random

import bpy
from mathutils import Vector

from continuous_mechanism_scene import line
from mechanism_batch import phase
from nov29_scene_helpers import orthographic, show, sun
from world import Mesh, Stage, area, box, cylinder, empty, group, material, mix, ring, surface, tube


HINGE = (4.28,0,.288)
EDGE = (-.035,0,-.279)
COVER_Y = -1.10
COVER_R = .36
COVER_TOP = .113
TRIPPED = .86


def pivot(point, angle):
    x, y, z = point
    return Vector((x*math.cos(angle)+z*math.sin(angle),y,z*math.cos(angle)-x*math.sin(angle)))


def profile(name, points, y0, y1, mat, owner, parent):
    n = len(points)
    shape = [(x,y,z) for y in (y0,y1) for x,z in points]
    faces = [tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return surface(name,shape,faces,mat,owner,parent)


class TripSpring:
    def __init__(self, y, owner, parent, m):
        self.fixed = Vector((HINGE[0]-.35,y,HINGE[2]+.201))
        self.lower = Vector((-.132,y,-.072))
        self.coil = tube('Trip compression spring coil',[(0,0,0)]*129,.008,
                         m['spring'],owner,parent)
        self.seats = [empty(name,owner,parent) for name in ('Fixed upper spring seat',
                                                            'Pivoting lower spring seat')]
        radius = .059
        for i, seat in enumerate(self.seats):
            lo,hi = (-.021,0) if i==0 else (0,.020)
            cylinder('Machined spring seat',(0,0,lo),(0,0,hi),radius,m['steel'],
                     owner,seat,sides=28,bevel=.005)
        tube('Strut tying fixed seat to moldboard',[
            (HINGE[0]+.015,y,HINGE[2]+.46),
            (self.fixed.x,y,self.fixed.z-.011)],.022,m['support'],owner,parent)

    def apply(self, angle):
        moving = Vector(HINGE)+pivot(self.lower,angle)
        segment = moving-self.fixed
        length = segment.length
        axis = segment/length
        orientation = axis.to_track_quat('Z','Y')
        for seat,pos in zip(self.seats,(self.fixed,moving)):
            seat.location = pos
            seat.rotation_euler = orientation.to_euler()
        span = length-.016
        points = []
        for j in range(129):
            t=j/128
            a=8*math.tau*t
            coil_radius = .042
            points.append(self.fixed+orientation@Vector(
                (coil_radius*math.cos(a),coil_radius*math.sin(a),.008+span*t)))
        line(self.coil,points)
        return length


class SnowplowTripEdge(Stage):
    def __init__(self, plan):
        super().__init__(plan,(.48,.57,.69))
        self.scene.view_settings.exposure = .24
        self.e = plan['events']
        sun(self,(-.58,.36,-.78),(1,.87,.70),1.9)
        area('Soft winter sky on plow',(1,-12,9),(0,0,1),950,10,(.73,.85,1),self.lighting)
        self.scene.world.node_tree.nodes['Background'].inputs[1].default_value=.49
        m = self.palette()
        street = group('Snow covered residential street')
        vehicle = group('Municipal plow truck')
        self.street(street,m)
        self.truck = empty('Whole plow truck',vehicle)
        self.wheels = self.vehicle(vehicle,m)
        self.edge = empty('Hinged lower cutting edge',vehicle,self.truck)
        self.edge.location = HINGE
        self.plow(vehicle,m)
        self.snow_wave = self.snow_bank('Snow curling in front of the main blade',
                                        .21, -1.40,1.42,vehicle,m['snow'])
        self.snow_side = self.snow_bank('Snow retained on far side of blade',
                                        .24, -.67,1.42,vehicle,m['snow'])

    @staticmethod
    def palette():
        specs = {
            'orange': ('e2711d',.21,.28,('c65719','f38b35',5,.11)),
            'plow': ('e8ae20',.19,.33,('b78020','efb838',6,.10)),
            'rubber': ('263139',.04,.69), 'steel': ('acbac1',.67,.31),
            'support': ('3c4853',.67,.42), 'edge': ('3b4a58',.68,.30),
            'spring': ('377b91',.56,.29),'glass': ('335569',.34,.22),
            'road': ('4c5560',.05,.76,('3a444c','585f66',9,.17)),
            'softsnow': ('cddfe9',.03,.67,('b9cbd9','e8f0ee',8,.09)),
            'snow': ('e7eff3',.04,.63,('c7dce8','eff7fa',10,.11)),
            'iron': ('66727d',.66,.49,('434748','778185',12,.16)),
            'manhole': ('55595c',.51,.46,('4b4f53','757976',8,.18)),
            'brick': ('a97666',.05,.65),'plaster': ('bec7c7',.08,.72),
            'roof': ('6a7c89',.09,.64),'wood': ('675744',.02,.80),
            'green': ('325b56',.02,.76),
        }
        m = {name:material(name,*parameters) for name,parameters in specs.items()}
        m['headlamp'] = material('Truck lamp housing glass','eff2e4',.28,.24,emission=.42)
        m['marker'] = material('Amber warning lamp','e29d25',.25,.28,emission=.43)
        return m

    def street(self, owner, m):
        box('Continuous blacktop',(0,0,-.078),(119,11.8,.154),m['road'],owner,bevel=0)
        box('Snow covered surroundings',(0,0,-.24),(143,92,.36),m['softsnow'],owner,bevel=0)
        for side in (-1,1):
            box('Snowy street shoulder',(0,side*7.1,-.007),(119,2.5,.14),m['snow'],owner,bevel=.07)
            box('Low continuous curb',(0,side*5.92,-.01),(119,.17,.16),m['steel'],owner,bevel=.021)
        self.road_snow = box('Thin snow layer ahead of cutting edge',(0,0,.013),(1,3.0,.025),
                             m['snow'],owner,bevel=0)
        box('Uncleared neighboring lane',(0,3.67,.020),(119,4.15,.043),m['softsnow'],owner,bevel=.012)

        cover = COVER_Y
        cylinder('Raised steel manhole surround',(0,cover,-.006),(0,cover,.105),COVER_R,
                 m['iron'],owner,sides=88,bevel=.004)
        lid = cylinder('Raised manhole lid',(0,cover,.103),(0,cover,COVER_TOP),.312,
                       m['manhole'],owner,sides=80,bevel=.002)
        lid.location.z = (.103+COVER_TOP)/2
        for r in (.280,.309,.339):
            collar = ring('Circular ribs on manhole lid',r-.011,r,.112,.118,
                          m['iron'],owner,None,segments=64)
            collar.location.y = cover
        texture = Mesh()
        for i in range(-4,5):
            for j in range(-4,5):
                if math.hypot(i,j)<4.4:
                    texture.box((i*.055,cover+j*.055,.115),(.0175,.007,.003),m['steel'])
        texture.object('Embossed grip relief in cast iron',owner)

        houses = Mesh()
        for i in range(11):
            x = -43+8.5*i
            y = 13.1+(i%3)*1.2
            houses.box((x,y,1.56),(2.9,2.50,1.58),m['plaster'] if i%2 else m['brick'])
            for s in (-1,1):
                houses.box((x+s*1.4,y-2.52,1.75),(.525,.0225,.675),m['glass'])
                houses.box((x+s*1.4,y-2.57,1.09),(.57,.07,.045),m['steel'])
            houses.box((x,y-2.531,1.04),(.465,.035,1.06),m['wood'])
            houses.box((x+.30,y-2.577,1.08),(.021,.013,.047),m['steel'])
            ridge, eave = 4.65,3.12
            for s in (-1,1):
                roof_face = [(x-3.24,y,ridge),(x+3.24,y,ridge),
                             (x+3.24,y+s*2.91,eave),(x-3.24,y+s*2.91,eave)]
                houses.face(roof_face,m['roof'])
                houses.face([(a,b,c+.04) for a,b,c in roof_face],m['snow'])
            for xx in (-2.9,2.9):
                no = x+xx
                houses.face([(no,y-2.5,3.15),(no,y+2.5,3.15),(no,y,4.62)],m['plaster'])
        houses.object('Winter houses',owner)
        trees = Mesh()
        rng = random.Random(291131)
        for i in range(25):
            x,y = -51+4.2*i+rng.uniform(-.6,.6),17+rng.uniform(0,7)
            h = 4+rng.random()*3
            trees.rod((x,y,0),(x,y,h),.085,m['wood'],sides=7)
            for j in range(10):
                angle = j*2.39
                z = h*(.31+j*.053)
                reach = (1-j/13)*1.32
                ex,ey,ez = (x+reach*math.cos(angle),y+reach*math.sin(angle),z+.71)
                trees.rod((x,y,z),(ex,ey,ez),.036,m['wood'],sides=6)
                trees.rod((mix(x,ex,.58),mix(y,ey,.58),z+.413),
                          (ex+.22*math.cos(angle+.83),ey+.22*math.sin(angle+.83),ez+.48),
                          .015,m['wood'],sides=5)
        trees.object('Bare winter trees',owner)

    def vehicle(self, owner, m):
        t=self.truck
        box('Heavy truck frame',(-.24,0,.76),(6.95,1.79,.32),m['support'],owner,t,.055)
        box('Municipal cab',(1.01,0,1.87),(1.62,2.14,2.02),m['orange'],owner,t,.19)
        box('Heavy hood',(2.20,0,1.49),(1.59,1.86,1.16),m['orange'],owner,t,.15)
        box('Stamped rear snow service bed',(-1.58,0,1.72),(3.45,2.17,1.07),
            m['orange'],owner,t,.13)
        box('Rear bed dark upper rail',(-1.58,0,2.24),(3.55,2.25,.23),m['support'],owner,t,.054)
        box('Back wall of service bed',(-3.31,0,1.72),(.071,2.05,.96),m['orange'],owner,t,.045)
        box('Wide front windshield',(1.86,0,2.47),(.104,1.82,.63),m['glass'],owner,t,.08)
        box('Chrome grille surround',(3.006,0,1.46),(.13,1.08,.81),m['steel'],owner,t,.075)
        box('Front bumper',(3.095,0,.83),(.21,2.27,.28),m['steel'],owner,t,.05)
        for i in range(9):
            box('Grille slat',(3.080,0,1.156+i*.075),(.024,.911,.026),m['support'],owner,t,.006)
        for s in (-1,1):
            box('Cab side glass',(1.19,1.06*s,2.48),(1.06,.055,.57),m['glass'],owner,t,.057)
            box('Heavy fender',(2.09,.83*s,1.32),(1.42,.71,.24),m['orange'],owner,t,.07)
            box('Driver door grab handle',(.855,1.106*s,1.89),(.18,.055,.068),m['steel'],
                owner,t,.011)
            box('Cab sidestep',(1.01,1.16*s,.85),(1.37,.31,.13),m['steel'],owner,t,.022)
            tube('Mirror arm',[(1.69,.98*s,2.43),(1.82,1.41*s,2.45)],.028,m['support'],owner,t)
            box('Side view mirror',(1.82,1.40*s,2.45),(.126,.10,.33),m['support'],owner,t,.03)
            box('Truck headlights',(3.012,.771*s,1.55),(.102,.34,.226),m['headlamp'],owner,t,.035)
            box('Roof amber light',(1.18,.64*s,2.99),(.30,.12,.094),m['marker'],owner,t,.025)
            for x in (-2.98,-2.27,-1.56,-.85,-.14):
                box('Bed stiffener',(x,1.098*s,1.71),(.074,.074,.84),m['support'],owner,t,.014)

        wheels = []
        for x in (2.07,-2.06):
            for s in (-1,1):
                wheel = empty('Truck road wheel',owner,t)
                wheel.location=(x,s*1.00,.537)
                cylinder('Deep tread tire',(0,-.187,0),(0,.187,0),.535,m['rubber'],owner,
                         wheel,sides=48,bevel=.061)
                cylinder('Wheel rim',(0,-.195,0),(0,.195,0),.297,m['steel'],owner,wheel,
                         sides=34,bevel=.015)
                cylinder('Axle hub',(0,-.215,0),(0,.215,0),.130,m['support'],owner,wheel,
                         sides=30,bevel=.009)
                for j in range(8):
                    a=j*math.tau/8
                    px,pz=.212*math.cos(a),.212*math.sin(a)
                    cylinder('Road wheel fastener',(px,-.209,pz),(px,.209,pz),.025,m['support'],
                             owner,wheel,sides=8,bevel=.002)
                wheels.append(wheel)
        return wheels

    def plow(self, owner, m):
        x,_,z = HINGE
        t = self.truck
        front = [(x+.030,z),(x+.014,.43),(x-.055,.62),(x-.091,.84),(x-.043,1.03),(x+.107,1.158)]
        profile('Fixed curved plow moldboard',front+[(a-.042,b) for a,b in reversed(front)],
                -1.48,1.48,m['plow'],owner,t)
        tube('Rolled upper plow lip',[(x+.095,-1.50,1.157),(x+.095,1.50,1.157)],
             .031,m['plow'],owner,t)
        box('Rigid lower moldboard brace',(x-.105,0,.379),(.17,2.87,.104),m['support'],owner,t,.014)
        for s in (-1,1):
            tube('Plow frame strut',[(3.03,0,.74),(3.47,s*.47,.75),(x-.21,s*.73,.66)],
                 .059,m['support'],owner,t)
            box('Plow tower',(3.28,s*.68,.88),(.185,.177,.69),m['support'],owner,t,.021)
            box('Plow marker lamp',(3.49,s*.94,1.22),(.126,.33,.21),m['headlamp'],
                owner,t,.036)
        lower = [(-.074,-.279),(-.035,-.279),(.016,-.020),(-.038,.036),(-.084,.035),(-.082,-.11)]
        profile('Whole bolted cutting edge',lower,-1.49,1.49,m['edge'],owner,self.edge)
        tube('Scrape contact line',[(-.055,-1.495,-.279),(-.055,1.495,-.279)],
             .005,m['steel'],owner,self.edge)
        tube('Continuous pin axis',[(x,-1.48,z),(x,1.48,z)],.021,m['steel'],owner,t)
        patches = Mesh()
        for y in (-1.36,-1.06,-.77,-.46,-.17,.17,.46,.77,1.06,1.36):
            patches.rod((.006,y,-.175),(.034,y,-.175),.022,m['steel'],sides=10)
        patches.object('Trip edge attachment bolts',owner,self.edge)

        self.springs = []
        for y in (COVER_Y,-.36,.36,1.10):
            cylinder('Fixed hinge bearing',(x,y-.060,z),(x,y+.060,z),.043,m['support'],
                     owner,t,sides=24,bevel=.006)
            cylinder('Hinge pin witness face',(x,y-.108,z),(x,y-.051,z),.034,m['steel'],
                     owner,t,sides=22,bevel=.002)
            tube('Lever fixed to cutting edge',[(-.031,y,-.113),(-.079,y,-.087),(-.135,y,-.070)],
                 .019,m['support'],owner,self.edge)
            self.springs.append(TripSpring(y,owner,t,m))

    def snow_bank(self, name, height, y0, y1, owner, mat):
        vertices,faces=[],[]
        segments=27
        for j in range(segments):
            t=j/(segments-1)
            y=mix(y0,y1,t)
            wobble=1+.125*math.sin(t*29)+.135*math.sin(t*82)
            for x,z in ((4.0,.038),(4.29,height*.80),(4.54,height),(4.78,height*.47),
                        (5.11,.031),(5.16,.006)):
                vertices.append((x+.02*math.sin(t*33),y,max(.009,z*wobble)))
            if j:
                faces.extend((6*(j-1)+i,6*j+i,6*j+i+1,6*(j-1)+i+1) for i in range(5))
        obj = surface(name,vertices,faces,mat,owner,self.truck)
        for polygon in obj.data.polygons:
            polygon.use_smooth = True
        return obj

    @staticmethod
    def motion(frame, hit, high, clear, down, distance, speed):
        if frame <= hit:
            angle = 0
            tip_x = -COVER_R-distance*(hit-frame)
        elif frame <= high:
            angle = TRIPPED*phase(frame,hit,high)
            tip_x = -COVER_R
        elif frame <= clear:
            angle = TRIPPED
            tip_x = mix(-COVER_R,COVER_R,(frame-high)/(clear-high))
        elif frame <= down:
            angle = TRIPPED*(1-phase(frame,clear,down))
            tip_x = COVER_R+.355*(frame-clear)/(down-clear)
        else:
            angle = 0
            tip_x = COVER_R+.355+speed*(frame-down)
        tip = pivot(EDGE,angle)
        return tip_x-HINGE[0]-tip.x, angle, tip_x, HINGE[2]+tip.z

    def apply(self, frame):
        shot,_ = self.shot(frame)
        e = self.e
        b = self.plan['beats']
        if shot==0:
            hit=e['watch']-14
            travel, angle, edge_x, edge_z = self.motion(frame,hit,hit+12,hit+31,hit+43,.048,.058)
            zoom=0
            tracking=0
        else:
            hit,high,clear,down = e['hits']-1,e['squeezes']+10,e['clear']-3,e['restored']+6
            travel, angle, edge_x, edge_z = self.motion(frame,hit,high,clear,down,.0031,.027)
            zoom = phase(frame,b[1]['frame']-23,b[1]['frame']+32) - phase(frame,down+2,e['scrape']+22)
            tracking=phase(frame,b[1]['frame']+57,hit-16)
        self.truck.location.x=travel
        self.edge.rotation_euler.y=angle
        for wheel in self.wheels:
            wheel.rotation_euler.y=travel/.535
        lengths = [spring.apply(angle) for spring in self.springs]

        snow_start = travel+4.49
        self.road_snow.location.x = (snow_start+54)*.5
        self.road_snow.scale.x = 54-snow_start
        section = zoom>.85
        show((self.snow_wave,),not section)
        show((self.snow_side,),section)

        wide_focus = Vector((travel+1.34,-.30,1.17))
        side_focus = Vector((mix(-.36,.11,tracking),-1.15,.445))
        wide_direction = Vector((.56,-1,.47))
        side_direction = Vector((-.075,-1,.27))
        focus = wide_focus.lerp(side_focus,zoom)
        direction = wide_direction.lerp(side_direction,zoom)*11
        if zoom==1:
            focus,direction=side_focus,side_direction*11
        scale = mix(18.9,mix(3.40,3.12,tracking),zoom)
        camera = self.place_camera(frame,zoom,tracking,focus,direction,scale)
        bpy.context.view_layer.update()
        anchor = self.springs[0].fixed
        return {
            'shot':shot,'frame':frame,'travel':travel,'angle':angle,'edge_x':edge_x,
            'edge_z':edge_z,'spring_length':lengths[0],'upper_blade_angle':0,'zoom':zoom,
            'camera':camera,
            'points':{name:self.project(pos) for name,pos in {
                'cover':(0,COVER_Y,COVER_TOP),'contact':(-COVER_R,COVER_Y,COVER_TOP),
                'edge':(edge_x,COVER_Y,edge_z),
                'hinge':(travel+HINGE[0],COVER_Y,HINGE[2]),
                'spring':(travel+anchor.x+.1,anchor.y,(anchor.z+.28)*.5),
            }.items()},
            'vehicle':{name:self.project((travel+x,y,z)) for name,x,y,z in (
                ('back',-3.4,0,1.7),('plow',4.49,-1.4,.65),('cab_top',1.05,0,3.04))},
        }

    def place_camera(self,frame,zoom,tracking,focus,direction,scale):
        orthographic(self,focus+direction,focus,scale)
        return [list(focus),list(direction),scale]
