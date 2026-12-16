"""Bake seamless glsl-studies PBR texture sets for the Three.js + Raea workflow."""

import argparse
import json
from pathlib import Path
import re

import moderngl
import numpy as np
from PIL import Image, ImageDraw

from glsl_pbr_baker import MATERIALS as PBR_MATERIALS
from glsl_pbr_baker import PERIODIC_COMMON, QUAD_VERT, _height_to_normal

ROOT = Path(__file__).resolve().parents[2]
GLSL_STUDIES = ROOT / 'glsl-studies'
AVAILABLE_PRESETS = (
    'gravel_arctic',
    'aircraft_panels',
    'brushed_alloy',
    'cast_iron',
    'board_concrete',
    'sealed_floor',
    'brushed_brass',
)
DEFAULT_RAEA_PRESETS = AVAILABLE_PRESETS

# Adapted from glsl-studies/urban/lib/06_exposed_aggregate_sidewalk_slab.glsl + 01_asphalt_aggregate_and_tar_crack.glsl
GRAVEL_ARCTIC_FRAG = PERIODIC_COMMON + """
vec4 pstone(vec2 uv, float freq, float jitter, float seedOff) {
    vec2 x = uv * freq + vec2(seedOff, seedOff * 1.7);
    vec2 n = floor(x);
    vec2 f = x - n;
    vec2 period = vec2(freq);
    float md1 = 8.0, md2 = 8.0;
    float cid = 0.0;
    vec2 bestVec = vec2(0.0);
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            vec2 g = vec2(float(i), float(j));
            vec2 cell = mod(n + g, period);
            vec2 o = 0.5 + jitter * (hash22(cell + seedOff) - 0.5);
            vec2 r = g + o - f;
            float d = dot(r, r);
            if (d < md1) {
                md2 = md1;
                md1 = d;
                cid = hash12(cell + seedOff * 3.1);
                bestVec = r;
            } else if (d < md2) {
                md2 = d;
            }
        }
    }
    float d1 = sqrt(md1);
    float edge = sqrt(md2) - d1;
    // Angular crushed-rock facet height
    float dome = smoothstep(0.62, 0.05, d1) * smoothstep(0.0, 0.14, edge);
    return vec4(dome, cid, edge, bestVec.x * 0.5 + 0.5);
}

void main() {
    vec2 uv = v_uv;
    vec4 s1 = pstone(uv, 18.0, 0.88, 1.3);
    vec4 s2 = pstone(uv, 36.0, 0.90, 5.7);
    float grit = pfbm(uv, 48.0, 4);
    float macro = pfbm(uv + 0.37, 6.0, 3);

    float stoneMask = max(s1.x * 0.95, s2.x * 0.78);
    float facet = s1.x > s2.x * 0.82 ? s1.w : s2.w;
    float id = s1.x > s2.x * 0.82 ? s1.y : s2.y;

    float h = clamp(0.18 + 0.62 * stoneMask + 0.14 * (grit - 0.5) + 0.08 * (facet - 0.5), 0.0, 1.0);

    // Sub-arctic crushed slate/granite gravel palette matching 737 strip
    vec3 bed = mix(vec3(0.24, 0.29, 0.36), vec3(0.35, 0.41, 0.49), macro);
    vec3 rockDark = vec3(0.28, 0.33, 0.40);
    vec3 rockMid = vec3(0.45, 0.50, 0.56);
    vec3 rockWarm = vec3(0.54, 0.51, 0.47);
    vec3 rockCol = mix(rockDark, rockMid, id);
    rockCol = mix(rockCol, rockWarm, smoothstep(0.70, 0.95, id) * 0.65);
    rockCol *= 0.84 + 0.28 * facet;

    // Fine frost dust settled in stone crevices
    float frost = smoothstep(0.32, 0.08, stoneMask) * smoothstep(0.42, 0.72, grit) * 0.32;
    vec3 albedo = mix(bed, rockCol, smoothstep(0.08, 0.42, stoneMask));
    albedo = mix(albedo, vec3(0.76, 0.84, 0.92), frost);

    float rough = clamp(0.88 - 0.18 * stoneMask + 0.10 * grit, 0.58, 0.98);
    float ao = clamp(0.48 + 0.52 * stoneMask, 0.20, 1.0);

    outAlbedo = vec4(clamp(albedo, 0.0, 1.0), 1.0);
    outData = vec4(h, rough, 0.02, ao);
}
"""

