"""One vibrating platform, two joints, and a registered view through the ramps."""
import math

import bpy
from mathutils import Matrix, Vector

from checkout_scanner_scene import lettering
from continuous_mechanism_scene import sector
from mechanism_batch import phase
from nov29_scene_helpers import Set, Technician, orthographic, power, show, sun
from world import Mesh, box, cylinder, empty, material, mix, ring, surface, tube


CAMS=6
CAM_HEIGHT=.031
PITCH=.066
INNER=.085
OUTER=.209

def washer_profile(name,z_inner,z_outer,color,owner,parent):
    """Use coincident ramp faces at rest for the fixed and moving washer."""
    verts,faces=[],[]
    subdivisions=14
    for tooth in range(CAMS):
        for i in range(subdivisions+1):
            u=i/subdivisions
            a=(tooth+u)*math.tau/CAMS
            point=len(verts)
            for radius,z in ((INNER,z_inner(u)),(OUTER,z_inner(u)),(OUTER,z_outer(u)),(INNER,z_outer(u))):
                verts.append((radius*math.cos(a),radius*math.sin(a),z))
            if i<subdivisions:
                faces.extend((point+j,point+4+j,point+4+(j+1)%4,point+(j+1)%4) for j in range(4))
            if i==0:
                faces.append((point+3,point+2,point+1,point))
            elif i==subdivisions:
                faces.append((point,point+1,point+2,point+3))
    return surface(name,verts,faces,color,owner,parent)


