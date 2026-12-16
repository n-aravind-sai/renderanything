"""Blender 5.3 pass exporter and zero-flicker camera-projected room renderer."""

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

from mechanism_batch import FPS, ROOT, SIZE


DRY_PIPE_SET_NAMES = frozenset({
    'Riser room concrete floor',
    'Concrete back wall right',
    'Concrete back wall below louver',
    'Concrete back wall above louver',
    'Wall base stripe',
    'Wall lower skirt',
    'Snowy parking deck outside',
    'Steel winter louver slat',
    'Snow sill drift',
    'Ceiling conduit bracket',
    'Cage lamp globe',
    'Floor safety bollard',
})

EPISODE_CONFIG = {
    'dry-pipe-valve': {
        'work': ROOT / 'renders/previews/motion-lab-dry-pipe-valve/dry-pipe-valve',
        'set_names': DRY_PIPE_SET_NAMES,
    },
}


def _is_set_object(obj, set_names):
    base = obj.name.split('.')[0]
    return obj.name in set_names or base in set_names


def _find_layer_collection(layer_coll, target_name):
    if layer_coll.collection.name == target_name:
        return layer_coll
    for child in layer_coll.children:
        found = _find_layer_collection(child, target_name)
        if found is not None:
            return found
    return None


def _clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    bpy.ops.outliner.orphans_purge(do_recursive=True)


def _setup_stage(key, samples):
    from dry_pipe_valve_scene import DryPipeStage

    if key not in EPISODE_CONFIG:
        raise ValueError(f'Unsupported pilot episode: {key}')
    cfg = EPISODE_CONFIG[key]
    work = cfg['work']
    plan = json.loads((work / 'timing.json').read_text(encoding='utf-8'))

    _clear_scene()
    stage = DryPipeStage(plan)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.fps = FPS
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.compression = 15
    scene.render.use_file_extension = True
    scene.eevee.taa_render_samples = samples
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.0

    set_coll = bpy.data.collections.new('Background Set')
    scene.collection.children.link(set_coll)
    set_objects = []
    truth_objects = []
    for obj in list(stage.room.objects):
        if _is_set_object(obj, cfg['set_names']):
            stage.room.objects.unlink(obj)
            set_coll.objects.link(obj)
            set_objects.append(obj)
        else:
            truth_objects.append(obj)

    for coll in (stage.valve, stage.naive, stage.fx, stage.tech.owner):
        truth_objects.extend(coll.objects)

    stage.apply(0)
    return stage, plan, work, set_coll, set_objects, truth_objects


def initialize(key, out_dir, samples=12):
    """Initialize the Blender scene and partition Truth objects from Background Set."""
    global STATE
    stage, plan, work, set_coll, set_objects, truth_objects = _setup_stage(key, samples)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    STATE = {
        'key': key,
        'stage': stage,
        'plan': plan,
        'work': work,
        'out': out,
        'set_coll': set_coll,
        'set_objects': set_objects,
        'truth_objects': truth_objects,
        'anchors': {},
    }
    print(f'Initialized {key}: {len(set_objects)} set objs, {len(truth_objects)} truth objs', flush=True)


def _write_gpu_report(out):
    from pilatus_rtx import gpu_report

    gpu_path = out / 'gpu.json'
    if not gpu_path.exists():
        gpu_path.write_text(json.dumps(gpu_report(), indent=2), encoding='utf-8')