# Adapted from glsl-studies/metals/lib/01_radial_turned_brushed_aluminum.glsl
BRUSHED_ALLOY_FRAG = PERIODIC_COMMON + """
void main() {
    vec2 uv = v_uv;
    float streaks = pnoise(vec2(uv.x * 6.0, uv.y * 224.0), vec2(6.0, 224.0));
    float micro = pnoise(vec2(uv.x * 18.0, uv.y * 448.0), vec2(18.0, 448.0));
    float mottle = pfbm(uv + 0.19, 8.0, 3);

    float h = clamp(0.50 + 0.14 * (streaks - 0.5) + 0.07 * (micro - 0.5), 0.0, 1.0);
    vec3 albedo = vec3(0.82, 0.87, 0.92) * (0.90 + 0.16 * streaks) * (0.94 + 0.08 * mottle);
    float rough = clamp(0.24 + 0.14 * (1.0 - streaks) + 0.08 * mottle, 0.16, 0.48);

    outAlbedo = vec4(clamp(albedo, 0.0, 1.0), 1.0);
    outData = vec4(h, rough, 0.72, 1.0);
}
"""


def _build_panels_fragment_shader():
    """Compile glsl-studies/sculpt/lib/00_common.glsl + 08_panels.glsl directly for tileable aircraft skin."""
    common_src = (GLSL_STUDIES / 'sculpt/lib/00_common.glsl').read_text(encoding='utf-8')
    panels_src = (GLSL_STUDIES / 'sculpt/lib/08_panels.glsl').read_text(encoding='utf-8')
    # Wrap root cell modulo 2.0 so [0, 2*cellSize] tiles seamlessly
    panels_src = panels_src.replace(
        'id = panels_split(x - cell, hash12(cell + s.seed * 7.31), s, flo, fhi);',
        'vec2 wcell = mod(cell, 2.0);\n    id = panels_split(x - cell, hash12(wcell + s.seed * 7.31), s, flo, fhi);',
    )
    return (
        "#version 330 core\n"
        "in vec2 v_uv;\n"
        "layout(location = 0) out vec4 outAlbedo;\n"
        "layout(location = 1) out vec4 outData;\n\n"
        + common_src + "\n"
        + panels_src + "\n"
        """
void main() {
    PanelsSpec s = panelsSpec();
    s.cellSize = 1.6;
    s.maxDepth = 4;
    s.minSize = 0.24;
    s.gapWidth = 0.0045;
    s.gapDepth = 0.005;
    s.edgeWidth = 0.0018;
    s.fastenerPitch = 0.055;
    s.fastenerInset = 0.018;
    s.fastenerRadius = 0.0042;
    s.rivetChance = 0.65;
    s.typeWeight = float[6](4.0, 2.2, 0.6, 0.5, 0.2, 0.4);

    vec2 uv = v_uv * (s.cellSize * 2.0);
    Panels p = panels(uv, s);

    // Normalize height cleanly to [0..1]
    float hNorm = clamp((p.h + s.gapDepth) / (s.gapDepth + s.raiseHeight + 0.002), 0.0, 1.0);

    // Subtle per-panel aircraft skin variation around bright white (so material tint multiplies cleanly)
    float panelShade = 0.94 + 0.05 * (p.id - 0.5);
    float seamDark = mix(1.0, 0.38, p.gap);
    float wearBright = mix(1.0, 1.03, p.wear * 0.5);
    float fastTone = mix(1.0, p.rivet > 0.5 ? 0.88 : 0.74, p.fastener);
    float cavTone = mix(1.0, 0.85, p.cavity * 0.5);

    float lum = clamp(panelShade * seamDark * wearBright * fastTone * cavTone, 0.20, 1.0);
    vec3 albedo = vec3(lum);
    float rough = clamp(mix(0.40, 0.72, p.gap) - 0.10 * p.wear * (1.0 - p.gap) + 0.14 * p.cavity, 0.22, 0.85);

    outAlbedo = vec4(albedo, 1.0);
    outData = vec4(hNorm, rough, 0.25, seamDark);
}
"""
    )


