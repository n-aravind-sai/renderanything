"""Winter tire contact patch and matched tread-block demonstration."""

import math
import random

import bpy

from mechanism_batch import phase
from world import Mesh, Stage, area, box, cylinder, empty, group, material, mix, surface, tube


RADIUS=.50


def revolve(name, profile, material_, owner, parent):
    n=96
    vertices=[(r*math.sin(i*math.tau/n),y,r*math.cos(i*math.tau/n))
              for i in range(n) for y,r in profile]
    m=len(profile)
    faces=[(i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m)
           for i in range(n) for j in range(m)]
    obj=surface(name,vertices,faces,material_,owner,parent)
    for p in obj.data.polygons:
        p.use_smooth=True
    return obj


class TireStage(Stage):
    def __init__(self,plan):
        super().__init__(plan,(.37,.49,.61))
        self.road,self.samples = group('Packed snow braking lane'),group('Matched rubber tread samples')
        m=self.materials={
            'rubber':material('Charcoal tread compound','29323d',.04,.54),
            'side':material('Sidewall rubber','1c232f',.06,.50),
            'tread':material('Tread blocks','363d48',.02,.52),
            'accent':material('Sipe contact edge','73d4e3',.12,.39,emission=.29),
            'press':material('Press tooling aluminum','667d8a',.41,.36),
            'brass':material('Press travel witness','d99e61',.43,.36),
            'snow':material('Packed blue-white snow','bfd4de',.02,.69),
            'flake':material('Fresh snow particles','e3edf2',.02,.65),
            'track':material('Compressed snow track','9ab8ca',.02,.68),
            'pile':material('Compacted snow at the edge','80b9d6',.02,.68),
            'body':material('Pale turquoise painted fender','678f9e',.43,.30),
            'rim':material('Satin alloy wheel','abbec8',.66,.32),
            'base':material('Dark blue test bench','263f51',.15,.57),
            'dull':material('Winter landscape haze','7398b1',0,.78),
        }
        area('Snowy sky key',(-2.5,-2.5,5),(0,0,.38),520,4.7,(.81,.92,1.),self.lighting)
        area('Warm edge on rubber',(2.5,.6,3.1),(0,0,.47),350,3.2,(1.,.84,.65),self.lighting)
        area('Cool fill on close-up',(-1.4,-3.2,1.45),(0,0,.37),143,2.15,(.65,.84,1.),self.lighting)
        box('Packed snow steel tray',(0,.0,-.105),(10,6,.20),m['snow'],self.road,bevel=0)
        box('Blue snow horizon',(0,3.42,1.34),(12,.18,4.1),m['dull'],self.road,bevel=0)
        rng=random.Random(1801)
        ground=Mesh()
        for _ in range(440):
            x=rng.uniform(-4,4)
            y=rng.uniform(-1.4,2.9)
            r=rng.uniform(.009,.040)
            ground.face(((x-r,y-r,.003),(x+r,y-r*.72,.004),(x,y+r,.006+r*.37)),m['flake'])
        ground.object('Packed snow grains',self.road)
        self.car=empty('Moving wheel and fender',self.road)
        self.wheel=empty('Rotating tire',self.road,self.car)
        revolve('Rounded tire carcass',[(-.221,.29),(-.251,.396),(-.221,.463),
                 (-.189,.477),(.189,.477),(.221,.463),(.251,.396),(.221,.29)],
                m['side'],self.road,self.wheel)
        tread=Mesh()
        for i in range(36):
            for j in range(3):
                a=(i+.31*(j%2))*math.tau/36
                for k in range(3):
                    a0=a+math.tau/36*(k*.22+.035)
                    a1=a0+.020
                    y0=-.189+.129*j+.009
                    y1=y0+.110
                    a1+=.008 if j%2==0 else 0
                    pts=[(r*math.sin(a_),y,r*math.cos(a_)) for r in (.474,RADIUS)
                         for y,a_ in ((y0,a0),(y0,a1),(y1,a1+.011),(y1,a0+.011))]
                    for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)):
                        tread.face([pts[idx] for idx in f],m['tread'])
        tread.object('Siped tread bands on the tire',self.road,self.wheel)
        cylinder('Alloy rim',(0,-.258,0),(0,.28,0),.292,m['rim'],self.road,self.wheel,64,.023)
        cylinder('Wheel cavity',(0,-.278,0),(0,-.242,0),.234,m['side'],self.road,self.wheel,64,.012)
        cylinder('Wheel center cap',(0,-.31,0),(0,-.269,0),.094,m['rim'],self.road,self.wheel,36,.012)
        for i in range(6):
            a=i*math.tau/6
            tube('Alloy spoke',[(r*math.sin(a),-.289,r*math.cos(a)) for r in (.075,.235)],
                 .022,m['rim'],self.road,self.wheel)
        fender=Mesh()
        for i in range(28):
            a,b=math.pi*i/28,math.pi*(i+1)/28
            pts=[(r*math.cos(v),y,r*math.sin(v)) for y in (-.260,-.13)
                 for r,v in ((.547,a),(.547,b),(.745,b),(.745,a))]
            for face in ((0,1,2,3),(4,7,6,5),(0,4,5,1),(3,2,6,7)):
                fender.face([pts[j] for j in face],m['body'])
        fender.object('Painted wheel arch',self.road,self.car)
        box('Vehicle lower sill',(-1.082,.01,.187),(1.06,.55,.27),m['body'],self.road,self.car,.048)
        box('Fender upper shoulder',(0,.152,.743),(1.63,.53,.25),m['body'],self.road,self.car,.059)
        box('Windshield reflection stripe',(0,-.19,.861),(1.58,.025,.043),m['rim'],self.road,self.car,.01)
        self.snow_trail=[]
        for i in range(15):
            wedge=box('Imprint trailing the wheel',(-2.62+i*.25,0,-.002),(.19,.354,.015),
                m['track'],self.road,bevel=.004)
            self.snow_trail.append(wedge)

        box('Test bench background',(0,1.01,1.0),(6,.075,4),m['base'],self.samples,bevel=0)
        self.sample=[]
        for i,label in enumerate(('Plain sample','Siped sample')):
            owner=group(label)
            self.sample.append(self.make_sample(owner,m,bool(i)))

    def make_sample(self,owner,m,siped):
        rig=empty('Independent matched test lane',owner)
        block=empty('Rubber with equal projected area',owner,rig)
        box('Snow sample tray',(0,.055,-.116),(1.30,1.06,.10),m['press'],owner,rig,.013)
        box('Packed snow sample',(0,.055,-.033),(1.26,1.015,.103),m['snow'],owner,rig,.023)
        box('Force plate above rubber',(0,.035,.398),(.78,.62,.064),m['press'],owner,block,.020)
        cylinder('Press piston',(0,.08,.421),(0,.08,.737),.063,m['press'],owner,block,28,.010)
        box('Force marker',(.19,-.272,.396),(.12,.014,.029),m['brass'],owner,block,.005)
        active=[]
        ridges=[]
        if siped:
            box('Continuous tread block above the slits',(0,.007,.294),(.86,.60,.156),m['rubber'],owner,block,.017)
            for k in range(5):
                x=(k-2)*.173
                piece=box('Tread lamella with an exposed edge',(x,.007,.117),(.151,.596,.207),
                          m['rubber'],owner,block,.010)
                witness=tube('Biting edge witness',[(x+.080,-.305,.051),(x+.080,.235,.031)],
                             .008,m['accent'],owner,block)
                active.append((piece,witness))
                ridges.append((x+.092,self.snow_wedge(owner,rig,m['pile'])))
        else:
            box('Unsiped tread block',(0,.007,.195),(.86,.60,.363),m['rubber'],owner,block,.017)
            ridges.append((.45,self.snow_wedge(owner,rig,m['pile'])))
        return owner,rig,block,active,ridges

    def snow_wedge(self,owner,parent,mat):
        verts=[(x,y,z) for y in (-.20,.30) for x,z in ((-.026,0),(-.017,.071),(.086,0))]
        faces=((0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5))
        return surface('Snow compressed along a tread edge',verts,faces,mat,owner,parent)

    def apply(self,frame):
        shot,u=self.shot(frame)
        return_to_tire=shot==3 and u>=.90
        road=shot==0 or return_to_tire
        self.road.hide_render=not road
        self.samples.hide_render=road
        slide=0.
        pressure=0.
        if road:
            p=u if shot==0 else phase(u,.90,1.)*.29
            motion=1.-(1.-p)**2.07
            x=-1.87+2.91*motion
            self.car.location=(x,0,.496)
            self.wheel.rotation_euler.y=.30+2.91*motion/RADIUS
            for i,obj in enumerate(self.snow_trail):
                obj.hide_render=obj.location.x>x-.16
            focus=phase(p,.18,.85)
            self.view((x+.73,-2.98,1.45-.62*focus),(x+.04,0,.43-.27*focus),
                      53,mix(2.78,2.11,focus))
        else:
            macro=shot==1
            slide=.27*phase(u,.10,.62) if shot==3 else 0.
            pressure=phase(u,.12,.62) if shot==2 else phase(u,.10,.63) if macro else 1.
            if macro:
                self.view((.44,-3.1,1.58),(0,-.007,.235),53,2.42)
            else:
                self.view((.10,-4.9,2.05),(.045,0,.23),53,5.01)
            for idx,(owner,rig,block,parts,ridges) in enumerate(self.sample):
                owner.hide_render=road or (macro and idx==0)
                rig.location.x=0 if macro else (-.71,.71)[idx]
                block.location.x=slide-.105
                block.location.z=.196*(1-pressure)
                for j,(part,line) in enumerate(parts):
                    part.rotation_euler.y=-.064*pressure*math.sin((j+.5)*.58)
                    line.hide_render=pressure<.30
                for i,(offset,ridge) in enumerate(ridges):
                    buildup=phase(slide,.025,.26)
                    ridge.location=(block.location.x+offset,-.255,.018)
                    ridge.scale=(.44+.31*buildup,.92,.10+1.02*buildup)
                    ridge.hide_render=shot!=3 or buildup<.11
        for idx,(owner,rig,block,parts,ridges) in enumerate(self.sample):
            if road:
                owner.hide_render=True
        bpy.context.view_layer.update()
        return {'pressure':round(pressure,4),'slide':round(slide,4),'active':shot,
                'road':road,'points':{
                    'contact':self.project((self.car.location.x,-.13,.04)),
                    'sipe':self.project((-.027+slide + (0 if shot==1 else .71),-.305,.116+.196*(1-pressure))),
                    'plain':self.project((-.78+slide,-.22,.14)),
                    'siped':self.project((.64+slide,-.22,.14)),
                }}
