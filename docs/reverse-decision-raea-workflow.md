# Reverse Decision ComfyUI, Three.js, Mesh2Motion, and Raea Workflow

Use this pipeline for Zack D. Films-style 3D branching Reverse Decision episodes built with **ComfyUI** backdrops/de-lit textures, **Three.js + glTF-Transform + Mesh2Motion** uniform GLB asset kits, and **`raea/3d`** (`<Model>`, `<ToonMaterial>`, `<StandardMaterial>`, `<Camera3d>`, `<ImagePlane>`, `<Audio>`). Keep the [vNext workflow](reverse-decision-vnext-workflow.md) and [Video CREW guide](video-crew.md) for existing Canvas 2D cuts.

## Architecture Overview

1. **ComfyUI (`comfy_assets.py` under GPU guard):** Generates stylized world backdrops and orthographic seamless textures, runs `probe_image.py`, and runs `delight_albedo.py` on surface textures before releasing VRAM (`/free`). When staged for Raea, dark backdrop levels are lifted gently (`>= 24`) to reduce 8-bit near-black banding.
2. **Uniform GLB Kit Prep (`video_workflows/reverse_decision_raea/glb_kit_prep.mjs` + `mesh2motion_retarget.ts`):**
   - Resolves characters from Mesh2Motion (`human`, `fox`, `bird`, `dragon`, `horse`, `kaiju`, `shark`, `snake`, `spider` in `C:\Users\aravi\projects\image_gen testing\repos\mesh2motion-app\static\assets\manifest.json`), Polyfork, or local `assets/models/` GLBs.
   - Bundles `BoneAutoMapper`, `AnimationRetargetService`, `HumanClipRetargeter`, `ExportAnimationCleanupService`, and `GlbSkinCleanupService` with `esbuild` on first run (`.cache/mesh2motion_retarget.mjs`), packs or retargets clips on a decompressed textureless copy, and copies animation channels back onto the pristine `glTF-Transform` document matching both raw and sanitized node names.
   - Normalizes scale (`height_m`), grounds vertical bounds (`pivot: "below"`, `min.y = 0`), optionally binds ComfyUI de-lit albedo textures (`bind_comfy_texture`), caps textures (`max_tex`), and emits `.prep.json` + `.glb.json` sidecar metadata.
   - **Rigging note:** Prefer native Mesh2Motion models (`mesh2motion:human/psx-*`, `jay`, `sophia`, `sintel`, `base`, etc.) for `mesh2motion` clips; use `native` clips for non-Mesh2Motion rigs with non-zero root/shoulder offsets unless verified in stills.
3. **Branching Story Compiler (`video_workflows/reverse_decision_raea/branch_story.py`):**
   - Compiles `story` (`shared_prefix`, `decision_fork`, `branches`) into linear beat timelines:
     - `full_rewind` (default): `shared_prefix -> decision_fork (options A/B/...) -> exact 45-frame rewind -> branches[default_branch]`
     - `branch_rebuild` (`--branch <id>`): `shared_prefix -> short decision_lock -> branches[<id>]`, reusing the already generated `comfy_assets/` and `prepped_assets/` into `branches/<id>/`.
   - Merges shared `sfx_events` + fork/lock cues + chosen branch SFX cues.
4. **Raea 3D Composition (`video_workflows/reverse_decision_raea/templates/Main.tsx`):**
   - Drives native `<Model>` clips via per-beat `<Sequence layout="none">` with unique `name={${asset.id}-${beat.id}}` (required for clean clip transitions in `raea 0.1.17-rc4`), supports reverse clip playback during the 45-frame rewind, animated camera moves + decaying shake, `xray` translucency, sculpted `highlight` emissive emphasis, `zack_stylized` vs `cel_inked` (`<ToonMaterial>`) looks, Shorts-safe top banners / luminance-aware callout badges (`>= 3:1` contrast), interactive decision cards, and word-highlighted Whisper captions.

## Production Stages

Run from the `renderanything` repository root using [pipeline.py](../video_workflows/reverse_decision_raea/pipeline.py). Set `work_dir` inside `renders/`.

