"""Render a dramatic 3D macro wildlife explainer: Mantis stalking Cicada stalking Bug."""

import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector, Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_scene import area, material, smooth, target

from wildlife_scene import Mesh, grain, instance


BRANCH = (
    (-.95, -3.5, .94, .30), (-.64, -2.7, 1.04, .28), (-.44, -2.1, 1.13, .26),
    (-.20, -1.43, 1.20, .24), (.015, -.74, 1.26, .22), (.235, 0, 1.33, .205),
    (.445, .72, 1.40, .187), (.685, 1.52, 1.47, .160), (.944, 2.38, 1.51, .105),
)


def perch(y, side=0.0):
    for start, end in zip(BRANCH, BRANCH[1:]):
        if y <= end[1]:
            break
    p = min(1, max(0, (y-start[1])/(end[1]-start[1])))
    x, z, radius = (start[i] + (end[i]-start[i])*p for i in (0,2,3))
    return Vector((x+side*radius, y, z+radius*math.sqrt(max(0, 1-side**2))))


def build_branch_and_leaves(rng):
    bark = grain("Branch bark", ((.041,.023,.012),(.26,.132,.057)), (5.1,.54,5.1))
    leaves = [
        material("Leaf sun side",(.13,.34,.041),.47),
        material("Leaf shade side",(.059,.195,.029),.54),
        material("Leaf veins",(.27,.39,.059),.52),
    ]
    trunk = Mesh([bark])
    rings = []
    for x,y,z,r in BRANCH:
        rings.append(trunk.ring([
            (x+r*math.cos(math.tau*i/28), y, z-r*math.sin(math.tau*i/28)) for i in range(28)
        ]))
    for a,b in zip(rings,rings[1:]):
        trunk.bridge(a,b,0,True)
    trunk.face(rings[0][::-1],0)
    trunk.face(rings[-1],0)
    canopy = Mesh(leaves)
    for y, delta,length in ((.78,(-.46,.22,.19),.40),(1.20,(.17,.36,-.12),.52),
                            (.37,(-.43,.18,.21),.43),(-.96,(-.62,-.04,.36),.52),
                            (-2.0,(-.62,.25,.43),.64),(-2.49,(.40,-.19,-.18),.50),
                            (.93,(.51,.05,-.10),.35),(-3.12,(-.45,.13,.08),.48)):
        root = perch(y)-Vector((0,0,.28))
        stem = root+Vector(delta)
        trunk.rod(root,stem,.037,.009,0)
        direction = Vector(delta).normalized()
        side = direction.cross(Vector((0,0,1))).normalized()
        normal = side.cross(direction)
        verts = [stem]
        for sign in (1,-1):
            fractions = (.18,.36,.55,.74) if sign==1 else (.74,.55,.36,.18)
            for f in fractions:
                width = math.sin(math.pi*f)*(.25 if f in (.36,.74) else .19)
                verts.append(stem+length*(f*direction+sign*width*side))
            if sign==1:
                verts.append(stem+direction*length)
        edge = canopy.ring(verts)
        hub = canopy.ring([stem+length*(.44*direction+.086*normal)])[0]
        for i in range(len(edge)):
            canopy.face((hub,edge[i],edge[(i+1)%len(edge)]),int(i>=5),True)
        mid = stem+length*(.48*direction+.086*normal)
        tip = stem+direction*length
        canopy.rod(stem,mid,.009,.004,2,5)
        canopy.rod(mid,tip,.004,.001,2,5)
        for i in (1,2,3,6,7,8):
            canopy.rod(mid,verts[i].lerp(mid,.24),.0038,.0012,2,4)
    trunk.object("Single tapered branch and leaf stems")
    canopy.object("Ridged woodland leaves")

    woods = material("Distant wood",(.058,.059,.021),.9)
    backdrop = Mesh([woods])
    for i in range(14):
        x,y = rng.uniform(-7,-2.6),rng.uniform(-8,7.5)
        backdrop.rod((x,y,-3),(x+rng.uniform(-.7,.7),y,5),rng.uniform(.14,.44),.082,0,7,False)
    backdrop.object("Out of focus woodland stems")
    greens = [material(f"Canopy light {i}",rgb,.85) for i,rgb in enumerate(
        ((.037,.113,.035),(.103,.235,.072),(.23,.37,.105),(.33,.39,.115),(.09,.185,.032)))]
    distant = Mesh(greens)
    for i in range(62):
        distant.ellipsoid((rng.uniform(-7.8,-3.6),rng.uniform(-9,8),rng.uniform(-3,5)),
                          (rng.uniform(.22,.78),rng.uniform(.23,1),rng.uniform(.2,.9)),i%len(greens),sides=7,rows=7)
    distant.object("Defocused canopy patches")


