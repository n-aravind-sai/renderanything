"""Build and render the two-character scene inside Blender."""

import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def smooth(value):
    value = min(1, max(0, value))
    return value * value * (3 - 2 * value)


def material(name, color, roughness=0.36, metal=0.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Emission Color"].default_value = (*color, 1)
    shader.inputs["Emission Strength"].default_value = emission
    return mat


def finish(obj, name, mat):
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def box(name, size, mat, radius=0.035):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = finish(bpy.context.object, name, mat)
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bevel = obj.modifiers.new("Rounded edges", "BEVEL")
    bevel.width = radius
    bevel.segments = 3
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def sphere(name, size, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12)
    obj = finish(bpy.context.object, name, mat)
    obj.scale = Vector(size)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def capsule(name, radius, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=1)
    obj = finish(bpy.context.object, name, mat)
    obj.rotation_mode = "QUATERNION"
    bevel = obj.modifiers.new("Round caps", "BEVEL")
    bevel.width = radius * 0.47
    bevel.segments = 3
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def target(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def area(name, location, point, power, color, size):
    light = bpy.data.lights.new(name, "AREA")
    light.energy, light.color, light.shape, light.size = power, color, "DISK", size
    obj = bpy.data.objects.new(name, light)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    target(obj, point)


def move(obj, location, frame):
    obj.location = location
    obj.keyframe_insert(data_path="location", frame=frame)


def rotate(obj, euler, frame):
    obj.rotation_euler = euler
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def link(obj, start, end, frame):
    axis = end - start
    move(obj, (start + end) / 2, frame)
    obj.rotation_quaternion = axis.to_track_quat("Z", "Y")
    obj.scale.z = axis.length + 0.05
    obj.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    obj.keyframe_insert(data_path="scale", index=2, frame=frame)


class Figure:
    def __init__(self, name, suit, joint, visor, accent):
        self.body = box(name + " / jacket", (0.56, 0.38, 0.64), suit, 0.145)
        self.head = sphere(name + " / helmet", (0.318, 0.278, 0.329), suit)
        self.face = box(name + " / visor", (0.36, 0.065, 0.154), visor, 0.026)
        self.eyes = [sphere(name + " / eye", (0.027, 0.021, 0.026), accent) for _ in range(2)]
        self.badge = box(name + " / jacket light", (0.119, 0.028, 0.046), accent, 0.012)
        self.arms = [[capsule(name + " / arm", 0.086, suit), capsule(name + " / forearm", 0.071, joint)] for _ in range(2)]
        self.hands = [sphere(name + " / glove", (0.099, 0.084, 0.086), suit) for _ in range(2)]
        self.elbows = [sphere(name + " / elbow", (0.075,) * 3, joint) for _ in range(2)]
        self.legs = [[capsule(name + " / thigh", 0.104, suit), capsule(name + " / shin", 0.086, joint)] for _ in range(2)]
        self.boots = [box(name + " / boot", (0.205, 0.351, 0.149), suit, 0.055) for _ in range(2)]

    def pose(self, frame, base, crouch, lean, hands, glance, turn=0.0, feet=None, arm_bends=None):
        x, y = base
        hips = Vector((x, y + 0.13 * crouch, 0.94 - 0.42 * crouch))
        chest = hips + Vector((lean, -0.12 - 0.13 * crouch, 0.34))
        head = chest + Vector((0.42 * lean + glance, -0.014 - 0.09 * crouch, 0.57 - 0.05 * crouch))
        move(self.body, chest, frame)
        self.body.rotation_euler = (0.26 * crouch, 1.25 * lean, turn)
        self.body.keyframe_insert(data_path="rotation_euler", frame=frame)
        move(self.head, head, frame)
        move(self.face, head + Vector((glance * 0.40, -0.248, -0.014)), frame)
        for index, side in enumerate((-1, 1)):
            move(self.eyes[index], self.face.location + Vector((side * 0.087, -0.039, 0.006)), frame)
            shoulder = chest + Vector((side * 0.272, -0.004, 0.17))
            hand = Vector(hands[index])
            elbow = shoulder.lerp(hand, 0.47) + Vector((side * 0.135, 0.11, -0.165))
            if arm_bends is not None and arm_bends[index] is not None:
                elbow = Vector(arm_bends[index])
            link(self.arms[index][0], shoulder, elbow, frame)
            link(self.arms[index][1], elbow, hand, frame)
            move(self.elbows[index], elbow, frame)
            move(self.hands[index], hand, frame)
            boot = Vector((x + side * 0.195, y - 0.065 + side * 0.105, 0.081))
            knee = Vector((boot.x + side * 0.02, y - 0.40 * crouch, 0.46 - 0.19 * crouch))
            if feet is not None:
                offset = Vector(feet[index])
                boot += offset
                knee += 0.60 * offset
            move(self.boots[index], boot, frame)
            link(self.legs[index][0], hips + Vector((side * 0.148, 0, 0)), knee, frame)
            link(self.legs[index][1], knee, boot + Vector((0, 0.065, 0.042)), frame)
        move(self.badge, chest + Vector((-0.12, -0.185, 0.109)), frame)


def build(config, output, size, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 5 if draft else 14
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.glossy_bounces = 2
    cycles = bpy.context.preferences.addons["cycles"].preferences
    for device_type in ("OPTIX", "CUDA"):
        try:
            cycles.compute_device_type = device_type
            cycles.get_devices()
            gpu = [device for device in cycles.devices if device.type == device_type]
            if gpu:
                for device in cycles.devices:
                    device.use = device in gpu
                scene.cycles.device = "GPU"
                break
        except (TypeError, RuntimeError):
            continue
    if os.environ.get("RENDER_STUDIO_ENGINE", "eevee") == "eevee":
        scene.render.engine = "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = 8 if draft else 20
        scene.eevee.use_raytracing = True
        scene.eevee.ray_tracing_method = "SCREEN"
    print(f"Studio renderer {scene.render.engine}", flush=True)
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.fps = config["fps"]
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 12
    scene.render.filepath = str(output / "frame_")
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Studio ambient")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (0.19, 0.27, 0.46, 1)
    sky.inputs["Strength"].default_value = 0.28

    bpy.ops.object.camera_add(location=(1.65, -16, 5.65))
    camera = bpy.context.object
    camera.data.type, camera.data.ortho_scale = "ORTHO", 10.65
    target(camera, (0.0, 0.0, 1.28))
    scene.camera = camera
    area("Soft box", (-3, -4, 5), (0, 0, 0.7), 600, (0.79, 0.87, 1), 4.0)
    area("Cold rim", (1.8, 2.7, 3.7), (0, 0, 0.8), 760, (0.41, 0.64, 1), 3.7)
    area("Warm edge", (5, 1, 4.3), (1, 0, 0.8), 350, (1, 0.77, 0.54), 3.0)
    area("Background wash", (-2, 6.2, 4.5), (0, 5.5, 0), 820, (0.27, 0.42, 0.70), 5.5)
    floor = box("Reflective cyclorama", (100, 100, 0.10), material("Blue graphite floor", (0.031, 0.05, 0.078), 0.18, 0.48))
    floor.location.z = -0.064
    if scene.render.engine == "BLENDER_EEVEE":
        probe = bpy.data.lightprobes.new("Floor reflection", "PLANE")
        probe.influence_distance = 4
        mirror = bpy.data.objects.new("Floor reflection", probe)
        bpy.context.collection.objects.link(mirror)
        mirror.location.z = -0.013
        mirror.scale = (6, 6, 1)

    clothing = material("Graphite enamel", (0.018, 0.028, 0.044), 0.29, 0.28)
    joints = material("Rubberized joints", (0.029, 0.042, 0.064), 0.43, 0.13)
    glass = material("Smoked glass", (0.006, 0.014, 0.025), 0.15, 0.50)
    amber = material("Copper status", (0.99, 0.34, 0.083), emission=0.78)
    mint = material("Mint status", (0.27, 0.90, 0.80), emission=0.82)
    stone = [material(f"Block tone {i}", tuple(channel * gain for channel in config["block_rgb"]), 0.52)
             for i, gain in enumerate((0.81, 0.93, 1.0, 1.09))]
    checker = Figure("Checker", clothing, joints, glass, amber)
    builder = Figure("Builder", clothing, joints, glass, mint)
    width, depth, height = config["block_size"]
    columns, rows = config["columns"], config["rows"]
    count = columns * rows
    left, right, wall_y, feed_x = -1.30, 1.15, -0.27, 2.30
    gap = 0.019
    tool = box("Level body", (width * 0.92, 0.115, 0.085), amber, 0.022)
    bubble = box("Level inset", (width * 0.29, 0.020, 0.033), glass, 0.009)
    pages = material("Paper edges", (0.67, 0.60, 0.44), 0.57)
    books = config.get("prop", "brick") == "book"

    def piece(name, tone):
        body = box(name, (width, depth, height), tone, 0.023)
        if books:
            edge = box(name + " / pages", (width * 0.89, 0.015, height * 0.74), pages, 0.009)
            edge.parent = body
            edge.location = (0, -depth / 2, 0)
        return body

    check_block = piece("Single workpiece", stone[3])
    blocks = [piece("Placed block %02d" % (i + 1), stone[i % len(stone)]) for i in range(count)]
    start, interval = config["first_place"], config["place_interval"]
    is_collapse = config.get("twist") == "collapse"
    collapse_time = config.get("collapse_time", 14.8)

    move(check_block, (left, wall_y, height / 2), 1)
    for frame in range(1, round(config["duration"] * config["fps"]) + 1):
        time = (frame - 1) / config["fps"]
        action = (time - start) / interval
        index = min(count - 1, max(0, math.floor(action)))
        progress = min(1, max(0, action - index))
        checked = 0.5 - 0.5 * math.cos(time * math.tau / config["check_period"])
        stop = smooth((action - count - 0.15) / 1.75)
        check_stop = smooth((time - config["duration"] + 1.85) / 0.75)
        
        tool_x = left + 0.12 * (checked - 0.5) * (1 - check_stop)
        tool_z = height + 0.054 + 0.10 * (checked ** 5) * (1 - check_stop)
        tilt = 0.26 * math.sin(time * math.tau / config["check_period"]) * checked * (1 - check_stop)
        
        glance = 0.11 * check_stop
        crouch = (0.87 + 0.11 * checked) * (1 - 0.42 * check_stop)
        lean = 0.062 * checked + 0.07 * check_stop
        turn = 0.0

        if is_collapse:
            look_start = collapse_time + 0.35
            look_in = smooth((time - look_start) / 0.45)
            look_out = smooth((time - (look_start + 2.5)) / 0.55)
            look = look_in * (1 - look_out)
            tool_z += 0.08 * look
            tilt *= (1 - look)
            checked *= (1 - look)
            crouch = crouch * (1 - 0.18 * look)
            glance = glance * (1 - look) + 0.20 * look
            turn = -0.32 * look

        move(tool, (tool_x, wall_y - 0.018, tool_z), frame)
        move(bubble, (tool_x, wall_y - 0.080, tool_z + 0.004), frame)
        for part in (tool, bubble):
            part.rotation_euler.y = tilt
            part.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
        hand_a = Vector((tool_x - width * 0.44, wall_y + 0.008, tool_z + 0.032 + tilt * width / 2))
        hand_b = Vector((tool_x + width * 0.39, wall_y + 0.045, tool_z + 0.012 - tilt * width / 2))
        hand_a = hand_a.lerp(Vector((left - 0.43, 0.43, 0.65)), check_stop)
        hand_b = hand_b.lerp(Vector((left + 0.40, 0.38, 0.68)), check_stop)
        checker.pose(frame, (left, 0.58), crouch, lean, (hand_a, hand_b), glance, turn)

        active_position = None
        for i, block in enumerate(blocks):
            col, row = i % columns, i // columns
            goal_x = right + (col - (columns - 1) / 2) * (width + gap)
            goal = Vector((goal_x, wall_y + 0.017 * (row % 2), height / 2 + row * (height + gap)))
            remaining = count - i - 1
            supply = Vector((feed_x + 0.05 * (remaining % 2), 0.09 + (remaining // 4) * (depth + 0.025),
                             height / 2 + (remaining % 4) * (height + 0.012)))
            if i < index:
                position = goal
            elif i > index:
                position = supply
            else:
                travel = smooth((progress - 0.16) / 0.63)
                position = supply.lerp(goal, travel)
                position.z += math.sin(math.pi * travel) * 0.37
                active_position = position

            if is_collapse and time >= collapse_time:
                row_delay = (rows - 1 - row) * 0.08 + (col % 2) * 0.03
                t_fall = max(0.0, time - collapse_time - row_delay)
                if t_fall > 0.0:
                    z_floor = height / 2 + 0.005 * i
                    t_ground = math.sqrt(max(0.001, 2 * (goal.z - z_floor) / 9.8))
                    if t_fall < t_ground:
                        z = goal.z - 0.5 * 9.8 * (t_fall ** 2)
                    else:
                        t_after = t_fall - t_ground
                        v_bounce = 0.32 * 9.8 * t_ground
                        t_bounce_end = 2 * (v_bounce / 9.8)
                        if t_after < t_bounce_end:
                            z = z_floor + v_bounce * t_after - 0.5 * 9.8 * (t_after ** 2)
                        else:
                            z = z_floor

                    vy = -(0.75 + 0.22 * row + 0.10 * math.sin(i * 2.3))
                    vx = (col - 1) * 0.52 + 0.15 * math.cos(i * 3.1)
                    slide = 1.0 - math.exp(-3.5 * t_fall)
                    x = goal.x + vx * slide * 0.72
                    y = goal.y + vy * slide * 0.85
                    position = Vector((x, y, z))

                    rot_x = min(math.pi * 0.5, 2.8 * t_fall) + 0.35 * math.sin(i * 1.8) * min(1.0, t_fall)
                    rot_y = (col - 1) * 0.40 * min(1.0, t_fall) + 0.15 * math.cos(i)
                    rot_z = 0.45 * (col - 1) * min(1.0, t_fall) + 0.2 * math.sin(i * 4.1)
                    rotate(block, Vector((rot_x, rot_y, rot_z)), frame)

            move(block, position, frame)

        resting = Vector((right + 0.54, 0.37, 0.71 + 0.27 * stop))
        grip = active_position + Vector((width * 0.28, depth * 0.42, height * 0.44))
        attachment = smooth((progress + 0.03) / 0.16) * (1 - smooth((progress - 0.79) / 0.21))
        reach = resting.lerp(grip, attachment)
        reach.z += 0.40 * stop
        other = Vector((right - 0.41 + 0.13 * attachment, 0.31 - 0.33 * attachment, 0.69 + 0.25 * attachment + 0.23 * stop))

        b_crouch = (0.80 - 0.095 * (index // columns)) * (1 - 0.82 * stop)
        b_lean = 0.09 * attachment + 0.033 * math.sin(progress * math.tau)
        b_glance = -0.06 * stop

        if is_collapse:
            if collapse_time - 0.6 <= time < collapse_time:
                tap_p = smooth((time - (collapse_time - 0.6)) / 0.6)
                top_goal = Vector((right, wall_y, height / 2 + (rows - 1) * (height + gap) + height * 0.4))
                reach = reach.lerp(top_goal + Vector((0, depth * 0.25, 0.05)), tap_p)
            elif time >= collapse_time:
                panic = smooth((time - collapse_time) / 0.35)
                b_crouch = 0.08 + 0.32 * panic
                b_lean = -0.16 * panic
                b_glance = -0.18 * panic

                b_hips = Vector((right + 0.05, 0.62 + 0.13 * b_crouch, 0.94 - 0.42 * b_crouch))
                b_chest = b_hips + Vector((b_lean, -0.12 - 0.13 * b_crouch, 0.34))
                b_head = b_chest + Vector((0.42 * b_lean + b_glance, -0.014 - 0.09 * b_crouch, 0.57 - 0.05 * b_crouch))

                head_left = b_head + Vector((-0.27, -0.04, 0.06))
                head_right = b_head + Vector((0.27, -0.04, 0.06))
                other = other.lerp(head_left, panic)
                reach = reach.lerp(head_right, panic)

        builder.pose(frame, (right + 0.05, 0.62), b_crouch, b_lean, (other, reach), b_glance)
    return scene


if __name__ == "__main__":
    config_file, output_dir, width, height, mode, selection = sys.argv[sys.argv.index("--") + 1:]
    payload = json.loads(Path(config_file).read_text(encoding="utf-8"))
    output = Path(output_dir)
    project = build(payload, output, (int(width), int(height)), mode == "draft")
    project.frame_start = 1
    project.frame_end = round(payload["duration"] * payload["fps"])
    if selection and selection != "-":
        for frame in map(int, selection.split(",")):
            project.frame_set(frame)
            project.render.filepath = str(output / f"frame_{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
