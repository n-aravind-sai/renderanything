"""Taipei 101 728-Ton Tuned Mass Damper — Motion LAB 3D (Track C) Blender Scene.

Uses the workspace Motion LAB 3D helpers (`world.py`, `environment_lighting.py`,
`nov29_scene_helpers.py`) and appends `Motion LAB | Field technician` from
`deliverables/motion-lab-field-technician/field-technician.blend`.
"""

import json
import math
from pathlib import Path
import sys

import bpy
import gpu
from mathutils import Euler, Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = Path(__file__).resolve().parent
MOTION_3D = ROOT / "video_workflows/motion_labs_3d"
WORKFLOWS = ROOT / "video_workflows"
TECH_BLEND = ROOT / "deliverables/motion-lab-field-technician/field-technician.blend"

for p in (str(MOTION_3D), str(WORKFLOWS)):
    if p not in sys.path:
        sys.path.insert(0, p)

from environment_lighting import rectangular_source, screen_indirect
from field_technician import aim
from nov29_scene_helpers import Technician
from pilatus_rtx_assets import material
from world import Stage, area, box, cylinder, empty, group, surface, tube

FPS = 30
SIZE = (1080, 1920)
RTX_NAME = "NVIDIA GeForce RTX 4050 Laptop GPU"

# Structural bay geometry in meters (centered on 88F deck center = (0, 0, 0) inside tower frame)
DECK_Z = 0.0
PIVOT_Z = 14.5          # 92F structural suspension crown
SPHERE_REST_Z = 4.35    # 88F sphere center elevation
SPHERE_R = 2.75         # 5.5 m diameter gold steel TMD sphere
SLAB_HALF = 5.4         # 10.8 m half-width open structural bay
CABLE_ANCHOR_R = 4.05   # Top suspension bracket ring radius
SPHERE_CLEVIS_R = 2.30  # Anchors directly into sphere Upper Collar (r=2.34 @ z=+1.52)
DAMPER_ANCHOR_R = 4.65  # Deck damper base clevis radius
DAMPER_COLLAR_R = 2.52  # Anchors directly into sphere Lower Collar (r=2.55 @ z=-1.15)
DAMPER_COLLAR_Z = -1.15 # Offset below sphere center
RAIL_R = 4.55           # Observation deck perimeter railing radius

# Beat boundaries synced verbatim to taipei101_track_a/audio/words.json (600 frames @ 30 fps)
SHOT_HOOK = (0, 133)      # 0.00 - 4.43s: "Seven hundred tons of gold steel..."
SHOT_TYPHOON = (133, 309) # 4.43 - 10.30s: "In 2015, a super typhoon slammed Taipei 101..."
SHOT_DAMPER = (309, 440)  # 10.30 - 14.67s: "As the roof sways left, that ball swings right..."
SHOT_PAYOFF = (440, 600)  # 14.67 - 20.00s: "It swung three feet, saved the tower..."


def clamp(v, lo=0.0, hi=1.0):
    return min(hi, max(lo, v))


def ease(u):
    u = clamp(u)
    return u * u * (3.0 - 2.0 * u)


def mix(a, b, u):
    return a + (b - a) * u


def mix3(a, b, u):
    return tuple(mix(x, y, u) for x, y in zip(a, b))


def gpu_report():
    device = gpu.platform.renderer_get()
    backend = str(gpu.platform.backend_type_get())
    vendor = gpu.platform.vendor_get()
    print("VERIFIED_GPU", vendor, device, backend, flush=True)
    if device != RTX_NAME or backend != "VULKAN" or "NVIDIA" not in vendor:
        raise RuntimeError(f"Requested NVIDIA Vulkan RTX 4050, got {device} ({backend}, {vendor})")
    return {"renderer": device, "vendor": vendor, "backend": backend, "fallback": False}


def load_plan():
    words_path = ROOT / "taipei101_track_a/audio/words.json"
    data = json.loads(words_path.read_text(encoding="utf-8"))
    return {
        "count": 600,
        "fps": FPS,
        "words": data["words"],
        "beats": [
            {"id": "hook", "frame": 0, "stop": 133, "narration": data["shots"][0]["text"]},
            {"id": "typhoon", "frame": 133, "stop": 309, "narration": data["shots"][1]["text"]},
            {"id": "damper", "frame": 309, "stop": 440, "narration": data["shots"][2]["text"]},
            {"id": "payoff", "frame": 440, "stop": 600, "narration": data["shots"][3]["text"]},
        ],
    }


