"""A checkout counter, its scan head, and a matched laser scan demonstration."""

import math

import bpy
from mathutils import Matrix, Vector

from mechanism_batch import phase
from world import Mesh, Stage, area, box, cylinder, empty, group, material, mix, tube


FACE_Y = -.046
CODE_Z = 1.152
BAR_SPAN = .168
BAR_WIDTH = .122
ROTOR = Vector((-.021, -.451, .844))
EMITTER = Vector((.169, -.429, .844))
REGISTER_X = .076
FACET_DEPTH = .027
INCOMING = Vector((-1, 0, 0))


def reflection(direction, normal):
    return direction - 2 * direction.dot(normal) * normal


def on_plane(origin, direction, point, normal):
    return origin + direction * ((point - origin).dot(normal) / direction.dot(normal))


def face_ray(angle):
    normal = Vector((math.cos(angle), math.sin(angle), 0))
    hit = on_plane(EMITTER, INCOMING, ROTOR + FACET_DEPTH * normal, normal)
    if abs((hit - ROTOR).dot(Vector((-normal.y, normal.x, 0)))) > FACET_DEPTH + .0001:
        raise ValueError('The laser missed the active rotor face.')
    return hit, reflection(INCOMING, normal)


class ScanMirror:
    def __init__(self, angle, span, distance):
        self.angle, self.span = angle, span
        hit, incoming = face_ray(angle)
        self.center = hit + incoming * distance
        # Use actual reflection geometry for both outgoing scan directions.
        outgoing = (Vector((0, FACE_Y, CODE_Z)) - self.center).normalized()
        self.normal = (incoming - outgoing).normalized()
        self.normal.negate()
        self.horizontal = Vector((0, 0, 1)).cross(self.normal).normalized()
        self.vertical = self.normal.cross(self.horizontal)
        points = [self.ray(u)[1] for u in (0, 1)]
        self.width = 2 * max(abs((p - self.center).dot(self.horizontal)) for p in points) + .015
        self.height = 2 * max(abs((p - self.center).dot(self.vertical)) for p in points) + .033

    def ray(self, progress):
        hit, incoming = face_ray(self.angle + mix(-self.span, self.span, progress))
        mirror = on_plane(hit, incoming, self.center, self.normal)
        output = reflection(incoming, self.normal)
        end = on_plane(mirror, output, Vector((0, FACE_Y, 0)), Vector((0, 1, 0)))
        return hit, mirror, end

    def rotation(self):
        return Matrix((self.horizontal, self.vertical, self.normal)).transposed().to_euler()


def lettering(name, body, position, size, color, owner, parent=None, rotation=(math.pi / 2, 0, 0)):
    font = bpy.data.curves.new(name, 'FONT')
    font.body, font.size, font.align_x, font.align_y = body, size, 'CENTER', 'CENTER'
    font.materials.append(color)
    obj = bpy.data.objects.new(name, font)
    owner.objects.link(obj)
    obj.parent = parent
    obj.location, obj.rotation_euler = position, rotation
    return obj


def noise_finish(mat, size, low, high):
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = size
    noise.inputs['Detail'].default_value = 2
    noise.inputs['Roughness'].default_value = .62
    links.new(nodes.new('ShaderNodeTexCoord').outputs['Object'], noise.inputs['Vector'])
    mapping = nodes.new('ShaderNodeMapRange')
    mapping.inputs['To Min'].default_value = low
    mapping.inputs['To Max'].default_value = high
    links.new(noise.outputs['Fac'], mapping.inputs['Value'])
    links.new(mapping.outputs['Result'], nodes.get('Principled BSDF').inputs['Roughness'])


