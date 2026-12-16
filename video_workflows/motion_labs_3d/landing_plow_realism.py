"""Perspective cameras and location detail for the Pilatus-style revisions."""
import math
import random

import bpy
from mathutils import Vector

from environment_lighting import daylight, rectangular_source, screen_indirect
from jet_bridge_scene import DOOR_LEFT, DOOR_RIGHT, skin_at
from landing_plow import JET, PLOW
from mechanism_batch import phase
from snowplow_scene import COVER_Y, SnowplowTripEdge
from thrust_reverser_scene import ENGINE_PIVOT, ThrustReverser
from world import Mesh, box, group, material, mix, surface, tube


def aimed_camera(stage,focus,direction,distance,lens):
    eye=focus+direction.normalized()*distance
    stage.view(eye,focus,lens)
    return [list(focus),list(eye),lens]


def grass_tuft(mesh,x,y,z,height,rng,mat):
    a=rng.uniform(0,math.tau)
    d=.027+.06*rng.random()
    dx,dy=d*math.cos(a),d*math.sin(a)
    mesh.face(((x-dx,y-dy,z),(x+dx,y+dy,z),
               (x+height*.30,y+height*.16,z+height)),mat)


def shell_patch(name,coords,mat,owner,parent):
    return surface(name,coords,[tuple(range(len(coords)))],mat,owner,parent)


def sky_haze(stage,*,overcast):
    tree=stage.scene.world.node_tree
    nodes,links=tree.nodes,tree.links
    background=nodes.get('Background')
    physical_sky=background.inputs['Color'].links[0].from_socket
    direction=nodes.new('ShaderNodeTexCoord').outputs['Normal']
    axis=nodes.new('ShaderNodeSeparateXYZ')
    elevation=nodes.new('ShaderNodeMath')
    elevation.operation='ABSOLUTE'
    links.new(direction,axis.inputs[0])
    links.new(axis.outputs['Z'],elevation.inputs[0])
    sky=nodes.new('ShaderNodeValToRGB')
    sky.color_ramp.elements[0].position=.012
    sky.color_ramp.elements[0].color=(.55,.63,.68,1) if overcast else (.44,.59,.69,1)
    sky.color_ramp.elements[1].position=.39
    sky.color_ramp.elements[1].color=(.36,.42,.49,1) if overcast else (.14,.31,.53,1)
    links.new(elevation.outputs[0],sky.inputs[0])
    cloud=nodes.new('ShaderNodeTexNoise')
    cloud.inputs['Scale'].default_value=7.2 if overcast else 10.0
    cloud.inputs['Detail'].default_value=2.7
    links.new(direction,cloud.inputs['Vector'])
    haze=nodes.new('ShaderNodeValToRGB')
    haze.color_ramp.elements[0].position=.52
    haze.color_ramp.elements[0].color=(0,0,0,1)
    haze.color_ramp.elements[1].position=.73
    haze.color_ramp.elements[1].color=(.65,.65,.65,1) if overcast else (.51,.51,.51,1)
    links.new(cloud.outputs['Fac'],haze.inputs[0])
    haze_sky=nodes.new('ShaderNodeMixRGB')
    haze_sky.inputs[2].default_value=(.68,.71,.75,1)
    links.new(haze.outputs[0],haze_sky.inputs[0])
    links.new(sky.outputs[0],haze_sky.inputs[1])
    blend=nodes.new('ShaderNodeMixRGB')
    blend.inputs[0].default_value=.83 if overcast else .66
    links.new(physical_sky,blend.inputs[1])
    links.new(haze_sky.outputs[0],blend.inputs[2])
    links.new(blend.outputs[0],background.inputs['Color'])


