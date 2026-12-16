"""Blender sets, mechanisms and guarded picture plates for three Motion LAB Shorts."""
import json
import math
import os
from pathlib import Path
import random
import sys
from itertools import groupby

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]

import bpy
from mathutils import Vector

from courthouse_drain_dam_batch import ASSETS, FPS, SIZE, WORK
from nov30_revision_scenes import daylight, paint_weather, textured
from nov30_scenes import Set, clamp, cylinder, ease, empty, material, mix, oval, profile, smooth, surface, weathered
from world import area


def ring_wall(stage,name,axis,contour,arc,color,parent=None,owner=None,res=48):
    """A revolved wall whose contour is specified as axial position and radius."""
    vertices,faces=[],[]
    x0,y0,z0=axis
    for x,r in contour:
        for i in range(res+1):
            a=mix(*arc,i/res)
            vertices.append((x+x0,y0+r*math.cos(a),z0+r*math.sin(a)))
    for row in range(len(contour)-1):
        for j in range(res):
            a=row*(res+1)+j
            faces.append((a,a+1,a+res+2,a+res+1))
    obj=smooth(surface(name,vertices,faces,stage.m[color],owner or stage.machine,parent))
    mod=obj.modifiers.new('Metal wall thickness','SOLIDIFY')
    mod.thickness=.023
    return obj


def z_profile(name,a,b,xz,mat,owner,parent=None):
    points=[(x,y,z) for y in (a,b) for x,z in xz]
    length=len(xz)
    sides=[(i,(i+1)%length,(i+1)%length+length,i+length) for i in range(length)]
    return surface(name,points,[tuple(range(length)),tuple(reversed(range(length,2*length))),*sides],
                   mat,owner,parent)


def polished(stage,name,color,metallic=.70,rough=.29):
    stage.m[name]=weathered(name,color,metallic,rough,68,.13)


def labels(*lines):
    return [[text,x,y] for text,x,y in lines]


def arched_window(stage,x,y,z,w,h,parent):
    radius=w/2
    top=z+h-radius
    outline=[(x-radius,y,z),(x+radius,y,z),(x+radius,y,top)]
    outline.extend((x+radius*math.cos(math.pi*j/16),y,top+radius*math.sin(math.pi*j/16))
                   for j in range(1,17))
    surface('Recessed arched window',outline,[tuple(range(len(outline)))],stage.m['windows'],stage.set,parent)
    cap=[(x+(radius+.105)*math.cos(math.pi*j/16),y-.035,top+(radius+.105)*math.sin(math.pi*j/16))
         for j in range(17)]
    stage.t('Cut-stone arch casing',cap,.105,'stone_trim',parent,owner=stage.set)
    for side in (-1,1):
        stage.b('Stone window jamb',(x+side*(radius+.049),y-.013,(z+top)/2),
                (.164,.21,top-z),'stone_trim',parent,owner=stage.set,bevel=.015)
    stage.b('Window sill',(x,y-.095,z-.084),(w+.34,.25,.18),'stone_trim',parent,owner=stage.set,bevel=.021)
    stage.b('Bronze mullion',(x,y-.026,(top+z)/2),(.06,.043,top-z),'dark',parent,owner=stage.set,bevel=.004)
    stage.b('Bronze transom',(x,y-.026,z+(top-z)*.55),(w,.048,.057),'dark',parent,owner=stage.set,bevel=.006)


