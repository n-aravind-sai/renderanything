"""Original Blender scenes for the three film-mechanism Shorts."""

import math
import random

import bpy
from mathutils import Quaternion, Vector

from continuous_mechanism_scene import camera_state, line, palette, sector
from environment_lighting import daylight, rectangular_source, screen_indirect
from field_technician import arm_pose
from mechanism_batch import phase
from movie_mechanisms import ISLAND, SHIP, WORM
from parade_balloon_scene import rig_technician
from whole_scene_revision_scene import sunlight
from world import Mesh, Stage, box, cylinder, empty, group, material, mix, ring, surface, tube


class TetherShip(Stage):
    def __init__(self, plan):
        super().__init__(plan,(.014,.024,.049))
        m = palette()
        scene = group('Original centrifuge spacecraft')
        sunlight(self,(.38,.40,-.83),2.95,(1,.87,.70))
        rectangular_source(self,'Blue space-side bounce',(-2,-4,2),(0,0,0),
                           energy=450,width=8,height=8,color=(.50,.71,1))
        rng=random.Random(175)
        stars=Mesh()
        mist=material('Distant cool stars','8fa6cc',emission=.72)
        for _ in range(135):
            x,z=rng.uniform(-12,12),rng.uniform(-14,14)
            r=rng.uniform(.008,.023)
            stars.face(((x-r,18,z-r),(x+r,18,z-r),(x+r,18,z+r),(x-r,18,z+r)),mist)
        stars.object('Sparse field of distant stars',scene)
        self.rotor = empty('Tethered spacecraft turning about its center',scene)
        self.crew = empty('Crew and lab module',scene,self.rotor)
        self.tanks = empty('Counterweight and fuel cluster',scene,self.rotor)
        capsule = material('Pale ceramic thermal protection','dde1d8',.30,.40,
                           ('9da7a0','e5e7dc',24,.12))
        orange = material('Amber thermal blankets','a6642c',.47,.37,('674421','d99951',22,.15))
        self.cable_offsets = (-.16,.16)
        self.cables = [tube('Braided load-bearing tether',[(0,0,0)]*2,.023,m['steel'],scene,self.rotor)
                       for _ in self.cable_offsets]
        cylinder('Crew pressure hull',(0,0,0),(1.37,0,0),.62,capsule,scene,self.crew,sides=48,bevel=.14)
        cylinder('Cabin tapered window collar',(1.34,0,0),(1.59,0,0),.47,m['dark'],scene,self.crew,sides=36,bevel=.084)
        cylinder('Forward observation window',(1.56,0,0),(1.62,0,0),.29,m['glass'],scene,self.crew,sides=32,bevel=.022)
        for x in (.18,.75,1.14):
            cylinder('Cabin seam and stiffener',(x,0,0),(x+.052,0,0),.625,m['steel'],scene,self.crew,bevel=.012)
        for sign in (-1,1):
            box('Cabin radiator',(.69,sign*.72,0),(.80,.34,.08),m['blue'],scene,self.crew,.014)
            box('Radiator aluminum rim',(.69,sign*.90,0),(.86,.022,.11),m['steel'],scene,self.crew,.008)
        for y in self.cable_offsets:
            cylinder('Tether socket',(0,y,0),(.07,y,0),.072,orange,scene,self.crew,sides=18,bevel=.008)
            cylinder('Counterweight tether socket',(-.07,y,0),(0,y,0),.072,orange,scene,self.tanks,sides=18,bevel=.008)
        box('Tank support spine',(-.82,0,0),(1.56,.48,.36),m['dark'],scene,self.tanks,.035)
        for j in range(4):
            y,z = .46*math.cos(j*math.pi/2), .46*math.sin(j*math.pi/2)
            cylinder('Clustered fuel vessel',(-1.56,y,z),(-.14,y,z),.27,orange,scene,self.tanks,sides=28,bevel=.115)
            for x in (-1.27,-.41):
                cylinder('Fuel-vessel strap',(x,y,z),(x+.06,y,z),.272,m['steel'],scene,self.tanks,sides=24,bevel=.008)
            cylinder('Engine bell',(-1.69,y,z),(-1.42,y,z),.157,m['dark'],scene,self.tanks,sides=24,bevel=.013)
        self.lab = group('Outward wall and cabin laboratory')
        o = self.lab
        box('Lab deck',(37.9,-8,-.075),(7.5,20,.15),m['dark'],o,bevel=.02)
        box('Outward cabin wall',(40.27,.7,2.12),(.22,6.2,4.4),capsule,o,bevel=.04)
        box('Equipment wall',(37.1,1.11,2.12),(7.0,.17,4.4),m['steel'],o,bevel=.035)
        box('Structural cable tray',(37.35,.89,3.24),(5.49,.21,.23),m['dark'],o,bevel=.025)
        for x in (36.67,37.52,38.37,39.22):
            box('Upper rack panel',(x,.96,2.82),(.75,.14,.47),capsule,o,bevel=.028)
        for x in (36.55,37.52,39.55):
            box('Inset stowage panel',(x,1.00,1.14),(.79,.11,1.66),m['dark'],o,bevel=.055)
            box('Storage door',(x,.92,1.15),(.68,.08,1.51),capsule,o,bevel=.041)
            box('Storage panel handle',(x,.855,1.3),(.28,.05,.043),m['steel'],o,bevel=.009)
        box('Lab viewport gasket',(38.57,1.002,1.61),(.90,.13,.51),m['dark'],o,bevel=.085)
        box('Lab viewport looking into space',(38.57,.925,1.61),(.76,.04,.36),m['glass'],o,bevel=.065)
        amber = material('Outward deck reference strip','f7a539',.20,.40,emission=.14)
        for z in (.27, .74, 1.21, 1.68, 2.15):
            box('Outward deck transverse stiffener',(40.14,.12,z),(.063,3.36,.043),m['steel'],o,bevel=.009)
        box('Outward deck edge witness mark',(40.09,-.88,1.12),(.039,.14,2.19),amber,o,bevel=.009)
        self.canister = empty('Free-floating laboratory canister',o)
        cylinder('Brushed canister body',(0,0,-.21),(0,0,.21),.137,m['steel'],o,self.canister,sides=30,bevel=.014)
        for z in (-.224,.183):
            cylinder('Canister knurled orange cap',(0,0,z),(0,0,z+.044),.141,amber,o,self.canister,sides=28,bevel=.010)
        lamp = material('Frosted laboratory luminaire','d7eefe',emission=2)
        box('Ceiling light panel',(38.5,.02,2.48),(2.8,.36,.08),lamp,o,bevel=.025)
        rectangular_source(self,'Light from the cabin ceiling panel',(38.5,.02,2.40),(39,0,.50),
                           energy=472,width=2.8,height=.36,color=(.81,.90,1))
        rectangular_source(self,'Reflected light from the lab entry',(37,-2.3,1.55),(38.7,.2,1.25),
                           energy=141,width=2,height=2,color=(1,.85,.68))

    def indirect(self):
        screen_indirect(self.scene,bounce_distance=1.8)

    def apply(self, frame):
        shot,u = self.shot(frame)
        cues = self.plan['events']
        spin_start = self.plan['beats'][1]['frame']
        lab_start = self.plan['beats'][2]['frame']
        gap = phase(frame,cues['split']-12,spin_start+4)
        elapsed = max(0,frame-spin_start+20)
        ramp = cues['spin']-spin_start+20
        during = min(elapsed,ramp)
        spinning = .024*(during*during/(2*ramp)+max(0,elapsed-ramp))
        angle = .37 + .48*gap + spinning
        self.rotor.rotation_euler.y = angle
        self.crew.location.x = mix(.06,2.51,gap)
        self.tanks.location.x = -mix(.06,1.89,gap)
        for tether,y in zip(self.cables,self.cable_offsets,strict=True):
            line(tether,((self.tanks.location.x,y,0),(self.crew.location.x,y,0)))
        if shot < 2:
            scale=mix(7.9,13.75+2.25*math.cos(angle)**2,phase(frame,0,spin_start-7))
            self.view((.18,-12,4.1),(0,0,0),49,scale)
        else:
            self.view((37.79,-6.85,2.66),(38.76,-.03,1.27),49,5.59)
        contact = phase(frame,lab_start+16,cues['contact']+5)
        self.canister.location = (mix(37.495,40.014,contact),-.16,mix(1.44,1.30,contact))
        self.canister.rotation_euler = (.22*(1-contact),-.54*(1-contact),.35)
        bpy.context.view_layer.update()
        spots = (self.crew.matrix_world@Vector((1.50,0,0)),self.tanks.matrix_world@Vector((-1.64,0,0))) if shot<2 else (
            self.canister.location,(40.106,-.16,1.3))
        return {'shot':shot,'camera':camera_state(self),'gap':gap,'spin':spinning,'contact':contact,
                'points':[self.project(p) for p in spots]}


