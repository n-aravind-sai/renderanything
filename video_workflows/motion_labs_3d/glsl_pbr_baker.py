"""Bake seamless tileable PBR maps and render standalone GLSL studies using moderngl."""

from pathlib import Path
import re

import moderngl
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
GLSL_STUDIES = ROOT / 'glsl-studies'

QUAD_VERT = """#version 330 core
in vec2 in_pos;
out vec2 v_uv;
void main() {
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

PERIODIC_COMMON = """#version 330 core
in vec2 v_uv;
uniform float uScale;
layout(location = 0) out vec4 outAlbedo;
layout(location = 1) out vec4 outData; // R=height, G=roughness, B=metal_mask, A=ao

float hash11(float p) {
    p = fract(p * 0.1031);
    p *= p + 33.33;
    p *= p + p;
    return fract(p);
}

float hash12(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

vec2 hash22(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.xx + q.yz) * q.zy);
}

float pnoise(vec2 p, vec2 period) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    vec2 i00 = mod(i, period);
    vec2 i10 = mod(i + vec2(1.0, 0.0), period);
    vec2 i01 = mod(i + vec2(0.0, 1.0), period);
    vec2 i11 = mod(i + vec2(1.0, 1.0), period);
    return mix(
        mix(hash12(i00), hash12(i10), u.x),
        mix(hash12(i01), hash12(i11), u.x),
        u.y
    );
}

float pfbm(vec2 uv, float baseFreq, int octaves) {
    float v = 0.0;
    float a = 0.5;
    float freq = baseFreq;
    for (int i = 0; i < octaves; i++) {
        v += a * pnoise(uv * freq, vec2(freq));
        freq *= 2.0;
        a *= 0.5;
    }
    return v;
}