def _compile_presets():
    """Return preset map `{name: (frag_builder_or_src, normal_strength)}`."""
    return {
        'gravel_arctic': (GRAVEL_ARCTIC_FRAG, 2.8),
        'aircraft_panels': (_build_panels_fragment_shader, 3.2),
        'brushed_alloy': (BRUSHED_ALLOY_FRAG, 1.8),
        'cast_iron': (PBR_MATERIALS['cast_iron'], 2.4),
        'board_concrete': (PBR_MATERIALS['board_concrete'], 2.4),
        'sealed_floor': (PBR_MATERIALS['sealed_floor'], 2.0),
        'brushed_brass': (PBR_MATERIALS['brushed_brass'], 1.8),
    }


def resolve_preset_names(names=None):
    """Normalize preset selection from None, 'all', comma string, or sequence."""
    if names is None:
        return list(DEFAULT_RAEA_PRESETS)
    if isinstance(names, str):
        items = [part.strip() for part in names.split(',') if part.strip()]
    else:
        items = [str(part).strip() for part in names if str(part).strip()]
    if not items:
        return list(DEFAULT_RAEA_PRESETS)
    if len(items) == 1 and items[0].lower() == 'all':
        return list(AVAILABLE_PRESETS)
    unknown = [item for item in items if item not in AVAILABLE_PRESETS]
    if unknown:
        raise ValueError(
            f"Unknown GLSL preset(s): {', '.join(unknown)}. Valid: {', '.join(AVAILABLE_PRESETS)}"
        )
    return list(dict.fromkeys(items))


def build_glsl_pbr_ts():
    """Return file-backed Three.js PBR loader module that avoids CanvasTexture.toDataURL."""
    return '''import * as THREE from "three";
import { staticFile } from "raea";

export interface GlslPbrSet {
  map: THREE.Texture;
  normalMap: THREE.Texture;
  roughnessMap: THREE.Texture;
}

export function loadStaticImage(url: string): Promise<HTMLImageElement | null> {
  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = () => resolve(null);
    img.src = url;
  });
}

export function imageToTiledTexture(
  img: HTMLImageElement,
  srcUrl: string,
  repeat: [number, number] = [1, 1],
  srgb = false,
): THREE.Texture {
  // Always set userData.src so raea/sdk/r3f/src/export/record.tsx uses the static asset URL
  // directly rather than serializing HTMLCanvasElement/Image via toDataURL() per frame.
  const tex = new THREE.Texture(img);
  tex.userData.src = srcUrl;
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeat[0], repeat[1]);
  tex.needsUpdate = true;
  return tex;
}

export async function loadGlslPbrSet(
  preset: string,
  repeat: [number, number] = [1, 1],
): Promise<GlslPbrSet | null> {
  const albUrl = staticFile(`glsl/${preset}_albedo.png`);
  const nrmUrl = staticFile(`glsl/${preset}_normal.png`);
  const rghUrl = staticFile(`glsl/${preset}_roughness.png`);
  const [alb, nrm, rgh] = await Promise.all([
    loadStaticImage(albUrl),
    loadStaticImage(nrmUrl),
    loadStaticImage(rghUrl),
  ]);
  if (!alb || !nrm || !rgh) return null;
  return {
    map: imageToTiledTexture(alb, albUrl, repeat, true),
    normalMap: imageToTiledTexture(nrm, nrmUrl, repeat, false),
    roughnessMap: imageToTiledTexture(rgh, rghUrl, repeat, false),
  };
}
'''


def _save_contact_sheet(out_dir: Path, selected_names: list[str]) -> None:
    cols = ('albedo', 'normal', 'roughness')
    tile = 256
    sheet = Image.new('RGB', (len(cols) * tile, len(selected_names) * tile + 48), (18, 22, 26))
    draw = ImageDraw.Draw(sheet)
    for c_idx, col in enumerate(cols):
        draw.text((c_idx * tile + 12, 14), col.upper(), fill=(143, 232, 255))
    for r_idx, name in enumerate(selected_names):
        for c_idx, col in enumerate(cols):
            with Image.open(out_dir / f'{name}_{col}.png') as im:
                sheet.paste(
                    im.convert('RGB').resize((tile, tile), Image.Resampling.LANCZOS),
                    (c_idx * tile, 48 + r_idx * tile),
                )
        draw.text((10, 56 + r_idx * tile), name, fill=(255, 210, 120))
    sheet.save(out_dir / 'raea-glsl-pbr-sheet.jpg', quality=92)


