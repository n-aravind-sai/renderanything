"""A registered kitchen set and animated induction cutaway for the Mode A retake."""

import math
import random

import bpy

from mathutils import Quaternion, Vector

from induction_scene import InductionStage, arc_wall
from mechanism_batch import FPS, phase
from world import area, box, group, material, mix, ring, surface, tube


def finish_material(mat, tint, scale, strength, rough_range, direction=(1,1,1)):
    tree=mat.node_tree
    nodes,links=tree.nodes,tree.links
    shader=nodes.get('Principled BSDF')
    tex=nodes.new('ShaderNodeTexCoord')
    stretch=nodes.new('ShaderNodeVectorMath')
    stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=direction
    noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=3.0
    links.new(tex.outputs['Object'],stretch.inputs[0])
    links.new(stretch.outputs['Vector'],noise.inputs['Vector'])
    colors=nodes.new('ShaderNodeValToRGB')
    color=mat.diffuse_color[:]
    colors.color_ramp.elements[0].color=tuple(v*tint[0] for v in color[:3])+(1,)
    colors.color_ramp.elements[1].color=tuple(min(1.,v*tint[1]) for v in color[:3])+(1,)
    links.new(noise.outputs['Fac'],colors.inputs[0])
    links.new(colors.outputs[0],shader.inputs['Base Color'])
    rough=nodes.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value=rough_range[0]
    rough.inputs['To Max'].default_value=rough_range[1]
    links.new(noise.outputs['Fac'],rough.inputs['Value'])
    links.new(rough.outputs['Result'],shader.inputs['Roughness'])
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=strength
    bump.inputs['Distance'].default_value=.017
    links.new(noise.outputs['Fac'],bump.inputs['Height'])
    links.new(bump.outputs['Normal'],shader.inputs['Normal'])


def water_disk(owner,parent,mat):
    points=[(0,0,.158)]
    rings,ways=10,64
    points.extend((r*.629/rings*math.cos(i*math.tau/ways),r*.629/rings*math.sin(i*math.tau/ways),.158)
                  for r in range(1,rings+1) for i in range(ways))
    faces=[(0,1+i,1+(i+1)%ways) for i in range(ways)]
    for r in range(1,rings):
        a=1+(r-1)*ways
        b=a+ways
        faces.extend((a+i,b+i,b+(i+1)%ways,a+(i+1)%ways) for i in range(ways))
    obj=surface('Animated water surface',points,faces,mat,owner,parent)
    for polygon in obj.data.polygons:
        polygon.use_smooth=True
    return obj,points


def steam_material():
    mat=bpy.data.materials.new('Soft steam inside a small air volume')
    mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    nodes.clear()
    out=nodes.new('ShaderNodeOutputMaterial')
    scatter=nodes.new('ShaderNodeVolumeScatter')
    scatter.inputs['Color'].default_value=(.78,.85,.92,1)
    scatter.inputs['Anisotropy'].default_value=.20
    density=nodes.new('ShaderNodeMath')
    density.operation='MULTIPLY'
    coord=nodes.new('ShaderNodeTexCoord')
    clouds=nodes.new('ShaderNodeTexNoise')
    clouds.noise_dimensions='4D'
    clouds.inputs['Scale'].default_value=4.2
    links.new(coord.outputs['Generated'],clouds.inputs['Vector'])
    center=nodes.new('ShaderNodeVectorMath')
    center.operation='SUBTRACT'
    center.inputs[1].default_value=(.5,.5,.45)
    links.new(coord.outputs['Generated'],center.inputs[0])
    radius=nodes.new('ShaderNodeVectorMath')
    radius.operation='LENGTH'
    links.new(center.outputs[0],radius.inputs[0])
    falloff=nodes.new('ShaderNodeMapRange')
    falloff.inputs['From Min'].default_value=.12
    falloff.inputs['From Max'].default_value=.48
    falloff.inputs['To Min'].default_value=1.
    falloff.inputs['To Max'].default_value=0.
    links.new(radius.outputs['Value'],falloff.inputs['Value'])
    weighted=nodes.new('ShaderNodeMath')
    weighted.operation='MULTIPLY'
    links.new(clouds.outputs['Fac'],weighted.inputs[0])
    links.new(falloff.outputs['Result'],weighted.inputs[1])
    links.new(weighted.outputs[0],density.inputs[0])
    links.new(density.outputs[0],scatter.inputs['Density'])
    links.new(scatter.outputs[0],out.inputs['Volume'])
    return mat,density.inputs[1],clouds.inputs['W']