class Court(Set):
    radius=1.88

    def __init__(self,plan):
        super().__init__(plan,(.50,.63,.79),(-.38,.57,-1),2.22)
        daylight(self,.46,3.14)
        self.scene.view_settings.exposure=.14
        self.m['stone']=material('Weathered courthouse granite','b1a79a',.04,.67)
        self.m['stone_trim']=material('Dressed stone around openings','c9bba4',.03,.62)
        self.m['windows']=material('Reflections on historic windows','29404b',.30,.27)
        self.m['marker']=material('Vermilion witness paint','e15c2d',.22,.39)
        self.m['cast']=weathered('Dark cast steel plates','4e626e',.58,.50,47,.23)
        self.m['wall']=material('Foundation concrete','a5a4a1',.02,.71)
        self.m['blue_mod']=material('Instrument blue enamel','37637d',.38,.39)
        polished(self,'race','a4b4be',.78,.24)
        origin=empty('Street materials datum',self.set)
        textured(self.m['road'],'asphalt_01',origin,.48,(.78,.80,.84),.18)
        textured(self.m['stone'],'concrete_floor_02',origin,.35,(1.06,1.03,.92),.10,triplanar=True)
        foundation=empty('Foundation room materials datum',self.set)
        textured(self.m['wall'],'concrete_floor_02',foundation,.37,(.76,.77,.81),.15,triplanar=True)
        self.courthouse()
        self.bearing()
        self.table()
        area('Foundation raking light',(.55,-2.2,2.72),(0,0,.55),470,3.2,(1,.88,.69),self.lighting)
        area('Cool fill from the second maintenance bay',(-1.4,.32,2.95),(0,0,.63),200,3.0,(.64,.79,1),self.lighting)
        area('Lab daylight and one large softbox',(55,-2.3,5.7),(55,0,1.15),1300,6.0,(.90,.94,1),self.lighting)

    def courthouse(self):
        street=empty('San Francisco courthouse exterior',self.set)
        street.location=(187,0,0)
        self.b('Mission Street asphalt',(2,-13,-.13),(100,26,.26),'road',street,owner=self.set,bevel=.012)
        self.b('Slab sidewalk',(0,-3.40,.04),(63,5,.19),'wall',street,owner=self.set,bevel=.04)
        self.b('Courthouse wall',(0,6,8.8),(41,12,17.6),'stone',street,owner=self.set,bevel=.065)
        for z in (.45,4.95,10.25,15.24,17.25,17.95):
            self.b('Courses and projecting cornice',(0,-.22,z),(42,.70,.24 if z<17 else .57),
                   'stone_trim',street,owner=self.set,bevel=.043)
        for j in range(-9,10):
            x=j*2.06
            for z in (1.45,5.72,10.86):
                if j==0 and z<2:
                    continue
                arched_window(self,x,-.372,z,1.12,2.80 if z>2 else 2.35,street)
            self.b('Dressed facade pier',(x+.98,-.203,8.45),(.33,.59,15.5),'stone_trim',
                   street,owner=self.set,bevel=.022)
        for j in (-1,1):
            self.b('Stone entry pavilion',(j*1.45,-.95,2.22),(.46,.63,4.1),'stone_trim',street,owner=self.set)
        arched_window(self,0,-.54,.57,1.91,3.61,street)
        self.b('Entry stone lintel',(0,-.91,4.39),(4.05,.93,.38),'stone_trim',street,owner=self.set,bevel=.07)
        for index in range(3):
            self.b('Recessed entrance step',(0,-1.17-index*.26,.14+.11*(2-index)),
                   (3.97,.42,.14),'stone_trim',street,owner=self.set,bevel=.019)
        for side in (-1,1):
            for x in (-28,-24,25,29,34,39):
                h=7+2.3*(abs(x)%4)
                self.b('Surrounding city building',(x,2+side*6,h/2),(4.7,8,h),'wall',street,owner=self.set)
        for x in range(-25,27,3):
            self.b('Sidewalk joint',(x,-3.40,.147),(.027,4.7,.009),'dark',street,owner=self.set,bevel=.002)
        for x in range(-39,43,7):
            self.b('Road lane dash',(x,-11.5,.006),(3.15,.13,.014),'white',street,owner=self.set,bevel=.003)
        for x in (-13,-3,9,19):
            self.c('Historic streetlamp cast-iron post',(x,-4.65,.16),(x,-4.65,3.44),.069,'dark',
                   street,owner=self.set,sides=14)
            self.t('Arched streetlight support',[(x,-4.65,3.28),(x,-4.71,3.69),(x,-4.92,3.84),
                                                (x,-5.14,3.85)],.047,'dark',street,owner=self.set)
            oval('Streetlight frosted shade',(x,-5.14,3.72),(.109,.125,.149),
                 self.m['white'],self.set,street,16)

    def bearing(self):
        self.lower=empty('Lower bearing plate and moving foundation',self.machine)
        self.upper=empty('Upper bearing race and supported column',self.machine)
        self.slider=empty('Articulated slider',self.cut,self.lower)
        self.b('Foundation pedestal',(0,0,-.13),(1.47,1.36,.35),'wall',self.lower)
        self.c('Lower bearing plate',(0,0,.037),(0,0,.114),.55,'cast',self.lower,sides=56)
        self.c('Lower slider socket',(0,0,.114),(0,0,.147),.184,'race',self.lower,sides=40)
        self.c('Bearing slider sleeve',(0,0,.144),(0,0,.248),.149,'race',self.slider,owner=self.cut,sides=40)
        oval('Articulated steel slider crown',(0,0,.239),(.139,.139,.032),self.m['race'],self.cut,self.slider,32)
        self.b('Dark sliding liner',(0,-.005,.268),(.26,.271,.016),'dark',self.slider,owner=self.cut,bevel=.008)
        self.c('Upper bearing flange',(0,0,.344),(0,0,.418),.53,'cast',self.upper,sides=64)
        self.b('Loaded column base plate',(0,0,.432),(.94,.83,.038),'race',self.upper)
        self.b('Loaded column',(0,0,1.55),(.71,.71,2.20),'wall',self.upper,bevel=.019)
        self.b('Upper reference stripe',(0,-.425,.452),(.061,.023,.037),'marker',self.upper,bevel=.005)
        self.b('Pointer to fixed elevation ticks',(.56,-.181,.452),(.115,.037,.010),'marker',
               self.upper,bevel=.003)
        self.b('Lower reference stripe',(0,-.548,.081),(.064,.023,.036),'marker',self.lower,bevel=.005)
        for i in range(12):
            a=math.tau*i/12
            cx,cy=.475*math.cos(a),.475*math.sin(a)
            self.c('Upper bearing fastener',(cx,cy,.404),(cx,cy,.436),.029,'race',self.upper,sides=8)
            self.c('Lower foundation anchor',(cx,cy,.110),(cx,cy,.151),.032,'race',self.lower,sides=8)
        self.proof_plate=[]
        for name,a0,a1 in (('Port race cover',math.pi,math.tau),('Far race shell',0,math.pi)):
            ring=[]
            for r in (.0,.125,.25,.375,.50):
                z=.280-self.rise(r)
                ring.append((z,max(.0001,r)))
            vertices=[]
            for z,r in ring:
                vertices.extend((r*math.cos(mix(a0,a1,i/40)),r*math.sin(mix(a0,a1,i/40)),z)
                                for i in range(41))
            faces=[(i,i+1,i+42,i+41) for row in range(4) for j in range(40) if (i:=row*41+j)>=0]
            obj=smooth(surface(name,vertices,faces,self.m['race'],self.cut,self.upper))
            mod=obj.modifiers.new('Bearing boundary','SOLIDIFY')
            mod.thickness=.031
            if a0:
                self.proof_plate.append(obj)
                self.proof_plate.append(self.b('Flexible near bearing seal',(0,-.404,.21),
                                     (.82,.035,.241),'cast',self.upper,owner=self.cut,bevel=.024))
        self.b('Fixed elevation witness post',(.616,-.153,.292),(.037,.054,.552),'dark')
        edge=[(x,-.008,.280-self.rise(abs(x))) for j in range(45) if (x:=.499*(j/22-1))>=-.5]
        self.cut_edge=self.t('Machined edge of the sectioned sliding surface',edge,.008,'white',
                             self.upper,owner=self.cut)
        for i in range(6):
            self.b('Fixed elevation witness graduation',(.616,-.184,.407+i*.017),
                   (.049 if i%2==0 else .029,.016,.004),'marker' if i==0 else 'white',bevel=.001)
        self.b('Foundation floor',(0,0,-.43),(10,9,.23),'wall',owner=self.set,bevel=.02)
        self.b('Rear concrete bay wall',(0,2.35,1.1),(12,.25,3.3),'wall',owner=self.set,bevel=.04)
        self.b('Maintenance room ceiling',(0,1.2,2.94),(10,5.3,.20),'wall',owner=self.set)
        for x in (-2.8,2.7):
            self.b('Concrete return pier',(x,1.94,1.16),(.43,.51,3.17),'wall',owner=self.set)
        self.b('Ceiling strip light',(0,1.86,2.65),(1.5,.13,.064),'white',owner=self.set,bevel=.017)
        self.t('Maintenance conduits',[(-3,2.1,2.29),(2.81,2.1,2.29),(2.81,2.1,1.6)],.031,'dark',owner=self.set)

    def table(self):
        self.lab=empty('Shake table lab',self.set)
        self.lab.location=(55,0,0)
        self.b('Lab floor',(0,0,-.17),(17,14,.32),'wall',self.lab,owner=self.set)
        self.b('Test bay back wall',(0,2.0,1.55),(15,.26,3.6),'wall',self.lab,owner=self.set)
        self.b('Stationary steel reference bar',(0,1.05,.28),(5,.08,.13),'dark',self.lab)
        for x in (-1.62,0,1.62):
            self.b('Fixed test datum',(x,1.0,.97),(.055,.042,1.47),'marker',self.lab)
        self.platform=empty('Common moving shake table',self.machine,self.lab)
        self.b('Weighted plate with steel edges',(0,0,.157),(4.09,1.64,.25),'cast',self.platform,bevel=.058)
        self.models=[]
        for x in (-1.06,1.06):
            floors=[]
            for row in range(4):
                floor=empty('Movable model floor',self.machine,self.platform)
                floor.location=(x,0,.375+row*.455)
                self.b('Model floor plate',(0,0,0),(1.28,.81,.078),
                       'stone_trim',floor,bevel=.020)
                if row==3:
                    self.b('Pressed roof cornice',(0,0,.056),(1.35,.91,.068),'blue_mod',floor,bevel=.019)
                floors.append(floor)
            posts=[]
            for row in range(3):
                for side in (-.53,.53):
                    obj=self.b('Model wall pier',(0,0,0),(.092,.078,.458),'stone',self.platform,bevel=.008)
                    posts.append((obj,row,side))
            if x>0:
                for off in (-.43,.43):
                    self.c('Model bearing flange',(x+off,-.18,.282),(x+off,-.18,.324),
                           .106,'race',self.platform,sides=24)
            else:
                self.b('Fixed model pedestal',(x,0,.32),(1.16,.70,.084),'cast',self.platform,bevel=.012)
            self.models.append((x,floors,posts))

    @classmethod
    def rise(cls,d):
        return cls.radius-math.sqrt(cls.radius**2-d**2)

    def apply(self,frame):
        beat,u=self.shot(frame)
        lab=False
        if beat==0:
            d=.027+.211*ease(u/.68)
            self.view((.51,-3.19,1.12),(.12,0,.39),43)
        elif beat==1 and u<.74:
            d=0
            self.view((215,-32,11.7),(186,0,8.4),31)
        elif beat==1:
            d=0
            self.view((1.14,-3.8,1.44),(.0,0,.61),42)
        elif beat==2:
            start=self.plan['events']['curve']
            peak=self.plan['events']['rise']+20
            finish=self.plan['events']['return']+30
            d=.295*min(ease((frame-start+12)/(peak-start+12)),1-ease((frame-peak)/(finish-peak)))
            self.view((.07,-3.17,.88),(.16,-.03,.365),42)
        elif u<.89:
            d=0
            lab=True
            self.view((55.13,-10.06,3.98),(55,0,.91),38)
            s=u/.89
            action=ease((s-.12)/.14)*(1-ease((s-.76)/.17))
            ground=.132*action*math.sin(15.7*s)
            self.platform.location.x=ground
            for x,floors,posts in self.models:
                for row,floor in enumerate(floors):
                    base=-.70*ground if x>0 else 0
                    flex=(.012 if x>0 else .062)*action*row*math.sin(15.7*s+1.03)
                    floor.location.x=x+base+flex
                for post,row,side in posts:
                    bottom=Vector((floors[row].location.x+side,-.347,.375+row*.455))
                    top=Vector((floors[row+1].location.x+side,-.347,.830+row*.455))
                    post.location=(bottom+top)/2
                    post.rotation_euler=(top-bottom).to_track_quat('Z','Y').to_euler()
        else:
            d=.03
            self.view((.51,-3.19,1.12),(.12,0,.39),43)
        self.lower.location.x=d
        self.upper.location.z=self.rise(d)
        self.slider.rotation_euler.y=-math.asin(d/self.radius)
        for obj in self.proof_plate:
            obj.hide_render=beat==2
        self.cut_edge.hide_render=beat!=2
        overlay=labels(('SAN FRANCISCO, CALIFORNIA',540,438)) if beat==1 and u<.64 else []
        if lab:
            overlay=labels(('FIXED BASE',285,1380),('SLIDING BEARINGS',770,1380))
        return {'labels':overlay,'deflection':round(d,5),'lift':round(self.rise(d),5)}


