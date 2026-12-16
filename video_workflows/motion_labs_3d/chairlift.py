"""A detachable chair and its slow route through a snowy return terminal."""
import math
import random

import bpy
from mathutils import Vector

from world import Mesh, Stage, area, box, clamp, cylinder, ease, empty, fade, group, material, mix, ring, surface, tube


R = 1.62
TURN = math.pi * R
ENTRY = -4.65
CLAMP = TURN + 5.23
BOARD = TURN + .76
Z = 3.66


def grip_view(x,y,z,releasing):
    """Look past the end of the cable so its silhouette clears the moving jaw."""
    if releasing:
        return ((x-.81,y+1.81,z+.23),(x-.05,y,z+.025),44.)
    return ((x+.83,y-1.87,z-.23),(x+.10,y,z-.015),41.)


def route(s, offset=0):
    r = R+offset
    if s < 0:
        return (-r,-s,Z+.137*max(0,-s-6.7)), math.pi
    if s <= TURN:
        a = s/R
        return (-r*math.cos(a),-r*math.sin(a),Z), math.pi+a
    y = s-TURN
    return (r,y,Z+.137*max(0,y-6.7)), 0.


def carrier(s):
    off = .21*ease((s-ENTRY)/.70)*(1-ease((s-(CLAMP-.75))/.70))
    return route(s,off)


def origin(s, offset=(0,0,0), carrier_path=True):
    (x,y,z), a = carrier(s) if carrier_path else route(s)
    u,v,w = offset
    return (x+u*math.cos(a)-v*math.sin(a), y+u*math.sin(a)+v*math.cos(a), z+w)


def section(start, end, spacing):
    n = max(1, math.ceil((end-start)/spacing))
    return [mix(start,end,i/n) for i in range(n+1)]


def palette():
    return {
        'snow': material('Snow in blue daylight','e0e7e8',.02,.88,('c2d2d9','e9edf0',8,.09)),
        'snow_light': material('Wind polished snow','f1eee5',0,.71),
        'ice': material('Packed ski tracks','b4ccd7',.04,.47),
        'far': material('Hazy alpine slopes','9db4c9',.04,.88,emission=.20),
        'rock': material('Exposed granite','5f6c73',.05,.84,('515f64','83919a',4,.22)),
        'tree': material('Spruce needles','3b565a',.03,.85),
        'trunk': material('Spruce bark','574c45',0,.84),
        'roof': material('Midnight blue roof sheets','263945',.35,.29),
        'steel': material('Galvanised steel','b1c1c3',.64,.30),
        'rail': material('Machined guide steel','7c969b',.70,.24),
        'charcoal': material('Iron frame','333f44',.40,.47),
        'rope': material('Haul rope','48545b',.67,.36),
        'rope_glint': material('Outer wires','839399',.69,.40),
        'rubber': material('Grooved conveyor rubber','252b30',.07,.61),
        'orange': material('Amber orange chair panels','cd642d',.24,.34),
        'cushion': material('Charcoal seat upholstery','36454c',.03,.70),
        'gold': material('Grip lever and spring','d7a448',.54,.34),
        'teal': material('Teal ski tops','427e89',.22,.36),
        'wood': material('Terminal larch timber','87684d',0,.63,('6f563e','a3825f',8,.10)),
        'light': material('Warm terminal luminaires','ecddae',.08,.32,emission=2.1),
    }


