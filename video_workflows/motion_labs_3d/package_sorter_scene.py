"""Sliding-shoe conveyor with a timed divert and two matched carton paths."""

import math
import random

import bpy
from mathutils import Vector

from checkout_scanner_scene import lettering, noise_finish
from mechanism_batch import phase
from world import Mesh, Stage, area, box, cylinder, empty, group, material, mix, tube


PITCH = .163
SURFACE = 1.09
PIN_Z = .876
SWITCH_Y = -.57
RAIL_END = 1.05
SHOE_LEFT = -.641
SHOE_RIGHT = .635
SPEED = .033
CARTON_WIDTH = .453
LEADING = (-1, 0, 1)


def bearing_x(y):
    advance = max(0, min(1, (y - SWITCH_Y) / (RAIL_END - SWITCH_Y)))
    return mix(SHOE_LEFT, SHOE_RIGHT, advance)


def carton_x(y):
    shoe = bearing_x(y + PITCH)
    edge = .093 + CARTON_WIDTH / 2
    branch = .73 * max(0, y + PITCH - RAIL_END)
    return max(-.04, shoe + edge + branch)


def palette():
    specs = {
        'floor': ('696668', .06, .78, ('504c52', '777475', 5, .15)),
        'asphalt': ('53565b', 0, .71, ('3b4248', '626168', 7, .18)),
        'wall': ('bfb7a8', .04, .58, ('a59fa0', 'cac0ae', 5, .08)),
        'blue': ('133343', .43, .38, None), 'yellow': ('e8a63c', .13, .39, None),
        'slat': ('909eae', .72, .34, None), 'edge': ('405365', .67, .37, None),
        'pin': ('c1cbd2', .76, .25, None), 'rubber': ('161b24', 0, .59, None),
        'shoe': ('235396', .12, .35, None), 'picked': ('287fba', .10, .37, None),
        'rail': ('b99563', .6, .35, None), 'guide': ('d8c3a0', .05, .63, None),
        'carton': ('bf8041', 0, .65, ('ad713c', 'c88e53', 36, .050)),
        'second': ('d7a062', 0, .68, ('c59056', 'd6a777', 29, .047)),
        'tape': ('a56439', .02, .39, None), 'label': ('ece5ce', 0, .70, None),
        'ink': ('353638', 0, .74, None), 'orange': ('b86e29', .42, .4, None),
    }
    result = {k: material(k, *row) for k, row in specs.items()}
    result['fixture'] = material('White LED strips', 'fff3d9', emission=2.2)
    result['day'] = material('Bright loading bay', '9fbedc', emission=.8)
    noise_finish(result['slat'], 69, .26, .39)
    return result


def build_box(name, width, depth, height, owner, m, skin, mark):
    carton = empty(name, owner)
    box('Kraft corrugated carton', (0, 0, height / 2), (width, depth, height), m[skin], owner, carton, .009)
    box('Printed folded seam', (0, 0, height + .002), (.064, depth * .995, .004), m['tape'], owner, carton, .001)
    box('Box end tape', (0, -depth / 2 - .001, height - .045), (.064, .004, .090), m['tape'], owner, carton, .001)
    box('Shipping label', (.103, -.08, height + .001), (.140, .210, .004), m['label'], owner, carton, .001)
    lettering('Printed destination mark', mark, (.106, -.094, height + .004), .058,
              m['ink'], owner, carton, (0, 0, 0))
    for i in range(11):
        box('Small printed shipping stripe', (.052 + i * .009, -.013, height + .004),
            (.0027 + (i % 3) * .0011, .039, .001), m['ink'], owner, carton, 0)
    return carton


