"""New exterior shots. The mechanism plates remain in the previous edit."""
import math

import bpy
from mathutils import Matrix, Vector

from checkout_scanner_scene import lettering
from continuous_mechanism_scene import CargoCapture, camera_state, palette, tripod
from continuous_mechanisms import BRAKE, PHONE, SPACE
from field_technician import aim, arm_pose, world_joint
from mechanism_batch import ROOT, phase
from world import Mesh, Stage, box, cylinder, empty, group, material, mix, tube


def sunlight(stage, direction, energy, color):
    data = bpy.data.lights.new('Directional sunlight','SUN')
    data.energy, data.angle, data.color = energy,.08,color
    obj = bpy.data.objects.new(data.name,data)
    stage.lighting.objects.link(obj)
    obj.rotation_euler = Vector(direction).to_track_quat('-Z','Y').to_euler()


class StationExterior(CargoCapture):
    def __init__(self, plan, old):
        super().__init__(old)
        self.edit = plan
        m, o = self.m, self.set
        globe_material = bpy.data.objects['Sunlit Earth limb'].data.materials[0]
        nodes, links = globe_material.node_tree.nodes, globe_material.node_tree.links
        background = nodes.new('ShaderNodeEmission')
        links.new(nodes.get('Color Ramp').outputs['Color'],background.inputs['Color'])
        background.inputs['Strength'].default_value=.82
        self.earth_light=nodes.new('ShaderNodeMixShader')
        links.new(nodes.get('Principled BSDF').outputs[0],self.earth_light.inputs[1])
        links.new(background.outputs[0],self.earth_light.inputs[2])
        links.new(self.earth_light.outputs[0],nodes.get('Material Output').inputs['Surface'])
        photovoltaics = material('ISS amber-blue photovoltaic cells','3b3245',.49,.37)
        gold = material('Gold electrical traces','a36c39',.58,.35)
        beam, y, z = -6.5,1.0,-6.8
        solar_traces = Mesh()
        for i in range(21):
            x = beam+(i-10)*1.28
            box('ISS integrated truss crossmember',(x,y,z),(1.22,1.05,.94),m['white'],o,bevel=.055)
            box('Truss equipment shadow strip',(x,y-.57,z+.03),(.87,.066,.55),m['dark'],o,bevel=.025)
            tube('Truss triangular gusset',[(x-.62,y-.60,z-.45),(x+.59,y-.60,z+.45)],.041,m['steel'],o)
        for sign in (-1,1):
            for offset in (6.5,10.75):
                x = beam+sign*offset
                cylinder('Solar array rotary joint',(x,y,z-.78),(x,y,z+.78),.43,m['dark'],o,bevel=.035)
                for pole in (-1,1):
                    panel_z = z+pole*3.9
                    box('Solar array mast',(x,y,panel_z),( .14,.18,7.3),gold,o,bevel=.018)
                    for wing in (-1,1):
                        px = x+wing*.72
                        box('Photovoltaic blanket',(px,y+.18,panel_z),(1.12,.065,6.99),photovoltaics,o,bevel=.012)
                        for n in range(20):
                            solar_traces.box((px,y+.135,panel_z+(n-9.5)*.348),(.55,.006,.014),gold)
                        for dx in (-.54,0,.54):
                            solar_traces.box((px+dx,y+.129,panel_z),(.012,.007,3.495),gold)
        solar_traces.object('ISS solar blanket electrical grid',o)
        for x,z,length in ((-7.25,-4.82,5.55),(-7.25,-7.64,4.75),(-4.62,-4.54,2.4),(-8.70,-3.7,2.25)):
            cylinder('ISS pressurized laboratory module',(x,1.1,z),(x,1.1,z+length),.94,m['white'],o,bevel=.145)
            for step in (.15,length-.15):
                cylinder('Segmented laboratory module collar',(x,1.1,z+step-.035),(x,1.1,z+step+.035),.955,m['steel'],o,bevel=.009)
            for di in (-.60,.60):
                box('Module thermal blanket panel',(x+di,.37,z+length*.53),(.22,.075,length*.69),m['steel'],o,bevel=.02)
        cyl = cylinder
        cyl('Crew transfer node',(-8.0,1.1,-4.43),(-3.76,1.1,-4.43),.77,m['white'],o,bevel=.12)
        cyl('Arm attachment platform',(-3.7,0,-5.22),(-3.7,0,-4.69),.62,m['steel'],o,bevel=.032)
        cyl('Unity berth rim',(-3.68,.91,2.44),(-3.68,.91,2.72),.73,m['white'],o,bevel=.046)
        cyl('Unity berth opening',(-3.68,.91,2.72),(-3.68,.91,2.73),.51,m['dark'],o,bevel=.018)
        cyl('Berth module neck',(-3.68,.91,-3.98),(-3.68,.91,2.45),.79,m['white'],o,bevel=.07)
        for offset in (-2,-1,0,1,2):
            box('Cupola window',(-7.25+offset*.136,-.17,-3.03),(.105,.039,.35),m['glass'],o,bevel=.014)

    def apply(self, frame):
        shot = 0 if frame < self.edit['beats'][1]['frame'] else 2
        current = self.edit['beats'][shot]
        u = (frame-current['frame'])/max(1,current['stop']-current['frame']-1)
        old = self.plan['beats'][shot]
        archived = old['frame']+(old['stop']-old['frame']-1)*u
        row = super().apply(archived)
        if shot==0:
            reach=phase(u,.05,.94)
            self.pose_arm((-.13*(1-reach),0,-.64*(1-reach)))
        wide_eye, wide_target = (6,-25,9),(-5.60,.65,-4.70)
        detail_eye, detail_target = (2,-6.4,2.27),(0,0,.09)
        wide = 1-phase(u,.37,1) if shot==0 else phase(u,0,.62)
        self.earth_light.inputs[0].default_value=phase(wide,.08,.62)
        self.view(mix(detail_eye,wide_eye,wide),mix(detail_target,wide_target,wide),42,mix(3.10,48,wide))
        self.camera.rotation_euler.rotate_axis('Z',-.17*wide)
        bpy.context.view_layer.update()
        return {**row,'shot':shot,'camera':camera_state(self),'wide':wide,
                'points':{'pin':self.project(self.ship.location),'station':self.project((-6.5,1,-5.8)),
                          'berth':self.project((-3.68,.91,2.72))}}


