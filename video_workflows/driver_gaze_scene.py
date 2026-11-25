"""Perspective road set, cruiser, and cockpit for the target-fixation episode."""
from collections import defaultdict
from dataclasses import dataclass
import math
import random

import numpy as np

from hydraulic_jack_short import Stage, rod
from mini3d import unit

TREE = (4.47, 0., 0.)
LANE = 1.74
EDGE = 3.45
NIGHT = ("#253749", "#785F69", (-.66,.46,.59))
DAY = ("#5B87A0", "#F0BC83", (-.47,.81,.42))
DUSK = ("#40415D", "#E39670", (-.64,.52,.56))
CABIN = ("#16212E", "#4F5265", (-.13,.62,.77))


def clamp(value):
    return max(0.,min(1.,value))


def ease(value):
    u = clamp(value)
    return u*u*(3.-2.*u)


def mix(first,last,amount):
    return first+(last-first)*amount


class SurfaceSet:
    """Batch flat-colored panels and their normals once, before motion starts."""
    def __init__(self):
        self.panels = defaultdict(list)

    def face(self, color, *points):
        self.panels[color].append(points)

    def build(self, stage):
        meshes = []
        for color, faces in self.panels.items():
            coords, normals = [], []
            for face in faces:
                normal = unit(np.cross(np.subtract(face[1],face[0]),np.subtract(face[2],face[0])))
                for i in range(1,len(face)-1):
                    coords.extend((face[0],face[i],face[i+1]))
                    normals.extend((normal,)*3)
            meshes.append((color,stage.mesh(coords,normals)))
        return meshes

    def road(self, color, x0, x1, z0, z1, y):
        self.face(color,(x0,y,z0),(x0,y,z1),(x1,y,z1),(x1,y,z0))


def vehicle_mesh(stage, police):
    surface = SurfaceSet()
    base = "#315748" if police else "#9E593C"
    stripe = "#E4DBC1" if police else "#B5754C"
    hood = "#788B75" if police else "#AD6240"
    trim = "#596A6E"
    # z, half width, lower sill, shoulder, hood/top-of-boot
    sections = ((-2.38,.86,.35,.75,.78),(-1.87,.97,.31,.87,.92),
                (-1.12,.98,.34,.92,.96),(.55,.98,.34,.92,.95),
                (1.72,.95,.32,.87,.94),(2.25,.82,.39,.81,.86))
    for (z,a,low,belt,top),(w,b,low2,belt2,top2) in zip(sections,sections[1:]):
        for s in (-1,1):
            q = ((s*a,low,z),(s*a,belt-.19,z),(s*b,belt2-.19,w),(s*b,low2,w))
            surface.face(base,*(q if s==1 else q[::-1]))
            q = ((s*a,belt-.19,z),(s*a*.96,top,z),(s*b*.96,top2,w),(s*b,belt2-.19,w))
            surface.face(stripe,*(q if s==1 else q[::-1]))
        surface.face(hood,(-a*.96,top,z),(-b*.96,top2,w),(b*.96,top2,w),(a*.96,top,z))
    for z,w,low,belt,top in (sections[0],sections[-1]):
        q=((-w,low,z),(-w,top,z),(w,top,z),(w,low,z))
        surface.face(trim,*(q if z<0 else q[::-1]))

    # The cab is tapered. Its front and rear slopes stay distinct in silhouette.
    lower_front,upper_front,upper_back,lower_back = -1.19,-.46,.68,1.55
    for s in (-1,1):
        side = ((s*.91,.93,lower_front),(s*.71,1.49,upper_front),
                (s*.72,1.49,upper_back),(s*.88,.93,lower_back))
        surface.face("#304856",*(side if s==1 else side[::-1]))
        for z in (-.10,.73):
            corners = ((s*.906,.942,z),(s*.727,1.493,z-.10),
                       (s*.727,1.493,z+.002),(s*.906,.942,z+.09))
            surface.face(trim,*(corners if s==1 else corners[::-1]))
    surface.face("#597681",(-.91,.93,lower_front),(-.71,1.49,upper_front),(.71,1.49,upper_front),(.91,.93,lower_front))
    surface.face("#41596B",(.88,.93,lower_back),(.72,1.49,upper_back),(-.72,1.49,upper_back),(-.88,.93,lower_back))
    surface.face(stripe,(-.71,1.49,upper_front),(-.72,1.49,upper_back),(.72,1.49,upper_back),(.71,1.49,upper_front))
    return surface.build(stage)