def export_truth(frames):
    """Render pixel-locked RGBA Truth PNGs with Background Set held out."""
    stage = STATE['stage']
    scene = stage.scene
    out = STATE['out']
    truth_dir = out / 'truth'
    truth_dir.mkdir(parents=True, exist_ok=True)

    lc_set = _find_layer_collection(bpy.context.view_layer.layer_collection, STATE['set_coll'].name)
    lc_set.holdout = True
    scene.use_nodes = False
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'

    for f in frames:
        scene.frame_set(f + 1)
        STATE['anchors'][str(f)] = stage.apply(f)
        for obj in STATE['set_objects']:
            obj.hide_render = False
        scene.render.filepath = str(truth_dir / f'{f:04}.png')
        bpy.ops.render.render(write_still=True)
        _write_gpu_report(out)

    (out / 'anchors.json').write_text(json.dumps(STATE['anchors'], separators=(',', ':')), encoding='utf-8')
    lc_set.holdout = False
    print(f'Exported truth RGBA frames: {frames[0]}..{frames[-1]} ({len(frames)})', flush=True)


def export_room_guide(frame):
    """Render clean Background Set RGB + inverted normalized Depth PNGs without Truth clutter."""
    stage = STATE['stage']
    scene = stage.scene
    out = STATE['out']
    base_dir = out / 'room_base'
    depth_dir = out / 'room_depth'
    base_dir.mkdir(parents=True, exist_ok=True)
    depth_dir.mkdir(parents=True, exist_ok=True)

    scene.frame_set(frame + 1)
    stage.apply(frame)

    saved_hide = {obj: obj.hide_render for obj in STATE['truth_objects']}
    for obj in STATE['truth_objects']:
        obj.hide_render = True
    for obj in STATE['set_objects']:
        obj.hide_render = False

    lc_set = _find_layer_collection(bpy.context.view_layer.layer_collection, STATE['set_coll'].name)
    lc_set.holdout = False

    bpy.context.view_layer.use_pass_z = True
    scene.use_nodes = False
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'

    scene.render.filepath = str(base_dir / f'{frame:04}.png')
    bpy.ops.render.render(write_still=True)
    _write_gpu_report(out)

    ng = bpy.data.node_groups.new('DepthExportComp', 'CompositorNodeTree')
    scene.compositing_node_group = ng
    scene.use_nodes = True
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')

    rl = ng.nodes.new('CompositorNodeRLayers')
    go = ng.nodes.new('NodeGroupOutput')
    norm = ng.nodes.new('CompositorNodeNormalize')
    inv = ng.nodes.new('CompositorNodeInvert')
    inv.inputs['Invert Color'].default_value = True
    inv.inputs['Invert Alpha'].default_value = False

    ng.links.new(rl.outputs['Depth'], norm.inputs['Value'])
    ng.links.new(norm.outputs['Value'], inv.inputs['Color'])
    ng.links.new(inv.outputs['Color'], go.inputs['Image'])

    scene.view_settings.view_transform = 'Raw'
    scene.view_settings.look = 'None'
    scene.render.image_settings.color_mode = 'BW'
    scene.render.filepath = str(depth_dir / f'{frame:04}.png')
    bpy.ops.render.render(write_still=True)

    scene.use_nodes = False
    scene.compositing_node_group = None
    bpy.data.node_groups.remove(ng)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.image_settings.color_mode = 'RGBA'
    for obj, was_hidden in saved_hide.items():
        obj.hide_render = was_hidden
    print(f'Exported room guide RGB+Depth at frame {frame}', flush=True)