vec3 pvoronoi(vec2 uv, float freq, float jitter) {
    vec2 x = uv * freq;
    vec2 n = floor(x);
    vec2 f = x - n;
    vec2 period = vec2(freq);
    float md1 = 8.0, md2 = 8.0;
    float cid = 0.0;
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            vec2 g = vec2(float(i), float(j));
            vec2 cell = mod(n + g, period);
            vec2 o = 0.5 + jitter * (hash22(cell) - 0.5);
            vec2 r = g + o - f;
            float d = dot(r, r);
            if (d < md1) {
                md2 = md1;
                md1 = d;
                cid = hash12(cell);
            } else if (d < md2) {
                md2 = d;
            }
        }
    }
    return vec3(sqrt(md1), sqrt(md2), cid);
}
"""

# Adapted from glsl-studies/metals/lib/05_sand_cast_iron_stipple_and_parting_line.glsl
# + glsl-studies/wear/lib/12_rust_spread.glsl
CAST_IRON_FRAG = PERIODIC_COMMON + """
void main() {
    vec2 uv = v_uv;
    float macroWave = pfbm(uv, 8.0, 4) - 0.5;
    vec3 sand = pvoronoi(uv, 48.0, 0.92);
    vec3 microSand = pvoronoi(uv, 96.0, 0.90);
    float fineGrain = pfbm(uv + vec2(0.17, 0.43), 64.0, 3) - 0.5;

    // Green-sand quartz pit impressions (from 05_sand_cast_iron_stipple_and_parting_line.glsl)
    float pit = smoothstep(0.12, 0.56, sand.x);
    float microPit = smoothstep(0.14, 0.58, microSand.x);
    float h = clamp(0.54 + 0.14 * macroWave + 0.24 * (pit - 0.5) + 0.12 * (microPit - 0.5) + 0.06 * fineGrain, 0.0, 1.0);

    // Subtle enamel wear + foundry crevice darkening (from 12_rust_spread.glsl)
    float wear = smoothstep(0.56, 0.88, h) * (0.35 + 0.65 * pfbm(uv + 0.31, 12.0, 3));
    float pitOcc = smoothstep(0.18, 0.52, pit);

    vec3 baseEnamel = vec3(0.46, 0.045, 0.032);
    vec3 shadowEnamel = vec3(0.24, 0.022, 0.016);
    vec3 wornEdge = vec3(0.58, 0.11, 0.075);
    vec3 albedo = mix(shadowEnamel, baseEnamel, 0.35 + 0.65 * pitOcc);
    albedo = mix(albedo, wornEdge, 0.32 * wear);

    float rough = clamp(0.42 - 0.14 * wear + 0.18 * (1.0 - pitOcc) + 0.08 * macroWave, 0.18, 0.72);
    float ao = clamp(0.68 + 0.32 * pitOcc, 0.0, 1.0);

    outAlbedo = vec4(albedo, 1.0);
    outData = vec4(h, rough, 0.22, ao);
}
"""

# Adapted from glsl-studies/urban/lib/02_board_formed_architectural_concrete.glsl
BOARD_CONCRETE_FRAG = PERIODIC_COMMON + """
void main() {
    vec2 uv = v_uv;
    float planks = 8.0;
    float py = uv.y * planks;
    float pid = floor(py);
    float fy = fract(py) - 0.5;
    float seamDist = abs(abs(fy) - 0.5) / planks;

    // Staggered vertical timber butt-joint per plank
    float buttX = hash11(pid * 19.3 + 4.7);
    float hasButt = step(0.35, hash11(pid * 7.1 + 2.3));
    float dx = abs(fract(uv.x - buttX + 0.5) - 0.5);
    float buttDist = mix(10.0, dx, hasButt);
    float subId = pid + 0.5 * step(buttX, uv.x) * hasButt;

    float stepOffset = (hash11(subId * 23.17 + 1.9) - 0.5) * 0.10
        * smoothstep(0.0, 0.006, seamDist) * smoothstep(0.0, 0.008, buttDist);

    // Grout fin along formwork joints
    float finBreak = smoothstep(0.22, 0.68, pnoise(vec2(uv.x * 16.0 + pid * 3.7, pid * 11.3), vec2(16.0, 64.0)));
    float horizFin = exp(-pow(seamDist / 0.0042, 2.0)) * (0.45 + 0.55 * finBreak);
    float vertFin = exp(-pow(buttDist / 0.0040, 2.0)) * 0.55 * finBreak;
    float groutFin = max(horizFin, vertFin);

    // Timber woodgrain imprint transferred to concrete
    float seed = hash11(subId * 41.7 + 9.2);
    float warp = pfbm(vec2(uv.x, py * 0.25 + seed), 4.0, 3) * 3.6;
    float rings = sin((fy * 18.0 + seed * 12.0 + warp) + sin(uv.x * 6.2831853 * 2.0 + seed * 6.28) * 1.1);
    float latewood = smoothstep(-0.2, 0.85, rings) - 0.45;
    float fineFiber = pnoise(vec2(uv.x * 16.0 + seed * 10.0, uv.y * 128.0), vec2(16.0, 128.0)) - 0.5;
    float grain = (latewood * 0.55 + fineFiber * 0.35) * (1.0 - 0.65 * groutFin);

    // Air-void bugholes (evalBugholes from 02_board_formed_architectural_concrete.glsl)
    float seamBoost = exp(-seamDist * 48.0) * 0.12;
    vec3 v1 = pvoronoi(uv + vec2(0.11, 0.23), 24.0, 0.90);
    float hole1 = smoothstep(0.24, 0.05, v1.x) * step(0.84 - seamBoost, v1.z);
    vec3 v2 = pvoronoi(uv + vec2(0.37, 0.17), 56.0, 0.90);
    float hole2 = smoothstep(0.22, 0.04, v2.x) * step(0.87 - seamBoost * 0.6, v2.z) * 0.65;
    float bughole = max(hole1, hole2);

    // Form-tie cones (2x3 grid)
    vec2 coneGrid = vec2(3.0, 2.0);
    vec2 cf = fract(uv * coneGrid) - 0.5;
    vec2 cp = cf / coneGrid;
    float coneDist = length(cp);
    float conePit = smoothstep(0.032, 0.010, coneDist);
    float conePlug = smoothstep(0.013, 0.008, coneDist);

    float h = 0.56 + stepOffset + 0.07 * groutFin + 0.055 * grain - 0.26 * bughole - 0.28 * conePit + 0.12 * conePlug;
    h = clamp(h, 0.0, 1.0);

    float mottle = pfbm(uv, 6.0, 4);
    float plankTint = (hash11(subId * 13.7 + 2.1) - 0.5) * 0.055;
    vec3 concrete = mix(vec3(0.29, 0.31, 0.33), vec3(0.41, 0.43, 0.45), mottle) + plankTint;
    concrete += vec3(0.045) * groutFin - vec3(0.032) * latewood;
    concrete *= 1.0 - 0.42 * bughole - 0.35 * (conePit - conePlug * 0.6);

    float rough = clamp(0.76 + 0.10 * mottle + 0.12 * bughole - 0.06 * groutFin, 0.55, 0.95);
    float ao = clamp(1.0 - 0.55 * bughole - 0.40 * conePit, 0.15, 1.0);

    outAlbedo = vec4(clamp(concrete, 0.0, 1.0), 1.0);
    outData = vec4(h, rough, 0.02, ao);
}
"""

# Adapted from glsl-studies/urban/lib/02_board_formed_architectural_concrete.glsl + wear/lib/16_water_staining.glsl
SEALED_FLOOR_FRAG = PERIODIC_COMMON + """
void main() {
    vec2 uv = v_uv;
    float mottle = pfbm(uv, 6.0, 4);
    float fine = pfbm(uv + vec2(0.41, 0.19), 32.0, 3);
    vec3 aggr = pvoronoi(uv, 40.0, 0.92);

    // Subtle expansion joint grid (2x2 slabs)
    vec2 slab = abs(fract(uv * 2.0) - 0.5);
    float joint = exp(-pow(min(0.5 - slab.x, 0.5 - slab.y) / 0.008, 2.0));

    // Damp winter snowmelt stain patches + mineral rim (from 16_water_staining.glsl)
    float stainField = pfbm(uv + vec2(0.13, 0.67), 3.0, 4) + 0.12 * (fine - 0.5);
    float damp = smoothstep(0.46, 0.64, stainField);
    float saltRim = exp(-pow((stainField - 0.49) / 0.025, 2.0)) * smoothstep(0.35, 0.72, fine);

    float h = clamp(0.55 + 0.08 * (fine - 0.5) + 0.05 * (aggr.x - 0.35) - 0.25 * joint, 0.0, 1.0);
    vec3 dryCol = mix(vec3(0.24, 0.26, 0.28), vec3(0.35, 0.38, 0.40), mottle);
    vec3 dampCol = dryCol * vec3(0.62, 0.66, 0.72);
    vec3 albedo = mix(dryCol, dampCol, 0.68 * damp);
    albedo = mix(albedo, vec3(0.52, 0.53, 0.51), 0.25 * saltRim);
    albedo *= 1.0 - 0.45 * joint;

    // Damp concrete is glossier; dry salt rim is rougher
    float rough = clamp(mix(0.66, 0.24, damp) + 0.18 * saltRim + 0.10 * (fine - 0.5), 0.16, 0.90);
    float ao = clamp(1.0 - 0.45 * joint, 0.25, 1.0);

    outAlbedo = vec4(clamp(albedo, 0.0, 1.0), 1.0);
    outData = vec4(h, rough, 0.04, ao);
}
"""

# Adapted from glsl-studies/metals/lib/01_radial_turned_brushed_aluminum.glsl + wear/lib/05_copper_verdigris_runoff.glsl
BRUSHED_BRASS_FRAG = PERIODIC_COMMON + """
void main() {
    vec2 uv = v_uv;
    // Directional lathe turning / brushed streaks along U
    float streaks = pnoise(vec2(uv.x * 8.0, uv.y * 192.0), vec2(8.0, 192.0));
    float micro = pnoise(vec2(uv.x * 24.0, uv.y * 384.0), vec2(24.0, 384.0));
    float tarnish = pfbm(uv + vec2(0.22, 0.61), 6.0, 4);

    float h = clamp(0.50 + 0.16 * (streaks - 0.5) + 0.08 * (micro - 0.5) - 0.05 * tarnish, 0.0, 1.0);
    vec3 cleanBrass = vec3(0.76, 0.54, 0.17);
    vec3 agedBrass = vec3(0.49, 0.33, 0.11);
    vec3 albedo = mix(cleanBrass, agedBrass, smoothstep(0.45, 0.78, tarnish) * 0.55);
    albedo *= 0.92 + 0.16 * streaks;

    float rough = clamp(0.20 + 0.14 * (1.0 - streaks) + 0.18 * smoothstep(0.45, 0.78, tarnish), 0.14, 0.52);
    float ao = clamp(0.84 + 0.16 * streaks, 0.0, 1.0);

    outAlbedo = vec4(albedo, 1.0);
    outData = vec4(h, rough, 0.88, ao);
}
"""

MATERIALS = {
    'cast_iron': CAST_IRON_FRAG,
    'board_concrete': BOARD_CONCRETE_FRAG,
    'sealed_floor': SEALED_FLOOR_FRAG,
    'brushed_brass': BRUSHED_BRASS_FRAG,
}


def _height_to_normal(height_u8, strength=2.4):
    """Compute a seamless tangent-space normal map from a tileable height map."""
    h = height_u8.astype(np.float32) / 255.0
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy
    nz = np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack(((nx / norm) * 0.5 + 0.5, (ny / norm) * 0.5 + 0.5, (nz / norm) * 0.5 + 0.5), axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def bake_pbr_sets(out_dir, size=1024):
    """Bake all tileable PBR texture sets into out_dir/<name>_{albedo,height,normal,roughness}.png."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ctx = moderngl.create_standalone_context()
    quad = ctx.buffer(np.array([-1.0, -1.0, 1.0, -1.0, -1.0, 1.0, 1.0, 1.0], dtype='f4').tobytes())
    try:
        for name, frag_src in MATERIALS.items():
            prog = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=frag_src)
            vao = ctx.simple_vertex_array(prog, quad, 'in_pos')
            tex_albedo = ctx.texture((size, size), 4, dtype='f1')
            tex_data = ctx.texture((size, size), 4, dtype='f1')
            fbo = ctx.framebuffer(color_attachments=[tex_albedo, tex_data])
            fbo.use()
            ctx.viewport = (0, 0, size, size)
            vao.render(moderngl.TRIANGLE_STRIP)

            albedo_arr = np.frombuffer(tex_albedo.read(), dtype=np.uint8).reshape(size, size, 4)
            data_arr = np.frombuffer(tex_data.read(), dtype=np.uint8).reshape(size, size, 4)

            albedo_rgb = np.flipud(albedo_arr[:, :, :3])
            height_u8 = np.flipud(data_arr[:, :, 0])
            rough_u8 = np.flipud(data_arr[:, :, 1])
            normal_rgb = _height_to_normal(height_u8)

            Image.fromarray(albedo_rgb, 'RGB').save(out_dir / f'{name}_albedo.png')
            Image.fromarray(height_u8, 'L').save(out_dir / f'{name}_height.png')
            Image.fromarray(normal_rgb, 'RGB').save(out_dir / f'{name}_normal.png')
            Image.fromarray(rough_u8, 'L').save(out_dir / f'{name}_roughness.png')

            fbo.release()
            tex_albedo.release()
            tex_data.release()
            vao.release()
            prog.release()
    finally:
        quad.release()
        ctx.release()

    _save_texture_sheet(out_dir)
    return out_dir


