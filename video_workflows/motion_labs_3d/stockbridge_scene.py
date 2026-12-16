"""Stockbridge damper close-up and matched cable response in Blender."""

import math
import random

import bpy

from environment_lighting import daylight, rectangular_source
from landing_plow_realism import sky_haze
from world import Mesh, Stage, box, clamp, cylinder, ease, empty, group, material, mix, tube


HEIGHT=15.4
SUPPORT=1.40
ARM=.245


def update_curve(obj, points):
    for vertex,position in zip(obj.data.splines[0].points,points,strict=True):
        vertex.co=(*position,1.)


def impulse_response():
    """Integrate a single cable mode and a lossy, tuned inertial attachment."""
    step=1/480
    frequency=8.8
    mass=.24
    spring=mass*(frequency*.97)**2
    friction=.51

    def rate(state):
        x,v,y,w=state
        reaction=spring*(y-x)+friction*(w-v)
        return v,-frequency**2*x-.31*v+reaction,w,-reaction/mass

    def add(a,b,scale):
        return tuple(x+scale*y for x,y in zip(a,b,strict=True))

    state=(0.,.93,0.,0.)
    samples=[]
    for i in range(2641):
        if i%4==0:
            samples.append((state[0],state[2]))
        a=rate(state)
        b=rate(add(state,a,step/2))
        c=rate(add(state,b,step/2))
        d=rate(add(state,c,step))
        state=add(state,tuple((w+2*x+2*y+z)/6 for w,x,y,z in zip(a,b,c,d,strict=True)),step)
    return samples