def water_material(name, color, roughness=.24):
    mat=material(name,color,.12,roughness)
    node=mat.node_tree.nodes.get('Principled BSDF')
    node.inputs['Coat Weight'].default_value=.65
    node.inputs['Coat Roughness'].default_value=.20
    node.inputs['IOR'].default_value=1.333
    tree=mat.node_tree
    coordinates=tree.nodes.new('ShaderNodeTexCoord')
    ripples=tree.nodes.new('ShaderNodeTexNoise')
    ripples.inputs['Scale'].default_value=24
    ripples.inputs['Detail'].default_value=2.4
    tree.links.new(coordinates.outputs['Object'],ripples.inputs['Vector'])
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.20
    bump.inputs['Distance'].default_value=.017
    tree.links.new(ripples.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'],node.inputs['Normal'])
    return mat


def sheet_water(stage,name,world,section,owner,parent=None):
    """Open modeled water surface. Section rows are (x, half-width, height)."""
    x0,y0,z0=world
    rows=len(section)
    coords=[(x0+x,y0+side*w,z0+z) for x,w,z in section for side in (-1,1)]
    return surface(name,coords,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(rows-1)],
                   stage.m['water'],owner,parent)


class Drain(Set):
    axis_z=.91
    axial=(-.866,-.646,-.420,-.140,.175,.428,.661,.800)
    radius=(.594,.590,.571,.477,.360,.255,.171,.161)

    def __init__(self,plan):
        super().__init__(plan,(.31,.47,.65),(.11,.64,-1),.36)
        self.scene.view_settings.exposure=.40
        self.m['water']=water_material('Deep stormwater','155462',.28)
        self.m['water'].node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.31
        self.m['foam']=material('White water and surface reflections','adc0c0',.08,.37)
        self.m['wet']=material('Damp treatment chamber concrete','687174',.04,.52)
        self.m['tank']=material('Translucent edge of the acrylic demonstration tank','789da6',.48,.27)
        self.m['rubber_gasket']=material('Black sealing rubber','203139',.05,.63)
        self.m['scale_tick']=material('Waterline gauge enamel','d0a74a',.20,.47)
        polished(self,'shell','91a3a9',.73,.26)
        origin=empty('Treatment room texture coordinates',self.set)
        textured(self.m['wet'],'concrete_floor_02',origin,.74,(.43,.51,.54),.18,triplanar=True)
        self.room()
        self.valve()
        self.comparison()
        area('Inspection fixture at the opening',(1.6,-1.7,2.6),(.0,0,.9),355,1.45,(.83,.93,1.0),self.lighting)
        area('Reflected aisle light',(-2.2,1.1,2.6),(-.3,0,.9),280,1.65,(1,.84,.65),self.lighting)
        area('Diffuse laboratory window',(38,-3.4,4.3),(38,0,1.05),1500,4.8,(.90,.94,1),self.lighting)

    def room(self):
        self.b('Drainage chamber floor',(0,0,-.16),(12,8,.31),'wet',owner=self.set,bevel=.027)
        self.b('Rear wet wall',(0,1.41,1.41),(12,.31,3.05),'wet',owner=self.set)
        self.b('Concrete ceiling over the control chamber',(0,.12,3.2),(12,3.26,.23),'wet',owner=self.set)
        self.b('Concrete valve pedestal',(-.17,0,.137),(2.2,1.10,.29),'wet',owner=self.set)
        self.b('Horizontal chamber seam',(0,1.24,1.85),(10,.028,.031),'dark',owner=self.set,bevel=.001)
        self.b('Water-level datum',(-1.91,-.19,.84),(.10,.056,1.45),'dark',owner=self.set)
        for i in range(6):
            self.b('Water-level scale tick',(-1.91,-.225,.29+.19*i),(.065,.014,.016),
                   'scale_tick',owner=self.set,bevel=.002)
        self.well=self.b('Upstream water line',(-1.64,.12,.31),(.90,.94,.049),'water',
                         owner=self.set,bevel=.019)
        self.upstream_fill=self.b('Upstream water seen across the chamber section',(-1.64,-.347,.30),
                                  (.90,.043,1.10),'water',owner=self.set,bevel=.011)
        self.b('Stainless work-light body',(0,1.14,2.48),(1.55,.17,.10),'dark',owner=self.set)
        self.b('Work-light lens',(0,1.036,2.48),(1.42,.046,.082),'white',owner=self.set)
        self.t('High stainless conduit',[(-3,1.18,2.47),(-1.03,1.18,2.47),(-.90,1.18,2.47)],
               .029,'shell',owner=self.set)

    def valve(self):
        position=(0,0,self.axis_z)
        contour=list(zip(self.axial,self.radius))
        self.casing=[]
        for name,start,stop in (('Cutaway rear cone',-math.pi/2,math.pi/2),
                                ('Removable near cone',math.pi/2,3*math.pi/2)):
            obj=ring_wall(self,name,position,contour,(start,stop),'shell',owner=self.cut,res=48)
            if start>0:
                self.casing.append(obj)
        ring_wall(self,'Bolted outlet flange',position,[(.693,.151),(.693,.227),(.828,.227),(.828,.156)],
                  (0,math.tau),'shell',owner=self.cut,res=60)
        ring_wall(self,'Sealing gasket inside the outlet',position,[(.797,.155),(.818,.159)],(0,math.tau),
                  'rubber_gasket',owner=self.cut,res=48)
        for a in range(10):
            ang=a*math.tau/10
            y,z=.199*math.cos(ang),self.axis_z+.199*math.sin(ang)
            self.c('Hex head at outlet flange',(.828,y,z),(.849,y,z),.016,'dark',owner=self.cut,sides=6)
        for x in (-.84,-.47):
            self.b('Side-entry inlet rim',(x,-.774,.46),(.045,.69,.116),'shell',owner=self.cut,bevel=.017)
        self.b('Floor of the side-entry feed',(-.656,-.817,.385),(.43,.71,.071),
               'shell',owner=self.cut,bevel=.012)
        feed=[(-.671-.156,-1.14,.412),(-.671+.156,-1.14,.412),(-.671+.156,-.43,.431),(-.671-.156,-.43,.431)]
        self.inlet=surface('Water flowing across the side-entry trough',feed,[(0,1,2,3)],
                           self.m['water'],self.cut)
        self.inlet_marks=[oval('Brief foam fleck flowing into the cone',(0,0,0),(.012,.029,.005),
                              self.m['foam'],self.cut,segments=10) for _ in range(15)]
        n=len(self.axial)*40
        quads=[(j*40+i,j*40+i+1,(j+1)*40+i+1,(j+1)*40+i)
               for j in range(len(self.axial)-1) for i in range(39)]
        self.flow=smooth(surface('Visible surface of the rotating water',[(0,0,0)]*n,quads,
                                 self.m['water'],self.cut))
        self.rim=surface('Moving annulus seen through the outlet',[(0,0,0)]*128,
                         [(i,(i+1)%64,(i+1)%64+64,i+64) for i in range(64)],
                         self.m['water'],self.cut)
        self.foam=[oval('Small reflected streak of aeration',(0,0,0),(.026,.008,.004),
                        self.m['foam'],self.cut,segments=12) for _ in range(58)]
        self.wet_stream=empty('Discharge below the cone outlet',self.cut)
        self.c('Fast rotating hollow curtain',(.825,0,self.axis_z),(1.03,0,self.axis_z-.012),
               .152,'water',self.wet_stream,owner=self.cut,sides=48)
        # Only the internal annular surface is visible at the outlet. The catch stream
        # starts downstream so the air core reads through the mouth.
        self.wet_stream.children[0].hide_render=True

    def comparison(self):
        self.lab=empty('Columbus matched-flow test set',self.set)
        self.lab.location=(38,0,0)
        self.b('Test-room floor',(0,0,-.15),(15,9,.29),'wet',self.lab,owner=self.set)
        self.b('Test room wall',(0,1.65,1.3),(15,.25,3.6),'wet',self.lab,owner=self.set)
        self.b('Test bench angle steel',(0,0,.19),(3.30,1.05,.10),'shell',self.lab)
        self.b('Tank support beam',(0,.3,.99),(3.10,.15,.12),'dark',self.lab)
        self.receiver=[]
        self.curtain=[]
        for side in (-1,1):
            x=side*.72
            for off in (-.47,.47):
                self.b('Tank frame angle',(x+off,-.1,1.61),(.046,.08,1.04),'tank',self.lab,bevel=.01)
                self.b('Receiver acrylic edge',(x+off,-.10,.55),(.044,.08,.65),'tank',self.lab,bevel=.01)
            self.b('Equal head at the tank surface',(x,.02,1.81),(.89,.63,.043),'water',self.lab,bevel=.02)
            self.b('Back of constant-head tank',(x,.34,1.40),(.912,.062,.85),'tank',self.lab)
            self.b('Receiver back wall',(x,.31,.52),(.93,.057,.57),'tank',self.lab)
            self.b('Tank water shown through the section',(x,.055,1.555),(.86,.47,.486),
                   'water',self.lab,bevel=.016)
            self.b('Tank floor',(x,.04,1.25),(.94,.74,.073),'shell',self.lab)
            self.b('Fixed identical head witness',(x,.161,1.79),(.91,.011,.016),'scale_tick',self.lab,bevel=.002)
            if side>0:
                mount=empty('Matched demonstration cone axis',self.machine,self.lab)
                mount.location=(x,.065,1.195)
                mount.rotation_euler.z=-math.pi/2
                ring_wall(self,'Matched test cone',(0,0,0),[(.01,.197),(.23,.16),(.335,.078)],
                          (0,math.tau),'shell',mount,res=44)
                self.c('Vortex fitting outlet',(x,-.365,1.195),(x,-.275,1.195),.085,'dark',
                       self.lab,sides=38)
            self.c('Matched outlet',(x,-.365,1.195),(x,-.28,1.195),.072,'shell',self.lab,sides=42)
            for i in range(6):
                self.b('Receiver graduation',(x+.40,-.14,.25+i*.096),
                       (.09 if i%2==0 else .055,.019,.012),'scale_tick',self.lab,bevel=.001)
            water=self.b('Collected runoff',(x,.023,.22),(.86,.55,.58),'water',
                         self.lab,bevel=.028)
            self.receiver.append(water)
            radius=.053 if side<0 else .023
            self.curtain.append(self.c('Outflow stream from matched outlet',(x,-.29,.355),(x,-.32,1.19),
                                       radius,'water',self.lab,sides=26))

    @classmethod
    def radial(cls,i,head):
        return cls.radius[i]*(.968-head*(.35 if i<5 else .49))

    def flow_at(self,t,head,exposed):
        angle=math.tau*1.0*t
        xyz=[]
        for idx,x in enumerate(self.axial):
            count=len(self.axial)-1
            for i in range(40):
                half=math.pi*.56 if exposed else math.pi
                offset=mix(1.04,2*half,head)*(i/39-.5)
                base=mix(-math.pi/2,-.04 if exposed else math.pi*.55,head)
                a=base+offset
                if head>.08:
                    a+=head*.16*math.sin(angle*.47+idx*.82+i*.16)
                r=self.radial(idx,head)
                wr=.002+.008*head
                r+=wr*math.cos(7*a+angle-idx*.77)
                xyz.extend((x,r*math.cos(a),self.axis_z+r*math.sin(a)))
        self.flow.data.vertices.foreach_set('co',xyz)
        self.flow.data.update()
        rim=[]
        for band in (0,1):
            for i in range(64):
                theta=i*math.tau/64
                wav=math.cos(5*theta+t*8.6)*.004
                r=(self.radial(-1,head) if band==0 else .150)+wav
                rim.extend((.804+wav*.57,r*math.cos(theta),self.axis_z+r*math.sin(theta)))
        self.rim.hide_render=head<.57
        self.rim.data.vertices.foreach_set('co',rim)
        self.rim.data.update()
        for i,obj in enumerate(self.foam):
            u=(t*(.27+.09*head)+i/len(self.foam))%1
            idx=min(len(self.axial)-2,int(u*(len(self.axial)-1)))
            q=u*(len(self.axial)-1)-idx
            x=mix(self.axial[idx],self.axial[idx+1],q)
            a=mix(-math.pi/2,angle*.62-u*13.6+i*2.399,head)
            radius=mix(self.radial(idx,head),self.radial(idx+1,head),q)*.984
            obj.hide_render=(exposed and head>.45 and math.cos(a)<-.20 and x<.65) or (head<.20 and i%3!=0)
            obj.location=(x,radius*math.cos(a),self.axis_z+radius*math.sin(a))
            obj.rotation_euler.x=a
        self.inlet.location.z=.022+.041*head
        for i,obj in enumerate(self.inlet_marks):
            q=(t*.76+i/len(self.inlet_marks))%1
            obj.location=(-.67+.118*math.sin(i*2.4),-1.12+q*.67,.436+q*.018+.041*head)

    def apply(self,frame):
        beat,u=self.shot(frame)
        exposed=beat==2
        lab=False
        if beat==0:
            head=1
            self.view((1.81,-.177,1.012),(.76,0,.89),41)
        elif beat==1:
            head=ease((u-.16)/.63)
            self.view((3.26,-4.1,2.64),(-.49,.09,.96),40)
        elif beat==2:
            go=self.plan['events']['spin']
            settled=self.plan['events']['core']+16
            head=ease((frame-go+24)/(settled-go+24))
            self.view((4.18,-3.26,1.88),(-.28,-.14,.82),42)
        elif u<.90:
            head=1
            lab=True
            self.view((38.12,-6.10,2.95),(38.02,.02,1.18),41)
            fill=ease((u-.12)/.65)
            for i,water in enumerate(self.receiver):
                height=(.435 if i==0 else .129)*max(.015,fill)
                water.scale.z=height/.58
                water.location.z=.24+height/2
            for stream in self.curtain:
                stream.hide_render=u<.09
        else:
            head=1
            self.view((1.81,-.177,1.012),(.76,0,.89),41)
        self.well.location.z=.34+.56*head
        self.upstream_fill.scale.z=(self.well.location.z-.09)/1.10
        self.upstream_fill.location.z=(self.well.location.z+.09)/2
        self.flow_at(frame/FPS,head,exposed)
        for obj in self.casing:
            obj.hide_render=exposed
        overlay=labels(('COLUMBUS, GEORGIA',540,445)) if beat==1 else []
        if lab:
            overlay=labels(('SAME WATER LEVEL',540,456))
        return {'labels':overlay,'vortex':round(head,4)}


