"""Blender/Vulkan picture pass for the approved Pilatus episode."""
import argparse
import json
import math
from pathlib import Path
import sys
import time

import bpy
import gpu
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pilatus_rtx_assets import (
    GRADE, GEAR_X, RADIUS, Mesh, empty, environs, gear, palette, railcar, rails_fixture, terrain, track,
)

ROOT=Path(__file__).resolve().parent.parent
WORK=ROOT/"renders/previews/pilatus-rtx"
APPROVED=ROOT/"renders/previews/motion-labs-vnext/pilatus-voice-first"
RTX="NVIDIA GeForce RTX 4050 Laptop GPU"
FPS=30


def blend(a,b,u):
    return a+(b-a)*u


def ease(a):
    u=min(1.,max(0.,a))
    return u*u*(3.-2.*u)


def mix3(a,b,u):
    return tuple(blend(x,y,u) for x,y in zip(a,b))


def look(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def collection(scene,name):
    group=bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group


def area(name,owner,position,target,power,color,size):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=power
    data.color=color
    data.shape="DISK"
    data.size=size
    obj=bpy.data.objects.new(name,data)
    owner.objects.link(obj)
    obj.location=position
    look(obj,target)
    return obj


def sun(owner):
    data=bpy.data.lights.new("Alpine afternoon sun","SUN")
    data.energy=3.25
    data.angle=math.radians(3.15)
    data.color=(1.,.93,.80)
    obj=bpy.data.objects.new(data.name,data)
    owner.objects.link(obj)
    obj.location=(-19,-14,22)
    look(obj,(0,2,0))


def sky(scene):
    world=bpy.data.worlds.new("Blue alpine sky and sun haze")
    world.use_nodes=True
    nodes=world.node_tree.nodes
    links=world.node_tree.links
    tex=nodes.new("ShaderNodeTexCoord")
    axis=nodes.new("ShaderNodeSeparateXYZ")
    ramp=nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.08
    ramp.color_ramp.elements[0].color=(.34,.54,.72,1)
    ramp.color_ramp.elements[1].position=.70
    ramp.color_ramp.elements[1].color=(.10,.30,.66,1)
    links.new(tex.outputs["Normal"],axis.inputs[0])
    links.new(axis.outputs["Z"],ramp.inputs[0])
    clouds=nodes.new("ShaderNodeTexNoise")
    clouds.inputs["Scale"].default_value=6.3
    clouds.inputs["Detail"].default_value=3.
    wisps=nodes.new("ShaderNodeValToRGB")
    wisps.color_ramp.elements[0].position=.53
    wisps.color_ramp.elements[1].position=.72
    wisps.color_ramp.elements[1].color=(.54,.54,.54,1)
    clouds_mix=nodes.new("ShaderNodeMixRGB")
    clouds_mix.inputs[2].default_value=(.76,.82,.83,1.)
    links.new(tex.outputs["Normal"],clouds.inputs["Vector"])
    links.new(clouds.outputs["Fac"],wisps.inputs[0])
    links.new(wisps.outputs[0],clouds_mix.inputs[0])
    links.new(ramp.outputs[0],clouds_mix.inputs[1])
    links.new(clouds_mix.outputs[0],nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value=.69
    scene.world=world
    studio=bpy.data.worlds.new("Cool engineering backdrop")
    studio.use_nodes=True
    studio.node_tree.nodes["Background"].inputs["Color"].default_value=(.035,.067,.090,1.)
    studio.node_tree.nodes["Background"].inputs["Strength"].default_value=.62
    return world,studio


def pane(builder,position,half,material):
    builder.box(position,half,material)


def cabin(owner,coach,m):
    a=Mesh()
    a.box((0,0,.51),(.994,5.68,.084),m["cabin"])
    for x in (-1.015,1.015):
        a.box((x,0,.74),(.035,5.70,.235),m["cabin"])
        for j in range(13):
            y=-5.51+j*.92
            a.rod((x,y,.78),(x*.91,y+.64,2.93),.047,m["frame"],sides=7)
        a.rod((x,-5.44,1.05),(x,5.56,1.05),.033,m["rail"],sides=8)
        a.rod((x*.92,-5.1,2.92),(x*.92,6.15,2.92),.042,m["rubber"],sides=8)
    a.box((0,.43,3.178),(.94,5.39,.057),m["cabin"])
    for x in (-.62,.62):
        a.rod((x,-5.0,3.097),(x,5.73,3.097),.031,m["light"],sides=8)
    a.box((0,5.85,.91),(1.008,.11,.366),m["cabin"])
    a.rod((0,5.963,1.21),(0,6.42,2.98),.037,m["frame"],sides=8)
    for x in (-.979,.979):
        a.rod((x,5.92,1.21),(x*.95,6.42,2.98),.057,m["frame"],sides=8)
    a.rod((-.93,6.42,2.991),(.93,6.42,2.991),.045,m["frame"],sides=8)
    a.box((0,5.65,1.17),(.4,.171,.085),m["frame"])
    for y in (-3.8,-2.17,-.53,1.11,2.75,4.29):
        for x in (-.63,.63):
            a.box((x,y,.915),(.28,.239,.084),m["seat"])
            a.box((x,y-.21,1.19),(.28,.053,.30),m["seat"])
            for side in (-1,1):
                a.rod((x+.24*side,y-.01,.58),(x+.24*side,y-.01,.89),.035,m["frame"])
    a.object("Saloon bearers, benches, window framing and bulkhead",owner,coach)


def darker_ghost(body):
    o=body.copy()
    o.data=body.data.copy()
    o.name="Registered cutaway glazing and outer shell"
    body.users_collection[0].objects.link(o)
    alphas=[]
    for idx,source in enumerate(body.data.materials):
        m=source.copy()
        m.surface_render_method="DITHERED"
        shader=m.node_tree.nodes.get("Principled BSDF")
        original=shader.inputs["Base Color"].default_value
        shader.inputs["Base Color"].default_value=(original[0]*.48+.011,original[1]*.63+.064,original[2]*.53+.081,1.)
        shader.inputs["Roughness"].default_value=.29
        alphas.append(shader.inputs["Alpha"])
        o.data.materials[idx]=m
    return o,alphas


class Episode:
    def __init__(self,scene):
        self.scene=scene
        self.clock=json.loads((APPROVED/"timing.json").read_text(encoding="utf-8"))
        self.cuts={b["id"]:b["frame"] for b in self.clock["beats"]}
        self.count=self.clock["count"]
        self.world,self.studio=sky(scene)
        self.env=collection(scene,"Pilatus landscape and right of way")
        self.train_area=collection(scene,"Stadler railcar")
        self.cabin=collection(scene,"Interior set")
        self.outer_lights=collection(scene,"Natural light")
        self.studio_lights=collection(scene,"Engineering lighting")
        self.top_set=collection(scene,"Conventional rack comparison")
        self.side_set=collection(scene,"Locher mechanism comparison")
        scope=collection(scene,"Camera")
        cam=bpy.data.cameras.new("Motion LAB portrait camera")
        cam.sensor_fit="VERTICAL"
        cam.sensor_height=31.
        cam.clip_start=.025
        cam.clip_end=600.
        self.camera=bpy.data.objects.new(cam.name,cam)
        scope.objects.link(self.camera)
        self.scene.camera=self.camera
        m=palette()
        self.slope=empty("48% rise over run",self.env)
        self.slope.rotation_euler.x=GRADE
        self.train=empty("Compatible track coordinates",self.train_area,self.slope)
        terrain(self.env,self.slope,m)
        environs(self.env,m)
        track(self.env,self.slope,m)
        self.body,self.wheels,self.drive,self.lettering=railcar(self.train_area,self.train,m)
        self.ghost,self.alphas=darker_ghost(self.body)
        cabin(self.cabin,self.train,m)
        sun(self.outer_lights)
        area("Sky fill reflected from lake",self.outer_lights,(-8,20,12),(0,15,2),1950,(.73,.88,1.),13)
        area("Warm bounce into the passenger compartment",self.outer_lights,(-1,19,9),(0,19,1),1030,(1.,.77,.54),8)
        self.top,self.top_gear=self.comparison(self.top_set,m,True)
        self.side,self.pair=self.comparison(self.side_set,m,False)
        for name,pos,color,energy,size in (
            ("Key softbox",(1.7,-2.0,2.8),(1.,.88,.71),310,3.1),
            ("Blue rim",(-1.9,1.7,1.28),(.47,.72,1.),174,1.9),
            ("Overhead strip",(.3,.7,3.),(.83,.94,1.),206,2.3),
        ):
            area(name,self.studio_lights,pos,(0,0,.16),energy,color,size)

    def comparison(self,owner,m,top):
        rig=empty("Rack test, local train coordinates",owner)
        rails_fixture(owner,rig,m,top)
        b=Mesh()
        b.box((0,0,-.46),(3.45,7.8,.075),m["studio"])
        for x in (-.60,.60):
            b.box((x,0,-.264),(.15,6.99,.049),m["fixture"])
        b.object("Matte work surface and rig side supports",owner,rig)
        if top:
            rotor=gear("Conventional pinion",m["gear1"],m["chrome"],owner,rig,axis="x")
            return rig,rotor
        pair=[]
        for side,paint in ((-1,m["gear1"]),(1,m["gear2"])):
            rotor=gear("Horizontal pinion with underside contact disc",paint,m["chrome"],owner,rig,disc=m["disc"])
            pair.append((side,rotor))
        return rig,pair

    def camera_at(self,eye,target,lens,root=None):
        if root is not None:
            root.update_tag()
            bpy.context.view_layer.update()
            eye=root.matrix_world@Vector(eye)
            target=root.matrix_world@Vector(target)
        self.camera.location=eye
        self.camera.data.lens=lens
        look(self.camera,target)

    def move_train(self,y):
        self.train.location.y=y
        for wheel in self.wheels:
            wheel.rotation_euler.x=-y/.20
        for side,gear in self.drive:
            gear.rotation_euler.z=side*y/RADIUS

    def switch(self,world,train=False,cabin=False,top=False,side=False):
        for owner,shown in (
            (self.env,world),(self.train_area,train),(self.cabin,cabin),(self.outer_lights,world),
            (self.studio_lights,not world),(self.top_set,top),(self.side_set,side),
        ):
            owner.hide_render=not shown
        self.scene.world=self.world if world else self.studio
        self.body.hide_render=cabin
        self.ghost.hide_render=True
        for name in self.lettering:
            name.hide_render=cabin

    def opening(self,camera,y):
        self.switch(True,train=True)
        self.move_train(y)
        eye=mix3((-10.75,10.55,3.72),(-5.75,11.25,1.55),camera)
        focus=mix3((0,1.58,1.86),(0,3.23,.89),camera)
        self.camera_at(eye,focus,blend(24.0,26.1,camera),self.train)

    def apply(self,f):
        c=self.cuts
        if f<c["route"]:
            p=f/c["route"]
            self.opening(ease((p-.08)/.88),3.9+8.0*p)
        elif f<c["top-mesh"]:
            p=(f-c["route"])/(c["top-mesh"]-c["route"])
            cabin=f>=255
            self.switch(True,train=True,cabin=cabin)
            self.move_train(13.4+8.4*p)
            if cabin:
                k=ease((f-255)/90)
                self.camera_at(mix3((.34,1.20,1.65),(.30,2.57,1.75),k),
                               mix3((-.13,6.04,1.64),(-.09,6.1,1.62),k),23.2,self.train)
            else:
                k=ease(p/.58)
                self.camera_at(mix3((-12.5,-12.,18.),(-10.8,-7.2,13.6),k),
                               (0,5.6,.61),24.5,self.train)
        elif f<c["locher"]:
            warning=f>=c["climb-out"]
            self.switch(False,top=True)
            if warning:
                progress=(f-c["climb-out"])/(c["locher"]-c["climb-out"])
                self.top.rotation_euler.x=blend(.154,GRADE,ease(progress/.36))
                disengaged=.147*ease((progress-.38)/.34)
                along=.72+.39*ease(progress/.40)
            else:
                progress=(f-c["top-mesh"])/(c["climb-out"]-c["top-mesh"])
                self.top.rotation_euler.x=.154
                along=-.16+.88*ease(progress)
                disengaged=0.
            self.top_gear.location=(0.,along,.147+RADIUS+disengaged)
            self.top_gear.rotation_euler.x=-along/RADIUS
            self.camera_at((1.63,along+.87,1.02),(0,along,.135 if not warning else .18),37.0,self.top)
        elif f<c["summit"]:
            first=c["locher"]
            if f<825:
                self.switch(True,train=True)
                u=ease((f-first)/55)
                self.move_train(25.4+(f-first)*.068)
                eye=mix3((-5.60,9.25,2.34),(-3.55,6.28,.63),u)
                focus=mix3((0,2.83,1.32),(0,3.40,.23),u)
                self.camera_at(eye,focus,blend(25.,27.2,u),self.train)
                if f>=790:
                    v=ease((f-790)/30.0)
                    self.ghost.hide_render=False
                    self.body.hide_render=True
                    for name in self.lettering:
                        name.hide_render=True
                    for alpha in self.alphas:
                        alpha.default_value=blend(1.,.12,v)
            else:
                self.switch(False,side=True)
                u=ease((f-825)/(c["summit"]-825))
                lower=ease((f-895)/100)
                self.side.rotation_euler.x=GRADE
                along=-.25+.84*u
                for direction,rotor in self.pair:
                    rotor.location=(direction*GEAR_X,along,.124)
                    rotor.rotation_euler.z=direction*(along/RADIUS+.064)
                self.camera_at(mix3((1.29,along-1.05,1.83),(1.50,along-.79,.344),lower),
                               (0,along+.015,.105),blend(30.,34.9,lower),self.side)
        else:
            span=self.count-1-c["summit"]
            p=(f-c["summit"])/span
            self.opening(.52*(1.-ease(p)),3.9-6.0*(1.-p))
        bpy.context.view_layer.update()

    def screen(self,root,point):
        p=world_to_camera_view(self.scene,self.camera,root.matrix_world@Vector(point))
        return round(p.x*1080,2),round((1.-p.y)*1920,2),round(p.z,3)

    def anchors(self,f):
        c=self.cuts
        if f<c["route"] or f>=c["summit"]:
            return {"rack":self.screen(self.train,(0,5.85,.154))}
        if f<255:
            return {"route":[self.screen(self.train,(0,-20+j*1.31,.22)) for j in range(37)]}
        if f<c["top-mesh"]:
            return {"passenger_foot":self.screen(self.train,(-.42,4.36,.60)),
                    "passenger_head":self.screen(self.train,(-.42,4.36,2.05)),
                    "rail":self.screen(self.train,(-.88,4.88,1.08))}
        if f<c["locher"]:
            y=self.top_gear.location.y
            return {"rack":self.screen(self.top,(0,y+.16,.16)),
                    "mesh":self.screen(self.top,(0,y,.155)),
                    "gear":self.screen(self.top,tuple(self.top_gear.location))}
        if f<825:
            return {"rack":self.screen(self.train,(0,3.28,.145))}
        y=self.pair[0][1].location.y
        return {key:self.screen(self.side,point) for key,point in (
            ("rack",(0,y+.36,.145)),("warm",(-GEAR_X,y,.124)),("cool",(GEAR_X,y,.124)),
            ("disc",(GEAR_X+.06,y-.15,.035)),
        )}


def settings(scene,percent,samples):
    scene.render.engine="BLENDER_EEVEE"
    scene.eevee.taa_render_samples=samples
    scene.render.resolution_x=1080
    scene.render.resolution_y=1920
    scene.render.resolution_percentage=percent
    scene.render.fps=FPS
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=13
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=.09
    scene.render.use_file_extension=True


def gpu_report():
    device=gpu.platform.renderer_get()
    backend=gpu.platform.backend_type_get()
    vendor=gpu.platform.vendor_get()
    print("VERIFIED_GPU",vendor,device,backend,flush=True)
    if device!=RTX or str(backend)!="VULKAN" or "NVIDIA" not in vendor:
        raise RuntimeError(f"Requested NVIDIA Vulkan renderer, received {device} ({backend})")
    return {"renderer":device,"vendor":vendor,"backend":str(backend),"fallback":False}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--frames")
    p.add_argument("--percent",type=int,default=100)
    p.add_argument("--samples",type=int,default=24)
    p.add_argument("--output",default="frames")
    p.add_argument("--inspect-ends",action="store_true")
    cfg=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    output=WORK/cfg.output
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    settings(scene,cfg.percent,cfg.samples)
    episode=Episode(scene)
    if cfg.frames is None:
        frames=range(episode.count)
    else:
        frames=[]
        for s in cfg.frames.split(","):
            a,_,b=s.partition("-")
            frames.extend(range(int(a),int(b or a)+1))
    start=time.perf_counter()
    device=None
    anchors={}
    for n,f in enumerate(frames):
        scene.frame_set(f+1)
        episode.apply(f)
        anchors[str(f)]=episode.anchors(f)
        path=output/f"{f:04}.png"
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        if device is None:
            device=gpu_report()
            (output/"gpu.json").write_text(json.dumps(device,indent=2),encoding="utf-8")
        if n%30==0:
            print(f"FRAME {f:04}/{episode.count-1} AT {time.perf_counter()-start:.1f}s",flush=True)
    (output/"anchors.json").write_text(json.dumps(anchors,separators=(",",":")),encoding="utf-8")
    if cfg.inspect_ends:
        episode.switch(True,train=True)
        episode.move_train(12.)
        for side,name in ((1,"uphill-cab"),(-1,"downhill-cab")):
            episode.camera_at((-2.6,side*11.7,2.6),(0,side*4.68,1.95),27.,episode.train)
            scene.render.filepath=str(output/f"{name}.png")
            bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()