def make_palette():
    m = {
        "gold_plate": material("Gold Steel Plate", "d9a43d", metal=0.92, rough=0.23,
                               texture=("c28c28", "efc45c", 16.0, 0.025)),
        "gold_seam": material("Gold Dark Seam", "96681b", metal=0.85, rough=0.34),
        "steel_cable": material("Braided Steel Cable", "b4c1c9", metal=0.88, rough=0.25,
                                texture=("8d9ba3", "d0dbe0", 38.0, 0.06)),
        "chrome_rod": material("Hydraulic Piston Chrome", "e4ecf2", metal=0.96, rough=0.12),
        "damper_body": material("Hydraulic Damper Cylinder", "2f4252", metal=0.72, rough=0.31,
                                texture=("253542", "3f5669", 24.0, 0.03)),
        "damper_collar": material("Red Safety Accent Ring", "d44a34", metal=0.26, rough=0.38),
        "beam_dark": material("Structural Steel Truss", "2c3742", metal=0.72, rough=0.36,
                              texture=("222b34", "3b4957", 16.0, 0.04)),
        "beam_mid": material("Brushed Steel Deck Trim", "768794", metal=0.70, rough=0.32),
        "deck_tile": material("88F Observation Deck", "66707a", metal=0.10, rough=0.58,
                              texture=("555e66", "7c8791", 18.0, 0.04)),
        "wood_rail": material("Warm Timber Handrail", "966740", metal=0.04, rough=0.48,
                              texture=("754e2e", "b58254", 28.0, 0.04)),
        "bumper_rubber": material("Bumper Snubber Ring", "1c2229", metal=0.04, rough=0.68),
        "glass_tower": material("Taipei 101 Jade Curtain Glass", "397c84", metal=0.32, rough=0.22,
                                texture=("2c656c", "4f9ea6", 12.0, 0.02)),
        "facade_trim": material("Pagoda Aluminum Mullion", "98aab4", metal=0.78, rough=0.28),
        "tower_glow": material("Pagoda Warm Window Band", "ffd79c", metal=0.0, rough=0.3, emission=1.15),
        "city_dark": material("Taipei City Block Dark", "384552", metal=0.08, rough=0.66,
                              texture=("2a343e", "4e5e6e", 8.0, 0.05)),
        "city_light": material("Taipei City Tower Pale", "697682", metal=0.15, rough=0.56),
        "ground": material("Taipei Basin Ground", "2b333c", metal=0.02, rough=0.80),
        "bay_glow": material("Observation Bay Accent Strip", "ffe6b8", metal=0.0, rough=0.25, emission=3.4),
        "wind_streak": material("Typhoon Wind Streak", "d8eaf7", metal=0.0, rough=0.35, emission=0.85),
    }
    glass_rail = material("Observation Safety Glass", "88b5c4", metal=0.08, rough=0.06)
    glass_rail.surface_render_method = "BLENDED"
    glass_rail.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.14
    m["glass_rail"] = glass_rail

    cut_glass = material("Outer Curtain Cutaway", "468890", metal=0.20, rough=0.12)
    cut_glass.surface_render_method = "BLENDED"
    cut_glass.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.16
    m["cut_glass"] = cut_glass

    wind = m["wind_streak"]
    wind.surface_render_method = "BLENDED"
    wind.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.14
    return m


def point_cylinder_between(obj, p0, p1, radius=None):
    """Orient and stretch a Z-axis unit cylinder (height=1, radius=1) cleanly between p0 and p1."""
    v0, v1 = Vector(p0), Vector(p1)
    delta = v1 - v0
    length = max(0.001, delta.length)
    obj.location = (v0 + v1) * 0.5
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    sx = radius if radius is not None else obj.scale.x
    obj.scale = (sx, sx, length)


def make_unit_cylinder(name, mat, owner, parent=None, sides=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=1.0, depth=1.0)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    owner.objects.link(obj)
    obj.parent = parent
    return obj


