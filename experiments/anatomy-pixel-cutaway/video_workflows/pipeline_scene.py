"""Build and render the bucket vs pipeline two-character scene inside Blender."""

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


def cylinder(name, radius, depth, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=depth)
    obj = finish(bpy.context.object, name, mat)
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
    obj.scale.z = max(0.001, axis.length)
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

    def pose(self, frame, base, crouch, lean, hands, glance, turn=0.0):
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
            link(self.arms[index][0], shoulder, elbow, frame)
            link(self.arms[index][1], elbow, hand, frame)
            move(self.elbows[index], elbow, frame)
            move(self.hands[index], hand, frame)
            boot = Vector((x + side * 0.195, y - 0.065 + side * 0.105, 0.081))
            knee = Vector((boot.x + side * 0.02, y - 0.40 * crouch, 0.46 - 0.19 * crouch))
            move(self.boots[index], boot, frame)
            link(self.legs[index][0], hips + Vector((side * 0.148, 0, 0)), knee, frame)
            link(self.legs[index][1], knee, boot + Vector((0, 0.065, 0.042)), frame)
        move(self.badge, chest + Vector((-0.12, -0.185, 0.109)), frame)


def build(config, output, size, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 8 if draft else 20
    scene.eevee.use_raytracing = True
    scene.eevee.ray_tracing_method = "SCREEN"
    
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    fps = config.get("fps", 30)
    scene.render.fps = fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 12
    scene.render.filepath = str(output / "frame_")
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Studio ambient")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (0.17, 0.25, 0.44, 1)
    sky.inputs["Strength"].default_value = 0.30

    bpy.ops.object.camera_add(location=(0.0, -17.5, 6.2))
    camera = bpy.context.object
    camera.data.type, camera.data.ortho_scale = "ORTHO", 11.2
    target(camera, (0.0, 0.3, 1.1))
    scene.camera = camera

    area("Soft box", (-3.5, -4, 5.5), (0, 0, 0.7), 650, (0.80, 0.88, 1), 4.5)
    area("Cold rim", (2.2, 3.2, 4.0), (0, 0, 0.8), 780, (0.42, 0.65, 1), 4.0)
    area("Warm edge", (5.2, 1.2, 4.5), (1, 0, 0.8), 380, (1, 0.78, 0.55), 3.2)
    area("Background wash", (-2, 7.0, 5.0), (0, 5.5, 0), 850, (0.28, 0.44, 0.72), 6.0)

    # Floor cyclorama
    floor = box("Reflective floor", (100, 100, 0.10), material("Blue graphite floor", (0.031, 0.05, 0.078), 0.18, 0.48))
    floor.location.z = -0.064

    # Materials
    clothing = material("Graphite enamel", (0.018, 0.028, 0.044), 0.29, 0.28)
    joints = material("Rubberized joints", (0.029, 0.042, 0.064), 0.43, 0.13)
    glass = material("Smoked glass", (0.006, 0.014, 0.025), 0.15, 0.50)
    amber = material("Copper amber status", (0.99, 0.38, 0.08), emission=0.85)
    mint = material("Mint cyan status", (0.25, 0.92, 0.82), emission=0.85)
    wood = material("Cistern wood", (0.22, 0.14, 0.09), 0.70)
    metal_band = material("Iron bands", (0.12, 0.13, 0.15), 0.35, 0.80)
    water_mat = material("River water", (0.08, 0.52, 0.95), 0.10, 0.10, emission=0.35)
    pipe_copper = material("Polished copper pipe", (0.86, 0.48, 0.22), 0.22, 0.90)
    valve_red = material("Valve red", (0.92, 0.12, 0.12), 0.32, 0.10)
    bucket_mat = material("Galvanized bucket", (0.48, 0.52, 0.56), 0.35, 0.75)
    jet_mat = material("Jet water beam", (0.25, 0.85, 1.0), 0.05, 0.0, emission=3.5)

    # River in the background (Y = 2.4)
    river_bed = box("River bed", (10.0, 1.4, 0.25), material("Stone riverbank", (0.06, 0.08, 0.11), 0.8))
    river_bed.location = (0, 2.4, 0.06)
    river_water = box("River flow", (9.8, 1.2, 0.18), water_mat)
    river_water.location = (0, 2.4, 0.14)

    # Tubs in foreground (Y = -0.55)
    left_x, right_x, tub_y = -1.65, 1.65, -0.55
    tub_l = cylinder("Left Tub", 0.48, 0.55, wood)
    tub_l.location = (left_x, tub_y, 0.275)
    band_l = cylinder("Left Tub Band", 0.49, 0.06, metal_band)
    band_l.location = (left_x, tub_y, 0.28)
    water_l = cylinder("Left Tub Water", 0.45, 0.05, water_mat)
    water_l.location = (left_x, tub_y, 0.08)

    tub_r = cylinder("Right Tub", 0.48, 0.55, wood)
    tub_r.location = (right_x, tub_y, 0.275)
    band_r = cylinder("Right Tub Band", 0.49, 0.06, metal_band)
    band_r.location = (right_x, tub_y, 0.28)
    water_r = cylinder("Right Tub Water", 0.45, 0.05, water_mat)
    water_r.location = (right_x, tub_y, 0.06)

    # Characters
    carrier = Figure("Carrier", clothing, joints, glass, amber)
    builder = Figure("Builder", clothing, joints, glass, mint)

    # Carrier's Bucket
    bucket = cylinder("Water bucket", 0.16, 0.30, bucket_mat)
    bucket_water = cylinder("Bucket water", 0.15, 0.05, water_mat)
    bucket_water.parent = bucket
    bucket_water.location = (0, 0, 0.10)

    # Builder's Pipeline components
    # 4 Pipe segments connecting river (Y=2.0) down to tub (Y=-0.55)
    pipe_y_starts = [2.0, 1.35, 0.70, 0.05]
    pipe_y_ends = [1.35, 0.70, 0.05, -0.55]
    pipes = []
    for p_idx in range(4):
        p_obj = cylinder(f"Pipe Section {p_idx+1}", 0.075, 0.65, pipe_copper)
        p_obj.rotation_euler = (math.pi / 2, 0, 0)
        pipes.append(p_obj)
    
    # Valve wheel and spout over right tub
    valve_mount = box("Valve mount", (0.16, 0.16, 0.25), pipe_copper, 0.02)
    valve_mount.location = (right_x, -0.55, 0.62)
    valve_wheel = cylinder("Valve wheel", 0.18, 0.04, valve_red)
    valve_wheel.location = (right_x, -0.55, 0.76)
    
    # Water Jet Spray Beam (capsule linking valve nozzle to target)
    jet_beam = capsule("Water jet beam", 0.11, jet_mat)
    jet_beam.scale = (1, 1, 0.001)

    # Total duration & frames
    duration = config.get("duration", 30)
    total_frames = round(duration * fps)

    # Timing milestones (in seconds):
    # Carrier 3 round-trips:
    # Trip 1: 0.5s - 7.0s
    # Trip 2: 7.0s - 14.0s
    # Trip 3: 14.0s - 21.0s
    # Rest/Panting: 21.0s - 22.8s
    # BLASTED: 22.8s - 26.5s (launches flying off-screen)
    #
    # Builder:
    # Pipe 1: placed by 5.0s
    # Pipe 2: placed by 10.0s
    # Pipe 3: placed by 15.5s
    # Pipe 4 + Valve: placed by 20.5s
    # Cranking Valve: 21.0s - 22.7s
    # JET ACTIVATES: 22.8s!
    # Directs jet at carrier: 22.8s - 25.5s
    # Swivels to fill tub: 25.5s - 28.0s (tub floods to 100%)
    # Proud celebration: 28.0s - 30.0s

    for frame in range(1, total_frames + 1):
        time = (frame - 1) / fps

        # --- Pipeline Visibility & Placement ---
        # Pipe 1
        p1_time = smooth((time - 1.0) / 3.8)
        pipes[0].location = (right_x, 2.0 - 0.325 * p1_time, 0.18 if p1_time > 0.1 else -10.0)
        # Pipe 2
        p2_time = smooth((time - 5.5) / 4.2)
        pipes[1].location = (right_x, 1.35 - 0.325 * p2_time, 0.18 if p2_time > 0.1 else -10.0)
        # Pipe 3
        p3_time = smooth((time - 10.5) / 4.5)
        pipes[2].location = (right_x, 0.70 - 0.325 * p3_time, 0.18 if p3_time > 0.1 else -10.0)
        # Pipe 4
        p4_time = smooth((time - 16.0) / 4.5)
        pipes[3].location = (right_x, 0.05 - 0.30 * p4_time, 0.18 if p4_time > 0.1 else -10.0)

        for p_idx, p_obj in enumerate(pipes):
            p_obj.keyframe_insert(data_path="location", frame=frame)

        # Valve wheel rotation
        if 21.0 <= time < 22.8:
            wheel_rot = (time - 21.0) / 1.8 * math.tau * 2
            valve_wheel.rotation_euler.z = wheel_rot
        else:
            valve_wheel.rotation_euler.z = 0
        valve_wheel.keyframe_insert(data_path="rotation_euler", index=2, frame=frame)

        # --- Right Tub Water Level ---
        if time < 25.2:
            r_water_z = 0.06
        else:
            fill_p = smooth((time - 25.2) / 1.6)
            r_water_z = 0.06 + 0.44 * fill_p
        water_r.location.z = r_water_z
        water_r.keyframe_insert(data_path="location", index=2, frame=frame)

        # --- Left Tub Water Level ---
        if time < 6.5:
            l_water_z = 0.08
        elif time < 13.5:
            l_water_z = 0.08 + 0.10 * smooth((time - 6.0) / 0.8)
        elif time < 20.5:
            l_water_z = 0.18 + 0.10 * smooth((time - 13.0) / 0.8)
        else:
            l_water_z = 0.28 + 0.08 * smooth((time - 20.0) / 0.8)
        water_l.location.z = l_water_z
        water_l.keyframe_insert(data_path="location", index=2, frame=frame)

        # --- Left Character (Bucket Carrier) Motion & Pose ---
        is_blasted = time >= 22.8
        if not is_blasted:
            # Walking cycles between tub (Y = -0.55) and river (Y = 1.8)
            # Cycle 1: 0 - 7s
            # Cycle 2: 7 - 14s
            # Cycle 3: 14 - 21s
            # Cycle 4: 21 - 22.8s (standing tired next to tub)
            if time < 21.0:
                cycle_time = (time % 7.0) / 7.0
                if cycle_time < 0.42:
                    # Walking up to river
                    p = smooth(cycle_time / 0.42)
                    c_y = -0.55 + 2.25 * p
                    c_crouch = 0.15 + 0.08 * math.sin(cycle_time * 28)
                    c_lean = 0.06
                    glance = 0.0
                    bucket_pos = Vector((left_x + 0.35, c_y + 0.05, 0.45 + 0.06 * math.sin(cycle_time * 28)))
                elif cycle_time < 0.55:
                    # Dipping bucket in river
                    p = smooth((cycle_time - 0.42) / 0.13)
                    c_y = 1.70
                    c_crouch = 0.75 * math.sin(p * math.pi)
                    c_lean = 0.12 * math.sin(p * math.pi)
                    glance = 0.0
                    bucket_pos = Vector((left_x + 0.25, 1.95, 0.20 - 0.12 * math.sin(p * math.pi)))
                elif cycle_time < 0.90:
                    # Walking back with heavy bucket
                    p = smooth((cycle_time - 0.55) / 0.35)
                    c_y = 1.70 - 2.25 * p
                    c_crouch = 0.28 + 0.12 * math.sin(cycle_time * 24)
                    c_lean = -0.09  # leaning back carrying heavy water
                    glance = 0.0
                    bucket_pos = Vector((left_x + 0.38, c_y - 0.02, 0.38 + 0.05 * math.sin(cycle_time * 24)))
                else:
                    # Pouring bucket into tub
                    p = smooth((cycle_time - 0.90) / 0.10)
                    c_y = -0.55
                    c_crouch = 0.45 * math.sin(p * math.pi)
                    c_lean = 0.15 * math.sin(p * math.pi)
                    glance = 0.0
                    bucket_pos = Vector((left_x + 0.22, tub_y, 0.58 - 0.15 * math.sin(p * math.pi)))
                c_base = (left_x, c_y)
                hand_r = bucket_pos + Vector((0.0, 0.0, 0.15))
                hand_l = Vector((left_x - 0.32, c_y - 0.05, 0.52))
                carrier.pose(frame, c_base, c_crouch, c_lean, (hand_l, hand_r), glance)
                move(bucket, bucket_pos, frame)
                rotate(bucket, Vector((0.4 * (1 if cycle_time > 0.90 else 0), 0, 0)), frame)
            else:
                # Panting, wiped out standing next to tub (21.0 - 22.8s)
                pant_p = math.sin((time - 21.0) * 14)
                c_base = (left_x, -0.55)
                c_crouch = 0.42 + 0.12 * pant_p
                c_lean = 0.18 + 0.06 * pant_p
                hand_l = Vector((left_x - 0.25, -0.52, 0.65))
                hand_r = Vector((left_x + 0.25, -0.52, 0.65))
                carrier.pose(frame, c_base, c_crouch, c_lean, (hand_l, hand_r), 0.12)
                bucket_pos = Vector((left_x + 0.45, -0.45, 0.15))
                move(bucket, bucket_pos, frame)
                rotate(bucket, Vector((0, 0, 0)), frame)
        else:
            # --- BLAST OFF! (time >= 22.8s) ---
            t_blast = time - 22.8
            # Carrier flies up and backwards to the left off-screen!
            c_x = left_x - 1.8 * t_blast - 0.45 * (t_blast ** 2)
            c_y = -0.55 - 0.8 * t_blast
            c_z = 0.94 + 2.8 * t_blast - 0.5 * 3.8 * (t_blast ** 2)
            
            spin_x = 3.5 * t_blast
            spin_z = 4.2 * t_blast
            
            # Flailing limbs
            flail_l = Vector((c_x - 0.5, c_y - 0.2, c_z + 0.4 * math.sin(t_blast * 20)))
            flail_r = Vector((c_x + 0.4, c_y + 0.3, c_z + 0.5 * math.cos(t_blast * 22)))
            carrier.pose(frame, (c_x, c_y), 0.1, -0.3, (flail_l, flail_r), -0.2, turn=spin_z)
            
            # Bucket spins away into the stratosphere
            b_x = left_x + 0.45 - 2.5 * t_blast
            b_y = -0.45 - 1.2 * t_blast
            b_z = 0.15 + 3.8 * t_blast - 0.5 * 4.5 * (t_blast ** 2)
            move(bucket, Vector((b_x, b_y, b_z)), frame)
            rotate(bucket, Vector((t_blast * 8, t_blast * 12, t_blast * 5)), frame)

        # --- Right Character (Builder) Motion & Pose ---
        if time < 20.5:
            # Carrying and fixing pipes
            b_progress = time / 20.5
            b_crouch = 0.35 + 0.15 * math.sin(time * 3.2)
            b_lean = 0.08 * math.sin(time * 2.1)
            b_y = 1.5 - 2.0 * (b_progress % 0.25) * 4
            b_hand_l = Vector((right_x - 0.28, b_y - 0.1, 0.45))
            b_hand_r = Vector((right_x + 0.28, b_y + 0.1, 0.45))
            builder.pose(frame, (right_x + 0.45, b_y), b_crouch, b_lean, (b_hand_l, b_hand_r), -0.08)
        elif time < 22.8:
            # Turning the valve wheel with two hands
            b_crouch = 0.22
            b_lean = -0.06
            hand_l = Vector((right_x - 0.15, -0.55, 0.76))
            hand_r = Vector((right_x + 0.15, -0.55, 0.76))
            builder.pose(frame, (right_x + 0.45, -0.55), b_crouch, b_lean, (hand_l, hand_r), -0.15)
        elif time < 26.0:
            # Jet spraying: watching the carrier fly in shock & glee
            b_crouch = 0.12
            b_lean = -0.10
            hand_l = Vector((right_x - 0.12, -0.55, 0.72))
            hand_r = Vector((right_x + 0.35, -0.40, 0.85)) # pointing or holding
            builder.pose(frame, (right_x + 0.45, -0.55), b_crouch, b_lean, (hand_l, hand_r), -0.45, turn=-0.35)
        else:
            # Proud arms crossed, watching tub fill up
            b_crouch = 0.05
            b_lean = 0.02
            hand_l = Vector((right_x + 0.35, -0.62, 0.82))
            hand_r = Vector((right_x + 0.30, -0.60, 0.80))
            builder.pose(frame, (right_x + 0.45, -0.55), b_crouch, b_lean, (hand_l, hand_r), -0.10)

        # --- Water Jet Spray Beam ---
        # Nozzle is at right_x, -0.55, 0.62
        nozzle_pt = Vector((right_x - 0.08, -0.55, 0.62))
        if 22.8 <= time < 25.5:
            # Target is carrier flying back
            jet_target = Vector((left_x - 1.2 * (time - 22.8), -0.55, 0.95 + 1.2 * (time - 22.8)))
            link(jet_beam, nozzle_pt, jet_target, frame)
        elif 25.5 <= time < 27.5:
            # Jet swivels down to fill right tub
            p_fill = smooth((time - 25.5) / 0.4)
            swivel_target = Vector((right_x, -0.55, 0.15))
            current_target = Vector((left_x, -0.55, 0.95)).lerp(swivel_target, p_fill)
            link(jet_beam, nozzle_pt, current_target, frame)
        else:
            # Hidden
            move(jet_beam, Vector((0, 0, -10)), frame)

    return scene


if __name__ == "__main__":
    config_file, output_dir, width, height, mode, selection = sys.argv[sys.argv.index("--") + 1:]
    payload = json.loads(Path(config_file).read_text(encoding="utf-8"))
    output = Path(output_dir)
    project = build(payload, output, (int(width), int(height)), mode == "draft")
    project.frame_start = 1
    project.frame_end = round(payload.get("duration", 30) * payload.get("fps", 30))
    if selection and selection != "-":
        for frame in map(int, selection.split(",")):
            project.frame_set(frame)
            project.render.filepath = str(output / f"frame_{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