def landscape(owner,m):
    rng = random.Random(114)
    vertices, faces, mats = [],[],[]
    n = 49
    for j in range(n):
        for i in range(n):
            x, y = -37+i*1.65, -23+j*1.75
            outside = ease((abs(x)-4.8)/11)
            h = max(0,y-8)*.115 + outside*(.40+2.4*math.sin(x*.115 + y*.13)**2)
            h += rng.uniform(-.20,.22)*outside-.19
            vertices.append((x,y,h))
    for j in range(n-1):
        for i in range(n-1):
            k = j*n+i
            faces.extend(((k,k+1,k+n),(k+1,k+n+1,k+n)))
            mats.extend((int(rng.random()<.10),0))
    ground = surface('Tracked snowy slope',vertices,faces,m['snow'],owner)
    ground.data.materials.append(m['snow_light'])
    for p,k in zip(ground.data.polygons,mats):
        p.material_index = k
        p.use_smooth = True
    ridge = Mesh()
    for side in (-1,1):
        for j in range(4):
            y = side*(31+j*20)
            for i in range(14):
                x = -69+i*12+rng.uniform(-3,3)
                z = 8.1+j*3.3+rng.uniform(-2.8,8.9)
                a,b,c = (x-13,y-1,0),(x+16,y+3,0),(x,y,z)
                d = (x+3,y-side*10,z*.28)
                s0,s1,s2=mix(a,c,.58),mix(d,c,.61),mix(b,c,.52)
                # A shared snowline gives every point on the slope exactly one surface.
                ridge.face((a,d,s1,s0),m['far'])
                ridge.face((d,b,s2,s1),m['rock'] if j == 0 else m['far'])
                ridge.face((s0,s1,c),m['snow_light'])
                ridge.face((s1,s2,c),m['snow'])
    ridge.object('Layered granite and snow ridgeline',owner)
    trees = Mesh()
    for i in range(133):
        x = rng.choice((-1,1))*rng.uniform(5.1,38)
        y = rng.uniform(-24,39)
        base = max(0,y-8)*.115+ease((abs(x)-4.8)/11)*(.40+2.4*math.sin(x*.115+y*.13)**2)-.18
        h = rng.uniform(1.25,4.1)
        trees.rod((x,y,base),(x,y,base+h*.97),h*.027,m['trunk'],tip=h*.009,sides=6)
        for j in range(5):
            q=j/5
            z=base+h*(.22+.13*j)
            w=h*(.29-.18*q)
            trees.rod((x,y,z),(x,y,z+h*.32),w,m['tree'],tip=.012,sides=7)
            trees.rod((x-.014,y,z+h*.075),(x,y,z+h*.35),w*.67,m['snow'],tip=.004,sides=7)
    trees.object('Snow-laden spruce stand',owner)
    snowdetail = Mesh()
    for i in range(75):
        x = rng.uniform(-5.3,5.3)
        y = rng.uniform(-9.5,16.5)
        if abs(x) < 3.3 and -3<y<5:
            continue
        z=max(0,y-8)*.115-.187
        w = rng.uniform(.025,.17)
        snowdetail.face(((x-w,y,z),(x+w,y,z+.012),(x,y+w*.8,z+.025)),m['ice'])
    snowdetail.object('Blue packed snow flecks',owner)


class Chair:
    def __init__(self, name, owner, m, grip_type=None):
        self.root = empty(name,owner)
        b = Mesh()
        b.rod((.13,0,-.115),(.21,0,-.80),.041,m['rail'],sides=14)
        b.rod((.21,0,-.80),(0,-.12,-2.14),.042,m['steel'],sides=14)
        b.rod((0,-.12,-2.14),(0,-.19,-2.63),.037,m['steel'],sides=14)
        b.rod((0,-.19,-2.64),(0,-.19,-2.88),.043,m['rail'],sides=14)
        b.rod((-.77,-.19,-2.67),(.77,-.19,-2.67),.038,m['rail'],sides=14)
        for x in (-.77,.77):
            b.rod((x,-.16,-2.64),(x,-.20,-3.06),.035,m['steel'],sides=14)
            b.rod((x,-.20,-3.06),(x,.29,-3.06),.032,m['steel'],sides=14)
            b.rod((x,-.16,-2.65),(x,.13,-2.69),.032,m['rail'],sides=14)
            b.rod((x,.13,-2.69),(x,.29,-2.87),.032,m['rail'],sides=14)
        b.object('Chair tubular frame and hanger',owner,self.root)
        box('Molded chair back',(0,-.175,-2.855),(1.49,.106,.394),m['charcoal'],owner,self.root,.044)
        box('Back pad',(0,-.114,-2.845),(1.42,.063,.337),m['cushion'],owner,self.root,.025)
        box('Seat pan',(0,.045,-3.036),(1.52,.490,.092),m['charcoal'],owner,self.root,.028)
        box('Seat cushion',(0,.055,-2.978),(1.44,.441,.068),m['cushion'],owner,self.root,.019)
        for x in (-.77,.77):
            box('Orange side panel',(x,.025,-2.892),(.084,.48,.256),m['orange'],owner,self.root,.040)
        for i in range(3):
            box('Seat stitching',(-.375+i*.375,.054,-2.943),(.006,.379,.004),m['rail'],owner,self.root,.001)
        self.grip=grip_type(self.root,owner,m) if grip_type else None
        if self.grip is None:
            self.jaw = empty('Moving jaw pivot',owner,self.root)
            self.jaw.location = (.192,0,.115)
            self.lever = empty('Grip operating lever',owner,self.root)
            self.lever.location = (.18,0,.13)
            box('Fixed grip casting',(.145,0,.092),(.33,.206,.123),m['rail'],owner,self.root,.023)
            box('Fixed jaw horizontal lip',(-.035,0,.014),(.094,.149,.095),m['rail'],owner,self.root,.014)
            box('Fixed jaw cable seat',(.035,0,.071),(.101,.151,.063),m['steel'],owner,self.root,.015)
            box('Moving jaw arm',(-.105,0,-.094),(.159,.16,.105),m['gold'],owner,self.jaw,.017)
            box('Moving jaw cable seat',(-.150,0,-.177),(.112,.148,.063),m['gold'],owner,self.jaw,.016)
            cylinder('Grip pivot pin',(.184,-.114,.114),(.184,.114,.114),.035,m['charcoal'],owner,self.root)
            box('Lever arm',(.128,0,.061),(.254,.073,.052),m['gold'],owner,self.lever,.013)
            cylinder('Operating roller',(.254,-.054,.062),(.254,.054,.062),.042,m['charcoal'],owner,self.lever,24,.004)
            tube('Grip return coil',[(.27+i*.00213,.053*math.sin(i*.46),.078+.053*math.cos(i*.46))
                 for i in range(85)],.007,m['gold'],owner,self.root)
        box('Conveyor contact plate',(.02,0,.203),(.24,.36,.039),m['steel'],owner,self.root,.008)
        for x in (-.246,.246):
            for y in (-.111,.111):
                cylinder('Support roller',(x-.037,y,-.077),(x+.037,y,-.077),.071,m['rubber'],owner,self.root,24,.004)
                cylinder('Roller hub',(x-.040,y,-.077),(x+.040,y,-.077),.032,m['steel'],owner,self.root,18)

    def apply(self,s):
        p,yaw=carrier(s)
        self.root.location=p
        self.root.rotation_euler.z=yaw
        opening=ease((s-ENTRY)/.52)*(1-ease((s-(CLAMP-.32))/.52))
        if self.grip:
            self.grip.set_open(opening)
        else:
            self.jaw.rotation_euler.y=-.77*opening
            self.lever.rotation_euler.y=.52*opening


