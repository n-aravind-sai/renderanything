"""A closed snow track, two tread samples, and a matched braking demonstration."""

import math
import random

import bpy
from mathutils import Vector

from induction_mode_a_scene import finish_material
from mechanism_batch import ROOT, phase
from model_glove import ModelGlove
from tire_scene import RADIUS, TireStage, revolve
from world import Mesh, box, cylinder, empty, group, material, mix, surface, tube


START=-2.82
SPEED=2.19
DECEL=(.638,1.56)
AXLES=(0.,-3.00)
CHARACTER='Ultimate Modular Men Pack-glb/Hoodie Character.glb'


def tread_mesh(owner,root,mat,siped,skip_contact):
    mesh=Mesh()
    pitch=math.tau/36
    for k in range(36):
        if skip_contact and k in (17,18,19):
            continue
        for j in range(3):
            a=pitch*(k+.32*(j%2))
            y=-.192+.130*j
            segments=((.018,.120),) if not siped else ((.018,.049),(.057,.086),(.094,.120))
            for left,right in segments:
                coords=[(r*math.sin(a+t),y+w,r*math.cos(a+t)) for r in (.473,RADIUS)
                        for t,w in ((left,0),(right,0),(right+.010,.111),(left+.010,.111))]
                for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)):
                    mesh.face([coords[f] for f in face],mat)
    return mesh.object('Tread blocks with machined sipe gaps' if siped else 'Uncut tread blocks',owner,root)


def wheel(owner,parent,loc,m,siped=False,contact=False,alternate=False):
    root=empty('Wheel axle',owner,parent)
    root.location=loc
    revolve('Moulded tire carcass',[(-.220,.284),(-.253,.372),(-.247,.436),(-.210,.466),
                                  (-.183,.476),(.183,.476),(.210,.466),(.247,.436),
                                  (.253,.372),(.220,.284)],m['side'],owner,root)
    primary=tread_mesh(owner,root,m['tread'],siped,contact)
    secondary=tread_mesh(owner,root,m['tread'],not siped,contact) if alternate else None
    cylinder('Seat of forged wheel rim',(0,-.259,0),(0,.259,0),.282,m['rim'],owner,root,54,.020)
    cylinder('Recess behind spokes',(0,-.278,0),(0,-.247,0),.234,m['rubber'],owner,root,54,.011)
    cylinder('Wheel center cap',(0,-.294,0),(0,-.277,0),.073,m['rim'],owner,root,36,.009)
    for k in range(6):
        a=k*math.tau/6
        tube('Machined angular spoke',[(r*math.sin(a+.16*(r-.07)),y,r*math.cos(a+.16*(r-.07)))
             for r,y in ((.07,-.284),(.18,-.270),(.238,-.274))],.021,m['rim'],owner,root)
    return root,primary,secondary


def arch(owner,parent,x,y,m):
    mesh=Mesh()
    for j in range(38):
        a,b=j*math.pi/38,(j+1)*math.pi/38
        profile=[(x+r*math.cos(t),depth,.50+r*math.sin(t)) for depth in (y-.048,y+.058)
                 for r,t in ((.525,a),(.525,b),(.671,b),(.671,a))]
        for face in ((0,1,2,3),(4,7,6,5),(0,4,5,1),(3,2,6,7)):
            mesh.face([profile[i] for i in face],m['body'])
    mesh.object('Radius-matched wheel arch trim',owner,parent)


def build_car(owner,m):
    root=empty('Same car for both illustrated runs',owner)
    box('Chassis under the crossover',(-1.46,0,.80),(4.72,1.69,.57),m['trim'],owner,root,.096)
    box('Painted shoulder',(-1.50,0,1.036),(4.80,1.94,.29),m['body'],owner,root,.113)
    box('Central rocker and door skin',(-1.50,0,.587),(1.93,1.96,.53),m['body'],owner,root,.073)
    box('Front bumper panel',(.73,0,.57),(.43,1.90,.54),m['body'],owner,root,.099)
    box('Rear bumper panel',(-3.79,0,.55),(.46,1.90,.51),m['body'],owner,root,.087)
    box('Front grille inlet',(.947,-.01,.655),(.039,1.24,.15),m['trim'],owner,root,.016)
    box('Satin underside protection',(.951,0,.387),(.041,1.01,.063),m['rim'],owner,root,.018)
    outline=((-3.54,1.16),(-3.18,1.685),(-2.98,1.768),(-.965,1.768),(-.725,1.67),(-.215,1.16))
    v=[(x,s*(.874-.20*phase(z,1.16,1.77)),z) for s in (-1,1) for x,z in outline]
    faces=[tuple(range(6)),tuple(reversed(range(6,12)))]
    faces.extend((i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6))
    surface('Glazing and raked windscreen',v,faces,m['glass'],owner,root)
    box('Low painted roof',(-1.98,0,1.764),(2.13,1.41,.116),m['body'],owner,root,.051)
    for s in (-1,1):
        for ax in AXLES:
            arch(owner,root,ax,s*.993,m)
        for x in (-2.48,-1.55):
            pillar=box('Window pillar',(x,s*.799,1.445),(.123,.113,.580),m['body'],owner,root,.014)
            pillar.rotation_euler.x=s*.22
        for x in (-2.52,-1.37):
            box('Flush door handle',(x,s*.979,1.029),(.26,.036,.048),m['rim'],owner,root,.012)
        box('Rear brake lamp wrapping around shoulder',(-3.755,s*.965,1.091),(.33,.059,.106),m['lamp'],owner,root,.023)
        box('Glazed brake lamp at rear',(-3.930,s*.675,1.08),(.054,.43,.112),m['lamp'],owner,root,.027)
        box('Headlight lens',(.852,s*.814,1.075),(.197,.263,.103),m['headlamp'],owner,root,.022)
        box('Mirror mount',(-.633,s*.968,1.318),(.22,.268,.129),m['body'],owner,root,.036)
    tires=[wheel(owner,root,(x,y,.499),m,alternate=True) for x in AXLES for y in (-.91,.91)]
    return root,tires


