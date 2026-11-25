"""Compose locations, camera moves and depth-tested cutouts from a scene plan."""

from dataclasses import dataclass
import math
import random

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw

from mini3d import Stage, unit
from scene_plan import ASSEMBLIES, FRAMING, SHAPES
from scenes3d import draw_character, ease


@dataclass(frozen=True)
class Part:
    shape: str
    at: tuple
    size: tuple
    color: str
    angle: float = 0
    pitch: float = 0


PAINT = {
    "broadleaf": "#426d49", "fern": "#699759", "tarp": "#bd7950", "radio": "#a97747",
    "dock": "#7a6a57", "beacon": "#c4844c", "lifebuoy": "#d06a52",
}

# Offsets and dimensions are local to each object. Only listed objects are staged.
PARTS = {
    "broadleaf": (
        Part("cylinder", (0,1.45,0), (.16,1.45,.16), "#514c3b"),
        Part("cone", (0,.40,0), (.33,.40,.31), "#514c3b"),
        Part("sphere", (-.27,2.78,0), (.96,.41,.77), "paint"),
        Part("sphere", (.49,3.00,-.14), (.80,.47,.73), "paint"),
        Part("sphere", (.08,3.29,-.32), (.73,.44,.71), "#547a51"),
    ),
    "fern": tuple(
        Part("leaf", (0,.06,0), (.37,.55,.60), "paint", i*math.tau/6, -.42)
        for i in range(6)
    ),
    "tarp": (
        Part("tarp_left",(0,0,0),(1,1,1),"paint"),
        Part("tarp_right",(0,0,0),(1,1,1),"paint"),
        Part("cylinder",(0,.72,.85),(.026,.72,.026),"#a49073"),
        Part("cylinder",(0,.72,-.88),(.026,.72,.026),"#a49073"),
        Part("box",(0,.018,0),(.92,.016,.84),"#394252"),
    ),
    "radio": (
        Part("box",(0,.29,0),(.21,.29,.11),"paint"),
        Part("box",(0,.34,.113),(.147,.124,.015),"#213a42"),
        Part("box",(0,.328,.133),(.103,.065,.009),"indicator"),
        Part("box",(-.06,.14,.118),(.034,.031,.017),"#d5cbb5"),
        Part("box",(.06,.14,.118),(.034,.031,.017),"#d5cbb5"),
        Part("cylinder",(.13,.67,-.033),(.023,.16,.023),"#364650"),
    ),
    "dock": (
        Part("box",(0,.14,0),(1.01,.076,1.73),"#50483f"),
        *(Part("box",(0,.229,-1.56+i*.24),(1.02,.032,.111),"paint") for i in range(14)),
        *(Part("cylinder",(x,.28,z),(.065,.61,.065),"#6e6250") for x in (-.97,.97) for z in (-1.58,.20,1.58)),
        Part("box",(-.95,.78,0),(.058,.039,1.61),"#766a55"),
    ),
    "beacon": (
        Part("box",(0,.095,0),(.30,.095,.26),"#54646a"),
        Part("box",(0,.77,0),(.094,.66,.097),"#506069"),
        Part("box",(0,1.55,0),(.38,.24,.25),"#293e49"),
        Part("box",(0,1.53,.257),(.295,.158,.021),"indicator"),
        Part("box",(0,1.81,0),(.418,.068,.29),"paint"),
        Part("box",(0,1.35,.00),(.38,.032,.272),"paint"),
        Part("cylinder",(.12,1.98,-.10),(.025,.19,.025),"#889daa"),
    ),
    "lifebuoy": (
        Part("cylinder",(0,.30,0),(.045,.30,.045),"#7f7269"),
        Part("ring",(0,.60,.034),(.27,.27,.27),"paint"),
        Part("ring_marks",(0,.60,.034),(.272,.272,.272),"#f2dcc3"),
    ),
}


CUTOUT_VERTEX = """
#version 330
uniform mat4 vp;
uniform vec3 base, right;
uniform vec2 size;
out vec2 uv;
void main() {
    const vec2 corners[6] = vec2[6](vec2(0,0),vec2(1,0),vec2(1,1),
                                   vec2(0,0),vec2(1,1),vec2(0,1));
    vec2 p = corners[gl_VertexID];
    uv = vec2(p.x, 1-p.y);
    vec3 point = base + right*(p.x-.5)*size.x + vec3(0,p.y*size.y,0);
    gl_Position = vp*vec4(point,1);
}
"""

CUTOUT_FRAGMENT = """
#version 330
uniform sampler2D art;
in vec2 uv;
out vec4 pixel;
void main() {
    vec4 rgba = texture(art,uv);
    if (rgba.a < .45) discard;
    pixel = vec4(rgba.rgb,1);
}
"""