```powershell
$job = 'renders/previews/reverse-decision-raea/pilot-reactor-decision/job.json'
$runner = 'video_workflows/reverse_decision_raea/pipeline.py'

# 1. Inspect compiled beat graph for default and alt branches
python -B $runner $job dry-run
python -B $runner $job dry-run --branch vent_loop

# 2. Generate ComfyUI backdrops & de-lit textures (shared across all branches)
python -B $runner $job comfy

# 3. Build uniform normalized GLB kit (shared across all branches)
python -B $runner $job assets

# 4. Build default full-rewind timeline, voiceover, Whisper words, -14 LUFS mix, and preview
python -B $runner $job build
python -B $runner $job preview

# 5. Approve preview picture review, then render 1080x1920 master
$work = 'renders/previews/reverse-decision-raea/pilot-reactor-decision'
python -B video_workflows/motion_labs_3d/picture_review.py $work --verdict pass `
  --muted motion-proof-muted.mp4 --timed motion-proof-with-sound.mp4 `
  --opening '...' --contact '...' --payoff '...' --sound '...'
python -B $runner $job master

# 6. Rebuild from a changed decision without re-running ComfyUI or GLB prep
python -B $runner $job build --branch vent_loop
python -B $runner $job preview --branch vent_loop
python -B video_workflows/motion_labs_3d/picture_review.py "$work/branches/vent_loop" --verdict pass `
  --muted motion-proof-muted.mp4 --timed motion-proof-with-sound.mp4 `
  --opening '...' --contact '...' --payoff '...' --sound '...'
python -B $runner $job master --branch vent_loop
```

## Pilot Episode Reference & Checks

The end-to-end pilot (`renders/previews/reverse-decision-raea/pilot-reactor-decision/job.json`) exercises two Mesh2Motion characters (`human/psx-26-doctor`, `human/psx-18-police`), local scifi/cyberpunk GLB props (`reactor_core`, `switch_pedestal`, `emergency_lever`, `control_desk`), a ComfyUI backdrop + de-lit floor texture, X-ray core cutaways, Kokoro `am_adam` voiceover, SFX Kit cues, and 3-word highlighted captions across both timelines:

- **Default `full_rewind` (`pull_bypass`):** `761 frames` (`30 fps`, `1080x1920`, `-14.56 LUFS`, `-1.97 dBTP`) -> `pilot_reactor_decision.mp4` + `-cover.png`
- **Rebuilt branch (`--branch vent_loop`):** `720 frames` (`30 fps`, `1080x1920`, `-14.56 LUFS`, `-1.95 dBTP`) -> `branches/vent_loop/pilot_reactor_decision__vent_loop.mp4` + `-cover.png`
- **`raea render` previews:** `0 errors, 0 warns, 0 notes` on both cuts.
- **Shorts UI framing (`Main.tsx`):** Vertical safe lanes keep banners/cards `top >= 232`, right edge `>= 148`, and captions `bottom >= 435` (`raea check` reported `ok safe areas`, `ok clipped`, and `ok contrast`, alongside OpenH264 dark-region `blotching` and `<1s` caption `reading` notes).

## Custom Procedural Three.js Characters

Generate rigged 66-bone procedural characters using Three.js and feed any of them into `job.json` via `glb_path`:

```powershell
# Official Reverse Decision stylized protagonist with costumes (--costume casual|suit|worker|doctor|pilot|superhero or --all)
node video_workflows/reverse_decision_raea/three_rd_builder.mjs --all

# Smooth-skinned stylized hero
node video_workflows/reverse_decision_raea/three_hero_builder.mjs --out assets/models/reverse_decision/hero.glb

# Blocky R15 Roblox cast (--variant noob|hero|guard|pilot or --all)
node video_workflows/reverse_decision_raea/three_roblox_builder.mjs --all

# Reference-replicated characters (--variant casual_guy|martial_fighter|cape_hero or --all)
node video_workflows/reverse_decision_raea/three_ref_replicator.mjs --all
```

Their 66-bone armatures (`hero_skeleton.json`) match Mesh2Motion's human rig directly (`mesh2motion_direct`, `198` channels/clip) and verified cleanly across multi-angle and costume sheets in `raea render` (`0 errors, 0 warns, 0 notes`).