def terminal(steel, housing, m):
    base = Mesh()
    base.box((0,.5,-.12),(3.70,4.30,.13),m['rock'])
    base.box((0,.25,.021),(3.69,3.96,.063),m['ice'])
    base.box((R+.21,1.45,.083),(.84,1.26,.023),m['snow_light'])
    base.box((0,-2.24,3.65),(.24,.22,.34),m['charcoal'])
    for x in (-3.35,3.35):
        for y in (-2.77,.58,4.6):
            base.box((x,y,.14),(.22,.25,.20),m['rock'])
            base.box((x,y,1.96),(.10,.14,1.78),m['wood'])
            base.box((x,y,3.62),(.22,.16,.27),m['charcoal'])
    for x in (-.97,.85):
        for y in (.21,1.58,2.95):
            base.box((x,y,.541),(.037,.037,.49),m['rail'])
        base.box((x,1.58,1.019),(.033,1.42,.032),m['steel'])
    base.object('Station frame, platform and loading lane',steel)
    panels=[]
    for x in (-3.35,3.35):
        panels.append(box('Roof shoulder beam',(x,.63,4.032),(.176,7.96,.218),m['steel'],housing,bevel=.012))
    for y in (-2.71,.40,3.18):
        panels.append(box('Roof cross beam',(0,y,4.02),(6.84,.202,.222),m['roof'],housing,bevel=.012))
    for side in (-1,1):
        for j in range(13):
            y=-3.12+j*.601
            obj=box('Standing seam canopy',(side*1.738,y,4.31),(3.56,.614,.143),
                    m['roof'],housing,bevel=.05)
            obj.rotation_euler.y=side*.125
            panels.append(obj)
        panels.append(box('Eave apron',(side*3.46,.485,4.013),(.14,7.82,.36),m['roof'],housing,bevel=.038))
        panels.append(box('Pale eave trim',(side*3.545,.485,3.871),(.051,7.78,.061),m['steel'],housing,bevel=.009))
    panels.append(box('Front lintel',(0,4.104,4.151),(6.887,.16,.237),m['roof'],housing,bevel=.05))
    panels.append(box('Terminal rear screening',(0,-3.454,3.336),(6.76,.15,1.39),m['roof'],housing,bevel=.042))
    for x in (-2.95,2.95):
        box('Terminal lamp housing',(x,.7,3.692),(.198,1.98,.075),m['charcoal'],steel,bevel=.014)
        box('Warm boarding light',(x,.7,3.646),(.120,1.38,.022),m['light'],steel,bevel=.006)
    return panels