class CutoutLayer:
    def __init__(self, stage):
        self.program = stage.context.program(vertex_shader=CUTOUT_VERTEX, fragment_shader=CUTOUT_FRAGMENT)
        self.quad = stage.context.vertex_array(self.program, [])
        self.texture = stage.context.texture((180, 230), 4)
        self.texture.repeat_x = self.texture.repeat_y = False
        self.program["art"].value = 0

    def draw(self, stage, at, cast, action, right, time, progress):
        height = cast.get("height", 1.4)
        scale = height/(122*1.65)
        # The texture is upright and anchored at the drawn feet in world space.
        canvas = Image.new("RGBA", (180,230))
        signal = ease(progress*2.2) if action == "signal" else 0
        draw_character(canvas,(90,217),122,cast["color"],time,action=="walk",
                       expression="worried" if action=="look" else "quiet",
                       headwear=cast.get("headwear","hood"),signal=signal,shadow=False)
        self.texture.write(canvas.tobytes())
        self.texture.use(0)
        self.program["vp"].write(stage.vp.T.astype("f4").tobytes())
        self.program["base"].value = (at[0],at[1]-13*scale,at[2])
        self.program["right"].value = right
        self.program["size"].value = (180*scale,230*scale)
        self.quad.render(vertices=6)


def surface(stage, points, faces):
    vertices = np.asarray(points, dtype="f4")
    corners, normals = [], []
    for face in faces:
        a,b,c = vertices[list(face)]
        corners.extend((a,b,c))
        normals.extend([unit(np.cross(b-a,c-a))]*3)
    return stage.mesh(corners, normals)


def stage_meshes(stage):
    stage.shapes["leaf"] = surface(stage,[(0,0,0),(-.42,.26,.46),(0,.19,.94),(.42,.26,.46)],[(0,1,2),(0,2,3)])
    stage.shapes["ridge"] = surface(stage,
        [(-1,0,1),(1,0,1),(1,0,-1),(-1,0,-1),(-.37,.66,.13),(.44,.86,-.15),(.13,1.0,-.67)],
        [(0,1,4),(1,5,4),(1,2,5),(2,6,5),(2,3,6),(3,0,4),(3,4,6),(4,5,6)])
    for side,name in ((-1,"tarp_left"),(1,"tarp_right")):
        strip=[(0,1.46,.93),(0,1.46,-.98),(side*1.15,.52,-.98),(side*1.15,.52,.93)]
        faces=[(0,1,2),(0,2,3)] if side < 0 else [(2,1,0),(3,2,0)]
        stage.shapes[name]=surface(stage,strip,faces)
    points,normals,sections,marks = [],[],[],[]
    for i in range(40):
        u=i*math.tau/40
        for j in range(8):
            v=j*math.tau/8
            radial=.78+.22*math.cos(v)
            points.append((radial*math.cos(u),radial*math.sin(u),.22*math.sin(v)))
            normals.append((math.cos(u)*math.cos(v),math.sin(u)*math.cos(v),math.sin(v)))
            a=i*8+j
            b=((i+1)%40)*8+j
            c=i*8+(j+1)%8
            d=((i+1)%40)*8+(j+1)%8
            (marks if i%10 < 2 else sections).extend((a,b,c,b,d,c))
    stage.shapes["ring"]=stage.mesh(points,normals,sections)
    stage.shapes["ring_marks"]=stage.mesh(points,normals,marks)


def lerp(a,b,p):
    return tuple(x+(y-x)*p for x,y in zip(a,b))


def scatter(rng, rules):
    for rule in rules:
        x0,z0,x1,z1 = rule["bounds"]
        for _ in range(rule["count"]):
            scale = rng.uniform(*rule["scale"])
            result = {"asset":rule["asset"],"at":(rng.uniform(x0,x1),0,rng.uniform(z0,z1)),
                      "angle":rng.uniform(-180,180),"color":rule["color"]}
            if rule["asset"] in ASSEMBLIES:
                result["scale"] = scale
            else:
                result["size"] = (scale,scale*.58,scale*.81)
            yield result


