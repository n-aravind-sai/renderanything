"""Reference-led picture revisions for the bridge, airliner, and crash test."""
import math
import random

import bpy
from mathutils import Vector

from nov30_batch import ROOT
from nov30_scenes import clamp, ease, empty, material, mix, oval, surface, visible
from nov30_vehicles import Airbus, Guardrail, Zipper
from world import area


ASSETS = ROOT/'assets/the-motion-lab/realism'


def image(name, *, color=True):
    result = bpy.data.images.load(str(ASSETS/name),check_existing=True)
    if not color:
        result.colorspace_settings.name='Non-Color'
    return result


def daylight(stage, strength, rotation):
    tree=stage.scene.world.node_tree
    background=tree.nodes.get('Background')
    sky=tree.nodes.new('ShaderNodeTexEnvironment')
    sky.image=image('sky.hdr')
    axis=tree.nodes.new('ShaderNodeTexCoord')
    orient=tree.nodes.new('ShaderNodeVectorRotate')
    orient.rotation_type='Z_AXIS'
    orient.inputs['Angle'].default_value=rotation
    tree.links.new(axis.outputs['Normal'],orient.inputs['Vector'])
    tree.links.new(orient.outputs['Vector'],sky.inputs['Vector'])
    tree.links.new(sky.outputs['Color'],background.inputs['Color'])
    background.inputs['Strength'].default_value=strength


def textured(mat, asset, owner, scale, color_factor, bump, *, triplanar=False):
    nodes, links = mat.node_tree.nodes,mat.node_tree.links
    shader=nodes.get('Principled BSDF')
    origin=nodes.new('ShaderNodeTexCoord')
    origin.object=owner
    metric=nodes.new('ShaderNodeVectorMath')
    metric.operation='SCALE'
    metric.inputs['Scale'].default_value=scale
    links.new(origin.outputs['Object'],metric.inputs[0])
    channels={}
    for channel in ('diff','rough'):
        node=nodes.new('ShaderNodeTexImage')
        node.image=image(f'{asset}_{channel}.jpg', color=channel=='diff')
        node.extension='REPEAT'
        if triplanar:
            node.projection='BOX'
            node.projection_blend=.28
        links.new(metric.outputs[0],node.inputs['Vector'])
        channels[channel]=node.outputs['Color']
    multiply=nodes.new('ShaderNodeMixRGB')
    multiply.blend_type='MULTIPLY'
    multiply.inputs[0].default_value=1
    multiply.inputs[2].default_value=(*color_factor,1)
    links.new(channels['diff'],multiply.inputs[1])
    links.new(multiply.outputs[0],shader.inputs['Base Color'])
    links.new(channels['rough'],shader.inputs['Roughness'])
    grain=nodes.new('ShaderNodeBump')
    grain.inputs['Strength'].default_value=bump
    grain.inputs['Distance'].default_value=.035
    links.new(channels['diff'],grain.inputs['Height'])
    links.new(grain.outputs['Normal'],shader.inputs['Normal'])


def paint_weather(mat, low, high, scale=7):
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    shader=nodes.get('Principled BSDF')
    seed=nodes.new('ShaderNodeTexCoord')
    noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=3.6
    links.new(seed.outputs['Generated'],noise.inputs['Vector'])
    palette=nodes.new('ShaderNodeValToRGB')
    palette.color_ramp.elements[0].position=.26
    palette.color_ramp.elements[0].color=(*low,1)
    palette.color_ramp.elements[1].position=.78
    palette.color_ramp.elements[1].color=(*high,1)
    links.new(noise.outputs['Fac'],palette.inputs[0])
    links.new(palette.outputs[0],shader.inputs['Base Color'])