def warehouse(owner, lights, m):
    box('Warehouse concrete slab', (0, 0, -.09), (23, 31, .18), m['floor'], owner, bevel=.02)
    box('Corrugated panel rear wall', (0, 10, 3.3), (18, .22, 6.7), m['wall'], owner)
    box('Left wall', (-6.5, 1.9, 3.3), (.26, 18, 6.7), m['wall'], owner)
    box('Right wall', (7.4, 3.0, 3.3), (.26, 15.0, 6.7), m['blue'], owner)
    box('Open dock cool sky', (4.55, 9.86, 2.22), (3.22, .046, 4.42), m['day'], owner)
    box('Dock steel sill', (4.55, 9.79, .061), (3.4, .28, .12), m['edge'], owner)
    mesh = Mesh()
    for x in (-6.2, -3.01, 2.6, 6.2):
        mesh.box((x, 9.66, 3.15), (.074, .09, 3.15), m['blue'])
        mesh.box((x, 9.46, .34), (.118, .136, .34), m['yellow'])
    for x in (-4.60, 4.32):
        mesh.box((x, 1.9, .006), (.037, 7.13, .006), m['yellow'])
    for y in (-4.2, -.6, 3.2, 7.0):
        mesh.box((0, y, 7.59), (7.45, .10, .145), m['blue'])
        for x in (-2.9, 2.4):
            mesh.box((x, y, 7.37), (.114, .66, .051), m['fixture'])
    mesh.object('Warehouse framing and paint', owner)
    rng = random.Random(4219)
    stock = Mesh()
    for y in (-2.1, .9, 3.9, 6.9):
        for z in (.21, 1.37, 2.53):
            stock.box((-5.82, y, z), (.52, 1.41, .055), m['orange'])
            for k in range(3):
                h = .42 + .34 * rng.random()
                stock.box((-5.76, y + (k - 1) * .86, z + .055 + h / 2),
                          (.46, .38 - rng.random() * .04, h / 2), m['second'] if k % 2 else m['carton'])
        for offset in (-1.45, 1.45):
            stock.box((-5.27, y + offset, 1.78), (.055, .049, 1.76), m['blue'])
    stock.object('Pallet rack and cartons', owner)
    stock = Mesh()
    for y in (1.9, 3.57, 5.25):
        for j in range(4):
            x = -2.54 + .41 * (j % 2)
            height = .52 + .13 * (j//2)
            stock.box((x, y + .49 * (j//2), .145 + height / 2), (.190, .227, height/2),
                      m['carton'] if j % 2 else m['second'])
        for d in (-.39,0,.39):
            stock.box((-2.33+d, y+.23, .063), (.047,.46,.052), m['orange'])
    stock.object('Staged cartons on apron pallets', owner)
    for y in (-2.4, 1.4, 5.1):
        area('Overhead industrial LED', (-1.22, y, 4.85), (.01, y, .70), 235, 2.15,
             (1, .89, .76), lights)
    area('Loading bay daylight', (3.65, 7.2, 3.8), (0, .65, .75), 1420, 5.0, (.69, .85, 1), lights)
    area('Reflected fill from the aisle', (2.7, -2.1, 2.65), (0, .2, .90), 88, 2.4, (.88, .96, 1), lights)


class PackageSorter(Stage):
    def __init__(self, plan):
        super().__init__(plan, (.17, .24, .33))
        self.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .49
        self.scene.view_settings.exposure = -.04
        self.e = plan['events']
        m = palette()
        self.set = group('Distribution warehouse')
        self.machine = group('Sorter frame and branch')
        self.guard = group('Cutaway side and cross sections')
        self.carriers = group('Moving slats and slide shoes')
        warehouse(self.set, self.lighting, m)
        self.build_conveyor(m)
        self.underside_fill = area('Reflected light from the workshop floor', (-.96, -.64, .31),
                                  (-.18, .08, .93), 29, 1.45, (.87, .93, 1), self.lighting)
        self.first = build_box('First carton', CARTON_WIDTH, .51, .36, self.machine, m, 'carton', 'A')
        self.second = build_box('Following carton', CARTON_WIDTH, .54, .37, self.machine, m, 'second', 'B')
        self.rows = []
        for i in range(-43, 47):
            root = empty('Traveling articulated slat', self.carriers)
            pieces = Mesh()
            pieces.box((0, 0, SURFACE - .050), (.716, .079, .046), m['slat'])
            for y in (-.062, .063):
                pieces.box((0, y, SURFACE - .003), (.714, .005, .003), m['edge'])
            pieces.object('Machined aluminum slat', self.carriers, root)
            shoe = empty('Pusher captured on the slat', self.carriers, root)
            selected = i in LEADING
            pad = m['picked' if selected else 'shoe']
            shoe_mesh = Mesh()
            shoe_mesh.box((0, 0, SURFACE + .020), (.093, .072, .020), pad)
            shoe_mesh.box((-.014, 0, SURFACE + .056), (.076, .052, .032), pad)
            shoe_mesh.box((.088, 0, SURFACE + .034), (.006, .052, .035), m['rubber'])
            shoe_mesh.object('Profiled blue shoe', self.carriers, shoe)
            cylinder('Steel shoe guide pin', (0, 0, PIN_Z - .020), (0, 0, SURFACE - .074),
                     .018, m['pin'], self.carriers, shoe, sides=12)
            cylinder('Pin following bearing', (0, 0, PIN_Z - .025), (0, 0, PIN_Z + .002),
                     .039, m['edge'], self.carriers, shoe, sides=18)
            if selected:
                cylinder('Blue inspection mark on the selected pin', (0, 0, PIN_Z - .028),
                         (0, 0, PIN_Z - .024), .028, m['picked'], self.carriers, shoe, sides=18)
            self.rows.append((i, root, shoe, selected))
        self.cover_frame = 34

    def build_conveyor(self, m):
        machine = self.machine
        for x in (-.842, .842):
            box('Main channel web', (x, .24, .818), (.111, 12.79, .238), m['blue'],
                machine if x > 0 else self.guard, bevel=.016)
            box('Bright upper flange', (x, .24, .962), (.136, 12.79, .047), m['edge'],
                machine if x > 0 else self.guard, bevel=.008)
        for y in (-5.6, -3.16, -.82, 1.8, 4.15, 6.15):
            for x in (-.81, .81):
                box('Steel sorter leg', (x, y, .365), (.091, .091, .72), m['blue'], machine)
                box('Bolted pedestal', (x, y, .022), (.175, .163, .043), m['edge'], machine)
            box('Lower steel cross brace', (0, y, .35), (1.70, .082, .063), m['blue'], self.guard)
        for x in (-.761, .761):
            box('Chain track', (x, .25, .997), (.077, 12.7, .049), m['edge'],
                self.guard if x < 0 else machine, bevel=.006)
        for side in (-1, 1):
            x = SHOE_LEFT + side * .061
            tube('Straight bearing guide', [(x, -6.10, PIN_Z), (x, 6.53, PIN_Z)], .024,
                 m['guide'], self.guard if side < 0 else machine)
            run = [(SHOE_LEFT + side * .057, SWITCH_Y, PIN_Z),
                   (SHOE_RIGHT + side * .057, RAIL_END, PIN_Z)]
            tube('Diagonal bearing guide rail', run, .026, m['rail'], machine)
        box('Switch valve housing', (-.455, SWITCH_Y - .143, .796), (.238, .141, .117), m['blue'], machine)
        self.gate = empty('Divert tongue pivot', machine)
        self.gate.location = (SHOE_LEFT + .063, SWITCH_Y + .12, PIN_Z)
        box('Moving steel divert tongue', (0, -.122, 0), (.057, .252, .062), m['yellow'], machine, self.gate, .011)
        cylinder('Switch pivot', (*self.gate.location[:2], .782), (*self.gate.location[:2], .920),
                 .025, m['pin'], machine, sides=28, bevel=.002)
        branch = Vector((.610, .792, 0)).normalized()
        across = Vector((-branch.y, branch.x, 0))
        start = Vector((.92, .915, SURFACE))
        length = 3.88
        for side in (-1, 1):
            a = start + across * (.363 * side)
            b = a + branch * length
            tube('Take-away rail', [(a.x, a.y, .995), (b.x, b.y, .995)], .042, m['blue'], machine)
        rollers = Mesh()
        for i in range(31):
            p = start + branch * (.060 + .124 * i)
            p.z = SURFACE - .044
            rollers.rod(p - across * .351, p + across * .351, .043, m['edge' if i % 5 == 3 else 'slat'], sides=12)
            if i in (5, 15, 26):
                for side in (-1, 1):
                    foot = p + across * (side * .34)
                    box('Take-away support leg', (foot.x, foot.y, .468), (.082, .082, .94), m['blue'], machine)
        rollers.object('Take-away conveyor rollers', machine)

    def wide(self, local):
        travel = min(local * .0095, .92)
        self.view((3.0, -4.8 + travel, 5.20), (.32, .01 + travel, .87), 48, 5.38)

    def apply(self, frame):
        shot, _ = self.shot(frame)
        start = self.plan['beats'][shot]['frame']
        age = frame - start
        self.underside_fill.hide_render = shot != 2
        if shot in (0, 3):
            drive = -.38 + SPEED * age
            self.guard.hide_render = False
            self.wide(age)
        elif shot == 1:
            drive = -.94 + .00185 * age
            self.guard.hide_render = True
            push = phase(frame, start, self.e['pin'] + 7)
            self.view(mix((-2.67, -.75, 1.53), (-2.10, -.53, 1.075), push),
                      (-.46, drive, .993), 52, mix(1.92, 1.29, push))
        else:
            drive = mix(-1.18, -.92, phase(frame, start, self.e['diagonal'] - 5))
            drive += 2.61 * phase(frame, self.e['diagonal'] - 5, self.e['contact'] + 34)
            self.guard.hide_render = True
            self.divert_view(frame, drive)

        switch = phase(drive, -1.11, -.90) * (1 - phase(drive, -.37, -.18))
        self.gate.rotation_euler.z = -.49 * switch
        loop_length = PITCH * len(self.rows)
        for index, root, shoe, selected in self.rows:
            position = drive + PITCH * index
            y = (position - 6.54) % loop_length + 6.54 - loop_length
            root.location.y = y
            visible = -6.13 < y < 6.54
            root.hide_render = not visible
            if not visible:
                root.location.y = 24.0 if y > 0 else -24.0
            shoe.location.x = bearing_x(y) if selected and abs(y-position) < .01 else SHOE_LEFT
        self.first.location = (carton_x(drive), drive, SURFACE + .001)
        self.second.location = (-.041, drive - 1.43, SURFACE + .001)
        self.first.hide_render = drive > 5.85
        self.second.hide_render = drive - 1.43 > 6.42
        bpy.context.view_layer.update()
        shoe_y = drive + PITCH
        contact_x = bearing_x(shoe_y)
        return {
            'shot': shot, 'age': age, 'drive': round(drive, 7), 'carton_x': round(self.first.location.x, 7),
            'second_x': round(self.second.location.x, 7), 'switch': round(switch, 6),
            'shoe_x': round(contact_x, 7), 'shoe_y': round(shoe_y, 7),
            'camera': [round(v, 6) for v in (*self.camera.location, *self.camera.rotation_euler,
                                             self.camera.data.ortho_scale)],
            'points': {name: self.project(point) for name, point in (
                ('pin', (bearing_x(drive), drive, PIN_Z + .025)),
                ('gate', (SHOE_LEFT + .067, SWITCH_Y, PIN_Z + .021)),
                ('rail', (-.043, .20, PIN_Z)),
                ('leading_pin', (contact_x, shoe_y, PIN_Z - .031)),
                ('contact', (contact_x + .09, shoe_y, SURFACE + .066)))},
        }

    def divert_view(self, frame, drive):
        # Start below the moving slats, then take the camera outside the frame before rising.
        slide = phase(frame, self.e['contact'] - 65, self.e['contact'] - 43)
        lift = phase(frame, self.e['contact'] - 43, self.e['contact'] + 15)
        pin_y = drive + PITCH
        target_x = min(.52, max(-.47, bearing_x(pin_y) + .18))
        target_y = min(.74, max(-.51, pin_y + .26))
        start = (mix(target_x + .13, -1.94, slide), target_y - .54, mix(.12, .36, slide))
        eye = mix(start, (-2.42, -1.15, 2.21), lift)
        target = mix((target_x, target_y, .907), (.20, .68, .983), lift)
        field_height = mix(mix(2.13, 2.69, slide), 3.20, lift)
        self.view(eye, target, 32 * (Vector(target) - Vector(eye)).length / field_height)
