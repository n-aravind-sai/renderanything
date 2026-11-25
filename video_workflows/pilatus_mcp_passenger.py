"""Low-poly passenger and three-second cabin render, invoked by Blender MCP Ultra."""
import math
from pathlib import Path

import bpy
from mathutils import Vector

import pilatus_rtx as original
from pilatus_rtx_assets import Mesh, empty, material

OUT=original.WORK/"passenger-mcp"
FRAMES=range(255,345)


def oval(name,owner,parent,pos,size,mat,segments=12,rings=8):
    mesh=Mesh()
    def at(i,k):
        phi=math.pi*i/rings
        t=math.tau*k/segments
        return (math.sin(phi)*math.cos(t),math.sin(phi)*math.sin(t),math.cos(phi))
    for i in range(rings):
        for k in range(segments):
            a,b,c,d=at(i,k),at(i+1,k),at(i+1,k+1),at(i,k+1)
            face=(a,b,c) if i==0 else (a,b,d) if i==rings-1 else (a,b,c,d)
            mesh.face(face,mat)
    ob=mesh.object(name,owner,parent)
    ob.location=pos
    ob.scale=size
    return ob


def capsule(name,owner,parent,r0,r1,mat):
    b=Mesh()
    b.rod((0,0,-.5),(0,0,.5),r0,mat,tip=r1,sides=9)
    return b.object(name,owner,parent)


def place(obj,a,b):
    a,b=Vector(a),Vector(b)
    axis=b-a
    obj.location=(a+b)*.5
    obj.rotation_euler=axis.to_track_quat("Z","Y").to_euler()
    obj.scale.z=axis.length+.025


