"""3D Blender scene for the differential dry-pipe fire sprinkler valve Short."""

import math
import random

import bpy
from mathutils import Vector

from environment_lighting import rectangular_source
from nov29_scene_helpers import Technician
from world import Mesh, Stage, area, box, clamp, cylinder, ease, empty, fade, group, material, mix, ring, surface, tube


SEAT_Z = 1.02
WATER_R = 0.052
AIR_R = 0.135  # Annular area (0.135^2 - 0.052^2) / 0.052^2 ~= 5.74x (~6:1)
CLAPPER_PIVOT = Vector((-0.142, 0.0, SEAT_Z + 0.020))
SPRINKLER_Z = 2.02
DRAIN_HANDLE = Vector((0.22, -0.02, 1.46))


def o_list(obj):
    return [obj, *obj.children_recursive]


def set_visible(obj, visible):
    for item in o_list(obj):
        item.hide_render = not visible


def semi_cylinder(name, z0, z1, r_in, r_out, mat, owner, parent=None, segments=40, y_min=0.0):
    """Build a half-pipe or cutaway housing shell with clean flat section faces."""
    verts = []
    faces = []
    start_a = 0.0 if y_min >= 0 else math.pi
    end_a = math.pi if y_min >= 0 else math.tau
    for i in range(segments + 1):
        a = mix(start_a, end_a, i / segments)
        ca, sa = math.cos(a), math.sin(a)
        verts.extend((
            (r_in * ca, r_in * sa, z0),
            (r_out * ca, r_out * sa, z0),
            (r_out * ca, r_out * sa, z1),
            (r_in * ca, r_in * sa, z1),
        ))
    for i in range(segments):
        b = 4 * i
        for k in range(4):
            n = (k + 1) % 4
            faces.append((b + k, b + n, b + n + 4, b + k + 4))
    faces.append((3, 2, 1, 0))
    last = 4 * segments
    faces.append((last, last + 1, last + 2, last + 3))
    obj = surface(name, verts, faces, mat, owner, parent)
    for idx, poly in enumerate(obj.data.polygons):
        poly.use_smooth = idx < 4 * segments and (idx % 4 in (1, 3))
    return obj


def arrow_mesh(name, length, shaft_r, head_r, mat, owner, parent=None):
    """Create a +Z pointing 3D force arrow centered at its tail."""
    root = empty(name, owner, parent)
    shaft_len = max(0.02, length - head_r * 2.2)
    cylinder(f'{name} shaft', (0, 0, 0), (0, 0, shaft_len), shaft_r, mat, owner, root, sides=16)
    segs = 18
    verts = [(0, 0, shaft_len), (0, 0, length)]
    verts.extend((head_r * math.cos(i * math.tau / segs), head_r * math.sin(i * math.tau / segs), shaft_len)
                 for i in range(segs))
    faces = []
    for i in range(segs):
        v0, v1 = 2 + i, 2 + (i + 1) % segs
        faces.append((v0, v1, 1))
        faces.append((0, v1, v0))
    surface(f'{name} head', verts, faces, mat, owner, root)
    return root


def offset_ring(name, center_x, inner, outer, z0, z1, mat, owner, parent, segments=48):
    """Create an annular ring centered at (center_x, 0) in parent space."""
    coords = []
    for i in range(segments):
        a = i * math.tau / segments
        ca, sa = math.cos(a), math.sin(a)
        coords.extend((center_x + r * ca, r * sa, z)
                      for r, z in ((inner, z0), (outer, z0), (outer, z1), (inner, z1)))
    faces = [(4 * i + j, 4 * ((i + 1) % segments) + j, 4 * ((i + 1) % segments) + (j + 1) % 4, 4 * i + (j + 1) % 4)
             for i in range(segments) for j in range(4)]
    obj = surface(name, coords, faces, mat, owner, parent)
    for i, p in enumerate(obj.data.polygons):
        p.use_smooth = i % 4 in (1, 3)
    return obj