def _build_camera_projected_material(image_path, projector_obj, lens_mm):
    img = bpy.data.images.load(str(image_path), check_existing=True)
    img.colorspace_settings.name = 'sRGB'

    mat = bpy.data.materials.new('ComfyProjectedRoom')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    tex_coord.object = projector_obj

    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tex_coord.outputs['Object'], sep.inputs['Vector'])

    neg_z = nt.nodes.new('ShaderNodeMath')
    neg_z.operation = 'MULTIPLY'
    neg_z.inputs[1].default_value = -1.0
    nt.links.new(sep.outputs['Z'], neg_z.inputs[0])

    safe_z = nt.nodes.new('ShaderNodeMath')
    safe_z.operation = 'MAXIMUM'
    safe_z.inputs[1].default_value = 0.05
    nt.links.new(neg_z.outputs['Value'], safe_z.inputs[0])

    sensor_h = 32.0
    sensor_w = sensor_h * (SIZE[0] / SIZE[1])

    def axis_uv(source_sock, sensor_mm):
        div = nt.nodes.new('ShaderNodeMath')
        div.operation = 'DIVIDE'
        nt.links.new(source_sock, div.inputs[0])
        nt.links.new(safe_z.outputs['Value'], div.inputs[1])

        scale = nt.nodes.new('ShaderNodeMath')
        scale.operation = 'MULTIPLY'
        scale.inputs[1].default_value = lens_mm / sensor_mm
        nt.links.new(div.outputs['Value'], scale.inputs[0])

        shift = nt.nodes.new('ShaderNodeMath')
        shift.operation = 'ADD'
        shift.inputs[1].default_value = 0.5
        nt.links.new(scale.outputs['Value'], shift.inputs[0])
        return shift.outputs['Value']

    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(axis_uv(sep.outputs['X'], sensor_w), comb.inputs['X'])
    nt.links.new(axis_uv(sep.outputs['Y'], sensor_h), comb.inputs['Y'])

    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.extension = 'EXTEND'
    nt.links.new(comb.outputs['Vector'], tex.inputs['Vector'])

    emis = nt.nodes.new('ShaderNodeEmission')
    emis.inputs['Strength'].default_value = 1.0
    nt.links.new(tex.outputs['Color'], emis.inputs['Color'])

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(emis.outputs['Emission'], out.inputs['Surface'])
    return mat


def render_projected_room(frames, backplate_path, ref_frame=0):
    """Project ComfyUI backplate onto 3D Background Set meshes and render across frames for zero-flicker parallax."""
    stage = STATE['stage']
    scene = stage.scene
    out = STATE['out']
    proj_dir = out / 'room_projected'
    proj_dir.mkdir(parents=True, exist_ok=True)

    scene.frame_set(ref_frame + 1)
    stage.apply(ref_frame)
    projector = bpy.data.objects.new('BackplateProjector', None)
    scene.collection.objects.link(projector)
    projector.matrix_world = stage.camera.matrix_world.copy()
    ref_lens = stage.camera.data.lens

    proj_mat = _build_camera_projected_material(backplate_path, projector, ref_lens)
    saved_mats = {}
    for obj in STATE['set_objects']:
        if obj.type == 'MESH':
            saved_mats[obj] = list(obj.data.materials)
            obj.data.materials.clear()
            obj.data.materials.append(proj_mat)

    saved_hide = {obj: obj.hide_render for obj in STATE['truth_objects']}
    for obj in STATE['truth_objects']:
        obj.hide_render = True
    for obj in STATE['set_objects']:
        obj.hide_render = False

    lc_set = _find_layer_collection(bpy.context.view_layer.layer_collection, STATE['set_coll'].name)
    lc_set.holdout = False
    scene.use_nodes = False
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = 'RGB'
    # Standard transform preserves the exact ComfyUI backplate tones without double-AgX mapping.
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'

    try:
        for f in frames:
            scene.frame_set(f + 1)
            stage.apply(f)
            for obj in STATE['truth_objects']:
                obj.hide_render = True
            for obj in STATE['set_objects']:
                obj.hide_render = False
            scene.render.filepath = str(proj_dir / f'{f:04}.png')
            bpy.ops.render.render(write_still=True)
            _write_gpu_report(out)
    finally:
        for obj, mats in saved_mats.items():
            obj.data.materials.clear()
            for m in mats:
                obj.data.materials.append(m)
        for obj, was_hidden in saved_hide.items():
            obj.hide_render = was_hidden
        bpy.data.objects.remove(projector, do_unlink=True)
        bpy.data.materials.remove(proj_mat)

    print(f'Rendered camera-projected room frames: {frames[0]}..{frames[-1]} ({len(frames)})', flush=True)
