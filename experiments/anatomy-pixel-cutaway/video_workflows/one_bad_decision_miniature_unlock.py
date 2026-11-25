"""Render the grocery unlock as a miniature set in Blender background mode."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector


def material(name, rgb, *, roughness=.7, texture=55, strength=.18):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*rgb, 1)
    shader.inputs['Roughness'].default_value = roughness
    if strength:
        noise = mat.node_tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = texture
        noise.inputs['Detail'].default_value = 3
        bump = mat.node_tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = strength
        bump.inputs['Distance'].default_value = .034
        mat.node_tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        mat.node_tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    return mat


def assign(obj, name, mat):
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def cube(name, center, size, mat, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        modifier = obj.modifiers.new('Rounded edges', 'BEVEL')
        modifier.width = bevel
        modifier.segments = 4
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return assign(obj, name, mat)


def blob(name, center, size, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, location=center)
    obj = bpy.context.object
    obj.scale = size
    for face in obj.data.polygons:
        face.use_smooth = True
    return assign(obj, name, mat)


def tube(name, points, radius, mat):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 12
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    curve.use_fill_caps = True
    path = curve.splines.new('BEZIER')
    path.bezier_points.add(len(points) - 1)
    for point, position in zip(path.bezier_points, points):
        point.co = position
        point.handle_left_type = 'AUTO'
        point.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    return assign(obj, name, mat)


def aiming(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def light(name, position, point, power, size, color):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = power
    data.shape = 'DISK'
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    aiming(obj, point)


def groceries(name, x, y, z, filling, kraft, edge, leaf, orange, carton, loaf):
    # z is the rim of this open paper sack.
    corners = [(-.24, -.135), (.245, -.135), (.235, .14), (-.24, .14)]
    rings = []
    for factor, height in ((.83, -.56), (1, 0), (.93, 0), (.80, -.52)):
        rings.extend((x + dx * factor, y + dy * factor, z + height + .015 * i)
                     for i, (dx, dy) in enumerate(corners))
    faces = [(3, 2, 1, 0)]
    for level in range(3):
        for corner in range(4):
            a = level * 4 + corner
            b = level * 4 + (corner + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.append((12, 13, 14, 15))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(rings, [], faces)
    mesh.update()
    bag = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(bag)
    assign(bag, name, kraft)
    modifier = bag.modifiers.new('Soft paper folds', 'BEVEL')
    modifier.width = .012
    modifier.segments = 3
    for side in (-1, 1):
        tube(name + ' handle', [(x - .14, y + side * .11, z - .055), (x - .10, y + side * .11, z + .19),
                               (x + .08, y + side * .11, z + .22), (x + .16, y + side * .11, z - .045)], .019, edge)
    if filling == 'bread':
        bread = blob('Baguette', (x - .075, y, z + .17), (.084, .084, .32), loaf)
        bread.rotation_euler.y = -.25
        for i in range(3):
            cube('Baguette scoring', (x - .105 + .018 * i, y - .073, z + .17 + .077 * i), (.094, .017, .013), kraft, .006)
        for i in range(3):
            item = blob('Leaf', (x + .075 + i * .046, y + .016, z + .135), (.043, .047, .16), leaf)
            item.rotation_euler.y = -.40 + .36 * i
    if filling == 'eggs':
        cube('Egg carton lid', (x, y - .04, z + .060), (.48, .29, .105), carton, .032)
        cube('Egg carton base', (x, y - .05, z - .012), (.43, .26, .070), carton, .028)
        for i in range(4):
            blob('Egg carton cup', (x - .14 + i * .091, y - .16, z - .04), (.039, .034, .034), carton)
    if filling == 'oranges':
        for dx, dy in ((-.084, -.057), (.049, .044), (.115, -.041)):
            blob('Orange', (x + dx, y + dy, z + .066), (.089, .082, .083), orange)
            blade = blob('Orange leaf', (x + dx + .03, y + dy, z + .144), (.047, .018, .012), leaf)
            blade.rotation_euler.y = -.4


def scene(destination):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage = bpy.context.scene
    stage.render.engine = 'BLENDER_EEVEE'
    stage.render.resolution_x = 1080
    stage.render.resolution_y = 1920
    stage.render.resolution_percentage = 100
    stage.render.image_settings.file_format = 'PNG'
    stage.render.image_settings.color_mode = 'RGB'
    stage.view_settings.view_transform = 'AgX'
    stage.world = bpy.data.worlds.new('Hallway fill')
    stage.world.use_nodes = True
    stage.world.node_tree.nodes['Background'].inputs[0].default_value = (.27, .33, .39, 1)
    stage.world.node_tree.nodes['Background'].inputs[1].default_value = .27

    plaster = material('Warm plaster', (.59, .39, .27), texture=22, strength=.32)
    plaster_side = material('Muted wall', (.42, .28, .24), texture=23, strength=.32)
    floor = material('Fired clay tiles', (.28, .12, .091), roughness=.85, texture=38, strength=.33)
    grout = material('Tile grout', (.19, .102, .088), strength=.30)
    teal = material('Matte teal wood', (.055, .225, .235), roughness=.48, texture=35)
    teal_recess = material('Recess colour', (.031, .136, .156), roughness=.56, texture=40)
    trim = material('Worn cream wood', (.56, .34, .16), strength=.24)
    walnut = material('Frame wood', (.16, .072, .066), strength=.25)
    brass = material('Tarnished brass', (.53, .29, .084), roughness=.36, strength=.11)
    canvas = material('Oat canvas', (.63, .46, .25), strength=.34)
    black = material('Dark clay', (.032, .016, .026), texture=65, strength=.12)
    skin = material('Clay skin', (.41, .165, .076), texture=74, strength=.20)
    reddish = material('Clay cheek', (.43, .119, .084), strength=.16)
    ivory = material('Cream', (.85, .73, .53), roughness=.52, strength=.10)
    sweater = material('Coral felt sweater', (.43, .083, .064), texture=100, strength=.36)
    seam = material('Sweater seams', (.61, .154, .11), texture=88, strength=.23)
    pants = material('Slate twill', (.071, .105, .133), texture=120, strength=.31)
    shoes = material('Canvas shoes', (.24, .119, .113), texture=106, strength=.30)
    kraft = material('Unbleached paper', (.49, .271, .115), texture=44, strength=.32)
    kraft_edge = material('Twisted paper cord', (.27, .126, .052), texture=86, strength=.28)
    leaf = material('Green clay', (.155, .275, .102), strength=.21)
    orange = material('Orange peel', (.79, .22, .036), roughness=.58, texture=95, strength=.48)
    carton = material('Molded pulp', (.26, .382, .279), roughness=.88, texture=44, strength=.32)
    loaf = material('Bread', (.64, .342, .098), roughness=.83, texture=56, strength=.38)
    red = material('Red key tag', (.65, .038, .045), roughness=.56, strength=.10)

    cube('Hallway back wall', (0, .20, 2.7), (8, .36, 6.6), plaster, .035)
    cube('Right wall field', (1.62, -.005, 2.62), (3.6, .11, 6.1), plaster_side, .017)
    cube('Skirting board', (0, -.17, .32), (8, .12, .20), trim, .016)
    cube('Mortar floor', (0, -8, -.105), (12, 18, .19), grout, 0)
    for row in range(16):
        for col in range(-4, 5):
            cube('Terra cotta square', (col * .61 + (.305 if row % 2 else 0), -.39 - row * .57, -.031),
                 (.592, .553, .065), floor, .017)
    cube('Door frame backing', (.80, -.19, 2.41), (1.70, .24, 4.08), walnut, .05)
    cube('Door frame', (.80, -.29, 2.39), (1.58, .18, 4.03), trim, .027)
    cube('Door threshold', (.80, -.35, .177), (1.61, .23, .35), trim, .024)
    cube('Door slab', (.80, -.40, 2.38), (1.39, .14, 3.92), teal, .046)
    for z, height in ((3.38, 1.48), (1.62, 1.64)):
        cube('Bevel around raised panel', (.82, -.475, z), (1.19, .035, height), teal_recess, .045)
        cube('Raised panel', (.82, -.50, z), (1.10, .065, height - .084), teal, .046)
    cube('Door handle plate', (.285, -.545, 1.344), (.103, .037, .40), brass, .033)
    cube('Door lever', (.39, -.602, 1.435), (.242, .086, .069), brass, .032)
    cube('Keyhole recess', (.285, -.577, 1.233), (.031, .023, .06), black, .01)
    cube('Woven doormat', (.80, -.72, .022), (1.81, .54, .038), canvas, .024)
    for i in range(13):
        tube('Doormat warp', [(-.04 + i * .142, -.966, .043), (-.045 + i * .142, -.50, .043)], .005, trim)

    cube('Picture frame', (-.83, -.142, 3.66), (.91, .10, .88), walnut, .034)
    cube('Mount board', (-.83, -.205, 3.66), (.80, .041, .77), ivory, .016)
    for name, x, width, height, color in (('Far peak', -.68, .25, .17, teal_recess), ('Near peak', -.96, .32, .26, teal)):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(x - width / 2, -.234, 3.44), (x + width / 2, -.234, 3.44),
                          (x, -.234, 3.44 + height)], [], [(0, 1, 2)])
        mesh.update()
        peak = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(peak)
        assign(peak, name, color)
    blob('Sun in art print', (-.60, -.24, 3.866), (.067, .012, .067), brass)

    # Arm tips and the key blade meet at the lock. Sacks have their own geometry.
    blob('Knit torso', (-.56, -.96, 1.18), (.30, .20, .42), sweater)
    tube('Neck', [(-.58, -.96, 1.44), (-.52, -.96, 1.66)], .116, skin)
    for x, depth, bias in ((-.70, -.94, -.03), (-.49, -1.02, .105)):
        tube('Trouser leg', [(x, depth, .94), (x + bias, depth - .02, .53), (x + bias - .011, depth, .19)], .118, pants)
        blob('Rounded shoe', (x + .058 + bias, depth - .021, .106), (.202, .144, .097), shoes)
        cube('Rubber sole', (x + .058 + bias, depth - .021, .056), (.377, .253, .036), ivory, .015)
        for i in range(2):
            tube('Lace', [(x + .022 + bias + i * .052, depth - .08, .174),
                         (x + .012 + bias + i * .052, depth + .022, .18)], .009, ivory)
    tube('Sleeve holding groceries', [(-.80, -.96, 1.38), (-.88, -1.12, 1.17), (-.75, -1.24, 1.06)], .093, sweater)
    blob('Fingers above sack', (-.745, -1.25, 1.056), (.097, .069, .080), skin)
    tube('Sleeve reaching for the lock', [(-.33, -.98, 1.42), (-.15, -1.034, 1.282), (.080, -.73, 1.247)], .099, sweater)
    tube('Sweater cuff', [(.052, -.78, 1.25), (.094, -.72, 1.245)], .093, seam)
    blob('Hand on key', (.133, -.70, 1.242), (.069, .096, .063), skin)
    blob('Thumb', (.173, -.759, 1.274), (.042, .032, .026), skin)
    tube('Inserted key blade', [(.173, -.766, 1.235), (.235, -.66, 1.233), (.285, -.578, 1.233)], .018, brass)
    blob('Key bow', (.169, -.778, 1.234), (.041, .023, .035), brass)
    tube('Key tag loop', [(.158, -.786, 1.226), (.09, -.875, 1.204), (.076, -.892, 1.174)], .01, brass)
    tag = cube('Red key tag', (.066, -.896, 1.143), (.085, .030, .108), red, .013)
    tag.rotation_euler.y = -.25

    blob('Face', (-.53, -.961, 1.866), (.278, .216, .329), skin)
    blob('Ear', (-.763, -1.057, 1.812), (.086, .060, .096), skin)
    blob('Ear inset', (-.770, -1.107, 1.816), (.041, .015, .050), reddish)
    blob('Curled hair base', (-.584, -.923, 2.044), (.255, .237, .196), black)
    for x, z, size in ((-.76, 2.065, .092), (-.69, 2.158, .10), (-.58, 2.204, .103),
                       (-.47, 2.184, .108), (-.38, 2.112, .083), (-.56, 2.09, .086), (-.71, 2.039, .079)):
        blob('Hair coil', (x, -1.061, z), (size, size * .92, size * .92), black)
    for x, z, width in ((-.526, 1.879, .066), (-.362, 1.884, .057)):
        blob('Eye white', (x, -1.155, z), (width, .030, .077), ivory)
        blob('Pupil looking at lock', (x + .025, -1.180, z - .004), (.023, .016, .043), black)
        blob('Eye glint', (x + .03, -1.195, z + .011), (.007, .004, .008), ivory)
        tube('Raised eyebrow', [(x - width * .87, -1.145, z + .096), (x, -1.156, z + .112),
                                (x + width * .79, -1.146, z + .104)], .018, black)
    blob('Nose', (-.358, -1.173, 1.818), (.078, .062, .051), skin)
    tube('Wry smile', [(-.465, -1.142, 1.748), (-.416, -1.155, 1.736), (-.375, -1.139, 1.757)], .010, black)

    groceries('Bread sack', -.82, -1.245, .987, 'bread', kraft, kraft_edge, leaf, orange, carton, loaf)
    groceries('Egg sack', -.40, -1.23, .874, 'eggs', kraft, kraft_edge, leaf, orange, carton, loaf)
    groceries('Orange sack', .22, -.724, .931, 'oranges', kraft, kraft_edge, leaf, orange, carton, loaf)
    tube('Orange sack handle held at wrist', [(.105, -.819, .926), (.118, -.819, 1.151),
                                             (.210, -.814, 1.228), (.296, -.819, .942)], .019, kraft_edge)

    light('Window', (-3.0, -3.3, 5.7), (0, -.3, 1.8), 580, 4.0, (1, .83, .65))
    light('Cool fill', (2.8, -3.8, 3.2), (.0, -.7, 1.75), 210, 3.0, (.68, .80, 1))
    light('Soft eye highlight', (-.7, -4.2, 2.45), (-.4, -.9, 1.70), 65, 2.1, (1, .94, .84))
    camera = bpy.data.objects.new('Portrait camera', bpy.data.cameras.new('Portrait camera'))
    bpy.context.collection.objects.link(camera)
    camera.location = (0, -12.5, 3.45)
    aiming(camera, (0, 0, 2.14))
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 6.4
    stage.camera = camera
    stage.render.filepath = str(destination)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    destination = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    scene(destination)
