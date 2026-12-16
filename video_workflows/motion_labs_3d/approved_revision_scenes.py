"""Blender staging for the approved Motion LAB revisions."""

import math

import bpy
from mathutils import Quaternion, Vector

from approved_short_revisions import ESCALATOR, GUARDRAIL, SHIP
from continuous_mechanism_scene import line
from environment_lighting import screen_indirect
from escalator_scene import EscalatorStage
from movie_mechanism_scene import TetherShip
from nov30_revision_scenes import RevisedGuardrail
from world import box, clamp, cylinder, ease, empty, fade, material, mix, surface, tube


class CombOpening(EscalatorStage):
    def __init__(self, plan):
        super().__init__(plan, brake_start=plan['beats'][2]['frame'])
        self.camera.data.name = 'Escalator landing and aligned cutaway'
        screen_indirect(self.scene,bounce_distance=3.0)

    def motion(self, frame):
        event = self.plan['events']
        end = self.plan['count']
        replay = frame>=self.brake_start
        touch = 12
        switch,brake,stop = (event[name] for name in ('switch','brake','stop'))
        if frame>=end-8:
            frame = 0
        elif replay:
            frame = mix(touch-6,stop+10,clamp((frame-self.brake_start)/60))
        brake_end = max(brake+12,stop)
        if frame<=touch:
            travel=(frame-touch)*.235/30
        else:
            run=min(frame,brake)-touch
            travel=(.10*run+.135*min(run,12))/30
            after=clamp((frame-brake)/(brake_end-brake))
            travel+=(brake_end-brake)*.10*(after-after**2/2)/30
        slide=.026*ease((frame-touch)/29)+.008*ease((frame-switch+17)/17)
        return travel,slide,ease((frame-switch)/7),ease((frame-brake)/11),frame>=brake_end,replay

    def position_camera(self, frame, shot, u, brake_detail):
        close=((-0.49,-1.04,2.30),(-.08,-.315,1.66),27.)
        side=((-0.35,-3.22,2.42),(.22,-.15,1.44),36.)
        widen=ease((frame-45)/max(12,self.plan['events']['switch']-55))
        if frame>=self.plan['count']-8:
            widen=0.
        for obj in self.fascia:
            obj.hide_render=widen>.42
        self.closeup_scale.hide_render=False
        eye,target,lens=(mix(a,b,widen) for a,b in zip(close,side,strict=True))
        self.view(eye,target,lens)
        return widen,widen<.42,0.


