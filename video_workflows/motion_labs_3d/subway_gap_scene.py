"""Two gaps and a sliding platform edge at Union Square."""

import math

import bpy
from mathutils import Vector

from world import Mesh, Stage, area, box, clamp, cylinder, ease, empty, group, material, mix, surface


END_DOOR=-4.58
CAR_SILL=.008
PLATE_NOSE=.48
EXTENSION=.448
PLATE_TOP=1.065


def gap(x):
    return max(.112,.485-.0177*x*x)


def strip(name, stops, front, back, top, bottom, mat, owner, parent=None):
    vertices=[]
    for x in stops:
        vertices.extend(((x,front(x),bottom),(x,back(x),bottom),
                         (x,back(x),top),(x,front(x),top)))
    faces=[(3,2,1,0)]
    for j in range(len(stops)-1):
        i=4*j
        for k in range(4):
            n=(k+1)%4
            faces.append((i+k,i+n,i+n+4,i+k+4))
    i=len(vertices)-4
    faces.append((i,i+1,i+2,i+3))
    return surface(name,vertices,faces,mat,owner,parent)


class UnionSquare(Stage):
    def __init__(self,plan):
        super().__init__(plan,(.21,.27,.34))
        self.scene.view_settings.exposure=.38
        self.scene.world.node_tree.nodes['Background'].inputs[1].default_value=.50
        self.camera.data.name='Two-door overhead and steady platform cutaway'
        styles={
            'steel': ('a9b5be',.54,.34,('838f98','b4bbc2',29,.085)),
            'rail': ('6d7880',.62,.36),
            'dark': ('303943',.33,.45),
            'rubber': ('1c2226',.08,.63),
            'yellow': ('e3a21c',.08,.49,('b37b21','ebb42e',25,.08)),
            'nose': ('f0b322',.14,.37),
            'floor': ('81786e',.10,.54,('716a60','9c9387',18,.14)),
            'wall': ('d3c8aa',.06,.50),
            'tilejoint': ('676455',.06,.6),
            'trackbed': ('282319',.08,.81,('322e27','534c41',12,.22)),
            'glass': ('395059',.30,.25),
            'inside': ('485259',.14,.48),
            'seat': ('557c8d',.12,.42),
            'column': ('344856',.31,.47),
            'accent': ('8f342e',.28,.40),
        }
        self.m={key:material(key,*setting) for key,setting in styles.items()}
        self.m['light']=material('Warm-white station strips','fff1cb',.02,.24,emission=1.3)
        self.station=group('14th Street Union Square platform')
        self.car=group('Lexington Avenue express subway car')
        self.hardware=group('Ribbed steel platform extension')
        self.build_platform()
        self.build_car()
        self.build_extension()
        for x in (-5.6,-.25,4.9):
            area('Overhead station fluorescent bank',(x,2.55,3.70),(x,-.25,.78),430,3.4,
                 (1,.94,.81),self.lighting)
            self.b(self.station,'Opal overhead strip',(x,4.84,3.83),(2.88,.19,.09),'light',bevel=.025)
        area('Cool station bounce near the platform',(-.8,3.20,2.70),(-.4,.58,1),93,4.6,
             (.78,.89,1),self.lighting)
        area('Subway cabin light',(0,-1.25,2.95),(0,-.15,1.05),48,1.1,
             (.91,1,.90),self.lighting)

    def b(self,owner,name,position,size,mat,parent=None,bevel=.018):
        return box(name,position,size,self.m[mat],owner,parent,bevel)

    def build_platform(self):
        c=self.station
        for start,end,slot in ((-16,-1.19,False),(-1.19,1.19,True),(1.19,16,False)):
            xs=[mix(start,end,i/30) for i in range(31)]
            near=(lambda x: 1.44) if slot else gap
            strip('Continuous curve of the concrete platform',xs,near,lambda x:7.9,1.037,.78,
                  self.m['floor'],c)
            if not slot:
                strip('Fixed yellow edge',xs,gap,lambda x:gap(x)+.34,1.055,1.031,
                      self.m['yellow'],c)
                dots=Mesh()
                for i in range(math.ceil(start/.15),math.floor(end/.15)+1):
                    x=i*.15
                    for row in range(3):
                        y=gap(x)+.069+row*.094
                        dots.rod((x,y,1.054),(x,y,1.064),.019,self.m['nose'],sides=6)
                dots.object('Raised studs on the fixed platform edge',c)
        self.b(c,'Dark recess below the moving edge',(0,1.02,.795),(2.40,1.13,.13),'dark')
        floor=Mesh()
        for x in range(-16,17):
            for band in (1.72,2.45,3.14,3.9,4.6,5.3,6.0,6.7,7.4):
                floor.box((x,band,1.038),(.495,.004,.002),self.m['tilejoint'])
            floor.box((x,4.69,1.038),(.005,3.40,.002),self.m['tilejoint'])
        floor.object('Long grout joints on the platform',c)
        for x in (-8,-3.7,3.4,8.2):
            self.b(c,'Riveted steel platform column',(x,3.02,2.48),(.23,.29,2.86),'column')
            self.b(c,'Platform column foot',(x,3.02,1.10),(.39,.44,.12),'dark')
        self.b(c,'Dark rail bed',(0,-1.81,-.16),(34,6.2,.27),'trackbed',bevel=0)
        self.b(c,'Tiled wall behind the train',(0,-3.55,1.96),(34,.19,3.9),'wall')
        for y in (-.53,-2.10):
            self.b(c,'Steel track head',(0,y,.082),(34,.075,.117),'rail',bevel=.009)
        ties=Mesh()
        for i in range(-28,29):
            ties.box((i*.53,-1.30,.015),(.122,1.26,.04),self.m['dark'])
        ties.object('Sleepers along express track',c)

    def build_car(self):
        c=self.car
        self.b(c,'Stainless underframe',(0,-1.3,.82),(15.7,2.5,.39),'dark',bevel=.066)
        self.b(c,'Continuous straight door sill',(0,-.30,1.011),(15.7,.612,.091),'steel',bevel=.012)
        self.b(c,'Train interior floor',(0,-1.30,.994),(15.6,2.51,.15),'inside')
        self.b(c,'Opposite stainless wall',(0,-2.61,2.22),(15.75,.108,2.32),'steel',bevel=.043)
        self.b(c,'Car shoulder above the near windows',(0,-.11,2.90),(15.80,.22,.52),'steel',bevel=.063)
        self.b(c,'Rolled silver roof',(0,-1.32,3.13),(15.85,2.61,.27),'steel',bevel=.100)
        self.b(c,'Interior cove light',(0,-1.47,2.997),(14.9,.089,.030),'light')
        self.b(c,'Long molded interior seat',(0,-2.28,1.56),(14.6,.52,.16),'seat',bevel=.044)
        for x in (-.46,.41):
            cylinder('Stainless grab pole past the middle doorway',(x,-.57,1.079),
                     (x,-.57,2.90),.023,self.m['rail'],c,sides=20,bevel=.003)
        for start,end in ((-7.88,END_DOOR-.63),(END_DOOR+.63,-.63),
                          (.63,-END_DOOR-.63),(-END_DOOR+.63,7.88)):
            self.b(c,'Continuous steel bodywork between doorways',((start+end)/2,-.105,1.93),
                   (end-start,.16,1.76),'steel',bevel=.012)
        for x in (-7.7,-6.86,-2.30,2.30,6.86,7.7):
            panel=1.6 if abs(x)<7 else .49
            self.b(c,'Stainless side panel',(x,-.051,1.92),(panel,.101,1.73),'steel',bevel=.031)
            self.b(c,'Car side window gasket',(x,.007,2.20),(panel*.76,.029,.60),'rubber',bevel=.060)
            self.b(c,'Smoked passenger window',(x,.027,2.20),(panel*.68,.020,.52),'glass',bevel=.051)
            self.b(c,'Low maroon stripe on car side',(x,.007,1.63),(panel,.015,.075),'accent',bevel=.002)
        self.door_leaves=[]
        for center in (END_DOOR,0,-END_DOOR):
            for s in (-1,1):
                self.b(c,'Door pocket post',(center+s*.78,-.042,1.935),(.261,.143,1.78),'steel')
                self.b(c,'Doorway rubber liner',(center+s*.632,.016,1.93),(.036,.057,1.76),'rubber',bevel=.008)
                root=empty('Sliding middle door' if center==0 else 'Closed end door',c)
                root.location.x=center+s*.307
                self.b(c,'Stainless door leaf',(0,-.009,1.918),(.603,.125,1.70),'steel',root,bevel=.030)
                self.b(c,'Door window rubber rim',(0,.060,2.267),(.337,.027,.510),'rubber',root,bevel=.062)
                self.b(c,'Door window glass',(0,.077,2.267),(.283,.016,.454),'glass',root,bevel=.052)
                self.b(c,'Thin vertical door seal',(-s*.296,.061,1.91),(.021,.032,1.631),
                       'rubber',root,bevel=.006)
                if center==0:
                    self.door_leaves.append((root,s))
        for x in (-6.18,6.18):
            for y in (-.53,-2.10):
                cylinder('Rail car wheel',(x,y-.083,.44),(x,y+.083,.44),.353,
                         self.m['dark'],c,sides=32,bevel=.017)

    def build_extension(self):
        c=self.hardware
        self.carriage=empty('Guided sliding platform plate',c)
        self.b(c,'The ribbed plate',(0,1.032,1.023),(2.34,1.14,.074),'rail',self.carriage,.009)
        slats=Mesh()
        for i in range(-36,37):
            slats.box((i*.030,.992,PLATE_TOP),(.006,.497,.007),self.m['dark'])
        slats.object('Parallel treads across sliding section',c,self.carriage)
        self.b(c,'Yellow leading edge of moving platform',(0,PLATE_NOSE+.015,1.065),
               (2.325,.052,.027),'nose',self.carriage,.005)
        # The cutaway leaves the two ends supported and exposes the nearer fixed guide.
        for x in (-1.143,1.143):
            self.b(c,'Fixed sliding guide',(x,.88,.932),(.071,.83,.084),'steel',bevel=.008)
            self.b(c,'Moving slide shoe',(x,.973,.977),(.095,.45,.052),'dark',self.carriage,.008)
            for y in (.62,.89,1.19):
                cylinder('Guide roller',(x-.061,y,.940),(x+.061,y,.940),.039,
                         self.m['steel'],c,sides=20,bevel=.004)
        self.b(c,'Cut floor edge beside the exposed guide',(-1.34,1.06,.902),
               (.29,1.04,.13),'floor',bevel=.005)

    def apply(self,frame):
        p=self.plan['picture_events']
        beats=self.plan['beats']
        marks=self.plan['events']
        slide=marks['slide']-7
        settle=marks['watch']-7
        move=.73*ease((frame-slide)/(settle-slide))+.27*ease((frame-settle)/(p['contact']-settle))
        move*=1-ease((frame-p['door_shut'])/(p['plate_reset']-p['door_shut']))
        door=ease((frame-p['contact']-4)/(p['door_open']-p['contact']-4))
        door*=1-ease((frame-p['hold_end'])/(p['door_shut']-p['hold_end']))
        self.carriage.location.y=-EXTENSION*move
        for leaf,s in self.door_leaves:
            leaf.location.x=s*(.307+.582*door)
        reset=ease((frame-p['door_shut'])/(p['last']-p['door_shut']))
        move_camera=marks['curve']+19
        transition=ease((frame-move_camera)/(beats[2]['frame']-move_camera-7))
        drift=ease(frame/116)*(1-transition)*(1-reset)
        start_aim=(-2.30+.19*drift,.25,1.30)
        start_eye=(-8.64+.19*drift,2.65,10.9)
        end_aim=(.06,.34,1.365)
        end_eye=(-2.98,4.85,4.03)
        blend=transition*(1-reset)
        self.view(mix(start_eye,end_eye,blend),mix(start_aim,end_aim,blend),42,mix(7.23,3.55,blend))
        bpy.context.view_layer.update()
        nose=PLATE_NOSE-EXTENSION*move
        return {'travel':round(move,5),'door':round(door,5),'camera_mix':round(blend,5),
                'gap_m':round(nose-CAR_SILL,4),
                'points':{
                    'middle_sill':self.project((0,CAR_SILL,PLATE_TOP)),
                    'end_sill':self.project((END_DOOR,CAR_SILL,PLATE_TOP)),
                    'end_platform':self.project((END_DOOR,gap(END_DOOR),PLATE_TOP)),
                    'nose':self.project((0,nose,PLATE_TOP)),
                    'guide':self.project((-1.143,.775,.957)),
                }}
