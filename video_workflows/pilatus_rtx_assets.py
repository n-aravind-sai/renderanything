"""Geometry and materials for the NVIDIA-rendered Pilatus revision."""
import math
from mathutils import Matrix, Vector
from mathutils.noise import fractal
import random

import bpy
import bmesh

GRADE=math.atan(.48)
GAUGE=.800
PITCH=.051
TEETH=26
RADIUS=PITCH*TEETH/math.tau
RACK_HALF=.096
GEAR_X=RACK_HALF+RADIUS


def hex_rgb(value):
    c=[int(value[k:k+2],16)/255 for k in (0,2,4)]
    return tuple((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in c)


def material(name,color,metal=0,rough=.44,texture=None,emission=0.):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*hex_rgb(color),1)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    bsdf=nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=m.diffuse_color
    bsdf.inputs["Metallic"].default_value=metal
    bsdf.inputs["Roughness"].default_value=rough
    if emission:
        bsdf.inputs["Emission Color"].default_value=m.diffuse_color
        bsdf.inputs["Emission Strength"].default_value=emission
    if texture:
        dark,light,scale,strength=texture
        coord=nodes.new("ShaderNodeTexCoord")
        noise=nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=scale
        noise.inputs["Detail"].default_value=4.
        noise.inputs["Roughness"].default_value=.72
        ramp=nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position=.18
        ramp.color_ramp.elements[0].color=(*hex_rgb(dark),1)
        ramp.color_ramp.elements[1].position=.83
        ramp.color_ramp.elements[1].color=(*hex_rgb(light),1)
        bump=nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value=strength
        bump.inputs["Distance"].default_value=min(.17,1.8/scale)
        links=m.node_tree.links
        links.new(coord.outputs["Object"],noise.inputs["Vector"])
        links.new(noise.outputs["Fac"],ramp.inputs[0])
        links.new(ramp.outputs[0],bsdf.inputs["Base Color"])
        links.new(noise.outputs["Fac"],bump.inputs["Height"])
        links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])
    return m