def make_layered_sphere(name, radius, mat_gold, mat_seam, owner, parent):
    """Build the iconic 41-layer welded steel ball with beveled plate bands."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=26, radius=radius)
    ball = bpy.context.object
    ball.name = name
    ball.data.materials.append(mat_gold)
    ball.data.materials.append(mat_seam)
    for col in list(ball.users_collection):
        col.objects.unlink(ball)
    owner.objects.link(ball)
    ball.parent = parent

    # Alternate subtle seam material rings across horizontal welded plate bands
    for poly in ball.data.polygons:
        poly.use_smooth = True
        z_local = poly.center.z
        band = int(round((z_local + radius) / (radius * 2.0) * 20.0))
        if abs((z_local + radius) / (radius * 2.0) * 20.0 - band) < 0.10:
            poly.material_index = 1
        else:
            poly.material_index = 0

    # Machined upper & lower collar rings around the sphere
    for suffix, z_off, r_off, h in (("Upper", 1.52, 2.34, 0.24), ("Lower", -1.15, 2.55, 0.26)):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=48, minor_segments=14, major_radius=r_off, minor_radius=h * 0.45
        )
        ring_obj = bpy.context.object
        ring_obj.name = f"{name} {suffix} Collar"
        ring_obj.location = (0.0, 0.0, z_off)
        ring_obj.data.materials.append(mat_seam)
        for p in ring_obj.data.polygons:
            p.use_smooth = True
        for col in list(ring_obj.users_collection):
            col.objects.unlink(ring_obj)
        owner.objects.link(ring_obj)
        ring_obj.parent = ball

    return ball


def build_bay(owner, tower_root, m):
    """Construct the open-cutaway 87F-92F Taipei 101 damper bay."""
    bay_root = empty("Damper Bay Root", owner, tower_root)

    # 88F deck floor slab & recessed central pit ring
    box("88F Observation Deck Slab", (0, 0, -0.22), (SLAB_HALF * 2.15, SLAB_HALF * 2.15, 0.44),
        m["deck_tile"], owner, bay_root, bevel=0.025)
    # 87F lower bumper frame pit under the ball
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=14, major_radius=2.95, minor_radius=0.18)
    bumper = bpy.context.object
    bumper.name = "87F Bumper Snubber Ring"
    bumper.location = (0, 0, 0.16)
    bumper.data.materials.append(m["bumper_rubber"])
    for p in bumper.data.polygons:
        p.use_smooth = True
    for col in list(bumper.users_collection):
        col.objects.unlink(bumper)
    owner.objects.link(bumper)
    bumper.parent = bay_root

    # Structural roof slab at 92F + radial diagonal box columns (placed on back + corners so side view is open!)
    box("92F Crown Suspension Deck", (0, 0, PIVOT_Z + 0.36), (SLAB_HALF * 2.1, SLAB_HALF * 2.1, 0.72),
        m["beam_dark"], owner, bay_root, bevel=0.03)
    box("92F Front Header Beam", (0, -SLAB_HALF + 0.22, PIVOT_Z + 0.18), (SLAB_HALF * 2.02, 0.55, 0.48),
        m["beam_mid"], owner, bay_root, bevel=0.025)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * (SLAB_HALF - 0.35), sy * (SLAB_HALF - 0.35)
            box(f"Corner Mega-Column {sx:+d}{sy:+d}", (px, py, PIVOT_Z * 0.5),
                (0.72, 0.72, PIVOT_Z + 0.2), m["beam_dark"], owner, bay_root, bevel=0.03)
    # Warm ceiling perimeter light strips
    for sy in (-1, 1):
        box(f"Ceiling Light Strip Y{sy:+d}", (0, sy * 4.1, PIVOT_Z - 0.04), (7.6, 0.18, 0.08),
            m["bay_glow"], owner, bay_root, bevel=0.01)

    # Back-side curtain wall glazing + structural mullions (keeps camera front/side unobstructed)
    for ix in range(-4, 5):
        x = ix * 1.25
        box(f"Back Mullion {ix}", (x, 5.15, PIVOT_Z * 0.5), (0.12, 0.18, PIVOT_Z),
            m["beam_mid"], owner, bay_root, bevel=0.01)
    box("Back Curtain Glass", (0, 5.22, PIVOT_Z * 0.5), (10.3, 0.06, PIVOT_Z - 0.2),
        m["glass_rail"], owner, bay_root, bevel=0.0)

    # Observation deck circular glass safety railing (open toward close-up side camera in Beat 2)
    segments = 24
    for i in range(segments):
        a0 = (i / segments) * math.tau
        a1 = ((i + 1) / segments) * math.tau
        am = 0.5 * (a0 + a1)
        # Leave small rear gap only out of view? Keep full 360 low glass balustrade (1.1m tall), crystal clear!
        p0 = (RAIL_R * math.cos(a0), RAIL_R * math.sin(a0), 0.56)
        p1 = (RAIL_R * math.cos(a1), RAIL_R * math.sin(a1), 0.56)
        # Stanchion post every 2 segments
        if i % 2 == 0:
            cylinder(f"Rail Post {i}", (p0[0], p0[1], 0.0), (p0[0], p0[1], 1.12),
                     0.035, m["chrome_rod"], owner, bay_root, sides=12)
        # Timber handrail segment
        cylinder(f"Handrail {i}", (p0[0], p0[1], 1.12), (p1[0], p1[1], 1.12),
                 0.045, m["wood_rail"], owner, bay_root, sides=12)
        # Glass panel
        mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, 0.58)
        seg_len = Vector((p1[0] - p0[0], p1[1] - p0[1], 0)).length
        panel = box(f"Rail Glass {i}", mid, (seg_len, 0.025, 0.94), m["glass_rail"], owner, bay_root, bevel=0.004)
        panel.rotation_euler.z = am + math.pi * 0.5

    # 4 upper suspension anchor brackets on 92F ceiling + 8 lower hydraulic deck brackets on 88F deck
    cable_anchors = []
    for k in range(4):
        ang = math.radians(45 + 90 * k)
        ax, ay = CABLE_ANCHOR_R * math.cos(ang), CABLE_ANCHOR_R * math.sin(ang)
        box(f"92F Cable Clevis {k}", (ax, ay, PIVOT_Z - 0.16), (0.48, 0.48, 0.36),
            m["beam_mid"], owner, bay_root, bevel=0.02)
        cable_anchors.append((Vector((ax, ay, PIVOT_Z - 0.25)), ang))

    damper_anchors = []
    for k in range(8):
        ang = math.radians(22.5 + 45 * k)
        ax, ay = DAMPER_ANCHOR_R * math.cos(ang), DAMPER_ANCHOR_R * math.sin(ang)
        box(f"88F Damper Anchor {k}", (ax, ay, 0.22), (0.38, 0.38, 0.42),
            m["damper_body"], owner, bay_root, bevel=0.02)
        damper_anchors.append((Vector((ax, ay, 0.32)), ang))

    # Moving Pendulum Assembly (Sphere + Dynamic Cable Cylinders + 8 Hydraulic Cylinders/Rods)
    sphere = make_layered_sphere("Taipei 101 728-Ton Gold Sphere", SPHERE_R,
                                 m["gold_plate"], m["gold_seam"], owner, bay_root)

    # 8 braided cables (4 pairs around 4 suspension points)
    cables = []
    for k, (_, ang) in enumerate(cable_anchors):
        for pair in (-0.16, 0.16):
            c = make_unit_cylinder(f"Suspension Cable {k}_{pair:+.2f}", m["steel_cable"], owner, bay_root, sides=14)
            cables.append((c, k, pair, ang))

    # 8 hydraulic viscous dampers (outer dark cylinder from deck anchor + chrome piston rod from sphere collar)
    dampers = []
    for k, (_, ang) in enumerate(damper_anchors):
        cyl = make_unit_cylinder(f"Hydraulic Cylinder {k}", m["damper_body"], owner, bay_root, sides=18)
        collar = make_unit_cylinder(f"Damper Collar {k}", m["damper_collar"], owner, bay_root, sides=18)
        rod = make_unit_cylinder(f"Hydraulic Piston Rod {k}", m["chrome_rod"], owner, bay_root, sides=14)
        dampers.append((cyl, collar, rod, k, ang))

    return bay_root, sphere, cable_anchors, cables, damper_anchors, dampers


def build_exterior_tower(owner, tower_root, m):
    """Build Taipei 101's 8-tier stepped bamboo pagoda silhouette around the bay."""
    ext_root = empty("Taipei 101 Exterior Tower", owner, tower_root)
    # Center 88F cutaway bay is at z=0..15 in bay coordinates; place lower tiers below z=0 and crown above z=15!
    # Scale for exterior wide establishing view: bay width is ~10.8m; real Taipei 101 tier width at top is ~38m,
    # scaled cleanly so the glowing 87F-92F damper bay is clearly readable inside the upper pagoda tier!
    tier_h = 18.0
    # Lower 6 pagoda buckets below z = -1.5
    for idx in range(6):
        z_bot = -1.5 - (idx + 1) * tier_h
        w_bot = 11.4 + idx * 0.45
        w_top = 13.6 + idx * 0.45
        cx = 0.0
        # Stepped flared pagoda segment via 8-vert frustum mesh
        hb, ht = w_bot * 0.5, w_top * 0.5
        zt = z_bot + tier_h - 0.55
        verts = [
            (-hb, -hb, z_bot), (hb, -hb, z_bot), (hb, hb, z_bot), (-hb, hb, z_bot),
            (-ht, -ht, zt), (ht, -ht, zt), (ht, ht, zt), (-ht, ht, zt),
        ]
        faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
        surface(f"Pagoda Tier Lower {idx}", verts, faces, m["glass_tower"], owner, ext_root)
        # Warm floor-band strip + corner aluminum belt so facade reads sharply in typhoon daylight
        box(f"Pagoda Tier Belt {idx}", (cx, 0, zt + 0.15), (w_top + 0.5, w_top + 0.5, 0.9),
            m["facade_trim"], owner, ext_root, bevel=0.05)
        box(f"Pagoda Tier Window Glow {idx}", (cx, 0, z_bot + tier_h * 0.55),
            (w_top - 0.85, w_top - 0.85, 0.38), m["tower_glow"], owner, ext_root, bevel=0.0)

    # Tier surrounding the 87F-92F bay (open cutaway mullions + translucent jade glazing strips on corners)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f"Bay Facade Pier {sx:+d}{sy:+d}", (sx * 5.65, sy * 5.65, 7.2),
                (1.1, 1.1, 16.0), m["facade_trim"], owner, ext_root, bevel=0.04)

    # Crown tier + signature octagonal spire above PIVOT_Z
    box("Upper Observatory Tier", (0, 0, 19.2), (11.2, 11.2, 7.6), m["glass_tower"], owner, ext_root, bevel=0.12)
    box("Upper Observatory Window Glow", (0, 0, 19.5), (11.45, 11.45, 0.36), m["tower_glow"], owner, ext_root, bevel=0.0)
    box("Crown Observatory Cornice", (0, 0, 23.4), (12.2, 12.2, 1.2), m["facade_trim"], owner, ext_root, bevel=0.08)
    box("Spire Pedestal Box", (0, 0, 26.8), (6.4, 6.4, 6.2), m["glass_tower"], owner, ext_root, bevel=0.10)
    cylinder("Taipei 101 Crown Spire Base", (0, 0, 29.8), (0, 0, 39.5), 1.45, m["facade_trim"], owner, ext_root, sides=16)
    cylinder("Taipei 101 Crown Spire Tip", (0, 0, 39.5), (0, 0, 51.0), 0.45, m["chrome_rod"], owner, ext_root, sides=16)
    return ext_root