def tread_sample(owner,m,x,siped):
    root=empty('Siped tread swatch' if siped else 'Plain tread swatch',owner)
    root.location=(x,.10,.147)
    box('Rubber backing', (0,0,.026),(.893,.765,.078),m['rubber'],owner,root,.036)
    for col in range(3):
        for row in range(3):
            cx=.273*(col-1)+(.024 if row%2 else -.024)
            y=.235*(row-1)
            pieces=((-.107,.107),) if not siped else ((-.107,-.046),(-.035,.026),(.037,.107))
            for a,b in pieces:
                lug=box('Rounded tread lug',((a+b)*.5+cx,y,.109),(b-a,.180,.108),m['tread'],owner,root,.009)
                lug.rotation_euler.z=.074*(col-1)
    return root


def press_progress(plan,frame):
    e=plan['events']
    return phase(frame,e['press']-6,e['press']+35),.27*phase(frame,e['pull']-4,e['pull']+63)


class TireModeAStage(TireStage):
    def __init__(self,plan):
        super().__init__(plan)
        self.road.hide_render=True
        self.glove=ModelGlove(ROOT/'assets/models'/CHARACTER)
        self.track=group('Closed winter braking track')
        self.bay=group('Trackside tread inspection bench')
        self.macro=group('Enlarged contact patch')
        road=self.track
        m=self.materials
        m.update({
            'trim':material('Graphite rocker trim','28343b',.35,.41),
            'glass':material('Cool passenger glazing','283f4d',.44,.17),
            'lamp':material('Red brake lamp','e74637',.17,.31,emission=.8),
            'headlamp':material('Frosted white headlamp','c5e1e4',.24,.26),
            'orange':material('Orange stop line','e47738',.06,.52),
            'blue':material('Blue starting line','5587a0',.07,.65),
            'tree':material('Distant spruce','344f5b',.0,.84),
        })
        for name,params in {
            'snow':((.89,1.12),15,.40,(.59,.84),(1.,1.,1.)),
            'body':((.94,1.09),5,.10,(.22,.34),(1.,1.,1.)),
            'tread':((.84,1.17),32,.25,(.49,.70),(1.,2.,1.)),
            'rubber':((.90,1.10),27,.16,(.46,.64),(1.,1.,1.)),
        }.items():
            finish_material(m[name],*params)
        for obj in self.lighting.objects:
            if obj.type=='LIGHT' and obj.name.startswith('Snowy'):
                obj.location=(-3.9,-4.0,6.25)
                obj.rotation_euler=(Vector((-.45,0,.48))-obj.location).to_track_quat('-Z','Y').to_euler()
                obj.data.size=5.8
                obj.data.energy=780
        box('Continuous winter snow field',(-1,4,-.148),(74,64,.25),m['snow'],road,bevel=.027)
        box('Packed snow lane',(-1.5,0,-.091),(29.0,9.4,.18),m['snow'],road,bevel=.043)
        box('Orange finish paint',(0,0,.002),(.104,5.57,.010),m['orange'],road,bevel=.004)
        box('Blue braking point',(START,0,.002),(.064,5.57,.010),m['blue'],road,bevel=.004)
        for y in (-2.87,2.87):
            tube('Outside marker pole',[(0,y,0),(0,y,.45)],.026,m['orange'],road)
            box('Orange target marker',(0,y,.476),(.135,.105,.10),m['orange'],road,bevel=.014)
        for x in range(-14,13,3):
            box('Snowbank fence post',(x,3.43,.33),(.071,.10,.71),m['press'],road,bevel=.014)
        box('Upper snowbank fence rail',(-1,3.43,.55),(26.11,.090,.059),m['press'],road,bevel=.008)
        box('Lower snowbank fence rail',(-1,3.43,.32),(26.11,.078,.052),m['press'],road,bevel=.008)
        rng=random.Random(712)
        terrain=Mesh()
        rows=[[(x,7.25+k*1.63,.63*math.sin(k*.49)**2*
                (.5+.28*math.cos(x*.49)+.15*math.sin(x*.87+k*.39))-.013)
               for x in range(-26,27)] for k in range(15)]
        for near,far in zip(rows,rows[1:]):
            for j in range(len(near)-1):
                terrain.face((near[j],near[j+1],far[j+1],far[j]),m['snow'])
        terrain.object('Snowy rises behind the safety fence',road)
        fringe=Mesh()
        for k in range(53):
            x=rng.uniform(-19,17)
            y=rng.uniform(5.5,15.7)
            h=rng.uniform(.8,2.67)
            r=rng.uniform(.13,.38)
            foot=.22 if y>9.7 else .08
            for layer in range(3):
                z=-foot+h*(.14+.22*layer)
                tip=z+h*.49
                span=r*(1.-.18*layer)
                for j in range(7):
                    a,b=math.tau*j/7,math.tau*(j+1)/7
                    fringe.face(((x+span*math.cos(a),y+span*math.sin(a),z),
                                 (x+span*math.cos(b),y+span*math.sin(b),z),(x+.045,y,tip)),m['tree'])
        fringe.object('Seeded winter spruces beyond the track',road)
        grains=Mesh()
        for k in range(1550):
            x,y=rng.uniform(-9,5),rng.uniform(-3.25,2.7)
            size=rng.uniform(.007,.030)
            if min(abs(x),abs(x-START))>.08:
                grains.face(((x-size,y-size,.002),(x+size,y-size*.71,.003),
                             (x+size*.18,y+size,.004+size*.43)),m['flake'])
        grains.object('Fine snowy surface flecks',road)
        self.vehicle,self.tires=build_car(road,m)
        # Two tire tracks sit just above the underlying lane, with distinct edges.
        self.tracks=[]
        for y in (-.91,.91):
            lane=box('Compressed track in the snow',(0,y,.004),(1,.35,.010),m['track'],road,bevel=.005)
            self.tracks.append(lane)

        box('Worktop in the trackside test bay',(0,.035,-.052),(3.22,1.84,.14),m['base'],self.bay,bevel=.041)
        box('Glass partition behind the worktop',(0,.97,.88),(5,.052,2.18),m['glass'],self.bay,bevel=.014)
        for x in (-1.22,0,1.22):
            box('Glass partition mullion',(x,.918,.91),(.047,.074,2.23),m['press'],self.bay,bevel=.009)
        self.swatches=[]
        for i,x in enumerate((-.55,.55)):
            box('Steel tread sample tray',(x,.10,.052),(.99,.91,.066),m['press'],self.bay,bevel=.022)
            self.swatches.append(tread_sample(self.bay,m,x,bool(i)))

        box('Packed snow beneath the close-up',(0,0,-.080),(13,11,.160),m['snow'],self.macro,bevel=.011)
        self.detail,_,_=wheel(self.macro,None,(0,0,.503),m,siped=True,contact=True)
        self.lamellae=[]
        for i in range(5):
            x=(i-2)*.046
            for y in (-.133,0.,.133):
                p=box('Exposed tread lamella',(x,y,-.473),(.040,.122,.059),m['tread'],self.macro,self.detail,.0055)
                mark=None
                if y<0:
                    mark=tube('Visible side of the opened slit',
                              [(0,0,-.015),(0,0,.014),(0,.026,.018)],.0026,
                              m['accent'],self.macro,p)
                    mark.location=(.018,-.062,-.006)
                self.lamellae.append((p,mark,x))

        self.road_eye=(-3.29,-15.11,4.61)
        self.road_at=(-1.67,-.15,.53)
        self.reference=self.plan['events']
        t=(SPEED-math.sqrt(SPEED*SPEED-2*DECEL[0]*-START))/DECEL[0]
        self.t_per_frame=t/max(1,self.reference['past']+5)

    def road_state(self,frame,shot):
        start=0 if shot==0 else self.reference['replay']+9
        t=max(0.,(frame-start)*self.t_per_frame)
        decel=DECEL[int(shot==4)]
        active=min(t,SPEED/decel)
        travel=SPEED*active-.5*decel*active*active
        speed=max(0.,SPEED-decel*active)
        return START+travel,travel,speed

    def apply(self,frame):
        shot,u=self.shot(frame)
        e=self.reference
        lane=shot in (0,4)
        self.track.hide_render=not lane
        self.bay.hide_render=shot!=1
        self.macro.hide_render=shot!=2
        self.samples.hide_render=shot!=3
        self.glove.hide()
        for owner,*_ in self.sample:
            owner.hide_render=shot!=3
        hand=None
        x=travel=speed=pressure=slide=0.
        if lane:
            x,travel,speed=self.road_state(frame,shot)
            self.vehicle.location.x=x
            for rotor,plain,siped in self.tires:
                # Reduced wheel rotation depicts modest longitudinal slip during braking.
                rotor.rotation_euler.y=(travel-.13*phase(travel,.10,2.7) if shot==0 else travel-.055*phase(travel,.10,2.7))/RADIUS
                plain.hide_render=shot!=0
                siped.hide_render=shot==0
            for lane_mark,y in zip(self.tracks,(-.91,.91),strict=True):
                lane_mark.location=(START+travel*.5-.13,y,.003)
                lane_mark.scale.x=max(.008,travel+.22)
            self.view(self.road_eye,self.road_at,47,9.24)
        elif shot==1:
            move=phase(u,0,.85)
            self.view(mix((.94,-3.65,2.42),(.25,-3.05,2.42),move),(.00,.03,.165),52,mix(4.32,3.98,move))
            turn=phase(frame,e['cuts']-13,e['cuts']+25)
            sample=self.swatches[1]
            sample.rotation_euler.x=.40*turn
            sample.rotation_euler.z=-.12*turn
            sample.location.z=.147+.378*math.sin(.40*turn)
            trace=phase(frame,e['grooves']-23,e['grooves']+3)
            press=trace*(1-phase(frame,e['grooves']+23,e['grooves']+44))
            pinch=phase(frame,e['cuts']-30,e['cuts']-14)*(1-phase(frame,e['cuts']+25,e['cuts']+38))
            if press>.03:
                tip=(-.444+1.38*(1-press),-.152+.20*phase(frame,e['grooves'],e['grooves']+22),
                     .296+.14*(1-press))
                hand=('press',(tip[0]+.306,tip[1]-.088,tip[2]+.076),tip)
            elif pinch>.03:
                bpy.context.view_layer.update()
                tip=sample.matrix_world @ Vector((.360,-.205,.170))
                tip.x+=.90*(1-pinch)
                tip.z+=.07*(1-pinch)
                hand=('pinch',(tip.x+.276,tip.y-.100,tip.z+.064),tip)
        elif shot==2:
            overview=phase(frame,self.plan['beats'][2]['frame'],e['contact']+13)
            pressure=phase(frame,e['flex']-13,e['flex']+24)
            eye=mix((1.18,-2.50,1.44),(1.38,-1.30,.25),overview)
            aim=mix((.045,-.07,.48),(.065,-.10,.095),overview)
            self.view(mix(aim,eye,1.8),aim,51,mix(2.65,.81,overview))
            for part,mark,offset in self.lamellae:
                shift=offset*.33*pressure
                part.location.x=offset+shift
                part.rotation_euler.y=-.13*pressure
                if mark is not None:
                    mark.scale.z=.01+.99*phase(pressure,.27,.92)
                    mark.hide_render=pressure<.27
        else:
            pressure,slide=press_progress(self.plan,frame)
            forward=phase(frame,e['press']-2,e['edges']+29)
            self.view((.10,-4.9,2.06),(.022,0,.25),53,mix(5.22,5.03,forward))
            for idx,(owner,rig,block,parts,ridges) in enumerate(self.sample):
                rig.location.x=(-.71,.71)[idx]
                block.location.x=slide-.139
                block.location.z=.196*(1-pressure)
                for j,(part,line) in enumerate(parts):
                    part.rotation_euler.y=-.060*pressure*math.sin((j+.5)*.58)
                    line.hide_render=pressure<.41
                for offset,ridge in ridges:
                    build=phase(slide,.020,.26)
                    ridge.location=(block.location.x+offset,-.257,.018)
                    ridge.scale=(.44+.31*build,.92,.10+1.02*build)
                    ridge.hide_render=build<.09
        if hand:
            self.glove.pose(*hand)
        bpy.context.view_layer.update()
        out={'active':shot,'travel':round(travel,6),'front_x':round(x,6),'speed':round(speed,6),
             'pressure':round(pressure,5),'slide':round(slide,5),
             'eye':list(self.camera.location),'angle':list(self.camera.rotation_euler),
             'scale':self.camera.data.ortho_scale,'points':{
                 'target':self.project((0,-1.58,.023)),
                 'wheel':self.project((x,-.97,.50)),
                 'sipe':self.project((.054,-.198,.034)),
                 'sample':self.project((.54,.05,.31))}}
        if hand:
            kind,_,tip=hand
            out['model_glove']={'action':kind,'tip':self.project(tip)}
        return out