def build_aphid():
    """Creature 1: The tiny sap-feeding bug."""
    green = material("Aphid green", (0.32, 0.62, 0.18), roughness=0.31)
    amber = material("Aphid amber", (0.76, 0.54, 0.14), roughness=0.28)
    eye = material("Aphid eye", (0.04, 0.02, 0.02), roughness=0.15)
    legs = material("Aphid leg", (0.28, 0.45, 0.14), roughness=0.4)

    mesh = Mesh([green, amber, eye, legs])
    # Plump pearlescent abdomen
    mesh.ellipsoid((0, -0.012, 0), (0.022, 0.032, 0.020), 0)
    # Thorax
    mesh.ellipsoid((0, 0.022, 0.004), (0.016, 0.018, 0.015), 1)
    # Head & beak inserted into stem
    mesh.ellipsoid((0, 0.038, 0.006), (0.012, 0.012, 0.011), 1)
    mesh.rod((0, 0.042, 0.006), (0, 0.048, -0.014), 0.003, 0.001, 3, sides=4)
    # Black eyes
    for side in (-1, 1):
        mesh.ellipsoid((side * 0.010, 0.039, 0.011), (0.0035, 0.0035, 0.0035), 2)
        # Antennae
        mesh.rod((side * 0.006, 0.044, 0.012), (side * 0.024, 0.065, 0.028), 0.0015, 0.0006, 3, sides=4)
        # 3 wire legs
        for j, y_pos in enumerate((0.028, 0.012, -0.008)):
            knee = (side * 0.028, y_pos, 0.014)
            foot = (side * 0.034, y_pos - 0.006, -0.014)
            mesh.rod((side * 0.012, y_pos, 0), knee, 0.0025, 0.0015, 3, sides=4)
            mesh.rod(knee, foot, 0.0015, 0.0008, 3, sides=4)

    root = instance("Aphid", mesh.data("Aphid anatomy"))
    root.scale = (1.68,) * 3
    return root


def build_cicada():
    """Create the cicada body and its separately hinged wings."""
    chitin = material("Cicada carapace", (0.062, 0.048, 0.032), roughness=0.42)
    olive = material("Cicada olive pattern", (0.24, 0.28, 0.12), roughness=0.48)
    red_eye = material("Cicada compound eye", (0.62, 0.05, 0.02), roughness=0.18)
    wing_vein = material("Cicada wing veins", (0.18, 0.14, 0.08), roughness=0.40)

    # Translucent glass wings
    wing_glass = material("Cicada wing glass", (0.85, 0.90, 0.88), roughness=0.14)
    ws = wing_glass.node_tree.nodes.get("Principled BSDF")
    ws.inputs["Alpha"].default_value = 0.72
    ws.inputs["Coat Weight"].default_value = 0.55

    body_mesh = Mesh([chitin, olive, red_eye, wing_vein])
    # Broad stout head
    body_mesh.ellipsoid((0, 0.16, 0.02), (0.115, 0.085, 0.075), 0)
    # Bulging compound red eyes
    for side in (-1, 1):
        body_mesh.ellipsoid((side * 0.112, 0.165, 0.035), (0.036, 0.042, 0.042), 2, sides=12, rows=12)
        # Small antennae
        body_mesh.rod((side * 0.05, 0.22, 0.02), (side * 0.09, 0.28, 0.03), 0.005, 0.002, 3, sides=4)

    # Massive pronotum / thorax
    body_mesh.ellipsoid((0, 0.06, 0.035), (0.128, 0.11, 0.095), 1)
    body_mesh.ellipsoid((0, -0.06, 0.02), (0.118, 0.10, 0.085), 0)

    # Segmented abdomen
    body_mesh.ellipsoid((0, -0.22, -0.005), (0.105, 0.18, 0.078), 0,
                        stripe=lambda t: 1 if any(a < t < b for a, b in ((0.2, 0.32), (0.44, 0.56), (0.68, 0.80))) else 0,
                        sides=16, rows=20)

    root = instance("Cicada")
    instance("Cicada body", body_mesh.data("Cicada body"), root)
    wings = []
    for side in (-1, 1):
        wings_mesh = Mesh([wing_glass, wing_vein])
        # Roof-like angle
        w_root = (side * 0.05, 0.02, 0.07)
        w_mid = (side * 0.13, -0.22, 0.03)
        w_tip = (side * 0.08, -0.46, -0.04)
        w_inner = (side * 0.02, -0.28, 0.05)
        outline = [w_root, (side * 0.09, -0.08, 0.06), w_mid, (side * 0.12, -0.36, 0.0), w_tip, w_inner]
        ring_idx = wings_mesh.ring(outline)
        wings_mesh.face(ring_idx, 0, rounded=True)
        # Wing veins
        wings_mesh.rod(w_root, w_mid, 0.007, 0.004, 1, sides=4)
        wings_mesh.rod(w_mid, w_tip, 0.004, 0.002, 1, sides=4)
        wings_mesh.rod(w_root, w_inner, 0.005, 0.003, 1, sides=4)
        wings_mesh.rod(w_mid, w_inner, .003, .002, 1, sides=4)
        wings.append(instance("Hinged cicada wing", wings_mesh.data("Wing membrane and veins"), root))
    root.scale = (.98,) * 3
    walking = WalkingLegs(chitin, (0.10, -.025, -.145), .158, .71, .020, .009)
    return root, wings, walking