class RunwayRealism(ThrustReverser):
    def __init__(self,plan):
        super().__init__(plan)
        self.scene.view_settings.exposure=.21
        screen_indirect(self.scene,bounce_distance=4)
        bpy.data.objects['Low afternoon sun'].hide_render=True
        daylight(self,azimuth_degrees=-115,elevation_degrees=34,
                 sun_energy=2.45,sky_strength=.76,sun_color=(1,.91,.77),angular_degrees=1.1)
        sky_haze(self,overcast=False)
        bounce=rectangular_source(self,'Pavement bounce below the wing',(-3,-8,.62),ENGINE_PIVOT,
                                  energy=625,width=7.2,height=4.1,color=(.79,.86,1))
        bounce.parent=self.body
        self.airframe_detail(group('Airframe panel and wing detail'))

    def runway(self,owner,m):
        super().runway(owner,m)
        rng=random.Random(291328)
        grass=[material('Runway verge '+name,color,.02,.81) for name,color in
               (('green','556f39'),('late autumn','848d49'),('straw','a0925e'))]
        asphalt=[material('Rubber and surface wear '+str(i),color,.035,.8) for i,color in
                 enumerate(('343b40','42494b','555857'))]
        gravel=material('Runway verge limestone chips','777569',.06,.83)
        fixtures=material('Runway edge marker lenses','e9ffff',.12,.37,emission=.38)
        trim=Mesh()
        for x in range(-1660,395,8):
            for y in (-21.61,21.61):
                trim.box((x,y,.082),(.09,.10,.08),m['dim'])
                trim.box((x,y,.164),(.060,.061,.049),fixtures)
            trim.box((x,0,-.004),(.014,21.4,.007),asphalt[0])
        for _ in range(950):
            x=rng.uniform(-1645,395)
            y=rng.choice((-1,1))*rng.uniform(.75,2.42)
            w=rng.uniform(.018,.16)
            length=rng.uniform(.85,6.3)
            trim.face(((x,y-w,.013),(x+length,y-w*.59,.013),
                       (x+length*.94,y+w*.29,.013),(x+.13,y+w,.013)),rng.choice(asphalt))
        for _ in range(1600):
            x=rng.uniform(-1660,412)
            y=rng.choice((-1,1))*rng.uniform(21.67,48.5)
            h=rng.uniform(.11,.47)
            for k in range(rng.randint(3,6)):
                grass_tuft(trim,x+rng.uniform(-.32,.32),y+rng.uniform(-.16,.16),
                           -.058,h*rng.uniform(.6,1.3),rng,rng.choice(grass))
            if rng.random()<.45:
                trim.box((x,y,-.058),(.12,.086,.043),gravel)
        trim.object('Pavement wear, inset lights, and runway verges',owner)

        # A background across the entire usable runway keeps parallax coherent.
        box('Distant service lane',(-625,64,-.044),(2070,9,.062),asphalt[1],owner,bevel=0)
        buildings=Mesh()
        for i in range(28):
            x=300-i*65-rng.random()*20
            y=rng.uniform(79,153)
            w,h=rng.uniform(8,28),rng.uniform(3,9.5)
            buildings.box((x,y,h/2),(w,5+3*rng.random(),h/2),m['pale'] if i%4 else m['dim'])
            buildings.box((x,y-5.2,h*.48),(w*.8,.09,h*.21),m['glass'])
            buildings.box((x,y,h+.06),(w*1.015,5.6,.087),m['dim'])
            for j in range(7):
                buildings.box((x+w*(j-3)/4,y-5.4,h*.4),(.05,.055,h*.18),m['rim'])
        buildings.object('Airport service buildings, glazing and roofs',owner)
        banks=Mesh()
        ridge_mats=[material('Airport background ridge '+str(i),c,0,.92,emission=e) for i,c,e in
                    ((0,'536847',.018),(1,'69808a',.083),(2,'8fa1a6',.125))]
        for i in range(3):
            y=132+i*115
            points=[(x,y+4*math.sin(x*.014+i),
                     7+i*12+(4+i*3)*math.sin(x*.017+i)+4*math.sin(x*.035+i*2))
                    for x in range(-1810,557,17)]
            for a,b in zip(points,points[1:]):
                banks.face(((a[0],a[1],-.4),(b[0],b[1],-.4),b,a),ridge_mats[i])
        banks.object('Low ground and hazy airport horizon',owner)

    def airframe_detail(self,owner):
        plane=self.body
        alloy=material('Satin aircraft alloy trim','9bb2be',.69,.28)
        edge=material('Aircraft gray hinge and seam','657681',.38,.31)
        light=material('Aircraft winglet enamel','234c70',.18,.36)
        pane=material('Dark blue-gray pressurized cabin glazing','273b4c',.38,.19)
        lwing=material('Polished stabilizer leading edge','b7c7cd',.64,.29)
        frame=Mesh()
        for obj in plane.children:
            if obj.name.startswith('Passenger window'):
                obj.hide_render=True
        for i in range(31):
            x=-8.08+i*.58
            if DOOR_LEFT-.22<x<DOOR_RIGHT+.22:
                continue
            for side in (-1,1):
                position=lambda a: a if side<0 else math.pi-a
                outline=[(x+.146*math.cos(j*math.tau/22),
                          position(.295+.116*math.sin(j*math.tau/22))) for j in range(22)]
                glass=[(x+.116*math.cos(j*math.tau/22),
                        position(.295+.088*math.sin(j*math.tau/22))) for j in range(22)]
                frame.face([skin_at(px,a,.019) for px,a in outline],alloy)
                frame.face([skin_at(px,a,.023) for px,a in glass],pane)
        frame.object('Window glazing and pressed silver surrounds',owner,plane)
        for side in (-1,1):
            winglet=surface('Raked winglet',[(4.64,15.25*side,3.39),(6.03,15.33*side,3.42),
                                          (6.92,15.66*side,5.09),(6.33,15.68*side,5.18)],
                            [(0,1,2,3)],light,owner,plane)
            winglet.modifiers.new('Shaped winglet thickness','SOLIDIFY').thickness=.071
            tube('Polished wing leading edge', [(-2.1,1.3*side,2.639),(-.37,5.85*side,2.810),
                                                (3.85,13.5*side,3.166),(4.54,15.4*side,3.421)],
                 .039,lwing,owner,plane)
            tube('Trailing flap gap',[(4.12,2.0*side,2.738),(4.48,5.85*side,2.955),
                                      (5.76,12.58*side,3.222)],.017,edge,owner,plane)
            for k in (3.12,4.8,6.45):
                box('Flap track faring',(3.94+.22*k,k*side,2.64+.038*k),(.99,.22,.23),
                    alloy,owner,plane,.105)

    def place_camera(self,frame,close,wide_focus,close_focus,wide_direction,close_direction):
        wide_focus.z=4.1
        wide=Vector((-.50,-1,.010))
        side=Vector((-.15,-1,.115))
        focus=wide_focus.lerp(close_focus,close)
        aimed_camera(self,focus,wide.lerp(side,close),mix(72.0,10.8,close),mix(35.5,35.0,close))


