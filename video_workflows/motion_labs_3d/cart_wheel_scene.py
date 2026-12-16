"""A rainy store frontage, walk cycle, and a continuous view of one locking wheel."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from checkout_scanner_scene import lettering
from mechanism_batch import phase
from nov29_scene_helpers import Set, Technician, orthographic, show, sun
from world import Mesh, box, cylinder, empty, material, mix, ring, surface, tube


NEAR=(.337,-.68,.127)
FAR_WHEELS=((-NEAR[0],NEAR[1],NEAR[2]),(.337,.29,.127),(-.337,.29,.127))


def rotate(coords,heading):
    return Matrix.Rotation(heading,3,'Z')@Vector(coords)


class CartWheel(Set):
    def __init__(self,plan):
        super().__init__(plan,(.38,.49,.60))
        self.tech=Technician()
        self.light('Cloudy storefront bounce',(-4,-4,6),(0,-3,.8),1280,8,(.76,.86,1))
        self.light('Warm shop windows',(3,3,3),(0,-3,1),920,6,(1,.80,.57))
        sun(self,(.28,-.69,-.62),(.86,.92,1),1.15)
        m,o=self.m,self.set
        self.cart=empty('Whole cart with welded steel basket',o)
        p=self.cart
        self.rim=empty('Rotating wheel at boundary',o,p)
        self.rim.location=NEAR
        self.rim.rotation_mode='QUATERNION'
        wheel=cylinder('Lock wheel rubber tread',(-.046,0,0),(.046,0,0),.126,m['rubber'],o,self.rim,sides=48,bevel=.007)
        wheel.hide_render=False
        tire=empty('Exposed wheel outer tread',o,self.rim)
        tire.rotation_euler.y=math.pi/2
        ring('Remaining rim in cutaway',.095,.125,-.044,.044,m['rubber'],o,tire,segments=64)
        cap=cylinder('Blue cover on lock wheel',(.046,0,0),(.061,0,0),.094,m['blue'],o,self.rim,sides=44,bevel=.006)
        self.front_parts=[wheel,cap]
        self.wheel_pair=[]
        for origin in FAR_WHEELS:
            r=empty('Other wheels keep rolling',o,p)
            r.location=origin
            self.wheel_pair.append(r)
            cylinder('Cart wheel tread',(-.038,0,0),(.038,0,0),.126,m['rubber'],o,r,sides=40,bevel=.008)
            cylinder('Trimmed hub',(-.045,0,0),(.045,0,0),.071,m['steel'],o,r,sides=32,bevel=.007)
            box('Tire witness mark',(.043,0,.093),(.008,.029,.013),m['ivory'],o,r,.002)
        lock_ring=empty('Ring fixed to near wheel',o,self.rim)
        lock_ring.rotation_euler.y=math.pi/2
        ring('Bronze locking ring',.045,.087,.012,.039,m['amber'],o,lock_ring,segments=56)
        for i in range(10):
            a=(i+.5)*math.tau/10
            tooth=box('Locking ridge',(.078*math.cos(a),.078*math.sin(a),.029),
                      (.030,.026,.030),m['amber'],o,lock_ring,.003)
            tooth.rotation_euler.z=a
        self.plunger=empty('Stationary locking pin',o,p)
        xx,yy,zz=NEAR
        cylinder('Bright pin',(.034,0,0),(.034,0,.079),.011,m['chrome'],o,self.plunger,sides=20,bevel=.003)
        box('Solenoid case',(xx-.020,yy,zz+.126),(.072,.078,.053),m['blue'],o,p,.011)
        box('Wheel receiver',(xx+.005,yy+.068,zz+.132),(.038,.055,.042),m['teal'],o,p,.005)
        for ww in (NEAR,*FAR_WHEELS):
            x,y,z=ww
            cylinder('Caster swivel stem',(x,y,z+.05),(x,y,.34),.028,m['steel'],o,p,bevel=.006)
        rails=Mesh()
        for x in (-.31,.31):
            rails.rod((x,-.72,.31),(x,.36,.31),.018,m['steel'])
            rails.rod((x,.32,.31),(x,.53,1.12),.021,m['steel'])
            rails.rod((x,-.73,.31),(x,-.82,.82),.018,m['steel'])
        for y in (-.72,.31):
            rails.rod((-.31,y,.31),(.31,y,.31),.018,m['steel'])
        for y in (-.85,.37):
            rails.rod((-.36,y,1.126),(.36,y,1.126),.016,m['chrome'])
            for ix in range(-8,9):
                x=ix*.040
                rails.rod((x,y*.79,.746),(x,y,1.126),.0065,m['steel'],sides=7)
        for x in (-.36,.36):
            rails.rod((x,-.85,1.126),(x,.39,1.126),.016,m['chrome'])
            for j in range(24):
                y=-.82+j*.050
                rails.rod((x*.85,y*.81,.746),(x,y,1.126),.0065,m['steel'],sides=7)
            for j in range(4):
                s=.23+j*.21
                x0=x*mix(.85,1,s)
                rails.rod((x0,mix(-.68,-.85,s),mix(.746,1.126,s)),(x0,mix(.28,.37,s),mix(.746,1.126,s)),
                          .0064,m['steel'],sides=7)
        rails.object('Cart basket and frame',o,p)
        box('Basket floor',(0,-.20,.741),(.62,.93,.022),m['steel'],o,p,.008)
        cylinder('Blue handle at grip height',(-.335,.53,1.13),(.335,.53,1.13),.028,m['blue'],o,p,sides=28,bevel=.006)
        self.bags=[]
        for i in range(2):
            bag=empty('Paper grocery bag',o)
            self.make_bag(bag,i)
            self.bags.append(bag)
        self.build_exterior()
        self.pad=[]
        pivot=self.boundary()
        self.line_y=pivot.y
        for y in (-12,12):
            edge=self.line_y+(.045 if y>0 else -.045)
            self.pad.append(box('Cut edge of sidewalk at boundary',(2.0,(edge+y)/2,-.072),
                                (13,abs(y-edge),.14),m['pale'],o,bevel=.002))
        self.cap=box('Unbroken top of pavement over wire',(2,self.line_y,-.011),(13,.094,.023),m['pale'],o,bevel=0)
        self.wiremat=material('Buried copper boundary wire','a5ecfb',.24,.42,emission=.7)
        self.wire=cylinder('Signal cable below pavement',(-4,self.line_y,-.018),(8,self.line_y,-.018),.008,
                           self.wiremat,o,sides=16)
        self.pulse=material('Receiver activity','40daee',.24,.26,emission=.6)
        box('Receiver activity indicator',(xx+.028,yy+.065,zz+.148),(.013,.037,.012),self.pulse,o,p,.002)
        rng=random.Random(29)
        rainmat=material('Far rain streaks','a7c4d5',.25,.36,emission=.13)
        self.rain=[]
        for i in range(59):
            drop=box('Wind-angled rain streak',(0,0,0),(.002,.003,.054),rainmat,o,bevel=0)
            drop.rotation_euler.y=-.17
            self.rain.append((drop,rng.uniform(-3,4.8),rng.uniform(-9,1.5),rng.random()))

    def make_bag(self,bag,variation):
        m,o=self.m,self.set
        lower=[(-.125,-.085,0),(.125,-.085,0),(.125,.085,0),(-.125,.085,0)]
        upper=[(-.141,-.098,.27),(.141,-.098,.27),(.141,.098,.27),(-.141,.098,.27)]
        surface('Folded brown paper walls',lower+upper,[(0,3,2,1),*( (i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4))],
                m['brown'],o,bag)
        for y in (-.071,.071):
            tube('Paper bag handle',[(-.065,y,.245),(-.051,y,.327),(0,y,.357),(.051,y,.327),(.065,y,.245)],
                 .010,m['cream'],o,bag)
        box('Box of groceries',(-.047,-.018,.190),(.093,.104,.255),m['green'] if variation else m['red'],o,bag,.013)
        cylinder('Tall bottle',(.054,.018,.10),(.054,.018,.302),.035,m['blue'],o,bag,bevel=.008)
        cylinder('Bottle cap',(.054,.018,.296),(.054,.018,.317),.022,m['amber'],o,bag,bevel=.003)

    def build_exterior(self):
        m,o=self.m,self.set
        box('Ground under concrete',(0,-4,-.247),(58,56,.19),m['flat'],o)
        box('Wet vehicle lane',(5.45,-4,-.067),(6.0,30,.146),m['flat'],o,bevel=.005)
        box('Sidewalk edge seam',(2.42,-4,.003),(.035,28,.010),m['steel'],o,bevel=.001)
        box('Store wall',(-3.55,-1.2,2.14),(.49,22,4.35),m['cream'],o,bevel=.048)
        for y in (-6.4,-4.75,-3.1,-1.45,.20,1.85):
            box('Storefront glass',(-3.278,y,1.78),(.065,1.31,2.25),m['teal'],o,bevel=.028)
            box('Light reflecting on glass',(-3.236,y,2.71),(.021,1.18,.082),m['ivory'],o,bevel=.005)
        box('Deep color canopy',(-2.95,-1.1,3.27),(1.48,18,.28),m['teal'],o,bevel=.036)
        for y in (-7.1,-1.0,2.9):
            cylinder('Amber protective bollard',(-1.7,y,.005),(-1.7,y,.84),.073,m['amber'],o,bevel=.015)
        for y in (-8.5,-5.1,-1.7,1.7):
            box('Pickup lane marking',(3.65,y,.006),(2.55,.08,.008),m['ivory'],o,bevel=0)
        car=empty('Parked curbside pickup car',o)
        car.location=(3.15,-6.9,0)
        box('Blue car rounded chassis',(0,0,.59),(1.75,3.92,.70),m['teal'],o,car,.20)
        box('Car roof silhouette',(0,-.09,1.07),(1.60,2.13,.69),m['teal'],o,car,.25)
        box('Side glass',(-.798,-.12,1.17),(.047,1.55,.32),m['dark'],o,car,.036)
        box('Side glass',(.798,-.12,1.17),(.047,1.55,.32),m['dark'],o,car,.036)
        box('Car rear glass',(0,1.04,1.16),(1.38,.066,.35),m['dark'],o,car,.050)
        for x in (-.765,.765):
            for y in (-1.23,1.22):
                cylinder('Car tire',(x-.11,y,.328),(x+.11,y,.328),.325,m['rubber'],o,car,sides=42,bevel=.028)
            box('Rear lamp',(x,1.93,.704),(.22,.065,.17),m['red'],o,car,.027)
        box('Curbside pickup sign',(2.28,-8.27,1.32),(.60,.070,.27),m['blue'],o,bevel=.020)
        cylinder('Pickup post',(2.28,-8.27,0),(2.28,-8.27,1.27),.043,m['steel'],o,sides=24)
        lettering('Pickup marker','PICKUP',(2.28,-8.31,1.32),.106,m['ivory'],o)

    def approach(self,u):
        heading=.52*phase(u,.52,1)
        return Vector((.07+.96*phase(u,.38,1),1.38-5.35*u,0)),heading

    def boundary(self):
        root,heading=self.approach(1)
        return root+rotate(NEAR,heading)

    def state(self,frame,shot,u):
        pivot=self.boundary()
        if shot==0:
            root,heading=self.approach(.72*u)
            return root,heading,.0,.0,.0,3.85*u
        if shot==1:
            stop=self.events['stop']
            pre=self.plan['beats'][1]['frame']
            advance=.72+.28*phase(frame,pre,stop+1)
            turn=phase(frame,stop+1,stop+23)
            catch=phase(frame,self.events['reach']-9,self.events['reach']+8)
            lock=phase(frame,stop-5,stop+3)
            if frame<=stop:
                root,heading=self.approach(advance)
            else:
                heading=.52+.54*turn
                root=pivot-rotate(NEAR,heading)
            return root,heading,lock,turn,catch,3.85+1.13*phase(frame,pre,stop)
        if shot==2:
            touch=self.events['lock']
            p0=self.events['pin']-18
            slide=phase(frame,p0,touch)
            turn=phase(frame,touch,touch+31)
            heading=.52+.27*turn
            before=Vector((-.15,.37,0))*(1-slide)
            root=pivot-rotate(NEAR,heading)+before
            lock=phase(frame,self.events['pin']-3,touch)
            return root,heading,lock,.52*turn,0.,5.10-.45*(1-slide)
        heading=1.06
        return pivot-rotate(NEAR,heading),heading,1.,1.,1.,5.10

    def apply(self,frame):
        shot,u=self.shot(frame)
        root,heading,jam,turn,catch,distance=self.state(frame,shot,u)
        self.cart.location=root
        self.cart.rotation_euler.z=heading
        # Index the visible gap at the seated point. The lock wheel freezes there.
        angle=(distance-5.10)/.126
        if shot==1 and frame>=self.events['stop']:
            angle=0
        self.rim.rotation_quaternion=Matrix.Rotation(angle,3,'X').to_quaternion()
        self.plunger.location=Vector(NEAR)+Vector((0,0,mix(.120,.058,jam)))
        for i,wheel in enumerate(self.wheel_pair):
            wheel.rotation_euler.x=(distance+.33*turn*(1+i*.18))/.126
        show(self.front_parts,shot!=2)
        self.cap.hide_render=shot==2
        self.wire.hide_render=shot!=2
        for i,(drop,x,y,p) in enumerate(self.rain):
            drop.location=(x+.15*math.sin(p+frame*.12),y,.10+3.2*((p-frame*.023)%1))
            drop.hide_render=shot==2
        bpy.context.view_layer.update()
        walk=shot==3 and u>.36
        forward=rotate((0,-1,0),heading)
        reach_in=phase(frame,self.events['reach']-64,self.events['reach']-12) if shot==1 else 0.
        tech=root-forward*mix(.86,.64,reach_in)
        lift=phase(u,.12,.42) if shot==3 else 0.
        walk_fraction=phase(u,.38,.98) if walk else 0.
        car=Vector((2.03,-5.13,0))
        feet=tech.lerp(car,walk_fraction)
        direction=math.atan2(car.x-tech.x,-(car.y-tech.y))
        tech_heading=mix(heading,direction,phase(u,.32,.63)) if shot==3 else heading
        travel=walk_fraction*(car-tech).length if shot==3 else distance
        self.tech.pose(feet,tech_heading,travel if shot in (0,3) or shot==1 and jam<.98 else None)
        self.tech.look(root+Vector((0,-.18,1.0)))
        handle,contacts=[],[]
        for i,bag in enumerate(self.bags):
            x=(-.151,.151)[i]
            b0=self.cart.matrix_world@Vector((x,-.16+i*.34,.755))
            carried=feet+rotate((x*1.47,-.24,.66),tech_heading)
            bag.location=b0.lerp(carried,lift)
            tip=-.54*turn*(1-catch) if i==1 and shot==1 else 0.
            bag.rotation_euler=(tip,0,mix(heading,tech_heading,lift))
        bpy.context.view_layer.update()
        for side,i in (('R',0),('L',1)):
            hand=self.cart.matrix_world@Vector(((-.225,.225)[i],.53,1.13))
            bag_top=self.bags[i].matrix_world@Vector((0,0,.335))
            grab=phase(frame,self.events['reach']-34,self.events['reach']+2) if shot==1 and i==1 else lift
            contact=hand.lerp(bag_top,grab)
            if shot==3:
                contact=bag_top if lift>.35 else contact
            wrist=contact+rotate(((-.036,.036)[i],.078,.030),tech_heading)
            actual=self.tech.grip(side,wrist,contact,rotate((1,0,0),tech_heading))
            handle.append(self.project(contact))
            contacts.append(round((actual-wrist).length,5))
        pivot=self.boundary()
        at=self.cart.matrix_world@Vector(NEAR)
        if shot==2:
            target=pivot+Vector((-.018,.19,.023))
            orthographic(self,pivot+Vector((1.70,.88,.78)),target,1.02)
        elif shot==3:
            target=root.lerp(car,.43)+Vector((.04,.14,.84))
            orthographic(self,target+Vector((1.80,6.3,3.3)),target,5.62)
        elif shot==0:
            wide=1-phase(u,.22,.78)
            local=root+Vector((.05,.15,.90))
            target=local.lerp(root.lerp(Vector((3.1,-6.45,0)),.32)+Vector((0,0,.75)),wide)
            orthographic(self,target+Vector((3.7,-8.0,4.25)),target,mix(4.34,6.72,wide))
        else:
            target=root+Vector((-.06,.24,.92))
            orthographic(self,target+Vector((4.5,1.25,2.75)),target,4.18)
        bpy.context.view_layer.update()
        self.wiremat.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=.25+.65*phase(frame,self.events['wire'],self.events['pin'])
        return {'shot':shot,'points':{'hub':self.project(at),'buried':self.project((at.x,self.line_y,-.018)),
                                     'pin':self.project(self.cart.matrix_world@Vector((NEAR[0]+.034,NEAR[1],NEAR[2]+mix(.120,.058,jam))))},
                'jam':jam,'wheel_angle':angle,'turn':turn,'grip_error':max(contacts)}