class Dam(Set):
    hinge_span=15.24
    lake_level=1.70
    raised=math.radians(38)

    def __init__(self,plan):
        super().__init__(plan,(.53,.62,.72),(-.52,.58,-1),2.8)
        daylight(self,.52,2.15)
        self.scene.view_settings.exposure=.20
        self.m['water']=water_material('Sunlit Lake Mead','32687b',.22)
        self.m['wetline']=water_material('Water seen in section','367886',.30)
        self.m['foam']=material('Sunlit spillway white water','c8d6ca',.02,.42)
        self.m['earth']=material('Black Canyon volcanic rock','725943',.06,.74)
        self.m['earth2']=material('Dry canyon slopes and talus','897352',.02,.83)
        self.m['concrete_dam']=material('Weathered dam concrete','b7ab92',.01,.69)
        self.m['seal']=material('Residue and wet marks on concrete','617175',.13,.55)
        self.m['gate_edge']=material('Dark worn gate lip','48595e',.72,.34)
        self.m['datum']=material('Oxide on steel joint','d28e44',.35,.43)
        polished(self,'gate','808f98',.71,.31)
        origin=empty('Dam texture reference',self.set)
        textured(self.m['earth'],'gravelly_sand',origin,.13,(.53,.39,.31),.26,triplanar=True)
        textured(self.m['earth2'],'gravelly_sand',origin,.065,(.77,.58,.44),.19,triplanar=True)
        textured(self.m['concrete_dam'],'concrete_floor_02',origin,.27,(.98,.91,.79),.12,triplanar=True)
        paint_weather(self.m['gate'],(.15,.205,.223),(.31,.38,.39),9)
        self.location()
        self.detail()
        area('Warm spillway wall bounce',(4,-19,9),(3,-11,1),4200,11,(.91,.85,.74),self.lighting)

    def terrain(self,name,side,center,run,width,height,owner=None):
        rng=random.Random(31+side)
        nx,ny=64,22
        vertices=[]
        for i in range(nx):
            a=i/(nx-1)
            for j in range(ny):
                b=j/(ny-1)
                x=center+run*(a-.50)+rng.uniform(-6,6)*math.sin(a*math.pi)
                y=side*(width*(.25+b)+8*math.sin(a*7.2+b*3)+rng.uniform(-7,7)*b)
                ridge=(.73+.17*math.sin(a*20)+.10*math.sin(a*43))
                terrace=.025*math.sin(29*b+3*a)+.012*math.cos(a*121+b*60)
                z=height*((b**.52)*ridge+terrace*b) + rng.uniform(-.021,.026)*height*b
                vertices.append((x,y,z))
        faces=[(i,i+1,i+ny+1,i+ny) for k in range(nx-1) for j in range(ny-1) if (i:=k*ny+j)>=0]
        obj=smooth(surface(name,vertices,faces,self.m['earth'],self.set,owner))
        obj.data.materials.append(self.m['earth2'])
        for index,poly in enumerate(obj.data.polygons):
            poly.material_index=int((index//(ny-1)+index%(ny-1)//4)%8>5)
        return obj

    def location(self):
        self.overview=empty('Black Canyon and Hoover Dam',self.set)
        self.overview.location=(1020,0,0)
        heights=json.loads((ASSETS/'hoover-dem.json').read_text(encoding='ascii'))
        rows,cols=len(heights),len(heights[0])
        vertices=[(3781*(j/(cols-1)-.5),5107*(i/(rows-1)-.5),height-200)
                  for i,row in enumerate(heights) for j,height in enumerate(row)]
        facets=[(i*cols+j,i*cols+j+1,(i+1)*cols+j+1,(i+1)*cols+j)
                for i in range(rows-1) for j in range(cols-1)]
        terrain_mat=material('USGS aerial photograph registered to Black Canyon elevation','a99c89',.0,.91)
        tree=terrain_mat.node_tree
        photo=tree.nodes.new('ShaderNodeTexImage')
        photo.image=bpy.data.images.load(str(ASSETS/'hoover-ortho.jpg'),check_existing=True)
        shader=tree.nodes.get('Principled BSDF')
        tree.links.new(photo.outputs['Color'],shader.inputs['Base Color'])
        tree.links.new(photo.outputs['Color'],shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value=.36
        self.context_terrain=smooth(surface('Measured terrain around Hoover Dam',vertices,facets,
                                            terrain_mat,self.set,self.overview))
        terrain=self.context_terrain.data
        uv=terrain.uv_layers.new(name='Registered ortho coordinates')
        for face in terrain.polygons:
            for loop in face.loop_indices:
                index=terrain.loops[loop].vertex_index
                uv.data[loop].uv=(index%cols/(cols-1),index//cols/(rows-1))

    def detail(self):
        span=self.hinge_span
        self.gate=empty('Hollow drum turning about its upstream hinge',self.cut)
        cross=[(0,0),(.9,.066),(2.1,.107),(3.8,.07),(5.6,-.021),(7.17,-.32),
               (7.32,-.71),(6.18,-1.35),(4.85,-2.01),(3.53,-2.42),(2.13,-2.04),(.78,-.78)]
        n=len(cross)
        points=[(x,y,z) for y in (-span,span) for x,z in cross]
        shell=surface('Rolled sheet around the hollow gate',points,
                      [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],
                      self.m['gate'],self.cut,self.gate)
        mod=shell.modifiers.new('Rolled plate thickness','SOLIDIFY')
        mod.thickness=.081
        self.near_cap=surface('Near closure of the hollow gate',points[:n],
                              [tuple(reversed(range(n)))],self.m['gate_edge'],self.cut,self.gate)
        surface('Far closure of the hollow gate',points[n:],[tuple(range(n))],self.m['gate_edge'],
                self.cut,self.gate)
        self.c('Gate crest lip',(7.19,-span,-.29),(7.19,span,-.29),.12,'gate_edge',self.gate,
               owner=self.cut,sides=28)
        for y in (-14.3,-12.2,-8,-4,0,4,8,12.2,14.3):
            self.t('Internal rib on the drum shell',[(x,y,z) for x,z in (*cross,cross[0])],
                   .044,'gate_edge',self.gate,owner=self.cut)
        for y in (-12.1,-4,4,12):
            self.b('Weld along the curved panel',(4.44,y,.02),(2.45,.033,.025),'gate_edge',
                   self.gate,owner=self.cut,bevel=.004)
        self.c('Continuous upstream hinge shaft',(0,-span-.5,0),(0,span+.5,0),.190,'datum',
               owner=self.cut,sides=36)
        self.c('Hinge bushing far end',(0,span-.26,0),(0,span+.32,0),.30,'gate_edge',
               owner=self.cut,sides=32)
        self.c('Hinge bushing on side section',(0,-span-.32,0),(0,-span+.29,0),.27,'gate_edge',
               owner=self.cut,sides=32)
        self.b('Upstream concrete station',(-2.41,0,-1.35),(4.71,31.8,2.46),
               'concrete_dam',owner=self.set,bevel=.17)
        self.b('Concrete beneath chamber',(4.0,0,-4.34),(8.15,31.7,.65),
               'concrete_dam',owner=self.set,bevel=.13)
        self.b('Ground beneath the spillway display',(5,-.5,-5.97),(118,88,1.27),
               'earth2',owner=self.set,bevel=.22)
        self.b('End wall of float chamber',(7.70,0,-2.83),(.69,31.4,2.7),
               'concrete_dam',owner=self.set,bevel=.075)
        self.near_pier=self.b('Near chamber side and spillway pier',(3.29,-15.91,-.10),(10.84,1.31,8.2),
                              'concrete_dam',owner=self.set,bevel=.20)
        self.b('Far concrete spillway pier',(3.25,15.93,-.07),(11.04,1.35,8.35),
               'concrete_dam',owner=self.set,bevel=.20)
        ramp=[(7.75,-.55),(9.4,-1.31),(11.0,-2.21),(14,-4.62),(20,-5.87),(24,-6.10),
              (24,-7.1),(7.75,-7.1)]
        z_profile('Ogee and spillway chute',-15.72,15.72,ramp,self.m['concrete_dam'],self.set)
        for y in (-15.6,15.6):
            self.b('Long concrete crest seam',(9.05,y,-1.02),(2.0,.083,.05),
                   'seal',owner=self.set,bevel=.007)
        self.mouth=self.b('Water inlet into the float recess',(.90,-14.96,-3.30),(.33,.12,.34),
                          'gate_edge',owner=self.cut,bevel=.045)
        self.c('Visible chamber inlet pipe',(-.91,-14.77,-3.36),(.88,-14.77,-3.36),
               .116,'gate_edge',owner=self.cut,sides=28)
        self.c('Water entering the recess',(.78,-14.77,-3.36),(1.66,-14.77,-3.36),
               .068,'water',owner=self.cut,sides=22)
        self.chamber_top=self.b('Float chamber water surface',(3.776,.05,-3.99),(7.17,29.95,.083),
                                'water',owner=self.cut,bevel=.016)
        self.chamber_window=self.b('Waterline across section of the float chamber',(3.776,-14.94,-3.99),
                                   (7.14,.046,3.76),'wetline',owner=self.cut,bevel=.015)
        self.pool=self.b('Lake surface continues to the gate',(-39,0,self.lake_level),
                         (80,30.1,.085),'water',owner=self.set,bevel=.018)
        self.lake_window=self.b('Upstream reservoir seen in section',(-28,-14.94,.78),
                                (56,.046,1.83),'wetline',owner=self.cut,bevel=.013)
        self.downstream=sheet_water(self,'Water crossing the lowered crest',(0,0,0),
                                   [(-1,14.94,1.72),(3.1,14.94,1.60),(6.78,14.94,1.32),
                                    (7.62,14.93,1.00),(9.1,14.88,-.08),(10.76,14.86,-1.29),
                                    (13.58,14.8,-3.18),(18.28,14.67,-5.20)],
                                   self.cut)
        self.foam=[oval('Foam streak on the open spillway',(0,0,0),(.26,.087,.038),
                        self.m['foam'],self.cut,segments=10) for _ in range(49)]
        self.near_rock=self.terrain('Near canyon wall beside the spillway',-1,11,183,122,45)
        self.terrain('Far canyon wall beside the spillway',1,11,183,122,45)
        self.b('Concrete hinge reference seam',(4.09,-15.61,.07),(8.80,.050,.026),'seal',
               owner=self.set,bevel=.004)

    def apply(self,frame):
        beat,u=self.shot(frame)
        exposed=beat in (2,3)
        moving=False
        self.context_terrain.hide_render=not (beat==1 and u<.79)
        if beat==0:
            fill=.64+.36*ease((u+.16)/1.03)
            self.view((10.80,-36.8,16.1),(3.8,-8.6,1.16),45)
        elif beat==1 and u<.79:
            fill=1
            self.view((630+u*26,-611+u*24,476),(1039,47,146),43)
        elif beat==1:
            fill=0
            self.view((10.80,-36.8,16.1),(3.8,-8.6,1.16),45)
        elif beat==2:
            start=self.plan['events']['fill']-15
            finish=self.plan['events']['hinge']+53
            fill=ease((frame-start)/(finish-start))
            moving=True
            self.view((4.0,-36.3,6.95),(4.1,-14.1,.23),29)
        else:
            transition=self.plan['events']['raised']-4
            fill=0 if frame<transition else 1
            self.view((4.0,-36.3,6.95),(4.1,-14.1,.23),29)
            if u>.91:
                exposed=False
                self.view((10.80,-36.8,16.1),(3.8,-8.6,1.16),45)
        angle=self.raised*ease((fill-.175)/.825)
        self.gate.rotation_euler.y=-angle
        crest=7.19*math.sin(angle)-.29*math.cos(angle)
        surface_end=min(7.75,self.lake_level/max(.05,math.tan(angle))) if crest>self.lake_level else 7.76
        self.pool.location.x=(surface_end-56)/2
        self.pool.scale.x=(surface_end+56)/80
        self.pool.location.y=.86 if exposed else 0
        self.pool.scale.y=.87 if exposed else 1
        self.downstream.location.y=1.26 if exposed else 0
        self.downstream.scale.y=.91 if exposed else 1
        level=-3.94+fill*3.60
        self.chamber_top.location.z=level
        self.chamber_window.scale.z=max(.006,(level+4.015)/3.76)
        self.chamber_window.location.z=(level-4.015)/2
        for obj in (self.chamber_top,self.chamber_window,self.lake_window,self.mouth):
            obj.hide_render=not exposed
        self.near_cap.hide_render=exposed
        self.near_pier.hide_render=exposed
        self.near_rock.hide_render=exposed
        spilling=crest<self.lake_level and (exposed or beat==0)
        self.downstream.hide_render=not spilling
        for i,obj in enumerate(self.foam):
            part=(frame/94+i*.074)%1
            x=1.4+13.3*part if exposed else 7.56+9.17*part
            y=-12.42+((i*1.997)%12.0) if exposed else -14.2+((i*1.997)%28.4)
            obj.hide_render=not spilling
            z=1.72-.098*x if x<7.49 else 1.04-(x-7.49)*.60
            obj.location=(x,y,z)
        if beat==1:
            overlay=labels(('HOOVER DAM',540,442))
        elif beat==3 and exposed:
            overlay=labels(('SAME LAKE LEVEL',540,445))
        else:
            overlay=[]
        return {'labels':overlay,'lift':round(crest,4),'fill':round(fill,4),'spill':spilling,
                'section':exposed,'moving_gate':moving}


def main():
    from pilatus_rtx import gpu_report

    key,mode=sys.argv[sys.argv.index('--')+1:]
    work=WORK/key
    out=work/mode
    plan=json.loads((work/'timing.json').read_text(encoding='utf-8'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_EEVEE'
    scene.render.fps=FPS
    scene.render.threads_mode,scene.render.threads='FIXED',5
    scene.render.resolution_x,scene.render.resolution_y=SIZE
    scene.render.resolution_percentage={'stills':35,'proof':27,'frames':100}[mode]
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=95
    scene.eevee.taa_render_samples=8 if mode=='frames' else 4
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    stage={'court':Court,'drain':Drain,'dam':Dam}[key](plan)
    count=plan['count']
    step=3 if mode=='proof' else 1
    if mode=='stills':
        frames=sorted({round(b['frame']+q*(b['stop']-b['frame']-1)) for b in plan['beats']
                       for q in (.02,.20,.45,.68,.87)})
    else:
        frames=list(range(0,count,step))
    anchor_path=out/'anchors.json'
    anchors=json.loads(anchor_path.read_text(encoding='utf-8')) if anchor_path.exists() else {}

    def checkpoint():
        target=out/'anchors.next'
        target.write_text(json.dumps(anchors,separators=(',',':')),encoding='utf-8')
        os.replace(target,anchor_path)

    def still(frame):
        anchors[str(frame)]=stage.apply(frame)
        scene.render.filepath=str(out/f'{frame:04}.jpg')
        bpy.ops.render.render(write_still=True)

    todo=[f for f in frames if str(f) not in anchors or not (out/f'{f:04}.jpg').is_file()]
    if not todo:
        return
    first,*todo=todo
    still(first)
    (out/'device.json').write_text(json.dumps(gpu_report()),encoding='utf-8')
    checkpoint()
    if mode=='frames':
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(work/'scene.blend'))
    if mode=='stills':
        for f in todo:
            still(f)
        checkpoint()
        return
    errors=[]

    def update(current,_depsgraph=None):
        f=current.frame_current
        try:
            anchors[str(f)]=stage.apply(f)
        except Exception as error:
            errors.append(error)

    handlers=bpy.app.handlers.frame_change_pre
    handlers.append(update)
    scene.frame_step=step
    try:
        for _,group in groupby(enumerate(todo),lambda row:row[0]*step-row[1]):
            contiguous=[f for _,f in group]
            for offset in range(0,len(contiguous),80):
                selection=contiguous[offset:offset+80]
                scene.frame_start,scene.frame_end=selection[0],selection[-1]
                scene.render.filepath=str(out/'####')
                bpy.ops.render.render(animation=True)
                if errors:
                    raise errors[0]
                checkpoint()
    finally:
        handlers.remove(update)
    if any(str(f) not in anchors or not (out/f'{f:04}.jpg').is_file() for f in frames):
        raise RuntimeError(f'Missing rendered frames for {key}.')


if __name__=='__main__':
    main()
