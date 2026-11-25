# Shorts video workflows

For new Motion Labs episodes, start with [Pixel Cutaway](../docs/the-motion-lab-pixel-cutaway-workflow.md). For Reverse Decision, use its [channel blueprint](../docs/reverse-decision-channel-blueprint.md). Use the [crew workflow](../docs/video-crew.md) for research, idea approval, and script lock. The proposed v3 schema and dual-format features in the blueprints require implementation before a renderer can use them.

The attached Gemini scout Python file is a reference for trend research only at this stage. It generates v3 JSON drafts that the current v2 renderer cannot consume, and its suggested next step jumps from a passing score to rendering before the required user choice. Keep the crew's research → three pitches → user approval sequence when adapting it.

## The Motion LAB

Use [Pixel Cutaway](../docs/the-motion-lab-pixel-cutaway-workflow.md) for current production and publishing, and the [Motion Labs blueprint](../docs/the-motion-labs-channel-blueprint.md) for research and concept gates. Use the [archived workflow](../docs/the-motion-lab-master.md) when editing older episodes.

| Episode type | Renderer | Editable references |
| --- | --- | --- |
| Test, cutaway, and replay | `shorts_v2/render_short.py` | [Ratchet](shorts_v2/stories/ratchet.json) · [Bottle Race](shorts_v2/stories/bottle-race.json) · [Magnet Brake](shorts_v2/stories/magnet-brake.json) |
| Pixel-art mechanical cutaway | `render.py --preset pixel` | [Wankel](stories/wankel.json) · [Hair clippers](stories/clipper.json) · [Car engine](stories/highway-engine.json) |

The two renderers above remain available for compatible stories. Use `--draft` or `--review` for previews. The [current render guide](../docs/the-motion-lab-pixel-cutaway-workflow.md#run-the-local-workflow) also includes the Pixel Cutaway toothbrush reference.

## Safe zones, sound and spoken cues

For Motion Labs, use the [Pixel Cutaway picture and sound steps](../docs/the-motion-lab-pixel-cutaway-workflow.md#picture-and-sound) and the [publishing log](</C:/clipping/The motion lab/YouTube Publishing.md>).

## Reverse Decision

Use the [blueprint](../docs/reverse-decision-channel-blueprint.md) for new narrated pixel-art decision stories. The [local brief](../docs/reverse-decision-crew-brief.md) connects that direction to the crew and describes how to repair older silent cuts. The [rewind reference renderer](reverse_decision_rewind.py) accepts `--review opening-a` and `--review opening-b` with separate `--output` paths for a muted comparison of the *One Trip* reference. It does not yet render the new historical format or narrated preset without episode-specific work.
