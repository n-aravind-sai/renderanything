"""Isolated Blender 5.3 pilot pass applying GLSL-baked PBR textures to DryPipeStage."""

import json
from pathlib import Path
import time

import bpy

from mechanism_batch import FPS, ROOT, SIZE


def _clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    bpy.ops.outliner.orphans_purge(do_recursive=True)


def _apply_glsl_pbr(mat, tex_dir, prefix, *, scale, bump_strength=0.22, bump_distance=0.012,
                    tint=None, metallic=None, rough_scale=1.0, preserve_alpha=False):
    """Replace procedural noise on mat with triplanar (BOX) GLSL-baked Albedo + Roughness + Height Bump."""
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    alpha_val = bsdf.inputs['Alpha'].default_value if preserve_alpha else 1.0

    for node in list(nt.nodes):
        if node != bsdf:
            nt.nodes.remove(node)

    out_node = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out_node.inputs['Surface'])

    coord = nt.nodes.new('ShaderNodeTexCoord')
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(coord.outputs['Object'], mapping.inputs['Vector'])

    def load_box_tex(suffix, colorspace):
        img = bpy.data.images.load(str(Path(tex_dir) / f'{prefix}_{suffix}.png'), check_existing=True)
        img.colorspace_settings.name = colorspace
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        tex.projection = 'BOX'
        tex.projection_blend = 0.25
        nt.links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
        return tex

    tex_alb = load_box_tex('albedo', 'sRGB')
    tex_rgh = load_box_tex('roughness', 'Non-Color')
    tex_hgt = load_box_tex('height', 'Non-Color')

    if tint is not None:
        # Preserve GLSL tonal variation while recoloring to material spec (e.g. dark steel pipe)
        hsv = nt.nodes.new('ShaderNodeHueSaturation')
        hsv.inputs['Saturation'].default_value = 0.0
        nt.links.new(tex_alb.outputs['Color'], hsv.inputs['Color'])
        mix_col = nt.nodes.new('ShaderNodeMix')
        mix_col.data_type = 'RGBA'
        mix_col.blend_type = 'MULTIPLY'
        mix_col.inputs['Factor'].default_value = 1.0
        mix_col.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(hsv.outputs['Color'], mix_col.inputs[6])
        nt.links.new(mix_col.outputs[2], bsdf.inputs['Base Color'])
    else:
        nt.links.new(tex_alb.outputs['Color'], bsdf.inputs['Base Color'])

    if rough_scale != 1.0:
        mul_r = nt.nodes.new('ShaderNodeMath')
        mul_r.operation = 'MULTIPLY'
        mul_r.use_clamp = True
        mul_r.inputs[1].default_value = rough_scale
        nt.links.new(tex_rgh.outputs['Color'], mul_r.inputs[0])
        nt.links.new(mul_r.outputs['Value'], bsdf.inputs['Roughness'])
    else:
        nt.links.new(tex_rgh.outputs['Color'], bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = bump_strength
    bump.inputs['Distance'].default_value = bump_distance
    nt.links.new(tex_hgt.outputs['Color'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    if metallic is not None:
        bsdf.inputs['Metallic'].default_value = metallic
    if preserve_alpha:
        bsdf.inputs['Alpha'].default_value = alpha_val


def initialize(out_dir, tex_dir, samples=12):
    """Initialize isolated DryPipeStage with GLSL-baked PBR materials."""
    global STATE
    from dry_pipe_valve_scene import DryPipeStage

    work = ROOT / 'renders/previews/motion-lab-dry-pipe-valve/dry-pipe-valve'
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
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 15
    scene.render.use_file_extension = True
    scene.eevee.taa_render_samples = samples
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.0

    m = stage.m
    _apply_glsl_pbr(m['wall'], tex_dir, 'board_concrete', scale=0.69, bump_strength=0.45, bump_distance=0.015, metallic=0.02)
    _apply_glsl_pbr(m['concrete'], tex_dir, 'sealed_floor', scale=0.45, bump_strength=0.30, bump_distance=0.010, metallic=0.03)
    _apply_glsl_pbr(m['red_cast'], tex_dir, 'cast_iron', scale=2.8, bump_strength=0.38, bump_distance=0.008, metallic=0.22)
    _apply_glsl_pbr(m['shell_front'], tex_dir, 'cast_iron', scale=2.8, bump_strength=0.38, bump_distance=0.008, metallic=0.22, preserve_alpha=True)
    _apply_glsl_pbr(m['pipe_gray'], tex_dir, 'cast_iron', scale=2.4, bump_strength=0.32, bump_distance=0.008, tint=(0.24, 0.28, 0.32), metallic=0.65, rough_scale=0.85)
    _apply_glsl_pbr(m['brass'], tex_dir, 'brushed_brass', scale=4.5, bump_strength=0.14, bump_distance=0.004, metallic=0.88)
    _apply_glsl_pbr(m['bronze'], tex_dir, 'brushed_brass', scale=4.5, bump_strength=0.16, bump_distance=0.004, tint=(0.68, 0.44, 0.24), metallic=0.82, rough_scale=1.15)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stage.apply(0)
    STATE = {'stage': stage, 'out': out}
    print('Initialized GLSL-PBR DryPipeStage', flush=True)


def render_batch(frames):
    """Render a batch of frames to glsl-pilot/frames/ under Vulkan RTX 4050."""
    from pilatus_rtx import gpu_report

    stage = STATE['stage']
    scene = stage.scene
    frames_dir = STATE['out'] / 'frames'
    frames_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()

    for f in frames:
        scene.frame_set(f + 1)
        stage.apply(f)
        scene.render.filepath = str(frames_dir / f'{f:04}.png')
        bpy.ops.render.render(write_still=True)

    gpu_path = STATE['out'] / 'gpu.json'
    if not gpu_path.exists():
        gpu_path.write_text(json.dumps(gpu_report(), indent=2), encoding='utf-8')
    print(f'Rendered {frames[0]}..{frames[-1]} ({len(frames)} frames) in {time.perf_counter() - started:.1f}s', flush=True)
