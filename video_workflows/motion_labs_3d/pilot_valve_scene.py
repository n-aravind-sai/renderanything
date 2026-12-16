"""A standing-pilot water heater with an aligned view through its safety valve."""
import math

import bpy
from mathutils import Vector

from checkout_scanner_scene import lettering
from continuous_mechanism_scene import line, sector
from mechanism_batch import phase
from nov29_scene_helpers import Set, orthographic, power, show
from world import Mesh, box, cylinder, empty, material, mix, ring, surface, tube


VALVE=(.182,-.515,.603)


class PilotValve(Set):
    def __init__(self,plan):
        super().__init__(plan,(.37,.44,.55))
        m,o=self.m,self.set
        self.light('Amber utility ceiling light',(1.8,-2.0,2.6),(0,0,.85),660,2.5,(1,.79,.59))
        self.light('Cool window fill',(-2.7,-.8,1.95),(0,-.15,.65),420,2.3,(.71,.87,1))
        self.light('Soft bounce above valve',(.7,-1.3,.94),VALVE,85,.59,(.92,.97,1))
        wall=material('Utility-room painted brick','a6a09a',0,.78,('85806f','c8b6a2',8,.11))
        floor=material('Utility-room cement','68787e',.04,.71,('56666a','829499',14,.10))
        copper=material('Warm copper','be7347',.73,.29)
        brass=material('Gas-control cast brass','a77c44',.57,.34)
        enamel=material('Heater satin white enamel','d8e5e9',.21,.32)
        box('Concrete utility floor',(0,0,-.057),(12,12,.116),floor,o,bevel=.01)
        box('Painted masonry wall',(0,1.02,1.48),(9,.22,3.13),wall,o,bevel=.02)
        seams=Mesh()
        for j in range(20):
            z=.13+.136*j
            seams.box((0,.90,z),(4.41,.009,.005),m['pale'])
            for i in range(-13,14):
                x=.32*(i+.5*(j%2))
                seams.box((x,.901,z+.065),(.005,.010,.066),m['pale'])
        seams.object('Utility room mortar lines',o)
        box('Utility shelf',(-1.40,.45,1.10),(.96,.69,.070),m['brown'],o,bevel=.025)
        box('Folded utility linens',(-1.4,.37,1.26),(.72,.43,.25),m['blue'],o,bevel=.041)
        box('Wood utility cabinet',(1.32,.48,.60),(.65,.65,1.20),m['brown'],o,bevel=.050)
        for z in (.25,.71):
            box('Utility cabinet face',(1.32,.144,z),(.61,.063,.42),m['cream'],o,bevel=.019)
            box('Utility cabinet handle',(1.32,.096,z+.13),(.19,.039,.032),m['steel'],o,bevel=.009)
        root=empty('Tank centre axis',o)
        cylinder('Black drain pan',(0,0,.010),(0,0,.060),.539,m['dark'],o,root,bevel=.013,sides=68)
        cylinder('Residential hot-water tank',(0,0,.37),(0,0,1.66),.451,enamel,o,root,bevel=.061,sides=70)
        cylinder('Upper tank cap',(0,0,1.602),(0,0,1.698),.451,enamel,o,root,bevel=.035,sides=70)
        angles=(math.pi*1.36,math.pi*1.64)
        sector('Lower heater shell around the sight opening',.429,.449,.074,.372,
               angles[1],angles[0]+math.tau,enamel,o,root)
        sector('Top edge of service panel',.429,.451,.324,.373,
               *angles,enamel,o,root)
        sector('Lower edge of service panel',.428,.451,.072,.174,
               *angles,enamel,o,root)
        box('Sight window metal bezel',(0,-.438,.248),(.237,.035,.154),m['dark'],o,bevel=.020)
        box('Recess visible behind round window',(0,-.421,.246),(.208,.009,.124),m['black'],o,bevel=.017)
        self.sight_cover=box('Recess panel opening in cutaway',(0,-.427,.246),(.206,.007,.118),m['black'],o,bevel=.013)
        # The flame sits just behind the rim of the service sight glass.
        cylinder('Sight aperture housing',(0,-.475,.245),(0,-.453,.245),.055,m['steel'],o,sides=44,bevel=.006)
        cylinder('Black aperture',(0,-.477,.245),(0,-.473,.245),.045,m['black'],o,sides=40,bevel=.003)
        cylinder('Draft hood', (0,0,1.676),(0,0,1.745),.176,m['steel'],o,bevel=.016)
        tube('Exhaust flue',[(0,0,1.733),(0,0,2.05),(0,.52,2.39),(0,.89,2.39)],
             .087,m['steel'],o)
        for x in (-.233,.233):
            tube('Copper water connection',[(x,0,1.66),(x,0,1.92),(x,.41,1.99),(x,.88,1.99)],
                 .028,copper,o)
            cylinder('Valve ring on top pipe',(x,0,1.70),(x,0,1.74),.044,m['steel'],o,sides=24,bevel=.004)
        box('Heater front identification plate',(0,-.452,1.24),(.227,.007,.132),m['dark'],o,bevel=.010)
        lettering('Tank label','WATER HEATER',(0,-.459,1.247),.028,m['ivory'],o)
        self.flame_outer=material('Pilot flame blue outer envelope','135fc6',emission=1.26)
        self.flame_core=material('Pilot flame bright core','47a6f7',emission=.90)
        self.probe_hot=material('Thermocouple hot tip','cbb08d',.71,.33,emission=0)
        self.heat_base=empty('Small pilot flame beside probe',o)
        self.heat_base.location=(-.005,-.487,.218)
        self.flame_shape('Blue shaped outer flame',.023,.072,self.flame_outer)
        self.flame_shape('White blue inner flame',.010,.048,self.flame_core)
        cylinder('Pilot burner tip',(0,-.489,.207),(0,-.489,.220),.014,brass,o,sides=24,bevel=.003)
        tube('Thermocouple probe body',[(.056,-.480,.219),(.030,-.491,.243),(.013,-.492,.266)],
             .007,m['steel'],o)
        cylinder('Sensing tip',(.022,-.492,.253),(.008,-.492,.270),.0067,self.probe_hot,o,sides=20,bevel=.001)
        self.trace=material('Current illustration along thermocouple lead','ffb24e',.30,.34,emission=1.4)
        tube('Continuous copper lead to the safety valve',[(.057,-.480,.223),(.127,-.499,.192),(.267,-.508,.247),
             (.292,-.496,.358),(.287,-.503,.476),(.082,-.510,.548)],.009,copper,o)
        self.trace_objects=[]
        for i,(a,b) in enumerate(zip(((.061,-.488,.224),(.130,-.508,.196),(.270,-.517,.247),(.30,-.505,.360),(.293,-.511,.477)),
                                     ((.130,-.508,.196),(.270,-.517,.247),(.30,-.505,.360),(.293,-.511,.477),(.088,-.519,.551)))):
            self.trace_objects.append(tube('Current highlight on same lead',[a,b],.0038,self.trace,o))
        valve=empty('Safety valve centre',o)
        valve.location=VALVE
        self.valve=valve
        self.case=[]
        casing=box('Cast valve solid front housing',(0,-.05,0),(.59,.096,.326),m['dark'],o,valve,.042)
        self.case.append(casing)
        box('Cast rear half of gas safety housing',(0,.043,0),(.59,.128,.333),m['dark'],o,valve,.040)
        self.case.append(box('Valve control plate',(0,-.104,-.003),(.287,.027,.192),m['blue'],o,valve,.024))
        self.case.append(cylinder('Valve exterior dial',(.088,-.153,.017),(.088,-.108,.017),.060,m['rubber'],o,valve,bevel=.008))
        existing=set(o.objects)
        top=box('Brass cut edge above chamber',(0,-.049,.140),(.54,.14,.036),brass,o,valve,.008)
        bottom=box('Brass cut edge below chamber',(0,-.049,-.127),(.54,.14,.034),brass,o,valve,.008)
        self.cutparts=[top,bottom]
        cylinder('Spring rear stop',(-.269,-.060,.033),(-.231,-.060,.033),.063,brass,o,valve,sides=32,bevel=.009)
        # The magnet holds the steel armature against spring force while the probe is hot.
        cylinder('Magnet assembly iron core',(-.199,-.060,.034),(-.138,-.060,.034),.067,m['steel'],o,valve,
                 sides=32,bevel=.010)
        wind=Mesh()
        for i in range(8):
            x=-.222+.010*i
            bits=[(x,-.060+.071*math.cos(j*math.tau/28),.034+.071*math.sin(j*math.tau/28))
                  for j in range(29)]
            for a,b in zip(bits,bits[1:]):
                wind.rod(a,b,.0045,copper,sides=6)
        wind.object('Copper winding around electromagnet',o,valve)
        self.spring=tube('Spring coils at the valve',[(0,0,0)]*109,.006,m['chrome'],o,valve)
        cylinder('Fixed seat of spring',(-.248,-.075,-.060),(-.231,-.075,-.060),.046,brass,o,valve,bevel=.003)
        self.armature=empty('Sliding armature and valve disc',o,valve)
        cylinder('Magnetic steel armature',(-.014,-.06,.034),(.013,-.06,.034),.054,m['steel'],o,self.armature,
                 sides=32,bevel=.003)
        cylinder('Valve stem',(.010,-.06,.034),(.168,-.06,.034),.018,m['chrome'],o,self.armature,sides=28,bevel=.003)
        box('Armature link to moving spring seat',(-.010,-.075,-.018),(.030,.051,.102),m['steel'],o,self.armature,.005)
        cylinder('Moving spring seat',(-.020,-.075,-.060),(-.005,-.075,-.060),.039,m['steel'],o,self.armature,bevel=.003)
        cylinder('Safety valve sealing disc',(.159,-.06,.034),(.185,-.06,.034),.067,m['red'],o,self.armature,
                 sides=36,bevel=.007)
        seat=empty('Machined valve seat',o,valve); seat.location=(.142,-.06,.034)
        seat.rotation_euler.y=math.pi/2
        ring('Valve seat ring',.042,.088,0,.031,brass,o,seat,segments=56)
        self.internals=[obj for obj in o.objects if obj not in existing and obj not in self.cutparts and obj.type!='EMPTY']
        tube('Incoming fuel line',[(.266,-.51,.486),(.535,-.51,.486),(.746,-.51,.577),(.746,.90,.577)],.030,
             brass,o)
        tube('Outlet to pilot manifold',[(.219,-.522,.519),(.216,-.496,.373),(.14,-.484,.241),(0,-.481,.215)],.012,
             brass,o)
        self.flow_mat=material('Illustrative gas-flow markers','71d8ef',.05,.30,emission=1.1)
        self.gas=[]
        for j in range(8):
            self.gas.append(box('Gas flow marker',(0,0,0),(.018,.013,.013),self.flow_mat,o,valve,.005))

    def flame_shape(self,name,radius,height,mat):
        coords=[]
        for j,f in enumerate((.0,.20,.43,.66,.86,1.0)):
            w=radius*(.33,.94,1,.71,.39,.025)[j]
            coords.extend((w*math.cos(i*math.tau/24)+.011*f**2,w*math.sin(i*math.tau/24),f*height)
                          for i in range(24))
        obj=surface(name,coords,[(j*24+i,j*24+(i+1)%24,(j+1)*24+(i+1)%24,(j+1)*24+i)
                                 for j in range(5) for i in range(24)],mat,self.set,self.heat_base)
        for polygon in obj.data.polygons:
            polygon.use_smooth=True

    def apply(self,frame):
        shot,u=self.shot(frame)
        e=self.events
        if shot==0:
            flame=1-phase(frame,e['pilot']+15,e['pilot']+36)
            cool=0
            zoom=phase(u,.085,.50)
            focus=mix((0,-.1,.93),(0,-.487,.25),zoom)
            orthographic(self,Vector(focus)+Vector((1.30,-3.9,1.04)),focus,mix(2.73,.59,zoom))
        elif shot==1:
            flame,cool=1,0
            zoom=phase(u,.25,.89)
            focus=mix((0,-.487,.25),VALVE,zoom)
            orthographic(self,Vector(focus)+Vector((1.09,-3.95,1.05)),focus,mix(.59,1.20,zoom))
        else:
            flame=0
            cool=phase(frame,e['cool']-9,e['release']-1)
            zoom=phase(frame,e['stop']+18,self.plan['count']-1)
            focus=mix(VALVE,(0,-.08,.91),zoom)
            orthographic(self,Vector(focus)+Vector((1.09,-3.95,1.05)),focus,mix(1.20,2.73,zoom))
        valve_reveal=(shot==1 and u>=.46) or (shot==2 and frame<=e['stop']+23)
        show(self.case,not valve_reveal)
        show(self.cutparts,valve_reveal)
        show(self.internals,valve_reveal)
        show(self.trace_objects,shot>=1 and (shot==1 or frame<=e['stop']+23))
        self.heat_base.scale=(1+.055*math.sin(frame*.36),.87,
                              max(.001,flame*(1+.08*math.sin(frame*.52)+.031*math.cos(frame*.81))))
        self.heat_base.location.z=.218 if flame>.03 else -8
        power(self.probe_hot,.71*(1-cool))
        power(self.trace,1.5*(1-cool))
        closing=phase(frame,e['release']-2,e['seat']+9)
        head=mix(-.137,-.043,closing)
        self.armature.location.x=head
        line(self.spring,[(mix(-.230,head-.021,j/108),-.075+.033*math.cos(j*math.tau/12),
                          -.060+.033*math.sin(j*math.tau/12)) for j in range(109)])
        flow=1-phase(frame,e['seat']+2,e['stop']+3)
        for j,part in enumerate(self.gas):
            t=(frame*.019+j/8)%1
            part.location=(mix(.254,-.257,t),-.159,-.104+.019*math.sin(math.pi*t))
            part.scale=(max(.001,flow),)*3 if t<.25 else (max(.001,flow**2),)*3
            part.hide_render=not valve_reveal or flow<.01 or (closing>.42 and t>.36)
        bpy.context.view_layer.update()
        x,y,z=VALVE
        return {'shot':shot,'flame':flame,'closing':closing,'flow':flow,'reveal':valve_reveal,
                'points':{'magnet':self.project((x-.167,y-.06,z+.034)),
                          'seal':self.project((x+head+.177,y-.063,z+.034)),
                          'pilot':self.project((0,-.488,.25))}}
