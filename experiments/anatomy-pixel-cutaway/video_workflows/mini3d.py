"""Small offscreen renderer for the procedural 3D story sets."""

from functools import lru_cache
import math

import moderngl as gl
import numpy as np
from PIL import Image


@lru_cache(maxsize=256)
def rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def unit(vector):
    vector = np.array(vector, dtype="f4")
    return vector / max(float(np.linalg.norm(vector)), 1e-7)


def transform(position, scale, angle=0, pitch=0):
    c, s = math.cos(angle), math.sin(angle)
    d, t = math.cos(pitch), math.sin(pitch)
    matrix = np.array(((c, s * t, s * d, 0), (0, d, -t, 0), (-s, c * t, c * d, 0), (0, 0, 0, 1)), dtype="f4")
    matrix[:3, :3] *= scale
    matrix[:3, 3] = position
    return matrix


class Geometry:
    def __init__(self, context, program, points, normals, indices=None):
        data = np.column_stack((points, normals)).astype("f4")
        self.vertices = context.buffer(data.tobytes())
        self.indices = context.buffer(np.asarray(indices, dtype="i4").tobytes()) if indices is not None else None
        self.vao = context.vertex_array(program, [(self.vertices, "3f 3f", "position", "normal")], self.indices)


def surface(rows, columns, point):
    grid = np.array([[point(v / rows, u / columns) for u in range(columns + 1)]
                     for v in range(rows + 1)], dtype="f4")
    across = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    down = np.gradient(grid, axis=0)
    normals = np.cross(across, down)
    length = np.linalg.norm(normals, axis=-1, keepdims=True)
    normals /= np.maximum(length, 0.0000001)
    normals[np.squeeze(length < 0.0000001)] = (0, 1, 0)
    normals[:, -1] = normals[:, 0] = (normals[:, -2] + normals[:, 1]) / 2
    triangles, wires = [], []
    for row in range(rows):
        for col in range(columns):
            a = row * (columns + 1) + col
            b = a + columns + 1
            triangles.extend((a, a + 1, b, a + 1, b + 1, b))
            wires.extend((a, a + 1, a, b))
    return grid.reshape(-1, 3), normals.reshape(-1, 3), triangles, wires


def sphere_point(v, u):
    elevation = math.pi * (0.5 - v)
    azimuth = math.tau * u
    horizontal = math.cos(elevation)
    return horizontal * math.sin(azimuth), math.sin(elevation), horizontal * math.cos(azimuth)


VERTEX = """
#version 330
uniform mat4 vp, model;
uniform mat3 normals;
uniform float point_size;
in vec3 position, normal;
out vec3 world, outward;
void main() {
    vec4 p = model * vec4(position, 1.);
    world = p.xyz;
    outward = normals * normal;
    gl_Position = vp * p;
    gl_PointSize = point_size;
}
"""

FRAGMENT = """
#version 330
uniform vec3 color, eye, light;
uniform int mode;
uniform float shine, fade;
in vec3 world, outward;
out vec4 pixel;
void main() {
    vec3 n = normalize(outward);
    vec3 view = normalize(eye - world);
    float direct = max(dot(n, light), 0.);
    float rim = pow(clamp(1.-abs(dot(view,n)),0.,1.),3.);
    float spec = pow(max(dot(n,normalize(light+view)), 0.), 44.);
    float depth = smoothstep(-.80, 1.30, dot(world,normalize(eye)));
    vec3 c = color*(.28+direct*.70) + shine*(vec3(.83,.92,1.)*spec*.56+rim*vec3(.13,.30,.38));
    if (mode == 1) c = mix(color*.18,color*(.82+direct*.47),depth);
    if (mode == 2) c = color;
    if (mode == 3) {
       vec2 d = gl_PointCoord - vec2(.5);
       if (dot(d,d) > .25) discard;
       c = color*(.68+.32*direct);
    }
    pixel = vec4(c*fade,1.);
}
"""

SKY_VERTEX = """
#version 330
out vec2 coordinate;
void main() {
    coordinate = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(coordinate*2.-1., .99, 1.);
}
"""

SKY_FRAGMENT = """
#version 330
uniform vec3 dark, glow;
in vec2 coordinate;
out vec4 pixel;
void main() {
    vec2 p=(coordinate-vec2(.52,.52))*vec2(1.04,1.18);
    float shade = exp(-dot(p,p)*7.3);
    float noise = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898,78.233)))*43758.5453);
    pixel=vec4(mix(dark,glow,shade)+(noise-.5)*.015,1.);
}
"""


