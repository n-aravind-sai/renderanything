"""The bridge, A320 and crash-test track for the continuous mechanism shots."""
import math
import random
from bisect import bisect_right

from mathutils import Vector

from nov30_scenes import (Set, box, clamp, ease, empty, glow, loft, material, message, mix,
                          oval, profile, surface, visible, weathered, wheel)


class Zipper(Set):
    def __init__(self, plan):
        super().__init__(plan, (.53,.65,.79), (-.5,.3,-1), 1.52)
        for light in self.lighting.objects:
            if light.type=='LIGHT':
                light.data.angle=.31
        self.m['water'] = weathered('Blue-gray San Francisco Bay','436e82',.20,.43,95,.20)
        self.m['cement'] = material('Lane paint','e5ded1',.03,.71)
        self.m['hills'] = material('Distant Marin Headlands','687f7d',.05,.76)
        self.deck = empty('Bridge deck, lane markings and towers', self.set)
        self.b('San Francisco Bay', (0,0,-52), (2100,1150,1), 'water', owner=self.set)
        for x,y,z,rx,ry,rz in ((-245,-125,-47,145,65,37),(-203,-153,-42,98,61,52),
                                (-328,-183,-44,141,80,53),(-403,-174,-47,148,80,36)):
            oval('Soft coastal ridge',(x,y,z),(rx,ry,rz),self.m['hills'],self.set,self.deck,28)
        self.b('Golden Gate Bridge deck', (0,-1.6,-.26), (600,23,.52), 'road', self.deck, owner=self.set)
        self.front_cables=[]
        for y in (-12.5,9.3):
            self.b('Bridge paint and pedestrian rail', (0,y,.52), (600,.18,.95), 'red', self.deck, owner=self.set)
            self.b('Pedestrian walkway', (0,y,.03), (600,1.9,.28), 'concrete', self.deck, owner=self.set)
            for x in range(-290,300,7):
                normal = abs(x-23)/86
                top = 10+53*normal**2 if normal<1 else max(14,63-22*(normal-1))
                obj=self.c('Vertical suspension hanger',(x,y,1),(x,y,top),.035,'red',self.deck,owner=self.set)
                if y>0:
                    self.front_cables.append(obj)
            for x in (-63, 109):
                self.b('International Orange tower leg', (x,y,31), (4.3,3.6,83), 'red', self.deck, owner=self.set)
        for x in (-63, 109):
            for z in (16,33,54,66):
                self.b('Tower crossbeam', (x,-1.6,z), (3.1,21.6,2.15), 'red', self.deck, owner=self.set)
        for y in (-12.5,9.3):
            points = [(x,y,10+53*(abs(x-23)/86)**2) for x in range(-63,110,4)]
            self.t('Suspension main cable',points,.13,'red',self.deck,owner=self.set)
        for i in range(-6,7):
            if i == 0:
                continue
            y = -1.6+1.6*i
            if i%2:
                continue
            for x in range(-73,180,8):
                self.b('Lane-marking dash', (x,y,.006), (4,.105,.013), 'cement', self.deck, owner=self.set, bevel=.003)
        self.wheels = [wheel('Road zipper wheel',x,y,.64,.64,.39,self.m['rubber'],self.m['steel'],self.machine,None)
                       for x in (-4.66,4.46) for y in (-1.99,1.99)]
        self.skin = [self.b('Main structural spine', (0,0,2.63), (11.6,2.7,.60), 'yellow', bevel=.14),
                     self.b('Top equipment cover', (0,0,3.01), (12.5,2.46,.38), 'yellow', bevel=.17)]
        self.b('Far structural longitudinal beam',(0,-1.28,2.70),(11.4,.26,.36),'yellow')
        for x in (-3.9,-2.3,-.7,.9,2.5,4.1):
            self.b('Chassis transverse brace',(x,-.40,2.48),(.25,1.62,.15),'dark')
        for side in (-1,1):
            parts = []
            for x in (-3.7,-2.25,-.75,.75,2.25,3.7):
                parts.append(self.b('Transfer body access panel', (x,side*1.42,1.89),
                                    (1.43,.12,1.38), 'yellow', bevel=.07))
                parts.append(self.b('Rubber access-panel latch', (x+.36,side*1.49,1.93),
                                    (.19,.027,.034), 'dark', bevel=.012))
            if side == 1:
                self.skin.extend(parts)
            self.b('Chassis rub strip', (0,side*1.48,2.52),(8.8,.06,.10),'dark')
            for x in (-3.92,3.56):
                for n in range(6):
                    vent = self.b('Cab refrigeration grille',(x+.102*n,side*1.51,2.20),(.060,.023,.28),'dark',bevel=.008)
                    if side == 1:
                        self.skin.append(vent)
        for side in (-1,1):
            x = side*5.66
            self.b('Reversible operator cab', (x,0,2.35),(1.9,2.64,1.94),'yellow',bevel=.19)
            self.b('Tinted cab windshield', (x+side*.96,0,2.69),(.10,2.27,.87),'glass',bevel=.07)
            for y in (-1.345,1.345):
                self.b('Cab side glazing',(x+.14*side,y,2.69),(1.30,.072,.74),'glass',bevel=.07)
                self.b('Door pull',(x-.31*side,y*1.035,2.12),(.185,.042,.047),'dark')
            self.b('End bumper',(x+side*1.04,0,1.09),(.22,2.70,.23),'dark',bevel=.065)
            for y in (-1.03,1.03):
                self.b('Marker light',(x+side*1.165,y,1.28),(.036,.24,.16),'amber',bevel=.027)
            self.c('Amber beacon stalk',(x,.76,3.31),(x,.76,3.53),.11,'dark')
            self.c('Amber beacon',(x,.76,3.50),(x,.76,3.65),.12,'amber')
        self.rollers = []
        self.roller_guards = []
        for i in range(29):
            x = 6.65-i*.475
            y,z,yaw = self.path(x)
            section = empty('Conveyor yoke',self.cut)
            section.location, section.rotation_euler.z = (x,y,z), yaw
            for side in (-1,1):
                self.b('Cast yellow yoke',(0,side*.52,1.0),(.19,.24,.26),'yellow',section,owner=self.cut)
                roll = empty('Horizontal lifting roller',self.cut,section)
                roll.location = (0,side*.32,.655)
                self.c('Hardened lifting roller',(0,-.10,0),(0,.10,0),.095,'steel',roll,owner=self.cut)
                self.b('Roller witness mark',(.01,0,.094),(.055,.17,.009),'blue',roll,owner=self.cut,bevel=.003)
                self.rollers.append(roll)
            if i < 5 or i > 23:
                housing = self.b('Entry guard', (0,.43,.97),(.38,.16,.39),'yellow',section,owner=self.cut)
                self.roller_guards.append(housing)
        self.blocks = []
        section = [(-.32,.026),(.32,.026),(.32,.14),(.165,.28),(.14,.69),
                   (.28,.75),(.28,.91),(-.28,.91),(-.28,.75),(-.14,.69),(-.165,.28),(-.32,.14)]
        for i in range(58):
            p = empty('Hinged median segment',self.cut)
            profile('Cast median block',-.467,.467,section,self.m['concrete'],self.cut,p)
            for y in (-.289,.289):
                self.b('Continuous yellow identification stripe',(0,y,.828),(.91,.016,.063),'yellow',p,owner=self.cut,bevel=.005)
            self.c('Vertical connecting pin',(-.501,0,.60),(-.501,0,.88),.041,'steel',p,owner=self.cut,sides=12)
            self.b('Steel hinge ear',(-.46,0,.70),(.12,.22,.07),'silver',p,owner=self.cut,bevel=.014)
            if i == 28:
                self.b('Dark witness stripe across the top',(0,0,.913),(.12,.54,.012),'dark',p,owner=self.cut,bevel=.003)
                self.b('Dark witness stripe on the near face',(0,.291,.839),(.12,.014,.132),'dark',p,owner=self.cut,bevel=.003)
            self.blocks.append(p)
        self.lookup_x = [-40+i*.05 for i in range(1601)]
        self.lookup_arc = [self.lookup_x[0]]
        for left,right in zip(self.lookup_x,self.lookup_x[1:]):
            y1,z1,_=self.path(left)
            y2,z2,_=self.path(right)
            self.lookup_arc.append(self.lookup_arc[-1]+math.dist((left,y1,z1),(right,y2,z2)))

    @staticmethod
    def path(x):
        at = (6.-x)/12
        y = mix(-1.6,1.6,ease(at))
        z = .155*ease((6.7-abs(x))/1.48)
        slope = -1.6*clamp(at)*(1-clamp(at))
        return y,z,math.atan(slope)

    def apply(self, frame):
        beat,u = self.shot(frame)
        e = self.plan['events']
        rewind = (frame-self.plan['beats'][2]['frame'])
        if beat == 0:
            travel = 1.7+frame*.072
            eye,target,lens = (16.3,7.2,4.8),(0.2,.17,1.10),30
        elif beat == 1:
            travel = 13.8+u*11
            eye,target,lens = (24.0,13.1,8.5),(-9.2,-1.5,4.1),42
        elif beat == 2:
            travel = 1.23+min(rewind,44)*.062+max(0,rewind-44)*.043
            eye,target,lens = (14.3,8.7,9.3),(0,.05,1.03),41
        else:
            travel = 1.23+44*.062+(self.plan['beats'][2]['stop']-self.plan['beats'][2]['frame']-44)*.043+u*8.2
            a = ease((u-.22)/.49)
            eye = mix((14.3,8.7,9.3),(13.5,3.1,36.5),a)
            target,lens = mix((0,.05,1.03),(-.8,-1.6,0),a), mix(41,43,a)
        self.move(travel)
        cut=beat==2 or (beat==3 and u<.40)
        visible(self.skin+self.roller_guards,not cut)
        visible(self.front_cables,beat==1 or (beat==3 and u>.75))
        self.view(eye,target,lens)
        if cut:
            self.camera.rotation_euler.rotate_axis('Z',-.25)
        label = ('4 SOUTHBOUND' if frame>=e['four'] else '3 SOUTHBOUND') if beat==3 and u>.55 else ''
        sub = 'GOLDEN GATE BRIDGE' if beat==1 else ''
        return self.labels(label,sub,travel=round(travel,3))

    def move(self,travel):
        self.deck.location.x = -travel
        for i,p in enumerate(self.blocks):
            arc = (i-28)*1.006+7.3-travel
            q = max(0,min(len(self.lookup_arc)-2,bisect_right(self.lookup_arc,arc)-1))
            x = self.lookup_x[q]+.05*(arc-self.lookup_arc[q])/(self.lookup_arc[q+1]-self.lookup_arc[q])
            y,z,angle = self.path(x)
            p.location, p.rotation_euler.z = (x,y,z),angle
        for w in self.wheels:
            w.rotation_euler.y = travel/.64
        for roller in self.rollers:
            roller.rotation_euler.y = travel/.095