def build_city_env(owner, m):
    """Distant Taipei skyline blocks anchored well below the bay (-115m) + storm wind streaks."""
    env_root = empty("Taipei Skyline & Wind", owner)
    base_z = -112.0
    box("Taipei Urban Basin Floor", (0, 0, base_z - 1.0), (420, 420, 2.0), m["ground"], owner, env_root, bevel=0.0)
    grid_specs = [
        (-52, 42, 16, 16, 48), (-28, 56, 14, 15, 62), (24, 52, 18, 15, 58), (52, 40, 15, 18, 44),
        (-64, 12, 18, 16, 52), (-36, 18, 13, 14, 38), (36, 16, 15, 16, 49), (66, 8, 16, 18, 41),
        (-56, -24, 16, 18, 46), (-28, -32, 15, 14, 34), (28, -30, 14, 15, 39), (58, -26, 18, 16, 47),
        (-16, 72, 20, 14, 54), (18, 76, 18, 14, 50), (-84, 28, 18, 22, 42), (86, 24, 20, 20, 40),
    ]
    for i, (x, y, w, d, h) in enumerate(grid_specs):
        mat = m["city_dark"] if i % 2 == 0 else m["city_light"]
        box(f"City Tower {i}", (x, y, base_z + h * 0.5), (w, d, h), mat, owner, env_root, bevel=0.12)

    # Procedural slanted wind-gust wisps for the Typhoon shot
    streaks = []
    for k in range(16):
        z = -12.0 + k * 3.6
        y = -20.0 + (k % 5) * 9.0
        s = cylinder(f"Wind Streak {k}", (-36.0, y, z + 0.9), (-22.0 + (k % 3) * 3.0, y, z),
                     0.042, m["wind_streak"], owner, env_root, sides=8)
        streaks.append((s, y, z, 1.0 + (k % 4) * 0.25))
    return env_root, streaks