def make_palette():
    specs = {
        'case': ('26353e', .2, .45), 'steel': ('aeb5ae', .5, .32),
        'trim': ('242a2b', .23, .39), 'glass': ('142936', .39, .25),
        'belt': ('303333', .04, .7), 'rubber': ('131f25', .0, .67),
        'carton': ('087c79', .0, .41), 'paper': ('fff4d5', .0, .68),
        'type': ('f6d595', .03, .5), 'ink': ('0c1820', .0, .69),
        'orange': ('ce6f35', .03, .47), 'back': ('344d50', .0, .59),
        'oak': ('b5845d', .0, .58), 'tile': ('82837c', .06, .51),
        'board': ('234336', .11, .53), 'ceramic': ('364f58', .20, .43),
        'brass': ('c98c43', .67, .35), 'mirror': ('d8e4e2', .64, .19),
        'silver': ('8095a0', .67, .36), 'paint': ('bedcd4', .03, .53),
    }
    result = {name: material(name, *props) for name, props in specs.items()}
    for label, color, energy in (('laser', 'ff170f', 2.3), ('trail', 'ee2c14', 1.25),
                                 ('selected', 'ff300e', 2.7), ('quiet trail', '943223', .32),
                                 ('glint', 'ffc4ad', 4.0),
                                 ('success', '8df2c3', 1.2), ('display', '26403d', .12),
                                 ('fixture', 'fff2d6', 1.2)):
        result[label] = material(label, color, 0, .36, emission=energy)
    noise_finish(result['steel'], 105, .27, .39)
    noise_finish(result['carton'], 120, .41, .59)
    noise_finish(result['belt'], 82, .61, .74)
    noise_finish(result['oak'], 16, .51, .65)
    return result


def checkout(owner, m):
    box('Grocery floor', (0, 1, -.04), (12, 12, .08), m['tile'], owner)
    box('Back grocery wall', (0, 2.46, 1.5), (9, .12, 3.1), m['back'], owner)
    for z in (.42, .82, 1.22, 1.62, 2.02):
        box('Shelving with pale wood edges', (.02, 2.08, z), (5.5, .53, .046), m['oak'], owner)
        for j in range(14):
            x = (j - 7) * .34 + .08 * math.sin(3 * z + j)
            height = .17 + (j * 7 % 9) * .019
            tint = m[('oak', 'orange', 'paper', 'back', 'carton', 'type')[j % 6]]
            if j % 3:
                box('Product silhouette on shelf', (x, 1.91, z + height / 2),
                    (.17, .22, height), tint, owner, bevel=.016)
            else:
                cylinder('Tin on shelf', (x, 1.89, z), (x, 1.89, z + height), .077,
                         tint, owner, sides=18, bevel=.006)
    for x in (-1.35, 1.1):
        box('Diffused ceiling fixture', (x, .65, 2.75), (.7, .17, .032), m['fixture'], owner)
    # The input belt and bagging surface share the scan window’s finished height.
    for sign in (-1, 1):
        box('Checkout base', (sign * .96, -.065, .47), (1.02, .90, .94), m['case'], owner, bevel=.032)
        box('Satin counter trim', (sign * .94, -.065, .976), (1.01, .91, .055), m['steel'], owner)
        box('Checkout belt' if sign < 0 else 'Bagging surface', (sign * .93, .012, .998),
            (1, .662, .013), m['belt'] if sign < 0 else m['steel'], owner, bevel=.003)
        box('Rubber bumper rail', (sign * .96, -.532, .92), (1.02, .039, .051), m['rubber'], owner)
    box('Rear stainless threshold', (0, .150, .976), (.88, .41, .06), m['steel'], owner, bevel=.007)
    box('Far steel splash edge', (0, .384, 1.033), (2.55, .062, .095), m['steel'], owner)
    box('Register stem', (REGISTER_X, .205, 1.231), (.031, .045, .45), m['trim'], owner)
    box('Register display housing', (REGISTER_X, .180, 1.450), (.205, .055, .115), m['trim'], owner, bevel=.013)
    box('Register glass', (REGISTER_X, .150, 1.450), (.180, .005, .088), m['display'], owner, bevel=.008)
    item = lettering('Scanned item text', 'COFFEE', (REGISTER_X, .146, 1.465), .025, m['success'], owner)
    total = lettering('Scanned item price', '$  6.49', (REGISTER_X, .146, 1.431), .021, m['success'], owner)
    return (item, total)


