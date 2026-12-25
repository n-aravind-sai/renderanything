# Motion Labs 3D Workflow Blender + ComfyUI

Experimental production workflow pairing **Blender 5.3 (Vulkan / RTX 4050)** for pixel-locked engineering proof with **ComfyUI** for set backplates, textures, and atmospheric polish. Use it for existing hybrid cuts or when selected for an episode. Use [ComfyUI, Three.js, and Raea](the-motion-lab-raea-production-workflow.md) for new Motion LAB video production after script lock.

Follow the Motion LAB story, script approval, timing, muted proof, and release checks in [the master workflow](the-motion-lab-production-workflow.md). For new Shorts, audition the [channel voice](../direction.md#narration-foley-and-music) before locking shots or rendering motion. Preserve the approved cast, voice, timing and renderer when revising a hybrid cut.

---

## Core Architecture: Split Truth Layers from Atmosphere Layers

Never send mechanical cutaways, gauges, witness marks, or proof motion through unconstrained diffusion. Diffusion alters gear teeth, shifts pressure needles, blurs contact clearances, and breaks frame-accurate Foley cues.

Instead, keep **Blender's camera and 30 fps frame clock** as the single source of truth and split outputs into two layers:

| Layer | Owner | Contents | Guarantee |
| --- | --- | --- | --- |
| **Truth Layer** | 100% Blender (`BLENDER_EEVEE` / `CYCLES`) | Hero mechanism, cutaway internals, pressure gauges, contact highlights, approved cast (including the `Field technician` rig on existing cuts), and `motion_lab_type.py` overlays | Pixel-locked to `timing.json` & `anchors.json`; rendered as lossless RGBA PNGs with clean Holdout occlusion |
| **Atmosphere & Context Layer** | ComfyUI (`127.0.0.1:8188`) | Set backplates (walls, concrete floors, snowy exteriors, industrial bays), matched PBR textures/HDRIs, and optional ambient FX | Guided by Blender's `Room Base` RGB + `Room Depth` (`0..1` linear inverted) passes so scale, horizon, and perspective stay locked to Blender |

---

## Workstation & GPU Safety Rules (RTX 4050, 6 GB VRAM)

ComfyUI and Blender **never** hold the GPU simultaneously:

1. **Isolated installation:** ComfyUI lives inside [comfyui/](../comfyui/) with its own Python 3.12 CUDA `.venv` and models folder, ignored by git and completely separate from system Python and existing Motion LAB scripts.
2. **Shared hardware lock (`gpu_guard.py`):** Both Blender (`cli_blender`) and ComfyUI API calls acquire `motion-lab-rtx4050.lock` via `gpu_guard.gpu_slot()`. Startup requires `< 2,048 MiB` VRAM used and `< 65 °C`; active monitoring terminates on `≥ 4,096 MiB` VRAM, `≥ 74 °C`, or lost NVIDIA telemetry.
3. **Explicit VRAM release:** After every ComfyUI prompt finishes, `comfy_bridge.py` calls `POST /free` (`{"unload_models": true, "free_memory": true}`) and verifies `nvidia-smi` drops below `2,048 MiB` before Blender starts.
4. **6 GB model budget:** Prefer FP16 SD 1.5 + `control_v11f1p_sd15_depth_fp16` + `4x-UltraSharp` (~2.8–3.3 GB VRAM peak) or quantized GGUF models that stay safely under the `4,096 MiB` watchdog ceiling.

---

## Pipeline Stages

### 1. Export Blender Truth, Mask, and Room Guide Passes

Run the Blender pass exporter on the approved scene (keeping `scene.blend`, `timing.json`, and `anchors.json` unchanged):

- **`truth/####.png` (1080×1920 RGBA PNG):** Hero collections (`valve`, `naive`, `fx`, `tech`, piping/gauges) rendered with `film_transparent = True` and the background `room` collection set to **Holdout**, preserving exact silhouettes and foreground occlusion.
- **`mask/####.png` (1080×1920 Grayscale PNG):** Binary/antialiased alpha matte extracted from `truth/####.png` for compositing and proof-integrity checks.
- **`room_base/####.png` (1080×1920 RGB PNG):** EEVEE render of the `room` proxy collection alone (lighting direction, window louvers, floor plane, bollard, snow bank).
- **`room_depth/####.png` (1080×1920 Grayscale PNG):** Normalized `0..1` inverted depth pass (`1.0` near camera, `0.0` far background) from Blender's compositor `Z` pass for ControlNet Depth conditioning.

### 2. Generate Depth-Guided Photoreal Backplate in ComfyUI

`comfy_bridge.py` starts or connects to the isolated ComfyUI server on `127.0.0.1:8188`, acquires `gpu_slot()`, uploads `room_base` and `room_depth`, runs the Depth-conditioned img2img + `4x-UltraSharp` upscale workflow, saves `comfy_backplate/0000.png` (1080×1920), and calls `POST /free`.

### 3. Camera-Lock Parallax & Composite (Zero Diffusion Flicker)

For subtle camera push-ins or pans within a continuous beat:

- **Camera-projected backplate (zero shimmer):** Project the ComfyUI photoreal backplate (`comfy_backplate/0000.png`) onto the 3D `room` proxy geometry from the reference frame camera (`UVProject` / sticky projection) and render the moving camera sequence `room_projected/####.png` in Blender—yielding real 3D parallax across walls, floor, and louvers with **zero frame-to-frame AI flicker**.
- **Alpha-over composite:** Composite `truth/####.png` over `room_projected/####.png` (with optional subtle contact-shadow pass) and apply `motion_lab_type.py` captions/callouts/watermarks on top.

### 4. Proof-Integrity & Muted Phone-Size Gate

Before approving any cut:

1. **Pixel-lock audit (`proof_integrity`):** Compare the composited frame inside the opaque `mask/####.png` region (`alpha == 255`) against `truth/####.png` using exact RGB MAE / PSNR / SSIM so the ComfyUI backplate never alters a single pixel of the mechanism, gauges, or technician.
2. **Phone-size muted review:** Inspect `pilot-before-after.jpg` and `pilot-muted.mp4` at phone size with sound off, checking adjacent frames for shimmer, contact shadows, and readable captions.
3. Record a passing [moving-preview verdict](../direction.md#moving-preview-verdict) against the exact muted and sound-on clips before full rendering or delivery.

---

## Pilot Runner (`dry-pipe-valve` Beat 0)

```powershell
python video_workflows/motion_labs_3d/blender_comfy_pilot.py export --episode dry-pipe-valve --frames 0-59
python video_workflows/motion_labs_3d/blender_comfy_pilot.py comfy --episode dry-pipe-valve
python video_workflows/motion_labs_3d/blender_comfy_pilot.py composite --episode dry-pipe-valve --frames 0-59
```
