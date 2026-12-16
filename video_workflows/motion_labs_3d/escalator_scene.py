"""A continuous side view of an escalator comb-impact stop."""

import math

import bpy

from environment_lighting import rectangular_source
from escalator_rail import brake_span
from world import Mesh, Stage, box, clamp, cylinder, ease, empty, group, material, mix, tube


PITCH = .385
LANDING = 1.64


class EscalatorStage(Stage):
    def __init__(self, plan, *, brake_start=None):
        super().__init__(plan, (.24, .29, .36))
        self.brake_start=brake_span(plan).start if brake_start is None else brake_start
        self.set = group('Indoor escalator demonstration bay')
        self.machine = group('Escalator and exposed drive')
        self.m = {
            'tile': material('Honed aggregate floor tile', '858a89', .06, .36, ('737878', '939593', 72, .14)),
            'grout': material('Floor grout', '4d5157', 0, .83),
            'wall': material('Warm gray limestone panels', 'b7b3a6', 0, .63, ('a4a092', 'c5c3b7', 36, .13)),
            'steel': material('Brushed landing stainless', 'adb8ba', .75, .27, ('939da1', 'b8c2c4', 115, .11)),
            'tread': material('Cast aluminum treads', '68747b', .62, .41, ('566169', '74818a', 130, .15)),
            'rubber': material('Black balustrade rubber', '1a2025', 0, .47, ('151b22', '262e34', 98, .14)),
            'paint': material('Graphite enamel mechanism housing', '36474e', .25, .32),
            'yellow': material('Golden comb and step edges', 'f3b632', .2, .38, ('d6972b', 'f8bc42', 85, .08)),
            'orange': material('Orange elastomer test block', 'e87431', 0, .5, ('c95f28', 'ef853c', 110, .12)),
            'copper': material('Dark bronze brake surface', 'a57a52', .66, .29),
            'switch': material('Ceramic switch case', '324d52', .16, .33),
            'mark': material('Painted ivory witness ticks', 'f1f2e4', 0, .35),
            'red': material('Oxide red terminal', 'aa4836', .16, .34),
            'window': material('Diffuse skylight glass', 'd5e6f2', .1, .38, emission=.45),
        }
        self.room()
        self.steps()
        self.landing()

    def room(self):
        m, owner = self.m, self.set
        box('Concrete pit floor', (-1.6, 0, -.94), (22, 16, .28), m['grout'], owner)
        box('Lower concourse', (-5.2, 1.9, -.71), (9, 10, .27), m['tile'], owner)
        box('Concourse slab beyond the landing', (4.6, 0, 1.47), (6.8, 14, .28), m['grout'], owner)
        tile = Mesh()
        for x in range(2, 12):
            for y in range(-12, 12):
                tile.box((x*.63, y*.58, 1.632), (.313, .288, .013), m['tile'])
        tile.object('Concourse tile courses and seams', owner)
        box('Far-side concourse', (-4.9, 4.6, 1.48), (12.2, 7.6, .30), m['tile'], owner)
        box('Far wall', (-1.8, 7.9, 4.0), (26, .28, 9), m['wall'], owner)
        box('Back wall', (-11.5, .5, 3.5), (.26, 17, 9), m['wall'], owner)
        frame = Mesh()
        for x in (-10, -6, -2, 2, 6):
            frame.box((x, 7.65, 3.70), (.19, .20, 2.25), m['steel'])
            frame.box((x+1.8, 7.63, 5.04), (1.68, .11, .84), m['window'])
            frame.box((x+.5, -.65, 5.72), (.94, .14, .032), m['window'])
        frame.object('Clerestory, mullions and overhead practical fixtures', owner)
        rectangular_source(self, 'Broad concourse skylight', (-2.5, -3.4, 6.5), (-.2, 0, 1),
                           energy=1200, width=6.0, height=3.2, color=(.91, .96, 1))
        rectangular_source(self, 'Warm overhead fixture spill', (2.5, 2.7, 4.8), (0, 0, 1.3),
                           energy=520, width=4.5, height=1.3, color=(1, .91, .78))
        rectangular_source(self, 'Low concourse bounce', (-2.4, -2.7, .63), (0, -.1, 1.2),
                           energy=110, width=3, height=1.5, color=(.80, .89, 1))

    def steps(self):
        m, owner = self.m, self.machine
        tread = Mesh()
        tread.box((0, 0, -.042), (.182, .48, .035), m['tread'])
        tread.box((.175, 0, -.14), (.011, .478, .106), m['tread'])
        for i in range(-17, 18):
            y = i*.0265
            tread.box((0, y, -.008), (.181, .0064, .018), m['tread'])
            tread.box((.167, y, -.005), (.015, .0064, .018), m['yellow'])
        tread.box((0, -.465, -.006), (.181, .010, .017), m['yellow'])
        tread.box((0, .465, -.006), (.181, .010, .017), m['yellow'])
        original = tread.object('Cast ribbed step 00', owner, merge=True)
        self.treads = [original]
        for i in range(1, 22):
            step = original.copy()
            step.name = f'Cast ribbed step {i:02}'
            owner.objects.link(step)
            self.treads.append(step)
        xcoords = (-7.4, -5.5, -3.6, -1.65, -1.2, -.55, .1)
        self.fascia = []
        for side in (-1, 1):
            y = side*.563
            line = [(x, y, self.tread_height(x)+.92) for x in xcoords]
            line += [(.31, y, LANDING+.89), (.46, y, LANDING+.79), (.48, y, LANDING+.68)]
            objects = [tube('Continuous black moving handrail', line, .044, m['rubber'], owner)]
            for index, (a,b) in enumerate(zip(line, line[1:])):
                x1,y1,z1 = a
                x2,y2,z2 = b
                base1,base2 = self.tread_height(x1),self.tread_height(x2)
                objects.append(tube('Balustrade support', [(x1,y1,base1-.10),(x1,y1,z1-.01)],
                                    .025, m['steel'], owner))
                objects.append(tube('Stainless skirt', [(x1,y1,base1-.06),(x2,y2,base2-.06)],
                                    .064, m['steel'], owner))
                if index < 6:
                    glass = material(f'Balustrade glazing {side} {index}', '85a6b3', .22, .17)
                    from world import fade, surface
                    fade(glass, .20)
                    objects.append(surface('Tinted balustrade panel',
                                           [(x1,y1,base1+.01),(x2,y2,base2+.01),
                                            (x2,y2,z2-.031),(x1,y1,z1-.031)], [(0,1,2,3)], glass, owner))
            if side < 0:
                self.fascia = objects
        self.fascia.append(box('Near removable brushed access fascia', (.40, -.59, 1.30),
                               (1.55,.07,.66), m['steel'], owner, bevel=.022))
        trim=Mesh()
        for x in (-6.9,-5.9,-4.9,-3.9,-2.9,-1.9,-.9):
            z=self.tread_height(x)
            for y in (-.545,.545):
                x2=x+.90
                z2=self.tread_height(x2)
                trim.face(((x,y,z-.10),(x2,y,z2-.10),(x2,y,z2-.56),(x,y,z-.56)),m['paint'])
            trim.rod((x,-.60,z-.40),(x+.90,-.60,self.tread_height(x+.90)-.40),.023,m['steel'],sides=8)
        self.fascia.append(trim.object('Continuous side truss cladding',owner))

    @staticmethod
    def tread_height(x):
        return LANDING+.53*min(0,x+1.62)

    def landing(self):
        m, owner = self.m, self.machine
        self.plate = empty('Sliding comb assembly', owner)
        comb = Mesh()
        comb.box((.10, 0, LANDING+.035), (.102,.498,.028), m['steel'])
        for i in range(-16, 18):
            y = (i-.5)*.0265
            comb.box((-.022, y, LANDING+.024), (.093,.0065,.015), m['yellow'])
        comb.box((.003, 0, LANDING+.04), (.018,.496,.015), m['yellow'])
        comb.box((.085,-.48,LANDING+.067), (.036,.015,.004), m['yellow'])
        comb.object('Intermeshing comb and moving witness line', owner, self.plate, merge=True)
        box('Comb carrier trigger tab', (.23,-.47,1.50), (.19,.075,.10), m['steel'], owner, self.plate)
        box('Landing cover', (.695,0,LANDING+.024), (.91,1.13,.055), m['steel'], owner, bevel=.009)
        line = Mesh()
        for i in range(12):
            line.box((.32+i*.024,-.492,LANDING+.056), (.004,.031,.002), m['rubber'])
        line.box((.309,-.514,LANDING+.057), (.051,.006,.002), m['mark'])
        line.object('Fixed witness scale on the landing', owner)
        tick=Mesh()
        tick.box((.047,-.537,LANDING+.047),(.17,.021,.023),m['steel'])
        for i in range(7):
            tick.box((.061+.013*i,-.537,LANDING+.072),(.002,.013,.002),m['rubber'])
        tick.box((.085,-.536,LANDING+.074),(.003,.016,.002),m['mark'])
        self.closeup_scale=tick.object('Stationary scale beside the moving comb witness mark',owner)
        self.block = box('Orange test block', (-1, -.276, LANDING+.073), (.15,.174,.139), m['orange'], owner, bevel=.014)
        box('Load-bearing pit frame', (.38,.12,.82), (1.47,1.16,.17), m['paint'], owner)
        box('Far pit wall', (.43,.64,1.15), (1.53,.13,.76), m['paint'], owner)
        box('Safety switch bracket', (.457,-.44,1.46), (.18,.13,.13), m['steel'], owner)
        box('Safety switch', (.449,-.522,1.465), (.125,.087,.096), m['switch'], owner)
        self.plunger = box('Safety switch plunger', (.369,-.523,1.465), (.065,.048,.037), m['red'], owner, bevel=.004)
        tube('Switch conduit to brake control', [(.49,-.53,1.44),(.62,-.52,1.40),(.68,-.49,1.30),
                                                 (.70,-.39,1.10)], .012, m['rubber'], owner)
        self.drive = empty('Drive shaft rotation', owner)
        self.drive.location = (.21,-.25,1.19)
        cylinder('Drive sprocket hub', (0,-.16,0),(0,.14,0), .222, m['paint'], owner,self.drive,64,.007)
        cylinder('Steel drive mounting dish', (0,-.184,0),(0,-.158,0), .184,m['steel'],owner,self.drive,64,.004)
        teeth = Mesh()
        for i in range(24):
            a = i*math.tau/24
            teeth.box((.222*math.cos(a),.025,.222*math.sin(a)),(.022,.071,.022),m['steel'])
        teeth.box((.096,-.187,0),(.068,.004,.010),m['mark'])
        teeth.object('Drive sprocket teeth and rotating witness mark', owner,self.drive,merge=True)
        self.disc = empty('Brake rotor rotation', owner)
        self.disc.location = (.67,-.28,1.175)
        cylinder('Brake rotor', (0,-.205,0),(0,-.14,0),.142,m['copper'],owner,self.disc,64,.006)
        cylinder('Brake mounting hub', (0,-.219,0),(0,-.200,0),.078,m['steel'],owner,self.disc,48,.004)
        box('Brake rotor witness stripe', (.078,-.223,0), (.060,.005,.018),m['mark'],owner,self.disc,bevel=.003)
        cylinder('Motor and gearbox', (.68,-.125,1.175),(.68,.32,1.175),.145,m['paint'],owner,sides=48,bevel=.018)
        fins = Mesh()
        for i in range(8):
            y=.02+i*.036
            fins.box((.68,y,1.296),(.106,.008,.024),m['steel'])
        fins.object('Gearmotor cooling fins',owner)
        self.caliper = box('Brake caliper moving jaw', (.795,-.499,1.253),(.10,.058,.090),m['paint'],owner,bevel=.013)
        box('Brake caliper fixed bridge', (.795,-.368,1.253),(.11,.079,.11),m['paint'],owner,bevel=.014)
        lining=material('Brake friction lining','765a48',0,.78,('604638','917160',125,.13))
        self.lining=box('Moving friction pad against rotor face',(.779,-.519,1.253),(.079,.014,.074),
                        lining,owner,bevel=.003)

    def motion(self, frame):
        events = self.plan['events']
        replay = self.plan['beats'][3]
        is_replay = frame >= replay['frame']
        if is_replay:
            u=clamp((frame-replay['frame'])/((replay['stop']-replay['frame'])*.72))
            start=self.brake_start
            elapsed=frame-start
            frame = mix(events['catch']-9,events['stop']+20,ease(u))
            if getattr(self,'brake_detail',False):
                first=(start-replay['frame'])/((replay['stop']-replay['frame'])*.72)
                source=mix(events['catch']-9,events['stop']+20,ease(first))
                approach=events['brake']-1
                frame=(mix(source,approach,ease(elapsed/19)) if elapsed<=19 else
                       mix(approach,events['stop']+8,clamp((elapsed-19)/25)))
        touch = events['catch']
        engage, stopped = events['brake']+4, events['stop']+5
        if frame <= touch:
            travel = -(touch-frame)*(.155/30)
        else:
            t=min(frame,engage)-touch
            travel=(.020*t+.135*8*(1-math.exp(-t/8)))/30
            u=clamp((frame-engage)/(stopped-engage))
            travel+=(.020/30)*(stopped-engage)*(u-u*u/2)
        shove = .034*ease((frame-touch)/max(14, events['switch']-touch))
        switched = ease((frame-events['switch']+1)/6)
        braked = ease((frame-engage+3)/11)
        return travel,shove,switched,braked,frame>=stopped,is_replay

    def apply(self, frame):
        shot,u = self.shot(frame)
        travel,shove,switched,braked,stopped,replay=self.motion(frame)
        # The block is carried by an indexed step until its leading face meets a comb tooth.
        contact_x=-.190
        x=contact_x+min(0,travel)+shove
        self.block.location=(x,-.275,self.tread_height(x)+.079)
        self.block.rotation_euler.y=-.30 if x < -1.73 else 0
        for i,step in enumerate(self.treads):
            offset = (travel+contact_x+(i-1)*PITCH-.70)%(len(self.treads)*PITCH)-len(self.treads)*PITCH+.70
            step.location=(offset,0,self.tread_height(offset)-1.6*max(0,offset-.12))
            step.hide_render=offset>.32 or offset<-7.60
        self.plate.location.x=shove
        self.plunger.location.x=.369+max(0,shove-.012)
        self.drive.rotation_euler.y=travel/.21
        self.disc.rotation_euler.y=travel/.106
        self.caliper.location.y=-.499+.022*braked
        brake_detail=getattr(self,'brake_detail',False)
        self.lining.hide_render=not brake_detail
        if brake_detail:
            # Expose the inboard edge of the pad beside the caliper housing.
            self.caliper.location.x=.827
            self.caliper.location.y=-.551+.027*braked
            self.lining.location.y=-.519+.027*braked

        a,closeup,advance=self.position_camera(frame,shot,u,brake_detail)
        bpy.context.view_layer.update()
        return {'shot':shot,'camera':round(a,4),'closeup':closeup,'brake_detail':brake_detail,'zoom':advance,
                'pad_gap':round(.027*(1-braked),5),'slide':round(shove,5),'switch':round(switched,4),
                'brake':round(braked,4),'travel':round(travel,5),'stopped':stopped,'replay':replay,
                'anchors':{'comb':self.project((-.09+shove,-.25,LANDING+.05)),
                           'switch':self.project((.42,-.575,1.465)),
                           'brake':self.project((.73,-.495,1.24)),
                           'pad':self.project((.752,self.lining.location.y-.008,1.254)),
                           'rotor':self.project((.607,-.486,1.080)),
                           'fixed':self.project((.085,-.536,LANDING+.074)),
                           'moving':self.project((.085+shove,-.48,LANDING+.067))}}

    def position_camera(self, frame, shot, u, brake_detail):
        open_landing=((-2.02,-.49,3.38),(-.56,-.035,1.58),31.)
        if getattr(self,'alternate',False):
            open_landing=((-1.64,.32,2.78),(-.43,-.05,1.66),34.)
        proof=((-.34,-3.47,2.51),(.24,-.08,1.39),35.)
        if shot==0:
            a=0.
        elif shot==1:
            a=ease(u/.47)
        else:
            a=1.
        for obj in self.fascia:
            obj.hide_render=a>.45
        eye,target,lens=(mix(l,r,a) for l,r in zip(open_landing,proof,strict=True))
        closeup=getattr(self,'closeup',False)
        self.closeup_scale.hide_render=not (closeup or brake_detail)
        if closeup:
            eye,target,lens=(-.30,-1.23,2.47),(.030,-.370,1.673),33.
        advance=0.
        if brake_detail:
            advance=ease((frame-self.brake_start)/19)
            initial=((-.30,-1.23,2.47),(.030,-.370,1.673),33.)
            detail=((.97,-1.50,1.47),(.690,-.47,1.215),42.)
            eye,target,lens=(mix(a,b,advance) for a,b in zip(initial,detail,strict=True))
            self.closeup_scale.hide_render=advance>=.98
        self.view(eye,target,lens)
        return a,closeup,advance