def code_bits():
    numbers = '0215298'
    check = -sum(int(n) * (3 if i % 2 == 0 else 1) for i, n in enumerate(numbers)) % 10
    numbers += str(check)
    left = ('0001101', '0011001', '0010011', '0111101', '0100011',
            '0110001', '0101111', '0111011', '0110111', '0001011')
    right = str.maketrans('01', '10')
    return '101' + ''.join(left[int(n)] for n in numbers[:4]) + '01010' + ''.join(
        left[int(n)].translate(right) for n in numbers[4:]) + '101'


def package(owner, m):
    root = empty('Coffee carton tracked through both passes', owner)
    box('Matte paper coffee carton', (0, .051, 1.163), (.289, .192, .318), m['carton'], owner, root, .005)
    box('Sealed carton flap', (0, .053, 1.325), (.286, .187, .007), m['carton'], owner, root, .002)
    box('Printed fold on carton top', (0, .064, 1.329), (.275, .002, .0007), m['paint'], owner, root, .0001)
    box('Coffee carton color band', (0, -.0451, 1.297), (.282, .001, .046), m['orange'], owner, root, .0002)
    lettering('Original coffee packaging title', 'RIDGE ROAST', (0, -.046, 1.302), .024, m['paper'], owner, root)
    lettering('Original coffee packaging subtitle', 'GROUND COFFEE', (0, -.046, 1.263), .013, m['type'], owner, root)
    lettering('Carton top title', 'RIDGE', (0, .003, 1.329), .036, m['type'], owner, root, (0, 0, 0))
    box('Matte ivory barcode label', (0, -.0458, CODE_Z), (.151, .0006, .202), m['paper'], owner, root, .0001)
    bits = code_bits()
    pitch = BAR_SPAN / len(bits)
    bars = Mesh()
    for i, bit in enumerate(bits):
        if bit == '1':
            z = CODE_Z + BAR_SPAN / 2 - i * pitch
            bars.face([(-BAR_WIDTH / 2, FACE_Y - .0002, z - pitch),
                       (BAR_WIDTH / 2, FACE_Y - .0002, z - pitch),
                       (BAR_WIDTH / 2, FACE_Y - .0002, z),
                       (-BAR_WIDTH / 2, FACE_Y - .0002, z)], m['ink'])
    bars.object('EAN-8 barcode rotated a quarter turn', owner, root)
    lettering('Small sideways barcode digits', '02152981', (.069, FACE_Y - .0003, CODE_Z), .009,
              m['ink'], owner, root, (math.pi / 2, math.pi / 2, 0))
    return root


def reset_line(obj, points):
    for cp, xyz in zip(obj.data.splines[0].points, points, strict=True):
        cp.co = (*xyz, 1)


