"""Overcast parade street and a rigid, matched crosswind demonstration."""

import math
import random

import bpy
from mathutils import Quaternion, Vector

from induction_mode_a_scene import finish_material
from mechanism_batch import ROOT, phase
from world import Mesh, Stage, area, box, cylinder, empty, group, in_group, material, mix, surface, tube


def oval(name,where,scale,mat,owner,parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=18,location=where)
    obj=bpy.context.object
    obj.name=name
    obj.scale=scale
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth=True
    return in_group(obj,owner,parent)


def gust_pose(frame,rope_cue):
    push=.59*phase(frame,0,47)+.41*phase(frame,48,rope_cue+17)
    return (Vector((-1.18+2.73*push+.12*math.sin(frame*.115)*push,
                    .12,7.48-.31*push+.05*math.sin(frame*.088))),.17*push,push)


def fixed_tether(a,b,length,points):
    chord=b-a
    axis=chord.normalized()
    down=Vector((0,-.68,-1))
    perpendicular=(down-axis*down.dot(axis)).normalized()
    curves=[math.sin(math.pi*j/(len(points)-1)) for j in range(len(points))]
    step=chord.length/(len(points)-1)
    slopes=[abs(y-x) for x,y in zip(curves,curves[1:])]
    low,high=0.,length
    for _ in range(15):
        mid=(low+high)*.5
        line_length=sum(math.hypot(step,mid*s) for s in slopes)
        if line_length<length:
            low=mid
        else:
            high=mid
    sag=(low+high)*.5
    for j,point in enumerate(points):
        point.co=(*(a.lerp(b,j/(len(points)-1))+perpendicular*sag*curves[j]),1.)
    return sum(math.hypot(step,sag*s) for s in slopes)


def sun_balloon(owner,m,scale=1.):
    root=empty('Orange sun balloon',owner)
    oval('Inflated orange envelope',(0,0,0),(2.45,1.14,2.37),m['fabric'],owner,root)
    for i in range(8):
        a=i*math.tau/8
        ray=oval('Rounded sun ray',(2.54*math.sin(a),0,2.49*math.cos(a)),
                 (.49,.61,.80),m['ray'],owner,root)
        ray.rotation_euler.y=a
    seam=[(2.444*math.sin(t),-.107,2.367*math.cos(t))
          for t in (i*math.tau/96 for i in range(97))]
    tube('Welded seam around the balloon',seam,.012,m['stitch'],owner,root)
    for x in (-.62,.62):
        oval('Warm ivory eye',(x,-1.093,.38),(.245,.061,.342),m['ivory'],owner,root)
        oval('Ink pupil',(x+.052,-1.152,.367),(.119,.032,.205),m['ink'],owner,root)
        oval('Eye highlight',(x+.018,-1.181,.434),(.043,.011,.053),m['ivory'],owner,root)
        oval('Orange cheek',(1.16*x/.62,-1.006,-.20),(.254,.052,.117),m['cheek'],owner,root)
    smile=[]
    for i in range(21):
        x=-.66+.066*i
        z=-.66+.32*(x/.66)**2
        smile.append((x,-1.154*math.sqrt(1-(x/2.45)**2-(z/2.37)**2)-.024,z))
    tube('Wide illustrated smile',smile,.044,m['ink'],owner,root)
    root.scale=(scale,)*3
    return root