def build_mantis():
    """Creature 3: The giant emerald praying mantis stalking the cicada."""
    emerald = material("Mantis emerald", (0.13, 0.50, 0.08), roughness=0.32)
    pale = material("Mantis chartreuse", (0.28, 0.58, 0.14), roughness=0.36)
    eye = material("Mantis eye", (0.18, 0.55, 0.14), roughness=0.14)
    pupil = material("Mantis pseudopupil", (0.018, 0.032, 0.012), roughness=0.08)
    spines = material("Raptorial spines", (0.82, 0.68, 0.16), roughness=0.25)
    tegmina = material("Mantis tegmina wings", (0.15, 0.45, 0.09), roughness=0.40)

    # 1. Main body & walking legs
    body_mesh = Mesh([emerald, pale, tegmina, spines])
    # Long slender prothorax ("neck")
    body_mesh.rod((0, -0.15, 0.10), (0, 0.28, 0.32), 0.045, 0.038, 0, sides=12)
    # Pterothorax & abdomen
    body_mesh.ellipsoid((0, -0.32, 0.06), (0.065, 0.16, 0.055), 0)
    body_mesh.ellipsoid((0, -0.65, 0.01), (0.075, 0.26, 0.062), 1, sides=16, rows=20)
    # Leaf-like folded tegmina
    body_mesh.rod((0, -0.22, 0.11), (0, -0.92, -0.04), 0.068, 0.025, 2, sides=8)

    root = instance("Praying Mantis")
    instance("Mantis body", body_mesh.data("Mantis body"), root)

    # 2. Swiveling Triangular Head
    head_mesh = Mesh([emerald, eye, pupil])
    # Triangular wedge
    top_l = (-0.085, 0.02, 0.06)
    top_r = (0.085, 0.02, 0.06)
    chin = (0, 0.03, -0.07)
    back_l = (-0.07, -0.04, 0.04)
    back_r = (0.07, -0.04, 0.04)
    back_chin = (0, -0.03, -0.05)
    r_front = head_mesh.ring([top_l, top_r, chin])
    r_back = head_mesh.ring([back_l, back_r, back_chin])
    head_mesh.face(r_front, 0)
    head_mesh.face(r_back[::-1], 0)
    head_mesh.bridge(r_front, r_back, 0)

    # Massive multifaceted bulging compound eyes
    for side in (-1, 1):
        head_mesh.ellipsoid((side * 0.082, 0.015, 0.048), (0.034, 0.038, 0.034), 1, sides=12, rows=12)
        # Dark pseudopupil facing forward
        head_mesh.ellipsoid((side * 0.085, 0.048, 0.048), (0.012, 0.008, 0.012), 2, sides=8, rows=8)
        # Delicate twitching antennae
        head_mesh.rod((side * 0.025, 0.035, 0.055), (side * 0.065, 0.16, 0.14), 0.004, 0.001, 0, sides=4)

    head_obj = instance("Mantis head", head_mesh.data("Mantis head"), root)
    head_obj.location = Vector((0, 0.32, 0.34))

    root.scale = (1.08,) * 3
    walking = WalkingLegs(emerald, (-.235, -.49), .245, .83, .015, .006)
    arms = [GraspingLeg(side, emerald, spines) for side in (-1,1)]
    return root, head_obj, walking, arms


def segment_data(name, mat, width, tip, spine=None):
    mesh = Mesh([mat] if spine is None else [mat,spine])
    mesh.rod((0,0,0),(0,0,1),width,tip,0,8)
    if spine is not None:
        for i in range(4):
            z = .26+.15*i
            mesh.rod((0,-width*.60,z), (0,-width*2.8,z+.10), width*.31, width*.08,1,5)
    return mesh.data(name)