class WedgeBolt(Set):
    def __init__(self,plan):
        super().__init__(plan,(.34,.47,.59))
        self.tech=Technician()
        self.light('Warm workbench key',(-1.9,-2.0,3.8),(0,0,1.0),680,3.7,(1,.84,.65))
        self.light('North-facing shop window',(3.3,.58,3.0),(0,0,1.02),770,5.2,(.69,.87,1))
        self.light('Specular light on revealed washers',(.55,-1.6,2.3),(.57,0,1.22),140,1.1,(1,.89,.73))
        sun(self,(-.45,.30,-.85),(1,.88,.68),.92)
        m,o=self.m,self.set
        floor=material('Concrete under technician','687175',.08,.68,('555b64','78858b',9,.14))
        ply=material('Varnished birch shop bench','a98152',.09,.55,('926336','d3a066',10,.10))
        box('Workshop floor',(0,0,-.085),(14,16,.17),floor,o,bevel=.017)
        box('Painted workshop wall',(0,2.0,1.58),(8,.28,3.20),m['pale'],o,bevel=.018)
        box('Blue workshop window',(1.15,1.835,2.27),(2.21,.058,1.13),m['blue'],o,bevel=.025)
        for x in (.10,1.14,2.20):
            box('Metal window mullion',(x,1.79,2.26),(.062,.061,1.15),m['steel'],o,bevel=.009)
        box('Wood workbench',(0,.03,.76),(3.61,1.48,.113),ply,o,bevel=.059)
        for x in (-1.54,1.54):
            for y in (-.61,.63):
                box('Steel legs under the bench',(x,y,.36),(.11,.11,.72),m['dark'],o,bevel=.021)
        self.platform=empty('Same transverse vibration platform',o)
        box('Blue shaker base',(0,0,.876),(2.49,1.01,.125),m['blue'],o,self.platform,.042)
        box('Machined shaker top',(0,0,.950),(2.48,1.01,.072),m['steel'],o,self.platform,.018)
        self.mounts=[self.mount(x,i) for i,x in enumerate((-.62,.62))]
        box('Shaker control panel',(-1.02,-.51,.933),(.39,.074,.133),m['dark'],o,bevel=.012)
        self.state_lamp=material('Shaker running pilot','78c989',.16,.32,emission=.25)
        box('Shaker run control',(-1.02,-.555,.94),(.09,.018,.047),self.state_lamp,o,bevel=.005)
        self.tool=empty('Technician holding a socket handle',o)
        cylinder('Socket nose',(0,0,-.075),(0,0,.009),.124,m['steel'],o,self.tool,sides=20,bevel=.010)
        tube('Ratchet handle',[(0,0,0),(-.12,-.105,.004),(-.39,-.33,.020)],.031,m['chrome'],o,self.tool)
        tube('Blue rubber handle', [(-.22,-.193,.01),(-.425,-.36,.020)],.040,m['teal'],o,self.tool)

    def mount(self,x,index):
        m,o=self.m,self.set
        mount=empty('Identical mounted equipment',o,self.platform)
        mount.location.x=x
        plate=[]
        plate.append(box('Rear half of clamp foot',(0,.166,1.147),(.78,.272,.194),m['teal'],o,mount,.026))
        cover=box('Front half of clamp foot',(0,-.165,1.147),(.78,.326,.194),m['teal'],o,mount,.025)
        cylinder('Mounted equipment barrel',(0,.25,1.453),(0,.59,1.453),.283,m['dark'],o,mount,bevel=.043)
        cylinder('Painted motor cap',(0,.222,1.453),(0,.250,1.453),.281,m['blue'],o,mount,bevel=.030)
        ribs=Mesh()
        for k in range(15):
            a=k*math.tau/15
            x0,z=.277*math.cos(a),1.45+.277*math.sin(a)
            ribs.rod((x0,.259,z),(x0,.574,z),.018,m['steel'],sides=8)
        ribs.object('Cooling fins',o,mount)
        bolt=empty('Bolt head and threads rotate together',o,mount)
        bolt.location=(0,-.13,1.25)
        stem=empty('Elastic shank between witness marks',o,bolt)
        cylinder('Steel bolt shank',(0,0,-.40),(0,0,.047),.076,m['chrome'],o,stem,sides=34,bevel=.006)
        coords=[]
        for j in range(241):
            f=j/240
            a=f*6*math.tau
            coords.append((.075*math.cos(a),.075*math.sin(a),-.395+f*.396))
        tube('Visible helical external threads',coords,.012,m['steel'],o,stem)
        cylinder('Hex bolt head',(0,0,.041),(0,0,.171),.148,m['steel'],o,bolt,bevel=.016,sides=6)
        box('Paint marker on head',(0,-.097,.174),(.039,.073,.012),m['amber'],o,bolt,.004)
        tube('Fixed baseline on plate',[(0,-.339,1.246),(.10,-.338,1.246)],.007,m['ivory'],o,mount)
        # The steel gauge marks register across the shank, apart from its threads.
        for z in (-.092,-.288):
            cylinder('Bolt stretch witness collar',(0,0,z-.004),(0,0,z+.004),.091,m['amber'],o,stem,sides=36)
        lower=empty('Fixed washer against the joint',o,mount);lower.location=(0,-.13,1.243)
        upper=empty('Upper cam washer moves with the bolt',o,mount);upper.location=(0,-.13,1.243)
        if index:
            washer_profile('Fixed amber washer ramps',lambda u:0,lambda u:.028+u*CAM_HEIGHT,m['amber'],o,lower)
            washer_profile('Rotating blue washer ramps',lambda u:.028+u*CAM_HEIGHT,lambda u:.091,m['blue'],o,upper)
            cylinder('Steel bearing face over cams',(0,0,.088),(0,0,.098),.194,m['steel'],o,upper,sides=48,bevel=.004)
        else:
            ring('Ordinary flat steel washer',.085,.181,0,.040,m['steel'],o,lower,segments=48)
        return mount,cover,bolt,stem,upper

    def apply(self,frame):
        shot,u=self.shot(frame)
        e=self.events
        now=self.plan['beats'][0]
        move=.018*math.sin(frame*.91)
        tighten=phase(frame,e['tighten']-12,e['tighten']+35)
        restart=phase(frame,e['tighten']+32,e['tighten']+52)
        failing=phase(frame,e['returns']-4,now['stop']-8) if shot==0 else phase(u,.18,.77)
        if shot==0:
            move*=1-phase(frame,e['tighten']-26,e['tighten']-8)+restart
        self.platform.location.x=move
        power(self.state_lamp,.17+.57*restart if shot==0 else .73)
        witness=phase(frame,e['rise']-20,e['stretch']+23)
        near=phase(frame,self.plan['beats'][2]['frame'],e['rise']-25) if shot==2 else 0.
        rows=[]
        for i,(mount,cover,bolt,stem,upper) in enumerate(self.mounts):
            if i==0:
                loose=(.27*(1-tighten)+.78*failing) if shot==0 else 1.02*failing
                loosen=.078*loose
            else:
                loose=.48*witness if shot==2 else .065
                loosen=0
            rattle=(.48*(1-tighten)+failing) if shot==0 else failing
            mount.location.z=(.023*math.sin(frame*.93)**2*rattle if i==0 and shot!=2 else 0)
            bolt.rotation_euler.z=loose
            nameplate=.051 if i else 0.
            bolt.location.z=1.25+nameplate+loosen
            if i and shot==2:
                lift=CAM_HEIGHT*loose/(math.tau/CAMS)
                thread_back=PITCH*loose/math.tau
                expansion=max(0,lift-thread_back)
                bolt.location.z+=lift
                stem.scale.z=1+expansion/.27
                upper.rotation_euler.z=loose
                upper.location.z=1.243+lift
            else:
                stem.scale.z=1
                upper.rotation_euler.z=0
                upper.location.z=1.243
            cover.hide_render=i==1 and shot==2 and near>.79
            rows.append((loose,bolt.location.z,stem.scale.z))
        self.tool.location=(self.platform.location.x-.62,-.13,1.25+.206)
        self.tool.rotation_euler.z=-.72*tighten
        tool_on=shot==0 and frame<e['tighten']+39
        show(self.tool.children,tool_on)
        self.tech.pose((-.74,-.91,.0),math.pi,None)
        bpy.context.view_layer.update()
        if tool_on:
            target=self.tool.matrix_world@Vector((-.353,-.306,.019))
            self.tech.grip('L',target+Vector((.002,-.088,.040)),target)
        elif shot==0 and frame<e['tighten']+60:
            self.tech.grip('L',(-1.020,-.653,.975),(-1.02,-.553,.947))
        else:
            self.tech.grip('L',(-.93,-.624,1.04),(-.96,-.497,1.015))
        self.tech.grip('R',(-.44,-.626,1.04),(-.49,-.507,1.016))
        self.tech.look((-.50,-.09,1.26))
        if shot==0:
            push=phase(u,.31,.91)
            look=mix((-.571,-.35,1.21),(-.56,-.14,1.30),push)
            orthographic(self,Vector(look)+Vector((-3.55,-1.77,2.06)),look,mix(2.78,1.99,push))
        elif shot==2:
            look=mix((.13,-.15,1.16),(.62,-.13,1.18),near)
            view=mix((2.49,-3.6,2.34),(.32,-2.7,.68),near)
            orthographic(self,Vector(look)+Vector(view),look,mix(3.12,1.06,near))
        else:
            wide=phase(u,0,.67) if shot==3 else 1
            look=mix((.62,-.13,1.18),(-.18,-.20,1.20),wide)
            view=mix((.32,-2.7,.68),(2.49,-3.6,2.34),wide)
            orthographic(self,Vector(look)+Vector(view),look,mix(1.06,3.84,wide))
        bpy.context.view_layer.update()
        return {'shot':shot,'points':{'ramps':self.project((.62+move,-.284,1.29)),
                                     'threads':self.project((.62+move,-.20,1.079))},
                'force':(1+.43*witness if shot==2 else 1.),'loose':rows[0][0],
                'stretch':rows[1][2], 'ramps':near}
