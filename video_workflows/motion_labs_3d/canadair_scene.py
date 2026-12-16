"""Canadair CL-415, lake approach, and continuous scoop-to-tank proof."""

import json
import math
from pathlib import Path
import random

import bpy
from mathutils import Vector

from episodes import FPS, SIZE
from world import Stage, area, box, clamp, cylinder, ease, empty, fade, group, material, mix, surface, tube


# Longitudinal axis, half-beam, keel, and crown of the amphibious fuselage.
HULL = ((-10,.07,1.38,1.55),(-9.45,.29,1.20,2.02),(-8.1,.58,.84,2.48),
        (-6.5,.94,.55,3.04),(-4.8,1.29,.33,3.32),(-3.25,1.47,.25,3.45),
        (-3.19,1.48,.04,3.45),(-1.6,1.53,.02,3.48),(1.7,1.54,.025,3.48),
        (4.7,1.50,.08,3.40),(6.4,1.33,.31,3.24),(7.66,1.08,.52,2.92),
        (8.86,.77,.74,2.47),(9.56,.41,1.00,2.15),(9.91,.05,1.43,1.64))


def palettes():
    colors = {
        'Paint | Canadair yellow': ('f0b91b',.16,.32), 'Paint | signal red': ('b83a24',.15,.36),
        'Paint | trim ivory': ('e4e0c7',.12,.45), 'Glass | cockpit': ('122831',.28,.22),
        'Mechanical | slate': ('263942',.22,.43), 'Mechanical | aluminum': ('a4afb0',.56,.34),
        'Gold | witness': ('f2a63e',.26,.35), 'Riser | interior': ('465968',.34,.5),
        'Water | liquid inside': ('1dbad0',.14,.29), 'Water | foam': ('d4ebec',.0,.75),
        'Water | pale wash': ('83b6c0',.0,.46), 'Rubber | matte': ('253139',.04,.64),
        'Lake | moving ripples': ('367788',.33,.33), 'Woodlands | near': ('405f48',.0,.92),
        'Woodlands | slopes': ('566b58',.0,.93), 'Woodlands | distant': ('748673',.0,.96),
        'Shore | stone': ('a8a696',.0,.88), 'Structural | cut edge': ('efddb2',.09,.49),
    }
    return {name: material(name, *params) for name, params in colors.items()}


def skin(row, angle, offset=0):
    x, radius, floor, crown = row
    z = (floor + crown) / 2 + ((crown-floor)/2 + offset) * math.sin(angle)
    side = (radius + offset) * math.cos(angle)
    if math.sin(angle) < -.35:
        side *= 1.0 + .20 * (1.0 + math.sin(angle))
    return (x, side, z)


def fuselage(owner, parent, paint, red, cream, glass):
    sections = 56
    rings = [[skin(row, i*math.tau/sections) for i in range(sections)] for row in HULL]
    verts = [v for ring in rings for v in ring]
    parts = [[], []]
    for k in range(len(HULL)-1):
        for i in range(sections):
            mid = (i+.5)*math.tau/sections
            removable = -4.82 <= HULL[k][0] < 4.7 and math.cos(mid) < .08 and math.sin(mid) < .70
            j = (i+1) % sections
            parts[int(removable)].append(((k*sections+i,k*sections+j,(k+1)*sections+j,(k+1)*sections+i),
                                         1 if math.sin(mid) < -.68 else 2 if -.68 <= math.sin(mid) < -.55 else 0))
    panel = None
    for name, partition in zip(('Painted amphibious hull','Near fuselage skin'), parts):
        panel = surface(name,verts,[f for f,_ in partition],paint,owner,parent)
        panel.data.materials.append(red)
        panel.data.materials.append(cream)
        for face, (_, material_index) in zip(panel.data.polygons, partition):
            face.use_smooth = True
            face.material_index = material_index
    for sign in (-1,1):
        for start, stop, low, high in ((6.45,7.17, .14,.51),(7.27,7.96,.17,.52),(8.05,8.60,.20,.53)):
            vertices = []
            for x, a in ((start,low),(stop,low+.045),(stop,high),(start,high-.020)):
                left,right = next((a,b) for a,b in zip(HULL,HULL[1:]) if a[0]<=x<=b[0])
                row = mix(left,right,(x-left[0])/(right[0]-left[0]))
                vertices.append(skin(row,a if sign>0 else math.pi-a,.030))
            surface('Segmented cockpit glazing',vertices,[(0,1,2,3)],glass,owner,parent)
        box('Cabin side hatch',(4.8,sign*1.48,1.74),(.82,.035,1.11),paint,owner,parent,.045)
        box('Hatch window',(5.0,sign*1.504,1.98),(.41,.024,.36),glass,owner,parent,.034)
    return panel