class CabinCutaway(TetherShip):
    STRIPE = (1.50,-.54,.04)

    def __init__(self, plan):
        super().__init__(plan)
        self.camera.data.name = 'Tether axis and registered cabin cutaway'
        self.camera.rotation_mode = 'QUATERNION'
        capsule = bpy.data.objects['Crew pressure hull']
        capsule.hide_render = True
        hull_material = capsule.data.materials[0]
        exterior = capsule.users_collection[0]
        self.shell = hull_material.copy()
        self.shell.name = 'Fading near half of the cabin hull'
        for side,mat in ((1,hull_material),(-1,self.shell)):
            vertices = [(x,side*r*math.sin(i*math.pi/24),r*math.cos(i*math.pi/24))
                        for x,r in ((.02,.54),(.16,.62),(1.24,.62),(1.41,.53))
                        for i in range(25)]
            faces = [(i+row*25,i+1+row*25,i+1+(row+1)*25,i+(row+1)*25)
                     for row in range(3) for i in range(24)]
            piece = surface('Pressure hull half',vertices,faces,mat,exterior,self.crew)
            piece.modifiers.new('Thickness of pressure hull','SOLIDIFY').thickness=.025
            for face in piece.data.polygons:
                face.use_smooth=True
        self.trim = [obj for obj in self.crew.children if obj.name.startswith(
            ('Cabin seam and stiffener','Cabin radiator','Radiator aluminum rim',
             'Cabin tapered window collar','Forward observation window'))]
        for owner,prefix in ((self.crew,'Tether socket'),(self.tanks,'Counterweight tether socket')):
            for obj,z in zip((obj for obj in owner.children if obj.name.startswith(prefix)),(-.105,.105),strict=True):
                obj.location.z+=z
        marker = material('Amber stripe across the outward wall','f4a03a',.14,.44)
        nodes=marker.node_tree.nodes
        stripe_light=nodes.new('ShaderNodeEmission')
        stripe_light.inputs['Color'].default_value=nodes.get('Principled BSDF').inputs['Base Color'].default_value
        marker.node_tree.links.new(stripe_light.outputs[0],nodes.get('Material Output').inputs['Surface'])
        box('Continuous amber stripe at the outward bulkhead',self.STRIPE,(.10,.075,.68),
            marker,exterior,self.crew,bevel=.006)
        wall = material('Dark ribbed outward bulkhead','55636b',.5,.43)
        cylinder('Outward bulkhead',(1.466,0,0),(1.496,0,0),.53,wall,exterior,self.crew,
                 sides=48,bevel=.006)
        self.center = empty('Shared spin center marker',exterior,self.rotor)
        for size in ((.17,.026,.026),(.026,.026,.17)):
            box('Spin center witness tick',(0,-.055,0),size,marker,exterior,self.center,bevel=.004)
        lab = empty('Aligned cabin laboratory',self.lab,self.crew)
        lab.location=(-10.22,-.01,-.31)
        lab.scale=(.29,.26,.27)
        for obj in tuple(self.lab.objects):
            if obj.name.startswith(('Lab deck','Outward cabin wall','Outward deck',
                                    'Equipment wall','Structural cable tray')):
                obj.hide_render=True
            elif obj is not lab and obj.parent is None:
                obj.parent=lab
        self.canister.scale=(1.25,1.25,1.25)
        body=bpy.data.objects['Brushed canister body']
        body.data.materials[0]=material('Orange anodized laboratory canister','e76a25',.40,.34,emission=.10)
        box('Interior deck',(.73,.04,-.43),(1.38,.79,.055),wall,self.lab,self.crew,bevel=.01)
        box('Curved hull inset behind the cabin equipment',(.75,.31,.02),(1.40,.07,.80),
            wall,self.lab,self.crew,bevel=.055)

    def apply(self, frame):
        shot,_ = self.shot(frame)
        event = self.plan['events']
        lab_start = self.plan['beats'][2]['frame']
        separation = ease((frame-12)/43)
        elapsed = max(0,frame-116)
        acceleration = event['spin']-116
        ramp = min(elapsed,acceleration)
        angle = .34 + .32*separation + .024*(ramp**2/(2*acceleration)+max(0,elapsed-acceleration))
        self.rotor.rotation_euler.y=angle
        self.crew.location.x=mix(.06,2.51,separation)
        self.tanks.location.x=-mix(.06,1.89,separation)
        for tether,y,z in zip(self.cables,self.cable_offsets,(-.105,.105),strict=True):
            line(tether,((self.tanks.location.x,y,z),(self.crew.location.x,y,z)))

        reveal=ease((frame-lab_start+3)/38)
        fade(self.shell,1-reveal)
        for obj in self.trim:
            obj.hide_render=reveal>.18
        self.lab.hide_render=reveal<=.01
        for obj in self.center.children:
            obj.hide_render=not self.plan['beats'][1]['frame']<=frame<lab_start+14
        contact=ease((frame-lab_start-22)/(event['contact']+5-lab_start-22))
        self.canister.location=(mix(37.50,40.08,contact),-.16,mix(1.44,1.30,contact))
        self.canister.rotation_euler=(.22*(1-contact),-.54*(1-contact),.35)

        rot=self.rotor.rotation_euler.to_matrix()
        crew=self.crew.location.x
        stripe=rot@Vector((crew+self.STRIPE[0],self.STRIPE[1],self.STRIPE[2]))
        wide=Vector((.28,0,0))
        cabin=rot@Vector((crew+.61,0,.055))
        pull=ease(frame/27)
        enter=ease((frame-lab_start+32)/61)
        close=ease((frame-self.plan['count']+25)/24)
        camera_turn=ease((frame-238)/90)
        aim=stripe.lerp(wide,pull).lerp(cabin,enter).lerp(stripe,close)
        scale=mix(.098,15.8,pull)
        scale=mix(mix(scale,3.70,enter),.098,close)
        eye=aim+Vector((0,-12,0))
        self.view(eye,aim,49,scale)
        self.camera.rotation_quaternion=Quaternion((0,1,0),angle*camera_turn) @ self.camera.rotation_euler.to_quaternion()
        bpy.context.view_layer.update()
        points={
            'tether':self.project(rot@Vector((crew,-.16,0))),
            'stripe':self.project(stripe),
            'canister':self.project(self.canister.matrix_world.translation),
        }
        return {'shot':shot,'gap':round(separation,4),'reveal':round(reveal,4),'contact':round(contact,4),
                'points':points,'label':'OUTWARD WALL' if contact>=.995 and close<.1 else ''}