class ChairliftStage(Stage):
    def __init__(self,plan,grip_type=None):
        super().__init__(plan,(.52,.68,.84))
        terrain,structure,housing,rig=[group(v) for v in ('Snow landscape','Terminal frame','Removable canopy','Ropeway equipment')]
        self.m = m = palette()
        landscape(terrain,m)
        self.panels=terminal(structure,housing,m)
        self.cover_mats=[m['roof'],m['steel'].copy()]
        for p in self.panels:
            if p.data.materials[0] == m['steel']:
                p.data.materials[0] = self.cover_mats[1]
        for side in (-1,1):
            x=side*R
            for y in (15.9,29.7,43.8):
                z=Z+.137*(y-6.7)
                cylinder('Lift tower',(0,y,z-4.8),(0,y,z+.48),.174,m['rail'],structure, sides=18)
                cylinder('Crosshead',(-2.18,y,z+.35),(2.18,y,z+.35),.093,m['rail'],structure,sides=18)
                for delta in (-.84,-.51,-.185,.185,.51,.84):
                    cylinder('Line support sheave',(x-.115,y+delta,z-.144),(x+.115,y+delta,z-.144),
                             .108,m['rubber'],structure,sides=16)
        line=section(-51,TURN+52,.18)
        tube('Continuous haul cable',[route(s)[0] for s in line],.041,m['rope'],rig)
        self.strand=tube('Moving outer wire along uphill cable',[(R,0,Z),(R,1,Z)],.009,m['rope_glint'],rig)
        spline=self.strand.data.splines[0]
        self.sample=section(-10,TURN+17,.042)
        spline.points.add(len(self.sample)-2)
        self.bull=cylinder('Return bullwheel',(0,0,Z-.160),(0,0,Z+.062),R-.045,m['rubber'],rig,sides=90)
        ring('Return sheave steel rim',R-.21,R-.062,Z-.035,Z+.075,m['rail'],rig,None,96)
        spokes=Mesh()
        for i in range(8):
            a=i*math.tau/8
            spokes.rod((0,0,Z-.17),(1.43*math.cos(a),1.43*math.sin(a),Z-.17),.050,m['steel'],sides=10)
        self.spokes=spokes.object('Turning bullwheel spokes',rig)
        self.near_rail=m['rail'].copy()
        self.near_rail.name='Near support rail for the closing cutaway'
        self.near_rail_objects=[]
        for x in (-.246,.246):
            p=section(ENTRY-.8,CLAMP+.55,.1)
            for d in (-.034,.034):
                rail=tube('Carrier support rails',[origin(s,(x+d,0,-.160)) for s in p],.034,
                          self.near_rail if x>0 else m['rail'],rig)
                if x>0:
                    self.near_rail_objects.append(rail)
        if grip_type:
            for a,b in ((ENTRY-.29,ENTRY+.78),(CLAMP-.68,CLAMP+.30)):
                tube('Operating rail above the lever roller',
                     [origin(s,grip_type.cam_contact(ease((s-ENTRY)/.52)*
                             (1-ease((s-(CLAMP-.32))/.52)))) for s in section(a,b,.023)],.024,m['rail'],rig)
        else:
            for a,b in ((ENTRY-.03,ENTRY+.75),(CLAMP-.65,CLAMP+.3)):
                tube('Grip operating cam rail', [origin(s,(.46,0,.295-.178*ease((s-a)/(b-a))))
                       for s in section(a,b,.036)],.032,m['gold'],rig)
        self.tires=[]
        for s in section(ENTRY+.10,CLAMP-.13,.345):
            (x,y,z),raw=carrier(s)
            ax=Vector((math.cos(raw),math.sin(raw),0))
            center=Vector((x,y,z+.390))
            root=empty('Conveyor drive tire pivot',rig)
            root.location=center
            root.rotation_euler.z=raw
            cylinder('Rubber conveyor tire',(-.083,0,0),(.083,0,0),.163,m['rubber'],rig,root,24,.007)
            cylinder('Machined tire hub',(-.095,0,0),(.096,0,0),.071,m['rail'],rig,root,20,.006)
            box('Visible wheel rotation mark',(0,0,-.162),(.151,.018,.010),m['steel'],rig,root,.004)
            cylinder('Conveyor axle support',center+ax*.080,center+ax*.34,.019,m['rail'],rig,sides=12)
            speed=.68+2.84*max(ease((ENTRY+2.45-s)/2.4),ease((s-(CLAMP-2.9))/2.88))
            self.tires.append((root,speed))
        self.chair=Chair('Tracked orange chair',rig,m,grip_type)
        self.other=Chair('Following chair',rig,m,grip_type)
        self.third=Chair('Uphill line chair',rig,m,grip_type)
        self.skis=[]
        for j in (-1,1):
            ski=empty('Skier prop anchor',rig)
            box('Teal downhill ski',(0,.067,-.043),(.078,1.39,.022),m['teal'],rig,ski,.014)
            box('Raised ski tip',(0,.76,-.028),(.073,.15,.022),m['teal'],rig,ski,.014).rotation_euler.x=.17
            box('Binding',(0,0,-.022),(.076,.238,.031),m['charcoal'],rig,ski,.008)
            self.skis.append(ski)
        self.channels = self.pick_cues()
        sun = bpy.data.lights.new('Winter sun','SUN')
        sun.energy,sun.angle,sun.color=2.9,.13,(1.,.88,.73)
        obj=bpy.data.objects.new('Winter sun',sun)
        self.lighting.objects.link(obj)
        obj.rotation_euler=(.41,-.52,-.83)
        area('Blue mountain fill',(2.5,9,8),(0,0,2.0),910,10,(.57,.74,1.),self.lighting)
        area('Boarding bounce',(4.2,3.0,4.45),(0,0,1.6),570,4.5,(.86,.94,1.),self.lighting)
        area('Warm overhead bounce',(0,-1,4.4),(0,1,1.6),225,3.5,(1.,.83,.6),self.lighting)

    def pick_cues(self):
        edges=[b['frame'] for b in self.plan['beats']]+[self.plan['count']]
        return edges

    def skier(self,s,b,u):
        chair_x,chair_y,top=carrier(s)[0]
        anchor=R+.21
        fixed_y=1.09
        settle=ease((s-(BOARD-.44))/.47)
        load=ease((s-(BOARD-.05))/.29)
        seated=ease((s-(BOARD-.28))/.43)
        shifted=ease((s-(BOARD-.63))/.66)
        if b < 2:
            seated=settle=load=shifted=0.
        z = top-Z
        waist_y=mix(fixed_y-.014,chair_y+.028,settle)
        waist_z=mix(.992,.805+z,seated)
        knee_y=mix(fixed_y+.065,chair_y+.29,shifted)
        knee_z=mix(.583,.601+z,seated)
        feet_y=mix(fixed_y,chair_y+.515,load)
        feet_z=mix(.154,.187+z,load)
        return {
            'hip':(mix(anchor,chair_x,load),waist_y,waist_z),
            'shoulder':(mix(anchor,chair_x,load),waist_y+.032-.039*settle,waist_z+.39),
            'chin':(mix(anchor,chair_x,load),waist_y+.099-.039*settle,waist_z+.486),
            'head':(mix(anchor,chair_x,load),waist_y+.063-.056*settle,waist_z+.596),
            'kneeLeft':(mix(anchor,chair_x,load)-.125,knee_y,knee_z),
            'kneeRight':(mix(anchor,chair_x,load)+.125,knee_y+.015,knee_z),
            'bootLeft':(mix(anchor,chair_x,load)-.122,feet_y,feet_z),
            'bootRight':(mix(anchor,chair_x,load)+.122,feet_y+.026,feet_z),
            'hand':(mix(anchor,chair_x,load)+.205,waist_y+.195,waist_z-.055+.075*seated),
        }

    def apply(self,frame):
        b,u=self.shot(frame)
        t=self.seconds(frame)
        path=((-10.,-4.48),(-4.48,-1.10),(-1.10,BOARD+.30),
              (BOARD+.30,CLAMP-.25),(CLAMP-.25,TURN+11.57),(TURN+11.57,TURN+32.5))
        f=(u if b in (1,5) else 1-(1-u)**1.47 if b==0 else u**1.72 if b==3 else u)
        s=mix(*path[b],f)
        if b==1:
            s=(mix(-4.48,-4.115,u/.75) if u<.75 else mix(-4.115,-1.10,(u-.75)/.25))
        if b==4:
            s=(mix(CLAMP-.25,CLAMP+.20,u/.51) if u<.51 else mix(CLAMP+.20,TURN+11.57,(u-.51)/.49))
        self.chair.apply(s)
        other = (s-19 if b < 4 else mix(TURN-.48,TURN+2.2,u) if b == 5 else -7+u*3.6)
        self.other.apply(other)
        self.third.apply(mix(-25,-10,u) if b==5 else min(60,s+22.0))
        for tire,speed in self.tires:
            tire.rotation_euler.x=t*speed/.163
        for point,p in zip(self.strand.data.splines[0].points,self.sample):
            pos,yaw=route(p)
            w=(p-t*3.8)*45
            d=.034*math.cos(w)
            point.co=(pos[0]+math.cos(yaw)*d,pos[1]+math.sin(yaw)*d,pos[2]+.034*math.sin(w),1)
        self.spokes.rotation_euler.z=-t*3.8/R
        coat = 1-ease((u-.01)/.29) if b==1 else ease((u-.73)/.20) if b==5 else float(b==0)
        for mat in self.cover_mats:
            fade(mat,coat)
        for p in self.panels:
            p.hide_render=coat<.018
        rail_visibility=0. if b==4 else ease(u/.21) if b==5 else 1.
        fade(self.near_rail,rail_visibility)
        for rail in self.near_rail_objects:
            rail.hide_render=rail_visibility<.02

        x,y,z=carrier(s)[0]
        wide=(5.9,15.,5.85),(-1.06,9.,2.35),33.
        approach=(4.96,10.30,5.15),(-.92,4.73,2.18),39.
        if b == 0:
            blend=ease(u*.74)
            self.view(*(mix(a,c,blend) for a,c in zip(wide,approach)))
        elif b == 1:
            blend=ease((u-.02)/.40)
            first=tuple(mix(a,c,ease(.74)) for a,c in zip(wide,approach))
            macro=grip_view(x,y,z,True)
            self.view(*(mix(a,c,blend) for a,c in zip(first,macro)))
        elif b == 2:
            blend=ease((u-.04)/.75)
            moving=((x+2.3,y+1.3,z+.5),(x,y,z-.50),43.)
            boarding=((6.05,5.0,2.53),(1.64,1.22,1.54),47.)
            self.view(*(mix(a,c,blend) for a,c in zip(moving,boarding)))
        elif b == 3:
            blend=ease(u/.47)
            self.view(*(mix(a,c,blend) for a,c in zip(((6.05,5.0,2.53),(1.64,1.22,1.54),47.),
                        ((x+2.96,y+2.64,z+.96),(x,y,z-.72),43.0))))
        elif b == 4:
            eye,target,lens=grip_view(x,y,z,False)
            self.view(eye,target,mix(40.,lens,ease(u/.25)))
        else:
            reveal=((8.5,-14.5,8.2),(1.45,5.95,2.52),42.)
            begin=grip_view(x,y,z,False)
            pair=(begin,reveal,ease(u/.21)) if u<=.72 else (reveal,wide,ease((u-.72)/.245))
            self.view(*(mix(a,c,pair[2]) for a,c in zip(*pair[:2])))

        pose=self.skier(s,b,u)
        for ski,key in zip(self.skis,('bootLeft','bootRight')):
            ski.location=pose[key]
            ski.rotation_euler.x=-.11*float(b>=3)
            ski.hide_render=b<2 and (b==0 or u<.86)
        bpy.context.view_layer.update()
        info={}
        if b==0:
            phase=t*3.8%1.45
            info['rope_motion']=[self.project(origin(s+phase,(0,0,.053),False))
                                  for s in (-17.5,-16.05,-14.60,-13.15,-11.70,-10.25,-8.80,-7.35,-5.90)]
        if b in (2,3,4,5):
            info['grip'] = self.project((x,y,z))
            info['seat'] = self.project((x,y,z-2.94))
            screen={key:self.project(co) for key,co in pose.items()}
            head=screen['head']
            if -160<head[0]<1240 and 40<head[1]<1985 and head[2]>.10 and b!=4:
                info['skier'] = screen
                # The orange end panel can occlude the near leg when the camera looks across the seat.
                if b>=3 or s>BOARD-.025:
                    info['mask']=[self.project(self.chair.root.matrix_world @ Vector(p)) for p in
                                  ((.813,-.217,-2.77),(.813,.259,-2.77),(.813,.259,-3.016),(.813,-.217,-3.016))]
        return info