class WinterStreetRealism(SnowplowTripEdge):
    def __init__(self,plan):
        super().__init__(plan)
        self.scene.view_settings.exposure=.19
        screen_indirect(self.scene,bounce_distance=2.8)
        bpy.data.objects['Scene daylight'].hide_render=True
        daylight(self,azimuth_degrees=-46,elevation_degrees=31,sun_energy=1.16,sky_strength=.80,
                 sun_color=(1,.93,.87),angular_degrees=11)
        sky_haze(self,overcast=True)
        fill=rectangular_source(self,'Cold sky reflected from the snowy shoulder',(.4,-5.7,.2),
                                (2.2,-.7,1.4),energy=275,width=6.8,height=3.7,color=(.76,.89,1))
        fill.parent=self.truck
        self.truck_detail(group('Cab details and working hardware'))
        self.flakes=self.snow_clumps(group('Small clumps breaking away from the bottom of the blade'))

    def street(self,owner,m):
        super().street(owner,m)
        bpy.data.objects['Winter houses'].hide_render=True
        rng=random.Random(4013)
        siding=[material('Painted house siding '+str(i),c,.02,.72,('a19a94',c,11,.045))
                for i,c in enumerate(('9caa9e','cbc0aa','8eabae','a89082'))]
        border=material('Wood casing and fascia','e1dfd5',.05,.57)
        roof=material('Weathered shingles','4b5058',.04,.82,('383d40','5a676c',19,.14))
        iron=material('Worn asphalt and dark slush','595e63',.13,.52,('454c52','6a7170',9,.19))
        exterior=Mesh()
        snow_drifts=Mesh()
        for i in range(13):
            x,y=-48+i*8.3+rng.uniform(-.65,.65),11.9+rng.uniform(-1.1,4.3)
            w=2.55+rng.random()*.59
            depth=2.80+rng.random()*.65
            wall_h=2.92+rng.random()*.54
            wall=siding[i%len(siding)]
            exterior.box((x,y,wall_h/2),(w,depth,wall_h/2),wall)
            exterior.box((x,y-depth-.015,.29),(w,.053,.31),m['steel'])
            exterior.box((x+.42,y-depth-.059,1.21),(.456,.075,1.05),m['wood'])
            exterior.box((x+.42,y-depth-.128,2.29),(.52,.09,.075),border)
            exterior.box((x+.42,y-depth-.39,.08),(.68,.345,.086),m['steel'])
            for j in range(9):
                exterior.box((x,y-depth-.018,.73+j*(wall_h-.58)/10),
                             (w,.022,.012),wall)
            for offset in (-1.35,1.48):
                exterior.box((x+offset,y-depth-.057,1.81),(.49,.071,.63),border)
                exterior.box((x+offset,y-depth-.138,1.81),(.42,.018,.56),m['glass'])
                exterior.box((x+offset,y-depth-.156,1.8),(.040,.028,.58),border)
                exterior.box((x+offset,y-depth-.153,1.76),(.426,.026,.033),border)
            crest=wall_h+1.3+rng.random()*.47
            for side in (-1,1):
                ridge=((x-w-.22,y,crest),(x+w+.22,y,crest),
                       (x+w+.22,y+side*(depth+.23),wall_h),(x-w-.22,y+side*(depth+.23),wall_h))
                exterior.face(ridge,roof)
                exterior.face([(a,b,c+.067) for a,b,c in ridge],m['snow'])
                exterior.rod(ridge[-2],ridge[-1],.061,border,sides=7)
                x_end=x+side*w
                exterior.face(((x_end,y-depth,wall_h),(x_end,y+depth,wall_h),
                               (x_end,y,crest-.06)),wall)
            if i%3!=1:
                exterior.box((x-.96,y+.67,crest-.11),(.241,.25,.67),m['brick'])
                exterior.box((x-.96,y+.67,crest+.57),(.27,.276,.055),m['snow'])
        exterior.object('Street elevation with individually detailed houses',owner)

        for side in (-1,1):
            vertices=[] 
            for i in range(391):
                x=-57+i*.3
                z=.17+.051*math.sin(i*.162)+.038*math.cos(i*.432)+.024*math.sin(i*.793)
                wave=.134*math.sin(i*.114)+.087*math.sin(i*.347)
                vertices.extend((x,side*(y+wave*factor),z*f) for y,f,factor in (
                    (5.36,.015,1.0),(5.59,.30,.9),(5.77,.89,.64),
                    (5.99,1.0,.5),(6.26,.72,.33),(6.55,.31,.12),(6.8,.16,0)))
            faces=[(7*i+j,7*(i+1)+j,7*(i+1)+j+1,7*i+j+1) for i in range(390) for j in range(6)]
            drift=surface('Connected roadside snow windrow',vertices,faces,m['snow'],owner)
            for face in drift.data.polygons:
                face.use_smooth=True
            for _ in range(280):
                x=rng.uniform(-53,53)
                y=side*rng.uniform(2.05,5.55)
                w,l=rng.uniform(.018,.09),rng.uniform(.10,.33)
                snow_drifts.face(tuple((x+l*math.cos(i*math.tau/7)*rng.uniform(.72,1.2),
                                        y+w*math.sin(i*math.tau/7),.008) for i in range(7)),
                                 m['softsnow'] if rng.random()<.37 else iron)
        snow_drifts.object('Uneven road windrows and traces of slush',owner)

    def truck_detail(self,owner):
        vehicle=self.truck
        chrome=material('Stamped bright truck trim','b5bcc2',.64,.29)
        dark=material('Cab glass seals and dark tread','25313a',.13,.52)
        decal=material('White heavy-truck reflective tape','d1d7cf',.14,.35)
        tail=material('Rear marker light lenses','a9331e',.21,.28,emission=.27)
        glass=material('Truck windshield blue-gray laminated glass','355b6b',.36,.18)
        salt=material('Dried road salt spray','a89d82',.07,.73,('777d79','b3ab92',19,.13))
        original=tuple(vehicle.children)
        for object_ in original:
            if object_.name.startswith(('Wide front windshield','Cab side glass')):
                object_.hide_render=True
        for s in (-1,1):
            y=s*1.096
            locs=((.73,y,2.21),(1.73,y,2.21),(1.62,y,2.70),(.77,y,2.70))
            shell_patch('Sloped driver window',locs,glass,owner,vehicle)
            tube('Molded driver window seal',[*locs,locs[0]],.027,dark,owner,vehicle)
            tube('Door panel break',[(.67,y,2.73),(.60,y,1.59),(.65,y,1.18),(1.57,y,1.18),
                                    (1.75,y,2.14)],.011,dark,owner,vehicle)
            box('Polished door handle',(.83,y+s*.026,1.97),(.186,.057,.045),chrome,owner,vehicle,.012)
            box('Rear fender mud guard',(-2.49,s*.997,.29),(.063,.35,.49),dark,owner,vehicle,.019)
            box('Bed rear marker',(-3.328,s*.87,1.06),(.052,.29,.14),tail,owner,vehicle,.02)
            for i in range(8):
                x=-3.18+.385*i
                box('White reflective stripe',(x,s*1.139,1.15),(.201,.012,.052),decal,owner,vehicle,.002)
            box('Salt-marked lower cab sill',(1.05,s*1.092,1.07),(1.04,.023,.27),salt,owner,vehicle,.016)
            tube('Cab windshield wiper',[(1.93,s*.37,2.221),(1.912,s*.61,2.315)],
                 .017,dark,owner,vehicle)
        points=((1.859,-.90,2.20),(1.859,.90,2.20),(1.842,.822,2.694),(1.842,-.822,2.694))
        shell_patch('Windshield laminate',points,glass,owner,vehicle)
        tube('Windshield edge seal',[*points,points[0]],.034,dark,owner,vehicle)
        for j in range(3):
            box('Lower grille intake slit',(3.085,0,.987+j*.084),(.042,.81,.032),dark,owner,vehicle,.012)
        for s in (-1,1):
            for j in range(5):
                box('Moldboard reinforcing rib',(4.193,s*(.21+j*.265),.748),(.073,.036,.464),
                    chrome,owner,vehicle,.01)

    def snow_clumps(self,owner):
        rng=random.Random(4189)
        snow=material('Moving granular snow clumps','dae9f4',.04,.71,
                      ('bfd1d8','f0f3f4',14,.09))
        vertices=[(0,0,-1),(.82,0,0),(0,.85,.08),(-.86,.07,.03),(0,-.81,.08),
                  (.03,.01,.72)]
        faces=[(0,2,1),(0,3,2),(0,4,3),(0,1,4),(5,1,2),(5,2,3),(5,3,4),(5,4,1)]
        first=surface('Rolling snow clump',vertices,faces,snow,owner,self.truck)
        items=[]
        for i in range(30):
            obj=first if i==0 else bpy.data.objects.new('Rolling snow clump',first.data)
            if i:
                owner.objects.link(obj)
                obj.parent=self.truck
            d=rng.uniform(.023,.066)
            obj.scale=(d*1.22,d,d*.82)
            items.append((obj,rng.uniform(-1.31,1.34),rng.random(),rng.uniform(.72,1.3)))
        return items

    def apply(self,frame):
        info=super().apply(frame)
        for obj,y,seed,speed in self.flakes:
            t=(frame*.047*speed+seed)%1
            obj.location=(4.41+.37*t,y+.10*t,
                          .048+.17*math.sin(math.pi*t)*(.6+.37*speed))
            obj.rotation_euler.y=t*5+seed
            obj.hide_render=info['zoom']>.64 and y<-.62
        return info

    def place_camera(self,frame,zoom,tracking,focus,direction,scale):
        e=self.e
        settle=phase(frame,e['hits']-40,e['hits']-19)
        side_focus=Vector((mix(-.29,.15,settle),-1.17,.46))
        wide_focus=Vector((self.truck.location.x+.98,-.12,1.56))
        wide=Vector((.58,-1,.048))
        side=Vector((-.048,-1,.226))
        point=side_focus if zoom==1 else wide_focus.lerp(side_focus,zoom)
        view=side if zoom==1 else wide.lerp(side,zoom)
        return aimed_camera(self,point,view,mix(18.4,mix(4.9,4.27,settle),zoom),mix(32.0,34.0,zoom))


STAGES={JET:RunwayRealism,PLOW:WinterStreetRealism}
