"""Independent renderer for a two-second roadside impact study."""
import argparse
from base64 import b64decode
from dataclasses import dataclass
from io import BytesIO
import json
import math
from pathlib import Path
import random
import subprocess
import tempfile

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT/"renders/previews/standalone-road-impact"
FPS = 30
COUNT = 60
CUT = 35
HIT = 25
TREE = (5.98,0.,18.)
FONT = "C:/Windows/Fonts/ariblk.ttf"
SUN = np.array((.59,.60,.54),dtype=np.float32)

PERSPECTIVE = """
#version 330
uniform mat4 camera, model, sunMatrix;
uniform float time, wind;
in vec3 p,n,c;
in float mat;
out vec3 world, normal, color;
out vec4 inSun;
flat out int kind;
void main() {
  vec4 w=model*vec4(p,1.);
  kind=int(mat+.1);
  if(kind==3 || kind==5) {
    float bend=sin(w.x*.91+w.z*.65+time*4.0)+.38*sin(w.x*2.1-w.z*1.31-time*7.2);
    w.x+=bend*(kind==3?.038*clamp(p.y/11.,0.,1.):.084*clamp(p.y,0.,.78))*wind;
    w.z+=bend*(kind==3?.021:.027*clamp(p.y,0.,.83))*wind;
  }
  world=w.xyz; normal=mat3(model)*n; color=c; inSun=sunMatrix*w;
  gl_Position=camera*w;
}
"""

MATERIAL = """
#version 330
uniform sampler2DShadow shadows;
uniform vec3 eye, sun;
in vec3 world,normal,color;
in vec4 inSun;
flat in int kind;
out vec4 pixel;
float rnd(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){
  vec2 f=fract(p), i=floor(p);
  f=f*f*(3.-2.*f);
  return mix(mix(rnd(i),rnd(i+vec2(1,0)),f.x),mix(rnd(i+vec2(0,1)),rnd(i+1.),f.x),f.y);
}
float shade(vec3 n){
  vec3 s=inSun.xyz/inSun.w*.5+.5;
  if(s.x<.001||s.x>.999||s.y<.001||s.y>.999||s.z<0.||s.z>1.) return 1.;
  float bias=mix(.00175,.00065,abs(dot(n,sun)));
  float shadow=0.;
  for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)
    shadow+=texture(shadows,vec3(s.xy+vec2(x,y)/2600.,s.z-bias));
  return shadow/9.;
}
void main() {
  vec3 n=normalize(normal), v=normalize(eye-world), albedo=color;
  float facing=dot(n,sun);
  float glow=0.;
  float rough=.0;
  if(kind==0){
    float grain=noise(world.xz*27.)*.55+noise(world.xz*102.)*.45;
    float patches=noise(world.xz*.55)*.68+noise(world.xz*3.1)*.32;
    albedo*=.78+patches*.39+grain*.22;
    if(color.g>color.r) albedo=mix(albedo,vec3(.47,.55,.14),.23*patches);
  }
  if(kind==1) {
    float grain=noise(world.xz*114.)*.56+noise(world.xz*45.)*.44;
    albedo*=.77+.44*grain+.065*noise(world.xz*4.);
    rough=.015;
  }
  if(kind==2) rough=.06;
  if(kind==3) {
    facing=abs(facing)*.75+.25;
    glow=.11+.09*noise(world.xz*2.);
    albedo*=.88+.30*noise(world.xz*11.);
  }
  if(kind==4) {
    vec2 bark=vec2(world.x*68.+world.z*52.,world.y*1.9);
    const vec3 woodLight=vec3(.53,.46,.35);
    float grain=noise(bark+vec2(sin(world.y*1.6+world.x*1.9),0.))*.6+noise(bark*2.7)*.4;
    albedo=mix(albedo*.56,woodLight,grain*.58);
  }
  if(kind==5) {
    facing=.37+abs(facing)*.63;
    glow=.18;
    albedo*=.86+.24*noise(world.xz*25.);
  }
  if(kind==6 || kind==7 || kind==8) rough=kind==6?.25:(kind==7?.49:.10);
  if(kind==7) {
    vec3 r=reflect(-v,n);
    vec3 gloss=mix(vec3(.12,.16,.16),vec3(.51,.68,.86),smoothstep(-.06,.65,r.y));
    albedo=mix(albedo,gloss,.49);
    glow=.13;
  }
  if(kind==9) glow=.88;
  float lit=shade(n);
  float l=max(facing,0.);
  vec3 sky=vec3(.36,.42,.51);
  vec3 sr=vec3(1.0,.95,.77);
  vec3 result=albedo*(sky+(glow+lit*l*.88)*sr);
  result+=rough*pow(max(dot(n,normalize(sun+v)),0.),34.)*lit*sr;
  if(kind==6 || kind==8)
    result+=rough*vec3(.51,.65,.81)*pow(1.-abs(dot(v,n)),3.0);
  float fog=1.-exp(-length(eye-world)*.0042);
  result=mix(result,vec3(.73,.78,.78),pow(fog,1.45));
  pixel=vec4(clamp(result,0.,1.),1.);
}
"""