class TaipeiStage(Stage):
    def __init__(self, plan):
        super().__init__(plan, (0.34, 0.52, 0.72))
        self.scene.camera.data.clip_start = 0.08
        self.scene.camera.data.clip_end = 600.0

        # Sky + sun matched lighting (clear afternoon baseline; dynamically modulated per storm beat)
        world_tree = self.scene.world.node_tree
        self.sky_node = world_tree.nodes.new("ShaderNodeTexSky")
        self.sky_node.sky_type = "HOSEK_WILKIE"
        sun_az = math.radians(38.0)
        sun_el = math.radians(28.0)
        sun_dir = Vector((math.cos(sun_el) * math.cos(sun_az),
                          math.cos(sun_el) * math.sin(sun_az), math.sin(sun_el)))
        self.sky_node.sun_direction = sun_dir
        self.bg_node = world_tree.nodes.get("Background")
        self.bg_node.inputs["Strength"].default_value = 0.52
        world_tree.links.new(self.sky_node.outputs["Color"], self.bg_node.inputs["Color"])

        # Direct directional sun + soft bay skylight fill + warm bay accent
        sun_data = bpy.data.lights.new("Taipei Afternoon Sun", "SUN")
        sun_data.energy = 3.2
        sun_data.color = (1.0, 0.92, 0.80)
        sun_data.angle = math.radians(1.6)
        self.sun = bpy.data.objects.new(sun_data.name, sun_data)
        self.lighting.objects.link(self.sun)
        self.sun.rotation_euler = (-sun_dir).to_track_quat("-Z", "Y").to_euler()

        self.bay_fill = rectangular_source(
            self, "Bay Skylight Opening", (0.0, -7.2, 6.2), (0.0, 0.0, 3.8),
            energy=420.0, width=8.5, height=9.5, color=(0.76, 0.88, 1.0)
        )
        self.bay_warm = area(
            "Sphere Specular Key", (4.6, -5.8, 7.6), (0.0, 0.0, 4.2),
            650.0, 4.2, (1.0, 0.89, 0.72), self.lighting
        )
        self.bay_rim = area(
            "Back Rim Accent", (-4.8, 4.2, 7.5), (0.0, 0.0, 4.0),
            340.0, 3.6, (0.64, 0.84, 1.0), self.lighting
        )

        # Construct collections
        self.m = make_palette()
        self.bay_col = group("Taipei 101 Damper Bay")
        self.ext_col = group("Taipei 101 Exterior Tower")
        self.env_col = group("Taipei City & Typhoon Atmosphere")

        self.tower_root = empty("Taipei 101 Structural Pivot", self.bay_col)
        # Pivot slightly below the bay so bending rotates the whole upper spire naturally
        self.tower_root.location = (0.0, 0.0, 0.0)

        (self.bay_root, self.sphere, self.cable_anchors, self.cables,
         self.damper_anchors, self.dampers) = build_bay(self.bay_col, self.tower_root, self.m)
        self.ext_root = build_exterior_tower(self.ext_col, self.tower_root, self.m)
        self.env_root, self.streaks = build_city_env(self.env_col, self.m)

        # Append Motion LAB | Field technician on 88F observation deck OUTSIDE the safety railing
        self.tech = Technician()
        self.tech.rig.parent = self.bay_root
        # Distance from center = sqrt(3.70^2 + 3.70^2) = 5.23 m > RAIL_R (4.55 m), on deck slab (5.83 m)
        self.tech_pos = Vector((-3.68, -3.68, DECK_Z + 0.01))

        screen_indirect(self.scene, bounce_distance=4.5)

    def apply(self, frame):
        t = frame / FPS
        # 1. Physics & Motion Law synced directly to narration words.json:
        # Hook (0..133): subtle residual ambient micro-tremor so sphere feels live and heavy
        # Typhoon (133..309): storm hits -> tower flexes up to ~4.8 deg sideways, sphere counter-sways
        # Damper (309..440): TIME-SLOWED continuous side cutaway showing left roof sway <-> right sphere swing
        # Payoff (440..600): final ~1.0 m peak swing damping smoothly down to sunny calm on deck

        if frame < 133:
            u = frame / 133.0
            storm = 0.08 * ease(u)
            tower_sway_x = 0.14 * math.sin(t * 1.4)
            ball_x = -0.18 * math.sin(t * 1.4 - 0.5)
            ball_y = 0.06 * math.cos(t * 1.1)
            tower_tilt = math.radians(0.25 * math.sin(t * 1.4))
            tech_visible = True
            ext_visible = True
        elif frame < 309:
            u = (frame - 133) / 176.0
            storm = 0.25 + 0.75 * ease(u * 2.2)
            gust = math.sin((frame - 133) / 28.0 * math.pi)
            tower_tilt = math.radians(4.8 * storm * gust)
            tower_sway_x = 0.85 * storm * gust
            ball_x = -0.95 * storm * gust
            ball_y = 0.18 * storm * math.sin(t * 1.7)
            tech_visible = False
            ext_visible = True
        elif frame < 440:
            # Continuous side proof: time-slowed clear oscillation!
            # Wait: "As the roof sways left (~10.9s), that ball swings right (~12.4s)"
            # Frame 309..348: roof translates LEFT (-X) strongly; ball lags/swings RIGHT (+X) relative to deck!
            # Frame 348..405: reverses cleanly so roof moves RIGHT (+X) and ball swings LEFT (-X)!
            # Frame 405..440: settles into next half-swing cleanly without abrupt snap.
            u = (frame - 309) / 131.0
            storm = 0.92 - 0.25 * u
            phase_angle = u * math.tau * 0.92 - 0.18
            # In camera looking from -Y toward +Y: -X is screen LEFT, +X is screen RIGHT!
            roof_shift = -1.15 * math.sin(phase_angle)   # starts going negative (-X = LEFT)
            tower_sway_x = roof_shift * 0.55
            tower_tilt = math.radians(-2.2 * math.sin(phase_angle))
            # Counter-phase relative ball excursion inside the bay (clearly pushes right as roof goes left!)
            ball_x = 1.25 * math.sin(phase_angle)
            ball_y = 0.04 * math.sin(phase_angle * 2.0)
            tech_visible = False
            ext_visible = False   # Clean side cutaway without exterior cladding occluding the proof
        else:
            u = (frame - 440) / 160.0
            storm = max(0.0, 0.72 * (1.0 - ease(u * 1.35)))
            decay = (1.0 - ease(u * 0.92))
            osc = math.sin(u * math.tau * 1.35)
            tower_tilt = math.radians(1.1 * decay * osc)
            tower_sway_x = 0.35 * decay * osc
            ball_x = 1.02 * decay * osc   # ~3.3 ft (1.0 m) swing settling cleanly
            ball_y = 0.10 * decay * math.cos(u * math.tau)
            tech_visible = True
            ext_visible = False if frame < 515 else True

        # Atmosphere / lighting response to storm level (keep exterior facade clearly readable even in storm)
        self.bg_node.inputs["Strength"].default_value = mix(0.62, 0.42, storm)
        self.sun.data.energy = mix(3.4, 1.75, storm)
        self.sun.data.color = mix3((1.0, 0.92, 0.80), (0.76, 0.86, 1.0), storm)
        self.bay_fill.data.energy = mix(460.0, 340.0, storm)
        self.ext_col.hide_render = not ext_visible

        # Animate wind streaks during Typhoon shot (visible only outside when storm is active)
        show_wind = (145 <= frame <= 309)
        for s, y, z, spd in self.streaks:
            s.hide_render = not show_wind
            if show_wind:
                x_pos = -42.0 + ((t * 48.0 * spd + abs(z) * 3.1) % 84.0)
                s.location = (x_pos, y, z)

        # Transform structural tower pivot (bends sideways cleanly)
        self.tower_root.location = (tower_sway_x, 0.0, 0.0)
        self.tower_root.rotation_euler = (0.0, tower_tilt, 0.0)

        # Position sphere cleanly along pendulum arc suspended from PIVOT_Z
        cable_len = PIVOT_Z - SPHERE_REST_Z
        xy_dist_sq = min(cable_len * 0.45, ball_x * ball_x + ball_y * ball_y)
        pendulum_z = PIVOT_Z - math.sqrt(max(1.0, cable_len * cable_len - xy_dist_sq))
        sphere_local = Vector((ball_x, ball_y, pendulum_z))
        self.sphere.location = sphere_local
        # Slight physical pendulum tilt following the suspension cables
        tilt_y = math.atan2(ball_x, cable_len)
        tilt_x = -math.atan2(ball_y, cable_len)
        self.sphere.rotation_euler = (tilt_x, tilt_y, 0.0)

        # Exact 3D joint kinematics for cables & hydraulic viscous dampers (0 mm gap!)
        rot_mat = Euler((tilt_x, tilt_y, 0.0), "XYZ").to_matrix()
        for cyl, k, pair_off, ang in self.cables:
            anchor_top = self.cable_anchors[k][0]
            tangent = Vector((-math.sin(ang), math.cos(ang), 0.0)) * pair_off
            p_top = anchor_top + tangent
            local_attach = Vector((SPHERE_CLEVIS_R * math.cos(ang), SPHERE_CLEVIS_R * math.sin(ang), 1.52)) + tangent
            p_bot = sphere_local + (rot_mat @ local_attach)
            point_cylinder_between(cyl, p_top, p_bot, radius=0.048)

        for cyl, collar, rod, k, ang in self.dampers:
            p_base = self.damper_anchors[k][0]
            local_attach = Vector((DAMPER_COLLAR_R * math.cos(ang), DAMPER_COLLAR_R * math.sin(ang), DAMPER_COLLAR_Z))
            p_tip = sphere_local + (rot_mat @ local_attach)
            span = p_tip - p_base
            dir_v = span.normalized()
            # Outer barrel spans 56% of nominal length from base; collar sits at barrel end; chrome rod spans rest
            barrel_len = 2.05
            p_barrel_end = p_base + dir_v * barrel_len
            point_cylinder_between(cyl, p_base, p_barrel_end, radius=0.115)
            point_cylinder_between(collar, p_barrel_end - dir_v * 0.08, p_barrel_end + dir_v * 0.04, radius=0.145)
            point_cylinder_between(rod, p_barrel_end - dir_v * 0.15, p_tip, radius=0.055)

        # Update Field technician (visible in opening Hook deck & closing Payoff deck)
        for obj in self.tech.owner.objects:
            obj.hide_render = not tech_visible
        if tech_visible:
            # Local forward in field-technician.blend is -Y after base_rotation:
            # heading = atan2(dx, -dy) rotates -Y directly onto (dx, dy)!
            to_sphere = Vector((sphere_local.x - self.tech_pos.x, sphere_local.y - self.tech_pos.y, 0.0))
            heading = math.atan2(to_sphere.x, -to_sphere.y)
            self.tech.pose(self.tech_pos, heading, None)
            bpy.context.view_layer.update()
            # Natural relaxed stance in rig local space (immune to world heading):
            # Both arms hang down naturally beside torso with relaxed elbow bend
            rig = self.tech.rig
            rm = rig.matrix_world.to_3x3()
            for side in ("R", "L"):
                upper = rig.pose.bones[f"UpperArm.{side}"]
                lower = rig.pose.bones[f"LowerArm.{side}"]
                s_x = 0.11 if upper.head.x > 0 else -0.11
                aim(rig, upper, rm @ Vector((s_x, -0.06, -0.99)).normalized())
                aim(rig, lower, rm @ Vector((s_x * 0.4, -0.34, -0.94)).normalized())
            world_sphere = self.bay_root.matrix_world @ sphere_local
            self.tech.look(world_sphere)

        # Camera choreography (smooth vertical 9:16 portrait framing matched to words.json beats)
        if frame < 133:
            # Beat 0 (Hook): open inside 88F deck showing Technician + towering 728-ton Gold Ball,
            # push closer onto the braided cables + gold steel plates
            u = ease(frame / 132.0)
            eye = mix3((-5.4, -10.6, 2.25), (-4.0, -7.8, 3.95), u)
            target = mix3((0.0, 0.0, 3.35), (0.25, 0.0, 4.45), u)
            lens = mix(25.5, 30.0, u)
            self.view(eye, target, lens)
        elif frame < 309:
            # Beat 1 (Typhoon): pull out smoothly to exterior pagoda skyline & hold swaying crown + glowing bay
            if frame < 175:
                v = ease((frame - 133) / 42.0)
                eye = mix3((-4.0, -7.8, 3.95), (-26.0, -52.0, 12.0), v)
                target = mix3((0.25, 0.0, 4.45), (0.0, 0.0, 2.0), v)
                lens = mix(30.0, 26.0, v)
            else:
                v = ease((frame - 175) / 134.0)
                eye = mix3((-26.0, -52.0, 12.0), (-21.0, -45.0, 14.5), v)
                target = mix3((0.0, 0.0, 2.0), (0.0, 0.0, 6.0), v)
                lens = mix(26.0, 28.0, v)
            self.view(eye, target, lens)
        elif frame < 440:
            # Beat 2 (Damper Side Cutaway Proof): full height continuous side elevation exposing
            # 92F swaying ceiling slab + top clevises, braided cables, counter-swinging 728t ball, and hydraulic dampers!
            u = ease((frame - 309) / 130.0)
            eye = mix3((0.0, -21.8, 7.1), (0.0, -21.2, 7.1), u)
            target = (0.0, 0.0, 7.1)
            self.view(eye, target, 25.5)
        else:
            # Beat 3 (Payoff): arc smoothly from settling swing into sunlit observation deck with Technician
            if frame < 485:
                v = ease((frame - 440) / 45.0)
                eye = mix3((0.0, -21.2, 7.1), (-5.2, -10.6, 2.35), v)
                target = mix3((0.0, 0.0, 7.1), (-0.2, 0.0, 3.30), v)
                lens = mix(25.5, 25.5, v)
            else:
                v = ease((frame - 485) / 115.0)
                eye = mix3((-5.2, -10.6, 2.35), (-5.4, -10.6, 2.25), v)
                target = mix3((-0.2, 0.0, 3.30), (0.0, 0.0, 3.35), v)
                lens = mix(25.5, 25.5, v)
            self.view(eye, target, lens)

        bpy.context.view_layer.update()
        # Project anchor points for 2D Motion LAB callouts & subtitle safety
        world_sphere = self.bay_root.matrix_world @ sphere_local
        world_damper = self.bay_root.matrix_world @ (sphere_local + Vector((2.6, -1.2, -1.15)))
        world_cable = self.bay_root.matrix_world @ Vector((2.8, -2.5, 9.8))
        world_tech = self.bay_root.matrix_world @ (self.tech_pos + Vector((0.0, 0.0, 1.72)))
        return {
            "sphere": self.project(world_sphere),
            "damper": self.project(world_damper),
            "cable": self.project(world_cable),
            "tech": self.project(world_tech) if tech_visible else None,
        }


