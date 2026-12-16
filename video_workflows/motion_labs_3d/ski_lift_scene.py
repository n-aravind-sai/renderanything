"""Landscape staging for the approved detachable-chairlift episode."""
from bisect import bisect_right
import math
import re

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from chairlift import BOARD, CLAMP, ENTRY, R, TURN, Z, Chair, ChairliftStage, carrier, grip_view, origin, route, section
from ski_lift_grip import SpringGrip
from ski_lift_script import FPS, SIZE
from world import Mesh, area, box, clamp, cylinder, ease, fade, group, material, mix, tube


def cue(beat, phrase):
    words=[re.sub(r'[^\w’]','',w['text'].lower()) for w in beat['words']]
    tokens=phrase.lower().split()
    for i in range(len(words)-len(tokens)+1):
        if words[i:i+len(tokens)]==tokens:
            return beat['words'][i]['frame']
    raise ValueError(f'{beat["id"]} has no spoken cue for {phrase!r}')


def interpolate(knots, frame):
    index=min(max(0,bisect_right([key[0] for key in knots],frame)-1),len(knots)-2)
    a,x=knots[index]
    b,y=knots[index+1]
    return mix(x,y,clamp((frame-a)/max(1,b-a)))


def camera_blend(a,b,u):
    return tuple(mix(p,q,u) for p,q in zip(a,b))


def uphill(y):
    return max(0.,y-4.4)*.13


class Comparison:
    """Two equal-scale runs driven by one simulated clock."""
    BOARDING_SPEED=.85
    LINE_SPEED=3.70
    EXIT=4.4
    END=6.5
    HEIGHTS=(3.30,-1.90)

    def __init__(self,m):
        self.group=group('Matched fixed and detachable tracks')
        self.chairs=[]
        self.base=104.
        colors=[material('Warm comparison rope','f5b86b',.3,.39,emission=.28),
                material('Cool comparison rope','55d6de',.3,.39,emission=.28)]
        neutral=material('Comparison dark blue floor','284251',.08,.62)
        backing=material('Comparison blue-gray backboard','1d303b',.04,.67,emission=.23)
        box('Comparison back wall',(101.,9.0,3.65),(.08,50.,22.),backing,self.group,bevel=0)
        mark=material('Equal distance ticks','8299a5',.12,.52,emission=.32)
        self.marker_bars=[]
        for index,height in enumerate(self.HEIGHTS):
            owner=self.group
            lane=Mesh()
            ramp=[(self.base,y,height+uphill(y)-.08) for y in section(-2.3,21,.24)]
            for a,b in zip(ramp,ramp[1:]):
                lane.face(((a[0]-1.35,a[1],a[2]),(a[0]+1.35,a[1],a[2]),
                           (b[0]+1.35,b[1],b[2]),(b[0]-1.35,b[1],b[2])),neutral)
            lane.object('Matching lane surface',owner)
            tube('Matching ground profile',[(self.base,y,height+uphill(y)-.038) for y in (-2.4,4.4,21.2)],
                 .032,mark,owner)
            box('Matching boarding platform',(self.base,-.85,height-.055),(2.54,2.20,.111),
                neutral,owner,bevel=.034)
            for y in (0,5,10,15,20):
                ground=height+uphill(y)-.03
                box('Matching distance tick',(self.base,y,ground), (2.68,.036,.022),mark,owner,bevel=0)
            self.chairs.append(Chair('Fixed chair' if index==0 else 'Detachable chair',owner,m))
            tube('Matched haul rope',[(self.base,y,height+Z+uphill(y)) for y in (-2.4,4.4,21.2)],
                 .033,colors[index],owner)
            if index==1:
                tube('Station track in detachable run',[(self.base+.17,-2.4,height+Z-.18),
                     (self.base+.17,4.45,height+Z-.18)],.044,m['rail'],owner)
            for y in (5,15):
                h=height+uphill(y)
                cylinder('Matching support tower',(self.base-.58,y,h),(self.base-.58,y,h+Z+.05),.053,m['rail'],owner,sides=12)
                cylinder('Matching crossbeam',(self.base-.58,y,h+Z+.05),(self.base+.35,y,h+Z+.05),.042,m['rail'],owner,sides=12)
            for n in range(9):
                obj=box('Moving reference on comparison cable',(0,0,0),(.078,.17,.078),colors[index],owner,bevel=.012)
                self.marker_bars.append((obj,index,n,height))
        area('Comparison key',(115,5.2,9.4),(104,8,2.5),3100,10.0,(.88,.94,1.),self.group)

    @classmethod
    def distance(cls,t):
        d0=cls.BOARDING_SPEED*1.0
        bend=2*(cls.EXIT-d0)/(cls.BOARDING_SPEED+cls.LINE_SPEED)
        a=max(0.,min(bend,t-1.))
        return (cls.BOARDING_SPEED*min(t,1.)+cls.BOARDING_SPEED*a+
                (cls.LINE_SPEED-cls.BOARDING_SPEED)*a*a/(2*bend)+
                cls.LINE_SPEED*max(0.,t-1.-bend))

    def move(self,t):
        positions=(self.BOARDING_SPEED*t,self.distance(t))
        heights=self.HEIGHTS
        for index,(chair,d,height) in enumerate(zip(self.chairs,positions,heights)):
            offset=.17*(1-ease((d-self.EXIT+.54)/.54)) if index else 0.
            open_amount=float(index)*(1-ease((d-self.EXIT+.36)/.36))
            chair.root.location=(self.base+offset,d,height+Z+uphill(d))
            chair.root.rotation_euler.z=0.
            chair.jaw.rotation_euler.y=-.77*open_amount
            chair.lever.rotation_euler.y=.52*open_amount
        for marker,index,n,height in self.marker_bars:
            v=(self.BOARDING_SPEED,self.LINE_SPEED)[index]
            y=-2.0+(n*2.8+t*v)%23.7
            marker.location=(self.base,y,height+Z+uphill(y))
        return positions