class StoryScene:
    def __init__(self, size, config):
        self.stage = Stage(size)
        stage_meshes(self.stage)
        self.cutouts = CutoutLayer(self.stage)
        self.cast = config.get("cast",{})
        self.locations = {}
        self.scene_ids = {}
        self.states = {}
        for name, blueprint in config["locations"].items():
            rng = random.Random(f"{config.get('seed',19)}:{name}")
            self.locations[name] = blueprint, list(scatter(rng,blueprint.get("scatter",[]))) + blueprint["objects"]
            self.scene_ids[name] = {v["id"]:v for v in blueprint["objects"] if "id" in v}
        active = {name: {key for key,v in props.items() if v.get("active")}
                  for name,props in self.scene_ids.items()}
        for beat in config["beats"]:
            name = beat["location"]
            self.states[id(beat)] = active[name].copy()
            if "activate" in beat:
                active[name].add(beat["activate"]["id"])
        rng = random.Random(config.get("seed",19))
        self.particles = [(rng.random(),rng.random(),rng.uniform(.42,1.15)) for _ in range(116)]

    def object(self, spec, time, active):
        stage = self.stage
        asset, at = spec["asset"], spec["at"]
        angle = math.radians(spec.get("angle",0))
        c,s = math.cos(angle),math.sin(angle)
        if asset in SHAPES:
            shape = "box" if asset == "water" else asset
            stage.draw(shape,at,spec["size"],spec["color"],angle,shine=.80 if asset=="water" else .23)
            if asset == "water":
                sx,sy,sz=spec["size"]
                for i in range(18):
                    u = ((i*.618 + time*.094)%1-.5)*1.84*sx
                    v = (i*.381%1-.5)*1.87*sz
                    stage.draw("box",(at[0]+u*c+v*s,at[1]+sy+.009,at[2]-u*s+v*c),
                               (.125+.052*(i%5),.008,.010),"#9bc6be",angle,mode=2,fade=.67+.10*math.sin(i+time))
            return
        scale = spec.get("scale",1)
        for part in PARTS[asset]:
            x,y,z = part.at
            position = (at[0]+(x*c+z*s)*scale,at[1]+y*scale,at[2]+(-x*s+z*c)*scale)
            color = spec.get("color",PAINT[asset]) if part.color=="paint" else part.color
            mode = 0
            if color=="indicator":
                color = "#fbd281" if active and asset=="beacon" else "#9ee3b6" if active else "#46616b"
                mode = 2
            stage.draw(part.shape,position,tuple(v*scale for v in part.size),color,angle+part.angle,part.pitch,mode)

    def draw(self, beat, progress, time):
        stage = self.stage
        name = beat["location"]
        blueprint, objects = self.locations[name]
        actors = {actor["id"]: (actor, lerp(actor["at"],actor.get("to",actor["at"]),ease(progress)))
                  for actor in beat.get("actors",[])}
        camera = beat["camera"]
        focus = camera["focus"]
        if isinstance(focus,str):
            if focus in actors:
                _, at = actors[focus]
                focus = (at[0],at[1]+self.cast[focus].get("height",1.4)*.54,at[2])
            else:
                prop = self.scene_ids[name][focus]
                at=prop["at"]
                h = ASSEMBLIES.get(prop["asset"],0)*prop.get("scale",1)
                focus = (at[0],at[1]+h,at[2])
        angle=math.radians(camera.get("angle",20)+camera.get("sweep",3)*progress)
        tilt=math.radians(camera.get("tilt",12))
        height=camera.get("height",FRAMING[camera.get("shot","medium")])*(1-camera.get("push",.06)*ease(progress))
        eye=(focus[0]+7*math.sin(angle),focus[1]+7*math.tan(tilt),focus[2]+7*math.cos(angle))
        stage.begin(eye,focus,height,*blueprint["sky"],blueprint.get("light",(-.55,.76,.54)))
        active = self.states[id(beat)]
        event = beat.get("activate")
        turning_on = event["id"] if event and progress >= event["at"] else None
        for spec in objects:
            key = spec.get("id")
            self.object(spec,time,key in active or (key is not None and key == turning_on))
        right = (math.cos(angle),0,-math.sin(angle))
        for identifier,(actor,at) in actors.items():
            h = self.cast[identifier].get("height",1.4)
            stage.draw("sphere",(at[0],at[1]+.012,at[2]),(.237*h,.018,.15*h),"#29383a",shine=.08)
            self.cutouts.draw(stage,at,self.cast[identifier],actor.get("action","idle"),right,time,progress)
        image = stage.image()
        weather = blueprint.get("weather","clear")
        if weather != "clear":
            draw=ImageDraw.Draw(image,"RGBA")
            width,height=image.size
            for x,y,rate in self.particles:
                px = ((x-.042*time*rate)%1)*width
                py = ((y+.60*time*rate)%1)*height if weather=="rain" else y*height
                if weather=="rain":
                    draw.line((px,py,px-3.9*rate,py+16*rate),fill=(173,215,220,62),width=1)
                elif rate > .90:
                    draw.line((px,py,px+rate*35,py),fill=(171,209,209,21),width=2)
        return image