class Passenger:
    def __init__(self,episode):
        self.owner=original.collection(episode.scene,"3D passenger – MCP test")
        self.base=empty("Passenger standing on the saloon floor",self.owner,episode.train)
        self.base.location=(-.177,4.12,.604)
        self.body=empty("Jacket and arms",self.owner,self.base)
        self.head=empty("Look to the track",self.owner,self.body)
        self.head.location=(.014,-.005,1.36)
        skin=material("Warm matte skin","c78b6a",0,.75)
        ear=material("Ear and cheek accents","b77558",0,.80)
        hair=material("Dark brown hair","392e28",0,.84)
        cap=material("Rust-red travel cap","a85143",0,.82)
        seam=material("Cap seam and eyelids","663d34",0,.88)
        eye=material("Warm ivory sclera","f1e3cf",0,.67)
        pupil=material("Deep brown irises","312821",0,.73)
        cloth=material("Sage canvas hiking jacket","687552",0,.81)
        cuff=material("Dark olive pockets and cuffs","4b5a44",0,.84)
        trim=material("Sage collar trim","8e9a72",0,.76)
        jeans=material("Slate canvas trousers","47565b",0,.83)
        leather=material("Brown hiking boot and pack","675143",0,.76)
        sole=material("Dark rubber boot soles","333734",0,.92)
        copper=material("Brass zipper","b99c71",.32,.56)
        self.skin=skin
        def blob(name,p,at,size,mat,n=12,r=8):
            return oval(name,self.owner,p,at,size,mat,n,r)
        torso=Mesh()
        for z,rx,ry,z2,rx2,ry2 in (
            (.716,.138,.091,.88,.158,.101),(.88,.158,.101,1.12,.176,.102),
            (1.12,.176,.102,1.214,.119,.075), (1.214,.119,.075,1.237,.077,.067),
        ):
            for j in range(10):
                a,b=j*math.tau/10,(j+1)*math.tau/10
                def at(w,r,d,k): return (r*math.cos(k),d*math.sin(k),w)
                torso.face((at(z,rx,ry,a),at(z,rx,ry,b),at(z2,rx2,ry2,b),at(z2,rx2,ry2,a)),cloth)
        torso.rod((0,0,1.224),(0,0,1.302),.063,skin,sides=10)
        torso.rod((0,-.103,.759),(0,-.105,1.20),.009,copper,sides=6)
        for x in (-.081,.081):
            torso.box((x,-.100,.922),(.052,.008,.033),cuff)
            torso.rod((x*.58,-.062,1.207),(x*1.38,-.098,1.124),.015,trim,sides=6)
            torso.rod((x*.96,.102,1.169),(x*1.28,-.109,1.085),.012,leather,sides=6)
        torso.object("Cut and sewn olive jacket",self.owner,self.body)
        blob("Small day pack",self.body,(0,.122,1.01),(.132,.090,.195),leather)
        for side in (-1,1):
            x=side*.094
            y=-.023*side
            b=Mesh()
            b.rod((x*.75,0,.82),(x,y,.475),.071,jeans,tip=.069,sides=10)
            b.rod((x,y,.48),(x,y,.114),.068,jeans,tip=.049,sides=10)
            b.object("Planted trousers and tread",self.owner,self.base)
            blob("Low-profile tread",self.base,(x,y-.060,.030),(.074,.136,.024),sole)
            blob("Hiking boot",self.base,(x,y-.055,.075),(.072,.132,.062),leather)
        blob("Face, sculpted low-poly planes",self.head,(0,0,0),(.110,.096,.148),skin,16,10)
        blob("Jaw",self.head,(0,-.023,-.048),(.089,.081,.091),skin)
        blob("Hair at the nape",self.head,(0,.038,.052),(.113,.079,.116),hair)
        blob("Nose",self.head,(0,-.096,-.006),(.025,.033,.030),skin,8,5)
        for sign in (-1,1):
            blob("Ear",self.head,(sign*.104,-.003,-.007),(.022,.021,.032),ear,8,6)
            blob("Eye",self.head,(sign*.042,-.080,.019),(.034,.021,.015),eye,10,6)
            blob("Iris",self.head,(sign*.042+.009,-.100,.020),(.012,.005,.012),pupil,8,6)
            blob("Brow",self.head,(sign*.045,-.084,.045),(.035,.012,.007),hair,8,5)
        blob("Closed mouth",self.head,(.005,-.100,-.057),(.036,.007,.006),seam,10,5)
        blob("Red cap crown",self.head,(0,.002,.108),(.123,.105,.072),cap)
        blob("Curved cap brim",self.head,(0,-.083,.090),(.126,.104,.013),cap,16,6)
        blob("Cap button",self.head,(0,.004,.178),(.015,.015,.010),seam,10,5)
        self.arms=[]
        for _ in (-1,1):
            upper=capsule("Upper sleeve",self.owner,self.body,.054,.048,cloth)
            lower=capsule("Forearm sleeve",self.owner,self.body,.047,.036,cloth)
            hand=blob("Hand",self.body,(0,0,0),(.045,.033,.044),skin,10,6)
            self.arms.append((upper,lower,hand))

    def apply(self,f):
        q=original.ease((f-255)/74)
        self.body.rotation_euler.z=.70+.13*q
        self.body.rotation_euler.x=-.014*math.sin((f-255)*.106)
        self.head.rotation_euler.z=.16+.56*q
        self.head.rotation_euler.x=-.06-.17*q
        self.body.update_tag()
        bpy.context.view_layer.update()
        target=self.body.matrix_world.inverted() @ (self.base.parent.matrix_world @ Vector((-.371,4.074,1.492)))
        for i,(upper,lower,hand) in enumerate(self.arms):
            side=-1 if i==0 else 1
            shoulder=Vector((side*.152,-.005,1.155))
            relaxed=Vector((-.197,-.097,.842)) if i==0 else Vector((.122,-.122,.921))
            end=relaxed.lerp(target,original.ease((f-255)/23)) if i==0 else relaxed
            reach=end-shoulder
            direction=reach.normalized()
            bend=direction.cross(Vector((0,-1,0))).normalized()*side
            elbow=(shoulder+end)*.5+bend*math.sqrt(max(.003,.294**2-reach.length_squared*.25))
            place(upper,shoulder,elbow)
            place(lower,elbow,end)
            hand.location=end


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"frames").mkdir(exist_ok=True)
    # Keep the loaded add-on and its main-thread request loop alive.
    for obj in list(bpy.context.scene.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    scene=bpy.context.scene
    original.settings(scene,100,24)
    episode=original.Episode(scene)
    actor=Passenger(episode)
    episode.apply(277)
    actor.apply(277)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"pilatus-3d-passenger.blend"))
    for f in FRAMES:
        scene.frame_set(f+1)
        episode.apply(f)
        actor.apply(f)
        scene.render.filepath=str(OUT/"frames"/f"{f:04}.png")
        bpy.ops.render.render(write_still=True)
        if f==FRAMES.start:
            original.gpu_report()
    print(f"Finished {len(FRAMES)} frames with {sum(len(o.data.polygons) for o in actor.owner.objects if o.type=='MESH')} character faces")
