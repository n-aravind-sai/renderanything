"""Build and bake the vending-machine cutaway in Blender."""

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

from environment_lighting import screen_indirect
from pilatus_rtx import gpu_report


SIDE = (1.45, 3.5, 1.47)
SIDE_TARGET = (.10, .18, .93)
OPEN = (3.1, .49, 1.59)
OPEN_TARGET = (.26, .07, 1.175)
LIP = .315
ROW = 1.10
LANE = .205
AXLE_Z = ROW + .072
FRAMES = 990


def shade(name, color, rough=.42, metal=0, *, bump=0, emission=0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    tree = material.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if emission:
        bsdf.inputs['Emission Color'].default_value = (*color, 1)
        bsdf.inputs['Emission Strength'].default_value = emission
    if bump:
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 88
        noise.inputs['Detail'].default_value = 2
        bump_node = tree.nodes.new('ShaderNodeBump')
        bump_node.inputs['Strength'].default_value = bump
        bump_node.inputs['Distance'].default_value = .0026
        tree.links.new(noise.outputs['Fac'], bump_node.inputs['Height'])
        tree.links.new(bump_node.outputs['Normal'], bsdf.inputs['Normal'])
    return material


def glass_shader():
    material = bpy.data.materials.new('Display glass · faint cool reflections')
    material.use_nodes = True
    material.surface_render_method = 'BLENDED'
    tree = material.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (.33, .42, .46, 1)
    bsdf.inputs['Roughness'].default_value = .154
    bsdf.inputs['Alpha'].default_value = .059
    return material


def mesh_object(name, vertices, faces, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    return obj


def box(name, location, size, material, bevel=.003):
    x, y, z = (value/2 for value in size)
    vertices = [(-x,-y,-z), (x,-y,-z), (x,y,-z), (-x,y,-z),
                (-x,-y,z), (x,-y,z), (x,y,z), (-x,y,z)]
    faces = [(3,2,1,0), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7), (4,5,6,7)]
    obj = mesh_object(name, vertices, faces, material)
    obj.location = location
    if bevel:
        modifier = obj.modifiers.new('Manufactured edge', 'BEVEL')
        modifier.width, modifier.segments = bevel, 2
        modifier.affect = 'EDGES'
        obj.modifiers.new('Weighted shading', 'WEIGHTED_NORMAL')
    return obj


def wire(name, points, material, radius=.004, caps=True):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth, curve.bevel_resolution = radius, 2
    curve.use_fill_caps = caps
    spline = curve.splines.new('POLY')
    spline.points.add(len(points)-1)
    for point, xyz in zip(spline.points, points):
        point.co = (*xyz, 1)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    curve.materials.append(material)
    return obj


def label(name, body, location, size, material, parent=None, rotation=(math.pi/2, 0, math.pi/2)):
    curve = bpy.data.curves.new(name, 'FONT')
    curve.body, curve.size, curve.align_x = body, size, 'CENTER'
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location, obj.rotation_euler = location, rotation
    curve.materials.append(material)
    return obj


def area(name, position, target, watts, color, size, height):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.color, data.shape = watts, color, 'RECTANGLE'
    data.size, data.size_y = size, height
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()


def pouch(name, family, seam, ink, location, *, hero=False, seed=0):
    # Small compressed seals taper into the irregular air-filled film body.
    height = .171
    rings = 19
    sides = 32
    vertices, faces = [], []
    for j in range(rings):
        t = j/(rings-1)
        fill = math.sin(math.pi*t)**.57
        for i in range(sides):
            theta = 2*math.pi*i/sides
            sx, sy = math.cos(theta), math.sin(theta)
            sx, sy = math.copysign(abs(sx)**.75, sx), math.copysign(abs(sy)**.59, sy)
            wrinkle = .0015*math.sin(theta*7 + t*13 + seed)*math.sin(math.pi*t)
            x = (.0018+.0302*fill+wrinkle)*sx
            y = (.064+.006*fill)*sy
            z = (t-.5)*height + .0025*math.sin(theta*3+seed)*(1-fill)
            vertices.append((x,y,z))
    faces.extend([tuple(reversed(range(sides))),
                  tuple((rings-1)*sides+i for i in range(sides))])
    for j in range(rings-1):
        a = j*sides
        for i in range(sides):
            following = (i+1)%sides
            faces.append((a+i,a+following,a+sides+following,a+sides+i))
    obj = mesh_object(name, vertices, faces, family)
    obj.data.materials.append(seam)
    for poly in obj.data.polygons:
        poly.use_smooth = poly.index > 1
        poly.material_index = int(poly.index < 2 or (poly.index-2)//sides in (0,rings-2))
    obj.location = location
    if hero:
        obj.shape_key_add(name='Rest', from_mix=False)
        flex = obj.shape_key_add(name='Lip contact', from_mix=False)
        for point, original in zip(flex.data, vertices):
            x,y,z = original
            corner = max(0, -z/.085)*(.6+.4*y/.071)
            point.co = (x+.014*corner, y, z+.009*corner)
        label('Neutral snack packaging', 'CHIPS', (.034, 0, .000), .031, ink, obj)
        label('Neutral snack packaging detail', 'SEA SALT', (.034, 0, -.030), .010, ink, obj)
    return obj


def spiral(name, origin, steel, turns=4):
    points = []
    for index in range(turns*72+1):
        p = index/(turns*72)
        theta = math.tau*turns*p
        points.append((.55*p, .066*math.cos(theta), .066*math.sin(theta)))
    obj = wire(name, points, steel, .0049)
    obj.location = origin
    return obj


def set_camera(camera, position, target, scale):
    camera.location = position
    camera.rotation_euler = (Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale = scale


def mix(a, b, amount):
    return a+(b-a)*amount


def easing(first, last, frame):
    p = min(1, max(0, (frame-first)/(last-first)))
    return p*p*(3-2*p)


def build(work, preview, indirect, resolution, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.fps = 30
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.resolution_percentage = resolution
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 95
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 6
    scene.eevee.taa_render_samples = samples
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -.14
    if indirect:
        screen_indirect(scene, bounce_distance=1.3)
    scene.world = bpy.data.worlds.new('Break room ambient')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.28,.34,.46,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .39

    powder = shade('Graphite powder-coated housing', (.045,.063,.081), .35, .24, bump=.12)
    shadow = shade('Deep charcoal chute and trim', (.026,.035,.044), .48, .16)
    lightmetal = shade('Brushed nickel profiles', (.47,.53,.56), .265, .8)
    steel = shade('Coil spring steel', (.52,.55,.58), .31, .72)
    shelf = shade('Gray lacquer shelf deck', (.119,.155,.18), .41, .39)
    liner = shade('Light galvanized cutaway liner', (.183,.235,.271), .49, .38, bump=.09)
    gold = shade('Warm shelf marker', (1,.55,.095), .27, .30, emission=.19)
    goldfilm = shade('Ochre satin polyethylene', (.82,.219,.013), .30, .18, bump=.14)
    crimp = shade('Heat sealed foil strip', (.71,.315,.067), .31, .4, bump=.23)
    ink = shade('Unbranded cream packaging ink', (.82,.72,.48), .54)
    green = shade('Muted sage packaging', (.075,.170,.115), .38, .13, bump=.14)
    brick = shade('Muted rust packaging', (.24,.070,.061), .38, .13, bump=.14)
    blue = shade('Muted slate packaging', (.060,.14,.214), .36, .13, bump=.14)
    pale = shade('Muted ivory packaging', (.26,.219,.151), .4, .14, bump=.14)
    bezel = shade('Keypad polymer', (.098,.121,.137), .36)
    smallink = shade('Cabinet lettering', (.67,.74,.74), .35)
    display = shade('Green LCD', (.144,.82,.38), .38, emission=1.05)
    optic = shade('Receiver lens', (.06,.46,.63), .24, .22, emission=.4)
    cyan = shade('Illustrated infrared path', (.05,.68,1), .26, emission=2)
    paint = shade('Warm wall paint', (.384,.347,.289), .7, bump=.12)
    floor = shade('Terrazzo floor', (.202,.22,.197), .52, bump=.29)
    mortar = shade('Recessed tile seam', (.104,.11,.10), .79)
    wood = shade('Break room millwork', (.254,.162,.088), .49, bump=.13)
    fixture = shade('Opal ceiling fixture', (.92,.85,.64), .42, emission=2)
    glass = glass_shader()

    box('Terrazzo base', (0,0,-.054), (6,6,.10), mortar)
    for x in range(-4,5):
        for y in range(-4,5):
            box('Terrazzo tile', (.56*x,.56*y,-.009), (.554,.554,.022), floor, .001)
    box('Painted break room wall', (-.69,.04,1.38), (.12,5.6,2.8), paint, .012)
    box('Wall skirting', (-.602,.04,.049), (.041,5.60,.099), shadow)
    box('Adjacent base cabinet',(-.31,-1.10,.44),(.66,1.04,.86),wood,.012)
    box('Countertop',(-.31,-1.10,.893),(.72,1.12,.069),liner,.010)
    box('Cup dispenser',(-.52,-.89,1.093),(.119,.127,.314),powder)
    box('Window reveal',(-.612,1.19,1.66),(.042,.89,1.04),lightmetal,.009)
    box('Frosted daylight pane',(-.58,1.19,1.66),(.018,.81,.96),fixture,.006)
    box('Window mullion',(-.559,1.19,1.66),(.026,.033,.98),shadow,.001)
    box('Ceiling light housing',(0,.23,2.40),(.43,.95,.056),powder,.01)
    box('Practical diffuser',(0,.23,2.365),(.40,.89,.028),fixture,.007)
    area('Soft daylight through side window',(-.38,1.46,2.06),(.05,.02,.94),135,(.76,.88,1),1.28,1.05)
    area('Overhead practical',(0,.23,2.333),(.07,0,.53),83,(1,.91,.74),.76,.45)
    area('Soft front wall return',(1.57,-.84,1.68),(.05,.03,1.03),79,(1,.95,.85),1.39,1.55)
    area('Ceiling bounce',(.35,1.55,1.72),(.07,.05,.80),23,(.75,.85,1),1.05,.83)
    area('Product-case LED strip',(.26,.27,1.64),(.02,.08,1.09),15,(.86,.93,1),.71,.07)

    near = []
    box('Main back shell',(-.395,0,.942),(.043,.952,1.77),powder,.012)
    box('Upper cabinet header',(-.01,0,1.792),(.817,.953,.110),powder,.013)
    box('Floor plinth',(-.01,0,.071),(.796,.906,.133),shadow,.014)
    box('Far side wall',(-.01,-.474,.942),(.791,.04,1.67),powder,.010)
    near.append(box('Near outer side wall',(-.01,.473,.942),(.791,.046,1.68),powder,.010))
    near.append(box('Near door post and edge',(.405,.470,.951),(.101,.060,1.765),powder,.010))
    box('Far door post',(.406,-.458,.945),(.103,.063,1.757),powder,.009)
    box('Top glazing rail',(.410,0,1.726),(.057,.889,.044),powder,.008)
    near.append(box('Display glazing',(.417,-.059,1.133),(.008,.742,1.12),glass,.001))
    near.append(box('Payment console',(.421,.375,1.125),(.065,.183,1.151),powder,.012))
    near.append(box('Console display bezel',(.459,.375,1.531),(.014,.132,.063),shadow))
    near.append(box('Console LCD panel',(.469,.375,1.532),(.008,.103,.029),display,.002))
    near.append(label('LCD text','SELECT',(.474,.375,1.526),.011,shadow))
    for zi in range(4):
        for yi in range(3):
            y = .339+yi*.036
            z = 1.434-zi*.030
            near.append(box('Keycap',(.461,y,z),(.011,.025,.020),bezel,.003))
            near.append(label('Key legend', str((zi*3+yi+1)%10),(.468,y,z-.004),.011,smallink))
    near.append(box('Payment opening',(.464,.375,1.259),(.008,.078,.034),shadow,.003))
    near.append(box('Payment slot',(.470,.375,1.259),(.003,.056,.004),smallink,.001))
    for z in (.58,.608,.636,.664,.692):
        near.append(box('Console airflow slot',(.456,.375,z),(.012,.097,.006),shadow,.002))
    box('Interior metal back',(-.336,-.043,.991),(.030,.828,1.5),liner,.006)
    box('Rear service spine',(-.302,-.38,.957),(.047,.052,1.34),shelf)
    box('Lit interior upper strip',(.25,-.051,1.698),(.047,.785,.019),fixture,.004)

    flavors = (green, blue, pale, brick)
    # Keep the near bay empty below the reference shelf, leaving the fall visible.
    for row_index, z in enumerate((.437,.668,.884,ROW,1.322,1.535)):
        if row_index < 3:
            width, center = .584,-.159
        else:
            width, center = .809,-.049
        box('Tray deck',(-.011,center,z),(.652,width,.019),shelf)
        box('Folded tray face',(LIP-.01,center,z-.012),(.024,width,.027),lightmetal,.003)
        for lane_index,y in enumerate((-.346,-.166,.016,LANE)):
            if lane_index==3 and row_index<3:
                continue
            if z!=ROW or lane_index!=3:
                spiral('Stocked coil',(-.261,y,z+.072),steel)
            box('Shelf divider',(-.011,y-.079,z+.021),(.643,.009,.047),liner,.001)
            box('Selection number mount',(LIP+.008,y,z-.028),(.008,.067,.022),shadow,.002)
            label('Selection ID', f'{chr(65+row_index)}{lane_index+1}',(LIP+.013,y,z-.0334),.012,smallink)
            if z==ROW and lane_index==3:
                continue
            for depth,x in enumerate((.222,.077,-.066)):
                pouch('Stocked snack',flavors[(row_index*3+lane_index+depth)%len(flavors)],
                      liner,ink,(x,y,z+.091),seed=row_index*7+lane_index+depth)
    box('Fixed gold shelf-edge marker',(LIP+.007,LANE+.062,ROW-.004),(.010,.037,.018),gold,.002)
    box('Shelf wear strip',(LIP-.004,LANE,ROW+.006),(.014,.154,.005),gold,.001)
    for x in (-.276,-.162,-.048,.066,.18):
        box('Tray rail bracket',(x,.351,ROW-.025),(.027,.044,.024),powder,.001)

    box('Chute low back panel',(-.10,-.071,.232),(.040,.772,.497),liner,.012)
    box('Tray',(.270,-.053,.285),(.352,.773,.047),shadow,.012)
    box('Tray liner',(.283,-.053,.312),(.318,.732,.014),shelf,.010)
    box('Tray front lip',(.437,-.053,.328),(.033,.773,.035),lightmetal,.005)
    box('Delivery opening fascia',(.411,-.057,.209),(.045,.807,.09),powder,.007)
    box('Delivery opening top trim',(.429,-.057,.463),(.050,.808,.034),powder,.006)
    box('Delivery tray near wall',(.280,.325,.323),(.312,.021,.038),shadow,.004)
    box('Far sensor housing',(.367,-.415,.655),(.066,.029,.046),shadow,.004)
    box('Visible near receiver bracket',(.367,.352,.655),(.058,.020,.056),shadow,.004)
    box('Far sensor lens',(.367,-.396,.655),(.017,.008,.017),optic,.002)
    box('Near sensor lens',(.367,.337,.655),(.017,.009,.017),optic,.002)
    beam = wire('Infrared path illustration',[(.367,-.390,.655),(.367,.333,.655)],cyan,.0036)

    motor = box('Gearmotor housing',(-.315,LANE,AXLE_Z),(.071,.097,.084),powder,.008)
    box('Gearmotor terminal',(-.322,LANE+.054,AXLE_Z+.021),(.043,.018,.021),bezel,.002)
    mount_imported = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(work/'motor-mount.glb'))
    mount, = [obj for obj in set(bpy.data.objects)-mount_imported if obj.type=='MESH']
    mount.name = 'Forma · bored and drilled motor mounting plate'
    mount.location = (-.274,LANE,AXLE_Z)
    mount.data.materials.clear()
    mount.data.materials.append(lightmetal)
    hardware = wire('Drive hub and coupling',[(-.284,LANE,AXLE_Z),(-.222,LANE,AXLE_Z)],lightmetal,.023)
    for y in (-.055,.055):
        for z in (-.044,.044):
            box('Mounting screw',(-.258,LANE+y,AXLE_Z+z),(.012,.014,.014),steel,.003)
    coil = spiral('Driven helix',(-.254,LANE,AXLE_Z),steel)
    hero = pouch('Hero chip bag', goldfilm, crimp, ink, (.167,LANE,ROW+.089), hero=True, seed=9)
    flex = hero.data.shape_keys.key_blocks['Lip contact']
    follower = pouch('Next chip bag', pale, crimp, ink, (.028,LANE,ROW+.090), seed=5)
    pouch('Back chip bag',blue,crimp,ink,(-.161,LANE,ROW+.090),seed=8)

    cam_data = bpy.data.cameras.new('Physical proof camera')
    cam_data.type = 'ORTHO'
    cam = bpy.data.objects.new('Physical proof camera', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    post_shade = shade('Foreground cabinet jamb',(.063,.090,.113),.46,.24)
    wipe = box('Near cabinet frame · loop foreground', (0,0,0), (.273,.095,1.69),post_shade,.011)
    wipe.parent = cam
    wipe.rotation_euler.x = math.pi/2

    # Bake transitions into the saved scene, so the cut needs no frame handler.
    scene.frame_start, scene.frame_end = 0, FRAMES+11
    for frame in range(scene.frame_end+1):
        opening = frame<123 or frame>=FRAMES
        last = frame>=940 and frame<FRAMES
        if opening:
            oframe = frame%FRAMES
            settle = easing(0,112,oframe)
            set_camera(cam,(mix(OPEN[0],2.98,settle),mix(OPEN[1],.78,settle),mix(OPEN[2],1.56,settle)),
                       OPEN_TARGET,mix(1.40,1.45,settle))
        elif last:
            slide = easing(940,989,frame)
            set_camera(cam,tuple(mix(a,b,slide) for a,b in zip(SIDE,OPEN)),
                       tuple(mix(a,b,slide) for a,b in zip(SIDE_TARGET,OPEN_TARGET)),mix(1.49,1.40,slide))
        else:
            set_camera(cam,SIDE,SIDE_TARGET,1.49)
        near_visible = opening or (last and frame>=984)
        for obj in near:
            if frame in (0,123,984,FRAMES):
                obj.hide_render = not near_visible
                obj.keyframe_insert('hide_render',frame=frame)
        seam_frame = frame if frame>=FRAMES else frame+FRAMES if frame<17 else frame
        wipe.hide_render = not 975<=seam_frame<=1006
        wipe.location = ((1.40-.5-.052*(seam_frame-975))*cam_data.ortho_scale*9/16,0,-.48)
        wipe.keyframe_insert('hide_render',frame=frame)
        wipe.keyframe_insert('location',frame=frame)
        alpha = glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha']
        alpha.default_value = .059*easing(984,993,seam_frame) if 984<=seam_frame<=993 else .059
        alpha.keyframe_insert('default_value',frame=frame)
        roll = 0
        if opening:
            progress = 1+.19*easing(0,42,frame%FRAMES)
            bag_x = mix(.285,.336,easing(2,40,frame%FRAMES))
            bag_z = ROW+.079
            pitch = mix(.105,.21,easing(9,54,frame%FRAMES))
            bend = math.sin(math.pi*easing(2,60,frame%FRAMES))*.9
            roll = -.17*math.sin(math.pi*easing(3,61,frame%FRAMES))
        else:
            # The second run is the first run shifted 398 frames up to the stop.
            phase = frame-398 if frame>=521 else frame
            progress = easing(124,256,phase)
            bag_x = mix(.168,.300,progress)
            bag_z = ROW+.084-.007*easing(216,263,phase)
            pitch = .108*easing(212,263,phase)
            bend = .56*easing(222,264,phase)-.34*easing(264,285,phase)
            if frame>=737:
                jog = easing(737,811,frame)
                progress = 1+.27*jog
                bag_x += .067*jog
                pitch += .42*jog
                bend += .77*jog
                if frame>=814:
                    # Show the tip-over, then a gravity-shaped fall in slow motion.
                    p = min(1,(frame-814)/(907-814))
                    bag_x += .048*math.sin(p*math.pi/2)
                    bag_z = mix(ROW+.077,.355,p*p)
                    pitch = mix(.528,1.335,easing(814,903,frame))
                    bend *= 1-easing(814,862,frame)
                    if frame>=907:
                        bounce = min(1,(frame-907)/27)
                        bag_z = .355+.026*math.sin(bounce*math.pi)*(1-bounce)
                        pitch = mix(1.335,1.54,easing(907,938,frame))
        hero.location = (bag_x,LANE,bag_z)
        hero.rotation_euler = (roll,pitch,0)
        flex.value = min(1,max(0,bend))
        follower.location.x = .028+.129*progress
        coil.rotation_euler.x = -math.tau*progress
        visible_beam = not preview and 378<=frame<933 and not 883<=frame<899
        if frame in (0,378,883,899,933):
            beam.hide_render = not visible_beam
            beam.keyframe_insert('hide_render',frame=frame)
        for obj, path in ((cam,'location'),(cam,'rotation_euler'),(cam.data,'ortho_scale'),
                          (hero,'location'),(hero,'rotation_euler'),(coil,'rotation_euler'),
                          (follower,'location'),(flex,'value')):
            obj.keyframe_insert(path,frame=frame)
    for name, frame in (('The extra nudge',0),('One turn',123),('Bag hangs',261),
                        ('Drop sensor',378),('Matched replay',521),('Retry',737),
                        ('Bag releases',814),('Beam interrupted',870),('Tray contact',907)):
        scene.timeline_markers.new(name,frame=frame)
    scene.frame_set(0)
    return scene


def capture(work, variant, resolution, samples, frames, preview=False, indirect=False, save=False):
    work = Path(work)
    target = work/variant
    target.mkdir(parents=True, exist_ok=True)
    scene = build(work,preview,indirect,resolution,samples)
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=str(work/'vending-machine.blend'))
    steps = {b-a for a,b in zip(frames,frames[1:])}
    step = min(steps, default=1) if len(steps)<=1 else 1
    spans = [[frames[0]]]
    for frame in frames[1:]:
        if frame-spans[-1][-1] != step:
            spans.append([])
        spans[-1].append(frame)
    for span in spans:
        if len(span)>2:
            scene.frame_start,scene.frame_end,scene.frame_step = span[0],span[-1],step
            scene.render.filepath = str(target/'#####')
            scene.render.use_overwrite = False
            bpy.ops.render.render(animation=True)
        else:
            for frame in span:
                scene.frame_set(frame)
                scene.render.filepath = str(target/f'{frame:05}.jpg')
                bpy.ops.render.render(write_still=True)
    (target/'gpu.json').write_text(json.dumps(gpu_report(),indent=2),encoding='utf-8')
    missing = [frame for frame in frames if not (target/f'{frame:05}.jpg').is_file()]
    if missing:
        raise RuntimeError(f'Missing vending-machine frames {missing[:8]}')
