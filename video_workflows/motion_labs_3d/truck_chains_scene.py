"""An exposed automatic tire chain reaching the tread on a winter test lane."""

import math
import random

import bpy
from mathutils import Quaternion, Vector

from continuous_mechanism_scene import line
from nov29_scene_helpers import sun
from snowplow_scene import SnowplowTripEdge
from world import Mesh, Stage, area, box, clamp, cylinder, ease, empty, group, material, mix, ring, surface, tube


REAR = -2.06
TIRE_R = .535
TIRE_Y = -1
DISK_R = .173
FINISH = .94
UPPER = 3.03
PIN_X = .63
MARK = Vector((PIN_X, -.803, .022))


class ChainTruck(Stage):
    def __init__(self, plan):
        super().__init__(plan,(.49,.61,.75))
        self.camera.data.name='Axle, chain path and test lanes'
        self.scene.view_settings.exposure=.22
        self.scene.world.node_tree.nodes['Background'].inputs[1].default_value=.53
        sun(self,(-.46,-.37,-.80),(1,.91,.78),2.1)
        lamp=next(o for o in self.lighting.objects if o.type=='LIGHT')
        lamp.data.angle=.17
        area('Cold sky reflected into the wheel well',(1,5,4),(0,-.8,.55),850,7,(.75,.87,1),self.lighting)
        m=SnowplowTripEdge.palette()
        m['orange']=material('Burnished blue service truck paint','367981',.26,.32,
                             ('285760','4b9195',7,.10))
        m['ice']=material('Blue-gray ice bonded to blacktop','667d8c',.06,.33,
                          ('8396a7','43576a',8,.17))
        m['white']=material('White enamel witness paint','f5eed4',.08,.43,emission=.06)
        m['zinc']=material('Road chain galvanized links','c1ced2',.64,.32)
        m['gold']=material('Amber witness link on strand one','ff980d',.22,.36,emission=.32)
        m['arm']=material('Cast bracket with yellow shop paint','d29c45',.38,.32)
        self.m=m
        self.main=group('Utility truck and chain wheel')
        self.truck=empty('Chains on truck root',self.main)
        self.on_root=self.truck
        self.on_wheels=SnowplowTripEdge.vehicle(self,self.main,m)
        off=group('Matched run with chain wheel stowed')
        self.truck=empty('Chains off truck root',off)
        self.off_root=self.truck
        self.off_wheels=SnowplowTripEdge.vehicle(self,off,m)
        for owner,root,wheels in ((self.main,self.on_root,self.on_wheels),
                                  (off,self.off_root,self.off_wheels)):
            frame=next(obj for obj in owner.objects if obj.name.startswith('Heavy truck frame'))
            bpy.data.objects.remove(frame,do_unlink=True)
            box('Far steel chassis channel',(-.24,-.49,1.09),(6.95,.19,.21),
                m['support'],owner,root,.022)
            box('Sectioned near chassis channel',(-1.61,.41,1.24),(3.91,.14,.17),
                m['support'],owner,root,.022)
            for wheel in wheels:
                self.tread(owner,wheel)
            # Expose the inboard side of the foreground drive tire through the truck's far half.
            for piece in self.descendants(wheels[3]):
                piece.hide_render=True
            box('White rotation witness on inside sidewall',(.28,.198,.132),(.19,.016,.030),
                m['white'],owner,wheels[2],.003).rotation_euler.y=-.37
        self.truck=self.on_root

        set_=group('Icy proving lane in daylight')
        box('Continuous snowy terrain',(0,0,-.24),(65,52,.37),m['snow'],set_,bevel=0)
        box('Sunlit snow shoulder',(0,-16,-.21),(65,20,.37),m['snow'],set_,bevel=.04)
        box('Snow outside the near edge',(0,7.2,-.19),(65,6,.34),m['softsnow'],set_,bevel=.08)
        self.lane(set_,0)
        self.lane(off,UPPER)
        rng=random.Random(229)
        background=Mesh()
        for i in range(28):
            x,y=(i-13)*1.25+rng.uniform(-.4,.4),-14-rng.random()*4
            height=2.1+rng.random()*2.8
            background.rod((x,y,0),(x,y,height),.043,m['wood'],sides=7)
            for j in range(6):
                a=j*2.4
                z=height*(.29+j*.099)
                background.rod((x,y,z),(x+.72*math.cos(a),y+.72*math.sin(a),z+.50),
                               .022,m['wood'],sides=6)
        background.object('Bare trees beyond the icy lane',set_)
        self.off_objects=list(off.objects)

        owner=self.main
        self.mount=Vector((REAR+.62,-.27,.39))
        cylinder('Pivot pin suspended below the chassis',self.mount-Vector((0,0,.065)),
                 self.mount+Vector((0,0,.09)),.066,m['zinc'],owner,self.truck,bevel=.008)
        box('Chain assembly chassis clamp',(REAR+.62,-.16,.60),(.16,.17,.30),
            m['support'],owner,self.truck,.029)
        self.arm=tube('Swinging actuator arm',[self.mount]*3,.044,m['arm'],owner,self.truck)
        self.actuator=tube('Cylinder link to swing arm',[self.mount]*2,.025,m['zinc'],owner,self.truck)
        self.disk=empty('Driven chain-wheel disk',owner,self.truck)
        self.disk.rotation_mode='QUATERNION'
        self.disk_tilt=Quaternion((1,0,0),-.27)
        cylinder('Rubber drive edge',(0,0,-.045),(0,0,.045),DISK_R,m['rubber'],owner,self.disk,
                 sides=48,bevel=.010)
        cylinder('Cast hub of chain-wheel disk',(0,0,-.039),(0,0,.048),.122,m['arm'],
                 owner,self.disk,sides=40,bevel=.010)
        ring('Amber cover below the rubber drive rim',.151,.175,-.043,-.018,m['arm'],
             owner,self.disk,segments=48)
        annulus=ring('Turned rim between chain anchors',.115,.142,.041,.053,m['zinc'],
                      owner,self.disk,segments=48)
        annulus.rotation_euler.z=.05
        cylinder('Hub bearing cap',(0,0,.045),(0,0,.061),.043,m['zinc'],owner,self.disk,
                 sides=28,bevel=.007)
        self.strands=[]
        for s in range(6):
            a=s*math.tau/6
            cylinder('Staked chain lug',(.112*math.cos(a),.112*math.sin(a),.037),
                     (.112*math.cos(a),.112*math.sin(a),.062),.022,m['zinc'],owner,self.disk,
                     sides=12,bevel=.004)
            box('Asymmetric spin witness' if s==0 else 'Rim indexing mark',
                (.155*math.cos(a),.155*math.sin(a),.046),(.051,.044,.032),
                m['white'] if s==0 else m['orange'],owner,self.disk,.002).rotation_euler.z=a
            strand=[]
            for j in range(9):
                pts=[(.039*math.cos(k*math.tau/20),.019*math.sin(k*math.tau/20),0) for k in range(21)]
                marked=s==0 and j==8
                obj=tube('Marked link' if marked else 'Interleaved steel chain link',pts,
                         .010 if marked else .0075,m['gold'] if marked else m['zinc'],owner,self.truck)
                if marked:
                    obj.scale=(1.21,1.20,1.0)
                strand.append(obj)
            self.strands.append(strand)

    @staticmethod
    def descendants(obj):
        return [obj,*obj.children_recursive]

    def lane(self,owner,z):
        box('Textured ice and underlying asphalt',(0,-.75,z-.091),(37,8.5,.182),
            self.m['ice'],owner,bevel=.014)
        for x in (-.91,0,FINISH):
            box('Fixed white lane witness stripe',(x,-1.02,z+.005),(.065,1.64,.010),
                self.m['white'],owner,bevel=.002)

    def tread(self, owner, wheel):
        vertices,faces=[],[]
        r=.531
        for i in range(38):
            a=i*math.tau/38
            normal=Vector((math.cos(a),0,math.sin(a)))
            tangent=Vector((-math.sin(a),0,math.cos(a)))
            for lane in (-1,1):
                start=len(vertices)
                for top in (-.012,.004):
                    for x,y in ((-.032,-.070),(.031,-.070),(.020,.070),(-.040,.070)):
                        vertices.append(tuple((r+top)*normal+(x+lane*.013)*tangent+
                                              Vector((0,y+lane*.076,0))))
                faces.extend(tuple(start+j for j in f) for f in
                             ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))
        surface('Paired directional tread blocks',vertices,faces,self.m['rubber'],owner,wheel)

    def chain(self, amount, phase, travel, follow, extended):
        disk=Vector((REAR+.42 + .11*(1-amount),mix(-.47,-.655,amount),mix(.315,.236,amount)))
        self.disk.location=disk
        self.disk.rotation_quaternion=self.disk_tilt @ Quaternion((0,0,1),phase)
        elbow=self.mount.lerp(disk,.55)+Vector((0,.012,.050))
        line(self.arm,[self.mount,elbow,disk+Vector((0,0,.049))])
        line(self.actuator,[self.mount+Vector((.15,.10,.071)),elbow])
        marked=None
        for n,strand in enumerate(self.strands):
            angle=phase+n*math.tau/6
            radial=Vector((math.cos(angle),math.sin(angle),0))
            anchor=disk+self.disk_tilt@(.114*radial+Vector((0,0,-.028)))
            tip=disk+radial*mix(.108,.575,extended)
            tip.z=mix(.047,.078,extended)+.012*math.sin(angle)
            if n==0 and follow>0:
                tip=tip.lerp(MARK-Vector((travel-REAR,0,0)),follow)
            curl=Vector((-radial.y,radial.x,0))*extended*.088
            middle=anchor.lerp(tip,.50)+curl
            middle.z=max(.032,middle.z-.085*(1-extended)-.07*follow*(n==0))
            for j,link in enumerate(strand):
                u=(j+1)/len(strand)
                link.location=(1-u)**2*anchor+2*u*(1-u)*middle+u*u*tip
                tangent=2*(1-u)*(middle-anchor)+2*u*(tip-middle)
                link.rotation_mode='QUATERNION'
                link.rotation_quaternion=tangent.to_track_quat('X','Z') @ Quaternion((1,0,0),(j%2)*math.pi/2)
            if n==0:
                marked=tip
        return disk,marked

    def apply(self, frame):
        shot,_=self.shot(frame)
        count=self.plan['count']
        event=self.plan['events']
        compare=self.plan['beats'][3]['frame']
        engage=self.plan['beats'][1]['frame']
        closing=ease((frame-count+22)/21)
        reset=frame==count-1
        opening=shot==0 or reset
        brake_off_distance=0
        follow=0
        proof_camera=None
        if opening:
            at=0 if reset else frame
            travel=-.42+at*.021
            angle=at*.021/TIRE_R
            phase=.05-at*.126
            amount,extended=1,1
            eye=(2.03+travel,4.85,2.29)
            aim=(.26+travel,-.80,.63)
            scale=3.19
        elif shot<3:
            arm_start=engage+7
            touch=event['contact']+7
            pin=event['pin']+5
            release=event['release']+5
            amount=ease((frame-arm_start)/(touch-arm_start))
            extended=ease((frame-touch)/27)
            travel=(
                -.31+.44*ease((frame-engage)/(event['swing']-engage))
                + (PIN_X-.13)*ease((frame-event['swing'])/(pin-event['swing']))
                + .38*ease((frame-pin)/(release-pin))
            )
            angle=(travel+.31)/TIRE_R
            phase=(-max(0,travel-( -.31+.44*ease((touch-engage)/(event['swing']-engage))))*7.55)
            follow=ease((frame-event['swing'])/21)*(1-ease((frame-release+3)/17))
            eye=(1.45,5.82,2.33)
            aim=(.54,-.78,.62)
            scale=4.40
            proof_camera=(eye,aim,scale)
        else:
            t=max(0,frame-compare-5)
            # Same initial speed, tire, drive input and measured distance in the illustration.
            v0=.0067
            on_time,off_time=67,91
            on_acc=(FINISH-v0*on_time)/on_time**2
            off_acc=(FINISH-v0*off_time)/off_time**2
            travel=min(FINISH,v0*t+on_acc*t*t)
            brake_off_distance=min(FINISH,v0*t+off_acc*t*t)
            angle=travel/TIRE_R*(1+.075*ease(t/40))
            phase=.05-angle*3.2
            amount,extended=1,1
            eye=mix((.72,7.4,3.02),(2.03+travel,4.85,2.29),closing)
            aim=mix((.52,-.80,2.10),(.26+travel,-.80,.63),closing)
            scale=mix(6.82,3.19,closing)
        self.on_root.location=(travel-REAR,0,0)
        self.off_root.location=(brake_off_distance-REAR,0,UPPER)
        comparison=shot==3 and closing<.22 and not reset
        for obj in self.off_objects:
            obj.hide_render=not comparison
        for obj in self.descendants(self.off_wheels[3]):
            obj.hide_render=True
        for wheel in self.on_wheels:
            wheel.rotation_euler.y=angle
        off_angle=brake_off_distance/TIRE_R*(1+.72*ease(max(0,frame-compare)/54))
        for wheel in self.off_wheels:
            wheel.rotation_euler.y=off_angle
        disk,tip=self.chain(amount,phase,travel,follow,extended)
        self.view(eye,aim,44,scale)
        bpy.context.view_layer.update()
        point=self.project
        truck=self.on_root.location
        return {
            'shot':shot,'comparison':comparison,'closing':round(closing,4),'camera':proof_camera,
            'contact':round(amount,4),'marked_world':[round(v,4) for v in tip+truck],
            'pin': PIN_X,'on_distance':round(travel,4),'off_distance':round(brake_off_distance,4),
            'on_angle':round(angle,4),'off_angle':round(off_angle,4),
            'points':{'disk':point(disk+truck),'link':point(tip+truck),
                      'tire':point((travel,TIRE_Y,.537)),'gap':point(disk+truck-Vector((0,0,.12)))}
        }