class InductionModeAStage(InductionStage):
    def __init__(self,plan):
        super().__init__(plan)
        self.clock=plan['events']
        m=self.m
        self.kitchen=group('Kitchen worktop and powered glass')
        for key,params in {
            'steel':((.77,1.19),25,.19,(.19,.37),(.57,14,14)),
            'al':((.85,1.14),13,.16,(.31,.45),(1,2,2)),
            'wall':((.86,1.13),5,.13,(.40,.56),(1,1,1)),
            'counter':((.72,1.21),5,.18,(.27,.49),(.40,7.5,13)),
            'copper':((.89,1.13),19,.10,(.20,.32),(1,1,1)),
        }.items():
            finish_material(m[key],*params)
        for obj in self.lighting.objects:
            if obj.type!='LIGHT':
                continue
            if obj.name.startswith('Daylight'):
                obj.location=(-2.05,-2.4,3.44)
                obj.rotation_euler=(Vector((.08,.15,.24))-obj.location).to_track_quat('-Z','Y').to_euler()
                obj.data.shape='RECTANGLE'
                obj.data.size=2.72
                obj.data.size_y=1.55
                obj.data.energy=466.
            elif obj.name.startswith('Blue edge'):
                obj.data.energy=144.
            else:
                obj.data.energy=59.
        area('Warm reflected worktop light',(2.8,-1.7,3.7),(1.9,0,.25),145,2.1,(1.,.82,.63),self.lighting)
        for row in range(7):
            for col in range(4,7):
                box('Matte backsplash tile',(col*.82+(row%2)*.40,1.673,.17+row*.38),
                    (.801,.04,.361),m['wall'],self.room,bevel=.009)
        for obj in (*self.normal.objects,*self.cut.objects):
            if obj.name.startswith(('One induction zone','Single hob zone','Rear half','Visible glass section','Ferrite support')):
                obj.hide_render=True
        for i in range(7):
            a=i*math.tau/7
            ferrite=box('Radial ferrite shoe',(.354*math.cos(a),.354*math.sin(a),-.294),
                        (.477,.070,.060),m['rubber'],self.cut,bevel=.009)
            ferrite.rotation_euler.z=a
        self.counter.hide_render=self.cabinet.hide_render=True
        glass=material('Reflective black hob glass','17212b',.26,.127)
        glass.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.45
        trim=material('Anodized glass perimeter','333a41',.72,.27)
        box('Worktop behind the induction cooktop',(0,1.285,-.202),(9.0,.49,.175),m['counter'],self.kitchen,bevel=.027)
        for x in (-2.92,2.92):
            box('Worktop beside the induction cooktop',(x,-.155,-.195),(3.26,2.37,.161),m['counter'],self.kitchen,bevel=.026)
        box('Cabinet below the kitchen counter',(0,-1.10,-.88),(8.7,.098,.84),m['edge'],self.kitchen,bevel=.019)
        for x in (-2.88,2.88):
            box('Cabinet drawer pull',(x,-1.163,-.59),(.70,.072,.033),m['steel'],self.kitchen,bevel=.013)
        box('Rear pane of the cooktop',(0,.52,-.024),(2.535,1.04,.076),glass,self.kitchen,bevel=.014)
        self.front=box('Front pane of the cooktop',(0,-.523,-.024),(2.535,1.044,.076),glass,self.kitchen,bevel=.014)
        self.front_lip=box('Front edge with controls',(0,-1.023,-.055),(2.532,.05,.052),trim,self.kitchen,bevel=.009)
        self.fascia=box('Front cooker fascia',(0,-.999,-.181),(2.514,.082,.219),trim,self.kitchen,bevel=.015)
        marks=[]
        for j in range(2):
            marks.append(tube('Printed burner locator',[(.713*math.cos(a),.713*math.sin(a),.017)
                for a in (math.pi*(j+i/52) for i in range(53))],.0039,m['cut'],self.kitchen))
        self.front_index=marks[1]
        cyan=material('Active display light','8ed8df',0,.31,emission=1.)
        off=material('Inactive display segment','2f464f',0,.42)
        self.display=box('Pan detection indicator',(.906,-.844,.018),(.102,.059,.009),cyan,self.kitchen,bevel=.013)
        self.display_materials=(off,cyan)
        self.button=ring('Power touch target',.048,.057,.019,.021,m['cut'],self.kitchen,None,32)
        self.button.location=(.904,-.715,0)
        self.dashes=[box('Touch control level dash',(x,-.842,.019),(.035,.018,.009),cyan,self.kitchen,bevel=.004)
                     for x in (.64,.72,.79)]
        self.controls_lights=[(obj,obj.location.y,obj.location.z) for obj in (self.button,self.display,*self.dashes)]
        self.al.rotation_euler.z=math.pi
        for obj in (*self.al.children,*self.steel.children):
            if obj.name.startswith('Water in the pan'):
                obj.hide_render=True
        self.original_wall=next(obj for obj in self.steel.children if obj.name.startswith('Formed cookware bowl'))
        arc_wall('Stationary back of the steel pan',self.steel,self.normal,m['steel'],0.,math.pi)
        self.steel_lip=arc_wall('Moving section of the pan wall',self.steel,self.normal,m['steel'],math.pi,math.tau)
        steel_base=next(obj for obj in self.steel.children if obj.name.startswith('Flat cookware base'))
        section_base=next(obj for obj in self.half.children if obj.name.startswith('Flat cookware base'))
        steel_base.data.materials[0]=section_base.data.materials[0]
        for loop in self.loops:
            loop.location.z=-.021
        for obj in self.half.children:
            obj.hide_render=True
        water=material('Water reflecting the kitchen window','657c88',.08,.126)
        bsdf=water.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['IOR'].default_value=1.333
        bsdf.inputs['Coat Weight'].default_value=.31
        finish_material(water,(.83,1.13),4.0,.25,(.11,.19),(1,1,1))
        self.hot_water,self.water_points=water_disk(self.normal,self.steel,water)
        water_disk(self.normal,self.al,water)
        self.test_x=2.90
        self.test_depth=.29
        cold_pans=[]
        for obj in list(self.test.objects):
            if obj.parent is None:
                obj.location.x+=self.test_x
                obj.location.y+=self.test_depth
        self.magnet_centers=(self.test_x-.72,self.test_x+.72)
        for obj in self.test.objects:
            if obj.name.startswith('Pan support'):
                obj.location.z=.135
            elif obj.name.startswith('Magnet landing pad'):
                obj.location.z=-.093
            elif obj.name.startswith('Cold pan turned'):
                obj.location.z-=.18
                cold_pans.append(obj)
        cold_pans.sort(key=lambda o:o.location.x)
        if len(cold_pans)!=2:
            raise RuntimeError('The two cold demonstration pans are required.')
        self.cold_steel=cold_pans[1]
        self.magnet_targets=[]
        self.magnet_attitudes=[]
        bpy.context.view_layer.update()
        for pan,magnet in zip(cold_pans,self.magnets,strict=True):
            # Register the rear face of the disk to the cookware surface normal.
            normal=(pan.matrix_world.to_3x3() @ Vector((0.,0.,-1.))).normalized()
            face=pan.matrix_world @ Vector((0.,0.,.013))
            self.magnet_targets.append(tuple(face+normal*.040))
            self.magnet_attitudes.append(normal.to_track_quat('Z','Y'))
            magnet.rotation_mode='QUATERNION'
        fog,fog_gain,fog_time=steam_material()
        self.vapor=box('Steam above boiling water',(0,.09,.57),(1.50,1.16,.96),fog,self.normal,bevel=0)
        self.fog_gain,self.fog_time=fog_gain,fog_time
        self.surface_bubbles=[]
        random_seed=random.Random(8061)
        bubble_mat=material('Water and specular bubble highlights','b9c7ca',.32,.11)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6)
        template=bpy.context.object
        mesh=template.data
        mesh.materials.append(bubble_mat)
        for p in mesh.polygons:
            p.use_smooth=True
        for i in range(49):
            obj=bpy.data.objects.new('Small water surface bubble',mesh)
            self.normal.objects.link(obj)
            angle=random_seed.uniform(0,math.tau)
            radius=.58*math.sqrt(random_seed.uniform(.06,1.))
            self.surface_bubbles.append((obj,radius*math.cos(angle),radius*math.sin(angle),
                                         random_seed.random(),random_seed.uniform(.014,.046)))
        bpy.data.objects.remove(template,do_unlink=True)
        self.open=((1.38,-3.34,2.77),(.22,-.018,.22),3.02)
        self.hob=((1.52,-3.60,2.59),(.12,0,.16),3.42)
        self.controls=((1.36,-3.42,2.50),(.22,-.26,.13),3.49)
        self.prep=((3.02,-4.68,2.39),(2.90,.17,.53),4.58)
        self.section=((.87,-3.38,1.41),(.064,.01,-.051),3.00)

    def camera_between(self,a,b,t):
        self.view(mix(a[0],b[0],t),mix(a[1],b[1],t),48,mix(a[2],b[2],t))

    def hand_pose(self,kind,wrist,tip):
        return {'kind':kind,'wrist':self.project(wrist),'tip':self.project(tip)}

    def apply(self,frame):
        beat,u=self.shot(frame)
        e=self.clock
        release=grow=heat=boiling=0.
        hand=None
        leave=e['click']+19
        return_stop=max(leave+64,e['coil']-14)
        move_home=phase(frame,leave,return_stop)
        open_section=phase(frame,return_stop-14,return_stop+40)
        recover=phase(frame,e['whole']-14,e['whole']+44)
        if beat==0:
            self.camera_between(self.open,self.controls,phase(u,.22,.79))
        elif beat==1:
            if move_home<=0.:
                self.camera_between(self.controls,self.prep,phase(u,0,.27))
            else:
                self.camera_between(self.prep,self.hob,move_home)
        elif beat==2:
            home=tuple(mix(a,b,move_home) for a,b in zip(self.prep,self.hob,strict=True))
            self.camera_between(home,self.section,open_section)
            release=open_section
            grow=phase(frame,e['field']-13,e['field']+24)*(1-phase(frame,e['heat'],e['heat']+26))
            heat=phase(frame,e['heat']-4,e['heat']+39)
        else:
            self.camera_between(self.section,self.open,recover)
            release=1-recover
            heat=1-phase(frame,e['boil']+18,e['whole']+7)
            boiling=phase(frame,e['boil']-2,e['boil']+33)
        self.normal.hide_render=False
        self.cut.hide_render=release<.012
        self.test.hide_render=beat==0 or move_home>.94
        gather=phase(frame,leave,leave+32)
        incoming=phase(frame,leave+22,return_stop+4)
        steel_x=0. if beat==3 else 5.30*(1-incoming)
        steel_y=-.59*phase(incoming,1.,.81)
        al_x=-1.57*phase(frame,leave-5,leave+30)
        self.al.location=(al_x,0,.0015)
        self.steel.location=(steel_x,steel_y,.0015)
        for root,visible in ((self.al,incoming<.72),(self.steel,incoming>.01 or beat==3)):
            for obj in root.children:
                obj.hide_render=not visible or obj.name.startswith('Water in the pan') or obj==self.original_wall
        self.steel_lip.location.y=-release*.37
        self.steel_lip.location.z=-release*.37
        self.front_index.location.y=-release*.46
        self.front_index.location.z=-release*.42
        self.front.location.y=-.523-release*.46
        self.front.location.z=-.024-release*.42
        self.front_lip.location.y=-1.023-release*.46
        self.front_lip.location.z=-.055-release*.42
        self.fascia.location.y=-.999-release*.46
        self.fascia.location.z=-.181-release*.42
        for indicator,y,z in self.controls_lights:
            indicator.location.y=y-release*.46
            indicator.location.z=z-release*.42
        self.cold_steel.location.x=self.magnet_centers[1]+.79*gather
        self.cold_steel.location.z=.64+.14*gather
        if beat==0:
            press_in=.64+.36*phase(frame,max(0,e['press']-30),e['press']-2)
            press_out=phase(frame,e['press']+8,e['press']+25)
            pointer=press_in*(1-press_out)
            if pointer>.04:
                end=(.904+.64*(1-pointer),-.715-.076*(1-pointer),.029+.32*(1-pointer))
                hand=('press',(end[0]+.61,end[1]-.13,end[2]+.055),end)
        elif beat==1:
            t0,t1,t3=(e[key] for key in ('magnet_al','drop','click'))
            for i,(which,x) in enumerate(zip(self.magnets,self.magnet_centers)):
                at,away=(t0,t1) if i==0 else (t3,t3+7)
                move=phase(frame,at-34,at-1)
                drop=phase(frame,t1,t1+13) if i==0 else 0.
                cx,cy,cz=self.magnet_targets[i]
                approach=(cx+.14*(1-move),cy-.56*(1-move),cz+.11*(1-move))
                point=mix(approach,(x,self.test_depth-.422,-.031),drop)
                which.location=(point[0]+(.79*gather if i==1 else 0),point[1],point[2]+(.14*gather if i==1 else 0))
                which.rotation_quaternion=self.magnet_attitudes[i].slerp(Quaternion(),drop)
                which.hide_render=frame<at-40
                held=phase(frame,at-40,at-23)*(1-phase(frame,away+1,away+26))
                if held>.02:
                    center=(approach[0]+.08,approach[1],approach[2])
                    wrist=(center[0]+.58+.87*(1-held),center[1]-.23,center[2]+.047)
                    tip=(center[0]+.87*(1-held),center[1]-.023,center[2]+.024)
                    hand=('pinch',wrist,tip)
        if beat!=1:
            for i,(which,x) in enumerate(zip(self.magnets,self.magnet_centers)):
                which.hide_render=False
                cx,cy,cz=self.magnet_targets[i]
                which.location=(x,self.test_depth-.422,-.031) if i==0 else (cx+.79*gather,cy,cz+.14*gather)
                which.rotation_quaternion=Quaternion() if i==0 else self.magnet_attitudes[i]
        high=(beat!=0 or frame<e['blink'] or (frame-e['blink'])%29<14)
        self.display.data.materials[0]=self.display_materials[int(high)]
        for i,dash in enumerate(self.dashes):
            dash.data.materials[0]=self.display_materials[int(i==0 or frame>=e['press'])]
        for r,y,z,trace,marker in self.field_paths:
            trace.hide_render=marker.hide_render=grow<.04 or release<.85
            trace.data.bevel_depth=.013*max(.12,grow)
            a=math.pi/2+2.24*math.sin(frame/20.)
            marker.location=(r*math.cos(a),y,-.159+z*math.sin(a))
            marker.scale=(max(.14,grow),)*3
        loop_amount=phase(frame,e['current']-3,e['current']+24)*(1-phase(frame,e['boil']+13,e['boil']+42))
        for i,loop in enumerate(self.loops):
            loop.hide_render=beat not in (2,3) or loop_amount<.06 or release<.70
            loop.scale=(1.+.018*math.sin(frame*.08+i),1.+.018*math.sin(frame*.08+i),1)
        self.heat_shader['Base Color'].default_value=mix(self.m['steel'].diffuse_color[:],self.m['hot'].diffuse_color[:],heat*.93)
        self.heat_shader['Emission Strength'].default_value=.20*heat
        for j,bubbles in enumerate(self.bubbles):
            for i,obj in enumerate(bubbles):
                progress=(frame*.037+i*.531)%1.
                a=i*2.399963
                r=.09+.41*((i*.618)%1.)
                amount=boiling if beat==3 and j==1 and release>.71 else 0.
                obj.hide_render=amount<.02
                obj.location=(r*math.cos(a),-.16+abs(r*math.sin(a))*.30,.076+progress*.104)
                obj.scale=(.13+amount*math.sin(progress*math.pi)*.60,)*3
        real=boiling*(1-phase(release,.06,.70)) if beat==3 else 0.
        self.vapor.hide_render=real<.05
        self.vapor.location.x=steel_x
        self.fog_gain.default_value=.66*real
        self.fog_time.default_value=frame*.019
        coordinates=[]
        t=frame/FPS
        for x,y,z in self.water_points:
            radius=math.hypot(x,y)
            ripples=math.sin(26*radius-6.8*t)+.4*math.sin(29*x+17*y-9.4*t)
            coordinates.extend((x,y if y>=0 else y*max(.012,1-release),
                                z+.009*real*(.30+.70*(1-radius/.65))*ripples))
        self.hot_water.data.vertices.foreach_set('co',coordinates)
        self.hot_water.data.update()
        for obj,x,y,offset,width in self.surface_bubbles:
            p=(t*.96+offset)%1
            size=width*math.sin(math.pi*p)**.78
            obj.hide_render=real<.05
            obj.location=(steel_x+x,y,.158+.019*math.sin(math.pi*p))
            obj.scale=(max(.002,size*real),max(.002,size*real),max(.002,size*real*.57))
        bpy.context.view_layer.update()
        result={'active':beat,'release':round(release,5),'heat':round(heat,5),'boil':round(boiling,5),
                'eye':list(self.camera.location),'angle':list(self.camera.rotation_euler),
                'scale':self.camera.data.ortho_scale,
                'pan_contact_gap':round(self.steel.location.z+.013-(self.front.location.z+.038),5),
                'points':{'coil':self.project((-.23,-.34,-.219)),
                          'base':self.project((-.18,-.46,.08)),
                          'cooktop':self.project((.90,-.84,.023)),
                          'al':self.project((self.test_x-.72,-.16,.64)),
                          'steel':self.project((self.test_x+.72,-.16,.64)),
                          'reference':self.project((.004,.62,.251))}}
        if hand:
            result['hand']=self.hand_pose(*hand)
        return result