class PhoneExterior(Stage):
    def __init__(self, plan, old):
        super().__init__(plan,(.40,.55,.69))
        self.set = group('Street test and approved field technician')
        m, o = palette(), self.set
        tripod(self,(0,-.3,1.13),.85)
        sunlight(self,(.45,-.34,-.82),2.05,(1,.87,.72))
        jacket = ROOT/'deliverables/motion-lab-field-technician/field-technician.blend'
        with bpy.data.libraries.load(str(jacket),link=False) as (source,target):
            target.collections = ['Motion LAB | Field technician']
        character, = target.collections
        bpy.context.scene.collection.children.link(character)
        self.rig = next(obj for obj in character.objects if obj.type=='ARMATURE')
        self.rig.animation_data_clear()
        for obj in character.objects:
            if obj.type=='MESH' and obj.data.shape_keys:
                obj.data.shape_keys.animation_data_clear()
        self.phone = empty('Handheld phone',o)
        self.h = .182
        blue = material('Brushed blue phone shell','305571',.72,.27)
        phone_back = material('Satin glass phone back','36566b',.26,.34)
        box('Phone body',(0,0,0),(.111,.025,self.h),blue,o,self.phone,.010)
        box('Smooth phone back',(0,-.013,0),(.105,.004,self.h-.004),phone_back,o,self.phone,.008)
        box('Camera bump',(-.029,-.018,.050),(.032,.010,.036),m['dark'],o,self.phone,.006)
        cylinder('Phone main camera',(-.029,-.027,.055),(-.029,-.021,.055),.009,m['glass'],o,self.phone,sides=28,bevel=.001)
        box('Screen glass',(0,.014,0),(.104,.005,self.h-.008),m['dark'],o,self.phone,.007)
        self.screen = ((.046,.017,.075),(-.046,.017,.075),(-.046,.017,-.075),(.046,.017,-.075))
        box('Concrete sidewalk',(0,.1,-.101),(22,18,.20),m['wall'],o,bevel=.03)
        box('Muted asphalt street surface',(0,-4.4,-.123),(22,3.5,.19),m['floor'],o,bevel=.03)
        brick = material('Warm city brick','a47b60',.02,.82)
        box('Street-facing facade',(0,-6.8,2.85),(18,.56,5.8),brick,o,bevel=.025)
        box('Brick facade across the sidewalk',(-4.2,-1.4,2.85),(.44,18,5.8),brick,o,bevel=.028)
        for x in range(-8,9,2):
            for z in (1.35,3.87):
                box('Stone sash trim',(x,-6.48,z),(1.31,.10,1.52),m['white'],o,bevel=.039)
                box('Blue glass window',(x,-6.40,z),(1.11,.073,1.33),m['glass'],o,bevel=.018)
                box('Window mullion',(x,-6.35,z),(.045,.05,1.33),m['steel'],o,bevel=.005)
                box('Wall along sidewalk stone window trim',(-3.96,x,z),(.11,1.22,1.49),m['white'],o,bevel=.038)
                box('Wall along sidewalk glass',(-3.89,x,z),(.08,1.03,1.28),m['glass'],o,bevel=.018)
        cylinder('Street sign pole',(0,-3.5,0),(0,-3.5,2.12),.032,m['steel'],o,sides=22)
        box('Street sign border',(0,-3.5,2.01),(.93,.047,.254),m['white'],o,bevel=.019)
        box('Park Avenue sign',(0,-3.474,2.01),(.89,.023,.215),m['green'],o,bevel=.013)
        lettering('Park Avenue enamel letters','PARK AVE',(0,-3.459,2.01),.131,m['white'],o,
                  rotation=(math.pi/2,0,math.pi))

    def apply(self, frame):
        shot,u = self.shot(frame)
        minor = min(1,u*1.15)
        shake = math.sin((frame-self.plan['beats'][shot]['frame'])*.144+.1)
        review = phase(u,.57,.80) if shot==0 else 1.
        self.phone.rotation_euler = (.04+.17*review,.035*shake*(1-review),.095*shake*(1-review))
        self.phone.location = (.103,-.427+.028*review,1.462-.090*review)
        for bone in self.rig.pose.bones:
            bone.rotation_mode='QUATERNION'
            bone.matrix_basis.identity()
        bpy.context.view_layer.update()
        for side, sign in (('R',-1),('L',1)):
            wrist = self.phone.matrix_world@Vector((sign*.080,.022,-.096))
            fingers = self.phone.matrix_world@Vector((sign*.043,-.018,.023))
            arm_pose(self.rig,side,wrist,fingers)
            for digit,elevation in (('Index',.043),('Middle',.017),('Ring',-.009),('Pinky',-.036)):
                contact=self.phone.matrix_world@Vector((sign*.044,-.023,elevation))
                for joint in (2,3):
                    bone=self.rig.pose.bones[f'{digit}{joint}.{side}']
                    aim(self.rig,bone,contact-world_joint(self.rig,bone.name))
        head=self.rig.pose.bones['Head']
        head.rotation_quaternion=Matrix.Rotation(.34*review,3,'X').to_quaternion()
        if shot==0:
            approach = phase(u,.07,.38)
            camera_move = phase(minor,.49,.97)
            eye=mix((3.51,-1.91,2.17),(1.87,.98,1.84),camera_move)
            look=mix((0,-1.61,1.32),(.082,-.29,1.43),approach)
            scale=mix(7.60,1.32,approach)
        else:
            camera_move=phase(u,.02,.28)
            eye=mix((1.87,.98,1.84),(1.54,.96,1.66),camera_move)
            look=mix((.082,-.29,1.43),(.095,-.35,1.40),camera_move)
            scale=mix(1.32,1.0,camera_move)
        self.view(eye,look,45,scale)
        self.camera.location+=(Vector(eye)-Vector(look)).normalized()*7.0
        bpy.context.view_layer.update()
        return {'shot':shot,'camera':camera_state(self),'shake':shake,'review':review,
                'screen':[self.project(self.phone.matrix_world@Vector(p)) for p in self.screen],
                'screen_visible':self.camera.location.y>self.phone.location.y+.22}


