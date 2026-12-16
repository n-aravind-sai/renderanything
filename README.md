# RenderAnything

Production sources and archived deliveries for The Motion LAB. New episodes use the ComfyUI, Three.js, and Raea pipeline after script lock. Existing cuts use their approved renderers.

| Workflow | Guide | Entry point and examples |
| --- | --- | --- |
| ComfyUI + Three.js + Raea | [Production workflow](docs/the-motion-lab-raea-production-workflow.md) | Use the workflow's job setup and staged render commands. |
| Native Raea cel-shaded 3D | [Standing direction for existing cuts](direction.md#choose-the-production-path) | [Vending composition and review](deliverables/vending-raea) |
| Original test and replay | [Original workflow](docs/the-motion-lab-master.md) | [`video_workflows/shorts_v2/render_short.py`](video_workflows/shorts_v2/render_short.py) · [Original story manifests](video_workflows/shorts_v2/stories) |
| Pixel Cutaway | [Pixel Cutaway workflow](docs/the-motion-lab-pixel-cutaway-workflow.md) · [Legacy production notes](docs/the-motion-lab-pixel-cutaway-legacy.md) | [`video_workflows/render.py --preset pixel`](video_workflows/render.py) · [Pixel story manifests](video_workflows/stories) |
| vNext | [vNext workflow](docs/the-motion-labs-vnext-workflow.md) | [Narration timing, Canvas, and v3.1 stories](video_workflows/motion_labs_vnext) |
| Blender 3D + Canvas 2D | [3D production workflow](docs/the-motion-lab-3d-production-workflow.md) · [Approved passenger design](docs/the-motion-lab-pilatus-passenger-design.md) | [Chairlift and washer renderers](video_workflows/motion_labs_3d) · [Pilatus example](video_workflows/pilatus_rtx.py) |

[Project instructions](AGENTS.md) document the approval order. The [master workflow](docs/the-motion-lab-production-workflow.md) covers shared approvals, review, and delivery.

## Project memory and source checkpoints

Codex reads [project memory](docs/project-memory.md) on entry to this workspace through [AGENTS.md](AGENTS.md#project-memory). Use “remember this” to save a decision and specify whether it applies to one episode, one channel or the whole project. New entries are local edits until committed. Production briefs, revision history and approval checks remain separate.

For new jobs in `renders/previews/motion-lab-*/`, Git shows the job, episode code, timing, word alignment, captions, publishing entry and mechanical part sources. Check `git status --short --untracked-files=all -- <episode-folder>` before a checkpoint. Review the actual files referenced by the job and composition, including any unique inputs hidden by ignore rules. Select those files individually. Leave generated frames, preview clips, finished movies, model caches and live approval files out of source checkpoints.

The Chicago and helicopter checkpoints include locked takes and mix inputs, the image plates used by the scenes, and selected Raea metadata. Preserve these details when recovering an episode in a separate working folder.

- **Chicago** keeps its original take in `sound/original-take/`. The [audio script](renders/previews/motion-lab-chicago-ledge/lock_audio.py) uses the original timing and expects the episode folder three levels below the repository root.
- **Helicopter** uses a [723-frame camera timeline](renders/previews/motion-lab-helicopter-sprag-soft-rotor/raea_project/compositions/data/camera-timing.json) with 931 output frames. Keep a copy before rebuilding staging. Restore it to `raea_project/compositions/data/` and the seven GLBs from `mech_parts/` to `raea_project/assets/models/` after staging. The original job names earlier runs for the sky and two sound cues. When preparing a revision, point those references to this episode's `comfy_assets/alpine_sky_backdrop.png`, `sound/rotor_chop.wav` and `sound/turbine_winddown.wav` in the revision copy.

These checkpoints preserve editable inputs. The [current runner](video_workflows/motion_labs_3d/three_pipeline.py) also needs the sibling `image_gen testing` pipeline (or `MOTION_LAB_PIPELINE_ROOT`), local `glsl-studies` shader sources, models and installed tools. See the [production setup](docs/the-motion-lab-raea-production-workflow.md#create-the-production-job). Always validate approvals against the actual current files before rendering.

## Set up Blender for asset work and revisions

The current Blender path targets Windows with Python, FFmpeg and FFprobe, Chrome, and Blender 5.3. It was validated on an NVIDIA RTX 4050 Laptop GPU. Read the [GPU setup](docs/the-motion-lab-3d-production-workflow.md#blender-cli-and-gpu) before rendering on different hardware. Run commands from the repository root.

```powershell
git submodule update --init
$BlenderTools = 'renders/previews/pilatus-rtx/blender-tool-benchmark'
git -C "$BlenderTools/cli_blender" submodule update --init -- vendor/blender_mcp
python -m pip install -r video_workflows/requirements.txt kokoro-onnx websocket-client
python -m pip install --target "$BlenderTools/deps" docutils tiktoken pyyaml
python -m pip install --target "$BlenderTools/mcp-v1" 'mcp[cli]>=1.3,<2'
```

Set up the Kokoro voice assets using the [local narration instructions](docs/the-motion-lab-master.md#run-the-local-workflow) when generating a new take. Existing narration and timing in the checked-in reference runs can be reused. The optional benchmark counts tokens using `o200k_base`. See the [Blender CLI source](https://github.com/tobrun/cli_blender) and [Hand-Drawn Canvas Animation source](https://github.com/alesha-pro/tools/tree/main/skills/hand-drawn-canvas-animation) for upstream setup details.

## Deliveries and reference runs

- [Motion LAB handoff](deliverables/motion-lab) contains the channel masters, English captions, thumbnails, and the publishing log copied from the local handoff folder.
- [Pilatus](renders/previews/pilatus-rtx) and [chairlift and washer](renders/previews/motion-lab-3d-chairlift-washer) contain editable Blender inputs, approved pictures, narration, timing, and review material.
- [Pixel Cutaway runs](renders/previews/pixel-cutaway) and [vNext runs](renders/previews/motion-labs-vnext) contain review exports and the editable metadata used by the older workflows.

Some older guides refer to `C:/clipping/The motion lab`, the production delivery folder on the original workstation. In a clone, find the corresponding delivered media in `deliverables/motion-lab`. The repository records editable inputs, selected review artifacts, and delivered masters. Full generated frame sequences, package and model caches, and the unrelated local model library are workstation data. Third-party production dependencies use their pinned upstream repositories and licenses.