def street(owner,m):
    box('Rain-darkened asphalt',(0,52,-.118),(14.5,237,.23),m['road'],owner,bevel=.019)
    detail=Mesh()
    for y in range(-13,55,4):
        box('Dull centerline marking',(0,y,.008),(.105,1.68,.013),m['paint'],owner,bevel=.002)
    for sign in (-1,1):
        box('Continuous pale stone curb',(sign*5.43,52,-.018),(.29,158,.278),m['stone'],owner,bevel=.025)
        box('Rain-dark sidewalk',(sign*7.08,52,-.006),(3.26,158,.24),m['pave'],owner,bevel=.020)
        for index,y in enumerate(range(-9,54,7)):
            height=16.8+(index*11+sign*7)%12
            x=sign*(9.50+.17*(index%3))
            box('Manhattan masonry block',(x,y,height*.5),(4.88,6.75,height),
                m['walls'][(index+int(sign>0))%len(m['walls'])],owner,bevel=.047)
            front=x-sign*2.443
            glass=front-sign*.024
            for f in range(1,int(height/2.30)):
                z=1.04+2.28*f
                for k in (-1,0,1):
                    dy=y+k*1.9
                    detail.face([(front-.010*sign,dy+a,z+b) for a,b in
                                 ((-.68,-.82),(.68,-.82),(.68,.80),(-.68,.80))],m['trim'])
                    detail.face([(glass,dy+a,z+b) for a,b in
                                 ((-.555,-.70),(.555,-.70),(.555,.674),(-.555,.674))],m['windows'])
            for floor in (1.05,height-1.03):
                box('Stone façade course',(front-.07*sign,y,floor),(.17,6.78,.18),
                    m['stone'],owner,bevel=.017)
    detail.object('Recess trim and city windows',owner)
    for x,y in ((5.38,-4.0),(-5.15,5.9),(4.78,10.6)):
        tube('Dark streetlight',[(x,y,.10),(x,y,5.28),(x-.4*math.copysign(1,x),y,5.67),
                                (x-.99*math.copysign(1,x),y,5.67)],.053,m['metal'],owner)
        box('Lamp head',(x-1.11*math.copysign(1,x),y,5.62),(.52,.26,.16),m['metal'],owner,bevel=.041)
    for x in (-4.72,4.72):
        for y in (-3.60,-1.45,.70,2.85,5.0):
            for end in (-.94,.94):
                tube('Barricade leg',[(x-.28,y+end,.04),(x,y+end,.48),(x,y+end,1.03)],.032,m['rail'],owner)
            for z in (.35,1.0):
                tube('Galvanized crowd barrier',[(x,y-.94,z),(x,y+.94,z)],.028,m['rail'],owner)
            for j in range(6):
                yy=y-.76+j*.30
                tube('Barrier upright',[(x,yy,.35),(x,yy,1.0)],.020,m['rail'],owner)


