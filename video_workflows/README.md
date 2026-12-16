# Shorts video workflows

For new Motion LAB episodes, use the [ComfyUI, Three.js, and Raea pipeline](../docs/the-motion-lab-raea-production-workflow.md) after script lock. For new Reverse Decision Shorts, use [vNext](../docs/reverse-decision-vnext-workflow.md). Use the [crew workflow](../docs/video-crew.md) for research, idea approval, and script lock.

The attached Gemini scout Python file is a reference for trend research only at this stage. It generates v3 JSON drafts that the current v2 renderer cannot consume, and its suggested next step jumps from a passing score to rendering before the required user choice. Keep the crew's research → three pitches → user approval sequence when adapting it.

## The Motion LAB

Use the [implementation blueprint v4](../docs/the-motion-labs-implementation-blueprint-v4.md) for channel direction. Use [Pixel Cutaway](../docs/the-motion-lab-pixel-cutaway-workflow.md) or the [legacy guide](../docs/the-motion-lab-pixel-cutaway-legacy.md) when carrying forward the approved format of an older cut.

| Episode type | Renderer | Editable references |
| --- | --- | --- |
| New Motion LAB production | ComfyUI, Three.js, and Raea | [Job setup and staged render commands](../docs/the-motion-lab-raea-production-workflow.md) |
| Existing native Raea cel-shaded 3D | `raea render` | [Vending composition](../deliverables/vending-raea/compositions/vending.tsx) |
| 3D environment with Canvas 2D characters | `motion_labs_3d/render.py` | [Chairlift and washer](motion_labs_3d) · [Pilatus](pilatus_rtx.py) |
| v3.1 Pixel Cutaway Short or landscape | `render.py --preset pixel` | [Mode A differential](motion_labs_vnext/stories/differential-mode-a.json) · [Mode B Magnet Brake](motion_labs_vnext/stories/magnet-brake.json) |
| Test, cutaway, and replay | `shorts_v2/render_short.py` | [Ratchet](shorts_v2/stories/ratchet.json) · [Bottle Race](shorts_v2/stories/bottle-race.json) · [Magnet Brake](shorts_v2/stories/magnet-brake.json) |
| Pixel-art mechanical cutaway | `render.py --preset pixel` | [Wankel](stories/wankel.json) · [Hair clippers](stories/clipper.json) · [Car engine](stories/highway-engine.json) |

Use `--run` for v3.1 previews and `--draft` or `--review` for legacy previews. The [previous render guide](../docs/the-motion-lab-pixel-cutaway-legacy.md#run-the-local-workflow) includes the Pixel Cutaway toothbrush reference.

## Safe zones, sound and spoken cues

For Motion LAB, use the [channel media and audio direction](../direction.md#media-direction) and the [publishing log](</C:/clipping/The motion lab/YouTube Publishing.md>). For existing Pixel Cutaway cuts, use the [original picture and sound steps](../docs/the-motion-lab-pixel-cutaway-workflow.md#picture-and-sound).

## Reverse Decision

Use [vNext](../docs/reverse-decision-vnext-workflow.md) for new Shorts. Start with the 18-second grid, board episode-specific contacts, then score the movement on the same timeline as the picture. The [Blender proof command](../docs/reverse-decision-vnext-workflow.md#run-the-workflow-proof) shows the workflow end to end.

For existing cuts, use their approved timing and the [original local workflow](../docs/reverse-decision-crew-brief.md). The [rewind reference renderer](reverse_decision_rewind.py) accepts `--review opening-a` and `--review opening-b` with separate `--output` paths for a muted comparison of the *One Trip* reference.