class Airbus(Set):
    def __init__(self, plan):
        super().__init__(plan, (.39,.60,.83),(-.65,-.3,-1),2.10)
        self.m['navy'] = material('Airline blue','16395a',.20,.32)
        self.m['airframe'] = weathered('Airframe finish','e5eaeb',.17,.34,38,.10)
        self.m['copper'] = material('Copper motor winding','b97344',.57,.34)
        from world import area
        area('White sky bounce under the airframe',(-10,6,-7),(-5,1,-2),2800,15,(.81,.91,1),self.lighting)
        area('Soft port-side daylight',(1,10,3),(-5,1,-2),3200,13,(1,.94,.82),self.lighting)
        sky = self.scene.world.node_tree
        tex = sky.nodes.new('ShaderNodeTexCoord')
        components = sky.nodes.new('ShaderNodeSeparateXYZ')
        shades = sky.nodes.new('ShaderNodeValToRGB')
        shades.color_ramp.elements[0].position = .10
        shades.color_ramp.elements[0].color = (.105,.30,.56,1)
        shades.color_ramp.elements[1].position = .68
        shades.color_ramp.elements[1].color = (.32,.58,.80,1)
        sky.links.new(tex.outputs['Normal'], components.inputs[0])
        sky.links.new(components.outputs['Z'],shades.inputs[0])
        sky.links.new(shades.outputs['Color'],sky.nodes.get('Background').inputs[0])
        sky.nodes.get('Background').inputs[1].default_value=.66
        self.root = empty('Airbus A320-200',self.machine)
        self.cockpit = empty('Essential flight instrumentation',self.cut)
        self.cockpit.location = (100,0,0)
        self.plane()
        self.electrical()
        self.flight_deck()
        cloud = material('Atmospheric cloud','d6e3ed',.00,.80)
        air = material('Distant Florida terrain','607f93',.02,.86)
        low = material('Distant wooded areas','58778b',.04,.82)
        self.airscape = empty('Moving atmospheric background',self.set)
        box('Low haze layer',(0,0,-235),(2100,1000,.2),air,self.set,self.airscape,0)
        rng = random.Random(340)
        for i in range(24):
            x,y,z = rng.uniform(-450,450),rng.uniform(-180,250),rng.uniform(-128,-43)
            for j in range(4):
                oval('Daylight cloud lobe',(x+j*7,y+rng.uniform(-7,7),z+rng.uniform(-4,4)),
                     (rng.uniform(10,25),rng.uniform(6,17),rng.uniform(1.8,4.4)), cloud,self.set,self.airscape,16)
            oval('Hazy Florida landscape patch',(x,y,-234),(32,17,.13),low,self.set,self.airscape,16)

    def plane(self):
        p,m = self.root,self.m
        rows = [(-18.6,0,.55,.09,.10),(-17.5,0,.37,.47,.48),(-15.8,0,.24,.94,.99),
                (-13.6,0,.12,1.44,1.46),(-10,0,0,1.92,1.95),(-5.5,0,0,1.96,1.98),
                (1,0,0,1.96,1.98),(9.7,0,0,1.96,1.98),(14.3,0,0,1.85,1.88),
                (16.0,0,-.12,1.52,1.57),(17.2,0,-.21,1.10,1.17),
                (18.1,0,-.34,.59,.62),(18.6,0,-.43,.13,.12)]
        self.near = [loft('Aircraft skin, port',rows,m['airframe'],self.machine,p,side=1)]
        self.far = loft('Aircraft skin, starboard',rows,m['airframe'],self.machine,p,side=-1)
        self.near.append(self.b('Blended belly fairing',(-3.8,0,-1.54),(10.5,3.28,.72),'airframe',p,bevel=.34))
        for side in (-1,1):
            for i in range(29):
                x = -11.3+i*.87
                y = side*(1.90 if -10<x<12 else 1.81)
                frame = self.b('Passenger cabin window',(x,y,.49),(.28,.052,.33),'glass',p,bevel=.085)
                if side == 1:
                    self.near.append(frame)
            for x,y,z in ((15.69,1.55,.67),(16.29,1.32,.62),(16.85,1.08,.53)):
                pane = self.b('Flight deck window',(x,side*y,z),(.62,.063,.54),'navy',p,bevel=.09)
                pane.rotation_euler.z = side*-.37
                if side == 1:
                    self.near.append(pane)
            letters = message('JetBlue livery','jetBlue',(6.0,side*1.985,-.17),1.22,m['navy'],self.machine,p,
                              (math.pi/2,0,math.pi if side==1 else 0))
            if side == 1:
                self.near.append(letters)
            for tail in (False,True):
                x0,x1,y0,y1 = (-13.5,-16.8,1.01,6.3) if tail else (2.3,-5.8,1.49,17.0)
                points = [(x0,side*y0,-.67),(x1,side*y1,.31), (x1-(2.1 if tail else 1.15),side*y1,.32),
                          (x0-(3.7 if tail else 7.2),side*y0,-.80)]
                top = [(x,y,z+.06) for x,y,z in points]
                low = [(x,y,z-.11) for x,y,z in points]
                wing = surface('Swept stabilizer' if tail else 'Swept Airbus wing',top+low,
                               [(0,1,2,3),(7,6,5,4)]+[(i,(i+1)%4,4+(i+1)%4,i+4) for i in range(4)],
                               m['silver' if tail else 'airframe'],self.machine,p)
                mod = wing.modifiers.new('Rounded leading and trailing edges','BEVEL')
                mod.width, mod.segments = .10,3
                if not tail and side == 1:
                    self.near.append(wing)
            fin_tip = (-16,0,5.73)
            points = [(-11.8,.08,.64),(-15.0,.07,5.74),(-17.03,.07,5.78),(-17.75,.11,.56)]
            if side == 1:
                surface('Vertical tail and rudder',points+[(x,-y,z) for x,y,z in points],
                        [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],
                        m['navy'],self.machine,p)
            y=side*5.20
            engine=loft('Engine nacelle',[(x,y,-1.68,r,r) for x,r in
                        [(-3.76,.66),(-3.34,.94),(-2.6,1.12),(-.54,1.27),(.08,1.20),(.33,1.04)]],
                        m['airframe'],self.machine,p)
            inlet=self.c('Shadow inside engine intake',(.33,y,-1.68),(.354,y,-1.68),.994,'navy',p,sides=40)
            spinner=oval('Engine fan spinner',(.42,y,-1.68),(.39,.28,.28),m['silver'],self.machine,p)
            mount=self.b('Engine pylon',(-1.41,y,-.69),(2.6,.71,1.25),'silver',p,bevel=.29)
            if side == 1:
                self.near.extend((engine,inlet,spinner,mount))
                self.engine=engine

    def electrical(self):
        self.x, self.y, self.z = -4.55,1.13,-1.77
        p,m = self.root,self.m
        self.hinge=empty('Ram air turbine deployment hinge',self.cut,p)
        self.hinge.location = (self.x,self.y,self.z)
        self.door=empty('Turbine bay door',self.cut,p)
        self.door.location = (self.x,self.y+.39,self.z-.099)
        self.b('Turbine hatch',(.47,-.37,0),(1.66,.71,.078),'airframe',self.door,owner=self.cut,bevel=.08)
        self.c('Hinge pivot',(self.x,self.y-.29,self.z),(self.x,self.y+.30,self.z),.127,'steel',p,owner=self.cut)
        self.c('Stainless turbine strut',(.03,0,0),(1.22,0,0),.098,'steel',self.hinge,owner=self.cut)
        self.c('Deployment actuator',(.08,-.13,.04),(.96,-.11,.04),.051,'orange',self.hinge,owner=self.cut)
        self.bay = self.b('Dark turbine bay opening',(self.x+.37,self.y,self.z+.035),
                          (1.73,.84,.09),'black',p,owner=self.cut,bevel=.06)
        self.turbine = empty('Turbine and gearbox',self.cut,p)
        self.c('Hydraulic pump casing',(-.47,0,0),(.05,0,0),.17,'silver',self.turbine,owner=self.cut)
        for x in (-.46,-.35,-.24):
            self.c('Pump end flange',(x,0,0),(x+.032,0,0),.19,'dark',self.turbine,owner=self.cut)
        self.c('Rotor driveshaft',(-.29,0,0),(.33,0,0),.049,'orange',self.turbine,owner=self.cut)
        self.rotor=empty('Rotor blades',self.cut,self.turbine)
        self.rotor.location.x=.30
        oval('Rotor nose cone',(.04,0,0),(.15,.10,.10),m['steel'],self.cut,self.rotor)
        for sign in (-1,1):
            blade = [(0,sign*.073,-.045),(.012,sign*.38,-.066),(.05,sign*.51,-.018),
                     (.015,sign*.51,.061),(-.027,sign*.35,.105),(-.055,sign*.08,.047)]
            obj=surface('Swept metal rotor blade',blade,[(0,1,2,3,4,5)],m['white'],self.cut,self.rotor)
            mod=obj.modifiers.new('Blade thickness','SOLIDIFY')
            mod.thickness=.016
        self.motor, self.gen = (self.x-1.49,self.y-.10,-1.17),(self.x-2.19,self.y-.10,-1.17)
        self.results=[]
        for x,rad,col in ((self.motor[0],.215,'silver'),(self.gen[0],.27,'dark')):
            self.results.append(self.c('Motor casing' if col=='silver' else 'Emergency generator housing',
                                       (x-.27,self.y-.1,-1.17),(x+.25,self.y-.1,-1.17),rad,col,p,owner=self.cut))
            for delta in (-.20,-.11,-.02,.07,.16):
                self.results.append(self.c('Cooling fins',(x+delta,self.y-.1,-1.17),
                                           (x+delta+.025,self.y-.1,-1.17),rad+.026,'steel',p,owner=self.cut))
        self.results.append(self.c('Motor-to-generator coupling',(self.gen[0]+.23,self.y-.1,-1.17),
                                   (self.motor[0]-.22,self.y-.1,-1.17),.083,'orange',p,owner=self.cut))
        self.coupling = empty('Rotating shaft witness',self.cut,p)
        self.coupling.location=((self.gen[0]+self.motor[0])/2,self.y-.10,-1.17)
        self.results.append(self.b('Coupling paint witness',(0,0,.082),(.16,.046,.017),
                                   'white',self.coupling,owner=self.cut,bevel=.004))
        self.power_points=[(self.gen[0]-.27,self.y-.1,-1.17),(self.gen[0]-.48,self.y-.1,-1.17),
                           (self.gen[0]-.70,self.y-.15,-.78),(self.gen[0]-1.02,self.y-.15,-.78)]
        self.results.append(self.t('Electrical harness',self.power_points,.041,'dark',p,owner=self.cut))
        self.results.append(self.b('Essential power distribution',(self.gen[0]-1.17,self.y-.15,-.78),
                                   (.27,.44,.42),'dark',p,owner=self.cut))
        self.fluid=[]
        for i in range(12):
            self.fluid.append(oval('Hydraulic pressure trace',(0,0,0),(.034,.034,.034),m['cyan'],self.cut,p,12))
        self.power=[]
        for i in range(8):
            self.power.append(oval('Electrical power trace',(0,0,0),(.037,.037,.037),m['amber'],self.cut,p,12))
        self.fluid_line=self.t('Pressure line',[(0,0,0)]*5,.032,'blue',p,owner=self.cut)
        self.flow_bay = self.b('Cutaway frame rail',(self.x-1.34,self.y-.37,-.53),
                               (4.34,.16,.10),'steel',p,owner=self.cut)
        self.results.append(self.flow_bay)
        for x in (self.x+.47,self.x-1.07,self.x-2.64):
            self.results.append(self.b('Exposed aircraft frame rib',(x,.40,-.88),(.060,.33,1.17),
                                      'silver',p,owner=self.cut,bevel=.025))

    def flight_deck(self):
        deck,m = self.cockpit,self.m
        self.b('Instrument brow',(0,0,1.10),(2.2,.32,.18),'black',deck,owner=self.cut,bevel=.07)
        self.b('Main instrument panel',(0,.13,.64),(2.25,.33,.95),'dark',deck,owner=self.cut,bevel=.11)
        m['pfd'] = glow('Powered flight display blue','418cca',1.2)
        m['ground_display'] = glow('Flight display brown','8c592c',.8)
        for x in (-.76,-.20,.40,.88):
            self.b('Display bezel',(x,-.052,.72),(.47,.077,.55),'black',deck,owner=self.cut,bevel=.032)
        self.b('Pilot display sky',(-.76,-.098,.824),(.36,.014,.198),'pfd',deck,owner=self.cut,bevel=.008)
        self.b('Pilot display ground',(-.76,-.099,.619),(.36,.014,.202),'ground_display',deck,owner=self.cut,bevel=.008)
        for z in (.65,.72,.79,.86,.92):
            self.b('Altitude and attitude scale',(-.76,-.111,z),(.092,.009,.007),'white',deck,owner=self.cut,bevel=.001)
        for x in (-.93,-.59):
            self.b('Instrument tape',(x,-.115,.715),(.02,.009,.36),'white',deck,owner=self.cut,bevel=.001)
        self.b('Cockpit windshield sill',(0,.25,1.39),(2.46,.24,.18),'silver',deck,owner=self.cut)
        self.b('Center windshield post',(0,.35,1.69),(.10,.12,.52),'silver',deck,owner=self.cut)

    @staticmethod
    def points_on_path(path, u):
        scaled = clamp(u)*(len(path)-1)
        index = min(len(path)-2, int(scaled))
        return mix(path[index],path[index+1],scaled-index)

    def apply(self, frame):
        beat,u=self.shot(frame)
        e=self.plan['events']
        self.airscape.location.x=-frame*.11
        cut = beat==2 or (beat==3 and u<.19)
        lookout = beat==3 and .19<=u<.72
        if beat==0:
            pr=ease((frame+4)/49)
            cam=(self.x-4.6,self.y+6.38,-4.85)
            target=(self.x+.12,1.04,-1.96)
            lens=41
        elif beat==1:
            pr=ease((u-.36)/.30)
            cam=(39,52,14.6)
            target=(.5,0,-.02)
            lens=36
        elif cut:
            pr=ease((u-.04)/.29) if beat==2 else 1
            cam=(self.x-.60,self.y+10.22,-.39)
            target=(self.x-1.24,.98,-1.73)
            lens=37
        elif lookout:
            pr=1
            cam=(99.05,-2.05,1.44)
            target=(99.25,0,.82)
            lens=38
        else:
            pr=1
            cam=(16.7,35,-12)
            target=(-2,0,-.55)
            lens=40
        self.hinge.rotation_euler.y=pr*math.radians(82)
        self.door.rotation_euler.x=-pr*math.radians(101)
        radius=1.18
        a=self.hinge.rotation_euler.y
        self.turbine.location=(self.x+radius*math.cos(a),self.y,self.z-radius*math.sin(a))
        spin_clock = (frame+4-37 if beat==0 else
                      u*77-43 if beat==1 else u*280-62 if beat==2 else frame)
        self.rotor.rotation_euler.x = max(0,spin_clock)*.47
        self.coupling.rotation_euler.x=max(0,frame-e['motor'])*.33
        visible(self.near,not cut)
        visible([*self.turbine.children,self.bay],pr>.22)
        for blade in self.rotor.children:
            blade.hide_render=pr<.22
        for obj in self.hinge.children:
            obj.hide_render=pr<.16
        visible(self.results,cut)
        enough = cut and frame>=e['pump']-13
        tx,ty,tz=self.turbine.location
        path=[(tx-.39,ty,tz+.08),(tx-.49,ty,tz+.19),
              (self.x-.26,self.y,-1.73),(self.x-.91,self.y-.1,-1.18),
              (self.motor[0]+.25,self.y-.1,-1.17)]
        self.fluid_line.hide_render=not cut
        for point,xyz in zip(self.fluid_line.data.splines[0].points,path,strict=True):
            point.co=(*xyz,1)
        for i,obj in enumerate(self.fluid):
            obj.hide_render=not enough
            obj.location=self.points_on_path(path,(frame*.036-i*.06)%1)
        for i,obj in enumerate(self.power):
            obj.hide_render=not (cut and frame>=e['generator'])
            obj.location=self.points_on_path(self.power_points,(frame*.054-i*.09)%1)
        self.view(cam,target,lens)
        label='SIMPLIFIED SYSTEM VIEW' if cut else ''
        sub = 'ENGINE GENERATORS OFFLINE' if beat==1 and u>.37 else ''
        return self.labels(label,sub,deployment=round(pr,3))