def gauge_assembly(name, pos, mat_brass, mat_face, mat_needle, mat_glass, owner, parent=None):
    """Build a dial pressure gauge facing -Y with a pivotable needle."""
    root = empty(name, owner, parent)
    root.location = pos
    cylinder(f'{name} stem', (0, 0, 0), (0, -0.055, 0), 0.014, mat_brass, owner, root, sides=16)
    cylinder(f'{name} bezel', (0, -0.045, 0), (0, -0.084, 0), 0.075, mat_brass, owner, root, sides=36, bevel=0.004)
    cylinder(f'{name} dial face', (0, -0.082, 0), (0, -0.0855, 0), 0.064, mat_face, owner, root, sides=36)
    ticks = Mesh()
    for i in range(9):
        ang = mix(-2.1, 2.1, i / 8)
        r0, r1 = 0.046, 0.057
        ticks.rod((r0 * math.sin(ang), -0.0865, r0 * math.cos(ang)),
                  (r1 * math.sin(ang), -0.0865, r1 * math.cos(ang)), 0.0024, mat_needle, sides=6)
    ticks.object(f'{name} dial ticks', owner, root)
    needle = empty(f'{name} needle pivot', owner, root)
    needle.location = (0, -0.0885, 0)
    box(f'{name} needle', (0, 0, 0.020), (0.007, 0.003, 0.046), mat_needle, owner, needle, bevel=0.001)
    cylinder(f'{name} needle', (0, 0.002, 0), (0, -0.005, 0), 0.008, mat_brass, owner, needle, sides=16)
    return root, needle


