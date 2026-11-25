# RenderAnything

Production sources and archived deliveries for The Motion LAB. New episodes use the Blender 3D workflow with Canvas 2D characters. Earlier formats remain available for their original episodes and for matched tests.

| Workflow | Guide | Entry point and examples |
| --- | --- | --- |
| Original test and replay | [Original workflow](docs/the-motion-lab-master.md) | [`video_workflows/shorts_v2/render_short.py`](video_workflows/shorts_v2/render_short.py) · [Original story manifests](video_workflows/shorts_v2/stories) |
| Pixel Cutaway | [Pixel Cutaway workflow](docs/the-motion-lab-pixel-cutaway-workflow.md) · [Legacy production notes](docs/the-motion-lab-pixel-cutaway-legacy.md) | [`video_workflows/render.py --preset pixel`](video_workflows/render.py) · [Pixel story manifests](video_workflows/stories) |
| vNext | [vNext workflow](docs/the-motion-labs-vnext-workflow.md) | [Narration timing, Canvas, and v3.1 stories](video_workflows/motion_labs_vnext) |
| Blender 3D + Canvas 2D | [3D production workflow](docs/the-motion-lab-3d-production-workflow.md) · [Approved passenger design](docs/the-motion-lab-pilatus-passenger-design.md) | [Chairlift and washer renderers](video_workflows/motion_labs_3d) · [Pilatus example](video_workflows/pilatus_rtx.py) |

[Project instructions](AGENTS.md) document the approval order. The [master workflow](docs/the-motion-lab-production-workflow.md) covers shared approvals, review, and delivery.

## Set up the workspace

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