def gears(name, count, radius, height, mat, store, root):
    mesh = Mesh()
    half = math.tau/count*.22
    for i in range(count):
        angle = i*math.tau/count
        points = [(r*math.cos(a),r*math.sin(a),z) for z in (-height/2,height/2)
                  for r,a in ((radius-.05,angle-half),(radius+.085,angle-half*.68),
                              (radius+.085,angle+half*.68),(radius-.05,angle+half))]
        for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            mesh.face([points[j] for j in face],mat)
    mesh.object(name,store,root)


class SpinningIsland(Stage):
    def __init__(self,plan):
        super().__init__(plan,(.32,.52,.68))
        self.land = group('Fixed shores of the arena lake')
        self.under = group('Imagined underwater drive')
        self.land_top = group('Visible lake and shoreline')
        self.disk = empty('Rotating island and dock',self.land)
        m = palette()
        daylight(self,azimuth_degrees=-56,elevation_degrees=49,sun_energy=2.8,sky_strength=.38)
        rectangular_source(self,'Blue underwater fill',(1,-5,1.4),(1,0,-.65),energy=350,
                           width=6,height=4,color=(.32,.77,1))
        rock = material('Layered basalt ledge','727565',.10,.86,('454a44','8a8871',9,.28))
        ochre = material('Weathered rock marker','9b714d',0,.81,('644333','b99260',11,.23))
        grass = material('Shore moss','537f39',0,.93,('223d2d','72934d',8,.24))
        water = material('Cold blue-green lake','3c869a',.27,.24,('37758a','5094a0',9,.13))
        wood = material('Sun-bleached dock boards','b08259',0,.72,('69513b','c5996f',25,.17))
        box('Ruffled lake surface',(0,0,-.105),(84,91,.18),water,self.land_top,bevel=0)
        box('Fixed lakebed',(0,0,-1.89),(32,35,.19),m['blue'],self.under,bevel=0)
        cylinder('Stationary concrete foundation',(0,0,-1.81),(0,0,-1.04),1.58,rock,self.under,sides=64,bevel=.09)
        cylinder('Central pivot column',(0,0,-1.71),(0,0,.11),.42,m['dark'],self.under,sides=36,bevel=.039)
        sector('Uncut far half of the island',.47,2.22,-.29,.34,.23,2.78,rock,self.under,None)
        sector('Uncut far-side grass cap',.47,2.13,.34,.42,.23,2.78,grass,self.under,None)
        self.ring = empty('Ring gear fixed beneath rotating platform',self.under,self.disk)
        self.ring.location.z = -.52
        ring('Reinforced gear track',1.67,2.07,-.09,.088,m['steel'],self.under,self.ring,segments=72)
        gears('Outer ring teeth',52,2.06,.16,m['steel'],self.under,self.ring)
        ring('Rotating platform support race',1.62,2.04,-.64,-.49,m['blue'],self.under,self.disk,segments=72)
        for i in range(8):
            a=i*math.tau/8
            x,y=1.86*math.cos(a),1.86*math.sin(a)
            cylinder('Island deck support bolted to ring',(x,y,-.46),(x,y,-.21),.087,m['steel'],self.under,self.disk,
                     sides=18,bevel=.009)
        self.pinion = empty('Reduction drive pinion',self.under)
        self.pinion.location = (2.56,0,-.52)
        cylinder('Rotating pinion hub',(0,0,-.13),(0,0,.103),.403,m['gold'],self.under,self.pinion,bevel=.016)
        gears('Pinion teeth',12,.44,.16,m['gold'],self.under,self.pinion)
        cylinder('Fixed motor housing',(2.56,0,-1.63),(2.56,0,-.68),.295,m['dark'],self.under,bevel=.023)
        self.rollers=[]
        for i in range(8):
            a=math.tau*i/8+.29
            radial=Vector((math.cos(a),math.sin(a),0))
            center=radial*1.83+Vector((0,0,-.835))
            roller=empty('Roller with stationary axle bracket',self.under)
            roller.location=center
            cylinder('Load support roller',-.165*radial,.165*radial,.195,m['gold'],self.under,roller,sides=28,bevel=.014)
            band = center + Vector((0,0,.187))
            stripe = box('Roller rotation mark',band,(.22,.054,.025),m['dark'],self.under,roller,.004)
            stripe.location-=center
            box('Roller stand',center-Vector((0,0,.334)),(.33,.31,.33),m['dark'],self.under,bevel=.022)
            self.rollers.append((roller,radial))
        self.shell=group('Island rock and dock above the water')
        cylinder('Irregular shore belt of the island',(0,0,-.12),(0,0,.34),2.22,rock,self.shell,self.disk,sides=52,bevel=.15)
        cylinder('Grass and roots over rock',(0,0,.29),(0,0,.43),2.11,grass,self.shell,self.disk,sides=64,bevel=.077)
        rng=random.Random(48)
        cloud=Mesh()
        for j in range(24):
            a=j*math.tau/24
            r=rng.uniform(1.95,2.22)
            p=(r*math.cos(a),r*math.sin(a),rng.uniform(.15,.33))
            cloud.rod((p[0],p[1],p[2]-.19),(p[0],p[1],p[2]+.09),rng.uniform(.14,.31),rock,.15,7)
        cloud.object('Individual island shore stones',self.shell,self.disk)
        for i in range(10):
            box('Dock plank',(2.20+i*.14,0,.40),(.135,.74,.073),wood,self.shell,self.disk,.009)
        for x in (2.38,3.12,3.47):
            for y in (-.30,.30):
                cylinder('Dock upright',(x,y,.01),(x,y,.62),.041,wood,self.shell,self.disk,sides=14)
        bank=Mesh()
        for j in range(48):
            a,b=mix(-2.9,1.65,j/48),mix(-2.9,1.65,(j+1)/48)
            for inner,outer in ((0,1),(1,2),(2,3)):
                pts=[]
                for angle,level in ((a,inner),(a,outer),(b,outer),(b,inner)):
                    shore=4.53+.44*math.sin(angle*3.78)+.23*math.cos(angle*7.3)
                    radius=shore+(0,.71,2.7,22)[level]
                    z=(-.075,.12,.44,.81)[level]
                    pts.append((radius*math.cos(angle),radius*math.sin(angle),z))
                bank.face(pts,rock if inner==0 else grass)
        bank.object('Continuous shore with gravel edge and banks',self.land_top)
        box('Distant forest bank',(0,14,-.035),(38,17,.34),grass,self.land_top,bevel=.04)
        for j in range(16):
            a=j*.288-2.9
            r=5.35+.42*math.sin(j*.50)
            x,y=r*math.cos(a),r*math.sin(a)
            cylinder('Fixed shore boulder',(x,y,-.19),(x,y,.14+.28*rng.random()),rng.uniform(.50,.99),
                     rock,self.land_top,sides=10,bevel=.12)
        cylinder('Distinct warm landmark rock',(3.72,-2.76,-.15),(3.72,-2.76,.87),.52,
                 ochre,self.land_top,sides=9,bevel=.15)
        grove = Mesh()
        for i in range(22):
            y = rng.uniform(6.7,18)
            x = rng.uniform(-14,11)
            h = rng.uniform(1.2,4.1)
            grove.rod((x,y,-.1),(x,y,h),.10,wood,sides=7)
            for z in (.45,.64,.80):
                grove.rod((x,y,z*h),(x,y,(z+.35)*h),h*.24,grass,.02,sides=9)
        grove.object('Distant backdrop conifers',self.land_top)
        cylinder('Low rock crown under trees',(0,.21,.40),(0,.21,.63),.79,rock,self.shell,self.disk,sides=12,bevel=.07)
        island_trees = Mesh()
        for x,y,h in ((-.80,.45,1.9),(.25,.53,1.58),(-.62,-.57,1.50)):
            island_trees.rod((x,y,.44),(x,y,h),.062,wood,sides=7)
            island_trees.rod((x,y,.80),(x,y,h+.24),.40,grass,.02,sides=12)
        island_trees.object('Standing trees on the rotating land',self.shell,self.disk)

    def indirect(self):
        screen_indirect(self.scene,bounce_distance=2.5)

    def apply(self,frame):
        shot,u = self.shot(frame)
        start = self.plan['beats'][1]['frame']
        end = self.plan['beats'][2]['frame']
        angle = -1.16 + 1.61*min(frame,start)/start
        angle += 1.44 * min(max(frame-start,0),end-start)/(end-start)
        angle += 4.17*max(0,frame-end)/(self.plan['count']-end-1)
        self.disk.rotation_euler.z = angle
        self.pinion.rotation_euler.z = -(52/12)*angle+.19
        for roller,axis in self.rollers:
            roller.rotation_mode='QUATERNION'
            roller.rotation_quaternion=Quaternion(axis,angle*1.83/.195)
        self.land_top.hide_render = shot==1
        self.under.hide_render = shot!=1
        self.shell.hide_render = shot==1
        if shot==1:
            self.view((4.44,-7.45,1.32),(1.31,-.43,-.57),49,6.67)
        else:
            self.view((8.6,-13.2,10.1),(.94,-.45,.32),45,12.1)
        bpy.context.view_layer.update()
        spots = ((2.10,0,-.52),(2.56,0,-.52),(1.83*math.cos(-.495),1.83*math.sin(-.495),-.79)) if shot==1 else (
            (3.72,-2.76,.73), self.disk.matrix_world@Vector((3.48,0,.44)))
        return {'shot':shot,'camera':camera_state(self),'angle':angle,'points':[self.project(p) for p in spots]}


