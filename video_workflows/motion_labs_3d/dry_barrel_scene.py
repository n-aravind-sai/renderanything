"""A winter curb, buried dry-barrel hydrant, and two drain paths."""

import math
import random

import bpy

from environment_lighting import daylight, rectangular_source
from landing_plow_realism import sky_haze
from world import Mesh, Stage, box, clamp, cylinder, ease, empty, fade, group, material, mix, surface, tube


SEAT=-1.56
DRAIN=-1.49
FROST=-.65


def shell(name,profile,owner,mat,*,start=0,end=math.tau,center=(0.,0.),steps=64,parent=None):
    coords=[]
    for r,z in profile:
        coords.extend((center[0]+r*math.cos(a),center[1]+r*math.sin(a),z)
                      for i in range(steps+1) for a in (mix(start,end,i/steps),))
    faces=[(j*(steps+1)+i,j*(steps+1)+i+1,(j+1)*(steps+1)+i+1,(j+1)*(steps+1)+i)
           for j in range(len(profile)-1) for i in range(steps)]
    obj=surface(name,coords,faces,mat,owner,parent)
    for p in obj.data.polygons:
        p.use_smooth=True
    return obj


class DryBarrelStage(Stage):
    def __init__(self,plan):
        super().__init__(plan,(.55,.67,.78))
        self.set=group('Winter neighborhood curb and open soil section')
        self.machine=group('Dry-barrel hydrant cutaway and fluid')
        self.m={
            'red':material('Painted ductile iron','b12f2a',.32,.34,('8d2727','d44438',70,.15)),
            'rim':material('Machined red cut edges','d65b49',.38,.33),
            'iron':material('Water main cast iron','667781',.52,.44,('4b5d65','7a8a8b',64,.13)),
            'brass':material('Machined bronze seat','bb9760',.68,.27,('a37c4b','c6a270',109,.11)),
            'steel':material('Stainless valve stem','b0bdc4',.76,.25,('9ca7b1','c9d0d2',99,.09)),
            'rubber':material('Encapsulated rubber valve','354147',.01,.57,('27323a','485055',81,.12)),
            'water':material('Deep water in the cutaway','4f9cb7',.09,.17),
            'ripple':material('Clear blue-white water glints','add7e6',.08,.21,emission=.16),
            'flow':material('Water descending into gravel','78b5cd',.04,.20,emission=.095),
            'cover':material('Neighborhood lawn under frost','5b6453',0,.73,('465542','6a7159',8,.22)),
            'road':material('Cold gray wet asphalt','454f57',.06,.41,('39434d','5d656a',36,.22)),
            'concrete':material('Residential concrete curb','a4abac',.01,.53,('868f96','a9afad',20,.24)),
            'snow':material('Granular snow by the curb','d5dfdf',0,.68,('b9cad0','edf1ee',34,.09)),
            'upper':material('Dark frost-saturated topsoil','65564e',0,.79,('4e443c','7a6858',14,.29)),
            'sub':material('Brown loam and clay','8d7360',0,.78,('604e44','a18a70',16,.28)),
            'bed':material('Dark sandy base bedding','655d55',0,.77,('494841','7c7166',21,.30)),
            'siding':material('Muted cream clapboard siding','a6a291',0,.67,('929183','bcb5a2',32,.09)),
            'window':material('Cold house window glass','506b75',.36,.23),
        }
        daylight(self,azimuth_degrees=-132,elevation_degrees=35,sun_energy=1.08,sky_strength=.76,
                 sun_color=(1,.91,.79),angular_degrees=5.7)
        sky_haze(self,overcast=True)
        rectangular_source(self,'Broad skylight along the open section',(-1.9,-3,1.1),(0,0,-.65),energy=250,
                           width=4.0,height=2.6,color=(.81,.90,1))
        rectangular_source(self,'Soft reflected fill from the soil cut face',(.78,-2,-1.5),(0,0,-1.62),energy=53,
                           width=2.2,height=1.4,color=(1,.91,.76))
        self.build_ground()
        self.build_hydrant()
        self.build_water()

    def build_ground(self):
        m=self.m; owner=self.set
        box('Underground cut face, dark topsoil',(0,2.2,-.294),(13,4.01,.57),m['upper'],owner,bevel=.02)
        box('Underground cut face, frozen loam',(0,2.25,-.76),(13,3.95,.38),m['sub'],owner,bevel=.026)
        box('Underground cut face, below frost',(0,2.23,-1.45),(13,3.90,1.00),m['bed'],owner,bevel=.038)
        box('Buried service plinth',(0,.37,-2.18),(13,4.8,.25),m['sub'],owner,bevel=.025)
        box('Turf at grade',(0,2.8,.003),(22,5.7,.044),m['cover'],owner,bevel=.017)
        box('Sidewalk',(0,.91,.046),(18,1.33,.056),m['concrete'],owner,bevel=.008)
        box('Concrete winter curb',(0,.21,.024),(14,.205,.139),m['concrete'],owner,bevel=.021)
        box('Far lane of wet asphalt',(0,5.6,.012),(46,3.62,.095),m['road'],owner,bevel=.023)
        rng=random.Random(83514)
        pieces=Mesh()
        dirt_colors=[material('Aggregate tone '+str(i),c,.04,.75) for i,c in enumerate(
            ('5b5349','695f54','908175','77716a','978778','484b49','80746b','a29681'))]
        for i in range(1460):
            x=rng.uniform(-3.4,3.4)
            z=rng.uniform(-2.05,-.10)
            scale=rng.uniform(.013,.054)
            y=.250+rng.uniform(-.018,.035)
            rocky=rng.choice(dirt_colors)
            top=(x,z+scale,y-scale*.48)
            outline=[(x+scale*math.cos(a),z+scale*.7*math.sin(a),y) for a in (0,1.1,2.3,3.52,4.77)]
            for a,b in zip(outline,(*outline[1:],outline[0])):
                pieces.face(((a[0],a[2],a[1]),(b[0],b[2],b[1]),(top[0],top[2],top[1])),rocky)
        for i in range(248):
            sign=-1 if i%2 else 1
            x=sign*rng.uniform(.32,.81)
            y=rng.uniform(-.16,.25)
            z=rng.uniform(-1.89,-1.67)
            scale=rng.uniform(.017,.065)
            pts=[(x+scale*math.cos(a),y+scale*.74*math.sin(a),z-.048) for a in (0,1.25,2.5,3.75,5.0)]
            peak=(x+rng.uniform(-.02,.02),y,z+scale*.38)
            stone=rng.choice(dirt_colors)
            for a,b in zip(pts,(*pts[1:],pts[0])):
                pieces.face((a,b,peak),stone)
        pieces.object('Section-facing soil stones and drain gravel bed',owner)
        snow=Mesh()
        for _ in range(355):
            x=rng.uniform(-7,7); y=rng.uniform(.063,3.8)
            r=rng.uniform(.025,.20)
            h=.082 if .30<y<1.61 else .035
            points=[(x+r*math.cos(a),y+r*.42*math.sin(a),h+rng.uniform(-.012,.008))
                    for a in (0,1.25,2.5,3.75,5)]
            snow.face(tuple(points),m['snow'])
        snow.object('Thin irregular snow patches at the curb',owner)
        self.neighborhood()

    def neighborhood(self):
        m=self.m; owner=self.set
        for x,y in ((-5.0,10.4),(2.18,12.4),(8.95,14.4)):
            box('Setback neighborhood house',(x,y,1.43),(5.0,3.8,2.75),m['siding'],owner,bevel=.035)
            roof=Mesh()
            r=[(x-2.65,y-2.07,2.79),(x+2.65,y-2.07,2.79),(x+2.65,y,4.07),(x-2.65,y,4.07)]
            roof.face(r,m['snow'])
            roof.face(((x-2.65,y,4.07),(x+2.65,y,4.07),(x+2.65,y+2.07,2.79),(x-2.65,y+2.07,2.79)),m['road'])
            roof.face(((x-2.64,y-2.07,2.77),(x-2.64,y,4.07),(x-2.64,y+2.07,2.77)),m['siding'])
            roof.object('Snow over a pitched residential roof',owner)
            for off in (-1.65,1.46):
                box('Residential window casing',(x+off,y-1.92,1.92),(1.10,.081,.98),m['concrete'],owner,bevel=.01)
                box('Dark window glazing',(x+off,y-1.97,1.92),(.93,.025,.82),m['window'],owner,bevel=.008)
        wood=material('Bare winter tree bark','69574b',.02,.79,('4e423a','7a6a59',42,.21))
        branches=Mesh()
        rng=random.Random(9261)
        for x,y in ((-2.55,4.67),(1.31,7.30),(5.93,9.5),(-6.7,12.9)):
            trunk=(x+.08,y,4.2)
            branches.rod((x,y,0),trunk,.22,wood,.053,9)
            for j in range(13):
                h=1.92+j*.168
                a=j*2.39
                length=rng.uniform(.65,1.55)*(1-j*.032)
                tip=(x+math.cos(a)*length,y+math.sin(a)*length,h+.67)
                branches.rod((x,y,h),tip,.060,wood,.017,6)
                turn=a+.62
                branches.rod(tip,(tip[0]+math.cos(turn)*.39,tip[1]+math.sin(turn)*.39,tip[2]+.46),.019,wood,.004,6)
        branches.object('Leafless trees beyond the sidewalk',owner)

    def build_hydrant(self):
        m=self.m; owner=self.machine
        upper=[(.154,.083),(.145,.696),(.154,.741),(.177,.764),(.177,.791),(.147,.805),
               (.132,.847),(.097,.878),(.062,.892),(.001,.892)]
        shell('Upper cast hydrant body, far half',upper,owner,m['red'],end=math.pi)
        self.skin=shell('Upper hydrant side cover',upper,owner,m['red'],start=math.pi)
        self.skin_mat=m['red'].copy()
        self.skin.data.materials.clear(); self.skin.data.materials.append(self.skin_mat)
        flange=[(.151,.101),(.188,.112),(.188,.171),(.151,.183)]
        shell('Upper witness flange far side',flange,owner,m['red'],end=math.pi)
        self.flange=shell('Upper witness flange near side',flange,owner,self.skin_mat,start=math.pi)
        body=[(.154,.12),(.154,-1.42),(.197,-1.45),(.197,-1.64),(.168,-1.74),(.168,-1.92)]
        shell('Buried cutaway cast barrel',body[::-1],owner,m['iron'],end=math.pi)
        mesh=Mesh()
        for sign in (-1,1):
            a=sign*.154
            b=sign*.129
            mesh.face(((a,-.007,-1.44),(b,-.007,-1.44),(b,-.007,.10),(a,-.007,.10)),m['rim'])
            mesh.face(((a,-.007,.10),(b,-.007,.10),(b,-.007,.735),(a,-.007,.735)),m['rim'])
        mesh.object('Sectioned red casting faces',owner)
        self.nut=empty('Operating nut rotates and stem lifts',owner)
        self.nut.location=(0,0,.899)
        cylinder('Pentagonal operating nut',(0,0,0),(0,0,.084),.051,m['steel'],owner,self.nut,sides=5,bevel=.005)
        for a in (0,1.05,2.1,3.15,4.2,5.25):
            x,y=.163*math.cos(a),.163*math.sin(a)
            cylinder('Bonnet perimeter stud',(x,y,.775),(x,y,.812),.015,m['steel'],owner,sides=6,bevel=.003)
        for side in (-1,1):
            z=.59 if side>0 else .57
            cylinder('Cast side outlet',(side*.13,0,z),(side*.283,0,z),.078,m['red'],owner,sides=48,bevel=.012)
            cylinder('Outlet coupling',(side*.26,0,z),(side*.304,0,z),.091,m['steel'],owner,sides=44,bevel=.009)
            if side>0:
                cylinder('Hex nozzle cap',(side*.303,0,z),(side*.35,0,z),.081,m['red'],owner,sides=8,bevel=.009)
        self.front_cap=cylinder('Front pumper cap',(0,-.13,.48),(0,-.238,.48),.110,m['red'],owner,sides=40,bevel=.014)
        cylinder('Test elbow connection',(-.299,0,.568),(-.376,0,.568),.065,m['iron'],owner,sides=45,bevel=.007)
        tube('Short outlet test elbow',[(-.37,0,.568),(-.44,0,.549),(-.47,0,.47)],.050,m['iron'],owner)
        self.rod=empty('Main valve and drain slides on one stem',owner)
        cylinder('Stainless operating stem',(0,0,-1.608),(0,0,.823),.022,m['steel'],owner,self.rod,sides=32,bevel=.003)
        cylinder('Encapsulated main valve disc',(0,0,-1.609),(0,0,-1.560),.106,m['rubber'],owner,self.rod,sides=64,bevel=.007)
        cylinder('Stem valve disc retaining plate',(0,0,-1.617),(0,0,-1.604),.062,m['steel'],owner,self.rod,sides=40,bevel=.002)
        shell('Bronze main valve seat cross section',[(.106,SEAT),(.171,SEAT),(.171,SEAT+.03),(.106,SEAT+.03)],owner,m['brass'],end=math.pi)
        for side in (-1,1):
            box('Stem-linked bronze drain slide',(side*.135,-.010,DRAIN+.141),(.027,.046,.107),m['brass'],owner,self.rod,bevel=.006)
            tube('Drain slide bridge',[(0,0,-1.578),(side*.110,0,-1.588),(side*.135,0,-1.39)],.012,m['steel'],owner,self.rod)
            cylinder('Buried brass drain bore',(side*.153,0,DRAIN),(side*.241,0,DRAIN),.036,m['brass'],owner,sides=32,bevel=.003)
            cylinder('Dark drain passage interior',(side*.215,-.008,DRAIN),(side*.242,-.008,DRAIN),.023,m['bed'],owner,sides=28,bevel=.001)
        tube('Side profile of buried feed from municipal main',[(0,.015,-1.60),(0,.015,-1.81),(.085,.015,-1.955),(.22,.015,-1.98),(1.76,.015,-1.98)],.119,m['iron'],owner)
        tube('Visible water in the still-full main',[(0,-.092,-1.66),(0,-.091,-1.823),(.10,-.092,-1.947),(.255,-.092,-1.98),(1.75,-.092,-1.98)],.046,m['water'],owner)

    def build_water(self):
        m=self.m; owner=self.machine
        self.fluid=empty('Falling water column',owner)
        self.fluid.location.z=SEAT+.027
        self.waterwall=shell('Transparent water inside barrel',[(.119,0),(.119,1)],owner,m['water'],start=math.pi,end=math.tau,parent=self.fluid)
        fade(m['water'],.43)
        self.top=cylinder('Barrel water meniscus',(0,0,.000),(0,0,.008),.120,m['ripple'],owner,sides=64,bevel=.003)
        self.seams=[]
        for i in range(4):
            phi=math.pi+.31+i*.70
            self.seams.append(tube('Long fluid refraction line',[(.121*math.cos(phi),.121*math.sin(phi),0),
                                 (.121*math.cos(phi),.121*math.sin(phi),1)],.0018,m['ripple'],owner,self.fluid))
        self.jet=tube('Visible external outlet flow',[(-.47,0,.473),(-.48,-.01,.378),(-.538,-.01,.28),(-.62,-.02,.16),(-.73,-.015,.083)],
                      .036,m['flow'],owner)
        self.drain_streams=[]
        self.drops=[]
        template=Mesh()
        template.rod((0,0,-.006),(0,0,.010),.007,m['ripple'],.003,sides=5)
        drop=template.object('First rain-lit drainage drop',owner)
        rng=random.Random(4182)
        for side in (-1,1):
            coords=[(side*.220,-.008,DRAIN),(side*.293,-.026,DRAIN-.019),(side*.375,-.053,DRAIN-.069),
                    (side*.435,-.098,DRAIN-.13),(side*.470,-.105,DRAIN-.222)]
            stream=tube('Water from buried drain',coords,.022,m['flow'],owner)
            self.drain_streams.append((stream,side,coords))
            for i in range(28):
                other=drop if side<0 and i==0 else drop.copy()
                if other!=drop:
                    owner.objects.link(other)
                size=rng.uniform(.56,1.36)
                other.scale=(size,size,size)
                self.drops.append((other,side,rng.random(),rng.uniform(-.024,.023)))

    def apply(self,frame):
        shot,u=self.shot(frame)
        e=self.plan['events']; beats=self.plan['beats']
        if shot==0:
            shut=ease((frame-e['closed']+14)/20)
            level=.68-.28*ease((frame-e['closed'])/max(1,beats[0]['stop']-e['closed']))
        elif shot==1:
            shut=.33*ease((frame-e['stem']+15)/max(35,e['depth']-e['stem']))
            level=.60
        elif shot==2:
            shut=.33+.67*ease((frame-e['seat']+23)/max(40,e['drain']-e['seat']+32))
            level=.60-.37*ease((frame-e['flow']+10)/max(1,beats[2]['stop']-e['flow']+15))
        else:
            shut=1.
            level=mix(.23,SEAT+.037,ease((frame-beats[3]['frame'])/max(40,e['empty']-beats[3]['frame']+30)))
        opening=ease((shut-.74)/.25)
        self.nut.rotation_euler.z=shut*math.pi*1.85
        self.rod.location.z=-.144*(1-shut)
        depth=clamp((level-SEAT-.027)/2.25)
        self.fluid.scale.z=max(.001,level-SEAT-.027)
        self.waterwall.hide_render=depth<.017
        for obj in self.seams:
            obj.hide_render=depth<.017
        self.top.location.z=level
        self.top.hide_render=depth<.017
        self.jet.hide_render=shot!=0 or shut>.92
        self.jet.data.bevel_depth=.038*max(.10,(1-shut))
        flow=opening*clamp(depth*6.5)
        for stream,side,coords in self.drain_streams:
            stream.hide_render=flow<.06
            stream.data.bevel_depth=.021*max(.06,flow)*(1+.09*math.sin(frame*.64+side))
            for i,(point,(x,y,z)) in enumerate(zip(stream.data.splines[0].points,coords,strict=True)):
                point.co=(x,y+math.sin(frame*.35+i*.8)*.007*i/4,z,1)
        for obj,side,phase,lane in self.drops:
            p=(frame*.088+phase)%1.
            obj.location=(side*mix(.231,.51,p),-.017-.142*p+lane*p,DRAIN-.23*p**1.56)
            obj.hide_render=flow<.06 or phase>flow

        wide=((1.65,-3.49,1.44),(.025,-.014,-.42),38.)
        if getattr(self,'alternate',False):
            wide=((.95,-3.34,1.12),(.0,-.012,-.42),39.)
        head=((.66,-2.24,.81),(0,-.01,.50),45.)
        proof=((.275,-1.62,-.88),(.015,-.014,-1.55),37.)
        if shot==0:
            camera=wide
            reveal=ease((frame-e['closed']-3)/26)*.27
        elif shot==1:
            camera=tuple(mix(a,b,ease(u/.25)) for a,b in zip(wide,head,strict=True))
            camera=tuple(mix(a,b,ease((u-.27)/.63)) for a,b in zip(camera,proof,strict=True))
            reveal=.27+.73*ease(u/.41)
        elif shot==2:
            camera=proof
            reveal=1.
        else:
            camera=tuple(mix(a,b,ease(u/.38)) for a,b in zip(proof,wide,strict=True))
            reveal=1.
        fade(self.skin_mat,1-reveal)
        self.skin.hide_render=reveal>.996
        self.flange.hide_render=reveal>.996
        self.front_cap.hide_render=reveal>.38
        self.view(*camera)
        bpy.context.view_layer.update()
        return {'shot':shot,'shut':round(shut,6),'valve_gap':round(.144*(1-shut),6),
                'drain':round(opening,6),'water_level':round(level,6),'flow':round(flow,6),
                'camera':[list(camera[0]),list(camera[1]),camera[2]],
                'anchors':{'frost':self.project((.67,.202,FROST)),
                           'stem':self.project((0,0,mix(.63,-1.56,ease(u)))),
                           'valve':self.project((.04,-.09,-1.583+self.rod.location.z)),
                           'left':self.project((-.24,-.021,DRAIN)),
                           'right':self.project((.24,-.021,DRAIN))}}