def meters_image(stage, name, xyz, dims):
    x,y,z=xyz
    w,h=dims[0]/2,dims[1]/2
    mat=material(name,'83958d',.0,.82)
    tree=mat.node_tree
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.image=image('jacksonville.jpg')
    rgb=tex.outputs['Color']
    shader=tree.nodes.get('Principled BSDF')
    tree.links.new(rgb,shader.inputs['Base Color'])
    tree.links.new(rgb,shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value=.18
    ground=surface(name,[(x-w,y-h,z),(x+w,y-h,z),(x+w,y+h,z),(x-w,y+h,z)],
                   [(0,1,2,3)],mat,stage.set)
    uv=ground.data.uv_layers.new()
    for index,coords in enumerate(((0,0),(1,0),(1,1),(0,1))):
        uv.data[index].uv=coords
    return ground


def bridge_car(stage,name,color):
    stage.m['traffic_paint']=material(name+' paint',color,.40,.32)
    stage.m['paint']=stage.m['traffic_paint']
    saved_car=getattr(stage,'car',None)
    saved_wheels=stage.wheels
    stage.car=empty(name,stage.machine)
    before=set(stage.car.children)
    Guardrail.car_parts(stage)
    car=stage.car
    # The reused shell has two test witness stripes that are absent on civilian traffic.
    for obj in set(car.children)-before:
        if 'Crash-test paint witness marking' in obj.name:
            obj.hide_render=True
    finish_car(stage,car)
    stage.car,stage.wheels=saved_car,saved_wheels
    return car


def finish_car(stage,car):
    for obj in car.children:
        if obj.name.startswith('Painted roof'):
            obj.hide_render=True
            obj.name='Omitted old roof'
    grid=[]
    for x,mid,width,height in ((-1.25,.95,.74,.16),(-.68,1.08,.695,.27),
                               (.24,1.07,.70,.28),(.62,1.0,.69,.22)):
        for q in range(10):
            alpha=.46+q*2.18/9
            grid.append((x,width*1.018*math.cos(alpha),mid+height*math.sin(alpha)+.027))
    quads=[(i,i+1,i+11,i+10) for i in range(30) if i%10<9]
    skin=surface('Formed roof skin',grid,quads,stage.m['paint'],stage.machine,car)
    for polygon in skin.data.polygons:
        polygon.use_smooth=True
    for y in (-.61,.61):
        stage.t('Window divider',[(-.16,y,.84),(-.19,y,.98),(-.24,y*.96,1.15)],
                .025,'paint',car)


class RevisedZipper(Zipper):
    def __init__(self,plan):
        super().__init__(plan)
        daylight(self,.44,.35)
        origin=empty('Road texture origin',self.set,self.deck)
        textured(self.m['road'],'asphalt_01',origin,.46,(.78,.83,.92),.21)
        textured(self.m['concrete'],'concrete_floor_02',origin,.57,(1.02,1.03,1.01),.12,triplanar=True)
        textured(self.m['hills'],'aerial_grass_rock',origin,.036,(.36,.44,.49),.12,triplanar=True)
        paint_weather(self.m['yellow'],(.54,.31,.035),(.63,.40,.052),7)
        paint_weather(self.m['red'],(.19,.027,.010),(.38,.080,.031),14)
        self.m['witness']=material('Blue inspection stripe on tracked block','194ab7',.14,.42)
        self.m['roller']=material('Polished roller bearing steel','536775',.78,.29)
        self.m['roller_end']=material('Bright machined roller flange','bacdd7',.87,.22)
        for i,roller in enumerate(self.rollers):
            shaft,= [obj for obj in roller.children if 'Hardened lifting roller' in obj.name]
            shaft.data.materials[0]=self.m['roller']
            self.c('Roller flange',(0,-.101,0),(0,-.080,0),.102,'roller_end',roller,owner=self.cut,sides=28)
            self.c('Roller flange',(0,.080,0),(0,.101,0),.102,'roller_end',roller,owner=self.cut,sides=28)
        selected=self.blocks[28]
        self.b('Witness across T top',(0,0,.914),(.165,.538,.012),'witness',selected,owner=self.cut,bevel=.003)
        self.b('Witness on concrete flange',(0,.290,.825),(.165,.019,.143),'witness',selected,
               owner=self.cut,bevel=.003)
        self.b('Witness down the web',(0,.161,.45),(.165,.018,.231),'witness',selected,owner=self.cut,bevel=.003)
        self.braces=[obj for obj in self.machine.objects if 'transverse brace' in obj.name or
                     ('Chassis rub strip' in obj.name and obj.location.y>0)]
        self.entry_clutter=[obj for obj in self.machine.objects if
                            obj.name.startswith(('End bumper','Marker light')) and obj.location.x>4]
        self.outer_cable=[obj for obj in self.set.objects if obj.name.startswith('Suspension main cable')
                          and obj.data.splines[0].points[0].co.y>0]
        for side in (-1,1):
            for x in (-5.7,5.7):
                self.b('Gasket under side glass',(x,side*1.392,2.33),(1.27,.025,.079),'dark',bevel=.013)
                self.b('Angled steel step',(x+.24,side*1.52,1.10),(.62,.30,.078),'silver',bevel=.025)
                self.b('Wiper on outer cab window',(x+side*.995,.21,2.44),(.018,.93,.033),'dark',bevel=.008)
            for x in range(-100,106,4):
                self.b('Bridge curb stanchion',(x,9.27 if side==1 else -12.46,.68),
                       (.09,.19,1.40),'red',self.deck,owner=self.set,bevel=.01)
        for x in range(-85,95,23):
            self.b('Bridge deck expansion seam',(x,-1.60,.002),(.048,19.9,.013),
                   'black',self.deck,owner=self.set,bevel=.002)
        self.traffic=[bridge_car(self,name,color) for name,color in
                      (('Silver southbound sedan','8e9ca5'),('Blue sedan','20374f'))]
        area('Bay-side diffuse light',(0,10,7),(0,0,1.0),3600,13,(.74,.84,1),self.lighting)
        self.scene.view_settings.exposure=.22

    def apply(self,frame):
        base=super().apply(frame)
        beat,u=self.shot(frame)
        travel=base['travel']
        cut=beat==2 or (beat==3 and u<.37)
        if beat>=2:
            start=self.plan['beats'][2]['frame']
            span=self.plan['beats'][2]['stop']-start
            replay=min(frame-start,span)
            travel=.48+.034*min(replay,70)+.054*max(0,replay-70)
            if beat==3:
                travel+=u*8.2
            self.move(travel)
            base['travel']=round(travel,4)
        visible(self.braces,not cut)
        visible(self.front_cables,beat==1)
        visible(self.outer_cable,beat==1)
        traffic=beat==1
        for i,obj in enumerate(self.traffic):
            obj.hide_render=not traffic
            for part in obj.children_recursive:
                part.hide_render=not traffic or part.name.startswith(('Crash-test paint witness marking',
                                                                       'Omitted old roof'))
            obj.location=(-28+i*21.5+u*46-travel,3.12+i*3.17,0)
        if beat==0:
            self.view((17.8-travel,7.9,3.25),(2.2-travel,-.48,1.06),30)
        elif beat==1:
            self.view((25.5,12.2,8.8),(-3.8,-.78,5.0),36)
        elif cut:
            expansion=ease((frame-self.plan['beats'][2]['frame']-45)/36) if beat==2 else 1
            visible(self.entry_clutter,expansion>.75)
            block=self.blocks[28].location
            self.view(mix((block.x+1.58,block.y+2.36,1.26),(13.2,10.6,13.3),expansion),
                      mix((block.x,block.y,.56),(-.15,.12,.78),expansion),mix(42,37,expansion))
            self.camera.rotation_euler.rotate_axis('Z',-.42*expansion)
        else:
            self.view((12.8,3.8,36.4),(-.8,-1.60,0),43)
        if not cut:
            visible(self.entry_clutter,True)
        bpy.context.view_layer.update()
        witness=tuple(self.blocks[28].matrix_world.translation)
        base['witness_center']=self.project((witness[0],witness[1],witness[2]+.83))
        base['witness_world']=[round(v,4) for v in witness]
        return base


class RevisedAirbus(Airbus):
    def __init__(self,plan):
        super().__init__(plan)
        daylight(self,.47,1.83)
        self.camera.data.clip_end=24000
        visible(self.airscape.children,False)
        self.ground=meters_image(self,'USGS orthoimagery around Jacksonville',(0,0,0),(22500,18200))
        self.setting_random=random.Random(1818)
        self.m['trim']=material('Stainless actuator and folded sheet','70889a',.72,.29)
        self.m['fan']=material('Jet engine compressor disk','586166',.69,.34)
        self.m['graphite']=material('Jet fan polished edge','353b3e',.55,.31)
        self.fans=[]
        for y in (-5.20,5.20):
            hub=empty('Engine fan clock',self.machine,self.root)
            hub.location=(.376,y,-1.68)
            for i in range(19):
                angle=i*math.tau/19
                p=[(0,r*math.cos(angle+q),r*math.sin(angle+q)) for r,q in
                   ((.32,0),(.87,.092),(.94,.17),(.84,.23),(.33,.11))]
                vane=surface('Ducted fan blade',p,[(0,1,2,3,4)],self.m['fan'],self.machine,hub)
                mod=vane.modifiers.new('Stiff blade thickness','SOLIDIFY')
                mod.thickness=.035
            self.fans.append(hub)
            for x in (-2.55,-1.0):
                for n in range(5):
                    self.b('Nacelle fastener',(x+n*.13,y+math.copysign(.87,y),-2.15),
                           (.025,.022,.025),'trim',self.root,bevel=.004)
        for x in (-7.40,-5.85,-3.82,-2.93):
            self.b('Recessed fuselage panel seam',(x,1.77,-.93),(.020,.020,.33),'trim',self.root,bevel=.004)
        self.lit=[(obj,obj.location.copy()) for obj in self.lighting.objects if obj.type=='LIGHT' and obj.data.type=='AREA']
        self.cockpit.location=(5000,3600,520)
        self.b('Glare-shield side bolster',(-1.02,-.116,.70),(.24,.20,.74),'dark',
               self.cockpit,owner=self.cut,bevel=.043)
        for x in (-.92,-.86,-.80,-.74,-.68,-.62):
            self.b('Flight-display bezel screw',(x,-.108,.99),(.020,.018,.021),'silver',
                   self.cockpit,owner=self.cut,bevel=.004)
        area('Soft flight-deck daytime bounce',(5000,3601,522),(4999.6,3599.8,520.7),
             110,3.3,(.73,.85,1),self.lighting)
        self.scene.view_settings.exposure=.16

    def apply(self,frame):
        self.root.location=(0,0,0)
        base=super().apply(frame)
        beat,u=self.shot(frame)
        t=frame/30
        descent = 650 - t*2.65
        pos=Vector((-415+t*61.0,0,descent))
        self.root.location=pos
        self.root.rotation_euler.y=.038
        for lamp,origin in self.lit:
            lamp.location=pos+origin
        for hub in self.fans:
            hub.rotation_euler.x=t*86
            for vane in hub.children:
                vane.hide_render=beat==2 or (beat==3 and u<.19)
        if beat==0:
            eye=pos+Vector((-8.4,7.3,-.80))
            target=pos+Vector((-4.44,1.08,-1.98))
            self.view(eye,target,43)
        elif beat==1:
            eye=(53,254,784)
            target=(pos.x+mix(13,-13,ease(u)),0,pos.z)
            self.view(eye,target,100)
        elif beat==2 or (beat==3 and u<.19):
            eye=pos+Vector((-5.49,10.38,.14))
            target=pos+Vector((-5.84,1.04,-1.63))
            self.view(eye,target,35)
        elif u<.72:
            relative=self.cockpit.location
            self.view(relative+Vector((-.95,-1.91,1.46)),relative+Vector((-.74,0,.83)),44)
        else:
            eye=pos+Vector((52,59,13))
            target=pos+Vector((-.8,0,-.22))
            self.view(eye,target,43)
        bpy.context.view_layer.update()
        base['flight_position']=[round(v,3) for v in pos]
        return base


class RevisedGuardrail(Guardrail):
    def __init__(self,plan):
        super().__init__(plan)
        daylight(self,.39,2.85)
        origin=empty('Track texture origin',self.set)
        textured(self.m['road'],'concrete_floor_02',origin,.48,(.52,.50,.47),.20)
        textured(self.m['earth'],'gravelly_sand',origin,.69,(.80,.76,.62),.25)
        textured(self.m['grass'],'aerial_grass_rock',origin,.079,(.78,.83,.59),.15)
        paint_weather(self.m['zinc'],(.21,.25,.27),(.62,.67,.68),16)
        self.m['die']=material('Dark heat-treated steel die','283b46',.60,.38)
        self.m['stripe']=material('Amber inspection paint','f2a833',.12,.51)
        self.rail.data.materials.append(self.m['stripe'])
        finish_car(self,self.car)
        for obj in self.head.children:
            if 'die fixture' in obj.name or 'steel feed guide' in obj.name or 'steel side panel' in obj.name:
                obj.data.materials[0]=self.m['die']
        for i in range(-22,28,6):
            self.b('Saw cut across concrete apron',(i,-9,.002),(.027,16.3,.009),
                   'dark',owner=self.set,bevel=.002)
        rng=random.Random(581)
        old_crowns=[o for o in self.set.objects if 'tree canopy' in o.name]
        old_trunks=[o for o in self.set.objects if 'Tree trunk' in o.name]
        visible(old_crowns+old_trunks,False)
        foliage=bpy.data.textures.new('Fine variations at the edge of the canopy',type='CLOUDS')
        foliage.noise_scale=.26
        for x in range(-96,129,4):
            y=-34-rng.uniform(0,8)
            z=rng.uniform(2.0,4.5)
            self.c('Trackside oak trunk',(x,y,0),(x-.13,y,z),.16,'earth',owner=self.set,sides=9)
            for j in range(6):
                clump=oval('Irregular scrub oak foliage',
                           (x+rng.uniform(-1.62,1.62),y+rng.uniform(-1.6,1.6),z+rng.uniform(-1.1,1.1)),
                           (rng.uniform(1.15,2.50),rng.uniform(.9,1.75),rng.uniform(.84,1.75)),
                           self.m['green'],self.set,segments=12)
                rough=clump.modifiers.new('Break up the canopy silhouette','DISPLACE')
                rough.texture=foliage
                rough.strength=.58
        paint_weather(self.m['green'],(.022,.043,.018),(.17,.23,.083),7)
        area('Side light across the rail profile',(-2,8,4),(3,0,.8),1900,10,(.95,.92,.82),self.lighting)
        self.scene.view_settings.exposure=.21
        self.marked_rows=()

    def update_witness(self,impact):
        closed=impact+.015
        positions=[closed+35*(1-row/53)**2 for row in range(54)]
        positions.extend(closed-.86*row/12 for row in range(1,13))
        positions.extend(closed-.86-(row+1)/54*max(.025,impact*.93)/.93 for row in range(54))
        rows=tuple(i for i,(high,low) in enumerate(zip(positions,positions[1:]))
                   if high>=.56 and low<=.81)
        width=len(self.rail_shape)-1
        for row in set(self.marked_rows)|set(rows):
            for i in range(row*width,(row+1)*width):
                self.rail.data.polygons[i].material_index=int(row in rows)
        self.marked_rows=rows
        location=rows[len(rows)//2]*len(self.rail_shape)+len(self.rail_shape)//2
        return tuple(self.rail.data.vertices[location].co)

    def apply(self,frame):
        base=super().apply(frame)
        beat,u=self.shot(frame)
        if beat==0:
            impact=.82+2.74*ease(u)
            approach=0
            chase=(impact-.82)*.70
            eye,target,lens=(-.74+chase,6.7,4.43),(.33+chase,.64,.67),39
        elif beat==1:
            impact=0
            approach=-10.2*(1-u)
            eye,target,lens=(-9.4,14.2,6.6),(-4.0,.15,.51),27
        elif beat==2:
            impact=3.9*(1-(1-u)**1.28)
            approach=0
            eye,target,lens=(-6.1,10.9,8.0),(1.80,.49,.69),40
        else:
            impact=3.9+1.43*(1-(1-u)**2.50)
            approach=0
            pull=ease((u-.67)/.28)
            eye=mix((-6.1,10.9,8.0),(-9.2,15.5,12.3),pull)
            target=mix((1.80,.49,.69),(1.74,.68,.51),pull)
            lens=40
        self.head.location.x=impact
        self.car.location=(impact+approach-2.73,-.10-.25*ease(impact/6),0)
        self.car.rotation_euler.z=-.10*ease((impact-2.8)/2.5)
        for obj in self.wheels:
            obj.rotation_euler.y=(impact+approach)/.313
        for x,root in self.posts:
            root.rotation_euler.y=1.51*ease((impact+.7-x)/1.01)
        self.update_strip(impact)
        witness=self.update_witness(impact)
        self.view(eye,target,lens)
        if beat>=2:
            self.camera.rotation_euler.rotate_axis('Z',-.41)
        bpy.context.view_layer.update()
        base['terminal_screen']=self.project((impact,0,.78))
        base['witness_screen']=self.project(witness)
        base['travel']=round(impact,5)
        return base