def aim_segment(obj, a, b):
    axis = b-a
    obj.location = a
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = axis.to_track_quat("Z","Y")
    obj.scale.z = axis.length


def from_body(root, point):
    local = Vector(point)
    local *= root.scale.x
    return root.location + root.rotation_euler.to_matrix() @ local


class WalkingLegs:
    def __init__(self, mat, rows, stride, stance, width, tip):
        self.rows, self.stride, self.stance = rows, stride, stance
        thigh = segment_data("Linked upper leg",mat,width,width*.72)
        shin = segment_data("Linked lower leg",mat,width*.71,tip)
        toe = segment_data("Linked tarsus",mat,tip,tip*.30)
        self.legs = [(side,i,instance("Upper leg",thigh),instance("Lower leg",shin),instance("Foot",toe))
                     for side in (-1,1) for i in range(len(rows))]

    def pose(self, root, y, flight=0.0):
        for side,i,thigh,shin,toe in self.legs:
            row = self.rows[i]
            phase = .5*((i+int(side==1))%2)
            cycle = y/self.stride+phase
            base = math.floor(cycle)
            stride_position = cycle-base
            swing = min(1,max(0,(stride_position-.59)/.41))
            anchor_y = (base-phase + .28 + smooth(swing))*self.stride + row*1.20
            foot = perch(anchor_y,side*self.stance)
            foot.z += .010 + .067*math.sin(math.pi*swing)
            hip = from_body(root,(side*.061,row,.025))
            folded = from_body(root,(side*.155,row-.10,-.069))
            foot = foot.lerp(folded,flight)
            knee = hip.lerp(foot,.51)+Vector((side*.10,-.045,.089))
            aim_segment(thigh,hip,knee)
            aim_segment(shin,knee,foot)
            aim_segment(toe,foot,foot+Vector((.016*side,.029,-.008)))