class Stage:
    def __init__(self, size):
        self.size = size
        try:
            self.context = gl.create_standalone_context(require=330)
        except RuntimeError as error:
            raise RuntimeError("This format needs a working OpenGL 3.3 context. Check the graphics driver.") from error
        self.framebuffer = self.context.simple_framebuffer(size, components=3)
        self.program = self.context.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        self.sky = self.context.program(vertex_shader=SKY_VERTEX, fragment_shader=SKY_FRAGMENT)
        self.sky_triangle = self.context.vertex_array(self.sky, [])
        self.shapes = {}
        corners = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
        faces = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
        points, normals = [], []
        for face in faces:
            a, b, c, d = corners[list(face)]
            points.extend((a, b, c, a, c, d))
            normals.extend([unit(np.cross(b - a, c - a))] * 6)
        self.shapes["box"] = self.mesh(points, normals)
        points, normals, faces, _ = surface(20, 32, sphere_point)
        self.shapes["sphere"] = self.mesh(points, points, faces)
        for name, sides in (("cone", 8), ("cylinder", 24)):
            points, normals = [], []
            for i in range(sides):
                a, b = (math.tau * j / sides for j in (i, i + 1))
                low_a, low_b = (math.sin(a), -1, math.cos(a)), (math.sin(b), -1, math.cos(b))
                factor = 0 if name == "cone" else 1
                high_a, high_b = (factor * low_a[0], 1, factor * low_a[2]), (factor * low_b[0], 1, factor * low_b[2])
                points.extend((low_a, low_b, high_b, low_a, high_b, high_a))
                normal = unit((math.sin((a + b) / 2), 0.5 if name == "cone" else 0, math.cos((a + b) / 2)))
                normals.extend([normal] * 6)
            self.shapes[name] = self.mesh(points, normals)

    def mesh(self, points, normals, indices=None):
        return Geometry(self.context, self.program, points, normals, indices)

    def begin(self, eye, focus, height, dark, glow, light=(-0.5, 0.8, 0.6)):
        f = unit(np.subtract(focus, eye))
        right = unit(np.cross(f, (0, 1, 0)))
        vertical = np.cross(right, f)
        basis = np.vstack([right, vertical, -f])
        view = np.eye(4, dtype="f4")
        view[:3, :3] = basis
        view[:3, 3] = -basis @ eye
        aspect = self.size[0] / self.size[1]
        ortho = np.diag([2 / (height * aspect), 2 / height, -2 / 50, 1]).astype("f4")
        ortho[2, 3] = -1
        self.vp = ortho @ view
        self.framebuffer.use()
        self.framebuffer.clear(depth=1)
        self.context.disable(gl.DEPTH_TEST)
        self.sky["dark"].value = rgb(dark)
        self.sky["glow"].value = rgb(glow)
        self.sky_triangle.render(vertices=3)
        self.context.enable(gl.DEPTH_TEST | gl.PROGRAM_POINT_SIZE)
        self.context.depth_func = "<="
        self.program["vp"].write(self.vp.T.astype("f4").tobytes())
        self.program["eye"].value = tuple(eye)
        self.program["light"].value = tuple(unit(light))

    def draw(self, shape, position, size, color, angle=0, pitch=0, mode=0, shine=0.34,
             primitive=gl.TRIANGLES, point_size=3.0, fade=1.0):
        geo = self.shapes[shape] if isinstance(shape, str) else shape
        matrix = transform(position, size, angle, pitch)
        normal = matrix[:3, :3] / np.asarray(size, dtype="f4")**2
        self.program["model"].write(matrix.T.tobytes())
        self.program["normals"].write(normal.T.copy().tobytes())
        self.program["mode"].value = mode
        self.program["color"].value = rgb(color)
        self.program["shine"].value = shine
        self.program["fade"].value = fade
        self.program["point_size"].value = point_size
        geo.vao.render(mode=primitive)

    def project(self, position):
        x, y, _, w = self.vp @ (*position, 1)
        return (float((x / w + 1) * self.size[0] / 2), float((1 - y / w) * self.size[1] / 2))

    def image(self):
        return Image.frombytes("RGB", self.size, self.framebuffer.read(components=3), "raw", "RGB", 0, -1)