class Guardrail(Set):
    def __init__(self, plan):
        super().__init__(plan, (.57,.70,.84), (-.38,.55,-1),2.25)
        self.m['zinc'] = weathered('Corrugated galvanized zinc','adb7be',.60,.35,126,.16)
        self.m['paint'] = weathered('White crash test car','d9dcd8',.19,.39,48,.07)
        self.m['earth'] = weathered('Test track gravel','ad9b78',.03,.81,125,.28)
        self.m['grass'] = material('San Antonio dry landscaping','8a885c',.03,.86)
        self.b('Southwest Research testing apron',(7,-8.8,-.155),(160,19.2,.31),'road',owner=self.set,bevel=.015)
        self.b('Gravel runout',(14,15,-.155),(180,31,.30),'earth',owner=self.set,bevel=.01)
        self.b('Texas field',(14,50,-.28),(260,90,.47),'grass',owner=self.set)
        self.b('Far side of Texas apron',(14,-40,-.28),(240,54,.47),'grass',owner=self.set)
        self.b('Runout edge stripe',(12,-1.98,.003),(90,.11,.011),'white',owner=self.set,bevel=.003)
        r = random.Random(301)
        for i in range(25):
            loc = (r.uniform(-81,110),r.uniform(-44,-20) if i<19 else r.uniform(19,48),0)
            h = r.uniform(2,5.2)
            self.c('Tree trunk',loc,(loc[0],loc[1],h),.115,'earth',owner=self.set,sides=10)
            for _ in range(2):
                x,y,z=loc[0]+r.uniform(-1.1,1.1),loc[1]+r.uniform(-1,1),h+r.uniform(-.4,1.2)
                oval('South Texas tree canopy',(x,y,z),(r.uniform(1.3,2.8),r.uniform(1.2,2.3),r.uniform(1.3,2.6)),
                     self.m['green'],self.set,segments=13)
        for x in range(-6,22,2):
            self.b('Fixed painted ground reference',(x,-2.38,.007),(.065,.69,.014),
                   'yellow' if x%4==0 else 'white',owner=self.set,bevel=.002)
        self.posts=[]
        for x in range(1,40,2):
            root=empty('Tracked guardrail support',self.set)
            self.b('Galvanized post',(0,-.032,.375),(.14,.12,.76),'silver',root,owner=self.set,bevel=.014)
            self.b('Spacer block',(0,.016,.703),(.14,.17,.19),'dark',root,owner=self.set,bevel=.012)
            root.location.x=x
            self.posts.append((x,root))
        self.car=empty('Remote crash-test passenger car',self.machine)
        self.car_parts()
        self.head=empty('Energy absorbing end terminal',self.cut)
        self.terminal()
        self.rail_shape=[(.022,.55),(.063,.59),(.14,.64),(.127,.698),(.026,.738),
                         (.023,.792),(.136,.840),(.145,.9),(.054,.944),(.020,.967)]
        self.N=120
        self.rail=self.make_ribbon('Continuous W-beam and flattened strip')

    def car_parts(self):
        p=self.car
        rows=[(-2.2,0,.60,.65,.14),(-2.08,0,.625,.83,.222),(-1.74,0,.64,.89,.244),
              (0,0,.635,.89,.259),(1.65,0,.635,.87,.218),(2.02,0,.588,.82,.224),
              (2.16,0,.537,.71,.167)]
        loft('Crash car body',rows,self.m['paint'],self.machine,p,samples=44)
        loft('Raked glazing',[(-1.66,0,.85,.70,.06),(-1.25,0,.95,.74,.16),(-.68,0,1.08,.695,.27),
                             (.24,0,1.07,.70,.28),(.62,0,1.0,.69,.22),(1.10,0,.855,.68,.055)],
             self.m['glass'],self.machine,p,samples=32)
        self.b('Painted roof',(-.335,0,1.305),(1.20,1.26,.083),'paint',p,bevel=.08)
        self.b('Front bumper',(2.08,0,.47),(.21,1.47,.21),'paint',p,bevel=.09)
        self.b('Intake grille',(2.194,0,.548),(.016,.71,.12),'black',p,bevel=.041)
        self.b('Reinforced lower valance',(2.172,0,.405),(.019,1.05,.062),'black',p,bevel=.022)
        self.b('Rear bumper',(-2.11,0,.47),(.19,1.62,.20),'paint',p,bevel=.11)
        self.wheels=[]
        for y in (-.803,.803):
            for x in (-1.39,1.39):
                self.wheels.append(wheel('Crash car wheel',x,y,.313,.313,.205,
                                         self.m['rubber'],self.m['steel'],self.machine,p))
            side = math.copysign(1,y)
            for x in (-.61,.27):
                self.b('Door shutline',(x,side*.88,.681),(.012,.024,.29),'dark',p,bevel=.005)
                self.b('Door handle',(x+.14,side*.89,.783),(.13,.025,.036),'steel',p,bevel=.011)
            self.b('Wing mirror',(.79,side*.835,.98),(.18,.19,.105),'paint',p,bevel=.044)
            self.b('Low hood headlamp',(2.089,side*.532,.647),(.087,.32,.117),'white',p,bevel=.036)
            self.b('Brake lens',(-2.106,side*.565,.69),(.087,.36,.12),'taillight',p,bevel=.026)
        for x in (1.49,-1.53):
            self.b('Crash-test paint witness marking',(x,0,.846),(.15,1.23,.016),'yellow',p,bevel=.005)

    def terminal(self):
        p = self.head
        self.nose=self.b('Blunt terminal strike plate',(-.47,0,.757),(.14,.646,.553),'yellow',p,owner=self.cut,bevel=.029)
        self.b('Fixed back section of strike plate',(-.528,-.25,.757),(.047,.145,.54),'yellow',
               p,owner=self.cut,bevel=.018)
        self.cover=[]
        self.b('Far side of impact head',(.11,-.30,.755),(1.06,.065,.48),'zinc',p,owner=self.cut)
        self.b('Upper die fixture',(.11,0,1.01),(1.05,.65,.066),'steel',p,owner=self.cut)
        self.b('Lower die fixture',(.11,0,.507),(1.05,.65,.075),'steel',p,owner=self.cut)
        self.cover.append(self.b('Near steel side panel',(.11,.301,.755),(1.06,.071,.50),'zinc',p,owner=self.cut))
        for z in (.57,.75,.95):
            strip=self.b('Diagonal black warning band',(-.545,0,z),(.012,.628,.084),'black',p,owner=self.cut,bevel=.003)
            strip.rotation_euler.x=math.radians(-25)
            for x in (-.19,.40):
                cap=self.c('Terminal mounting bolt',(x,.327,z),(x,.358,z),.042,'steel',p,owner=self.cut,sides=10)
                self.cover.append(cap)
        for y in (-.25,.29):
            pts=[(.589,y,.59),(.32,y,.61),(.08,y*.48,.64),(-.36,y*.48+.13,.64)]
            self.t('Fixed tapered steel feed guide',pts,.043,'dark',p,owner=self.cut)
            self.t('Fixed tapered steel feed guide',[(x,y,z+.24) for x,y,z in pts],.043,'dark',p,owner=self.cut)

    def make_ribbon(self,name):
        n=len(self.rail_shape)
        xs=[j/(self.N-1)*40 for j in range(self.N)]
        vertices=[(x,y,z) for x in xs for y,z in self.rail_shape]
        faces=[(j*n+k,j*n+k+1,(j+1)*n+k+1,(j+1)*n+k)
               for j in range(self.N-1) for k in range(n-1)]
        obj=surface(name,vertices,faces,self.m['zinc'],self.cut)
        mod=obj.modifiers.new('Sheet steel thickness','SOLIDIFY')
        mod.thickness=.013
        return obj

    def update_strip(self, shift):
        closed = .015+shift
        # Keep dense sections through the die and along the visible extruded tail.
        test = [(closed+35*(1-j/53)**2,0,0,0) for j in range(54)]
        for j in range(1,13):
            u=j/12
            test.append((closed-.86*u,.13*ease(u),0,ease(u)))
        for j in range(54):
            t=(j+1)/54*max(.025,shift*.93)
            xx=closed-.86-t*.91
            yy=.13+1.06*(1-math.exp(-4.15*t))+.35*t
            zz=-.63*ease(t/1.9)+.09*math.sin(t*2.1)*ease(t/.6)
            test.append((xx,yy,zz,1))
        co=[]
        for x,y,z,flat in test:
            for rise,high in self.rail_shape:
                co.extend((x,y+mix(rise,.076,flat),z+mix(high,.755+(high-.755)*.80,flat)))
        self.rail.data.vertices.foreach_set('co',co)
        self.rail.data.update()

    def apply(self,frame):
        beat,u=self.shot(frame)
        if beat==0:
            impact=1.2+4.4*ease(u)
            approach=0
            eye,target,lens=(-1.7,5.85,3.50),(-.56,.28,.57),43
        elif beat==1:
            impact=0
            approach=-12.4*(1-u)
            near=ease((u-.35)/.64)
            eye=mix((-13.2,12.5,7.1),(-2.9,7.40,3.3),near)
            target=mix((-4.8,-.43,.50),(-.47,.13,.62),near)
            lens=mix(31,40,near)
        elif beat==2:
            impact=5.80*(1-(1-u)**1.18)
            approach=0
            eye,target,lens=(-2.9,7.40,3.3),(-.47,.13,.62),40
        else:
            impact=5.80+3.05*(1-(1-u)**3.1)
            approach=0
            width=ease((u-.58)/.39)
            eye=mix((-2.9,7.40,3.3),(-8.4,14.9,8.9),width)
            target=mix((-.47,.13,.62),(-1.60,.13,.51),width)
            lens=mix(40,43,width)
        self.head.location.x=impact
        self.car.location=(impact+approach-2.73,-.10-.21*ease(impact/6),0)
        self.car.rotation_euler.z=-.10*ease((impact-5.7)/3.15)
        for obj in self.wheels:
            obj.rotation_euler.y=(impact+approach)/.313
        cut=beat==2 or (beat==3 and u<.58)
        visible(self.cover,not cut)
        self.nose.hide_render=cut
        # Keep the indicator visible but away from the exposed die while tracking.
        for x,root in self.posts:
            root.rotation_euler.y=1.51*ease((impact+.7-x)/1.01)
        self.update_strip(impact)
        shift=impact if beat!=1 else approach*.42
        self.view((eye[0]+shift,*eye[1:]),(target[0]+shift,*target[1:]),lens)
        if beat==2 or (beat==3 and u<.58):
            self.camera.rotation_euler.rotate_axis('Z',-.20)
        return self.labels('CONTROLLED TEST ANIMATION' if beat==0 else '',
                           'SLOW-MOTION CUTAWAY' if cut else '', travel=round(impact,3))