class GraspingLeg:
    def __init__(self, side, mat, spine):
        self.side = side
        self.coxa = instance("Mantis coxa",segment_data("Coxa mesh",mat,.026,.022))
        self.femur = instance("Mantis spined femur",segment_data("Femur mesh",mat,.032,.019,spine))
        self.tibia = instance("Mantis spined tibia",segment_data("Tibia mesh",mat,.019,.008,spine))

    def pose(self, root, preparation, extension):
        side = self.side
        shoulder = from_body(root,(side*.053,.247,.274))
        elbow = from_body(root,(side*(.145+.06*preparation),.374+.18*extension,.082+.085*extension))
        wrist = from_body(root,(side*.108,.291+.46*extension,.285+.031*preparation-.12*extension))
        claw = from_body(root,(side*.086,.441+.44*extension,.158-.10*extension))
        aim_segment(self.coxa,shoulder,elbow)
        aim_segment(self.femur,elbow,wrist)
        aim_segment(self.tibia,wrist,claw)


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

    scene.world = bpy.data.worlds.new("Forest canopy sky")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (.16,.27,.105,1)
    sky.inputs["Strength"].default_value = .37

    rng = random.Random(config.get("seed", 105))
    build_branch_and_leaves(rng)

    aphid = build_aphid()
    cicada, wings, cicada_legs = build_cicada()
    mantis, mantis_head, mantis_legs, forelegs = build_mantis()

    area("Broken canopy key", (2.4,-3.7,5.3), (0,0,1.5), 420, (1,.84,.63), 3.5)
    area("Cool skylight", (3.4,2.85,3.7), (0,-.3,1.6), 235, (.65,.85,1), 4.6)
    area("Warm wing rim", (-2.5,1.75,4.2), (0,-.4,1.7), 560, (1,.79,.42), 3.0)
    area("Distant canopy wash", (-3.8,1.7,6.4), (-4.4,1,0), 680, (.79,1,.56), 5.8)

    camera = instance("Wildlife macro camera", bpy.data.cameras.new("Wildlife macro camera"))
    scene.camera = camera
    camera.data.sensor_fit = "VERTICAL"
    camera.data.sensor_height = 32
    camera.data.clip_start = .035
    camera.data.dof.use_dof = True

    arrivals = [0]
    for beat in config["beats"]:
        arrivals.append(arrivals[-1]+round(beat["seconds"]*config["fps"]))

    camera_cues = {
        "prey": ((.80,-.25,.49),(.63,-.24,.46),64,68,9.0),
        "stalk": ((1.59,-.32,1.02),(1.52,-.05,.85),39,42,6.3),
        "shadow": ((1.94,1.49,1.00),(1.78,1.33,.76),41,43,7.0),
        "triangle": ((2.55,3.75,2.15),(2.58,3.48,1.96),32,36,9.2),
        "escape": ((2.06,1.69,1.21),(1.95,1.58,1.11),36,39,7.0),
    }

    def update(current):
        frame = max(0,current.frame_current-1)
        time = frame/config["fps"]
        index = next((i for i in range(len(config["beats"])) if frame<arrivals[i+1]),len(config["beats"])-1)
        view = config["beats"][index]["view"]
        progress = [(frame-a)/(b-a) for a,b in zip(arrivals,arrivals[1:])]
        p0,p1,p2,p3,p4 = (smooth(p) for p in progress)
        scurry = smooth((progress[3]-.56)/.37)
        launch = smooth((progress[4]-.066)/.12)
        flight_time = max(0,progress[4]-.066)
        recoil = smooth((progress[4]-.34)/.56)
        preparation = smooth((progress[3]-.28)/.68)
        strike = smooth((progress[4]-.088)/.12)*(1-.71*recoil)

        bug_y = .56+.11*p0+.035*p1+.095*p2+.33*scurry
        aphid.location = perch(bug_y,-.94*scurry)+Vector((0,0,.027+.002*math.sin(time*6.5)))
        aphid.rotation_euler = Euler((.08,-.78*scurry,-.29))

        cicada_y = -1.07+.13*p0+.52*p1+.33*p2+.18*p3
        cicada.location = perch(cicada_y)+Vector((0,0,.125+.008*math.sin(cicada_y*49)))
        cicada.location += Vector((.36*flight_time,1.85*flight_time,2.81*flight_time))
        cicada.rotation_euler = Euler((.09+.52*launch,-.08*launch,-.29+.06*launch*math.sin(time*8)))
        for side,wing in zip((-1,1),wings):
            flutter = math.sin(math.tau*time*10.8)
            wing.rotation_euler = Euler((-.075*launch,-side*launch*(.20+flutter*.44),side*launch*1.12))
        cicada_legs.pose(cicada,cicada_y,launch)
        # Once the cicada passes the composition, keep any defocused limb edges out of frame.
        culled = progress[4]>.72
        cicada.hide_render = culled
        for obj in cicada.children:
            obj.hide_render = culled
        for _,_,upper,lower,toe in cicada_legs.legs:
            for obj in (upper,lower,toe):
                obj.hide_render = culled

        mantis_y = -2.34+.16*p0+.21*p1+.68*p2+.62*p3+.25*p4+.25*strike
        sway = math.sin(time*math.tau*.57)
        mantis.location = perch(mantis_y)+Vector((.027*sway,0,.214-.082*strike))
        mantis.rotation_euler = Euler((.049+.11*strike,.059*sway,-.29+.047*sway))
        mantis_head.rotation_euler = Euler((-.08-.22*preparation-.20*strike,0,.16*math.sin(time*1.7)))
        mantis_legs.pose(mantis,mantis_y)
        for arm in forelegs:
            arm.pose(mantis,preparation,strike)

        if view == "prey":
            focus = aphid.location+Vector((0,.019,.032))
        elif view == "stalk":
            focus = cicada.location+Vector((0,-.035,.018))
        elif view == "shadow":
            focus = from_body(mantis,(0,-.047,.227))
        elif view == "triangle":
            focus = perch(-.43+.22*p3)+Vector((0,0,.16))
        else:
            focus = perch(-.12+.07*p4)+Vector((0,0,.34))
        start,end,lens_start,lens_end,aperture = camera_cues[view]
        blend = smooth(progress[index])
        camera.location = focus+Vector(start).lerp(Vector(end),blend)
        camera.data.lens = lens_start+(lens_end-lens_start)*blend
        camera.data.dof.aperture_fstop = aperture
        camera.data.dof.focus_distance = (focus-camera.location).length
        target(camera,focus)

    bpy.app.handlers.frame_change_pre.append(update)
    scene.frame_start = 1
    scene.frame_end = arrivals[-1]
    scene.frame_set(1)
    return scene


if __name__ == "__main__":
    config_file, output, width, height, mode, selection = sys.argv[sys.argv.index("--") + 1:]
    config = json.loads(Path(config_file).read_text(encoding="utf-8"))
    scene = build(config, Path(output), (int(width), int(height)), mode == "draft")
    if selection != "-":
        for frame in map(int, selection.split(",")):
            scene.frame_set(frame)
            scene.render.filepath = str(Path(output) / f"frame_{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
