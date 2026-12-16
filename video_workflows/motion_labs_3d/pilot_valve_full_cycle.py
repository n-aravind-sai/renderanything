"""Show the same heater answering two calls for heat around a pilot outage."""
import math

import bpy
from mathutils import Vector

from continuous_mechanism_scene import line
from mechanism_batch import phase
from nov29_scene_helpers import orthographic, power, show
from pilot_valve_scene import PilotValve, VALVE
from world import box, cylinder, empty, material, mix, tube


WIDE = (0, -.07, .94)
PILOT = (0, -.487, .250)
PROOF = (.21, -.523, .479)
CONTROL = (.270, -.665, .620)
EYE = Vector((.49, -4.0, .38))
WIDE_SCALE = 2.38
PROOF_SCALE = 1.37
OPEN_STEM = -.137
CLOSED_STEM = .142 - .185


class PilotValveFullCycle(PilotValve):
    def __init__(self, plan):
        super().__init__(plan)
        m, owner = self.m, self.set
        bpy.data.lights['Amber utility ceiling light'].energy = 475
        bpy.data.lights['Cool window fill'].energy = 290
        for name in ('Recess visible behind round window', 'Recess panel opening in cutaway',
                     'Sight window metal bezel', 'Sight aperture housing', 'Black aperture',
                     'Incoming fuel line', 'Outlet to pilot manifold'):
            bpy.data.objects[name].hide_render = True
        self.chamber = (-.033, -.474, .235)
        box('Recessed burner chamber lining',(-.012,-.339,.244),(.350,.030,.142),
            m['black'],owner,bevel=.014)
        for x in (-.181,.160):
            box('Burner opening side flange',(x,-.402,.247),(.019,.058,.150),
                m['steel'],owner,bevel=.005)
        for z in (.178,.316):
            box('Burner opening horizontal flange',(-.011,-.409,z),(.344,.045,.018),
                m['steel'],owner,bevel=.004)
        cylinder('Main burner pan',(-.018,-.298,.164),(-.018,-.298,.186),.169,
                 m['dark'],owner,sides=52,bevel=.004)
        cylinder('Perforated main burner cap',(-.018,-.298,.184),(-.018,-.298,.197),.165,
                 m['steel'],owner,sides=52,bevel=.003)

        main_blue = material('Main burner blue flame','235cf1',emission=2)
        main_core = material('Main burner pale flame core','91ddff',emission=3)
        pilot_flame = self.heat_base
        self.burner_jets = []
        for i in range(15):
            angle = math.radians(205 + i * 10)
            x, y = -.018 + .161 * math.cos(angle), -.298 + .161 * math.sin(angle)
            base = empty('Main burner flame jet',owner)
            base.location = (x,y,.199)
            self.heat_base = base
            self.flame_shape('Blue main burner flame',.013,.077,main_blue)
            self.flame_shape('Bright main burner gas jet',.008,.040,main_core)
            self.burner_jets.append((base, round(abs(x) * 52), i))
        self.heat_base = pilot_flame
        light = bpy.data.lights.new('Main burner spill','POINT')
        light.color, light.shadow_soft_size = (.25,.52,1),.065
        self.burner_light = bpy.data.objects.new(light.name, light)
        self.lighting.objects.link(self.burner_light)
        self.burner_light.location = (-.018,-.464,.266)

        # The common safety seat is upstream of the two separate burner paths.
        brass = material('Brass gas manifold','c28c51',.59,.32)
        supply = ((.51,-.572,.503),(.424,-.572,.503),(.424,-.572,.638),
                  (.337,-.572,.638),(.152,-.572,.638),(-.044,-.572,.638),
                  (-.044,-.572,.467),(.085,-.572,.467))
        branch = ((.085,-.572,.467),(.075,-.567,.406),(-.014,-.541,.325),(0,-.488,.223))
        burner = ((.085,-.572,.467),(.183,-.566,.400),(.182,-.537,.274),
                  (.090,-.492,.184),(-.016,-.455,.180))
        tube('Gas supply into right side of control',[(.754,-.547,.502),*supply[:3]],
             .022,brass,owner)
        tube('Common outlet and burner junction',supply[5:],.014,brass,owner)
        tube('Small pilot gas line',branch,.008,brass,owner)
        tube('Main burner gas line',burner,.013,m['steel'],owner)
        self.flow_mat = material('Blue gas-flow illustration','1cb4df',.04,.32,emission=1)
        self.flow_tracks = (
            self.make_track('Gas inlet',supply[:4],5,.044),
            self.make_track('Gas after the safety seat',supply[3:],7,.074),
            self.make_track('Pilot branch gas',branch,6,.021),
            self.make_track('Main burner branch gas',burner,7,.025),
        )

    def make_track(self, name, points, count, offset):
        positions = tuple(Vector((x,y-offset,z)) for x,y,z in points)
        lengths = [(b-a).length for a,b in zip(positions,positions[1:])]
        markers = [box(name,(0,0,0),(.020,.011,.012),self.flow_mat,self.set,bevel=.004)
                   for _ in range(count)]
        return positions,lengths,sum(lengths),markers

    def animate_track(self, track, frame, strength, visible):
        positions,lengths,total,markers = track
        for i, marker in enumerate(markers):
            distance = total * ((frame * .009 + i / len(markers)) % 1)
            for at, length in enumerate(lengths):
                if distance <= length or at == len(lengths)-1:
                    marker.location = positions[at].lerp(positions[at+1], min(1,distance/length))
                    break
                distance -= length
            marker.scale = (max(.01,strength),)*3
            marker.hide_render = not visible or strength < .02

    def apply(self, frame):
        shot, _ = self.shot(frame)
        e = self.events
        start = self.plan['beats'][3]['frame']
        approach = phase(frame,e['satisfied']+13,e['probe']-2)
        follow = phase(frame,e['probe']-1,e['open']-10)
        pullback = phase(frame,start,e['recheck']-3)
        focus = mix(mix(mix(WIDE,PILOT,approach),PROOF,follow),WIDE,pullback)
        scale = mix(mix(mix(WIDE_SCALE,.66,approach),PROOF_SCALE,follow),WIDE_SCALE,pullback)
        orthographic(self,Vector(focus)+EYE,focus,scale)

        reveal = frame >= e['current'] - 2 and pullback < .17
        show(self.case,not reveal)
        show(self.cutparts,reveal)
        show(self.internals,reveal)
        show(self.gas,False)
        show(self.trace_objects,e['probe']-8 <= frame < e['release'] and pullback == 0)

        flame = 1-phase(frame,e['extinguish'],e['extinguish']+12)
        cooling = phase(frame,e['extinguish']+12,e['release']+13)
        closing = phase(frame,e['release']+3,e['seat']+7)
        head = mix(OPEN_STEM,CLOSED_STEM,closing)
        flow = 1-phase(frame,e['seat']+1,e['seat']+9)
        self.heat_base.scale = (1+.045*math.sin(frame*.36),.87,
                                max(.001,flame*(1+.08*math.sin(frame*.52))))
        self.heat_base.location.z = .218 if flame > .02 else -8
        power(self.probe_hot,.46*(1-cooling))
        power(self.trace,1.5*(1-cooling))
        self.armature.location.x = head
        line(self.spring,[(mix(-.230,head-.021,j/108),-.075+.033*math.cos(j*math.tau/12),
                           -.060+.033*math.sin(j*math.tau/12)) for j in range(109)])

        lighting = 0.
        for base, offset, i in self.burner_jets:
            main = phase(frame,e['ignite']-9+offset,e['ignite']+2+offset)
            main *= 1-phase(frame,e['satisfied']+offset//3,e['satisfied']+10+offset//3)
            flicker = 1 + .08*math.sin(.42*frame+i*.62)
            base.scale = (1,.85,max(.001,main*flicker))
            base.location.z = .199 if main > .02 else -8
            lighting = max(lighting,main)
        self.burner_light.data.energy = 14*lighting

        flows = (flow,flow,flow,flow*lighting)
        for track, amount in zip(self.flow_tracks,flows):
            self.animate_track(track,frame,amount,reveal)
        bpy.context.view_layer.update()
        call = (shot==0 and frame>=3) or (shot==3 and frame>=e['recheck'])
        x,y,z = VALVE
        return {
            'shot':shot,'frame':frame,'flame':flame,'burner':lighting,'call':call,'reveal':reveal,
            'cooling':cooling,'closing':closing,'flow':flow,
            'pilot_flow':flows[2], 'main_flow':flows[3],
            'spring_length':head-.021+.230,'seal_gap':.142-(head+.185),
            'camera':[*focus,scale],
            'points':{'pilot':self.project(PILOT),'burner':self.project(self.chamber),
                      'control':self.project(CONTROL),'probe':self.project((.025,-.495,.265)),
                      'seat':self.project((x+.142,y-.061,z+.034)),
                      'spring':self.project((x+mix(-.230,head-.021,.5),y-.075,z-.06)),
                      'pilot_line':self.project((.017,-.560,.350)),
                      'burner_line':self.project((.178,-.547,.328))}
        }