def bake_raea_pbr(out_dir, size=1024, names=None, write_sheet=True):
    """Bake selected seamless GLSL PBR map sets into out_dir and write manifest.json."""
    selected = resolve_preset_names(names)
    presets = _compile_presets()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    ctx = moderngl.create_standalone_context()
    quad = ctx.buffer(np.array([-1.0, -1.0, 1.0, -1.0, -1.0, 1.0, 1.0, 1.0], dtype='f4').tobytes())
    manifest_presets: dict[str, dict[str, str]] = {}
    try:
        for name in selected:
            src_or_fn, n_strength = presets[name]
            frag_src = src_or_fn() if callable(src_or_fn) else src_or_fn
            prog = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=frag_src)
            vao = ctx.simple_vertex_array(prog, quad, 'in_pos')
            tex_alb = ctx.texture((size, size), 4, dtype='f1')
            tex_dat = ctx.texture((size, size), 4, dtype='f1')
            fbo = ctx.framebuffer(color_attachments=[tex_alb, tex_dat])
            fbo.use()
            ctx.viewport = (0, 0, size, size)
            vao.render(moderngl.TRIANGLE_STRIP)

            alb = np.flipud(np.frombuffer(tex_alb.read(), dtype=np.uint8).reshape(size, size, 4)[:, :, :3])
            dat = np.flipud(np.frombuffer(tex_dat.read(), dtype=np.uint8).reshape(size, size, 4))
            h_u8 = dat[:, :, 0]
            r_u8 = dat[:, :, 1]
            # Three.js roughnessMap reads G channel; RGB grayscale works for both Three.js & Bevy.
            r_rgb = np.stack((r_u8, r_u8, r_u8), axis=-1)
            n_rgb = _height_to_normal(h_u8, strength=n_strength)

            alb_name = f'{name}_albedo.png'
            nrm_name = f'{name}_normal.png'
            rgh_name = f'{name}_roughness.png'
            Image.fromarray(alb, 'RGB').save(out_dir / alb_name)
            Image.fromarray(n_rgb, 'RGB').save(out_dir / nrm_name)
            Image.fromarray(r_rgb, 'RGB').save(out_dir / rgh_name)
            manifest_presets[name] = {
                'albedo': f'glsl/{alb_name}',
                'normal': f'glsl/{nrm_name}',
                'roughness': f'glsl/{rgh_name}',
            }

            fbo.release()
            tex_alb.release()
            tex_dat.release()
            vao.release()
            prog.release()
    finally:
        quad.release()
        ctx.release()

    if write_sheet:
        _save_contact_sheet(out_dir, selected)

    manifest = {
        'size': int(size),
        'presets': manifest_presets,
    }
    (out_dir / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return out_dir


def main(argv=None):
    parser = argparse.ArgumentParser(description='Bake seamless glsl-studies PBR texture sets for Raea/Three.js.')
    parser.add_argument('out_dir', nargs='?', help='Destination directory for <preset>_{albedo,normal,roughness}.png')
    parser.add_argument('--names', default=None, help="Comma-separated presets or 'all' (default: all 7 presets)")
    parser.add_argument('--size', type=int, default=1024, help='Square texture resolution in pixels (default: 1024)')
    parser.add_argument('--no-sheet', action='store_true', help='Skip contact sheet JPEG generation')
    parser.add_argument('--list', action='store_true', help='List available GLSL PBR presets and exit')
    args = parser.parse_args(argv)

    if args.list:
        for preset in AVAILABLE_PRESETS:
            print(preset)
        return 0
    if not args.out_dir:
        parser.error('out_dir is required unless --list is used')
    dest = bake_raea_pbr(args.out_dir, size=args.size, names=args.names, write_sheet=not args.no_sheet)
    print('Baked Raea GLSL PBR maps ->', dest)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
