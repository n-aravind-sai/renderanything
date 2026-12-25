"""Procedural bench, hardware and materials. Coordinates in mm."""
import bpy,random,math
from math import cos,sin,pi,sqrt,radians
from mathutils import Vector as V,Quaternion as Q
rng=random.Random(51)
sc=bpy.context.scene
def col(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
def mat(name,hex,rough=.4,metal=0,grain=None,sz=(1,1,1),relief=.06):
    m=bpy.data.materials.new(name)
    m.diffuse_color=col(hex)
    m.use_nodes=True
    nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=col(hex)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if grain:
        def node(n,x,y):
            a=nt.nodes.new('ShaderNode'+n);a.location=(x,y);return a
        link=nt.links.new
        tc=node('TexCoord',-1200,0)
        v=node('VectorMath',-1020,0);v.operation='MULTIPLY'
        link(tc.outputs['Object'],v.inputs[0]);v.inputs[1].default_value=sz
        noise=node('TexNoise',-825,0)
        noise.inputs['Scale'].default_value=1
        noise.inputs['Detail'].default_value=4
        noise.inputs['Roughness'].default_value=.69
        noise.inputs['Distortion'].default_value=.25
        link(v.outputs[0],noise.inputs[0])
        ramp=node('ValToRGB',-550,120)
        for e,c,t in zip(ramp.color_ramp.elements,[hex,grain],[.295,.705]):
            e.color=col(c);e.position=t
        link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs['Base Color'])
        bump=node('Bump',-320,-200);bump.inputs['Strength'].default_value=.38;bump.inputs['Distance'].default_value=relief
        link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
    return m

def obj(n,data,p=(0,0,0),parent=None):
    a=bpy.data.objects.new(n,data)
    sc.collection.objects.link(a)
    if parent:a.parent=parent
    a.location=p
    return a
def group(n,p=(0,0,0),parent=None):return obj(n,None,p,parent)
def mesh(n,v,f,m,p=(0,0,0),par=None,bevel=0,sm=False):
    d=bpy.data.meshes.new(n)
    d.from_pydata(v,[],f);d.update()
    a=obj(n,d,p,par); d.materials.append(m)
    if sm:
        for face in d.polygons:face.use_smooth=len(face.vertices)<=4
    if bevel:
        b=a.modifiers.new('Edge radius','BEVEL');b.width=bevel;b.segments=3;b.harden_normals=True
        a.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return a
def box(n,p,size,m,b=0,par=None):
    x,y,z=[t/2 for t in size]
    return mesh(n,[(i*x,j*y,k*z) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m,p,par,b)
def cyl(n,p,r,h,m,b=0,par=None,axis='Z',N=40):
    a=mesh(n,[(r*cos(i*2*pi/N),r*sin(i*2*pi/N),z) for z in (-h/2,h/2) for i in range(N)],[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,N+(i+1)%N,N+i) for i in range(N)],m,p,par,b,N>8)
    if axis=='X':a.rotation_euler.y=pi/2
    if axis=='Y':a.rotation_euler.x=-pi/2
    return a
def bar(n,a,b,r,m,par=None):
    a,b=V(a),V(b)
    o=cyl(n,(a+b)/2,r,(b-a).length,m,0,par,N=20)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def line(n,points,r,m,par=None,loop=False):
    d=bpy.data.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=1
    s=d.splines.new('POLY');s.points.add(len(points)-1)
    for co,q in zip(points,s.points):q.co=(*co,1)
    s.use_cyclic_u=loop
    d.materials.append(m);return obj(n,d,parent=par)
def lathe(n,p,profile,m,par=None,N=48):
    v=[(r*cos(i*2*pi/N),r*sin(i*2*pi/N),z) for z,r in profile for i in range(N)]
    f=[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(len(profile)-1) for i in range(N)]
    return mesh(n,v,f,m,p,par,sm=True)
def light(n,p,target,power,color,w,h):
    d=bpy.data.lights.new(n,'AREA');d.energy=power*1e6;d.color=color;d.shape='RECTANGLE';d.size=w;d.size_y=h
    o=obj(n,d,p);o.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler();return o