def foil(name, rows, paint, owner, parent):
    vertices = []
    for x,y,z,chord,depth in rows:
        for fraction, z_offset in ((0,0),(.15,.45),(.44,.53),(.82,.22),(1,0),(.74,-.20),(.29,-.35),(.07,-.19)):
            vertices.append((x-chord*fraction,y,z+depth*z_offset))
    faces = [tuple(reversed(range(8)))]
    for k in range(len(rows)-1):
        faces.extend((k*8+i,k*8+(i+1)%8,(k+1)*8+(i+1)%8,(k+1)*8+i) for i in range(8))
    faces.append(tuple(range((len(rows)-1)*8,len(rows)*8)))
    obj = surface(name,vertices,faces,paint,owner,parent)
    for p in obj.data.polygons:
        p.use_smooth = len(p.vertices)==4
    return obj


def nacelle(label, y, mats, owner, parent):
    yellow, red, slate, aluminum = mats
    stations = ((-.55,.12),(.02,.38),(1.09,.56),(2.25,.65),(3.18,.59),(3.69,.35))
    seg = 36
    coords = [(x,y+r*math.cos(i*math.tau/seg),3.72+r*.82*math.sin(i*math.tau/seg))
              for x,r in stations for i in range(seg)]
    faces = [(k*seg+i,k*seg+(i+1)%seg,(k+1)*seg+(i+1)%seg,(k+1)*seg+i)
             for k in range(len(stations)-1) for i in range(seg)]
    obj = surface(label,coords,faces,yellow,owner,parent)
    for p in obj.data.polygons:
        p.use_smooth = True
    cylinder('Spinner hub',(3.44,y,3.72),(4.01,y,3.72),.24,aluminum,owner,parent,32)
    rotor = empty('Four-blade propeller',owner,parent)
    rotor.location = (3.73,y,3.72)
    for i in range(4):
        blade = [(0,-.09,.12),(-.03,.18,.46),(-.07,.24,1.25),(-.07,.13,1.87),(0,-.09,1.79),(0,-.19,.65)]
        base = surface('Scimitar propeller blade',blade,[tuple(range(6))],slate,owner,rotor)
        base.rotation_euler.x = i*math.tau/4
        tip = surface('Safety paint on blade tip',[(0,.168,1.60),(-.072,.13,1.87),(0,-.09,1.79),(0,-.116,1.60)],
                      [(0,1,2,3)],red,owner,rotor)
        tip.rotation_euler.x = base.rotation_euler.x
    return rotor


def aircraft(owner, m):
    craft = empty('CL-415 | aircraft root',owner)
    yellow,red,cream,glass,slate,alum = list(m.values())[:6]
    panel = fuselage(owner,craft,yellow,red,cream,glass)
    rotors = []
    obscurers = []
    for side in (-1,1):
        foil('Straight high wing',[(2.7,side*y,z,c,h) for y,z,c,h in
                                  ((0,3.42,4.25,.64),(5.2,3.54,4.08,.57),(9.2,3.71,3.43,.39),
                                   (13.17,3.95,2.22,.27),(14.08,4.03,1.44,.15))],yellow,owner,craft)
        foil('Red wingtip',[(2.72,side*y,z,c,h) for y,z,c,h in ((13.70,3.99,1.75,.22),(14.3,4.07,1.35,.14))],red,owner,craft)
        pylon=tube('Wing float pylon',[(.4,side*12.35,3.99),(.34,side*12.52,2.76)],.15,cream,owner,craft)
        float_body=foil('Wing stabilizer float',[(2.0,side*y,z,c,h) for y,z,c,h in
                                        ((12.16,2.66,2.51,.48),(12.52,2.61,2.90,.83),(12.87,2.65,2.49,.48))],
             red,owner,craft)
        if side<0:
            obscurers.extend((pylon,float_body))
        foil('High horizontal stabilizer',[(-6.7,side*y,z,c,h) for y,z,c,h in
                                          ((.1,4.89,2.57,.29),(2.7,4.98,2.15,.25),(4,5.03,1.20,.16))],
             yellow,owner,craft)
        rotors.append(nacelle('Turboprop nacelle',side*4.42,(yellow,red,slate,alum),owner,craft))
    tail = surface('Tall CL-415 vertical fin',[(-5.77,0,2.18),(-7.79,0,7.03),(-9.70,0,7.03),
                                              (-9.80,0,2.55),(-10.02,0,1.57)],[(0,1,2,3,4)],red,owner,craft)
    tail.modifiers.new('Fin shell','SOLIDIFY').thickness = .25
    tail.modifiers.new('Soft panel edge','BEVEL').width = .067
    surface('Cream fin band',[(-7.65,-.13,6.42),(-9.71,-.13,6.42),(-9.68,-.13,6.69),(-7.74,-.13,6.69)],
            [(0,1,2,3)],cream,owner,craft)
    return craft,panel,rotors,obscurers