SCREEN = """
#version 330
out vec2 uv;
void main(){
  uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
  gl_Position=vec4(uv*2.-1.,.99999,1.);
}
"""

SKY = """
#version 330
uniform vec3 forward, right, up, sun;
uniform float widthRatio, heightRatio;
in vec2 uv;
out vec4 pixel;
float rnd(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){
 vec2 f=fract(p),i=floor(p);f=f*f*(3.-2.*f);
 return mix(mix(rnd(i),rnd(i+vec2(1,0)),f.x),mix(rnd(i+vec2(0,1)),rnd(i+1.),f.x),f.y);
}
void main() {
 vec3 ray=normalize(forward+right*(uv.x-.5)*widthRatio+up*(uv.y-.5)*heightRatio);
 float h=max(ray.y,0.);
 vec3 color=mix(vec3(.89,.91,.92),vec3(.31,.60,.88),smoothstep(0.,.67,h));
 float sunGlow=pow(max(0.,dot(sun,ray)),14.);
 color=mix(color,vec3(1.,.96,.81),.42*sunGlow);
 vec2 cloud=vec2(ray.x,ray.z)/(h+.18)*4.4;
 float clouds=n(cloud)*.64+n(cloud*2.5)*.25+n(cloud*6.2)*.11;
 float cover=smoothstep(.50,.69,clouds)*smoothstep(.016,.085,h)*(1.-smoothstep(.26,.46,h));
 color=mix(color,vec3(.96,.95,.90),cover*.82);
 pixel=vec4(color,1.);
}
"""

DEPTH_VERTEX = """
#version 330
uniform mat4 sunMatrix, model;
in vec3 p;
void main(){gl_Position=sunMatrix*model*vec4(p,1.);}
"""

DUST_VERTEX = """
#version 330
uniform mat4 camera;
uniform vec3 origin, right, up;
uniform vec2 size;
out vec2 uv;
void main(){
 uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 vec3 w=origin+right*(uv.x-.5)*size.x+up*(uv.y-.5)*size.y;
 gl_Position=camera*vec4(w,1.);
}
"""

DUST_FRAGMENT = """
#version 330
uniform float weight, seed;
in vec2 uv;
out vec4 pixel;
float rnd(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){
 vec2 f=fract(p),i=floor(p);f=f*f*(3.-2.*f);
 return mix(mix(rnd(i),rnd(i+vec2(1,0)),f.x),mix(rnd(i+vec2(0,1)),rnd(i+1.),f.x),f.y);
}
void main(){
 vec2 q=(uv-.5)*2.;
 float w=1.-smoothstep(.13,.97,length(q));
 float clouds=.67*n(q*2.5+seed)+.22*n(q*5.3-seed)+.11*n(q*11.+seed);
 float opacity=w*weight*mix(.22,1.1,clouds);
 vec3 color=mix(vec3(.62,.53,.37),vec3(.96,.87,.64),clouds+q.y*.1);
 pixel=vec4(color,opacity);
}
"""


def unit(vector):
    v=np.asarray(vector,dtype="f4")
    return v/max(float(np.linalg.norm(v)),1.e-7)


def ease(value):
    u=min(1.,max(0.,value))
    return u*u*(3.-2.*u)


def vec(value):
    if isinstance(value,str):
        return tuple(int(value[k:k+2],16)/255 for k in (0,2,4))
    return value


def mat_trs(origin=(0.,0.,0.),yaw=0.,pitch=0.,roll=0.):
    cy,sy=math.cos(yaw),math.sin(yaw)
    cp,sp=math.cos(pitch),math.sin(pitch)
    cr,sr=math.cos(roll),math.sin(roll)
    rotation=np.array(((cy,0,sy),(0,1,0),(-sy,0,cy))) @ np.array(((1,0,0),(0,cp,-sp),(0,sp,cp))) @ np.array(((cr,-sr,0),(sr,cr,0),(0,0,1)))
    mat=np.eye(4,dtype="f4")
    mat[:3,:3]=rotation
    mat[:3,3]=origin
    return mat


def matrix_view(eye,direction):
    f=unit(direction)
    r=unit(np.cross(f,(0,1,0)))
    u=np.cross(r,f)
    mat=np.eye(4,dtype="f4")
    mat[:3,:3]=np.vstack((r,u,-f))
    mat[:3,3]=-mat[:3,:3]@eye
    return mat,f,r,u


def perspective(aspect, angle):
    low,high=.08,240.
    v=1/math.tan(math.radians(angle/2))
    return np.array(((v/aspect,0,0,0),(0,v,0,0),(0,0,-(high+low)/(high-low),-2*high*low/(high-low)),(0,0,-1,0)),dtype="f4")