steel=mat('Ground nickel','b9c7d1',.27,.96)
iron=mat('Blued steel','344356',.31,.84)
insert=mat('Bore','11191e',.45,.47)
brass=mat('Golden brass','d59a42',.3,.93)
grey=mat('Tool enamel','334749',.35,.13)
red=mat('Oxide red','ad4326',.39,.02)
black=mat('Outer casing','192126',.43,.1)
amber=mat('Lamp enamel','e8a832',.29,.12)
glow=mat('Luminous opal','fff5c9',.35)
bs=glow.node_tree.nodes.get('Principled BSDF')
bs.inputs['Emission Color'].default_value=(1,.74,.43,1);bs.inputs['Emission Strength'].default_value=3
def workshop():
    for o in list(sc.objects):
        if o.name=='Slate sweep' or o.type=='LIGHT':bpy.data.objects.remove(o,do_unlink=True)
    # Thick butcher block, vice overhang and worn front.
    wood=[mat('Beech '+str(i),a,.48,0,b,(.008,.39,.27),.38) for i,(a,b) in enumerate([('553018','ca955e'),('693b21','d09d68'),('5c361e','b9864c'),('714325','d6a068')])]
    for i in range(-8,4):
        box('Oiled beech',(-500,64*i,-31),(1300,63.8,62),wood[i%4],.8)
    for i in range(325):
        x,y=rng.uniform(-312,138),rng.uniform(-450,166)
        a=rng.uniform(-1.45,1.45);l=min(rng.uniform(4,87),148-x)
        line('Scoring',[(x,y,.02),(x+cos(a)*l,y+sin(a)*l,.02)],rng.uniform(.055,.24),rng.choice([wood[1],wood[2],iron]))
    box('Bench cabinet',(-485,-155,-485),(1210,680,841),grey,5)
    for i in range(6):
        z=-133-109*i
        box('Steel drawer',(124,-165,z),(9,631,103),grey,4)
        box('Finger pull',(133,-160,z+23),(15,381,15),steel,3)
    for x in [-92,92]:
        for y in [-62,62]:
            cyl('Clamping washer',(x,y,12),10,2,steel,.45)
            cyl('Anchor bolt',(x,y,16.5),8.6,7,iron,.6,N=6)
            cyl('Stud',(x,y,20),4.4,1.6,steel,.38)
    # A pair of shop spanners, ratchet sockets, loose fasteners and a steel scale.
    def spanner(p,a,scale):
        h=group('Box wrench',p);h.rotation_euler.z=a;h.scale=(scale,)*3
        box('Forged beam',(0,0,4),(144,14,7),steel,2,h)
        box('Recess',(0,0,7.4),(106,8,.45),iron,.18,h)
        for side in [-1,1]:
            x=side*79
            lathe('Ring',(x,0,0),[(0,9),(0,14),(1,15),(8,15),(9,14),(9,9),(8,8),(1,8),(0,9)],steel,h)
            lathe('Spline',(x,0,0),[(8,8.3),(8,7.1),(1,7.1),(1,8.3)],iron,h,N=12)
        return h
    spanner((27,-161,.2),.32,1)
    spanner((38,-205,.3),.32,.78)
    for k,r in enumerate([12,10,9,8]):
        x=104-27*k
        lathe('Chrome socket',(x,-101,0),[(0,r),(21,r),(22,r-1),(25,r-1),(26,r),(30,r),(31,r-1),(31,r-3),(11,r-3)],steel)
        cyl('Drive recess',(x,-101,15),r-2,5,insert,0,N=6)
    for i in range(9):
        x,y=rng.uniform(14,129),rng.uniform(-340,-262)
        lathe('Hex nut',(x,y,0),[(0,4),(0,6.8),(.5,7.3),(7.5,7.3),(8,6.8),(8,3.8),(0,3.8)],iron,N=6)
    ruler=group('Machinist rule',(-5,-329,1));ruler.rotation_euler.z=.04
    box('Brushed rule',(0,0,0),(316,26,1.8),steel,.4,ruler)
    for k in range(151):
        box('Tick',(k*2-150,10,1),(.35,5 if k%5 else 10,.12),insert,0,ruler)
    for x in [-220,-155]:
        cyl('Oiler',(x,119,48),27,96,red,4)
        cyl('Neck',(x,119,104),12,18,iron,1)
        bar('Spout',(x,119,110),(x+20,119,184),3,brass)
        cyl('Tin band',(x,119,46),27.3,26,steel,1)
    # Equipment wall and factory glazing at a second depth.
    box('Floor',(0,0,-927),(7000,7000,40),mat('Concrete','52524f',.7,0,'878279',(.05,)*3,.6))
    box('Wainscot',(0,1080,80),(5200,100,1900),grey)
    for x in range(-1700,1600,240):
        for z in [296,676]:
            box('Factory glass',(x,1017,z),(224,14,364),glow,4)
    for i in range(3):
        x=-1050+380*i
        box('Tool cabinet',(x,687,-250),(376,448,1300),iron,6)
        for j in range(8):
            z=350-j*63
            box('Drawer front',(x,458,z),(361,14,55),red if i==0 else grey,2)
            box('Handle rail',(x,449,z+11),(270,11,8),steel,2)
    # Articulated lamp behind the work.
    base=(-382,145)
    cyl('Lamp base',(*base,9),71,18,black,4)
    for y in [131,159]:
        bar('Lamp strut',(-382,y,16),(-434,y,295),7,iron)
        bar('Lamp strut',(-434,y,295),(-238,y,376),7,iron)
    for x,z in [(-382,24),(-434,295),(-238,376)]:cyl('Swivel',(x,145,z),19,52,black,2,axis='Y')
    lamp=group('Task lamp',(-218,145,335));lamp.rotation_euler.y=-.52
    lathe('Enamel shade',(0,0,0),[(-47,83),(-44,84),(-42,83),(14,50),(30,32),(36,26),(36,0)],amber,lamp)
    cyl('Lamp socket',(0,0,52),22,38,black,3,lamp)
    cyl('Diffuser',(0,0,-45),81,3,glow,.6,lamp)
    sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.36
    light('Glazing',(-205,150,660),(30,0,60),5.8,(.76,.88,1),470,240)
    light('Work light',(-191,112,285),(-62,-40,32),1.15,(1,.69,.42),130,114)
    light('Window bounce',(356,-316,300),(0,0,85),1.8,(1,.93,.86),240,340)
    light('Skylight strip',(580,320,510),(174,26,103),7.1,(.74,.86,1),430,114)
    light('Clerestory',(-580,-400,370),(-61,50,139),2.6,(.82,.92,1),125,520)
    cam=sc.camera
    aim=V((120,-2,103))
    cam.location=aim+V((.515,-.86,.74)).normalized()*1070
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=40.5
    cam.data.dof.use_dof=True
    cam.data.dof.focus_distance=1055
    cam.data.dof.aperture_fstop=.0052
    cam.data.dof.aperture_blades=8
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