class CheckoutStage(Stage):
    def __init__(self, plan):
        super().__init__(plan, (.17, .22, .25))
        self.scene.view_settings.exposure = -.37
        self.e = plan['events']
        m = make_palette()
        self.set = group('Grocery checkout')
        self.cover = group('Uncut housing and scan window')
        self.optics = group('Registered scanner optics')
        self.laser = group('Illustrated laser paths')
        self.readout = checkout(self.set, m)
        self.carton = package(self.set, m)
        area('Overhead grocery softbox', (-.26, -.22, 2.68), (0, 0, .96), 153, 1.8,
             (1, .92, .81), self.lighting)
        area('Cool fill across steel and glass', (1.03, .052, 1.94), (0, -.15, .99), 51, 1.15,
             (.82, .92, 1), self.lighting)
        area('Soft front reflection', (-.33, -1.0, 1.46), (0, -.14, 1.04), 27, .96,
             (1, .90, .82), self.lighting)
        area('Grocery shelves overhead', (0, 1.55, 2.6), (.0, 1.9, 1), 132, 2.2,
             (1, .9, .77), self.lighting)
        self.instrument_fill = area('Instrument detail fill', (.10, -.52, 1.15), (0, -.29, .81),
                                    8, .32, (.79, .88, 1), self.optics)
        for x in (-.391, .391):
            box('Scanner window side frame', (x, -.282, .981), (.071, .475, .043), m['steel'], self.set)
        box('Far scanner window frame', (0, -.056, .981), (.737, .046, .044),
            m['steel'], self.set, bevel=.006)
        self.near_rail = box('Near scanner window frame', (0, -.508, .981), (.737, .046, .044),
                             m['steel'], self.cover, bevel=.006)
        self.glass = box('Flush hardened scanner glass', (0, -.282, .995), (.711, .416, .008), m['glass'],
                         self.cover, bevel=.004)
        for x in (-.344, .344):
            box('Inset window gasket', (x, -.282, .999), (.012, .419, .003),
                m['rubber'], self.cover, self.glass, .001)
        for y in (-.483, -.081):
            box('Inset window gasket', (0, y, .999), (.689, .012, .003),
                m['rubber'], self.cover, self.glass, .001)
        for obj in self.glass.children:
            obj.location -= self.glass.location
        self.panel = box('Metal face of scanner compartment', (0, -.52, .836), (.839, .034, .285),
                         m['case'], self.cover, bevel=.012)
        box('Scanner frame bottom support', (0, -.293, .680), (.82, .50, .052), m['case'], self.set)
        box('Recessed scanner base plate', (0, -.282, .719), (.75, .408, .025), m['silver'], self.optics)
        box('Main circuit board', (0, -.294, .738), (.696, .372, .012), m['board'], self.optics, bevel=.004)
        self.build_hardware(m)
        self.mirrors = (ScanMirror(math.pi / 4, .17, .276), ScanMirror(.39, .133, .121),
                        ScanMirror(1.075, .062, .153))
        for index, mirror in enumerate(self.mirrors):
            plate = box(f'Fixed pattern mirror {index + 1}', mirror.center - .0025 * mirror.normal,
                        (mirror.width, mirror.height, .005), m['mirror'], self.optics, bevel=.002)
            frame = box(f'Mirror mounting frame {index + 1}', mirror.center - .010 * mirror.normal,
                        (mirror.width + .013, mirror.height + .012, .009), m['brass'], self.optics, bevel=.003)
            plate.rotation_euler = frame.rotation_euler = mirror.rotation()
            mount = (mirror.center.x, mirror.center.y, .746)
            tube('Mirror set screw bracket', [mount, mirror.center - .012 * mirror.normal], .006,
                 m['silver'], self.optics)
        self.live_ray = tube('One continuous beam through both reflections', [EMITTER, ROTOR, ROTOR, ROTOR],
                             .0021, m['laser'], self.laser)
        self.trails = [tube(f'Scan trace {i + 1}', [(0, FACE_Y, CODE_Z)] * 2, .0017,
                            m['trail'], self.laser) for i in range(3)]
        self.trace_material = m['trail']
        self.quiet_trace_material = m['quiet trail']
        self.trace_accent = tube('Successful scan line', [(0, FACE_Y, CODE_Z)] * 2, .0025,
                                 m['selected'], self.laser)
        self.dot = cylinder('Laser spot on package', (0, 0, 0), (0, -.0005, 0), .0040,
                            m['glint'], self.laser, sides=20)
        self.glass_reflection = box('Dim laser reflection at the window', (0, 0, 0), (.026, .003, .0004),
                                    m['trail'], self.laser, bevel=.0001)
        self.led_dark = box('Scanner status LED lens', (.326, -.446, 1.004), (.035, .009, .003),
                            m['rubber'], self.set, bevel=.002)
        self.led = box('Scanner decode status flash', (.326, -.446, 1.006), (.032, .007, .003),
                       m['success'], self.set, bevel=.002)
        self.decode = self.e['sweep'] + 37
        self.progress = self.e['sweep'] - plan['beats'][3]['frame']

    def build_hardware(self, m):
        owner = self.optics
        self.rotor = empty('Spinning four-face mirror', owner)
        self.rotor.location = ROTOR
        box('Polygon core', (0, 0, -.001), (.051, .051, .037), m['trim'], owner, self.rotor, .002)
        for i in range(4):
            angle = math.pi * i / 2
            x, y = math.cos(angle), math.sin(angle)
            facet = box('Polished polygon facet', (.0255 * x, .0255 * y, 0), (.003, .051, .036),
                        m['mirror'], owner, self.rotor, .0005)
            facet.rotation_euler.z = angle
        box('Polygon cap', (0, 0, .0192), (.052, .052, .008), m['brass'], owner, self.rotor, .002)
        cylinder('Motor body', (*ROTOR[:2], .745), (*ROTOR[:2], .815), .038, m['silver'], owner, bevel=.004)
        cylinder('Spindle', (*ROTOR[:2], .813), (*ROTOR[:2], .833), .010, m['brass'], owner, bevel=.002)
        box('Laser diode copper heat sink', (.226, -.429, .823), (.103, .077, .074), m['brass'], owner)
        for x in (.194, .209, .225, .241, .257):
            box('Heat sink cooling fin', (x, -.429, .871), (.006, .064, .024), m['brass'], owner, bevel=.001)
        cylinder('Diode collimator', (.173, -.429, .844), (.205, -.429, .844), .016, m['trim'], owner, bevel=.002)
        cylinder('Diode aperture', (.170, -.429, .844), (.173, -.429, .844), .0054, m['laser'], owner)
        receiver = Vector((-.236, -.339, .817))
        cylinder('Collection lens housing', (-.254, -.347, .801), receiver, .030, m['silver'], owner, bevel=.003)
        cylinder('Collection lens', (-.241, -.342, .811), receiver, .023, m['glass'], owner, bevel=.001)
        for idx, (x, y) in enumerate(((-.245, -.185), (.224, -.174), (.288, -.249), (-.157, -.307))):
            box('Soldered integrated circuit', (x, y, .751), (.068, .046, .019), m['ceramic'], owner, bevel=.002)
            for pin in range(7):
                for side in (-1, 1):
                    box('Circuit contact', (x + (pin - 3) * .009, y + side * .025, .745),
                        (.003, .016, .005), m['silver'], owner, bevel=0)
            cylinder('Board capacitor', (x + .051, y - .026, .745), (x + .051, y - .026, .786),
                     .010 + .003 * (idx % 2), m['trim'], owner, sides=24, bevel=.001)
        for x in (-.335, .335):
            for y in (-.456, -.105):
                cylinder('Chassis screw head', (x, y, .74), (x, y, .745), .012, m['steel'], owner,
                         sides=24, bevel=.002)

    @staticmethod
    def travel(frame):
        f = min(frame, 120)
        return -.116 + .00152 * f - .000019 * max(0, f - 80) ** 2

    def camera_pose(self, shot, frame, local):
        eye = (.107, -1.216, 1.611)
        target = (-.018, -.127, 1.166)
        if shot in (0, 3):
            self.view(eye, target, 43)
        elif shot == 1:
            approach = phase(local, 0, 40)
            self.view(mix(eye, (.081, -.611, 1.358), approach),
                      mix(target, (.036, -.061, 1.144), approach), mix(43, 54, approach))
        else:
            cutaway = phase(local, 0, 45)
            drift = phase(frame, self.e['spin'], self.e['fixed'] + 26)
            self.view(mix((.081, -.611, 1.358), mix((-.26, -1.05, 1.61), (.13, -1.06, 1.61), drift), cutaway),
                      mix((.036, -.061, 1.144), (.007, -.255, 1.001), cutaway), mix(54, 37, cutaway))

    def draw_trail(self, index, x):
        trace = self.trails[index]
        a, b = [self.mirrors[index].ray(p)[2] for p in (0, 1)]
        start, stop = 0., 1.
        for axis, lo, hi in ((0, x - .142, x + .142), (2, 1.008, 1.319)):
            span = b[axis] - a[axis]
            if abs(span) < 1e-6:
                if not lo <= a[axis] <= hi:
                    return a, b, False
                continue
            low, high = sorted(((lo - a[axis]) / span, (hi - a[axis]) / span))
            start, stop = max(low, start), min(high, stop)
        if start < stop:
            reset_line(trace, [(p.x, FACE_Y - .001, p.z) for p in (a.lerp(b, start), a.lerp(b, stop))])
        return a, b, start < stop

    def apply(self, frame):
        shot, _ = self.shot(frame)
        local = frame - self.plan['beats'][shot]['frame']
        reveal = phase(local, 8, 42) if shot == 2 else 0.
        cut = reveal > 0
        self.optics.hide_render = not cut
        self.instrument_fill.data.energy = 8 * reveal
        self.cover.hide_render = reveal >= 1.
        self.glass.location = (0, -.282 - .44 * reveal, .995 - .21 * reveal)
        self.panel.location.z = .836 - .47 * reveal
        self.near_rail.location = (0, -.508 - .28 * reveal, .981 - .31 * reveal)
        age = local if shot == 3 else frame
        x = self.travel(age)
        self.carton.location.x = x
        self.camera_pose(shot, frame, local)
        activated = shot == 3 or (cut and frame >= self.e['fixed'] + 18)
        mirror_index = 0
        cycle = (frame - self.e['fixed'] - 19) % 77
        progress = .5 + .47 * math.sin(age * .095 + .25)
        if activated:
            mirror_index = 0 if cycle < 33 else 1 if cycle < 66 else 2
            progress = ((cycle % 33) / 32) if mirror_index < 2 else ((cycle - 66) / 10)
        if shot == 3:
            sweep_start = self.progress + 4
            if local >= sweep_start:
                mirror_index = 1
                progress = 1 - phase(local, sweep_start, sweep_start + 33)
            if frame >= self.decode + 11:
                progress = .51 + .22 * math.sin((frame - self.decode) * .12)
        mirror = self.mirrors[mirror_index]
        hit, fixed, end = mirror.ray(progress)
        rot = mirror.angle + mix(-mirror.span, mirror.span, progress)
        self.rotor.rotation_euler.z = rot
        if cut and frame < self.e['laser']:
            self.rotor.rotation_euler.z = .41 * (frame - self.e['spin'])
        reset_line(self.live_ray, (EMITTER, hit, fixed, end))
        self.live_ray.hide_render = not cut or frame < self.e['laser'] - 4
        glass_hit = on_plane(fixed, end - fixed, Vector((0, 0, 1.000)), Vector((0, 0, 1)))
        self.glass_reflection.location = glass_hit
        self.glass_reflection.hide_render = cut or not (-.344 < glass_hit.x < .344 and -.48 < glass_hit.y < -.084)
        bar_ends = []
        for i, trail in enumerate(self.trails):
            a, b, visible = self.draw_trail(i, x)
            bar_ends.append((a, b))
            trail.hide_render = not visible or (i > 0 and not activated)
        accented = shot == 3 and self.e['sweep'] + 4 <= frame < self.decode + 30
        self.trace_accent.hide_render = not accented
        for index in (0, 2):
            self.trails[index].data.materials[0] = self.quiet_trace_material if accented else self.trace_material
        if accented:
            self.trails[1].hide_render = True
            a, b = [p.co for p in self.trails[1].data.splines[0].points]
            reset_line(self.trace_accent, [(p.x, p.y - .0005, p.z) for p in (a, b)])
        self.dot.location = (end.x, FACE_Y - .0025, end.z)
        self.dot.hide_render = not (abs(end.x - x) < .142 and 1.009 < end.z < 1.317)
        decoded = shot == 3 and frame >= self.decode
        self.led.hide_render = not decoded or frame > self.decode + 12
        for item in self.readout:
            item.hide_render = not decoded
        bpy.context.view_layer.update()
        return {
            'shot': shot, 'cutaway': cut, 'x': round(x, 7), 'age': age,
            'camera': [round(v, 7) for v in (*self.camera.location, *self.camera.rotation_euler, self.camera.data.lens)],
            'decoded': decoded, 'mirror': mirror_index, 'beam': [list(point) for point in (hit, fixed, end)],
            'lines': [[list(p) for p in line] for line in bar_ends],
            'points': {name: self.project(pos) for name, pos in (
                ('barcode', (x, FACE_Y, CODE_Z)), ('emitter', EMITTER), ('rotor', ROTOR),
                ('mirrors', fixed), ('register', (REGISTER_X, .145, 1.450)))},
        }