class Meshes:
    def __init__(self):
        self.vertices=[]

    def face(self,points,color,kind=0,normal=None):
        p=points
        normal=unit(np.cross(np.subtract(p[1],p[0]),np.subtract(p[2],p[0]))) if normal is None else normal
        color=vec(color)
        for i in range(1,len(p)-1):
            self.vertices.extend((*p[j],*normal,*color,kind) for j in (0,i,i+1))

    def ground(self,x0,x1,z0,z1,y,color,kind=0):
        self.face(((x0,y,z0),(x0,y,z1),(x1,y,z1),(x1,y,z0)),color,kind,(0,1,0))

    def box(self,center,half,color,kind=0):
        corners=[tuple(a+b*t for a,b,t in zip(center,half,s)) for s in
                 ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        for i in ((0,3,2,1),(4,5,6,7),(0,4,7,3),(1,2,6,5),(3,7,6,2),(0,1,5,4)):
            self.face([corners[j] for j in i],color,kind)

    def finish(self,renderer):
        return Mesh(renderer,np.asarray(self.vertices,dtype="f4"))


class Mesh:
    def __init__(self, renderer, vertices):
        self.buffer=renderer.ctx.buffer(vertices.tobytes())
        self.vao=renderer.ctx.vertex_array(renderer.main,[(self.buffer,"3f 3f 3f 1f","p","n","c","mat")])
        self.shadow=renderer.ctx.vertex_array(renderer.depth_shader,[(self.buffer,"3f 28x","p")])


class Renderer:
    def __init__(self,width,height):
        self.size=(width,height)
        self.ctx=gl.create_standalone_context(require=330)
        self.main=self.ctx.program(vertex_shader=PERSPECTIVE,fragment_shader=MATERIAL)
        self.sky=self.ctx.program(vertex_shader=SCREEN,fragment_shader=SKY)
        self.screen=self.ctx.vertex_array(self.sky,[])
        self.depth_shader=self.ctx.program(vertex_shader=DEPTH_VERTEX,fragment_shader="#version 330\nvoid main(){}")
        self.dust_prog=self.ctx.program(vertex_shader=DUST_VERTEX,fragment_shader=DUST_FRAGMENT)
        self.dust_batch=self.ctx.vertex_array(self.dust_prog,[])
        self.color=self.ctx.renderbuffer(self.size,components=3,samples=4)
        self.depth=self.ctx.depth_renderbuffer(self.size,samples=4)
        self.frame=self.ctx.framebuffer([self.color],self.depth)
        self.resolved=self.ctx.simple_framebuffer(self.size,components=3)
        self.shadow_texture=self.ctx.depth_texture((3072,3072))
        self.shadow_texture.repeat_x=self.shadow_texture.repeat_y=False
        self.shadow_texture.compare_func="<="
        self.shadow_target=self.ctx.framebuffer(depth_attachment=self.shadow_texture)
        sun_eye=np.array((4.,0.,23.))+SUN*45.
        view,*_=matrix_view(sun_eye,-SUN)
        bounds=np.diag((1/19.,1/24.,-2/95.,1.)).astype("f4")
        bounds[2,3]=-1.
        self.sun_matrix=bounds@view
        self.main["sunMatrix"].write(self.sun_matrix.T.tobytes())
        self.depth_shader["sunMatrix"].write(self.sun_matrix.T.tobytes())
        self.main["shadows"].value=0
        self.main["sun"].value=tuple(unit(SUN))
        self.sky["sun"].value=tuple(unit(SUN))
        self.identity=mat_trs()

    def camera(self,eye,direction,fov):
        view,self.forward,self.right,self.up=matrix_view(eye,direction)
        aspect=self.size[0]/self.size[1]
        self.vp=perspective(aspect,fov)@view
        self.eye=eye
        buf=self.vp.T.tobytes()
        self.main["camera"].write(buf)
        self.dust_prog["camera"].write(buf)
        for name,value in (("forward",self.forward),("right",self.right),("up",self.up)):
            self.sky[name].value=tuple(value)
        self.dust_prog["right"].value=tuple(self.right)
        self.dust_prog["up"].value=tuple(self.up)
        self.sky["heightRatio"].value=2*math.tan(math.radians(fov/2))
        self.sky["widthRatio"].value=self.sky["heightRatio"].value*aspect
        self.main["eye"].value=tuple(eye)

    def picture(self,objects,t,dust,wind):
        self.ctx.enable(gl.DEPTH_TEST)
        self.shadow_target.use()
        self.shadow_target.clear(depth=1.)
        for mesh,model,cast in objects:
            if cast:
                self.depth_shader["model"].write(model.T.tobytes())
                mesh.shadow.render()
        self.frame.use()
        self.ctx.disable(gl.DEPTH_TEST)
        self.frame.clear(0.,0.,0.,depth=1.)
        self.screen.render(vertices=3)
        self.ctx.enable(gl.DEPTH_TEST)
        self.shadow_texture.use(0)
        self.main["time"].value=t
        self.main["wind"].value=wind
        for mesh,model,_ in objects:
            self.main["model"].write(model.T.tobytes())
            mesh.vao.render()
        self.ctx.enable(gl.BLEND)
        self.ctx.blend_func=(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA)
        self.frame.depth_mask=False
        for origin,size,weight,seed in dust:
            for key,val in (("origin",origin),("size",size),("weight",weight),("seed",seed)):
                self.dust_prog[key].value=val
            self.dust_batch.render(vertices=3)
        self.frame.depth_mask=True
        self.ctx.disable(gl.BLEND)
        self.ctx.copy_framebuffer(self.resolved,self.frame)
        return Image.frombytes("RGB",self.size,self.resolved.read(components=3),"raw","RGB",0,-1)

    def project(self,point):
        x,y,_,w=self.vp@(*point,1.)
        return ((1+x/w)*self.size[0]*.5,(1-y/w)*self.size[1]*.5)


def tube(mesh,points,radii,color,kind=4,sides=12,phase=0.):
    rings=[]
    for i,(p,r) in enumerate(zip(points,radii,strict=True)):
        axis=unit(np.subtract(points[min(i+1,len(points)-1)],points[max(i-1,0)]))
        other=(0,0,1) if abs(axis[2])<.85 else (0,1,0)
        a=unit(np.cross(axis,other))
        b=np.cross(axis,a)
        rings.append([tuple(p+(a*math.cos(k)+b*math.sin(k))*r*(1+.094*math.sin(k*5.+phase)+.05*math.cos(k*3.+i)))
                      for k in np.arange(sides)*math.tau/sides])
    c=np.asarray(vec(color))
    for low,high in zip(rings,rings[1:]):
        for i in range(sides):
            k=(i+1)%sides
            mesh.face((low[i],low[k],high[k],high[i]),tuple(c*(.88+.15*math.sin(i*2.))),kind)


def scale_color(rgb,amount):
    return tuple(min(1.,max(0.,v*amount)) for v in vec(rgb))


def scene_ground():
    scene=Meshes()
    scene.ground(-240,240,-160,185,-.065,"a8a475")
    scene.ground(-30,30,-100,164,-.035,"b2a25b")
    scene.ground(4.42,9.15,-95,153,-.018,"8bb42f")
    scene.ground(-6.4,-3.63,-95,153,-.018,"87ab26")
    scene.ground(-4.16,4.43,-95,153,-.010,"887f6b",1)
    scene.ground(-3.72,3.75,-95,153,0.,"5a6170",1)
    for x,w,color in ((-3.42,.11,"f1eee3"),(3.42,.12,"f5f4e7"),(-.125,.076,"e8c041"),(.055,.076,"e8c041")):
        scene.ground(x,x+w,-95,153,.007,color,2)
    for side in (-1,1):
        for i in range(18):
            d=11.0+i*2.8
            z=-90
            scene.ground(side*d-.46,side*d+.46,z,147,-.046,"85804e")
    return scene


def fence():
    mesh=Meshes()
    for x in (9.02,-8.6):
        for j in range(-12,27):
            z=j*5.0
            mesh.box((x,.48,z),(.035,.52,.041),"4d4a3a",4)
        for y in (.34,.64,.89):
            mesh.box((x,y,25),(.008,.011,90),"373d35",2)
    return mesh


def grass(seed=781):
    rng=np.random.default_rng(seed)
    room=np.concatenate((np.column_stack((rng.uniform(4.51,9.,17500),rng.uniform(.5,85.,17500))),
                         np.column_stack((rng.uniform(5.,9.03,10500),rng.uniform(9.0,21.7,10500))),
                         np.column_stack((rng.uniform(-6.,-3.85,3000),rng.uniform(12,90,3000)))))
    color=np.asarray([vec(c) for c in ("819820","94b92c","a4c944","b5da51","6d942b","9bc842","c8dd66")])
    result=Meshes()
    deck=rng.random((len(room),11))
    for (x,z),(a,b,c,d,e,f,g,h,j,k,l) in zip(room,deck):
        if (x-TREE[0])**2+(z-TREE[2])**2<.75:
            continue
        h0=(.08+.37*a)*(.64+.40*math.sin(x*1.8)*math.cos(z*.46)+.29*b)
        for i in range(3):
            heading=(b+i*.38)*math.tau
            dx, dz=math.cos(heading),math.sin(heading)
            xx,zz=x+i*(c-.5)*.082,z+i*(d-.5)*.08
            high=h0*(.61+.52*e+i*.17)
            wide=.0025+.011*f
            bend=(.13+.36*g)*high
            mid=(xx+bend*dx*.25,high*.68,zz+bend*dz*.25)
            end=(xx+bend*dx,high,zz+bend*dz)
            tone=color[int((h+i*.29)%1*len(color))]
            split=np.array((dx*wide*.52,0.,dz*wide*.52))
            result.face(((xx-dx*wide,0.,zz-dz*wide),(xx+dx*wide,0.,zz+dz*wide),tuple(mid+split),tuple(mid-split)),
                        tone*(.57+.22*j),5,(dx,.54,dz))
            result.face((tuple(mid-split),tuple(mid+split),end),tone*(.90+.17*k),5,(dx,.58,dz))
    return result


def canopy():
    rng=np.random.default_rng(813)
    stems=Meshes()
    leaves=Meshes()
    center=np.array(TREE)
    trunk=np.array(((0,0,0),(.045,.63,-.027),(.030,1.68,-.02),(-.12,3.02,.08),
                    (-.08,4.43,.11),(.18,6.03,.16),(.05,7.75,.34),(-.33,10.20,.50),
                    (-.41,12.26,.57),(-.42,13.21,.61)))+center
    tube(stems,trunk,(.66,.49,.43,.398,.35,.30,.226,.141,.083,.012),"605648",sides=20)
    for i in range(13):
        a=i*math.tau/13.+rng.uniform(-.16,.16)
        out=np.array((math.cos(a),0,math.sin(a)))
        along=np.array((-out[2],0,out[0]))
        length=rng.uniform(.83,1.37)
        tube(stems,np.array((center+out*.22+(0,.59,0),center+out*(.60*length)+(0,.119,0),
                            center+length*out+(0,.03,0))),(.22,.139,.010),"595345",sides=8,phase=a)

    clusters=[]
    for i in range(22):
        a=i*2.39996+.16
        tier=i/21
        out=np.array((math.cos(a),0,math.sin(a)))
        across=np.array((-out[2],0,out[0]))
        base_y=4.45+tier*6.9+rng.uniform(-.28,.46) if i else 3.34
        start=center+(0,base_y,0)
        length=(5.65-2.55*tier)*rng.uniform(.76,1.20)
        tip=start+length*out+(0,1.23+rng.uniform(-.36,.88)+(1.07 if i==0 else 0.),0)
        mid=start+out*(length*.50)+(0,.72 if i==0 else .28,0)
        high=start+out*(length*.83)+(0,1.45 if i==0 else .71,0)
        radius=.265-.171*tier
        tube(stems,np.array((start,mid,high,tip)),(radius,radius*.70,radius*.37,.021),"564e42",sides=11,phase=a)
        for j in range(4):
            p=mid+(high-mid)*(j/5)
            side=across*(1 if j%2 else -1)
            displacement=out*(.88+j*.16)+side*rng.uniform(.75,1.53)+(0,rng.uniform(.68,1.42),0)
            dst=p+displacement
            tube(stems,np.array((p,p+displacement*.35,dst)),(radius*.45,.055,.009),"645846",sides=7,phase=a)
            clusters.append((dst,np.array((1.14,.95,1.2))*rng.uniform(.88,1.66)))
        clusters.append((tip,np.array((1.45,1.12,1.43))*rng.uniform(.86,1.22)))
    clusters.extend((trunk[j]+(0,.87,0),(1.66,1.16,1.59)) for j in (6,7,8,9))

    palette=np.asarray([vec(c) for c in ("2b481a","3c561e","4d651d","5d7726","839924",
                                         "9db234","a9b838","b3bf48","38552a","647c29")])
    for pos,radii in clusters:
        n=216
        directions=rng.normal(size=(n,3))
        directions/=np.linalg.norm(directions,axis=1)[:,None]
        numbers=rng.random((n,7))
        for head,q in zip(directions,numbers):
            a,b,c,d,e,f,g=q
            pivot=pos+head*np.asarray(radii)*(.22+.84*a**.43)
            normal=unit((b-.5,c-.28,d-.5))
            right=unit(np.cross(normal,(.1,1,.45)))
            flap=np.cross(normal,right)
            w=(.073+.081*e)*(1.14 if pivot[1]>10 else 1.)
            h=w*(1.12+.55*f)
            cidx=int(g*len(palette))
            if a<.43:
                cidx=cidx//2
            tone=palette[cidx]
            points=[pivot+right*(u*w)+flap*(v*h) for u,v in
                    ((0,-1),(-.60,-.67),(-.86,.01),(-.62,.60),(-.15,.88),(.37,.72),(.78,.27),(.82,-.35))]
            leaves.face(points,tone,3,normal)
    return stems,leaves


def wheel_model():
    mesh=Meshes()
    around=48
    profile=((-1,.012,.116),(-1,.095,.151),(-1,.257,.129),(-1,.282,.137),(-1,.337,.151),
             (-1,.370,.105),(1,.370,.105),(1,.337,.151),(1,.282,.137),(1,.257,.132),(1,.095,.151),(1,.012,.116))
    colors=("657381","9da9b0","667178","21262a","171c20","25292d","191d20","24292c",
            "627d94","78a1bb","adbcca")
    for k,(one,two) in enumerate(zip(profile,profile[1:])):
        for i in range(around):
            a,b=(j*math.tau/around for j in (i,i+1))
            def point(p,theta):
                side,r,x=p
                return side*x,r*math.sin(theta),r*math.cos(theta)
            tone=scale_color(colors[k],.93+.10*(i%4)/3)
            mesh.face((point(one,a),point(two,a),point(two,b),point(one,b)),tone,8)
    for j in range(10):
        a=j*math.tau/10
        y,z=.215*math.sin(a),.215*math.cos(a)
        mesh.box((.14,y,z),(.005,.011,.012),"b8c9d1",8)
    return mesh


def suv_model():
    body=Meshes()
    # Cross-sections along the long axis. The exposed front fascia ends at z=-2.3.
    sections=((-2.30,.825,.43,.95,.98),(-2.11,.92,.38,1.017,1.071),
              (-1.61,.966,.36,1.048,1.106),(-.89,.967,.331,1.051,1.108),(-.31,.965,.325,1.042,1.12),
              (.52,.957,.322,1.032,1.12),(1.26,.952,.335,1.033,1.12),(1.90,.918,.36,1.040,1.12),
              (2.21,.873,.40,1.024,1.07))
    for (z,w,bottom,side,top),(z1,w1,bottom1,side1,top1) in zip(sections,sections[1:]):
        for s in (-1,1):
            def panel(q,color,kind=6):
                body.face(q if s==1 else q[::-1],color,kind)
            panel(((s*w*.927,bottom,z),(s*w,.621,z),(s*w1,.621,z1),(s*w1*.927,bottom1,z1)),"aeb5b7")
            panel(((s*w,.618,z),(s*w*.991,.836,z),(s*w1*.991,.836,z1),(s*w1,.618,z1)),"bfc7c9")
            panel(((s*w*.991,.836,z),(s*w*.969,side,z),(s*w1*.969,side1,z1),(s*w1*.991,.836,z1)),"c9d3d5")
            panel(((s*w*.969,side,z),(s*w*.83,top,z),(s*w1*.83,top1,z1),(s*w1*.969,side1,z1)),"d7dddc")
        body.face(((-w*.83,top,z),(-w1*.83,top1,z1),(w1*.83,top1,z1),(w*.83,top,z)),"d4dadb",6)

    for f in (-1,1):
        arch_z=(-1.44,1.34)
        for z in arch_z:
            for j in range(14):
                a,b=(k*math.pi/14 for k in (j,j+1))
                def point(angle,r):
                    return f*(.966+.013*math.sin(angle)), .363+r*math.sin(angle),z+r*math.cos(angle)
                q=(point(a,.433),point(b,.433),point(b,.366),point(a,.366))
                body.face(q if f==1 else q[::-1],"46535a",8,(f,0,0))
            body.box((f*.972,.619,(.10 if z<0 else .84)),(.026,.023,.226),"aeb5b3",8)
        front=(-.97,1.11,-.91),(-.80,1.68,-.32),(-.76,1.775,.22),(-.91,1.175,.34)
        rear=((- .92,1.17,.40),(-.76,1.77,.26),(-.72,1.74,1.55),(-.89,1.16,1.95))
        for part in (front,rear):
            shape=[(abs(x)*f,y,z) for x,y,z in part]
            body.face(shape if f==1 else shape[::-1],"536d7d",7)
        for z,w in ((.25,.055),(.82,.037)):
            p=((f*.93,1.112,z-w),(f*.755,1.77,z-w),(f*.755,1.77,z+w),(f*.93,1.11,z+w))
            body.face(p if f==1 else p[::-1],"333d46",8)
        body.box((f*1.01,1.168,-.65),(.116,.064,.116),"c3d0d2",6)
        body.box((f*.88,.78,-2.228),(.125,.109,.06),"d9eaff",9)
        body.box((f*.84,.80,2.215),(.046,.144,.036),"a7544f",6)
        body.box((f*.96,.96,-.075),(.011,.027,.075),"485861",8)
        body.box((f*.95,.956,.88),(.011,.026,.073),"485861",8)
    body.face(((-.93,1.115,-.92),(-.79,1.72,-.32),(.79,1.72,-.32),(.93,1.115,-.92)),"597484",7)
    body.face(((.88,1.137,1.94),(.73,1.77,1.50),(-.73,1.77,1.50),(-.88,1.137,1.94)),"627b89",7)
    body.face(((-.81,1.74,-.34),(-.737,1.805,1.52),(.737,1.805,1.52),(.81,1.74,-.34)),"d2d8d8",6)
    body.box((0,.678,-2.31),(.79,.225,.039),"7c8b91",8)
    body.box((0,.79,-2.36),(.622,.139,.018),"39444c",8)
    for g in range(5):
        body.box((0,.679+g*.046,-2.382),(.583,.010,.013),"a7b7c2",8)
    body.box((0,.418,-2.325),(.883,.052,.082),"b9c4c9",8)
    body.box((0,.403,2.23),(.875,.048,.067),"727e83",8)
    body.box((0,.706,2.22),(.859,.289,.028),"b8c4c8",6)
    body.box((0,.681,-2.405),(.207,.055,.007),"d9e2dc",8)
    for side in (-1,1):
        body.box((side*.645,1.786,.57),(.039,.030,.737),"525f69",8)
    return body


def timing(frame):
    t=frame/FPS
    contact=HIT/FPS
    if frame<35:
        glide=ease(frame/36)
        shake=0.0 if frame<HIT else math.sin((t-contact)*33.)*math.exp(-(t-contact)*11.)
        eye=np.array((2.87+.04*glide,1.44+.035*shake,.21*glide),dtype="f4")
        direction=(.131+.005*glide,.147+.007*shake,1.)
        eye[0]+=.19
        eye[1]+=.17
        return eye,direction,54.
    close=ease((frame-35)/(COUNT-35))
    eye=np.array((7.72+.22*close,.94-.17*close,8.38+1.96*close),dtype="f4")
    return eye,(-.116-.026*close,.036-.008*close,1.),55.


@dataclass(frozen=True)
class Motion:
    x: float
    y: float
    z: float
    yaw: float
    pitch: float
    roll: float
    spin: float
    steer: float


def suv_motion(frame):
    t=frame/FPS
    hit=HIT/FPS
    if frame<HIT:
        u=t/hit
        progress=ease((u-.48)/.52)
        return Motion(1.85+2.36*progress,.018*math.sin(t*18),51.5-30.17*u,
                      -.44*progress,-.03*progress,.045*progress,t*91,-.28*progress)
    elapsed=t-hit
    rotate=ease(elapsed/.24)
    settle=ease((elapsed-.13)/.29)
    jerk=math.exp(-elapsed*3.7)*math.sin(elapsed*9.3)
    lift=max(0.,.88*jerk)
    return Motion(4.21+.62*rotate-1.04*settle, .01+lift,21.33-1.21*ease(elapsed/.27)+.18*ease((elapsed-.38)/.27),
                  -.44-.49*rotate+.52*settle,.29*jerk,-.52*jerk,hit*91+elapsed*16*math.exp(-elapsed*2),-.27)


def kicked_wheel(frame):
    delay=(frame-(HIT+4))/FPS
    t=max(0.,delay)
    u=min(1.,t/.90)
    x=3.90+2.38*ease(u)
    z=18.68-1.78*ease(u)
    bounce=.48*math.exp(-t*2.25)*abs(math.sin(t*11.0+.63))
    bank=.42*math.exp(-t*2.6)*math.cos(t*8.0)+.13*ease((t-.70)/.35)
    return mat_trs((x,.37+bounce,z),yaw=1.23+.18*math.sin(t*4),pitch=-t*10.8,roll=bank)


def dust_particles(frame):
    t=(frame-HIT)/FPS
    if t<0:
        return []
    rng=random.Random(884)
    clouds=[]
    for i in range(49):
        delay=rng.uniform(0,.27)
        vx=rng.uniform(-2.7,.68)
        vz=rng.uniform(-2.25,1.80)
        size=rng.uniform(.35,1.10)
        seed=rng.uniform(-15,16)
        d=t-delay
        if not 0<d<1.48:
            continue
        near=i%3==0
        x=(4.80 if near else 5.13)+vx*d
        z=(18.18 if near else 18.84)+vz*d
        y=.20+rng.uniform(.22,1.05)*(1-math.exp(-d*2.5))
        bloat=size*(.52+2.3*min(.82,d))
        alpha=.43*ease(d/.12)*(1-ease((d-.39)/1.07))
        clouds.append(((x,y,z),(bloat*1.9,bloat*.96),alpha,seed+d*.6))
    return clouds


class Shot:
    def __init__(self,width,height):
        self.display=Renderer(width,height)
        r=self.display
        trunk,foliage=canopy()
        self.floor=scene_ground().finish(r)
        self.rails=fence().finish(r)
        self.stems=trunk.finish(r)
        self.leaves=foliage.finish(r)
        self.blades=grass().finish(r)
        self.suv=suv_model().finish(r)
        self.wheel=wheel_model().finish(r)
        self.static=[(mesh,r.identity,shadow) for mesh,shadow in
                     ((self.floor,False),(self.rails,True),(self.stems,True),(self.leaves,True),(self.blades,False))]
        self.chips=self.make_chips()

    @staticmethod
    def make_chips():
        rnd=random.Random(2243)
        return [(rnd.uniform(-2.8,3.7),rnd.uniform(-3,2.9),rnd.uniform(.4,1.2),rnd.uniform(0,6.28)) for _ in range(52)]

    def objects(self,frame):
        m=suv_motion(frame)
        r=self.display
        model=mat_trs((m.x,m.y,m.z),m.yaw,m.pitch,m.roll)
        objects=[*self.static,(self.suv,model,True)]
        for side in (-1,1):
            for z in (-1.44,1.34):
                if side==1 and z<0 and frame>=HIT+4:
                    continue
                matrix=model@mat_trs((side*.91,.37,z),yaw=m.steer if z<0 else 0.,pitch=-m.spin)
                objects.append((self.wheel,matrix,True))
        if frame>=HIT+4:
            objects.append((self.wheel,kicked_wheel(frame),True))
        return objects

    def image(self,frame,actor=None):
        r=self.display
        r.camera(*timing(frame))
        u=max(0,(frame-HIT)/FPS)
        factor=1.+2*math.exp(-3*u)*ease(u/.12)
        image=r.picture(self.objects(frame),frame/FPS,dust_particles(frame),factor)
        width,height=r.size
        if frame>=CUT:
            threshold=round(height*.78)
            near=image.crop((0,threshold,width,height))
            mask=Image.new("L",(1,near.height))
            mask.putdata([round(204*ease(i/max(1,near.height-1))) for i in range(near.height)])
            image.paste(near.filter(ImageFilter.GaussianBlur(width/420)),(0,threshold),
                        mask.resize(near.size))
        if actor is not None:
            self.actor_on_grass(image,actor,frame)
        if frame>HIT:
            self.falling_leaves(image,frame)
        caption=next(label for end,label in (
            (6,"cars"),(11,"will"),(21,"steer"),(31,"right"),(39,"into"),
            (50,"it."),(53,"You"),(COUNT,"see,")) if frame<end)
        draw=ImageDraw.Draw(image)
        font=ImageFont.truetype(FONT,round(width*.063))
        draw.text((width*.5,height*.706),caption,font=font,anchor="mm",fill="#ffffff",
                  stroke_width=round(width*.0067),stroke_fill="#121412")
        return image

    def actor_on_grass(self,picture,actor,frame):
        renderer=self.display
        ground=(7.71,0.,17.52)
        x,y=renderer.project(ground)
        _,high=renderer.project((ground[0],1.,ground[2]))
        pixels=(y-high)*(1.19 if frame<CUT else 1.27)
        # The Canvas character anchors to the grass where the sitting leg meets it.
        w,h=round(pixels*1.09),round(pixels*.99)
        pose=actor.resize((w,h),Image.Resampling.LANCZOS)
        picture.paste(pose,(round(x-w*.49),round(y-h*.86)),pose)

    def falling_leaves(self,image,frame):
        draw=ImageDraw.Draw(image,"RGBA")
        t=(frame-HIT)/FPS
        r=self.display
        for i,(vx,vz,fall,phase) in enumerate(self.chips):
            age=t-(i%5)*.049
            if age<0:
                continue
            pos=(TREE[0]+vx*age+(i%7-3)*.31,5.0+(i%8)*.22-fall*age-3.7*age**2,TREE[2]+vz*age)
            if pos[1]<.06:
                continue
            x,y=r.project(pos)
            sz=max(1.5,(2.5+(i%3)*.7)*r.size[0]/720)
            a=phase+age*(i%7)
            dims=(sz*math.cos(a),sz*.64*math.sin(a))
            draw.polygon(((x-dims[0],y-dims[1]),(x+1,y+sz*.78),
                          (x+dims[0],y+dims[1]),(x-1,y-sz*.47)),
                         fill=(69+i%31,88+i%48,29,206))


def actors():
    script=Path(__file__).with_name("standalone_road_actor.js").read_text(encoding="utf-8")
    browser="C:/Program Files/Google/Chrome/Application/chrome.exe"
    with tempfile.TemporaryDirectory(prefix="road-shot-actor-",ignore_cleanup_errors=True) as work:
        root=Path(work)
        page=root/"canvas.html"
        page.write_text(
            '<meta charset="utf-8"><pre id="output"></pre><script>'+script+
            'document.getElementById("output").textContent=JSON.stringify(Array.from({length:60},(_,i)=>actor(i)));</script>',
            encoding="utf-8",
        )
        result=subprocess.run([browser,"--headless=new","--disable-gpu","--disable-background-networking",
                               "--no-first-run",f"--user-data-dir={root/'profile'}","--dump-dom",page.as_uri()],
                              stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=30,check=True)
        result=result.stdout.decode("utf-8")
        raw=result.partition('<pre id="output">')[2].partition("</pre>")[0]
        return [Image.open(BytesIO(b64decode(x))).convert("RGBA") for x in json.loads(raw)]


def snapshots(shot,cast,frames,directory):
    s=Image.new("RGB",(6*180,2*320))
    for k,i in enumerate(frames):
        still=shot.image(i,cast[i])
        if i in (0,35,55):
            still.save(directory/f"shot-{i:02}.jpg",quality=95)
        s.paste(still.resize((180,320),Image.Resampling.LANCZOS),(k%6*180,k//6*320))
    s.save(directory/"recreated-sequence.jpg",quality=95)


def render(shot,cast,directory):
    width,height=shot.display.size
    result=directory/"road-impact-picture.mp4"
    command=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}",
             "-r",str(FPS),"-i","-","-c:v","libx264","-preset","fast","-crf","15",
             "-vf","scale=1080:1920:flags=lanczos:out_color_matrix=bt709","-pix_fmt","yuv420p",
             "-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709",
             "-movflags","+faststart",str(result)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as job:
        for i in range(COUNT):
            job.stdin.write(shot.image(i,cast[i]).tobytes())
            if i%15==0:
                print(f"Rendered {i+1}/{COUNT}",flush=True)
        job.stdin.close()
        if job.wait():
            raise RuntimeError("Could not encode the two-second shot.")
    print(result,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stills",action="store_true")
    args=parser.parse_args()
    WORK.mkdir(parents=True,exist_ok=True)
    cast=actors()
    shot=Shot(540,960) if args.stills else Shot(810,1440)
    if args.stills:
        snapshots(shot,cast,range(0,60,5),WORK)
    else:
        render(shot,cast,WORK)