class ReleasingAnchor(RevisedGuardrail):
    BRACKET_X = 2.08
    GUIDE_BACK = 1.64

    @staticmethod
    def flare(x):
        return .68*(1-clamp(x/11))

    def __init__(self,plan):
        super().__init__(plan)
        self.camera.data.name = 'Test track and exposed anchor contact'
        self.scene.view_settings.exposure=.09
        for obj in self.head.children:
            obj.hide_render=not obj.name.startswith(('Blunt terminal strike plate','Diagonal black warning band'))
        for x,y,z,dim,name,mat in (
            (.57,-.19,.76,(2.16,.11,.39),'MFLEAT guide chute far wall','zinc'),
            (.49,.02,.93,(2.01,.55,.055),'MFLEAT guide chute upper flange','zinc'),
            (.49,.02,.58,(2.01,.55,.055),'MFLEAT guide chute lower flange','die'),
            (1.45,.23,.72,(.32,.11,.13),'Back of guide that trips the bracket','die'),
            (.11,.125,1.005,(.97,.08,.09),'Angled ridge on the terminal head','die'),
        ):
            self.b(name,(x,y,z),dim,mat,self.head,owner=self.cut,bevel=.018)
        self.posts[0][1].location.x=.13
        self.posts[1][1].location.x=1.75
        for _,post in self.posts:
            post.location.y=self.flare(post.location.x)
        self.b('Ground strut between the terminal posts',(.94,self.flare(.94),.091),
               (1.77,.14,.13),'die',owner=self.cut,bevel=.012)
        self.b('Paint witness line on the end post',(.13,self.flare(.13)+.034,.43),
               (.145,.036,.10),'stripe',owner=self.cut,bevel=.004)
        self.pin=(self.BRACKET_X,self.flare(self.BRACKET_X)+.25,.72)
        self.bracket=empty('Cable anchor release bracket',self.cut)
        self.b('Formed steel cable bracket',(0,0,0),(.25,.12,.22),'stripe',
               self.bracket,owner=self.cut,bevel=.024)
        self.b('Bracket saddle lip',(.013,-.065,.076),(.20,.10,.047),'die',
               self.bracket,owner=self.cut,bevel=.008)
        for height in (-.065,.065):
            self.c('Shoulder of rail bracket fastener',(self.pin[0]+.095,self.pin[1]-.10,self.pin[2]+height),
                   (self.pin[0]+.095,self.pin[1]-.024,self.pin[2]+height),.022,'steel',
                   owner=self.cut,sides=12)
        self.anchor=(.11,self.flare(.11)+.077,.345)
        self.cable=tube('Steel cable from post to the rail anchor',[(0,0,0)]*7,.024,
                       self.m['die'],self.cut)
        self.trace=tube('Wire lay catches light on the cable',[(0,0,0)]*7,.009,self.m['silver'],self.cut)

    def rail_profile(self,advance,kink):
        # Leave the W section intact until after it passes through the head.
        start=advance
        bins=[mix(38,start, i/55) for i in range(56)]
        coords=[]
        tracks=[(x,0,0) for x in bins]
        for i in range(1,self.N-len(bins)+1):
            u=i/(self.N-len(bins))
            x=start-u*max(.008,advance)
            fold=(1.16*u+.27*math.sin(8*u))*kink
            tracks.append((x,fold,-.17*ease(u*1.6)*kink))
        for x,y,z in tracks:
            for edge,height in self.rail_shape:
                coords.extend((x,self.flare(x)+y+edge,z+height))
        self.rail.data.vertices.foreach_set('co',coords)
        self.rail.data.update()

    def apply(self,frame):
        event=self.plan['events']
        shot,_=self.shot(frame)
        end=self.plan['count']
        loop=frame>=end-8
        side=shot==1
        opening=shot==0 or loop
        will_release=self.BRACKET_X-self.GUIDE_BACK
        if opening:
            clock=0 if loop else frame
            advance=mix(.16,1.01,ease(clock/65))
            release=ease((advance-will_release)/.33)
            kink=ease((advance-.70)/.43)
            approach=0
            eye,target,scale=(-.15,3.93,2.54),(1.24,.62,.67),5.32
            label='CONTROLLED TEST ANIMATION'
        elif side:
            advance=release=kink=0
            approach=0
            glance=event['side']+14
            pass_by=ease((frame-glance+31)/80)
            return_to_end=ease((frame-glance-32)/60)
            x=mix(7.0,15.4,pass_by)
            y=mix(-2.86,-.94,ease((frame-glance+28)/28))
            y=mix(y,-2.20,ease((frame-glance)/41))
            self.car.location=(x,y,0)
            self.car.rotation_euler.z=mix(.20,-.16,ease((frame-glance+12)/31))
            eye=mix((11.8,9.3,9.3),(-.54,4.7,2.93),return_to_end)
            target=mix((11.1,-.25,.55),(1.10,.62,.66),return_to_end)
            scale=mix(15.,5.18,return_to_end)
            label='SIDE CONTACT'
        else:
            impact,guide,gap,kink_event=(event[name] for name in ('impact','bracket','gap','kink'))
            approach=-1.4*(1-ease((frame-impact+27)/27))
            if frame<=guide:
                advance=will_release*ease((frame-impact)/max(1,guide-impact))
            elif frame<=gap+18:
                advance=will_release+.39*ease((frame-guide)/(gap+18-guide))
            else:
                advance=will_release+.39+.84*ease((frame-gap-18)/max(12,kink_event+22-gap-18))
            release=ease((advance-will_release)/.33)
            kink=ease((frame-gap-8)/max(12,kink_event+16-gap-8))
            eye,target,scale=(-.89,6.58,3.89),(1.36,.39,.65),7.1
            label='END CONTACT'
        self.head.location=(advance,self.flare(advance),0)
        if not side:
            self.car.location=(advance+approach-2.67,self.flare(advance)-.17,0)
            self.car.rotation_euler.z=0
        for wheel in self.wheels:
            wheel.rotation_euler.y=self.car.location.x/.313
        self.rail_profile(advance,kink)
        self.bracket.location=(self.pin[0]+.13*release,self.pin[1]+.46*release,self.pin[2]-.45*release)
        self.bracket.rotation_euler.x=-.56*release
        a,b=Vector(self.anchor),self.bracket.location.copy()
        cable=[tuple(a.lerp(b,i/6)+Vector((0,0,-.19*release*math.sin(i*math.pi/6))))
               for i in range(7)]
        line(self.cable,cable)
        line(self.trace,[tuple(Vector(point)+Vector((0,.018,.006))) for point in cable])
        self.view(eye,target,39,scale)
        bpy.context.view_layer.update()
        return {'shot':shot,'label':label,'release':round(release,4),'kink':round(kink,4),
                'head':round(advance,4),'camera':[eye,target,scale],
                'points':{'bracket':self.project(b),'post':self.project(a),'rail_anchor':self.project(self.pin),
                          'guide':self.project((advance+self.GUIDE_BACK,self.flare(advance)+.22,.73))}}


STAGES = {ESCALATOR: CombOpening, SHIP: CabinCutaway, GUARDRAIL: ReleasingAnchor}
