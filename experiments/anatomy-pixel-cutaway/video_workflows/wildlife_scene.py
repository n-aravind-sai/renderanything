"""Render an original woodland nest and an art-directed insect swarm in Blender."""

import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_scene import area, box, material, smooth, target


class Mesh:
    def __init__(self, materials):
        self.materials = materials
        self.vertices = []
        self.faces = []
        self.slots = []
        self.smoothing = []

    def ring(self, points):
        first = len(self.vertices)
        self.vertices.extend(points)
        return list(range(first, len(self.vertices)))

    def face(self, vertices, slot, rounded=False):
        self.faces.append(tuple(vertices))
        self.slots.append(slot)
        self.smoothing.append(rounded)

    def bridge(self, a, b, slot, rounded=False):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            self.face((a[i], a[j], b[j], b[i]), slot, rounded)

    def ellipsoid(self, center, size, slot, stripe=None, sides=14, rows=16):
        cx, cy, cz = center
        rx, ry, rz = size
        rings = []
        for j in range(rows + 1):
            t = j / rows
            r = max(.001, math.sin(math.pi*t))
            y = cy - ry * math.cos(math.pi*t)
            rings.append(self.ring([
                (cx + rx*r*math.cos(math.tau*i/sides), y, cz - rz*r*math.sin(math.tau*i/sides))
                for i in range(sides)
            ]))
        for i in range(rows):
            tone = stripe((i+.5)/rows) if stripe else slot
            self.bridge(rings[i], rings[i+1], tone, True)
        self.face(rings[0][::-1], slot)
        self.face(rings[-1], slot)

    def rod(self, start, end, a, b, slot, sides=7, rounded=True):
        start, end = Vector(start), Vector(end)
        axis = (end - start).normalized()
        right = axis.cross(Vector((1, 0, 0)) if abs(axis.x) < .9 else Vector((0, 1, 0))).normalized()
        up = axis.cross(right)
        rings = []
        for point, radius in ((start, a), (end, b)):
            rings.append(self.ring([
                tuple(point + radius*(right*math.cos(math.tau*i/sides) + up*math.sin(math.tau*i/sides)))
                for i in range(sides)
            ]))
        self.bridge(rings[0], rings[1], slot, rounded)
        self.face(rings[0][::-1], slot)
        self.face(rings[1], slot)

    def data(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        for mat in self.materials:
            mesh.materials.append(mat)
        for polygon, slot, rounded in zip(mesh.polygons, self.slots, self.smoothing):
            polygon.material_index = slot
            polygon.use_smooth = rounded
        mesh.update()
        return mesh

    def object(self, name):
        return instance(name, self.data(name))


def instance(name, data=None, parent=None):
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    return obj


def grain(name, colors, stretch, roughness=.8):
    mat = material(name, colors[0], roughness)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    pos = nodes.new("ShaderNodeNewGeometry")
    resize = nodes.new("ShaderNodeVectorMath")
    resize.operation = "MULTIPLY"
    resize.inputs[1].default_value = stretch
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.1
    noise.inputs["Detail"].default_value = 2.4
    ramp = nodes.new("ShaderNodeValToRGB")
    for element, point, color in zip(ramp.color_ramp.elements, (.22, .78), colors):
        element.position = point
        element.color = (*color, 1)
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .17
    bump.inputs["Distance"].default_value = .078
    shader = nodes.get("Principled BSDF")
    links.new(pos.outputs["Position"], resize.inputs[0])
    links.new(resize.outputs[0], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(ramp.outputs[0], shader.inputs["Base Color"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def oval(angle, width, height, cx, cz, y, power=1):
    u, v = math.cos(angle), math.sin(angle)
    return cx + width*math.copysign(abs(u)**power, u), y, cz + height*math.copysign(abs(v)**power, v)


def nest(rng):
    wood = grain("Warm cut timber", ((.17, .071, .026), (.57, .31, .116)), (3.1, 2.8, .19))
    bark = grain("Furrowed outer bark", ((.033, .016, .011), (.28, .129, .059)), (5.6, 5.6, .19))
    interior = grain("Sheltered heartwood", ((.032, .015, .009), (.17, .063, .026)), (3.9, 2.1, .19))
    lip = grain("Entrance ledge", ((.24, .111, .038), (.72, .42, .168)), (2.1, 4.4, .38))
    shell = Mesh([wood, bark, interior, lip])
    rings = []
    for width, height, x, z, y, curve in (
        (1.97, 3.98, -.25, 2.52, -.24, .59),
        (1.60, 1.90, -.25, 2.66, -.24, .77),
        (1.43, 1.72, -.25, 2.68, -.21, .80),
        (1.37, 1.66, -.25, 2.68, .12, .83),
        (1.30, 1.59, -.25, 2.68, .94, .85),
    ):
        rings.append(shell.ring([oval(math.tau*i/48, width, height, x, z, y, curve) for i in range(48)]))
    outer_back = shell.ring([oval(math.tau*i/48, 1.85, 3.93, -.25, 2.52, .92, .58) for i in range(48)])
    shell.bridge(outer_back, rings[0], 1)
    shell.bridge(rings[0], rings[1], 0)
    shell.bridge(rings[1], rings[2], 3)
    shell.bridge(rings[2], rings[3], 0)
    shell.bridge(rings[3], rings[4], 2)
    shell.face(rings[4], 2)
    shell.object("Hollow oak cross-section")
    ledge = Mesh([bark, lip])
    ledge.rod((.13, -.39, .91), (.13, -.39, 1.075), 1.28, 1.31, 0, sides=23, rounded=False)
    ledge.rod((.13, -.39, 1.061), (.13, -.39, 1.085), 1.31, 1.29, 1, sides=23, rounded=False)
    ledge.object("Nest entrance platform")

    wax = [
        material("Wax rim", (.78, .41, .093), .51),
        material("Amber wax", (.51, .204, .049), .62),
        material("Cell wall", (.40, .155, .025), .66),
        material("Cell shadow", (.14, .047, .011), .79),
        material("Brood ivory", (.83, .68, .39), .68),
    ]
    comb = Mesh(wax)
    for row in range(13):
        z = 2.01 + row*.157
        for col in range(-6, 7):
            x = -.31 + col*.169 + (row%2)*.0845
            if ((x+.31)/1.05)**2 + ((z-3)/1.08)**2 > 1:
                continue
            edge, opening, base = [
                comb.ring([oval(math.tau*i/6 + math.pi/6, r, r, x, z, y) for i in range(6)])
                for r, y in ((.101, .43), (.076, .425), (.064, .52))
            ]
            comb.bridge(edge, opening, 0 if rng.random() > .35 else 1)
            comb.bridge(opening, base, 2)
            comb.face(base, 3)
            if rng.random() < .17:
                comb.ellipsoid((x, .50, z), (.039, .029, .04), 4, sides=7, rows=6)
    comb.object("Honeycomb wax and brood cells")


def forest(rng):
    ground = grain("Forest floor", ((.10, .119, .043), (.27, .229, .076)), (1.4, 1.4, .31))
    box("Meadow ground", (42, 52, .17), ground, 0).location = (0, 2, -.53)
    wood = material("Distant trunks", (.15, .087, .047), .86)
    greens = [material("Canopy "+str(i), color, .82) for i, color in enumerate(
        ((.058, .17, .049), (.087, .251, .077), (.148, .31, .088), (.26, .35, .096)))]
    trunk = Mesh([wood])
    trunk.rod((0, 0, 0), (0, 0, 4.4), .27, .15, 0, sides=8, rounded=False)
    template = trunk.data("Distant trunk")
    for i, (x, y) in enumerate(((2.8, 2.1), (4.15, 4.9), (-2.9, 2.4), (-4.3, 5.7), (6.7, 8), (-.5, 6.2), (1.5, 7.4))):
        tree = instance("Background tree", template)
        tree.location = (x, y, -.45)
        factor = rng.uniform(.76, 1.22)
        tree.scale = (factor,)*3
        for j in range(3):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
            obj = bpy.context.object
            obj.name = "Faceted canopy"
            obj.location = (x+(j-1)*.57, y+rng.uniform(-.54,.55), 3.5*factor + .32*j)
            obj.scale = (factor*.98, factor*.9, factor*.74)
            obj.data.materials.append(greens[(i+j)%len(greens)])
    tufts = Mesh(greens)
    for i in range(235):
        x, y = rng.uniform(-8, 8), rng.uniform(-5, 8)
        if abs(x)<1.8 and abs(y)<1:
            continue
        for j in range(4):
            dx, dy = rng.uniform(-.15,.15), rng.uniform(-.12,.12)
            h = rng.uniform(.10,.44)
            a = tufts.ring(((x+dx-.016,y+dy,-.44), (x+dx+.016,y+dy,-.44),
                             (x+dx*1.9,y+dy*1.8,-.44+h)))
            tufts.face(a, j)
    tufts.object("Meadow grass")


def insect_mesh(hornet):
    dark = material("Hornet black" if hornet else "Bee dark", (.034, .018, .011), .30)
    gold = material("Hornet honey bands" if hornet else "Bee gold bands", (.88, .36, .045) if hornet else (.85, .50, .085), .47)
    head = material("Hornet rust" if hornet else "Bee warm amber", (.66, .204, .032) if hornet else (.69,.36,.062), .40)
    eye = material("Dark compound eyes", (.012, .016, .018), .22, .06)
    vein = material("Wing veins", (.38,.285,.169), .48)
    ivory = material("Wing membrane", (.70,.76,.69), .34)
    wing_shader = ivory.node_tree.nodes.get("Principled BSDF")
    wing_shader.inputs["Alpha"].default_value = .71 if hornet else .80
    wing_shader.inputs["Coat Weight"].default_value = .34
    mesh = Mesh([dark, gold, head, eye])
    mesh.ellipsoid((0,-.35,.04), (.192 if hornet else .177,.175,.179), 2)
    mesh.ellipsoid((0,-.06,0), (.207,.26,.189), 0 if hornet else 2)
    mesh.ellipsoid((0,.197,-.02), (.104,.147,.10), 0)
    mesh.ellipsoid((0,.468,-.015), (.234 if hornet else .253,.43 if hornet else .337,.208), 0,
                   stripe=lambda t: 1 if any(a < t < b for a,b in ((.22,.30),(.40,.52),(.62,.74),(.83,.91))) else 0,
                   sides=18, rows=24)
    mesh.ellipsoid((0,-.514,-.012), (.069,.056,.072), 2)
    for side in (-1, 1):
        mesh.ellipsoid((side*.132,-.423,.063), (.090,.096,.123), 3, sides=12, rows=12)
        start, bend, tip = (side*.089,-.458,.171), (side*.156,-.65,.265), (side*.269,-.728,.303)
        mesh.rod(start,bend,.023,.014,0)
        mesh.rod(bend,tip,.014,.007,0)
        mesh.rod((side*.041,-.503,-.036),(side*.061,-.603,-.055),.028,.009,0)
        for i in range(3):
            y = -.225 + i*.166
            root = (side*.142, y, -.064)
            knee = (side*(.287 + .020*i), y+(.072*i-.060), -.189)
            toe = (side*(.346 + .020*i), y+(.109*i-.105), -.279)
            foot = (toe[0] + side*.037, toe[1]+.027, toe[2])
            mesh.rod(root,knee,.027,.018,2)
            mesh.rod(knee,toe,.020,.010,0)
            mesh.rod(toe,foot,.011,.005,0)
    wings = []
    for direction in (-1, 1):
        wing = Mesh([ivory, vein])
        outline = [(0,0,0),(.17,-.035,.015),(.43,.027,.043),(.75,.165,.046),(.90,.295,.025),
                   (.84,.391,.008),(.64,.415,.004),(.33,.294,0),(.11,.14,0)]
        tips = wing.ring([(x*direction,y,z) for x,y,z in outline])
        center = wing.ring(((.43*direction,.212,.026),))[0]
        for i in range(len(tips)):
            wing.face((center,tips[i],tips[(i+1)%len(tips)]),0)
        for x,y,z in (outline[3], outline[5], outline[7]):
            wing.rod((.035*direction,.037,.008),(x*direction,y,z+.006),.008,.003,1,sides=5)
        wings.append(wing.data("Linked insect wing"))
    return mesh.data("Hornet anatomy" if hornet else "Bee anatomy"), wings


class Insect:
    def __init__(self, name, meshes, scale):
        body, wings = meshes
        self.root = instance(name)
        self.root.scale = (scale,)*3
        instance(name+" body", body, self.root)
        self.wings = [instance(name+" wing", mesh, self.root) for mesh in wings]
        for side, wing in zip((-1,1), self.wings):
            wing.location = (side*.13,-.128,.121)

    def pose(self, where, yaw, pitch, flight, time, phase):
        self.root.location = where
        self.root.rotation_euler = (pitch,0,yaw)
        movement = math.sin(math.tau*(9.35*time + phase))
        for side, wing in zip((-1,1), self.wings):
            wing.rotation_euler = (0, side*(.21 + flight*1.06*movement),
                                   side*(1.00 - .92*flight))


def look(from_pos, to_pos):
    return math.atan2(to_pos.x-from_pos.x, from_pos.y-to_pos.y)


def flight_path(origin, destination, arc, p):
    return origin.lerp(destination, smooth(p)) + Vector(arc)*math.sin(math.pi*p)


def build(config, output, size, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 8 if draft else 16
    scene.render.fps = config["fps"]
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 4
    scene.render.filepath = str(output / "frame_")
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Woodland sky")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (.40,.58,.37,1)
    sky.inputs["Strength"].default_value = .49

    rng = random.Random(config["seed"])
    forest(rng)
    nest(rng)
    area("Soft morning key", (1.8,-4.4,6.7), (0,-.1,2), 770, (1,.82,.58), 4.8)
    area("Canopy fill", (5,-1,4.2), (0,.25,1.9), 540, (.63,.85,1), 5.1)
    area("Comb bounce", (-1.8,-1.8,4.4), (-.22,.3,2.85), 114, (1,.58,.26), 2.5)
    area("Rim light", (2.8,1.9,4.8), (.4,-.56,1.6), 450, (1,.75,.43), 3.0)
    glow = bpy.data.lights.new("Illustrated warmth", "POINT")
    glow.color = (1,.32,.065)
    glow.shadow_soft_size = .55
    heat_light = instance("Heat ball glow", glow)
    heat_light.location = (-.03,-1.20,1.87)
    arcs = Mesh([material("Illustrative heat contours", (1,.69,.27), emission=.62)])
    for side in (-1,1):
        for radius in (.98,1.09):
            points = [(side*radius*math.cos(.025+i*.033), -.53, .86*math.sin(.025+i*.033))
                      for i in range(19)]
            for a,b in zip(points,points[1:]):
                arcs.rod(a,b,.007,.007,0,sides=5)
    contour = arcs.object("Illustrative heat contours")

    camera = instance("Wildlife camera", bpy.data.cameras.new("Wildlife camera"))
    scene.camera = camera
    camera.data.lens = 45
    camera.data.sensor_fit = "VERTICAL"
    camera.data.sensor_height = 32

    bee_mesh = insect_mesh(False)
    hornet = Insect("Giant hornet", insect_mesh(True), 1.13)
    arrivals = [0]
    for beat in config["beats"]:
        arrivals.append(arrivals[-1] + round(beat["seconds"] * config["fps"]))
    converge_time, heat_time = (frame / config["fps"] for frame in arrivals[1:3])
    total = config["workers"]
    insects = []
    for i in range(total):
        height = (i+.40)/total
        azimuth = math.tau * ((i*.61803398875) % 1)
        radial = math.sqrt(1-height*height)
        end = Vector((.03+.83*radial*math.cos(azimuth),
                      -.43+.58*radial*math.sin(azimuth),
                      1.18+.86*height))
        if i % 4 in (0,1):
            origin = Vector((rng.uniform(-1.22,.88), rng.uniform(-.0,.34), rng.uniform(2.26,3.96)))
        else:
            side = -1 if i%4 == 2 else 1
            origin = Vector((side*rng.uniform(1.42,3.65), rng.uniform(-2.10,1.47), rng.uniform(1.5,4.35)))
        begin = converge_time + rng.uniform(.01,.59)*(heat_time-converge_time)
        duration = rng.uniform(.19,.36)*(heat_time-converge_time)
        arc = (rng.uniform(-.42,.42), rng.uniform(-.63,.06), rng.uniform(.26,.67))
        insects.append((Insect(f"Guard bee {i+1:03}", bee_mesh, rng.uniform(.275,.375)),
                        origin,end,begin,duration,arc,rng.random()))

    camera_cues = {
        "arrival": ((4.05,-8.2,3.74),(3.56,-7.62,3.37),(.46,-.16,2.36),(.20,-.22,2.20),40,42),
        "converge": ((2.82,-6.53,3.1),(2.28,-5.84,2.73),(.08,-.31,1.95),(.05,-.40,1.89),45,49),
        "heat": ((1.96,-5.72,2.67),(1.60,-5.38,2.56),(.06,-.47,1.85),(.02,-.48,1.78),46,48),
    }

    def update(current):
        frame = max(0,current.frame_current-1)
        time = frame/config["fps"]
        beat = next((i for i in range(3) if frame < arrivals[i+1]),2)
        progress = (frame-arrivals[beat])/(arrivals[beat+1]-arrivals[beat])
        view = config["beats"][beat]["view"]
        start,end,aim,end_aim,wide,tight = camera_cues[view]
        blend = smooth(progress)
        camera.location = Vector(start).lerp(Vector(end),blend)
        camera.data.lens = wide+(tight-wide)*blend
        target(camera,Vector(aim).lerp(Vector(end_aim),blend))

        hornet_start = Vector((2.57,-1.01,2.63))
        landing = Vector((.15,-.61,1.415))
        approach = min(1,time/(converge_time*.79))
        pos = flight_path(hornet_start,landing,(-.02,-.89,.17),approach)
        hover = 1 - smooth((approach-.82)/.18)
        pos.z += (.034*math.sin(time*19)) * hover
        hornet.pose(pos,-1.31-.13*math.sin(time*3)*hover + .35*smooth((time-converge_time)/2.8),
                    .10*hover,hover,time,.11)

        for insect,origin,dest,begin,duration,arc,phase in insects:
            p = min(1,max(0,(time-begin)/duration))
            alpha = (phase+time*.27)*math.tau
            patrol = origin + Vector((.19*math.cos(alpha),.12*math.sin(alpha),.13*math.sin(alpha*1.27)))
            position = flight_path(patrol,dest,arc,p)
            settled = smooth((p-.83)/.17)
            wave = math.sin(phase*math.tau + time * (25+7*phase))
            position.z += .012*settled*wave
            yaw = look(origin,dest)
            inward = look(dest,Vector((.03,-.43,1.36)))
            turn = (inward - yaw + math.pi) % math.tau - math.pi
            insect.pose(position,yaw+settled*(turn + .65*math.sin(phase*math.tau)+.12*wave),
                        -.18*math.sin(math.pi*p) + settled*.22*math.cos(phase*math.tau),1-settled,time,phase)
        warmth = smooth((time-heat_time)/max(.2,(arrivals[-1]/config["fps"]-heat_time)*.60))
        glow.energy = warmth*(232 + 13*math.sin(time*9.1))
        contour.hide_render = warmth < .24
        contour.location = (.025,-.55,1.23)
        contour.scale = (1.0+.018*math.sin(time*5.1),)*3

    bpy.app.handlers.frame_change_pre.append(update)
    scene.frame_start = 1
    scene.frame_end = arrivals[-1]
    scene.frame_set(1)
    return scene


if __name__ == "__main__":
    config_file, output, width, height, mode, selection = sys.argv[sys.argv.index("--") + 1:]
    config = json.loads(Path(config_file).read_text(encoding="utf-8"))
    scene = build(config, Path(output), (int(width),int(height)), mode == "draft")
    if selection != "-":
        for frame in map(int,selection.split(",")):
            scene.frame_set(frame)
            scene.render.filepath = str(Path(output) / f"frame_{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