@dataclass(frozen=True)
class Car:
    x: float
    z: float
    yaw: float = 0.
    steer: float = 0.
    tow: bool = False
    cruiser: bool = True


class RoadScene:
    def __init__(self, size):
        self.stage = Stage(size)
        self.police = vehicle_mesh(self.stage,True)
        self.civilian = vehicle_mesh(self.stage,False)
        self.terrain = self.build_terrain()
        self.tree = self.build_tree()
        self.leaves = self.build_leaves()
        self.stump = self.build_stump()
        self.wheel = self.build_wheel()
        self.rubber = self.build_tire()

    def begin(self, eye, focus, palette, fov=39):
        dark, glow, light = palette
        self.stage.begin(eye,focus,8,dark,glow,light)
        facing = unit(np.subtract(focus,eye))
        side = unit(np.cross(facing,(0,1,0)))
        view = np.eye(4,dtype="f4")
        view[:3,:3] = np.vstack((side,np.cross(side,facing),-facing))
        view[:3,3] = -view[:3,:3] @ eye
        near, far = .15, 480.
        f = 1/math.tan(math.radians(fov/2))
        w,h = self.stage.size
        projection = np.array(((f*h/w,0,0,0),(0,f,0,0),(0,0,(far+near)/(near-far),2*near*far/(near-far)),(0,0,-1,0)),dtype="f4")
        self.stage.vp = projection @ view
        self.stage.program["vp"].write(self.stage.vp.T.tobytes())

    def build_terrain(self):
        rng = random.Random(22)
        terrain = SurfaceSet()
        terrain.road("#858055",-189,189,-225,225,-.055)
        terrain.road("#A29461",-9,9,-208,208,-.024)
        terrain.road("#667353",-5.9,6.2,-207,207,-.018)
        terrain.road("#817465",-3.97,4.16,-206,206,-.006)
        terrain.road("#444E57",-3.62,3.62,-205,205,0.)
        for x in (-EDGE, EDGE):
            terrain.road("#DDD8B7",x-.042,x+.042,-205,205,.008)
        for x in (-.081,.081):
            terrain.road("#DFB464",x-.035,x+.035,-205,205,.009)
        for side in (-1,1):
            for row in range(24):
                x = side*(8.8+row*2.04)
                terrain.road(rng.choice(("#827A4F","#92835A","#9E8B5D")),x,x+.85,-211,210,-.038)
            for i in range(23):
                z=-126+i*12
                x=side*6.28
                terrain.face("#625544",(x-.06,0,z),(x+.08,0,z),(x+.08,.94,z),(x-.06,.94,z))
                terrain.face("#86745C",(x+.08,0,z),(x+.08,0,z+.11),(x+.08,.94,z+.11),(x+.08,.94,z))
            x=side*6.28
            for y in (.48,.75):
                terrain.face("#6A6454",(x,y,-126),(x,y,139),(x,y+.018,139),(x,y+.018,-126))
        for _ in range(400):
            x,z = rng.uniform(3.90,7.8)*rng.choice((-1,1)),rng.uniform(-58,83)
            height = rng.uniform(.08,.26)
            terrain.face(rng.choice(("#9E9861","#798351","#666E48","#A3935F")),
                         (x-.028,0,z),(x+.044,0,z),(x+.017,height,z+.035))
        for _ in range(210):
            x,z = rng.uniform(-3.62,3.62),rng.uniform(-53,75)
            a = rng.uniform(.016,.077)
            terrain.road(rng.choice(("#46505A","#52606A","#3E4752")), x,x+a,z,z+a*1.6,.001)
        return terrain.build(self.stage)

    def build_tree(self):
        rng=random.Random(11)
        clusters=[]
        for branch in range(11):
            angle=math.tau*branch/11
            x,z = math.sin(angle),math.cos(angle)
            r=rng.uniform(1.05,2.2)
            y=rng.uniform(3.35,4.9)
            for i in range(4):
                position=(TREE[0]+x*r+rng.uniform(-.53,.53),y+rng.uniform(-.43,.81),z*r+rng.uniform(-.53,.53))
                size=(rng.uniform(.58,1.02),rng.uniform(.45,.76),rng.uniform(.65,.99))
                clusters.append((position,size,rng.choice(("#727D41","#89904A","#A29D52","#59653C","#798A50"))))
        for i in range(6):
            clusters.append(((TREE[0]+rng.uniform(-.75,.75),rng.uniform(4.5,5.3),rng.uniform(-.8,.8)),
                             (.89,.76,.90),"#89964E"))
        return clusters

    def build_stump(self):
        residue = SurfaceSet()
        for r,color in ((.47,"#BC9568"),(.38,"#D1A872"),(.29,"#B58A5D"),(.20,"#C59B69"),(.10,"#AD8057")):
            y = .51 + (.47-r)*.025
            residue.face(color,*[(TREE[0]+r*math.sin(i*math.tau/18),y,r*.86*math.cos(i*math.tau/18)) for i in range(18)])
        return residue.build(self.stage)

    def build_leaves(self):
        rng = random.Random(723)
        foliage = SurfaceSet()
        tones = ("#738747","#9FAD58","#AFB461","#7D914B","#616B3E","#879A50","#C5B56D")
        for center,size,_ in self.tree:
            for _ in range(32):
                y = rng.uniform(-1,1)
                a = rng.random()*math.tau
                r = math.sqrt(1-y*y)
                direction = np.array((r*math.cos(a),y,r*math.sin(a)))
                p = np.array(center) + np.array(size)*direction*rng.uniform(.9,1.11)
                x = unit(np.cross(direction,(0,1,0)))*rng.uniform(.066,.205)
                z = unit(np.cross(direction,x))*rng.uniform(.07,.16)
                tone = rng.choice(tones[1:] if y>.24 else tones[:5])
                foliage.face(tone,tuple(p-x-z*.24),tuple(p-x*.19-z),tuple(p+x*.83-z*.31),
                             tuple(p+x*.62+z*.73),tuple(p-x*.46+z))
        return foliage.build(self.stage)

    def build_tire(self):
        rim = SurfaceSet()
        profiles=((-1,.001,.15),(-1,.102,.17),(-1,.204,.168),(-1,.234,.14),
                  (-1,.335,.13),(-1,.388,.093),(1,.388,.093),(1,.335,.13),
                  (1,.234,.14),(1,.204,.168),(1,.102,.17),(1,.001,.15))
        colors=("#687579","#92968A","#515F67","#283238","#1F252C","#303638",
                "#2C3538","#242F36","#5B696F","#8D9B92","#59686C")
        for k,((side,r,x),(next_side,next_r,next_x)) in enumerate(zip(profiles,profiles[1:])):
            for i in range(36):
                a,b = (j*math.tau/36 for j in (i,i+1))
                def point(half,off,radius,angle):
                    return (half*off,radius*math.sin(angle),radius*math.cos(angle))
                rim.face(colors[k],point(side,x,r,a),point(next_side,next_x,next_r,a),
                         point(next_side,next_x,next_r,b),point(side,x,r,b))
        return rim.build(self.stage)

    def build_wheel(self):
        loops = SurfaceSet()
        for i in range(48):
            a,b = (k*math.tau/48 for k in (i,i+1))
            for j in range(8):
                p,q = (k*math.tau/8 for k in (j,j+1))
                def point(angle,section):
                    radius=.378+.036*math.cos(section)
                    return (radius*math.cos(angle),radius*math.sin(angle),.036*math.sin(section))
                loops.face("#2B353D",point(a,p),point(b,p),point(b,q),point(a,q))
        return loops.build(self.stage)

    def mesh_group(self, meshes, pos=(0,0,0), yaw=0, shine=.14, mode=0):
        for color, mesh in meshes:
            self.stage.draw(mesh,pos,(1,1,1),color,angle=yaw,shine=shine,mode=mode)

    def bark(self, x, z, y, size, color):
        self.stage.draw("cylinder",(x,y,z),size,color,shine=.06)

    def landscape(self, tree=True, lit=False, glow=0., stump=False):
        s=self.stage
        self.mesh_group(self.terrain, shine=.04)
        for x,z,rx,ry in ((-38,-139,55,7),(39,-157,61,9),(-69,143,57,8),(40,165,71,11)):
            s.draw("sphere",(x,-3,z),(rx,ry,15),"#69716C",mode=2)
        for x,z,k in ((-23,-105,0),(19,-121,1),(-31,120,2),(7,136,3)):
            s.draw("sphere",(x,17+2*k,z),(11+2*k,1.3,4),"#C3A1A1",mode=2)
            s.draw("sphere",(x-3,18+2*k,z),(5+2*k,1.6,3),"#DCB2A9",mode=2)
        tree_x,_,tree_z=TREE
        if not tree:
            if stump:
                self.bark(tree_x,tree_z,.255,(.51,.255,.465),"#705139")
                for j in range(8):
                    a=math.tau*j/8
                    tip=(tree_x+.89*math.cos(a),.036,tree_z+.75*math.sin(a))
                    rod(s,(tree_x,.17,tree_z),tip,.078,"#674C3B")
                self.mesh_group(self.stump,mode=2)
            return
        self.bark(tree_x,tree_z,1.60,(.45,1.60,.38),"#76604F")
        self.bark(tree_x-.10,tree_z+.034,2.48,(.26,1.26,.24),"#927459")
        for j in range(13):
            a=math.tau*j/13
            x,z=tree_x+.385*math.cos(a),tree_z+.333*math.sin(a)
            self.bark(x,z,1.24,(.058,1.24,.042),"#665042" if j%2 else "#9B7B5D")
        for j in range(8):
            a=math.tau*j/8
            tip=(tree_x+2.0*math.cos(a),3.7+.4*math.sin(a*3),tree_z+2.0*math.sin(a))
            rod(s,(tree_x,1.8+(j%3)*.21,tree_z),tip,.124,"#77604D")
            root=(tree_x+.78*math.cos(a),.05,tree_z+.63*math.sin(a))
            rod(s,(tree_x,.32,tree_z),root,.086,"#796046")
        for pos,size,color in self.tree:
            s.draw("sphere",pos,size,color,shine=.06)
        self.mesh_group(self.leaves,shine=.10)
        if lit:
            ring=[]
            for i in range(19):
                a=math.tau*i/6.25
                pos=(tree_x+.48*math.cos(a),.62+i*.103,tree_z+.43*math.sin(a))
                ring.append(pos)
            for i,p in enumerate(ring):
                if i:
                    rod(s,ring[i-1],p,.012,"#483E37")
                active=glow>.35 or i%3==0
                s.draw("sphere",p,(.089,.087,.085),"#FFD077" if active else "#AC642E",mode=2)
            if glow>.65:
                s.draw("sphere",(tree_x-.36,1.44,.49),(.14,.12,.12),"#FFE4A6",mode=2)

    @staticmethod
    def local(car, point):
        x,y,z=point
        s,c=math.sin(car.yaw),math.cos(car.yaw)
        return (car.x+x*c+z*s,y,car.z-x*s+z*c)

    def car_box(self, car, pos, half, color, shine=.3, mode=0):
        self.stage.draw("box",self.local(car,pos),half,color,angle=car.yaw,shine=shine,mode=mode)

    def car(self, car, *, headlights=False):
        s=self.stage
        s.draw("sphere",self.local(car,(0,.018,0)),(1.14,.019,2.48),"#242D30",angle=car.yaw,mode=2)
        self.mesh_group(self.police if car.cruiser else self.civilian,(car.x,0,car.z),car.yaw,shine=.61)
        for side in (-1,1):
            for z in (-1.57,1.42):
                yaw=car.yaw+(car.steer if z<0 else 0)
                p=self.local(car,(side*.91,.389,z))
                self.mesh_group(self.rubber,p,yaw,shine=.34)
            self.car_box(car,(side*.62,.682,-2.392),(.20,.092,.024),"#FFFFD6" if headlights else "#B3C6C5",.54,2 if headlights else 0)
            self.car_box(car,(side*.63,.67,2.258),(.145,.095,.025),"#B65849",.62,2)
            self.car_box(car,(side*1.01,.98,-.68),(.125,.068,.11),"#404D52",.45)
            if car.cruiser:
                self.car_box(car,(side*.989,.783,-.28),(.014,.052,.22),"#B29C63",.5)
        self.car_box(car,(0,.575,-2.407),(.344,.106,.023),"#293A45",.65)
        for i in range(4):
            self.car_box(car,(0,.506+i*.036,-2.446),(.32,.008,.011),"#828C8B",.64)
        self.car_box(car,(0,.385,-2.382),(.882,.048,.075),"#9BA8A0",.56)
        self.car_box(car,(0,.419,2.264),(.815,.047,.064),"#8E9A94",.55)
        if car.cruiser:
            self.car_box(car,(0,1.514,.20),(.58,.032,.119),"#333E43",.5)
            for x,col in ((-.41,"#C3644F"),(0,"#C5CFC3"),(.41,"#6495B0")):
                self.car_box(car,(x,1.574,.20),(.17,.062,.104),col,.5)
        if car.tow:
            self.car_box(car,(0,1.46,.19),(.41,.089,.145),"#FFAA58",.4,2)
            self.car_box(car,(0,1.09,1.26),(.38,.12,.75),"#40494B",.4)
            rod(s,self.local(car,(0,.98,1.6)),self.local(car,(0,2.64,.92)),.145,"#B8744A")
            rod(s,self.local(car,(0,2.57,.96)),self.local(car,(0,1.91,2.74)),.094,"#87908C")
            rod(s,self.local(car,(0,1.96,2.72)),self.local(car,(0,.69,2.72)),.017,"#373F3D")
            s.draw("sphere",self.local(car,(0,.7,2.72)),(.11,.16,.09),"#A16F53",shine=.66)

    def chair(self,pos,open_amount):
        x,_,z=pos
        spread=.12+.31*open_amount
        s=self.stage
        for a in (-1,1):
            px=x+a*.25
            rod(s,(px,.025,z+spread),(px,.63,z-spread),.024,"#68716E")
            rod(s,(px,.025,z-spread),(px,.61,z+spread),.024,"#808B81")
            rod(s,(px,.59,z+spread),(px,1.00,z+spread+.11),.024,"#808B81")
        s.draw("box",(x,.588,z),(.265,.026,spread),"#BBB186")
        s.draw("box",(x,.90,z+spread+.11),(.265,.112,.026),"#D2C693",pitch=-.12)
        for side in (-1,1):
            s.draw("box",(x+side*.17,.90,z+spread+.14),(.021,.104,.004),"#938463",pitch=-.12)

    def switch(self):
        s=self.stage
        s.draw("box",(4.00,.54,.67),(.12,.54,.11),"#666B5A")
        s.draw("box",(3.995,1.10,.68),(.19,.13,.14),"#7E887A")
        s.draw("sphere",(3.93,1.10,.805),(.053,.049,.033),"#D19354",mode=2)
        return (3.93,1.10,.837)

    def tire(self, car, front):
        z=-1.57 if front else 1.42
        return self.local(car,(.96,.08,z))

    def cabin(self, steering, *, detail="wide", is_open=False):
        camera={
            "wide": ((2.0,1.62,5.7),(-.12,1.05,0.),34),
            "eyes": ((.96,1.64,4.7),(-.34,1.70,.20),28),
            "hands": ((1.66,1.68,4.85),(.18,.99,.42),27),
        }[detail]
        self.begin(camera[0],camera[1],CABIN,camera[2])
        s=self.stage
        # The side glazing is broken by reflected field bands and the door frame.
        s.draw("box",(-.22,1.38,-1.34),(1.84,1.06,.045),"#596A7E",mode=2)
        s.draw("box",(-.19,1.66,-1.28),(1.79,.032,.01),"#747F92",mode=2)
        s.draw("box",(-.20,1.39,-1.27),(1.78,.022,.01),"#A18276",mode=2)
        s.draw("box",(-.24,.57,-1.23),(1.83,.42,.10),"#34444C",shine=.30)
        s.draw("box",(-.24,.92,-1.09),(1.82,.055,.12),"#6C7276",shine=.22)
        for p in (-1.79,1.17):
            rod(s,(p,.74,-1.18),(p+.21,2.49,-1.15),.103,"#28353F")
        s.draw("box",(-.26,2.43,-.70),(1.95,.16,.7),"#2B3A47",shine=.30)
        s.draw("box",(-.55,.72,-.38),(.57,.50,.20),"#343F45",pitch=.09,shine=.44)
        s.draw("box",(-.60,1.46,-.43),(.24,.26,.135),"#4B5355",shine=.38)
        s.draw("box",(.59,.42,.60),(1.10,.28,.43),"#263340",shine=.38)
        s.draw("box",(.64,.694,.63),(1.13,.04,.41),"#5C6264",shine=.58)
        # Camera-facing steering wheel. Both hand anchors project from its spinning rim.
        center=(.16,1.001,.56)
        s.draw("cylinder",(center[0],center[1],.39),(.078,.16,.078),"#303943",pitch=math.pi/2,shine=.25)
        self.mesh_group(self.wheel, center, shine=.58)
        radius=.371
        for a in (math.pi+steering,steering,-math.pi/2+steering):
            x,y=center[0]+radius*.88*math.cos(a),center[1]+radius*.88*math.sin(a)
            rod(s,center,(x,y,.561),.038,"#6C746E")
        s.draw("sphere",(center[0],center[1],center[2]+.016),(.117,.085,.046),"#4F5555",shine=.40)
        # Window reflection / amber road marker travels under the driver's sightline.
        s.draw("sphere",(.95 if is_open else 1.17,1.52,-1.207),(.035,.034,.015),"#BCCDC1" if is_open else "#F2BC70",mode=2)
        return tuple((center[0]+radius*math.cos(a+steering),center[1]+radius*math.sin(a+steering),center[2]+.051)
                     for a in (math.radians(155),math.radians(28)))