class DryPipeStage(Stage):
    def __init__(self, plan):
        super().__init__(plan, (0.19, 0.27, 0.36))
        self.scene.view_settings.exposure = 0.0
        self.scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.24
        self.camera.data.name = 'Riser room and differential valve cutaway'

        styles = {
            'concrete': ('3a4046', 0.04, 0.78, ('2d3237', '484f56', 14, 0.14)),
            'wall': ('565e66', 0.02, 0.80, ('484f56', '677078', 10, 0.12)),
            'stripe': ('242a30', 0.05, 0.65),
            'snow': ('d2e0ed', 0.02, 0.52, ('bed0e0', 'e8f2fa', 16, 0.10)),
            'red_cast': ('9b251c', 0.28, 0.36, ('7d1c15', 'b43126', 24, 0.09)),
            'pipe_gray': ('363f48', 0.62, 0.36, ('2b333b', '49535e', 18, 0.08)),
            'brass': ('d6a23e', 0.86, 0.25, ('b6842c', 'eab956', 30, 0.04)),
            'bronze': ('a06b38', 0.78, 0.30),
            'steel': ('9fb0bc', 0.82, 0.28),
            'rubber': ('171b1e', 0.04, 0.74),
            'dial': ('f0eadc', 0.04, 0.38),
            'needle': ('181e24', 0.12, 0.40),
            'glass': ('82b4cc', 0.10, 0.08),
            'water': ('1f7ed0', 0.08, 0.14, None, 0.20),
            'ice': ('9fdcff', 0.15, 0.20, ('85c9f2', 'd1f1ff', 22, 0.12), 0.25),
            'air_glow': ('4fd5f5', 0.05, 0.24, None, 0.75),
            'water_glow': ('2683ff', 0.05, 0.24, None, 0.75),
            'danger_glow': ('ff4a3d', 0.05, 0.25, None, 0.85),
            'bulb_red': ('e2352c', 0.05, 0.12, None, 0.90),
            'lamp_warm': ('ffe7b8', 0.02, 0.20, None, 1.5),
            'bollard': ('d9971a', 0.18, 0.40),
        }
        self.m = {}
        for k, spec in styles.items():
            if len(spec) == 5:
                col, met, rough, var, emit = spec
                self.m[k] = material(k, col, met, rough, var, emission=emit)
            else:
                self.m[k] = material(k, *spec)
        fade(self.m['glass'], 0.24)
        self.m['shell_front'] = material('Red cast front shell', '9b251c', 0.28, 0.36,
                                         ('7d1c15', 'b43126', 24, 0.09))
        fade(self.m['shell_front'], 1.0)
        self.m['water_cut'] = material('Cutaway water column', '1f7ed0', 0.08, 0.16, emission=0.22)
        fade(self.m['water_cut'], 0.88)

        self.room = group('Snowy parking garage riser room')
        self.valve = group('Differential dry-pipe valve assembly')
        self.naive = group('Naive 1-to-1 equal-area valve test')
        self.fx = group('Force vectors, air puffs, and spray')

        self.build_room()
        self.build_differential_valve()
        self.build_naive_valve()
        self.build_fx()

        self.tech = Technician()
        rectangular_source(self, 'Cool winter louver fill', (-2.0, -0.45, 1.55), (-0.1, 0.0, 1.15),
                           energy=85, width=1.2, height=1.4, color=(0.72, 0.86, 1.0))
        rectangular_source(self, 'Riser enclosure warm overhead key', (0.35, -1.25, 2.35), (0.05, 0.0, 1.15),
                           energy=115, width=1.0, height=0.8, color=(1.0, 0.90, 0.76))
        area('Cutaway interior bounce', (0.0, -1.40, 1.15), (0.0, 0.0, 1.10),
             38, 0.9, (0.94, 0.97, 1.0), self.lighting)
        area('Rim light behind riser', (-0.45, 0.50, 1.85), (0.0, 0.0, 1.15),
             48, 1.0, (0.85, 0.93, 1.0), self.lighting)

    def build_room(self):
        c = self.room
        box('Riser room concrete floor', (0, 0.2, -0.05), (7.0, 5.5, 0.10), self.m['concrete'], c, bevel=0.01)
        box('Concrete back wall right', (1.25, 0.68, 1.6), (4.0, 0.20, 3.3), self.m['wall'], c, bevel=0.01)
        box('Concrete back wall below louver', (-1.45, 0.68, 0.45), (1.4, 0.20, 0.95), self.m['wall'], c, bevel=0.01)
        box('Concrete back wall above louver', (-1.45, 0.68, 2.75), (1.4, 0.20, 1.0), self.m['wall'], c, bevel=0.01)
        # Grounding dado band along wall
        box('Wall base stripe', (0.4, 0.57, 0.88), (5.5, 0.02, 0.06), self.m['bollard'], c)
        box('Wall lower skirt', (0.4, 0.575, 0.42), (5.5, 0.015, 0.84), self.m['stripe'], c)

        # Exterior winter snow bank visible through left louver opening
        box('Snowy parking deck outside', (-1.7, 2.1, -0.02), (6.0, 3.0, 0.16), self.m['snow'], c, bevel=0.03)
        for z_slat in (1.05, 1.25, 1.45, 1.65, 1.85, 2.05):
            slat = box('Steel winter louver slat', (-1.30, 0.68, z_slat), (1.15, 0.14, 0.024),
                       self.m['pipe_gray'], c, bevel=0.004)
            slat.rotation_euler.x = -0.32
        box('Snow sill drift', (-1.30, 0.59, 0.93), (1.12, 0.18, 0.05), self.m['snow'], c, bevel=0.015)

        # Warm overhead industrial cage lamp
        box('Ceiling conduit bracket', (0.35, 0.10, 2.48), (0.35, 0.35, 0.06), self.m['pipe_gray'], c)
        cylinder('Cage lamp globe', (0.35, 0.10, 2.44), (0.35, 0.10, 2.34), 0.055, self.m['lamp_warm'], c, sides=20)
        # Safety yellow floor bollard beside technician
        cylinder('Floor safety bollard', (0.86, 0.25, 0.0), (0.86, 0.25, 0.72), 0.055,
                 self.m['bollard'], c, sides=24, bevel=0.008)

        # Main vertical riser piping
        cylinder('Lower water supply riser', (0, 0, 0.0), (0, 0, 0.84), 0.072,
                 self.m['red_cast'], c, sides=32, bevel=0.006)
        cylinder('Lower flange ring', (0, 0, 0.81), (0, 0, 0.85), 0.140,
                 self.m['red_cast'], c, sides=32, bevel=0.006)
        semi_cylinder('Upper dry riser rear half', 1.32, SPRINKLER_Z + 0.06, 0.058, 0.074,
                      self.m['red_cast'], c, segments=32, y_min=0.0)
        # Subtle side rim strips instead of full-front dithered glass so water fill reads razor-sharp
        cylinder('Upper riser sight edge left', (-0.064, -0.012, 1.35), (-0.064, -0.012, SPRINKLER_Z + 0.02),
                 0.005, self.m['steel'], c, sides=10)
        cylinder('Upper riser sight edge right', (0.064, -0.012, 1.35), (0.064, -0.012, SPRINKLER_Z + 0.02),
                 0.005, self.m['steel'], c, sides=10)
        cylinder('Upper flange ring', (0, 0, 1.31), (0, 0, 1.35), 0.140,
                 self.m['red_cast'], c, sides=32, bevel=0.006)

        # Horizontal ceiling sprinkler branch at z = SPRINKLER_Z + 0.06
        cylinder('Ceiling sprinkler branch', (-0.52, 0, SPRINKLER_Z + 0.06), (0.42, 0, SPRINKLER_Z + 0.06),
                 0.042, self.m['pipe_gray'], c, sides=28, bevel=0.005)
        cylinder('Ceiling hanger clamp', (-0.32, 0, SPRINKLER_Z + 0.06), (-0.32, 0, 2.55),
                 0.012, self.m['steel'], c, sides=12)

        # Side inspector's test drain valve on right of upper riser
        cylinder('Inspector drain stem', (0.07, 0, 1.46), (0.20, 0, 1.46), 0.016,
                 self.m['brass'], c, sides=16)
        cylinder('Inspector drain spout', (0.19, 0, 1.46), (0.19, 0, 1.34), 0.014,
                 self.m['brass'], c, sides=16)
        self.drain_lever = empty('Inspector drain lever pivot', c)
        self.drain_lever.location = (0.19, -0.02, 1.46)
        box('Inspector drain handle', (0.03, 0.0, 0.0), (0.11, 0.018, 0.026),
            self.m['bollard'], c, self.drain_lever, bevel=0.004)

        # Side-by-side pressure gauges facing -Y
        _, self.air_needle = gauge_assembly('Air pressure gauge', (-0.25, -0.02, 1.54),
                                            self.m['brass'], self.m['dial'], self.m['needle'], self.m['glass'], c)
        cylinder('Air gauge tap pipe', (-0.07, 0, 1.54), (-0.25, 0, 1.54), 0.010, self.m['brass'], c, sides=12)
        _, self.water_needle = gauge_assembly('Water pressure gauge', (-0.25, -0.02, 0.66),
                                              self.m['brass'], self.m['dial'], self.m['needle'], self.m['glass'], c)
        cylinder('Water gauge tap pipe', (-0.07, 0, 0.66), (-0.25, 0, 0.66), 0.010, self.m['brass'], c, sides=12)

        # Pendant fire sprinkler head at (0.34, 0, SPRINKLER_Z)
        sx = 0.34
        cylinder('Sprinkler drop fitting', (sx, 0, SPRINKLER_Z + 0.06), (sx, 0, SPRINKLER_Z - 0.02),
                 0.026, self.m['brass'], c, sides=20)
        for sign in (-1, 1):
            tube('Sprinkler frame arm', [(sx + sign * 0.022, 0, SPRINKLER_Z - 0.01),
                                         (sx + sign * 0.032, 0, SPRINKLER_Z - 0.065),
                                         (sx, 0, SPRINKLER_Z - 0.115)],
                 0.0045, self.m['brass'], c)
        cylinder('Sprinkler deflector plate', (sx, 0, SPRINKLER_Z - 0.115), (sx, 0, SPRINKLER_Z - 0.123),
                 0.034, self.m['brass'], c, sides=20)
        self.bulb = cylinder('Sprinkler 155F glass bulb', (sx, 0, SPRINKLER_Z - 0.025),
                             (sx, 0, SPRINKLER_Z - 0.095), 0.0065, self.m['bulb_red'], c, sides=14)
        self.bulb_flame = cylinder('Heat plume at bulb', (sx + 0.06, -0.04, SPRINKLER_Z - 0.11),
                                   (sx + 0.01, -0.01, SPRINKLER_Z - 0.04), 0.018, self.m['danger_glow'], c, sides=12)

    def build_differential_valve(self):
        c = self.valve
        semi_cylinder('Differential valve rear body', 0.85, 1.31, 0.175, 0.205,
                      self.m['red_cast'], c, segments=40, y_min=0.0)
        self.front_shell = semi_cylinder('Differential valve front shell', 0.85, 1.31, 0.175, 0.205,
                                         self.m['shell_front'], c, segments=40, y_min=-1.0)
        self.diff_shelf = semi_cylinder('Valve lower seat shelf rear', 0.85, SEAT_Z, WATER_R, 0.176,
                                        self.m['pipe_gray'], c, segments=40, y_min=0.0)

        self.water_seat = ring('Inner water seat ring (1x)', WATER_R - 0.008, WATER_R + 0.008,
                               SEAT_Z - 0.012, SEAT_Z, self.m['brass'], c, None, segments=48)
        self.air_seat = ring('Outer air seat ring (6x)', AIR_R - 0.010, AIR_R + 0.010,
                             SEAT_Z - 0.012, SEAT_Z, self.m['brass'], c, None, segments=56)

        self.drip_pipe = cylinder('Intermediate chamber drain', (0.10, 0.04, SEAT_Z - 0.03), (0.24, 0.04, SEAT_Z - 0.03),
                                  0.012, self.m['bronze'], c, sides=14)
        self.drip_cup = cylinder('Drip cup funnel', (0.24, 0.04, SEAT_Z - 0.06), (0.24, 0.04, SEAT_Z - 0.01),
                                 0.026, self.m['bronze'], c, sides=20)

        # Hinged stepped differential clapper assembly (all parts centered at x = +0.142 relative to pivot!)
        self.clapper = empty('Stepped differential clapper', c)
        self.clapper.location = CLAPPER_PIVOT
        cx = -CLAPPER_PIVOT.x  # +0.142 -> valve centerline x=0
        cylinder('Clapper hinge pin', (0, -0.035, 0), (0, 0.035, 0), 0.014,
                 self.m['bronze'], c, self.clapper, sides=18)
        box('Clapper hinge arm', (cx * 0.5, 0.0, 0.016), (cx, 0.034, 0.020),
            self.m['brass'], c, self.clapper, bevel=0.004)
        cylinder('Clapper wide air plate', (cx, 0, 0.012), (cx, 0, 0.034), AIR_R + 0.006,
                 self.m['brass'], c, self.clapper, sides=48, bevel=0.004)
        offset_ring('Outer EPDM air seal ring', cx, AIR_R - 0.011, AIR_R + 0.011, -0.020, 0.012,
                    self.m['rubber'], c, self.clapper, segments=48)
        cylinder('Inner EPDM water seal disc', (cx, 0, -0.020), (cx, 0, 0.012), WATER_R + 0.008,
                 self.m['rubber'], c, self.clapper, sides=36)

        # Bronze anti-reseat latch mounted from upper bonnet shoulder to catch clapper rim at 58 deg
        self.latch = empty('Anti-reseat bronze latch', c)
        self.latch.location = (0.032, 0.0, 1.298)
        cylinder('Latch pivot pin', (0, -0.03, 0), (0, 0.03, 0), 0.010,
                 self.m['steel'], c, self.latch, sides=14)
        box('Bronze latch hook', (-0.024, 0.0, -0.018), (0.056, 0.022, 0.020),
            self.m['bronze'], c, self.latch, bevel=0.004)

        self.hl_water = ring('Highlight 1x water circle', 0.006, WATER_R, SEAT_Z + 0.002, SEAT_Z + 0.010,
                             self.m['water_glow'], c, None, segments=36)
        self.hl_air = ring('Highlight 6x air ring', WATER_R + 0.012, AIR_R, SEAT_Z + 0.002, SEAT_Z + 0.010,
                           self.m['air_glow'], c, None, segments=48)

    def build_naive_valve(self):
        c = self.naive
        self.naive_root = empty('Naive 1-to-1 valve comparison', c)
        semi_cylinder('Equal-area valve base', 0.85, SEAT_Z, 0.072, 0.176, self.m['pipe_gray'], c,
                      self.naive_root, segments=36, y_min=0.0)
        ring('Equal-area valve collar', 0.070, 0.092, SEAT_Z - 0.010, SEAT_Z + 0.004,
             self.m['steel'], c, self.naive_root, segments=36)
        self.naive_flap = empty('Equal-area 1-to-1 flat flap', c, self.naive_root)
        self.naive_flap.location = (-0.084, 0.0, SEAT_Z + 0.008)
        cylinder('Naive flap disc', (0.084, 0, -0.010), (0.084, 0, 0.012), 0.082,
                 self.m['steel'], c, self.naive_flap, sides=36, bevel=0.003)
        self.ice_shards = []
        rng = random.Random(42)
        for i in range(10):
            z = 1.40 + i * 0.058
            ang = rng.uniform(0, math.tau)
            shard = box(f'Ice crystal {i}', (0.028 * math.cos(ang), -0.02, z),
                        (0.052, 0.032, 0.044), self.m['ice'], c, self.naive_root, bevel=0.006)
            shard.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), ang)
            self.ice_shards.append(shard)

    def build_fx(self):
        c = self.fx
        self.water_low = cylinder('Supply water column', (0, 0, 0.05), (0, 0, SEAT_Z - 0.01), 0.050,
                                  self.m['water_cut'], c, sides=28)
        self.water_rise = empty('Rising water column pivot', c)
        self.water_rise.location = (0, 0, SEAT_Z - 0.01)
        cylinder('Rising water cylinder', (0, 0, 0), (0, 0, 1.06), 0.050,
                 self.m['water_cut'], c, self.water_rise, sides=28)
        self.water_branch = empty('Branch water fill pivot', c)
        self.water_branch.location = (-0.02, 0, SPRINKLER_Z + 0.06)
        cylinder('Branch water stream', (0, 0, 0), (0.39, 0, 0), 0.034,
                 self.m['water_cut'], c, self.water_branch, sides=20)
        self.spray_cone = empty('Sprinkler spray cone', c)
        self.spray_cone.location = (0.34, 0, SPRINKLER_Z - 0.12)
        m = Mesh()
        for i in range(14):
            a = i * math.tau / 14
            for seg in range(5):
                t0 = seg * 0.21
                t1 = t0 + 0.13
                m.rod((0.18 * t0 * math.cos(a), 0.10 * t0 * math.sin(a), -1.35 * t0),
                      (0.18 * t1 * math.cos(a), 0.10 * t1 * math.sin(a), -1.35 * t1),
                      0.0055, self.m['water_glow'], sides=6)
        m.object('Spray droplets', c, self.spray_cone)

        self.air_puffs = []
        for i in range(5):
            puff = cylinder(f'Drain air puff {i}', (0, 0, -0.012), (0, 0, 0.012), 0.021,
                            self.m['air_glow'], c, sides=12)
            self.air_puffs.append(puff)

        self.arrow_water = arrow_mesh('Upward water force arrow', 0.22, 0.014, 0.030, self.m['water_glow'], c)
        self.arrow_water.location = (0.0, -0.056, SEAT_Z - 0.23)

        self.arrows_air = []
        for x_off in (-0.105, -0.058, 0.058, 0.105):
            arr = arrow_mesh(f'Downward air arrow {x_off}', 0.19, 0.011, 0.024, self.m['air_glow'], c)
            arr.location = (x_off, -0.02, SEAT_Z + 0.25)
            arr.rotation_euler.x = math.pi
            self.arrows_air.append(arr)

        self.arrow_naive_water = arrow_mesh('Naive water blast arrow', 0.26, 0.019, 0.040, self.m['danger_glow'], c)
        self.arrow_naive_water.location = (0.0, -0.056, SEAT_Z - 0.25)
        self.arrow_naive_air = arrow_mesh('Naive weak air arrow', 0.12, 0.010, 0.020, self.m['air_glow'], c)
        self.arrow_naive_air.location = (0.0, -0.02, SEAT_Z + 0.18)
        self.arrow_naive_air.rotation_euler.x = math.pi

        self.air_escape = arrow_mesh('Escaping air plume', 0.16, 0.009, 0.020, self.m['air_glow'], c)
        self.air_escape.location = (0.34, 0, SPRINKLER_Z - 0.12)
        self.air_escape.rotation_euler.x = math.pi

    def apply(self, frame):
        beat, u = self.shot(frame)
        b = self.plan['beats']
        p = self.plan['picture_events']
        ev = self.plan['events']

        eye_open = Vector((0.34, -2.55, 1.18))
        tgt_open = Vector((-0.06, 0.05, 1.15))
        eye_cut = Vector((0.0, -1.36, 1.10))
        tgt_cut = Vector((0.0, 0.0, 1.09))
        eye_proof = Vector((0.08, -2.24, 1.42))
        tgt_proof = Vector((0.06, 0.0, 1.42))

        camera_mix = 0.0
        if beat == 0:
            t = ease(u)
            eye = Vector(mix(eye_open, (0.18, -2.25, 1.16), t * 0.45))
            tgt = Vector(mix(tgt_open, (-0.02, 0.02, 1.13), t * 0.45))
            lens = mix(34, 38, t * 0.45)
        elif beat == 1:
            t = ease(clamp((frame - p['xray_start']) / 28))
            eye = Vector(mix((0.18, -2.25, 1.16), eye_cut, t))
            tgt = Vector(mix((-0.02, 0.02, 1.13), tgt_cut, t))
            lens = mix(38, 44, t)
            camera_mix = t
        elif beat == 2:
            t = ease(clamp(u / 0.25))
            eye = Vector(mix(eye_cut, (0.0, -1.28, 1.10), t))
            tgt = Vector(mix(tgt_cut, (0.0, 0.0, 1.08), t))
            lens = 45
            camera_mix = 1.0
        elif beat == 3:
            t = ease(clamp((frame - b[3]['frame']) / 18))
            eye = Vector(mix((0.0, -1.28, 1.10), eye_proof, t))
            tgt = Vector(mix((0.0, 0.0, 1.08), tgt_proof, t))
            lens = mix(45, 42, t)
            camera_mix = 1.0
        else:
            if frame < p['loop_start']:
                eye, tgt, lens = eye_proof, tgt_proof, 42
                camera_mix = 1.0
            else:
                t = ease((frame - p['loop_start']) / (self.plan['count'] - 1 - p['loop_start']))
                eye = Vector(mix(eye_proof, eye_open, t))
                tgt = Vector(mix(tgt_proof, tgt_open, t))
                lens = mix(42, 34, t)
                camera_mix = 1.0 - t

        self.view(eye, tgt, lens)

        xray = beat in (1, 2, 3) or (beat == 4 and frame < p['loop_start'])
        shell_alpha = 1.0
        if frame >= p['xray_start'] and frame < p['loop_start']:
            if frame < b[1]['frame'] + 14:
                shell_alpha = 1.0 - ease((frame - p['xray_start']) / 20)
            else:
                shell_alpha = 0.0
        elif frame >= p['loop_start']:
            shell_alpha = ease((frame - p['loop_start']) / 18)
        self.front_shell.hide_render = shell_alpha < 0.05
        fade(self.m['shell_front'], max(0.05, shell_alpha))

        in_naive = beat == 1
        set_visible(self.naive_root, in_naive)
        for obj in (self.diff_shelf, self.water_seat, self.air_seat, self.drip_pipe, self.drip_cup,
                    self.clapper, self.latch):
            set_visible(obj, not in_naive)

        show_tech = beat == 0 or frame >= p['loop_start'] + 10
        for o in self.tech.owner.objects:
            o.hide_render = not show_tech
        if show_tech:
            self.tech.pose((0.50, -0.10, 0.0), -0.45, None)
            if beat == 0:
                reach = ease(clamp(frame / 18)) * (1.0 - ease(clamp((frame - 165) / 25)))
                hand_tgt = Vector(mix((0.36, -0.15, 1.15), (0.21, -0.02, 1.46), reach))
                self.tech.grip('R', (0.34, -0.18, 1.30), hand_tgt, (0, 0, 1))
                self.tech.look(Vector((-0.18, 0.0, 1.38)))
                self.drain_lever.rotation_euler.y = -0.65 * ease(clamp((frame - ev['drain']) / 10)) * (
                    1.0 - ease(clamp((frame - 155) / 18)))
            else:
                self.tech.grip('R', (0.34, -0.18, 1.15), (0.36, -0.15, 1.02), (0, 0, 1))
                self.tech.look(Vector((-0.18, 0.0, 1.38)))
                self.drain_lever.rotation_euler.y = 0.0
        else:
            self.drain_lever.rotation_euler.y = 0.0

        puff_active = beat == 0 and ev['drain'] <= frame <= 165
        for i, puff in enumerate(self.air_puffs):
            puff.hide_render = not puff_active
            if puff_active:
                phase = ((frame - ev['drain']) / 18 + i / len(self.air_puffs)) % 1.0
                puff.location = (0.20, -0.045, 1.32 - 0.22 * phase)
                s = 0.60 + 0.95 * phase
                puff.scale = (s, s, s)

        self.water_needle.rotation_euler.y = 0.95
        air_psi = 25.0
        if frame >= p['bulb_pop'] and frame < p['loop_start']:
            drop_t = clamp((frame - p['bulb_pop']) / 65)
            air_psi = mix(25.0, 9.0, ease(drop_t))
        elif frame >= p['loop_start']:
            air_psi = mix(9.0, 25.0, ease((frame - p['loop_start']) / 24))
        self.air_needle.rotation_euler.y = mix(-1.75, 0.55, air_psi / 50.0)

        naive_open = 0.0
        if in_naive:
            naive_open = ease(clamp((frame - p['naive_open']) / 16))
            self.naive_flap.rotation_euler.y = -math.radians(68.0 * naive_open)
            ice_t = ease(clamp((frame - (p['naive_open'] + 6)) / 22))
            for idx, shard in enumerate(self.ice_shards):
                shard.hide_render = ice_t <= 0.02
                s = ice_t * (0.75 + 0.25 * math.sin(idx))
                shard.scale = (s, s, s)
            set_visible(self.arrow_naive_water, True)
            set_visible(self.arrow_naive_air, True)
            self.arrow_naive_water.scale = (1.0, 1.0, 0.9 + 0.35 * naive_open)
            self.arrow_naive_air.scale = (1.0, 1.0, max(0.25, 1.0 - 0.7 * naive_open))
        else:
            set_visible(self.arrow_naive_water, False)
            set_visible(self.arrow_naive_air, False)

        self.hl_water.hide_render = not (beat == 2 and frame >= ev['water_ring'] - 10)
        self.hl_air.hide_render = not (beat == 2 and frame >= ev['air_ring'] - 10)

        clapper_deg = 0.0
        latch_deg = 0.0
        if frame >= p['clapper_lift'] and frame < p['loop_start']:
            trip_u = clamp((frame - p['clapper_lift']) / (p['latch_click'] - p['clapper_lift']))
            clapper_deg = 62.0 * ease(trip_u)
            if 0.65 < trip_u < 0.92:
                latch_deg = -18.0 * math.sin(math.pi * (trip_u - 0.65) / 0.27)
            elif trip_u >= 0.92:
                latch_deg = 12.0
        elif frame >= p['loop_start']:
            reset_u = ease((frame - p['loop_start']) / 24)
            clapper_deg = mix(62.0, 0.0, reset_u)
            latch_deg = mix(12.0, 0.0, reset_u)
        self.clapper.rotation_euler.y = -math.radians(clapper_deg)
        self.latch.rotation_euler.y = math.radians(latch_deg)

        show_diff_arrows = beat == 2 or (beat == 3 and frame < p['latch_click'])
        set_visible(self.arrow_water, show_diff_arrows)
        for arr in self.arrows_air:
            set_visible(arr, show_diff_arrows)
        if show_diff_arrows:
            air_scale = clamp((air_psi - 6.0) / 19.0)
            for arr in self.arrows_air:
                arr.scale = (1.0, 1.0, 0.25 + 0.85 * air_scale)
            self.arrow_water.scale = (1.0, 1.0, 0.95 + 0.20 * (clapper_deg / 62.0))

        bulb_intact = frame < p['bulb_pop'] or frame >= p['loop_start'] + 20
        self.bulb.hide_render = not bulb_intact
        self.bulb_flame.hide_render = not (b[3]['frame'] <= frame < p['bulb_pop'] + 10)
        set_visible(self.air_escape, p['bulb_pop'] <= frame < p['latch_click'] + 15)
        if not self.air_escape.hide_render:
            pulse = 0.85 + 0.25 * math.sin(frame * 0.6)
            self.air_escape.scale = (1.0, 1.0, pulse)

        water_level = 0.0
        branch_level = 0.0
        spray = 0.0
        if in_naive and naive_open > 0.15:
            water_level = clamp((naive_open - 0.15) / 0.70)
        elif p['clapper_lift'] + 18 <= frame < p['loop_start']:
            if frame < p['latch_click']:
                water_level = 0.18 * ease((frame - (p['clapper_lift'] + 18)) / (p['latch_click'] - (p['clapper_lift'] + 18)))
            else:
                surge = clamp((frame - p['latch_click']) / (p['pipe_full'] - p['latch_click']))
                water_level = mix(0.18, 1.0, ease(surge))
                branch_level = clamp((surge - 0.55) / 0.30)
                spray = clamp((surge - 0.82) / 0.18)
        elif frame >= p['loop_start']:
            drain_back = 1.0 - ease((frame - p['loop_start']) / 20)
            water_level = drain_back
            branch_level = drain_back
            spray = 0.0

        set_visible(self.water_rise, water_level > 0.01)
        self.water_rise.scale = (1.0, 1.0, max(0.01, water_level))
        set_visible(self.water_branch, branch_level > 0.01)
        self.water_branch.scale = (max(0.01, branch_level), 1.0, 1.0)
        set_visible(self.spray_cone, spray > 0.05)
        if spray > 0.05:
            s = spray * (0.94 + 0.08 * math.sin(frame * 0.9))
            self.spray_cone.scale = (s, s, s)

        bpy.context.view_layer.update()

        return {
            'active': beat,
            'xray': xray,
            'camera_mix': round(camera_mix, 3),
            'air_psi': round(air_psi, 2),
            'naive_open': round(naive_open, 3),
            'clapper_deg': round(clapper_deg, 2),
            'latch_deg': round(latch_deg, 2),
            'water_level': round(water_level, 3),
            'bulb_intact': bulb_intact,
            'spray': round(spray, 3),
            'points': {
                'air_gauge': self.project((-0.25, -0.09, 1.54)),
                'water_gauge': self.project((-0.25, -0.09, 0.66)),
                'drain_handle': self.project(DRAIN_HANDLE),
                'water_seat': self.project((0.0, -0.05, SEAT_Z)),
                'air_seat': self.project((0.10, -0.05, SEAT_Z)),
                'intermediate': self.project((0.08, -0.05, SEAT_Z - 0.03)),
                'clapper_tip': self.project(self.clapper.matrix_world @ Vector((0.27, -0.02, 0.01))),
                'latch': self.project((0.045, -0.02, 1.29)),
                'bulb': self.project((0.34, -0.02, SPRINKLER_Z - 0.06)),
                'sprinkler_head': self.project((0.34, -0.02, SPRINKLER_Z - 0.12)),
                'dry_pipe': self.project((0.0, -0.07, 1.78)),
            },
        }