class Mesh:
    def __init__(self):
        self.vertices=[]
        self.faces=[]
        self.slots=[]
        self.indices=[]

    def face(self,points,mat):
        offset=len(self.vertices)
        self.vertices.extend(points)
        self.faces.append(tuple(range(offset,offset+len(points))))
        if mat not in self.slots:
            self.slots.append(mat)
        self.indices.append(self.slots.index(mat))

    def box(self,position,half,mat):
        c=[tuple(a+b*x for a,b,x in zip(position,half,s)) for s in
           ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        for p in ((0,3,2,1),(4,5,6,7),(0,4,7,3),(1,2,6,5),(3,7,6,2),(0,1,5,4)):
            self.face([c[i] for i in p],mat)

    def rod(self,start,end,radius,mat,tip=None,sides=10):
        axis=(Vector(end)-Vector(start)).normalized()
        a=axis.cross(Vector((0,0,1) if abs(axis.z)<.9 else (0,1,0))).normalized()
        b=axis.cross(a)
        delta=[a*math.cos(i*math.tau/sides)+b*math.sin(i*math.tau/sides) for i in range(sides)]
        first=[Vector(start)+p*radius for p in delta]
        last=[Vector(end)+p*(radius if tip is None else tip) for p in delta]
        self.face(first[::-1],mat)
        self.face(last,mat)
        for i in range(sides):
            j=(i+1)%sides
            self.face((first[i],first[j],last[j],last[i]),mat)

    def object(self,name,collection,parent=None,merge=False):
        data=bpy.data.meshes.new(name)
        data.from_pydata(self.vertices,[],self.faces)
        data.materials.clear()
        for material in self.slots:
            data.materials.append(material)
        data.polygons.foreach_set("material_index",self.indices)
        if merge:
            joined=bmesh.new()
            joined.from_mesh(data)
            bmesh.ops.remove_doubles(joined,verts=list(joined.verts),dist=.0001)
            joined.to_mesh(data)
            joined.free()
        data.update()
        obj=bpy.data.objects.new(name,data)
        collection.objects.link(obj)
        if parent is not None:
            obj.parent=parent
        return obj


def empty(name,collection,parent=None):
    o=bpy.data.objects.new(name,None)
    collection.objects.link(o)
    o.parent=parent
    return o


def palette():
    return {
        "red": material("Pilatus painted aluminium","c21e20",.30,.29),
        "red_edge": material("Sunlit vermilion","e03831",.19,.31),
        "glass": material("Glazed saloon, cool reflection","253c47",.58,.18),
        "glass_light": material("Glazed roof strips","58717a",.45,.20),
        "glass_shade": material("Deep glazed panels","1c2c31",.45,.25),
        "rubber": material("Window gaskets","202424",.05,.71),
        "roof": material("Satin alloy roof","bac5c4",.53,.31),
        "frame": material("Graphite underframe","313837",.49,.43),
        "rail": material("Bright worn rail heads","a5acaa",.81,.26),
        "rust": material("Oxide on rail webs","60574d",.50,.48,("443e36","8b775e",10.,.17)),
        "bronze": material("Rack crown steel, worn gold","b29662",.71,.32),
        "gear1": material("Warm pinion, machined","c68635",.72,.34,("8f5e31","d9a553",18.,.12)),
        "gear2": material("Cool pinion, machined","639ba0",.65,.31,("40656a","8cb5b8",19.,.12)),
        "disc": material("Retaining disc alloy","9cb48e",.64,.34),
        "chrome": material("Bearing boss","acb9bb",.76,.22),
        "wood": material("Weathered sleepers","6d5a44",.10,.66,("50493d","9b8162",4.4,.33)),
        "ballast": material("Granite track bed","686c61",.05,.83,("3d433c","9d9c83",6.8,.63)),
        "rock": material("Pilatus limestone","85877b",.06,.76,("444b48","a6a495",1.9,.51)),
        "rock_dark": material("Fractured slate","626b64",.06,.88,("404a45","828a7e",2.2,.52)),
        "rock_pale": material("Fresh limestone face","a4a595",.06,.72,("747669","c9c6b5",3.6,.52)),
        "grass": material("Alpine meadow","77844d",0,.88,("49623b","9ba15a",1.3,.33)),
        "grass_light": material("Sunlit tufts","8e9e54",0,.93),
        "grass_dark": material("Shadowed tufts","4a673e",0,.95),
        "grass_warm": material("Oat and alpine grass","a0a162",0,.89),
        "spruce": material("Balsam and spruce","36533e",0,.92),
        "spruce2": material("Spruce new growth","516745",0,.94),
        "spruce3": material("Spruce shadow","293e32",0,.92),
        "bark": material("Weathered alpine bark","514b3f",0,.87),
        "far1": material("Nearest ridge","60786d",0,.89,("4f675a","828b7d",.22,.34)),
        "far2": material("Haze, second ridge","769195",0,.93,("637e84","94a7a6",.17,.23),emission=.16),
        "far3": material("Haze, far ridge","9bb3bc",0,.95,("809dab","bac6ca",.14,.13),emission=.27),
        "snow": material("Alpine snow in haze","dce4e0",0,.94,emission=.08),
        "water": material("Lake Lucerne","568a9d",.36,.33,("44788c","75a6b1",.46,.15)),
        "light": material("Headlight lenses","fff1c8",.13,.25,emission=.45),
        "white": material("White exterior lettering","f2efe3",.02,.43,emission=.12),
        "studio": material("Technical studio floor","243c47",.15,.47,("213841","3b5660",1.3,.15)),
        "fixture": material("Technical fixture","425b63",.55,.35),
        "cabin": material("Warm grey saloon panels","c0b5a3",.02,.54),
        "seat": material("Pilatus blue cloth","406779",.02,.84,("314f62","577b8a",13,.17)),
    }


def running_rail(mesh,x,y0,y1,m):
    mesh.box((x,(y0+y1)/2,-.119),(.075,(y1-y0)/2,.025),m["rust"])
    mesh.box((x,(y0+y1)/2,-.066),(.024,(y1-y0)/2,.059),m["rust"])
    mesh.box((x,(y0+y1)/2,-.017),(.038,(y1-y0)/2,.019),m["rail"])


def racks(mesh,y0,y1,m,top=False):
    if top:
        mesh.box((0,(y0+y1)/2,.088),(.048,(y1-y0)/2,.042),m["rust"])
    else:
        mesh.box((0,(y0+y1)/2,.113),(.075,(y1-y0)/2,.048),m["rust"])
        mesh.box((0,(y0+y1)/2,.104),(.093,(y1-y0)/2,.012),m["bronze"])
    n=int((y1-y0)/PITCH)
    for j in range(n):
        y=y0+j*PITCH
        if top:
            p=((- .054,y-.016,.120),(-.054,y+.016,.120),
               (-.054,y+.010,.149),(-.054,y-.010,.149))
            q=[(.054,b,c) for _,b,c in p]
            for i in range(4):
                a=(i+1)%4
                mesh.face((p[i],p[a],q[a],q[i]),m["bronze"])
            mesh.face(p,m["bronze"])
            mesh.face(q[::-1],m["bronze"])
            continue
        for side in (-1,1):
            points=((side*.072,y-.021),(side*.091,y-.016),(side*.111,y-.009),
                    (side*.111,y+.009),(side*.091,y+.016),(side*.072,y+.021))
            z0,z1=.100,.148
            lower=[(x,y,z0) for x,y in points]
            upper=[(x,y,z1) for x,y in points]
            mesh.face(upper if side==1 else upper[::-1],m["bronze"])
            mesh.face(lower[::-1] if side==1 else lower,m["rust"])
            for i in range(5):
                q=i+1
                mesh.face((lower[i],lower[q],upper[q],upper[i]),m["bronze"])


def track(collection,parent,m):
    sleepers=Mesh()
    body=Mesh()
    for x in (-GAUGE/2,GAUGE/2):
        running_rail(body,x,-22,81,m)
    racks(body,-22,81,m)
    body.object("Outer running rails and opposed Locher teeth",collection,parent)
    rng=random.Random(210)
    for i in range(191):
        y=-21.4+.53*i
        sleepers.box((0,y,-.170),(1.32,.111,.062),m["wood"])
        for x in (-.40,0,.40):
            sleepers.box((x,y,-.103),(.106,.086,.016),m["frame"])
            for off in (-.074,.074):
                sleepers.box((x+off,y,-.081),(.015,.015,.014),m["chrome"])
        for _ in range(12):
            x=rng.uniform(-1.68,1.68)
            z=-.222+rng.random()*.015
            yj=rng.uniform(-.22,.22)+y
            s=rng.uniform(.025,.071)
            sleepers.face(((x-s,yj,z),(x,yj-s,z-.01),(x+s*.71,yj,z),(x,yj+s*.87,z+s*.48)),
                          rng.choice((m["ballast"],m["rock_dark"],m["rock_pale"])))
    sleepers.object("Granite chips, sleepers and rail fasteners",collection,parent)
    overhead=Mesh()
    for q in range(7):
        y=-18+q*16.0
        overhead.box((-2.09,y,1.74),(.054,.055,2.0),m["roof"])
        overhead.box((-2.09,y,-.22),(.155,.155,.23),m["rock"])
        overhead.rod((-2.08,y,3.64),(.04,y,4.45),.028,m["rail"])
        overhead.rod((-2.08,y,4.24),(.04,y,4.57),.019,m["rail"])
        for i in range(4):
            overhead.rod((.046,y,4.42+i*.038),(.046,y,4.441+i*.038),.054,m["frame"])
    overhead.rod((.015,-22,4.44),(.015,81,4.44),.013,m["frame"])
    overhead.rod((-.15,-22,4.72),(-.15,81,4.72),.009,m["frame"])
    overhead.object("Catenary, contact wire and insulators",collection,parent)


def gear_mesh(mesh,m,light,radius=RADIUS,teeth=TEETH,depth=.080,axis="z"):
    ratios=((-.49,-.016),(-.34,-.014),(-.235,.015),(-.10,.020),(.10,.020),(.235,.015),(.34,-.014),(.49,-.016))
    ring=[]
    for i in range(teeth):
        for amount,offset in ratios:
            ring.append((math.tau*(i+amount)/teeth,radius+offset))
    def xyz(r,a,z):
        x,y=r*math.cos(a),r*math.sin(a)
        return (x,y,z) if axis=="z" else (z,y,x)
    for i,(a,r) in enumerate(ring):
        b,s=ring[(i+1)%len(ring)]
        # A narrow chamfer catches light at the top of each tooth.
        rings=((-depth*.5,r-.006,s-.006),(-depth*.5+.008,r,s),(depth*.5-.008,r,s),(depth*.5,r-.006,s-.006))
        for (z,rb,sb),(zp,rt,st) in zip(rings,rings[1:]):
            mesh.face((xyz(rb,a,z),xyz(sb,b,z),xyz(st,b,zp),xyz(rt,a,zp)),light if z>0 else m)
        for d in (-1,1):
            z=d*depth*.5
            mesh.face((xyz(radius*.51,a,z),xyz(r-.006,a,z),xyz(s-.006,b,z),xyz(radius*.51,b,z)),m)


def gear(name,m,steel,collection,parent,axis="z",disc=False):
    b=Mesh()
    gear_mesh(b,m,steel,axis=axis)
    if axis=="z":
        b.rod((0,0,-.10),(0,0,.12),.074,steel,sides=28)
        b.rod((0,0,.043),(0,0,.053),.107,steel,sides=36)
        for i in range(6):
            p=i*math.tau/6
            x,y=math.cos(p)*.087,math.sin(p)*.087
            b.rod((x,y,.042),(x,y,.059),.010,steel,sides=6)
        if disc:
            b.rod((0,0,-.094),(0,0,-.070),RADIUS+.043,disc,sides=56)
            b.rod((0,0,-.107),(0,0,-.092),RADIUS+.037,steel,sides=56)
    else:
        b.rod((-.11,0,0),(.11,0,0),.078,steel,sides=36)
        b.rod((.041,0,0),(.057,0,0),.111,steel,sides=48)
        for i in range(6):
            p=i*math.tau/6
            y,z=math.cos(p)*.089,math.sin(p)*.089
            b.rod((.052,y,z),(.065,y,z),.011,steel,sides=6)
    return b.object(name,collection,parent)


def rails_fixture(collection,parent,m,top):
    b=Mesh()
    for x in (-.40,.40):
        running_rail(b,x,-7,7,m)
    racks(b,-7,7,m,top)
    for i in range(30):
        y=-6.9+i*.47
        b.box((0,y,-.181),(.77,.07,.051),m["wood"])
        for x in (-.40,.40):
            b.box((x,y,-.112),(.081,.045,.019),m["frame"])
            for xoff in (-.054,.054):
                b.rod((x+xoff,y,-.097),(x+xoff,y,-.080),.015,m["rail"],sides=6)
    b.object("Rack comparison fixture",collection,parent)


def railcar(collection,parent,m):
    shell=Mesh()
    chassis=Mesh()
    # The upper carbody is offset uphill in the manufacturer’s side elevation.
    def p(x,y,z):
        return (x,y+.31*(z-.55),z)
    slices=((.48,.88,5.60),(.58,1.019,5.76),(.78,1.055,5.81),(2.88,1.063,5.78),
            (3.052,1.018,5.72),(3.189,.975,5.64),(3.249,.876,5.55))
    rings=[]
    for z,x,y in slices:
        bevel=.222 if z<3.12 else .27
        ring=[]
        for cx,cy,angle in ((x-bevel,-y+bevel,-90),(x-bevel,y-bevel,0),
                            (-x+bevel,y-bevel,90),(-x+bevel,-y+bevel,180)):
            for step in range(5):
                radians=math.radians(angle+step*22.5)
                ring.append(p(cx+math.cos(radians)*bevel,cy+math.sin(radians)*bevel,z))
        rings.append(ring)
    for j,(lo,hi) in enumerate(zip(rings,rings[1:])):
        for k in range(len(lo)):
            nxt=(k+1)%len(lo)
            shell.face((lo[k],lo[nxt],hi[nxt],hi[k]),m["red"] if j<5 else m["roof"])
    shell.face(rings[-1],m["roof"])
    shell.face(rings[0][::-1],m["frame"])
    for sign in (-1,1):
        for side in (-1,1):
            y=sign*5.824
            for p0,p1 in ((-.838,-.041),(.041,.838)):
                q=(p(p0,y,.879),p(p1,y,.879),p(p1,y,2.94),p(p0,y,2.94))
                shell.face(q if sign==1 else q[::-1],m["rubber"])
                y2=y+.013*sign
                q=(p(p0+.025,y2,.935),p(p1-.023,y2,.935),p(p1-.023,y2,2.903),p(p0+.025,y2,2.903))
                shell.face(q if sign==1 else q[::-1],m["glass_shade"])
            for x in (-.727,.727):
                shell.box((x,sign*5.87,.756),(.133,.019,.046),m["light"])
            break
        shell.box((0,sign*5.90,.352),(.194,.18,.112),m["frame"])
        shell.rod((0,sign*5.98,.361),(0,sign*6.172,.361),.089,m["rail"],sides=12)
        shell.box((0,sign*5.830,.674),(.321,.019,.046),m["red_edge"])
        shell.rod(p(-.82,sign*5.86,2.59),p(-.10,sign*5.86,1.27),.015,m["rubber"])
        shell.rod(p(.79,sign*5.86,2.64),p(.20,sign*5.86,1.22),.013,m["rubber"])
    for x in (-1.067,1.067):
        for b in range(12):
            left=-5.52+b*.921
            right=left+.872
            corners=(p(x,left,.76),p(x,right,.76),p(x,right,2.986),p(x,left,2.986))
            shell.face(corners if x>0 else corners[::-1],m["rubber"])
            xx=x+.011*math.copysign(1,x)
            corners=(p(xx,left+.033,.861),p(xx,right-.033,.861),p(xx,right-.033,2.93),p(xx,left+.033,2.93))
            shell.face(corners if x>0 else corners[::-1],m["glass"] if b%4 else m["glass_shade"])
            shell.rod(p(xx,left+.034,2.280),p(xx,right-.034,2.280),.012,m["frame"],sides=6)
            shell.rod(p(xx+.004*math.copysign(1,x),right-.057,1.01),p(xx+.004*math.copysign(1,x),right-.057,1.28),
                      .018,m["chrome"],sides=6)
        shell.rod(p(x,-5.45,.68),p(x,5.43,.68),.021,m["red_edge"],sides=8)
    for y in (-4.0,-2.2,-.54,4.64):
        shell.box((0,y,3.256),(.657,.647,.024),m["glass_light"])
        for x in (-.660,.660):
            shell.box((x,y,3.267),(.031,.676,.016),m["frame"])
    for y in (1.58,2.66):
        shell.box((0,y,3.33),(.68,.46,.10),m["roof"])
        for i in range(12):
            shell.box((-.54+i*.095,y,3.438),(.020,.37,.013),m["frame"])
    for x in (-.37,.37):
        for y in (1.2,2.1):
            shell.rod((x,y,3.31),(x,y,3.50),.065,m["rubber"],sides=12)
        shell.rod((x,1.18,3.52),(x*.73,2.23,3.97),.027,m["chrome"],sides=8)
        shell.rod((x*.73,2.23,3.97),(x*.82,1.32,4.37),.021,m["frame"],sides=8)
    shell.rod((-.66,1.32,4.40),(.66,1.32,4.40),.016,m["chrome"])
    shell.rod((-.59,1.48,4.40),(.59,1.48,4.40),.014,m["frame"])
    body=shell.object("Stadler Bhe 2/2, dimensioned glazed body and both cabs",collection,parent)
    lettering=[]
    for side in (-1,1):
        font=bpy.data.curves.new("Pilatus side identification","FONT")
        font.body="PILATUS"
        font.align_x="CENTER"
        font.align_y="CENTER"
        font.size=.155
        font.space_character=1.08
        font.materials.append(m["white"])
        sign=bpy.data.objects.new("Pilatus white side lettering",font)
        collection.objects.link(sign)
        sign.parent=parent
        sign.location=(side*1.083,1.82,1.254)
        sign.rotation_euler=Matrix(((0.,0.,side),(side,0.,0.),(0.,1.,0.))).to_euler()
        lettering.append(sign)
    chassis.box((0,0,.43),(.721,5.45,.095),m["frame"])
    for x in (-.512,.512):
        chassis.rod((x,-5.43,.333),(x,5.47,.333),.071,m["rail"],sides=6)
        for y in (-3.28,3.28):
            chassis.box((x,y,.33),(.182,.58,.12),m["frame"])
    for y in (-3.28,3.28):
        chassis.rod((-.601,y,.229),(.601,y,.229),.066,m["frame"],sides=12)
    chassis.object("Longitudinal beams, axle housings and underframe",collection,parent)
    wheels=[]
    for y in (-3.28,3.28):
        for side in (-1,1):
            b=Mesh()
            b.rod((-.053,0,0),(.053,0,0),.201,m["frame"],sides=48)
            b.rod((-.063,0,0),(.063,0,0),.174,m["rail"],sides=48)
            b.rod((-.072,0,0),(.072,0,0),.094,m["chrome"],sides=36)
            for j in range(6):
                a=j*math.tau/6
                py,pz=.067*math.cos(a),.067*math.sin(a)
                b.rod((-.074,py,pz),(.074,py,pz),.010,m["frame"],sides=6)
            o=b.object("Running wheel",collection,parent)
            o.location=(side*.40,y,.193)
            wheels.append(o)
    gears=[]
    for y in (-3.28,3.28):
        for side,mat in ((-1,m["gear1"]),(1,m["gear2"])):
            g=gear("Horizontal drive pinion and retaining disc",mat,m["chrome"],collection,parent,disc=m["disc"])
            g.location=(side*GEAR_X,y,.124)
            gears.append((side,g))
    return body,wheels,gears,lettering


def terrain_height(x,y):
    if abs(x)<1.41:
        return -.242
    if x<0:
        cliff=max(0.,-x-5.18)
        rise=.205*cliff+.125*cliff**1.32
        flat=.15*math.sin(y*.24+x*.48)*min(1.,(abs(x)-1.4)*.42)
        dev=fractal(Vector((x*.29,y*.065,2.17)),1.0,2.,3)*min(1.1,abs(x)*.13)
        return -.22+rise+flat+dev
    cut=max(0.,x-1.38)
    dev=fractal(Vector((x*.33,y*.079,1.11)),1.,2.,4)*min(2.2,cut*.34)
    return -.23-.44*cut-.020*cut**1.6+dev


def terrain(collection,slope,m):
    land=Mesh()
    cells=(-27,-22,-17,-13,-10,-8,-6.4,-5.0,-4.0,-3.4,-2.7,-2.2,-1.8,-1.44,0,1.44,1.78,
           2.1,2.5,3.1,3.8,4.8,6.2,8,10,13.5,18,24,32,42,55)
    rows=[-27+j*.60 for j in range(188)]
    for i,(y,y1) in enumerate(zip(rows,rows[1:])):
        for x,x1 in zip(cells,cells[1:]):
            p=(x,y,terrain_height(x,y))
            q=(x1,y,terrain_height(x1,y))
            r=(x1,y1,terrain_height(x1,y1))
            s=(x,y1,terrain_height(x,y1))
            phase=math.sin((x+x1)*.94+y*.37)+.63*math.sin(y*1.37+x*.31)
            surface=m["ballast"] if x>=-1.8 and x1<=1.78 else (m["rock"] if (x<-5.8 and phase>-.61) or (x>2.5 and phase>.91) else m["grass"])
            land.face((p,q,s),surface)
            land.face((q,r,s),surface)
    land.object("Alpine limestone ledge with graded ballast shoulder",collection,slope)
    rng=random.Random(86104)
    scattered=Mesh()
    greens=(m["grass_light"],m["grass_dark"],m["grass_warm"])
    for j in range(45500):
        x=rng.uniform(-6.55,4.4) if j<36000 else rng.uniform(-13,18)
        y=rng.uniform(-13,66)
        if abs(x)<1.68 or (x>8 and rng.random()<.23):
            continue
        z=terrain_height(x,y)-.043
        length=rng.uniform(.10,.36)*(1.+.23*math.sin(y*.7+x))
        a=rng.uniform(0,math.tau)
        dx,dy=.020*math.cos(a),.020*math.sin(a)
        lean=rng.uniform(.025,.14)
        c=rng.choices(greens,(4,3,2))[0]
        scattered.face(((x-dx,y-dy,z),(x+dx,y+dy,z),(x+lean,y-dy*.52,z+length)),c)
        if j%4==0:
            scattered.face(((x+dy,y-dx,z),(x-dy,y+dx,z),(x-lean,y+dx*.67,z+length*.83)),c)
    scattered.object("Alpine catchlights across individual grass blades",collection,slope)
    stones=Mesh()
    for i in range(1080):
        x=rng.uniform(-16,13)
        y=rng.uniform(-13,60)
        if abs(x)<1.45:
            continue
        z=terrain_height(x,y)-.08
        size=rng.uniform(.065,.67)*(1.85 if x<-4.9 else .80)
        shape=[]
        for k in range(6):
            a=math.tau*k/6
            shape.append((x+math.cos(a)*size*rng.uniform(.7,1.3),
                          y+math.sin(a)*size*.71*rng.uniform(.71,1.2),
                          z+.09*size*rng.uniform(-1,1)))
        crown=(x+size*rng.uniform(-.32,.25),y+size*rng.uniform(-.22,.22),z+size*rng.uniform(.48,1.01))
        for k in range(6):
            stones.face((shape[k],shape[(k+1)%6],crown),rng.choice((m["rock"],m["rock_dark"],m["rock_pale"])))
    stones.object("Weathered fracture faces and loose rock",collection,slope)
    trees=Mesh()
    tones=(m["spruce"],m["spruce2"],m["spruce3"])
    for i in range(140):
        x=rng.choice((rng.uniform(-24,-15.3),rng.uniform(4.,22.)))
        y=rng.uniform(-16,64)
        z=terrain_height(x,y)-.1
        scale=rng.uniform(.65,2.40)
        h=3.75*scale
        trees.rod((x,y,z),(x+.08*scale,y,z+h),.055*scale,m["bark"],tip=.007*scale,sides=5)
        for k in range(10):
            level=(.19+.075*k)*h
            for b in range(7):
                a=b*math.tau/7+k*.52+rng.uniform(-.07,.07)
                dx,dy=math.cos(a),math.sin(a)
                length=(1.42-.123*k)*scale*rng.uniform(.72,1.21)
                tip=(x+dx*length,y+dy*length,z+level-.29*length)
                for j in range(4):
                    r=(j+.8)/4.6
                    xx,yy=x+dx*length*r,y+dy*length*r
                    width=(1.-r)*length*rng.uniform(.13,.28)
                    high=z+level-.24*length*r
                    for c in (-1,1):
                        trees.face(((xx,yy,high+.075*scale),
                                    (xx+dx*.18*length+dy*width*c,yy+dy*.18*length-dx*width*c,high-.12*scale),
                                    tip),rng.choice(tones))
    trees.object("Tapered spruce branches and sprays",collection,slope)
    walls=Mesh()
    for row in range(4):
        for j in range(116):
            y=-14+.68*j+(.32 if row%2 else 0)
            face=1.56+row*.048
            z=-.39-.26*row
            walls.box((face,y,z),(.15,.31,.114),rng.choice((m["rock"],m["rock_pale"],m["rock_dark"])))
    walls.object("Dry stone retaining wall below the running rails",collection,slope)


def environs(collection,m):
    lake=Mesh()
    lake.face(((19,-395,-16.5),(384,-395,-16.5),(384,395,-16.5),(19,395,-16.5)),m["water"])
    lake.object("Blue water beneath the Pilatus ridge",collection)
    for i,(near,far,base,amplitude,key) in enumerate(((67,114,-18,31,"far1"),(118,185,-19,43,"far2"),
                                                      (190,281,-26,66,"far3"))):
        ridge=Mesh()
        def surface(x,y):
            u=(x-near)/(far-near)
            crest=.54+.13*math.sin(y*.040+i*.83)+.045*math.sin(y*.152+i)
            profile=max(0.,1.-abs(u-crest)*2.18)**.93
            waves=.79+.22*math.sin(y*.051+i*.7)+.20*math.sin(y*.096)
            strata=fractal(Vector((x*.078,y*.071,i+1.11)),1.1,2.35,4)
            z=base+profile*(amplitude*waves+strata*12.5)
            return x,y,z
        xs=[near+(far-near)*j/19. for j in range(20)]
        ys=[-199+3.2*j for j in range(133)]
        coords=[[surface(x,y) for x in xs] for y in ys]
        for row,row_next in zip(coords,coords[1:]):
            for a,b,d,c in zip(row,row[1:],row_next,row_next[1:]):
                stone=m["snow"] if i==2 and (a[2]+b[2]+c[2]+d[2])/4>25. and a[0]>219.0 else m[key]
                ridge.face((a,b,c),stone)
                ridge.face((a,c,d),stone)
        o=ridge.object(f"Mountain haze layer {i+1}",collection,merge=True)
        for face in o.data.polygons:
            face.use_smooth=True
    village=Mesh()
    for k in range(24):
        y=-90+k*3.4
        after=y+3.4
        edge=57.+2.4*math.sin(y*.049)
        next_edge=57.+2.4*math.sin(after*.049)
        village.face(((edge,y,-16.49),(63.,y,-15.56),(63.,after,-15.56),(next_edge,after,-16.49)),m["grass"])
        village.face(((63.,y,-15.56),(79.,y,-13.88),(79.,after,-13.88),(63.,after,-15.56)),m["grass"])
        village.face(((79.,y,-13.88),(92.,y,-15.46),(92.,after,-15.46),(79.,after,-13.88)),m["far1"])
    rng=random.Random(124)
    for i in range(56):
        x=rng.uniform(63,71)
        y=rng.uniform(-81,-22)
        z=-15.+.105*(x-63)
        r=rng.uniform(.34,.74)
        village.box((x,y,z),(r,.61*r,.59*r),m["cabin"])
        y0,y1=y-.65*r,y+.65*r
        village.face(((x-r,y0,z+r*.58),(x+r,y0,z+r*.58),(x,y0,z+r)),m["rust"])
        village.face(((x-r,y0,z+r*.58),(x,y0,z+r),(x,y1,z+r),(x-r,y1,z+r*.58)),m["rust"])
        village.face(((x,y0,z+r),(x+r,y0,z+r*.58),(x+r,y1,z+r*.58),(x,y1,z+r)),m["rust"])
    village.object("Far shore roofs on the Alpnachstad side",collection)