def proof(owner, craft, m):
    slate=m['Mechanical | slate']; gray=m['Mechanical | aluminum']; water=m['Water | liquid inside']
    gold=m['Gold | witness']; cut=m['Structural | cut edge']
    parts = empty('Cutaway assembly',owner,craft)
    liquid = []
    mouths = []
    flows = []
    tracers = []
    for sign in (-1,1):
        y = sign*.79
        for x in (-2.4,-.25,1.95):
            box('Tank compartment divider',(x,y,1.48),(.08,.94,1.49),slate,owner,parts,.018)
        box('Visible rear tank wall',(-.24,y+.42,1.49),(4.46,.095,1.53),slate,owner,parts,.033)
        box('Tank floor',(-.24,y,.72),(4.51,.92,.14),gray,owner,parts,.03)
        for x in (-1.33,.81):
            volume = box('Water payload in compartment',(0,0,0),(2.04,.76,1),water,owner,parts,.022)
            volume.location = (x,y-.02,.80)
            liquid.append(volume)
        for z in (.78,2.22):
            tube('Sectioned wall rim',[(-2.41,y-.43,z),(1.96,y-.43,z)],.046,cut,owner,parts)
        for x in (-2.41,1.96):
            tube('Sectioned tank edge',[(x,y-.43,.76),(x,y-.43,2.24)],.044,cut,owner,parts)
        runner = [(-3.11,y,.22),(-3.28,y,.54),(-3.28,y,1.81),(-2.75,y,2.36),(-2.03,y,2.36),(-2.01,y,2.10)]
        tube('Riser path | illustrated hardware',[(x,cy+.065,z) for x,cy,z in runner],.16,m['Riser | interior'],owner,parts)
        flows.append(tube('Cyan flow through riser',[(x,cy-.057,z) for x,cy,z in runner],.104,water,owner,parts))
        if sign < 0:
            pulse=material('Pale highlights within moving water','79e3ec',.1,.35,emission=.13)
            tracer_path=[Vector((x,cy-.145,z)) for x,cy,z in runner]
            for k in range(9):
                tracer=box('Moving water highlight',(0,0,0),(.077,.067,.143),pulse,owner,parts,.019)
                tracers.append((tracer,tracer_path))
        scoop = empty('Extendable scoop',owner,parts)
        scoop.location = (-3.11,y,.12)
        tube('Scoop elbow',[(.27,0,-.04),(0,0,-.04),(-.13,0,.091),(-.13,0,.24)],
             .132,gold,owner,scoop)
        cylinder('Forward-facing scoop mouth',(.278,0,-.04),(.281,0,-.04),.103,slate,owner,scoop,24)
        flows.append(tube('Surface flow into open scoop',[(.96,0,-.045),(.28,0,-.045),(0,0,-.045),(-.13,0,.12)],
                          .065,water,owner,scoop))
        mouths.append(scoop)
    for z in (.87,1.17,1.47,1.77,2.07):
        box('Witness tick',(2.29,-1.22,z),(.28,.07,.038),gold,owner,parts,.014)
    box('Full-load witness tick',(2.22,-1.227,2.13),(.54,.08,.065),gold,owner,parts,.016)
    return parts,liquid,mouths,flows,tracers


