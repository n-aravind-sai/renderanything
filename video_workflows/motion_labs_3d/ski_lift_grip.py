"""Visible linkage for the spring-closed grip in the landscape chairlift cut."""
import math

from mathutils import Vector

from world import Mesh, box, cylinder, ease, empty, material, mix, tube


def profile(name, outline, half_width, mat, owner, parent, bevel=.006):
    part=Mesh()
    front=[(x,-half_width,z) for x,z in outline]
    back=[(x,half_width,z) for x,z in outline]
    part.face(front,mat)
    part.face(back[::-1],mat)
    for i in range(len(outline)):
        j=(i+1)%len(outline)
        part.face((front[j],front[i],back[i],back[j]),mat)
    obj=part.object(name,owner,parent,merge=True)
    edge=obj.modifiers.new('Machined jaw edges','BEVEL')
    edge.width,edge.segments=bevel,3
    edge.harden_normals=True
    obj.modifiers.new('Weighted jaw normals','WEIGHTED_NORMAL')
    return obj


def rotate_xz(x,z,angle):
    c,s=math.cos(angle),math.sin(angle)
    return c*x+s*z, c*z-s*x


class SpringGrip:
    PIVOT=(.210,-.052,.148)
    ROLLER=(.267,0.,.069)
    JAW_PIVOT=(.161,0.,-.055)
    JAW_TIP=(-.056,-.074,-.053)
    COIL_FIXED=.233
    COIL_Y=-.153
    COIL_Z=.001
    COIL_RADIUS=.049
    WIRE=.009
    TURNS=5.5
    POINTS=100

    def __init__(self,root,owner,m):
        self.root=root
        lever_mat=bpy_material(m,'operating arm','517598',.48,.30)
        spring_mat=bpy_material(m,'visible coil','f4b653',.52,.34)
        jaw_mat=bpy_material(m,'moving lower jaw','c9893c',.45,.30)
        self.jaw=empty('Lower jaw hinge',owner,root)
        self.jaw.location=self.JAW_PIVOT
        self.lever=empty('Blue operating lever pivot',owner,root)
        self.lever.location=self.PIVOT
        box('Grip yoke',(.137,.037,.058),(.243,.124,.116),m['rail'],owner,root,.018)
        fixed=((- .075,.023),(-.077,.087),(.090,.097),(.168,.072),(.166,.030),
               (.064,.018),(.036,.040),(.006,.047),(-.033,.039),(-.051,.025))
        profile('Fixed upper cable saddle',fixed,.069,m['steel'],owner,root)
        lower=((- .070,-.044),(-.056,-.053),(-.014,-.050),(.034,-.041),(.062,-.013),
               (.144,-.017),(.185,-.034),(.193,-.071),(.160,-.092),(-.042,-.097),(-.073,-.078))
        x,_,z=self.JAW_PIVOT
        profile('Swinging lower cable saddle',[(a-x,b-z) for a,b in lower],.074,jaw_mat,owner,self.jaw)
        cylinder('Lower jaw hinge pin',(.161,-.093,-.055),(.161,.093,-.055),.022,m['charcoal'],owner,root,sides=24)
        profile('Blue operating lever',((-.029,-.020),(.022,-.030),(.267,.041),(.271,.084),
                (.225,.092),(.016,.031),(-.021,.029)),.035,lever_mat,owner,self.lever)
        rx,_,rz=self.ROLLER
        cylinder('Cam follower roller',(rx,-.049,rz),(rx,.049,rz),.046,m['rubber'],owner,self.lever,28,.005)
        cylinder('Cam follower axle cap',(rx,-.052,rz),(rx,-.046,rz),.021,m['steel'],owner,self.lever,24,.003)
        cylinder('Lever hinge pin',(.210,-.106,.148),(.210,-.012,.148),.021,m['steel'],owner,root,22,.003)
        sy,sz=self.COIL_Y,self.COIL_Z
        box('Fixed spring bracket',(.217,sy,sz),(.037,.116,.145),m['charcoal'],owner,root,.007)
        cylinder('Visible spring guide rod',(.208,sy,sz),(.568,sy,sz),.015,m['steel'],owner,root,16,.002)
        self.collar=cylinder('Moving spring seat',(0,sy,sz),(.020,sy,sz),.063,m['steel'],owner,root,28,.004)
        self.coil=tube('Copper spring with animated coil pitch',list(self.spiral(.302)),self.WIRE,spring_mat,owner,root)
        self.link=cylinder('Lever-to-spring linkage',(0,0,0),(0,0,1),.013,m['steel'],owner,root,14)
        self._last=-1.
        self.set_open(0.)

    @classmethod
    def roller_at(cls,amount):
        x,z=rotate_xz(cls.ROLLER[0],cls.ROLLER[2],.55*amount)
        return cls.PIVOT[0]+x, cls.PIVOT[1], cls.PIVOT[2]+z

    @classmethod
    def cam_contact(cls,amount):
        x,y,z=cls.roller_at(amount)
        return x,y,z+.069

    @classmethod
    def spiral(cls,length):
        for i in range(cls.POINTS+1):
            phase=i/cls.POINTS
            a=phase*math.tau*cls.TURNS
            yield (cls.COIL_FIXED+phase*length,cls.COIL_Y+cls.COIL_RADIUS*math.sin(a),
                   cls.COIL_Z+cls.COIL_RADIUS*math.cos(a))

    def set_open(self,amount):
        if abs(amount-self._last)<1e-7:
            return
        self._last=amount
        arm=.55*amount
        lower=-.81*ease((amount-.10)/.90)
        self.jaw.rotation_euler.y=lower
        self.lever.rotation_euler.y=arm
        self.length=mix(.302,.176,amount)
        end=self.COIL_FIXED+self.length
        self.collar.location.x=end+.010
        points=self.coil.data.splines[0].points
        points.foreach_set('co',[v for coord in self.spiral(self.length) for v in (*coord,1.)])
        a,z=rotate_xz(.216,.040,arm)
        start=Vector((a+self.PIVOT[0],-.105,z+self.PIVOT[2]))
        stop=Vector((end+.019,self.COIL_Y+.025,self.COIL_Z+.032))
        self.link.location=(start+stop)*.5
        self.link.rotation_euler=(stop-start).to_track_quat('Z','Y').to_euler()
        self.link.scale.z=(stop-start).length

    def features(self):
        # Use the actual mechanism state to register the callouts to the picture.
        px,_,pz=self.JAW_PIVOT
        tip_x,tip_z=rotate_xz(self.JAW_TIP[0]-px,self.JAW_TIP[2]-pz,self.jaw.rotation_euler.y)
        return {
            'spring':(self.COIL_FIXED+self.length*.48,self.COIL_Y-.035,self.COIL_Z+.02),
            'jaw':(px+tip_x,self.JAW_TIP[1],pz+tip_z),
            'lever':self.roller_at(self._last),
        }


def bpy_material(palette,key,color,metal,roughness):
    if key not in palette:
        palette[key]=material(key.capitalize(),color,metal,roughness)
    return palette[key]
