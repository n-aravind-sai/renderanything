"""Passenger-train wheel slip, sanding contact, and matched control take."""

import math
import random

import bpy

from environment_lighting import daylight, rectangular_source
from landing_plow_realism import sky_haze
from world import Mesh, Stage, box, clamp, cylinder, ease, empty, fade, group, material, mix, tube


RAIL_TOP = .214
WHEEL_Y = -.755
RADIUS = .455
AXLE_Z = RAIL_TOP + RADIUS
NOZZLE = (.542, WHEEL_Y-.016, .399)


class RailSandingStage(Stage):
    def __init__(self, plan):
        super().__init__(plan, (.57, .67, .74))
        self.world = group('Wet autumn siding')
        self.machine = group('Commuter locomotive, bogies and pneumatic sander')
        self.control = False
        self.m = self.materials()
        daylight(self, azimuth_degrees=-126, elevation_degrees=34, sun_energy=.58, sky_strength=.86,
                 sun_color=(.91,.96,1), angular_degrees=13.)
        sky_haze(self, overcast=True)
        rectangular_source(self, 'Soft overcast reflection on rail side', (1.6,-8.5,9.4),(0,0,.65),
                           energy=1800,width=11.,height=6.,color=(.83,.91,1.))
        rectangular_source(self, 'Soft gap in clouds over the trees', (-3.0,6.3,7.2),(0,0,1.6),
                           energy=720,width=9.,height=4.8,color=(1,.89,.75))
        self.track()
        self.train()
        self.sand_effect()

    @staticmethod
    def materials():
        settings = {
            'soil': ('443e33',.01,.78,('302d26','595044',6,.22)),
            'ballast': ('575653',.02,.86,('454241','77736b',32,.24)),
            'wood': ('564236',.02,.66,('332a23','68503d',19,.20)),
            'rail': ('6a5346',.54,.42,('4a3c32','7c6460',65,.19)),
            'polish': ('bac2c2',.73,.19,('818f93','c6cdcd',102,.09)),
            'wet': ('4c4638',.23,.21,('34342b','675537',138,.18)),
            'white': ('ecede6',.04,.27,None),
            'paint': ('e1e5e1',.33,.27,('cdd1cf','e2e5df',31,.027)),
            'navy': ('244358',.33,.31,('23394c','31546a',38,.030)),
            'red': ('a84f42',.27,.30,None), 'copper': ('986a44',.57,.39,None),
            'glass': ('28404a',.50,.135,None),
            'frame': ('42474a',.45,.39,('33383a','585d60',57,.13)),
            'wheel': ('5c504b',.58,.39,('413c39','78675f',88,.15)),
            'steel': ('a7b2b7',.71,.25,('929a9e','bfc7c6',96,.10)),
            'rubber': ('242a2d',.03,.61,('1b2223','31383a',112,.13)),
            'bark': ('543d30',0,.79,('3e2e25','70513d',21,.24)),
        }
        return {name:material(name,*values) for name,values in settings.items()}

    def track(self):
        m, owner = self.m,self.world
        rng=random.Random(61529)
        box('Siding embankment ground', (-4,2,-.32),(146,70,.34),m['soil'],owner,bevel=.0)
        for offset in (0,4.8):
            box('Crushed ballast profile', (-4,offset,-.115),(139,3.25,.20),m['ballast'],owner,bevel=.09)
            mesh=Mesh()
            profile=((-0.080,-.002),(.080,-.002),(.080,.021),(.023,.061),(.021,.157),(.044,.179),
                     (.041,.207),(-.041,.207),(-.044,.179),(-.021,.157),(-.023,.061),(-.080,.021))
            for rail in (offset-.755,offset+.755):
                for (a,z),(b,h) in zip(profile,(*profile[1:],profile[0])):
                    mesh.face(((-71,rail+a,z),(63,rail+a,z),(63,rail+b,h),(-71,rail+b,h)),m['rail'])
                mesh.box((-4,rail,.209), (67,.040,.005),m['polish'])
            for i in range(-115,104):
                x=i*.60
                mesh.box((x,offset,-.045),(.12,1.25,.046),m['wood'])
                for y in (offset-.755,offset+.755):
                    mesh.box((x,y,.010),(.094,.132,.015),m['rail'])
                    for d in (-.105,.105):
                        mesh.box((x-.037,y+d,.032),(.024,.018,.016),m['rail'])
            mesh.object('Rail web, polished heads, sleepers and fasteners',owner,merge=True)
        pebbles=Mesh()
        grays=[material(f'Ballast stone variation {i}',color,.02,.78) for i,color in enumerate(
            ('4c4741','6b655e','74716b','606164','78776c','5a534a','837c6c'))]
        for i in range(9950):
            x,y=(rng.uniform(-4.1,8.6),rng.uniform(-1.89,1.75)) if i<5450 else (
                rng.uniform(-30,29),rng.uniform(-2.18,1.9))
            if abs(x/.60-round(x/.60)) < .18 and abs(y)<1.24:
                continue
            size=rng.uniform(.012,.055)
            angle=rng.uniform(0,math.tau)
            directions=[(math.cos(angle+a),.77*math.sin(angle+a)) for a in (0,1.3,2.6,3.9,5.2)]
            base=[(x+size*a,y+size*b,-.035) for a,b in directions]
            top=[(x+.56*size*a,y+.58*size*b,-.019+size*rng.uniform(.32,.75)) for a,b in directions]
            rock=rng.choice(grays)
            pebbles.face(tuple(top),rock)
            for side,a in enumerate(base):
                k=(side+1)%5
                pebbles.face((a,base[k],top[k],top[side]),rock)
        pebbles.object('Angular ballast stones',owner)
        dirty=Mesh()
        for i in range(310):
            x=rng.uniform(-3.7,7.4)
            y=WHEEL_Y+rng.uniform(-.022,.022)
            length=rng.uniform(.024,.18)
            dirty.face(((x-length,y-.010,.2144),(x+length,y-.012,.2144),
                        (x+length*.55,y+.011,.2144),(x-length*.83,y+.014,.2144)),m['wet'])
        dirty.object('Dark pressed leaf film on near running surface',owner)
        foliage=[material(f'Autumn canopy {i}',col,0,.77) for i,col in enumerate(
            ('76562a','99642b','aa7432','70683d','96905a','8b793e','5c6b44','89533a'))]
        litter=Mesh()
        for i in range(1350):
            x,y=rng.uniform(-19,18),rng.uniform(-2.3,3.0)
            if abs(y-WHEEL_Y)<.08 or abs(y+.02)<.11:
                continue
            angle=rng.uniform(0,math.tau)
            dx,dy=math.cos(angle),math.sin(angle)
            z=.011 if abs(x/.60-round(x/.60))<.19 and abs(y)<1.25 else -.008
            length=rng.uniform(.021,.070)
            litter.face(((x-length*dx,y-length*dy,z),(x-length*.43*dy,y+length*.43*dx,z+.008),
                         (x+length*dx,y+length*dy,z+.004),(x+length*.36*dy,y-length*.36*dx,z)),rng.choice(foliage))
        litter.object('Copper and ochre leaves amongst the wet ballast',owner)
        self.trees(rng,foliage)
        marker=Mesh()
        for x in (0, .65, 1.3, 1.95, 2.6, 3.25, 3.9):
            marker.box((x,-1.28,.047),(.032,.100,.018),m['white'])
        marker.object('Grounded fixed track witness marks',owner)

    def trees(self,rng,foliage):
        vegetation=Mesh()
        for i in range(64):
            x,y=rng.uniform(-48,43),rng.uniform(7.6,29)
            height=rng.uniform(4.5,9.3)
            vegetation.rod((x,y,-.13),(x+.16,y-.09,height*.79),.16,self.m['bark'],.040,8)
            for j in range(10):
                angle=rng.uniform(0,math.tau)
                spread=rng.uniform(.26,2.)
                z=height*(.55+.44*j/9)
                center=(x+spread*math.cos(angle),y+spread*math.sin(angle),z)
                vegetation.rod((x,y,z-.72),center,.051,self.m['bark'],.012,6)
                radius=rng.uniform(.65,1.38)
                color=rng.choice(foliage)
                for k in range(2):
                    cx,cy,cz=(v+rng.uniform(-.60,.60) for v in center)
                    crown=[(cx+radius*math.cos(a),cy+radius*math.sin(a),cz+rng.uniform(-.31,.31))
                           for a in (0,.90,1.8,2.7,3.6,4.5,5.4)]
                    for a,b in zip(crown,(*crown[1:],crown[0])):
                        vegetation.face((a,b,(cx,cy,cz+radius*.66)),color)
                        vegetation.face((b,a,(cx,cy,cz-radius*.46)),color)
        vegetation.object('Layered autumn woodland and branch structure',self.world)

    def train(self):
        m, owner=self.m,self.machine
        self.unit=empty('Passenger train translation',owner)
        p=self.unit
        box('Rounded commuter locomotive envelope',(-1.43,0,2.54),(9.88,2.84,2.39),m['paint'],owner,p,bevel=.19)
        box('Dark rain-weathered coach roof',(-1.51,0,3.66),(9.46,2.73,.38),m['navy'],owner,p,bevel=.16)
        box('Cab rake and face',(3.62,0,2.755),(.49,2.72,1.70),m['paint'],owner,p,bevel=.143)
        box('Navy lower pilot',(3.66,0,1.477),(.46,2.71,.76),m['navy'],owner,p,bevel=.087)
        box('Front face top brow',(3.86,0,3.391),(.13,2.55,.18),m['navy'],owner,p,bevel=.05)
        box('Front lower fascia',(3.87,0,1.18),(.20,2.67,.27),m['frame'],owner,p,bevel=.043)
        box('Front coupler pocket',(3.99,0,1.12),(.36,.51,.29),m['rubber'],owner,p,bevel=.041)
        box('Front mechanical coupler',(4.20,0,1.14),(.43,.33,.20),m['steel'],owner,p,bevel=.046)
        for side in (-1,1):
            y=1.431*side
            box('Painted navy belt stripe',(-1.48,y,2.62),(9.45,.035,.69),m['navy'],owner,p,bevel=.02)
            box('Thin vermilion belt accent',(-1.57,y*1.007,2.243),(9.32,.017,.070),m['red'],owner,p,bevel=.005)
            box('Cab side window frame',(2.52,y*1.016,3.065),(1.16,.052,.659),m['frame'],owner,p,bevel=.062)
            box('Cab side window',(2.56,y*1.041,3.08),(1.04,.042,.532),m['glass'],owner,p,bevel=.045)
            box('Cab door seam',(1.623,y*1.009,2.44),(.59,.031,1.45),m['steel'],owner,p,bevel=.028)
            box('Cab door panel',(1.623,y*1.025,2.44),(.53,.018,1.38),m['paint'],owner,p,bevel=.024)
            box('Cab door window',(1.64,y*1.035,2.86),(.37,.018,.48),m['glass'],owner,p,bevel=.021)
            box('Door pull',(1.443,y*1.06,2.37),(.014,.041,.13),m['steel'],owner,p,bevel=.004)
            for x in (1.27,1.99,3.22):
                box('Cab vertical panel joint',(x,y*1.004,2.48),(.014,.012,1.37),m['frame'],owner,p,bevel=.002)
            for x in (1.31,2.18,3.09):
                box('Stainless sill fold',(x,y*1.002,1.47),(.89,.028,.066),m['steel'],owner,p,bevel=.007)
            grill=Mesh()
            for x in (-5.22,-3.95,-2.67,-1.39):
                grill.box((x,y,2.89),(.48,.031,.40),m['frame'])
                for j in range(17):
                    grill.box((x-.425+j*.053,y*1.025,2.89),(.010,.016,.369),m['steel'])
            grill.object('High equipment side louvers',owner,p)
            box('Front face windshield gasket',(3.882,side*.605,3.049),(.065,1.03,.53),m['rubber'],owner,p,bevel=.056)
            box('Raked front dark glass',(3.929,side*.603,3.054),(.051,.92,.455),m['glass'],owner,p,bevel=.044)
            lamp=material(f'Locomotive warm running lamp {side}','fff4d8',.09,.30,emission=.85)
            cylinder('Front warm-white running lamp',(3.888,side*.98,1.72),(3.95,side*.98,1.72),.106,lamp,owner,p,32,.005)
            tube('Stainless windshield wiper',[(3.967,side*.43,2.86),(3.97,side*.72,3.14)],.013,m['rubber'],owner,p)
        for x in (-4.1,-1.85,.18):
            box('Raised roof vent and seams',(x,0,3.91),(1.42,1.28,.155),m['frame'],owner,p,bevel=.045)
        box('Underframe equipment behind bogies',(-1.60,0,1.135),(9.3,1.22,.53),m['frame'],owner,p,bevel=.067)
        self.apron_mat=m['navy'].copy()
        self.apron = box('Sander access skirt',(.714,-1.255,1.194),(1.24,.135,.487),self.apron_mat,owner,p,bevel=.038)
        self.wheels=[]
        for x in (0.,-1.91,-4.37,-6.16):
            for y in (WHEEL_Y,-WHEEL_Y):
                self.wheels.append(self.wheel(x,y,p,paint=(x==0 and y<0)))
            cylinder('Axle joining the two wheels',(x,-.84,AXLE_Z),(x,.84,AXLE_Z),.086,m['steel'],owner,p,32,.008)
        self.bogie_detail(p)
        for i in (0,1):
            self.coach(-13.55-i*14.1,p)
        self.build_sander()

    def wheel(self,x,y,owner,paint=False):
        m, collection=self.m,self.machine
        w=empty('Paint-marked powered wheel' if paint else 'Rotating rail wheel',collection,owner)
        w.location=(x,y,AXLE_Z)
        side= -1 if y<0 else 1
        cylinder('Forged wheel web',(0,-.070,0),(0,.070,0),.418,m['wheel'],collection,w,72,.010)
        cylinder('Machined rolling tread',(0,-.076,0),(0,.076,0),RADIUS,m['polish'],collection,w,80,.006)
        cylinder('Dark dished wheel face',(0,side*.077,0),(0,side*.090,0),.406,m['wheel'],collection,w,72,.007)
        cylinder('Inner guiding flange',(0,-side*.052,0),(0,-side*.085,0),.472,m['rail'],collection,w,80,.006)
        cylinder('Wheel hub',(0,side*.090,0),(0,side*.139,0),.149,m['frame'],collection,w,56,.014)
        bolts=Mesh()
        for i in range(8):
            a=i*math.tau/8
            bolts.rod((.119*math.cos(a),side*.139,.119*math.sin(a)),
                      (.119*math.cos(a),side*.154,.119*math.sin(a)),.021,m['steel'],sides=6)
        if paint:
            bolts.box((.313,side*.092,0),(.085,.006,.024),m['white'])
        bolts.object('Rotating hub bolt heads and paint witness mark',collection,w)
        return w

    def bogie_detail(self,p):
        m, owner=self.m,self.machine
        for center in (-.94,-5.26):
            box('Bogie transom',(center,0,1.103),(2.14,1.86,.247),m['frame'],owner,p,bevel=.065)
            for x in (center-.57,center+.57):
                for y in (-.81,.81):
                    cylinder('Spring seat',(x,y,.910),(x,y,1.218),.124,m['frame'],owner,p,32,.01)
                    pts=[(x+.132*math.cos(a),y+.132*math.sin(a),.90+.285*i/72)
                         for i in range(73) for a in (i*math.tau/15,)]
                    tube('Visible bogie suspension spring',pts,.020,m['steel'],owner,p)
            for y in (-.955,.955):
                box('Bogie frame rail',(center,y,1.001),(2.02,.119,.15),m['frame'],owner,p,bevel=.03)

    def coach(self,x,p):
        m, owner=self.m,self.machine
        box('Stainless passenger coach shell',(x,0,2.444),(13.84,2.84,2.56),m['paint'],owner,p,bevel=.189)
        box('Coach roof fitted to body',(x,0,3.72),(13.37,2.64,.32),m['navy'],owner,p,bevel=.125)
        bands=Mesh()
        for side in (-1,1):
            y=side*1.431
            bands.box((x,y,2.31),(6.80,.021,.052),m['red'])
            bands.box((x,y,2.743),(6.80,.031,.345),m['navy'])
            for i in range(9):
                at=x+(i-4)*1.34
                bands.box((at,y*1.028,2.79),(.464,.018,.266),m['glass'])
                bands.box((at-.48,y*1.025,2.79),(.021,.027,.275),m['steel'])
        bands.object('Coach window ribbon and frames',owner,p)
        for at in (x-4.42,x+4.42):
            box('Coach bogie frame',(at,0,1.108),(2.14,1.96,.226),m['frame'],owner,p,bevel=.043)
            for wheel_x in (at-.72,at+.72):
                self.wheels.extend(self.wheel(wheel_x,y,p) for y in (WHEEL_Y,-WHEEL_Y))

    def build_sander(self):
        m,owner,p=self.m,self.machine,self.unit
        box('Rounded steel sand hopper',(.80,-.70,1.32),(.57,.34,.42),m['copper'],owner,p,bevel=.035)
        box('Sand hopper access lid',(.80,-.70,1.54),(.615,.374,.047),m['steel'],owner,p,bevel=.015)
        box('Pneumatic sand-meter valve',(.70,-.70,1.077),(.18,.17,.143),m['steel'],owner,p,bevel=.02)
        tube('Compressed air branch to metering valve',[(1.32,-.69,1.16),(1.12,-.75,1.09),(.74,-.78,1.07)],.023,m['rubber'],owner,p)
        tube('Flexible delivery hose',[(.65,-.72,1.04),(.67,-.75,.88),(.68,-.77,.68),(.65,-.77,.486)],.027,m['rubber'],owner,p)
        cylinder('Sander nozzle aimed ahead of wheel',(.65,-.771,.486),NOZZLE,.039,m['steel'],owner,p,32,.004)

    def sand_effect(self):
        self.grains=[]
        self.sand_on_rail=[]
        rng=random.Random(3672)
        template=Mesh()
        gold=material('Warm granular sand against wet steel','e4be83',0,.66,emission=.29)
        template.rod((0,0,-.009),(0,0,.009),.010,gold,.006,sides=5)
        grain=template.object('Airborne sand grain 00',self.machine,self.unit)
        for i in range(112):
            copy=grain if i==0 else grain.copy()
            if i:
                copy.name=f'Airborne sand grain {i:03}'
                self.machine.objects.link(copy)
            size=rng.uniform(.55,1.4)
            copy.scale=(size,size,size)
            copy.rotation_euler=(rng.random()*3,rng.random()*3,rng.random()*3)
            self.grains.append((copy,rng.random(),rng.uniform(-.040,.040),rng.uniform(-.023,.023)))
        for i in range(78):
            copy=grain.copy()
            copy.name=f'Sand settled on rail {i:03}'
            self.machine.objects.link(copy)
            self.sand_on_rail.append((copy,rng.random(),rng.uniform(-.027,.027)))

    @staticmethod
    def kinetics(seconds, transition, interval):
        """Integrate vehicle translation and the slipping wheel angle, with a matched start."""
        t=max(0.,seconds-transition)
        a=clamp(t/interval)
        factor=ease(a)
        area=interval*(a**3-.5*a**4)+max(0.,t-interval)
        advance=.093*seconds+.78*area
        speed=.093+.78*factor
        slip=7.1*(1-factor)
        spin=advance/RADIUS+7.1*(seconds-area)
        return advance,spin,speed,slip,factor

    def spray(self, seconds, advance, onset, transition, enabled, cutoff):
        u=clamp((seconds-onset)*2.3)
        for obj,phase,y,z in self.grains:
            q=(seconds*3.8+phase)%1
            obj.hide_render=not enabled or seconds<onset or seconds>cutoff or phase>u
            obj.location=(mix(NOZZLE[0],.085,q), mix(NOZZLE[1],WHEEL_Y,q)+y*q,
                          mix(NOZZLE[2], RAIL_TOP+.006, q)+z*math.sin(q*math.pi))
        first=self.kinetics(onset,transition,1.13)[0]
        for obj,phase,y in self.sand_on_rail:
            rel=first+.13+1.9*phase-advance
            obj.location=(rel,WHEEL_Y+y,RAIL_TOP+.006)
            obj.hide_render=not enabled or seconds<onset+.13 or rel>.16 or rel<-.75

    def apply(self, frame):
        shot,u=self.shot(frame)
        b=self.plan['beats']
        e=self.plan['events']
        if shot==3:
            elapsed=2.85*clamp(u/.80)
            onset=.43
            transition=.66 if not self.control else 100.
            clear_at=2.69
        else:
            elapsed=frame/30*.55
            onset=e['spray']/30*.55
            transition=(e['grains']-7)/30*.55
            clear_at=(b[2]['stop']-8)/30*.55
        position,spin,speed,slip,grip=self.kinetics(elapsed,transition,1.13)
        self.unit.location.x=position
        for w in self.wheels:
            w.rotation_euler.y=spin
        self.spray(elapsed,position,onset,transition,not self.control,clear_at)
        reveal=ease((frame-e['hopper']+16)/12)
        fade(self.apron_mat,1-reveal)
        self.apron.hide_render=reveal>.998

        opening=((6.18,-8.35,3.28),(2.02,-.13,1.60),28.)
        if getattr(self,'alternate',False):
            opening=((4.72,-5.22,1.88),(1.08,-.18,1.42),27.)
        lower=((2.22,-3.12,1.48),(.84,-.45,.87),33.)
        proof=((1.61,-4.72,1.33),(1.21,-.59,.81),27.)
        compare=((.85,-6.90,1.57),(.78,-.31,.83),29.)
        if shot==0:
            camera=opening
        elif shot==1:
            v=ease(u/.53)
            bounded=tuple(mix(a,c,v) for a,c in zip(opening,lower,strict=True))
            camera=tuple(mix(a,c,ease((u-.53)/.35)) for a,c in zip(bounded,proof,strict=True))
        elif shot==2:
            camera=proof
        else:
            camera=compare
        closeup=getattr(self,'closeup',False)
        if closeup:
            detail=((.22,-3.12,1.02),(.105,-.76,.64),36.)
            blend=ease((frame-b[1]['frame']-15)/46)
            camera=tuple(mix(near,wide,blend) for near,wide in zip(detail,camera,strict=True))
        self.view(*camera)
        bpy.context.view_layer.update()
        return {'shot':shot,'closeup':closeup,'advance':round(position,6),'spin':round(spin,6),
                'speed':round(speed,5),'slip':round(slip,5),
                'grip':round(grip,5),'spray':onset<=elapsed<=clear_at and not self.control,
                'elapsed':round(elapsed,5),'control':self.control,'camera':[list(camera[0]),list(camera[1]),camera[2]],
                'anchors':{'nozzle':self.project((position+NOZZLE[0],*NOZZLE[1:])),
                           'wheel':self.project((position,WHEEL_Y-.105,AXLE_Z)),
                           'contact':self.project((position,WHEEL_Y,RAIL_TOP)),
                           'track_mark':self.project((0,-1.28,.065))}}