def lake_material(mat):
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    coords = nodes.new('ShaderNodeTexCoord')
    ripple = nodes.new('ShaderNodeTexNoise')
    ripple.inputs['Scale'].default_value = 2.1
    ripple.inputs['Detail'].default_value = 3.2
    ripple.inputs['Roughness'].default_value = .62
    links.new(coords.outputs['Object'],ripple.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .20
    ramp.color_ramp.elements[0].color = (.029,.103,.133,1)
    ramp.color_ramp.elements[1].position = .81
    ramp.color_ramp.elements[1].color = (.106,.280,.321,1)
    links.new(ripple.outputs['Fac'],ramp.inputs[0])
    links.new(ramp.outputs[0],shader.inputs['Base Color'])
    links.new(ramp.outputs[0],shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value = .19
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .25
    bump.inputs['Distance'].default_value = .040
    links.new(ripple.outputs['Fac'],bump.inputs['Height'])
    links.new(bump.outputs[0],shader.inputs['Normal'])


def landscape(owner, m):
    rng = random.Random(17869)
    lake = m['Lake | moving ripples']
    lake_material(lake)
    far = box('Clean lake surface, far side',(165,52,-.035),(1500,105,.06),lake,owner,None,0)
    near = box('Continuous lake surface, foreground',(165,-330,-.037),(1500,660,.06),lake,owner,None,0)
    river_section = box('Sectioned foreground lake',(165,-330,-.52),(1500,660,.06),lake,owner,None,0)
    for ridge in range(3):
        near_y = 74 + ridge*101
        vertices=[]
        for i in range(278):
            x=-480+i*4.6
            crest=(18+ridge*16)+(8+ridge*6)*math.sin(x*.011+ridge*1.38)+3.5*math.sin(x*.031)+1.25*math.sin(x*.105)
            for j in range(16):
                u=j/15
                vertices.append((x,near_y+8*math.sin(x*.018)+108*u,
                                 crest*math.sin(math.pi*u)**1.17-1.2 + .32*math.sin(x*.47+j*1.3)*math.sin(math.pi*u)))
        colors=('40584a','61715f','748778')
        mat=material(f'Hillside forest shade {ridge}',colors[ridge],0,.86,(colors[ridge],('616c4f','8e9272','a0ab8b')[ridge],5.2,.28),.16)
        terrain=surface('Rolling wooded reservoir',vertices,[(16*i+j,16*(i+1)+j,16*(i+1)+j+1,16*i+j+1)
                        for i in range(277) for j in range(15)],mat,owner)
        for face in terrain.data.polygons:
            face.use_smooth=True
    material_tree = [material(f'Tree foliage {i}',value,0,.89,(value,'617957',7,.33),.13) for i,value in enumerate(
        ('374d38','3b5741','425f42','4b6648','53694c','344e3a'))]
    vertices,faces,indices = [],[],[]
    for i in range(3400):
        x = rng.uniform(-360,740)
        u=rng.uniform(.055,.55)
        y=74+8*math.sin(x*.018)+108*u
        z=(18+8*math.sin(x*.011)+3.5*math.sin(x*.031)+1.25*math.sin(x*.105))*math.sin(math.pi*u)**1.17-1.45
        radius,height=rng.uniform(.8,2.05),rng.uniform(2.4,6.5)
        for layer in range(4):
            k = len(vertices); b=z+height*(.18+.175*layer); r=radius*(1-.22*layer)
            for a in range(7):
                angle=a*math.tau/7+layer*.37
                scale=r*rng.uniform(.76,1.23)
                vertices.append((x+scale*math.cos(angle),y+scale*math.sin(angle),b+rng.uniform(-.27,.27)))
            vertices.append((x+r*.11,y,b+height*.45))
            faces.extend((k+a,k+(a+1)%7,k+7) for a in range(7))
            indices.extend([rng.randrange(len(material_tree))]*7)
    trees = surface('Merged shoreline conifers',vertices,faces,material_tree[0],owner)
    for mat in material_tree[1:]:
        trees.data.materials.append(mat)
    for polygon, index in zip(trees.data.polygons,indices):
        polygon.material_index = index
    return near,river_section


def spray(owner, m):
    wake=empty('Moving wake and spray',owner)
    for sign in (-1,1):
        for offset, color in ((0,'Water | foam'),(.44,'Water | pale wash'),(.84,'Water | foam')):
            points=[]
            for i in range(40):
                u=i/39
                x=3.17-27.8*u
                y=(1.38+6.25*u+offset*(.29+u))*sign
                wobble=.06*math.sin(i*2.7+offset)
                width=.52*(1-u)**.8*(.65+.35*math.sin(i*2.21)**2)
                points.extend(((x,y+wobble,.036),(x,y+sign*width+wobble,.043)))
            surface('Tapered hull wake',points,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(39)],m[color],owner,wake)
    rng=random.Random(723)
    vertices,faces=[],[]
    for i in range(470):
        side=rng.choice((-1,1)); age=rng.random(); spread=rng.random()
        x=3.-age*13.1; y=side*(1.40+age*4.2+spread*age*.73)
        z=.04+math.sin(age*math.pi)*(.22+.86*spread)*(1-age*.43)
        p=len(vertices); size=rng.uniform(.022,.095)*(1-age*.64)
        vertices.extend(((x-size,y,z),(x+size,y,z),(x,y+size*.87,z+size)))
        faces.append((p,p+1,p+2))
    sheet = surface('Fine spray above waterline',vertices,faces,m['Water | foam'],owner,wake)
    return wake,sheet


def show(obj, on):
    obj.hide_render=not on
    for child in obj.children:
        show(child,on)


class Canadair(Stage):
    def __init__(self,plan,scoop_zoom=False):
        super().__init__(plan,(.43,.62,.73))
        self.world=group('French reservoir and daylight')
        owner=group('Canadair CL-415 | exterior and section')
        m=palettes()
        self.near,self.section=landscape(self.world,m)
        self.craft,self.panel,self.rotors,self.obscurers=aircraft(owner,m)
        self.parts,self.liquid,self.scoops,self.flows,self.tracers=proof(owner,self.craft,m)
        self.wake,self.sheet=spray(self.world,m)
        self.camera.data.clip_end = 1200
        self.camera.data.sensor_height = 32
        self.scene.world.node_tree.nodes['Background'].inputs[1].default_value=.75
        nodes=self.scene.world.node_tree.nodes
        links=self.scene.world.node_tree.links
        direction=nodes.new('ShaderNodeTexCoord')
        clouds=nodes.new('ShaderNodeTexNoise')
        clouds.inputs['Scale'].default_value=4.7
        clouds.inputs['Detail'].default_value=4.3
        links.new(direction.outputs['Normal'],clouds.inputs['Vector'])
        colors=nodes.new('ShaderNodeValToRGB')
        colors.color_ramp.elements[0].position=.42
        colors.color_ramp.elements[0].color=(.27,.46,.63,1)
        colors.color_ramp.elements[1].position=.73
        colors.color_ramp.elements[1].color=(.82,.86,.86,1)
        links.new(clouds.outputs['Fac'],colors.inputs[0])
        links.new(colors.outputs['Color'],nodes['Background'].inputs[0])
        sun=bpy.data.lights.new('Daylight through high thin cloud','SUN')
        sun.energy,sun.angle=2.0,.16
        sun.color=(1,.93,.80)
        light=bpy.data.objects.new('Daylight through high thin cloud',sun)
        self.lighting.objects.link(light)
        light.rotation_euler=(.60,-.52,-.38)
        self.fill=area('Pale lake bounce',(10,-16,10),(0,0,1.4),2600,15,(.76,.89,1),self.lighting)
        self.b={b['id']:b['frame'] for b in plan['beats']}
        self.events=plan['events']
        self.scoop_zoom=scoop_zoom

    def stage(self,frame):
        b=self.b; e=self.events
        wide_in=frame < b['up']
        wide_out=frame >= e['wide_exit']
        section=not (wide_in or wide_out)
        t=frame/FPS
        if wide_in:
            travel=-24+t*28.0
            height=mix(5.0,.048,ease(frame/e['hull_touch']))
            tilt=mix(.135,-.050,ease(frame/max(1,e['hull_touch']-7)))
            slide=ease((frame-(b['up']-41))/41)
            eye=mix((29,-53,9.7),(4,-32,5.1),slide)
            target=mix((2.5,0,3.1),(-.65,0,1.85),slide)
            lens=mix(38,42,slide)
        elif wide_out:
            u=ease((frame-e['wide_exit'])/max(1,self.plan['count']-e['wide_exit']-1))
            travel=3+(e['wide_exit']-b['cue'])/FPS*28+(frame-e['wide_exit'])/FPS*31
            height=mix(.09,6.1,u)
            tilt=mix(-.052,-.123,ease(u*2))
            eye=mix((2.3,-24,3.5),(29,-53,9.7),ease(u*2.6))
            target=mix((-.87,0,1.44),(2.5,0,3.1),ease(u*2.6))
            lens=mix(43,38,ease(u*2.6))
        else:
            origin=b['up'] if frame < b['cue'] else b['cue']
            travel=3+(frame-origin)/FPS*28
            height,tilt=.048,-.038
            eye=(2.3,-24,3.5)
            target=(-.87,0,1.44)
            lens=43
            if self.scoop_zoom:
                # Reach the scoop at first contact. As the fill becomes visible, restore the tank view.
                wet=e['scoop_wet']
                zoom=ease((frame-wet+18)/18)*(1-ease((frame-wet-11)/27))
                target=mix(target,(-2.2,-.42,.85),zoom)
                lens=mix(lens,72,zoom)
        self.craft.location=(travel,0,height)
        self.craft.rotation_euler.y=tilt
        for rotor in self.rotors:
            rotor.rotation_euler.x = frame*.238
        self.fill.location=(travel+5,-13,8)
        self.view((travel+eye[0],eye[1],eye[2]),(travel+target[0],target[1],target[2]),lens)
        show(self.parts,section)
        self.panel.hide_render=section
        for obscurer in self.obscurers:
            obscurer.hide_render=section
        self.near.hide_render=section
        self.section.hide_render=not section
        fraction=ease((frame-e['scoop_start'])/(e['scoop_wet']-e['scoop_start'])) * (1-ease((frame-e['full'])/max(1,e['wide_exit']-e['full'])))
        fill=clamp((frame-e['scoop_wet'])/(e['full']-e['scoop_wet']))
        for scoop in self.scoops:
            scoop.location.z=mix(.23,-.12,fraction)
        for flow in self.flows:
            flow.hide_render=not (section and e['scoop_wet']<=frame<e['full']+3)
        for index,(tracer,points) in enumerate(self.tracers):
            phase=((frame-e['scoop_wet'])*.059+index/len(self.tracers))%1*5
            segment=min(4,int(phase))
            tracer.location=points[segment].lerp(points[segment+1],phase-segment)
            tracer.hide_render=not (section and frame>=e['scoop_wet']+7 and frame<e['full'])
        for liquid in self.liquid:
            liquid.hide_render=not(section and fill>.003)
            liquid.scale.z=max(.003,fill*1.33)
            liquid.location.z=.8+liquid.scale.z/2
        contact = frame>=e['hull_touch'] and height<.50
        show(self.wake,contact)
        self.wake.location=(travel,0,0)
        self.wake.scale.x=mix(.16,1,ease((frame-e['hull_touch'])/18)) if wide_in else 1
        self.sheet.location.x=.27*math.sin(frame*1.70)
        self.sheet.location.z=.021*math.sin(frame*2.1)
        bpy.context.view_layer.update()


def capture(work, variant, resolution, first, stop, step, indirect=False,scoop_zoom=False):
    path=Path(work)
    folder=path/variant
    folder.mkdir(exist_ok=True)
    plan=json.loads((path/'timing.json').read_text(encoding='utf-8'))
    for startup_object in tuple(bpy.context.scene.objects):
        bpy.data.objects.remove(startup_object,do_unlink=True)
    stage=Canadair(plan,scoop_zoom=scoop_zoom)
    scene=stage.scene
    scene.render.engine='BLENDER_EEVEE'
    scene.eevee.taa_render_samples=8 if resolution<75 else 12
    scene.eevee.use_raytracing=indirect
    scene.render.resolution_x,scene.render.resolution_y=SIZE
    scene.render.resolution_percentage=resolution
    scene.render.fps=FPS
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.compression=8
    scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    stage.stage(first)
    if variant=='final' and first==0:
        bpy.ops.wm.save_as_mainfile(filepath=str(path/'canadair.blend'))
    for frame in range(first,stop,step):
        output=folder/f'{frame:05d}.png'
        if output.is_file() and output.stat().st_size>1000:
            continue
        stage.stage(frame)
        scene.render.filepath=str(output)
        bpy.ops.render.render(write_still=True)