class TruckExterior(Stage):
    def __init__(self, plan, old):
        super().__init__(plan,(.38,.55,.72))
        self.set = group('Closed truck test lane')
        m,o = palette(),self.set
        sunlight(self,(-.36,.45,-.74),2.7,(1,.88,.72))
        tripod(self,(0,0,.85),2.25)
        self.truck=empty('Truck moving as one assembly',o)
        p=self.truck
        red=material('Weathered red tractor enamel','ae2c24',.21,.29)
        trailer=material('Trailer coated aluminum','d5e2e7',.34,.46)
        glass=material('Blue grey laminated glass','273f4d',.32,.27)
        headlamp=material('Cool shop truck headlight','d5edff',.38,.24,emission=.35)
        tail=material('Truck tail lights','dd3024',.35,.29,emission=.30)
        box('Tractor chassis',(0,0,.68),(6.9,1.86,.36),m['dark'],o,p,.062)
        box('Sleeper cab',(.40,0,1.74),(2.93,2.19,2.16),red,o,p,.20)
        box('Cab roof fairing',(.17,0,2.80),(2.35,2.14,.39),red,o,p,.15)
        box('Diesel hood',(2.25,0,1.43),(1.65,1.84,1.22),red,o,p,.145)
        box('Front bumper',(3.11,0,.82),(.24,2.23,.28),m['steel'],o,p,.078)
        box('Radiator grille surround',(3.12,0,1.43),(.12,1.16,.77),m['steel'],o,p,.064)
        for i in range(10):
            box('Radial grille slat',(3.187,0,1.12+i*.065),(.017,1.03,.025),m['dark'],o,p,.003)
        box('Front windshield',(1.865,0,2.326),(.070,1.75,.62),glass,o,p,.05)
        for side in (-1,1):
            y=side*1.105
            box('Driver side window',(1.08,y,2.22),(1.07,.055,.61),glass,o,p,.048)
            box('Cab door pull',(.53,y,1.65),(.19,.062,.065),m['steel'],o,p,.008)
            box('Tractor running board',(.38,y,.91),(1.65,.35,.12),m['steel'],o,p,.022)
            box('Headlamp lens',(3.10,.815*side,1.07),(.12,.33,.19),headlamp,o,p,.030)
            tube('Mirror mount',[(1.40,y,2.16),(1.56,side*1.45,2.16)],.031,m['steel'],o,p)
            box('Mirror housing',(1.58,side*1.44,2.18),(.12,.16,.29),m['dark'],o,p,.029)
        box('Trailer box',(-7.13,0,2.07),(10.88,2.38,2.50),trailer,o,p,.067)
        box('Flat trailer rail',(-7.13,0,.91),(10.93,2.41,.15),m['steel'],o,p,.027)
        trailer_details=Mesh()
        for i in range(24):
            x=-12.34+i*.455
            for s in (-1,1):
                trailer_details.box((x,s*1.193,2.05),(.010,.0095,1.19),m['steel'])
                trailer_details.box((x,s*1.218,.94),(.17,.0075,.026),m['red' if i%2 else 'white'])
        trailer_details.object('Trailer seam and reflector details',o,p)
        for y in (-.77,.77):
            box('Trailer tail lamp',(-12.61,y,.85),(.04,.27,.13),tail,o,p,.025)
        self.wheels=[]
        for x in (2.13,-1.42,-2.56,-9.70,-10.84):
            for side in (-1,1):
                wheel=empty('Road wheel rotating on axle',o,p)
                wheel.location=(x,side*1.095,.58)
                self.wheels.append(wheel)
                cylinder('Tire',(0,-.182,0),(0,.182,0),.579,m['rubber'],o,wheel,sides=42,bevel=.076)
                cylinder('Steel rim',(0,side*.167,0),(0,side*.197,0),.342,m['steel'],o,wheel,sides=36,bevel=.013)
                for j in range(8):
                    a=j*math.tau/8
                    px,pz = .227*math.cos(a),.227*math.sin(a)
                    cylinder('Road wheel lug',(px,side*.198,pz),(px,side*.217,pz),.025,m['dark'],o,wheel,sides=8)
        box('Closed asphalt track',(0,0,-.15),(180,17,.30),m['floor'],o,bevel=.015)
        grass=material('Sunlit verge','71834c',.01,.87)
        box('Continuous grounds below test lane',(0,0,-.24),(205,110,.41),grass,o,bevel=0)
        for s in (-1,1):
            box('Grass verge',(0,s*20,-.18),(180,24,.31),grass,o,bevel=.02)
            box('Track paint edge',(0,s*4.35,.002),(175,.12,.010),m['white'],o,bevel=.002)
        for x in range(-70,71,6):
            box('Closed lane centre dash',(x,2.65,.008),(3.15,.095,.012),m['white'],o,bevel=.002)
            box('Left marker post',(x,5.75,.53),(.19,.19,1.11),m['white'],o,bevel=.025)
            box('Marker reflective band',(x,5.75,.88),(.20,.20,.15),m['orange'],o,bevel=.012)
        for x in range(-53,60,14):
            box('Distant track safety barrier',(x,8.1,.35),(13.8,.45,.72),m['wall'],o,bevel=.055)

    def apply(self, frame):
        shot,u=self.shot(frame)
        pre=self.plan['beats'][1]['frame']
        middle=self.plan['beats'][2]['frame']-pre
        post=self.plan['beats'][2]['frame']
        slow=min(1,max(0,(frame-post)/max(1,self.plan['events']['stop']-post)))
        x=.088*min(frame,pre)+.058*min(max(0,frame-pre),middle)+.058*max(1,self.plan['events']['stop']-post)*(slow-.5*slow**2)
        self.truck.location.x=x
        for wheel in self.wheels:
            wheel.rotation_euler.y=x/.579
        if shot==0:
            zoom = phase(u,.66,1)
        elif shot==2:
            zoom = 1-phase(u,0,.42)
        else:
            zoom=1
        look=mix((-4.54+x,0,1.55),(-2.55+x,-.27,.74),zoom)
        eye=mix((13+x,-17,9.0),(.50+x,-6.0,2.52),zoom)
        self.view(eye,look,48,mix(30,5.8,zoom))
        bpy.context.view_layer.update()
        return {'shot':shot,'camera':camera_state(self),'travel':round(x,6),'stop':slow,
                'axle':self.project((x-2.56,-1.1,.58))}


STAGES = {SPACE:StationExterior, PHONE:PhoneExterior, BRAKE:TruckExterior}