class StockbridgeStage(Stage):
    def __init__(self, plan):
        super().__init__(plan,(.40,.59,.76))
        self.field=group('Iowa-inspired transmission corridor')
        self.bench=group('Matched cable demonstration')
        self.m={
            'steel':material('Galvanized support steel','a8b8be',.71,.31,('85969e','b7c3c7',68,.11)),
            'line':material('Stranded aluminum conductor','91a4ad',.68,.30,('748891','afbbc1',92,.12)),
            'strand':material('High tensile winding wire','b8c3c4',.74,.25,('98aaae','c7cfce',142,.07)),
            'shade':material('Dark inner steel wires','647479',.66,.31),
            'iron':material('Cast damper weights','626a6c',.66,.28,('4f5b60','7a8586',87,.12)),
            'ceramic':material('Weathered glass disc insulators','66898a',.17,.22),
            'field':material('Wet late-autumn grass','6c7046',0,.78,('535e36','88865a',5,.34)),
            'scrub':material('Far deciduous tree cover','586354',0,.86,('4e5d4c','67705d',14,.19)),
            'asphalt':material('Gravel access strip','7c776b',.03,.73,('615f56','919083',19,.19)),
            'panel':material('Deep-blue lab wall','30414a',.02,.67,('2b3d48','41525a',18,.10)),
            'fixture':material('Bench powder coated frame','435661',.27,.33),
            'tint':material('Ivory scale marks','e3e7df',.05,.40),
            'amber':material('Ochre witness paint','eab958',.12,.36),
            'rubber':material('Impulse hammer rubber','353130',.01,.55),
        }
        self.field_light=daylight(self,azimuth_degrees=-132,elevation_degrees=38,sun_energy=1.25,
                                  sky_strength=.87,sun_color=(1,.91,.78),angular_degrees=4.5)
        sky_haze(self,overcast=True)
        self.field_soft=rectangular_source(self,'Bright cloud edge along the conductor',(-.50,-1.8,HEIGHT+2.2),
                                           (-.15,0,HEIGHT),energy=87,width=2.7,height=1.4,color=(.87,.94,1))
        self.rig_lights=[
            rectangular_source(self,'Lab window softbox',(-.3,-2.7,HEIGHT+2.8),(0,0,HEIGHT),energy=290,
                               width=2.8,height=1.6,color=(.78,.89,1)),
            rectangular_source(self,'Warm bench edge practical',(1.3,1.1,HEIGHT+1.9),(0,0,HEIGHT),energy=150,
                               width=1.4,height=.62,color=(1,.88,.73)),
        ]
        self.bench_response=impulse_response()
        self.landscape()
        self.field_line=self.cable(self.field,'Live span',-16,8,HEIGHT,0,97)
        self.damper=self.attachment(self.field,'Field',-.12,HEIGHT)
        self.bare=self.fixture(HEIGHT+.66,'Bare span')
        self.damped=self.fixture(HEIGHT-.66,'Damped span')
        self.bench_damper=self.attachment(self.bench,'Test',-.12,HEIGHT-.66)
        box('Lab backdrop',(0,.76,HEIGHT),(7,.19,7),self.m['panel'],self.bench,bevel=.02)

    def landscape(self):
        m=self.m; owner=self.field
        box('Rolling Iowa farm ground',(0,7,-.8),(290,230,1.35),m['field'],owner,bevel=.1)
        box('Gravel utility access road',(0,4,.015),(105,3.0,.11),m['asphalt'],owner,bevel=.01)
        rng=random.Random(5248)
        scrub=Mesh()
        for i in range(110):
            x=rng.uniform(-88,90)
            y=rng.uniform(7.6,77.)
            z=rng.uniform(2.0,6.0)
            r=rng.uniform(.55,1.95)
            scrub.rod((x,y,.1),(x+.11,y,z),.16,m['asphalt'],.07,6)
            for j in range(3):
                xa,ya=x+rng.uniform(-.52,.52),y+rng.uniform(-.62,.62)
                zz=z+rng.uniform(-.33,1.05)
                rim=[(xa+r*math.cos(a),ya+r*math.sin(a),zz+rng.uniform(-.24,.24))
                     for a in (0,1.05,2.1,3.15,4.2,5.25)]
                for a,b in zip(rim,(*rim[1:],rim[0])):
                    scrub.face((a,b,(xa,ya,zz+r*.81)),m['scrub'])
                    scrub.face((b,a,(xa,ya,zz-r*.63)),m['scrub'])
        scrub.object('Tree line, low branches and clustered crowns',owner)
        self.pylon(SUPPORT,2.7,owner)
        self.pylon(-58.,2.7,owner)

    def pylon(self,x,y,owner):
        m=self.m
        truss=Mesh()
        levels=(0.,3.8,7.4,10.9,14.55,17.2,19.4)
        widths=(1.17,.98,.78,.57,.40,.29,.04)
        for i in range(len(levels)-1):
            z,h=levels[i:i+2]
            w,b=widths[i:i+2]
            corners=((-1,-1),(1,-1),(1,1),(-1,1))
            for j,(sx,sy) in enumerate(corners):
                nx,ny=corners[(j+1)%4]
                a=(x+sx*w,y+sy*w,z)
                c=(x+sx*b,y+sy*b,h)
                d=(x+nx*w,y+ny*w,z)
                e=(x+nx*b,y+ny*b,h)
                truss.rod(a,c,.066 if i<5 else .038,m['steel'],sides=5)
                truss.rod(a,d,.037,m['steel'],sides=5)
                truss.rod(a,e,.035,m['steel'],sides=5)
                truss.rod(d,c,.033,m['steel'],sides=5)
        for z,wide in ((16.65,2.72),(18.02,1.98)):
            for sign in (-1,1):
                terminal=(x,y+sign*wide,z)
                for sx in (-.29,.29):
                    truss.rod((x+sx,y,z-.73),terminal,.045,m['steel'],sides=6)
                    truss.rod((x+sx,y,z+.45),terminal,.049,m['steel'],sides=6)
                truss.rod((x,y,z+.11),terminal,.041,m['steel'],sides=6)
        truss.object('Hot-dip galvanized cross-braced transmission pylon',owner)
        self.insulator(x,0 if x==SUPPORT else -.02,owner)
        for lane,z in ((2.7,16.82),(4.68,16.82),(5.42,15.4)):
            if x==SUPPORT:
                tube('Other phase conductor',[(s,lane,z-(.48*max(0,1-((s-x+28)/30)**2)))
                      for s in range(-63,16,3)],.014,m['line'],owner)

    def insulator(self,x,y,owner):
        m=self.m
        cylinder('Suspension link',(x,y,HEIGHT+.07),(x,y,16.65),.022,m['steel'],owner,sides=22)
        for i in range(9):
            z=HEIGHT+.24+i*.125
            cylinder('Individual insulator skirt',(x,y,z),(x,y,z+.052),.112,m['ceramic'],owner,sides=36,bevel=.014)
        box('Conductor suspension clamp',(x,y,HEIGHT),(.29,.116,.105),m['steel'],owner,bevel=.019)
        for p in (-.078,.078):
            cylinder('Suspension clamp bolt',(x+p,y-.072,HEIGHT),(x+p,y-.063,HEIGHT),
                     .022,m['steel'],owner,sides=6,bevel=.002)

    def cable(self,owner,name,lo,hi,z,y,count):
        x=[mix(lo,hi,i/(count-1)) for i in range(count)]
        obj=tube(name,[(v,y,z) for v in x],.017,self.m['line'],owner)
        return obj,x,y,z

    def attachment(self,owner,name,x,z):
        m=self.m
        root=empty(f'{name} center mount',owner)
        root.location=(x,0,z)
        box('Split aluminum conductor clamp',(0,0,0),(.101,.071,.063),m['steel'],owner,root,bevel=.012)
        box('Vertical cast support',(0,0,-.050),(.067,.061,.093),m['steel'],owner,root,bevel=.01)
        for p in (-.026,.026):
            cylinder('Clamp bolt heads',(p,-.044,.003),(p,-.033,.003),.014,m['shade'],owner,root,sides=6,bevel=.002)
        wires=[]
        n=35
        for side in (-1,1):
            group_wires=[]
            for strand in range(7):
                mat=m['shade'] if strand in (1,4) else m['strand']
                c=tube('Individually wound steel wire',[(i*.008,0,0) for i in range(n)],.0034,mat,owner)
                group_wires.append(c)
            weight=empty(f'{name} lagging weight',owner)
            length=.143 if side<0 else .174
            radius=.054 if side<0 else .068
            cylinder('Galvanized cast iron weight',(0,0,0),(side*length,0,0),radius,m['iron'],owner,weight,sides=64,bevel=.016)
            cylinder('End cap ring',(side*(length-.014),0,0),(side*length,0,0),radius*.77,m['shade'],owner,weight,sides=48,bevel=.002)
            wires.append((side,group_wires,weight,n))
        return root,wires,x,z

    def move_attachment(self,assembly,center,left,right):
        root,wires,x,z=assembly
        root.location.z=z+center
        for (side,curves,weight,n),offset in zip(wires,(left,right),strict=True):
            relative=offset-center
            weight.location=(x+side*ARM,0,z-.083+offset)
            weight.rotation_euler.y=-side*.43*math.atan2(relative,ARM)
            for i,curve in enumerate(curves):
                points=[]
                for j in range(n):
                    u=j/(n-1)
                    phi=6*math.tau*u+i*math.tau/6+(relative*11*u if i else 0)
                    r=0 if i==0 else .0064
                    points.append((x+side*mix(.02,ARM,u),r*math.cos(phi),
                                   z-.083+center+relative*ease(u)+r*math.sin(phi)))
                update_curve(curve,points)

    def fixture(self,z,name):
        m=self.m; owner=self.bench
        cable=self.cable(owner,name,-1.27,1.27,z,0,53)
        for side in (-1,1):
            x=side*1.21
            box('Fixed test clamp',(x,0,z),(.123,.18,.131),m['steel'],owner,bevel=.012)
            box('Bench steel support',(x,.17,z-.16),(.14,.25,.40),m['fixture'],owner,bevel=.019)
        marker=Mesh()
        marker.box((.43,.21,z),(.042,.018,.151),m['panel'])
        for j in range(-3,4):
            marker.box((.43,.19,z+j*.037),(.022 if j else .038,.004,.003),m['amber'] if j==0 else m['tint'])
        marker.object('Fixed displacement witness scale',owner)
        stem=empty('Matched impulse mechanism',owner)
        cylinder('Rubber impulse tip',(0,0,-.043),(0,0,0),.038,m['rubber'],owner,stem,sides=28,bevel=.006)
        cylinder('Impulse shaft',(0,0,-.242),(0,0,-.041),.013,m['steel'],owner,stem,sides=22)
        box('Impulse actuator body',(0,0,z-.25),(.15,.13,.15),m['fixture'],owner,bevel=.012)
        return cable,stem,z

    def apply(self, frame):
        shot,u=self.shot(frame)
        events=self.plan['events']
        compare=shot==3
        self.field.hide_render=compare
        self.bench.hide_render=not compare
        self.field_light.hide_render=compare
        self.field_soft.hide_render=compare
        for fixture in self.rig_lights:
            fixture.hide_render=not compare
        field_open=((.44,-2.10,HEIGHT+.42),(.10,-.025,HEIGHT-.16),31.)
        if getattr(self,'alternate',False):
            field_open=((-.83,-1.75,HEIGHT+.55),(.05,0,HEIGHT-.18),34.)
        support=((.97,-1.36,HEIGHT+.36),(1.22,0,HEIGHT+.055),41.)
        close=((-.12,-1.62,HEIGHT+.055),(-.095,0,HEIGHT-.13),30.)
        if not compare:
            slowed=frame/30 if shot<2 else self.plan['beats'][2]['frame']/30+(frame-self.plan['beats'][2]['frame'])/62
            tick=math.tau*2.26*slowed

            def displacement(x):
                return math.sin(tick-(x-SUPPORT)*1.1)*.033*min(1,abs(x-SUPPORT)/.74)

            line,x,y,z=self.field_line
            update_curve(line,[(p,y,z-.44*max(0,1-(p-SUPPORT+7)**2/49)+displacement(p)) for p in x])
            center=displacement(-.12)-.44*max(0,1-(-.12-SUPPORT+7)**2/49)
            left=center+.066*math.sin(tick-1.28)*.65
            right=center+.088*math.sin(tick-1.56)*.65
            self.move_attachment(self.damper,center,left,right)
            if shot==0:
                camera=field_open
            elif shot==1:
                a=ease(u/.56)
                camera=tuple(mix(near,far,a) for near,far in zip(field_open,support,strict=True))
            else:
                a=.33*ease((frame-events['bend']+13)/max(20,events['rub']-events['bend']+28))
                tight=((.055,-.93,HEIGHT-.08),(.014,0,HEIGHT-.147),50.)
                camera=tuple(mix(near,far,a) for near,far in zip(close,tight,strict=True))
            raw=damped=0.
        else:
            tap=events['tap']+5
            elapsed=max(0.,(frame-tap)/30)
            samples=min(len(self.bench_response)-1,round(elapsed*120))
            raw=.93/8.8*math.sin(8.8*elapsed)*math.exp(-.155*elapsed)
            damped,mass=self.bench_response[samples]
            for (cable,hammer,z),signal in zip((self.bare,self.damped),(raw,damped),strict=True):
                line,x,y,_=cable
                update_curve(line,[(p,y,z+signal*math.cos(math.pi*p/2.54)) for p in x])
                hammer.location=(0,0,z-.095+.095*max(0,1-abs(frame-tap)/6))
            self.move_attachment(self.bench_damper,damped,mass,mass)
            camera=((.08,-3.88,HEIGHT+.045),(0,.03,HEIGHT),26.)
            left=right=center=0.
        self.view(*camera)
        bpy.context.view_layer.update()
        return {'shot':shot,'flex':round(max(abs(left-center),abs(right-center)),6),
                'bare':round(raw,6),'damped':round(damped,6),'camera':[list(camera[0]),list(camera[1]),camera[2]],
                'anchors':{'clamp':self.project((SUPPORT,0,HEIGHT)),
                           'strand':self.project((.025,0,HEIGHT-.107+center)),
                           'mass':self.project((.29,0,HEIGHT-.083+right)),
                           'upper':self.project((0,0,HEIGHT+.66)),
                           'lower':self.project((0,0,HEIGHT-.66))}}
