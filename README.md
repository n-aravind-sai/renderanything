# RenderAnything

Production sources and archived deliveries for The Motion LAB. Start with the [standing direction](direction.md), [pitch rubric](docs/the-motion-lab-idea-finding-prompt.md#return-three-pitches-and-recommend-one) and [master workflow](docs/the-motion-lab-production-workflow.md). New episodes use ComfyUI, Three.js and Raea after script lock. Existing cuts keep their approved renderers.

**Moving to another Windows PC?** Follow the [setup and recovery guide](docs/motion-lab-windows-setup.md). Check the machine without rendering with `python -B video_workflows/motion_labs_3d/check_setup.py`. The active runner uses the [bundled pipeline](video_workflows/motion_labs_3d/pipeline) and [licensed shader sources](video_workflows/motion_labs_3d/third_party/glsl-studies). Install the heavy tools and models separately.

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

Use the [recovery command](docs/motion-lab-windows-setup.md#recover-either-saved-episode) to create a new working folder for the Chicago or helicopter episode. It reconstructs the saved assets and relative manifests from the checkpoint. The approved originals stay untouched. Never transfer approvals to a new work folder.

```powershell
python -B video_workflows/motion_labs_3d/recover_episode.py chicago renders/previews/recovered-chicago
python -B video_workflows/motion_labs_3d/recover_episode.py helicopter renders/previews/recovered-helicopter
```

For each copy, run `check_setup.py <new-job.json> --revision` before using the [production workflow](docs/the-motion-lab-raea-production-workflow.md#create-the-production-job). The locked take and prepared plates can travel without a working TTS or ComfyUI installation.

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

For new Motion LAB Shorts use the [current voice settings](docs/the-motion-lab-raea-production-workflow.md#create-the-production-job). The [original narration setup](docs/the-motion-lab-master.md#run-the-local-workflow) applies to older test-and-replay cuts. Existing narration and timing in the checked-in reference runs can be reused. The optional benchmark counts tokens using `o200k_base`. See the [Blender CLI source](https://github.com/tobrun/cli_blender) and [Hand-Drawn Canvas Animation source](https://github.com/alesha-pro/tools/tree/main/skills/hand-drawn-canvas-animation) for upstream setup details.

## Deliveries and reference runs

- [Motion LAB handoff](deliverables/motion-lab) contains the channel masters, English captions, thumbnails, and the publishing log copied from the local handoff folder.
- [Pilatus](renders/previews/pilatus-rtx) and [chairlift and washer](renders/previews/motion-lab-3d-chairlift-washer) contain editable Blender inputs, approved pictures, narration, timing, and review material.
- [Pixel Cutaway runs](renders/previews/pixel-cutaway) and [vNext runs](renders/previews/motion-labs-vnext) contain review exports and the editable metadata used by the older workflows.

Some older guides refer to `C:/clipping/The motion lab`, the production delivery folder on the original workstation. In a clone, find the corresponding delivered media in `deliverables/motion-lab`. The repository records editable inputs, selected review artifacts, and delivered masters. Full generated frame sequences, package and model caches, and the unrelated local model library are workstation data. Third-party production dependencies use their pinned upstream repositories and licenses.