def configure_scene(scene, percent=100, samples=16, fmt="JPEG"):
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = samples
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = percent
    scene.render.fps = FPS
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.24
    scene.render.use_file_extension = True
    if fmt == "PNG":
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGB"
        scene.render.image_settings.compression = 12
    else:
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 95


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", required=True, help="e.g. 20,185,335,520 or 0-599")
    parser.add_argument("--out", required=True, help="Output folder inside taipei101_track_c")
    parser.add_argument("--percent", type=int, default=100)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--save-blend", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)

    out_dir = WORK_DIR / args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_scene(scene, percent=args.percent, samples=args.samples, fmt="JPEG")

    plan = load_plan()
    stage = TaipeiStage(plan)
    stage.apply(0)

    if args.save_blend:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(WORK_DIR / "scene.blend"))

    numbers = []
    for part in args.frames.split(","):
        a, _, b = part.partition("-")
        numbers.extend(range(int(a), int(b or a) + 1))

    anchors_path = out_dir / "anchors.json"
    anchors = json.loads(anchors_path.read_text(encoding="utf-8")) if anchors_path.exists() else {}

    gpu_verified = False
    for idx, f in enumerate(numbers):
        scene.frame_set(f + 1)
        anchors[str(f)] = stage.apply(f)
        scene.render.filepath = str(out_dir / f"{f:04}.jpg")
        bpy.ops.render.render(write_still=True)
        if not gpu_verified:
            report = gpu_report()
            (out_dir / "gpu.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            gpu_verified = True
        if idx % 25 == 0 or idx == len(numbers) - 1:
            print(f"RENDERED frame {f:04} ({idx + 1}/{len(numbers)})", flush=True)

    tmp = out_dir / "anchors.next"
    tmp.write_text(json.dumps(anchors, separators=(",", ":")), encoding="utf-8")
    tmp.replace(anchors_path)


if __name__ == "__main__":
    main()