class SkiLiftLongStage(ChairliftStage):
    def __init__(self,plan):
        super().__init__(plan,grip_type=SpringGrip)
        self.camera.data.name='Landscape lens'
        self.begins=[b['frame'] for b in plan['beats']]
        self.beats={b['id']:b for b in plan['beats']}
        self.main_collections=tuple(c for c in self.scene.collection.children if c!=self.lighting)
        self.features=group('Instructional route marks')
        self.comparison=Comparison(self.m)
        warm=material('Orange chair position','ffab37',.16,.29,emission=.80)
        blue=material('Blue running-cable position','25d8ef',.12,.31,emission=.80)
        self.compare_clock_start=cue(self.beats['fixed'],'both chairs pass')
        self.compare_clock_end=cue(self.beats['detachable'],'in the same time')
        self.progress={}
        timed={
            'support': [('these little rollers',-5.22),('still pulling',-4.88)],
            'release': [('presses the roller',ENTRY+.015),('against the spring',ENTRY+.145),
                        ('lower jaw swings',ENTRY+.30),('gap appear',ENTRY+.55)],
            'boarding': [('their knees bend',BOARD-.21),('seat takes',BOARD-.016),('both skis leave',BOARD+.28)],
            'close': [('roller clears',CLAMP-.26),('spring closes',CLAMP-.13),
                      ('around the cable',CLAMP+.19),('rollers run out',CLAMP+.54)],
        }
        for name,steps in timed.items():
            self.progress[name]=[(cue(self.beats[name],phrase),value) for phrase,value in steps]
        self.gold=box('Grip witness mark',(0,0,0),(.062,.20,.065),warm,self.features,bevel=.017)
        self.blue=box('Cable witness mark',(0,0,0),(.105,.13,.096),blue,self.features,bevel=.027)
        self.paths=[]
        for kind,mat in (('cable',blue),('chair',warm)):
            centers=section(-1.55,TURN+3.35,.31)
            marker=[]
            for s in centers:
                start=origin(s-.090,(0,0,.57),kind=='chair')
                end=origin(s+.090,(0,0,.57),kind=='chair')
                marker.append(cylinder(f'{kind} route mark',start,end,.044,mat,self.features,sides=12))
            self.paths.append((kind,marker))
        self.strand.hide_render=True
        self.rope_witness=[]
        for i in range(25):
            self.rope_witness.append(box('Cable motion witness',(0,0,0),(.028,.103,.015),
                self.m['rope_glint'],self.features,bevel=.002))
        self.other_parts=tuple(self.other.root.children_recursive)
        self.third_parts=tuple(self.third.root.children_recursive)
        self.top_view=((.15,0.,14.),(.01,1.0,3.35),31.)
        self.story_wide=((10.6,-11.9,6.6),(.4,9.4,2.85),34.)
        self.board_view=((5.05,5.9,2.63),(1.55,1.25,1.18),39.)
        self.scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.45
        if abs(self.comparison.distance(1.)-.85)>1e-8 or not 18<self.comparison.distance(self.comparison.END)<20:
            raise RuntimeError('Comparison speeds and distance diverged from the setup.')

    def project(self,point):
        p=world_to_camera_view(self.scene,self.camera,Vector(point))
        return [round(p.x*SIZE[0],2),round((1-p.y)*SIZE[1],2),round(p.z,3)]

    def body_pose(self,s,settled):
        pose=self.skier(s,2 if settled else 0,0.)
        for ski,key in zip(self.skis,('bootLeft','bootRight')):
            ski.location=pose[key]
            ski.rotation_euler.x=-.10*ease((s-BOARD)/.6) if settled else 0.
        return pose

    def timed_path(self,name,frame,start,end):
        piece=self.beats[name]
        return interpolate([(piece['frame'],start),*self.progress[name],(piece['stop']-1,end)],frame)

    def comparison_view(self,frame):
        for collection in self.main_collections:
            collection.hide_render=True
        self.features.hide_render=True
        self.comparison.group.hide_render=False
        clock=clamp((frame-self.compare_clock_start)/(self.compare_clock_end-self.compare_clock_start))*self.comparison.END
        distances=self.comparison.move(clock)
        self.view((119.5,6.32,3.92),(104.,9.15,3.65),50.,16.8)
        bpy.context.view_layer.update()
        return {'clock':clock,'distance':distances,
                'ticks':[[self.project((104.,y,height+uphill(y)+.32)) for y in (0,5,10,15,20)]
                         for height in self.comparison.HEIGHTS],
                'comparisons':[self.project((104.,d,h+uphill(d)+1.40)) for d,h in zip(distances,self.comparison.HEIGHTS)]}

    @staticmethod
    def mechanism_view(s,releasing):
        x,y,z=carrier(s)[0]
        if releasing:
            return ((x+.49,y+1.22,z+.30),(x-.16,y,z+.012),47.)
        return ((x+.43,y-1.26,z+.19),(x+.18,y,z+.003),47.)

    def apply(self,frame):
        index=bisect_right(self.begins,frame)-1
        beat=self.plan['beats'][index]
        name=beat['id']
        u=(frame-beat['frame'])/(beat['stop']-beat['frame']-1)
        t=frame/FPS
        if name in ('fixed','detachable'):
            return self.comparison_view(frame)
        for collection in self.main_collections:
            collection.hide_render=False
        self.comparison.group.hide_render=True
        self.features.hide_render=False
        path_display=name=='return'
        marks=name=='accelerate'
        for obj in (self.gold,self.blue):
            obj.hide_render=not marks
        for kind,objects in self.paths:
            shown=clamp((u-(.22 if kind=='cable' else .43))/.29)
            for i,obj in enumerate(objects):
                obj.hide_render=not path_display or i>=round(shown*len(objects))
        p0,p1={
            'opening':(BOARD-.76,BOARD+.88),'approach':(-20.4,-5.45),
            'support':(-5.45,ENTRY-.065),'release':(ENTRY-.065,ENTRY+.64),
            'handoff':(ENTRY+.64,-3.62),'tires':(-3.62,-.26),'return':(-.26,TURN+.22),
            'boarding':(TURN+.22,BOARD+.41),'accelerate':(BOARD+.41,CLAMP-.25),
            'close':(CLAMP-.25,TURN+15.),'ending':(TURN+11.8,TURN+37.),
        }[name]
        if name in self.progress:
            s=self.timed_path(name,frame,p0,p1)
        elif name=='accelerate':
            s=mix(p0,p1,.66*u+.34*u*u)
        else:
            s=mix(p0,p1,u)
        self.chair.apply(s)
        self.other.apply(mix(TURN+11.5,TURN+37.5,u) if name=='opening'
                         else mix(BOARD-.92,BOARD-.15,u) if name=='ending' else TURN+26.5+2*u)
        self.third.apply(mix(-15,-4.04,u) if name=='ending' else -33.4+4*u)
        for obj in self.third_parts:
            obj.hide_render=name not in ('opening','approach','ending')
        for obj in self.other_parts:
            obj.hide_render=name not in ('opening','approach','ending')
        for tire,speed in self.tires:
            tire.rotation_euler.x=t*speed*.58/.163
        for i,obj in enumerate(self.rope_witness):
            mark=-19+(i*1.67+t*3.7*.62)%41.75
            xw,yw,zw=route(mark)[0]
            obj.location=(xw,yw,zw+.041)
            obj.rotation_euler.z=route(mark)[1]
            obj.hide_render=name=='accelerate'
        self.spokes.rotation_euler.z=-t*3.7*.62/R
        coat=(1-ease((u-.72)/.25) if name=='approach' else
              1. if name=='opening' else ease(u/.35) if name=='ending' else 0.)
        for mat in self.cover_mats:
            fade(mat,coat)
        for obj in self.panels:
            obj.hide_render=coat<.02
        rail_opacity=(ease((u-.69)/.24) if name=='close' else
                      0. if name=='release' else 1.)
        fade(self.near_rail,rail_opacity)
        for obj in self.near_rail_objects:
            obj.hide_render=rail_opacity<.02

        x,y,z=carrier(s)[0]
        entering=grip_view(x,y,z,True)
        exiting=grip_view(x,y,z,False)
        follow=((x+4.1,y+4.2,z+1.2),(x,y,z-1.25),33.)
        boarding=name in ('opening','boarding','accelerate','ending') or name=='close' and u>.74
        skier=self.body_pose(s,True) if boarding else None
        for ski in self.skis:
            ski.hide_render=not boarding
        if name=='opening':
            target=((9.2,-9.7,5.9),(.6,9.3,2.65),35.)
            view=camera_blend(self.story_wide,target,ease(u))
        elif name=='approach':
            start=((x-5.1,y+4.7,z+.24),(x,y,z-1.67),34.)
            up=((x-3.8,y+4.5,z+.92),(x,y,z-.57),40.)
            view=camera_blend(start,up,ease(u/.41))
            view=camera_blend(view,entering,ease((u-.67)/.33))
        elif name=='support':
            weight=((x-3.15,y+3.32,z+.85),(x,y,z-1.03),35.)
            view=camera_blend(entering,weight,ease((u-.36)/.30)*(1-ease((u-.75)/.25)))
        elif name=='release':
            macro=self.mechanism_view(s,True)
            view=camera_blend(entering,macro,ease(u/.13))
            clearance=((x-.055,y+1.73,z+.66),(x-.15,y,z-.032),48.)
            view=camera_blend(view,clearance,ease((u-.535)/.24))
        elif name=='handoff':
            lower=((x-3.37,y+5.40,z+.86),(x,y,z-1.12),40.)
            view=camera_blend(entering,lower,ease(u/.74))
        elif name=='tires':
            drive=((x-2.35,y+.98,z+.86),(x-.05,y-.15,z+.15),41.)
            wide=((x-3.78,y+3.2,z+1.52),(x,y,z-.55),39.)
            view=camera_blend(drive,wide,ease((u-.61)/.39))
        elif name=='return':
            first=((x-3.78,y+3.2,z+1.52),(x,y,z-.55),39.)
            view=camera_blend(first,self.top_view,ease(u/.36))
            if u>.85:
                view=camera_blend(view,self.board_view,ease((u-.85)/.15))
        elif name=='boarding':
            close=((4.53,5.2,2.21),(1.56,1.28,1.08),47.)
            view=camera_blend(self.board_view,close,ease(u))
        elif name=='accelerate':
            cable=p0+(p1-p0)*1.34*u+.32
            gx,gy,gz=origin(s,(0,0,.24))
            cx,cy,cz=origin(cable,(0,0,.055),False)
            self.gold.location=(gx,gy,gz)
            self.blue.location=(cx,cy,cz)
            view=((x+4.15,y+2.60,z+.87),(x-.13,(cy+y)*.5,z-.23),36.)
        elif name=='close':
            view=camera_blend(self.mechanism_view(s,False),follow,ease((u-.66)/.33))
        else:
            view=camera_blend(self.story_wide,((13,-12.5,7.4),(.8,12.8,3.33),34.),ease(u))
        self.view(*view)
        bpy.context.view_layer.update()
        info={'grip':self.project((x,y,z))}
        if name in ('opening','ending'):
            slow=carrier(s if name=='opening' else mix(BOARD-.92,BOARD-.15,u))[0]
            fast=carrier(mix(TURN+11.5,TURN+37.5,u) if name=='opening' else s)[0]
            info['slow_chair']=self.project((slow[0],slow[1],slow[2]-2.62))
            info['fast_chair']=self.project((fast[0],fast[1],fast[2]-2.65))
        if name=='support':
            info['load_path']=[self.project(origin(s,point)) for point in
                               ((-.246,0,-.16),(.15,0,-.11),(.19,0,-.77),(0,-.12,-2.14),(0,-.19,-2.68))]
        if name in ('release','close'):
            grip=self.chair.grip
            info.update({key:self.project(origin(s,point)) for key,point in grip.features().items()})
            info['coil_length']=grip.length
            info['cable']=self.project(origin(s,(0.,-.074,0.),False))
            info['cable_gap']=abs(carrier(s)[0][0]-route(s)[0][0])
        if name=='tires':
            info['plate']=self.project(origin(s,(0,0,.22)))
        if marks:
            info['cable_mark']=self.project(self.blue.location)
            info['chair_mark']=self.project(self.gold.location)
        if skier:
            screen={key:self.project(value) for key,value in skier.items()}
            hx,hy,depth=screen['head']
            if -80<hx<SIZE[0]+80 and -50<hy<SIZE[1]+55 and depth>.6:
                info['skier']=screen
                if s>=BOARD-.025:
                    info['mask']=[self.project(self.chair.root.matrix_world @ Vector(point))
                                  for point in ((.813,-.217,-2.77),(.813,.259,-2.77),
                                                (.813,.259,-3.016),(.813,-.217,-3.016))]
        return info