def rig_technician(owner):
    names='Motion LAB | Field technician'
    blend=ROOT/'deliverables/motion-lab-field-technician/field-technician.blend'
    with bpy.data.libraries.load(str(blend)) as (_,target):
        target.collections=[names]
    cast=target.collections[0]
    owner.children.link(cast)
    rig=cast.objects['Technician armature']
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    pose={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    rig.animation_data_clear()
    for b in rig.pose.bones:
        b.matrix_basis=pose[b.name]
    pivot=empty('Technician ground placement',owner)
    rig.parent=pivot
    for obj in cast.objects:
        if obj.type=='MESH' and obj.data.shape_keys:
            obj.data.shape_keys.animation_data_clear()
    return pivot,rig


class ParadeStage(Stage):
    def __init__(self,plan):
        super().__init__(plan,(.37,.51,.65))
        self.outside=group('Overcast parade street')
        self.airborne=group('Flying balloon and working tethers')
        self.grounded=group('Balloon secured under a weighted net')
        self.outside.children.link(self.airborne)
        self.outside.children.link(self.grounded)
        for coll in (self.airborne,self.grounded):
            self.scene.collection.children.unlink(coll)
        self.bay=group('Neutral wind test bay')
        m={
            'fabric':material('Glossy orange coated balloon cloth','ec732d',.04,.39),
            'ray':material('Orange ray coating','fc9a37',.04,.47),
            'stitch':material('Weld around the nylon panels','ab562a',.02,.53),
            'cheek':material('Copper red balloon cheeks','c85b37',0,.49),
            'ivory':material('Warm eye detail','fff2c5',0,.44),
            'ink':material('Dark brown illustration','432a29',0,.50),
            'road':material('Wet charcoal asphalt','374550',.04,.40),
            'pave':material('Wet street concrete','7d8588',.03,.56),
            'paint':material('Faded lane paint','d1c393',0,.73),
            'stone':material('Cream grey stone trim','a39c90',.04,.67),
            'trim':material('Stone window mullions','6b645f',.03,.68),
            'windows':material('Blue window reflections','3e5462',.39,.25),
            'metal':material('Dark enamel street hardware','263442',.44,.44),
            'rail':material('Galvanized barrier','708189',.52,.39),
            'rope':material('Pale yellow braided line','dcc387',.02,.67),
            'sand':material('Canvas sandbag','8c704b',.02,.81),
            'test':material('Neutral blue-grey powder coat','64747c',.25,.42),
            'screen':material('Dark meter insert','223741',.10,.47),
            'paper':material('Wet beige paper scraps','d8cdb5',.0,.73),
            'walls':tuple(material('Weathered New York masonry',color,.03,.72)
                          for color in ('906b5d','a89480','706663','8f7e73','a08171','85736d')),
        }
        finish_material(m['fabric'],(.92,1.06),12,.10,(.35,.49))
        finish_material(m['road'],(.83,1.16),4.2,.17,(.29,.54))
        for mat in m['walls']:
            finish_material(mat,(.79,1.12),4,.19,(.59,.82))
        area('Large cloudy sky source',(-9,-9,20),(0,0,3.8),8400,14,(.72,.85,1),self.outside)
        area('Cool reflected building light',(8,3,15),(0,0,4),5900,10,(.78,.89,1),self.outside)
        area('Warm pavement bounce',(-4,-9,3.7),(0,0,4),850,8,(1,.86,.70),self.outside)
        street(self.outside,m)
        self.balloon=sun_balloon(self.airborne,m)
        self.e=plan['events']
        sockets=((-1.56,-.64,-1.53),(-.75,-.92,-2.13),(1.38,-.66,-1.78),
                 (-1.04,.77,-1.96),(1.16,.73,-1.86))
        posts=((-3.9,-2.65,.45),(-1.73,-3.30,.43),(3.28,-1.8,.42),(-3.3,2.65,.38),(3.15,2.56,.39))
        self.cables=[]
        poses=[gust_pose(f,self.e['ropes']) for f in range(plan['beats'][1]['stop'])]
        for i,(p,q) in enumerate(zip(posts,sockets,strict=True)):
            box('Low ballast block',(p[0],p[1],.19),(.63,.42,.38),m['metal'],self.airborne,bevel=.048)
            obj=tube(f'Tether line {i+1}',[(0,0,0)]*25,.037,m['rope'],self.airborne)
            start,socket=Vector(p),Vector(q)
            length=max((loc+Quaternion((0,1,0),angle)@socket-start).length
                       for loc,angle,_ in poses)+.005
            self.cables.append((start,socket,length,obj.data.splines[0].points))
        rng=random.Random(226)
        self.paper=[]
        for i in range(13):
            x,y=rng.uniform(-4.2,4.8),rng.uniform(-6.,.6)
            w,h=rng.uniform(.11,.33),rng.uniform(.09,.19)
            obj=surface('Light paper lifted by wind',((0,0,0),(w,0,.015),(w,h,.027),(0,h,0)),
                        ((0,1,2,3),),m['paper'],self.outside)
            self.paper.append((obj,x,y,rng.uniform(.16,.65),rng.uniform(0,math.tau)))
        self.technician,self.rig=rig_technician(self.outside)
        self.head=self.rig.pose.bones['Head']
        self.head_start=self.head.rotation_quaternion.copy()
        self.wind_pole=(-2.72,-4.97)
        x,y=self.wind_pole
        tube('Wind gauge mast',[(x,y,.05),(x,y,2.13)],.051,m['metal'],self.grounded)
        box('Wind gauge housing',(x,y-.06,1.49),(.32,.23,.25),m['test'],self.grounded,bevel=.035)
        box('Wind gauge display',(x,y-.185,1.49),(.24,.015,.149),m['screen'],self.grounded,bevel=.012)
        self.rotor=empty('Spinning wind gauge cups',self.grounded)
        self.rotor.location=(x,y,2.08)
        for i in range(3):
            a=i*math.tau/3
            v=Vector((.23*math.cos(a),.23*math.sin(a),0))
            tube('Rotor arm',[(0,0,0),v],.019,m['rail'],self.grounded,self.rotor)
            oval('Wind gauge cup',v,(.080,.061,.053),m['metal'],self.grounded,self.rotor)
        settled=sun_balloon(self.grounded,m)
        settled.location=(.20,.15,3.30)
        def net(phi,angle):
            width=math.cos(phi)**.68
            return (.20+3.43*width*math.cos(angle),.15+1.60*width*math.sin(angle),
                    .14+6.60*math.sin(phi))

        for j in range(12):
            start=j*math.tau/12
            points=[net(i*math.pi/108,start+.16*math.sin(i*math.pi/108)) for i in range(55)]
            x,y,z=points[0]
            tube('Net line attached to a canvas ballast',points,.025,m['rope'],self.grounded)
            oval('Canvas ballast on asphalt',(x,y,.10),(.25,.20,.11),m['sand'],self.grounded)
        for layer in (.24,.50,.74,1.0,1.23):
            loop=[net(layer+.016*math.cos(6*i*math.tau/96),i*math.tau/96) for i in range(97)]
            tube('Woven cross line of the ground net',loop,.024,m['rope'],self.grounded)
        # The balloon is fixed to the same measured load rail for both air speeds.
        area('Neutral overhead test bay panels',(0,-2.1,6.8),(0,0,2.3),790,6.0,(.94,.97,1),self.bay)
        area('Neutral reflector',(-3.9,-5,3.7),(0,0,2),250,4.0,(1,.96,.89),self.bay)
        box('Test bay floor',(0,0,-.10),(24,19,.20),m['test'],self.bay,bevel=.023)
        box('Satin wall of test bay',(0,2.1,3.0),(16,.28,6.3),m['test'],self.bay,bevel=.023)
        for x in (-2.1,0,2.1):
            box('Vertical seam in test bay wall',(x,1.944,2.6),(.037,.014,5.3),m['rail'],self.bay,bevel=.003)
        box('Base of the wind test fixture',(0,0,.53),(3.12,1.14,.13),m['metal'],self.bay,bevel=.047)
        box('Horizontal force transducer',(0,-.60,.54),(1.46,.14,.27),m['screen'],self.bay,bevel=.027)
        for x in (-.90,-.16,.72):
            tube('Rigid support that fixes the balloon position',[(x,.18,.58),(x*.79,0,1.74)],.037,m['rail'],self.bay)
        sample=sun_balloon(self.bay,m,scale=.43)
        sample.location=(.16,-.012,2.32)
        self.fan=cylinder('Airflow inlet',(-1.50,.04,2.20),(-1.36,.04,2.20),.41,m['metal'],self.bay,
                          sides=52,bevel=.045)
        for q in range(5):
            z=2.20+(q-2)*.104
            tube('Inlet grille', [(-1.349,-.356,z),(-1.349,.431,z)],.019,m['rail'],self.bay)
        self.tracers=[]
        tracer=material('Pale air direction tracers','8cebf0',0,.56,emission=.35)
        for i in range(9):
            obj=box('Air direction dash',(0,0,0),(.18,.018,.018),tracer,self.bay,bevel=.006)
            self.tracers.append(obj)

    def apply(self,frame):
        shot,u=self.shot(frame)
        e=self.e
        self.outside.hide_render=shot==2
        self.bay.hide_render=shot!=2
        self.airborne.hide_render=shot>=2
        self.grounded.hide_render=shot!=3
        position,tilt,push=gust_pose(frame,e['ropes'])
        self.balloon.location=position
        self.balloon.rotation_euler.y=tilt
        self.technician.location=(-3.26,-3.91,.016)
        self.technician.rotation_euler.z=math.radians(97)
        self.head.rotation_quaternion=self.head_start@Quaternion((1,0,0),-.12-.34*push)
        rewind=0.
        gauge_speed=0.
        if shot==3:
            self.technician.location=(-3.39,-4.93,.016)
            self.technician.rotation_euler.z=math.radians(91)
            self.head.rotation_quaternion=self.head_start@Quaternion((1,0,0),.13)
            self.rotor.rotation_euler.z=frame*.44
            rewind=phase(frame,e['gauge']-1,e['ground']-15)
            self.view(mix((-.08,-10.0,3.03),(4.25,-23.5,9.32),rewind),
                      mix((-2.90,-4.77,1.60),(.15,-.04,4.02),rewind),50,mix(4.3,13.25,rewind))
        elif shot==2:
            gauge_speed=mix(15,30,phase(frame,e['thirty'],e['thirty']+12))
            self.view((.2,-11.2,3.95),(.04,-.08,2.18),51,5.66)
            distance=.028*(frame-e['fifteen'])+.028*max(0,frame-e['thirty'])
            for i,obj in enumerate(self.tracers):
                s=(distance+(i//3)*.33+(i%3)*.12)%1
                obj.location=(-1.36+2.56*s,-.625,1.02+.085*(i%3))
                obj.hide_render=frame<e['fifteen'] or s<.08 or s>.93
                obj.scale.x=1.+(.19 if frame>=e['thirty'] else 0.)
        else:
            approach=phase(frame,self.plan['beats'][1]['frame']-11,e['drag']+40)
            self.view(mix((2.8,-24,10.8),(2.12,-19.25,9.45),approach),
                      mix((-.13+.49*push,-.25,5.44),(1.43,-.25,6.09),approach),48,mix(15.7,12.6,approach))
        for i,(obj,x,y,s,a) in enumerate(self.paper):
            ufilm=(frame*(.034+.054*s)+i*.137)%1
            obj.location=(x-2.6+7.1*ufilm,y+.41*math.sin(a+frame*.12),
                          .055+s*(.38+.34*math.sin(a+frame*.16)**2)*push)
            obj.rotation_euler=(.30+.70*math.sin(a+frame*.13),.30*math.sin(a+frame*.15),a+frame*.065)
            obj.hide_render=shot==2 or ufilm<.065 or ufilm>.94
        bpy.context.view_layer.update()
        span=rope_length=0.
        if shot<2:
            for i,(start,local,length,points) in enumerate(self.cables):
                far=self.balloon.matrix_world@local
                measured=fixed_tether(start,far,length,points)
                if i==0:
                    span=(far-start).length
                    rope_length=measured
        return {'active':shot,'balloon_x':round(self.balloon.location.x,5),
                'tether_span':round(span,5),'tether_length':round(rope_length,5),
                'lift_view':self.project(self.balloon.location),
                'force':round((gauge_speed/15)**2,5),'speed':round(gauge_speed,5),
                'pullback':round(rewind,5),'camera':list(self.camera.location)}