def armor_patch(name, x, radius, start, stop, mat, owner, parent, length):
    rows = 26
    sections=((x-length*.52,radius*.82),(x-length*.45,radius*.94),
              (x-length*.04,radius),(x+length*.41,radius*.97),(x+length*.52,radius*.87))
    vertices=[]
    for axial,r in sections:
        for j in range(rows+1):
            a=mix(start,stop,j/rows)
            ridge=1+.026*math.cos(a*18+axial*1.95)+.012*math.sin(a*31)
            vertices.append((axial,r*ridge*math.cos(a),r*ridge*math.sin(a)))
    faces=[(i*(rows+1)+j,(i+1)*(rows+1)+j,(i+1)*(rows+1)+j+1,i*(rows+1)+j+1)
           for i in range(len(sections)-1) for j in range(rows)]
    obj=surface(name,vertices,faces,mat,owner,parent)
    for face in obj.data.polygons:
        face.use_smooth=True
    return obj


class Sandworm(Stage):
    def __init__(self,plan):
        super().__init__(plan,(.49,.62,.76))
        o = self.set = group('Dunes and original armored creature')
        self.body = empty('Rolling body and riding contact',o)
        m=palette()
        daylight(self,azimuth_degrees=-61,elevation_degrees=28,sun_energy=3.5,sky_strength=.38,
                 sun_color=(1,.78,.57),angular_degrees=3.2)
        rectangular_source(self,'Sand bounce',(-1,-6,2),(0,0,1.25),energy=620,
                           width=12,height=5,color=(.90,.68,.45))
        shell = material('Weathered ochre armor','9a663d',.02,.76,('523322','c49265',13,.39))
        shell_light = material('Lighter striated armor','ac7850',.02,.76,('794e30','c79668',14,.22))
        witness = material('Copper-toned leading armor plate','946541',.02,.70,('583323','ba8052',11,.24))
        under = material('Dark flexible seams beneath the armor','3e2a23',0,.78,('271b17','523328',17,.21))
        sand = material('Wind-combed golden sand','bd8956',0,.90,('a06c44','d4a777',13,.16))
        self.r = 2.12
        self.arc = (2.64,3.50)
        self.plate = empty('Single armor plate lifted by the hook',o,self.body)
        for i in range(-10,9):
            x = .93*i
            radius = self.r*(1-.53*(max(0,-i)/11)**1.32) * (1-.05*max(0,i-5))
            cylinder('Flexing inner body ring',(x-.48,0,0),(x+.48,0,0),radius*.81,
                     under,o,self.body,sides=36,bevel=.046)
            if i==0:
                armor_patch('Armor behind the lifting plate',x,radius,-.11,self.arc[0],shell,o,self.body,.99)
                armor_patch('Armor beyond the lifting plate',x,radius,self.arc[1],math.tau-.11,shell,o,self.body,.99)
                armor_patch('Hooked armor plate',x,radius,*self.arc,witness,o,self.plate,.992)
            else:
                for offset in range(4):
                    a = offset*math.pi/2+.13*(i%2)
                    armor_patch('Overlapping ridged worm segment',x,radius,a+.026,a+math.pi/2-.026,
                                shell_light if (i+offset)%4==0 else shell,o,self.body,.97)
        nose = empty('Circular mouth rim',o,self.body)
        nose.location.x=8.17
        nose.rotation_euler.y=math.pi/2
        ring('Striated mouth lip',.91,1.63,-.37,.16,shell,o,nose,segments=72)
        cylinder('Mouth interior',(0,0,-.37),(0,0,-.34),1.12,under,o,nose,sides=56)
        teeth=Mesh()
        for i in range(44):
            a=i*math.tau/44
            teeth.rod((1.03*math.cos(a),1.03*math.sin(a),.095),
                      (.76*math.cos(a+.038),.76*math.sin(a+.038),-.075),.039,m['white'],.004,sides=5)
        teeth.object('Rows of pale mouth bristles',o,nose)
        rows,columns=104,110
        points=[]
        for i in range(rows+1):
            x=mix(-52,65,i/rows)
            for j in range(columns+1):
                y=mix(-68,72,j/columns)
                roll = phase(abs(y),2.5,12.5)
                height=-.07+.09*math.sin(.42*x+.7*y)+roll*(1.27+1.48*math.sin(.13*x+.46*y)+.62*math.sin(.28*x-.34*y))
                points.append((x,y,height))
        faces=[(i*(columns+1)+j,(i+1)*(columns+1)+j,(i+1)*(columns+1)+j+1,i*(columns+1)+j+1)
               for i in range(rows) for j in range(columns)]
        dunes=surface('Continuous dune field',points,faces,sand,o)
        for f in dunes.data.polygons:
            f.use_smooth=True
        self.person,self.rig=rig_technician(o)
        self.person.parent=self.body
        self.hook = empty('Held maker hook',o,self.body)
        tube('Curved dark steel maker hook',[(.00,.00,.00),(.025,.14,.025),(.025,.27,.052),(.014,.36,.119),
                                         (-.038,.415,.161),(-.087,.397,.189)],.026,m['steel'],o,self.hook)
        cylinder('Leather-gripped hook handle',(-.022,-.222,0),(0,.018,0),.044,
                 m['dark'],o,self.hook,sides=18,bevel=.007)
        self.start_pose={b.name:b.matrix_basis.copy() for b in self.rig.pose.bones}

    def indirect(self):
        screen_indirect(self.scene,bounce_distance=2)

    def apply(self,frame):
        shot,u = self.shot(frame)
        e = self.plan['events']
        middle=self.plan['beats'][1]['frame']
        pullback=self.plan['beats'][2]['frame']
        catch=phase(frame,middle-15,e['lift']-11)
        lift=phase(frame,e['lift']-7,e['gap']+18)
        rising=phase(frame,e['roll']-5,e['back']+15)
        climb=phase(frame,middle-24,e['lift']-11)
        x = frame*.027-2.2
        self.body.location=(x,0,1.51)
        self.body.rotation_euler.x=-math.pi*.465*rising
        self.plate.location.y=-.58*lift
        self.hook.location=(-.13,-2.25-.58*lift-.41*(1-catch),mix(.25,.84,climb))
        outside=mix(-2.62-.44*lift-.17*(1-catch),-2.07,rising)
        self.person.location=(-.39,outside,-1.49+.86*climb+.35*rising)
        self.person.rotation_mode='QUATERNION'
        self.person.rotation_quaternion=Quaternion((1,0,0),1.12*rising)@Quaternion((0,0,1),math.pi*.91)
        for bone in self.rig.pose.bones:
            bone.matrix_basis=self.start_pose[bone.name]
        for side,sign in (('L',1),('R',-1)):
            thigh=self.rig.pose.bones[f'UpperLeg.{side}']
            shin=self.rig.pose.bones[f'LowerLeg.{side}']
            stride=math.sin(frame*.247)*sign*(1-catch)
            thigh.rotation_mode=shin.rotation_mode='QUATERNION'
            thigh.rotation_quaternion=Quaternion((1,0,0),.52*stride-.33*rising)
            shin.rotation_quaternion=Quaternion((1,0,0),.36*max(0,stride)+.49*rising)
        bpy.context.view_layer.update()
        grip=self.hook.matrix_world@Vector((-.01,-.093,0))
        tip=self.hook.matrix_world@Vector((-.087,.397,.189))
        shoulder_to_hook=Vector((-.02,-.052,-.023))
        arm_pose(self.rig,'R',grip+shoulder_to_hook,grip)
        if catch>.3:
            brace=self.body.matrix_world@Vector((-.61,-2.02,.15))
            arm_pose(self.rig,'L',brace+Vector((-.055,-.083,-.025)),brace)
        close=phase(frame,self.plan['beats'][0]['frame']+24,middle-2)
        pull=phase(frame,pullback-2,min(self.plan['count']-4,pullback+72))
        size=mix(20.3,5.23,close)
        size=mix(size,19.1,pull)
        focus=(x+mix(2.36+.32*pull,.09,close*(1-pull)),mix(-.20,-1.04,close*(1-pull)),2.15)
        eye=(focus[0]+mix(11.8,2.32,close*(1-pull)),focus[1]-12.5,
             focus[2]+mix(7.6,4.82,close*(1-pull)) + 3.4*rising)
        self.view(eye,focus,48,size)
        self.camera.location+=(Vector(eye)-Vector(focus)).normalized()*14
        bpy.context.view_layer.update()
        return {'shot':shot,'camera':camera_state(self),'catch':catch,'lift':lift,'roll':rising,
                'points':[self.project(tip),self.project(grip),self.project(self.person.matrix_world.translation)]}


STAGES = {SHIP:TetherShip, ISLAND:SpinningIsland, WORM:Sandworm}