def _save_texture_sheet(out_dir):
    cols = ('albedo', 'normal', 'roughness', 'height')
    rows = list(MATERIALS)
    tile = 256
    sheet = Image.new('RGB', (len(cols) * tile, len(rows) * tile + 48), (18, 22, 26))
    draw = ImageDraw.Draw(sheet)
    for c_idx, col in enumerate(cols):
        draw.text((c_idx * tile + 12, 14), col.upper(), fill=(143, 232, 255))
    for r_idx, name in enumerate(rows):
        for c_idx, col in enumerate(cols):
            with Image.open(out_dir / f'{name}_{col}.png') as im:
                patch = im.convert('RGB').resize((tile, tile), Image.Resampling.LANCZOS)
            sheet.paste(patch, (c_idx * tile, 48 + r_idx * tile))
        draw.text((10, 56 + r_idx * tile), name, fill=(255, 210, 120))
    sheet.save(out_dir / 'pbr-textures-sheet.jpg', quality=92)


def render_standalone_study(shader_relpath, out_frames_dir, *, width=1280, height=720, frames=60, fps=30):
    """Render an animated standalone GLSL ES 3.00 study from glsl-studies via moderngl."""
    src_path = GLSL_STUDIES / shader_relpath
    src = src_path.read_text(encoding='utf-8')
    src = re.sub(r'^#version\s+300\s+es', '#version 330 core', src, count=1, flags=re.MULTILINE)
    src = re.sub(r'^\s*precision\s+(lowp|mediump|highp)\s+\w+;\s*$', '', src, flags=re.MULTILINE)

    out_frames_dir = Path(out_frames_dir)
    out_frames_dir.mkdir(parents=True, exist_ok=True)
    ctx = moderngl.create_standalone_context()
    quad = ctx.buffer(np.array([-1.0, -1.0, 1.0, -1.0, -1.0, 1.0, 1.0, 1.0], dtype='f4').tobytes())
    try:
        prog = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=src)
        vao = ctx.simple_vertex_array(prog, quad, 'in_pos')
        tex = ctx.texture((width, height), 4, dtype='f1')
        fbo = ctx.framebuffer(color_attachments=[tex])
        fbo.use()
        ctx.viewport = (0, 0, width, height)

        for idx in range(frames):
            t = idx / fps
            if 'uResolution' in prog:
                prog['uResolution'].value = (float(width), float(height))
            if 'uTime' in prog:
                prog['uTime'].value = float(t)
            if 'uOpen' in prog:
                prog['uOpen'].value = 0.25 if idx >= frames // 2 else 0.0
            if 'uLightMode' in prog:
                prog['uLightMode'].value = 0
            if 'uCamMode' in prog:
                prog['uCamMode'].value = 0
            vao.render(moderngl.TRIANGLE_STRIP)
            arr = np.frombuffer(tex.read(), dtype=np.uint8).reshape(height, width, 4)
            Image.fromarray(np.flipud(arr[:, :, :3]), 'RGB').save(out_frames_dir / f'{idx:04}.png')

        fbo.release()
        tex.release()
        vao.release()
        prog.release()
    finally:
        quad.release()
        ctx.release()
    return out_frames_dir
