# The Motion Labs vNext

**Renderer reference for existing cuts.** vNext is the narration-timed renderer in [Pixel Cutaway](the-motion-lab-pixel-cutaway-workflow.md). Keep the approved cast, voice, timing and renderer. Use the [master workflow](the-motion-lab-production-workflow.md) for approvals and review. The mode timings below document earlier production. Use the [Raea workflow](the-motion-lab-raea-production-workflow.md) for new episodes. Run vNext revision previews under `renders/previews/motion-labs-vnext`.

## Pick the format and lock the story

**DO NOT ASSUME.** Follow the [project instructions](../AGENTS.md) and ask about unclear creative requirements before making a choice. For revisions, identify the approved shots and staging that carry forward.

For new ideas, verify the mechanism before using the [7.5/10 pitch rubric](the-motion-lab-idea-finding-prompt.md#return-three-pitches-and-recommend-one). For an open request, pitch three qualifying ideas and recommend one. Confirm the premise and format before producing an episode. An adaptation to long-form needs its own approval. Use primary sources for mechanism and historical claims. Before production or revision, review online video references and record their opening, progression, turning point, and payoff. Use observed details for timing and staging in an original script. Label observations based on a transcript or a description when the corresponding footage is unavailable.

After idea approval, present the exact narration and on-screen actions for [separate script approval](video-crew.md#select-and-lock-the-script). Get that approval before recording or animating the episode. Apply the same step when revising the script for an existing cut.

**Legacy manifest validation only.** The vNext renderer checks the four [v4 concept scores](the-motion-labs-implementation-blueprint-v4.md#5-trend-bridging--upload-priority-rubric) in `trend_bridge` (0–2.5 each, totaling at least 7/10). Preserve the original trend evidence, bridge mode, evergreen bucket and scores when revising these cuts. A technical regression fixture can score zero for current interest.

Preserve the approved mode on revisions. The original choices were as follows. Use Mode A when a credible choice puts something at stake and the reveal reverses what looked like an early win. Use Mode B when the mechanism creates a question on the first frame and a short visual demonstration can answer it. Give the opening question and visible payoff when explaining the choice. Apply the [mandatory production and release checks](the-motion-lab-production-workflow.md#mandatory-production-and-release-checks).

| Format | Story order | Narration-driven runtime |
| --- | --- | --- |
| Mode A · six-beat story | Open on the unexpected action, establish the stakes, give the intuitive design an early win, escalate to the failure, reveal the mechanism, then prove the reversal and loop. | ≤35.00 seconds |
| Mode B · direct cutaway | Start on the part doing something unexpected, establish the visible problem, reveal the cause and fix, then prove the outcome and loop. | ≤35.00 seconds |
| Long-form · landscape | Start on a cold open, develop the mechanism or chapters in sequence, and close on the demonstrated payoff. Plan the extra segments for 16:9. | Locked to the approved script and visual minimums |

- **Mode A script lock.** Name who has something to lose and show what the intuitive design's early win changes, such as which design gets picked for the next test. Plant one visible clue that the cutaway will explain. Use the same conditions for the failure and the fix so the payoff shows what the changed mechanism did.
- **Mode B storyboard.** Track one recognizable part or marker from the opening through the cutaway to the proof. When the opening already makes the problem visible, compare an earlier cutaway with the planned reveal. Keep the final proof the same so the comparison isolates reveal timing.

For a looping Short, read the final clause into the opening sentence aloud while planning the first and last shots. Match the last stage pose and motion to the start. Keep the spoken join and visual match in the story's loop note.

## Author a v3.1 story

Start from the [Mode A differential fixture](../video_workflows/motion_labs_vnext/stories/differential-mode-a.json) or the [Mode B Magnet Brake fixture](../video_workflows/motion_labs_vnext/stories/magnet-brake.json). Use `schema_version: "3.1"`, `channel: "@The_Motion_Labs"`, the exact `THE MOTION LABS` watermark, 30 fps, and a Title Case episode title. Choose `short_9x16` with `6_beat_genius_wrapper` or `fast_direct_cutaway`, or `long_16x9` with `long_form`.

Each beat names its scene, narration, minimum visual time, and optional contact cues, caption accents, transition, and camera punch-in. Renderable scenes are registered in [picture_vnext.py](../video_workflows/motion_labs_vnext/picture_vnext.py). Add a scene adapter for another mechanism using the same stage interface.

Let the narrator carry the story and show character choices through gestures, eyelines, and contact with props. Assign each character's mechanism or test in the script and carry that assignment through the opening, test, and payoff. When the approved script includes dialogue, define cast voices in `cast` and use `dialogue` turns with `speaker` and `text`. The voice lock records turn boundaries and mouth openings on the frame clock.

- **Picture.** Shorts fill the 360 × 640 scene grid with art and overlay the title and captions inside the Shorts safe area. Landscape uses a 640 × 360 grid with a caption panel. Scale the scene grid to 3× with nearest-neighbor scaling and composite the Canvas 2D character layers at export resolution. For smooth full-resolution titles, captions, and mechanism labels in Shorts, set `ui_rules.smooth_text`. The opening header clears at three seconds or earlier. Use one or two Whisper-timed words and set semantic accents with `caption_accents`.
- **Legacy audio.** Keep the approved take. The vNext Kokoro preset renders each beat at 1.12× with the Michael/Daniel blend by default. Use `voice_override` and `speed_override` for authored dialogue. Trim edge silence at −45 dBFS and set each beat's frame length to the greater of the minimum visual time and the trimmed narration plus pad. vNext uses 0.08 seconds between beats and 0.06 seconds at the end, following the attachment's timing formula and schema example. The voice must end within 0.12 seconds of the Short's end after frame rounding.
- **Foley.** Pick local `sfx-kit/sounds` WAVs. A cue's `progress` runs from 0 to 1 over the resolved beat. Align it to the corresponding visible contact using the same beat clock. X-ray entry mutes the score for the preceding 0.25 seconds. The final AAC is measured against −14 LUFS ±1 and ≤ −1 dBTP.
- **Transitions.** `xray_scan_06s` sweeps a registered cutaway in 18 frames. `split_wipe_5f` reveals the next scene behind a cyan divider. `impact_shake_6f` applies a six-frame stage shake. The screen-space title, watermark, and captions stay locked.

## Plan drawing and motion by shot

**Draw characters in Canvas 2D.** Export smooth, transparent character frames at delivery resolution. Composite them using the shot's camera, frame clock, and foreground occlusion. Use the existing scene tools for backgrounds, props, mechanisms, effects, and text. If the character style or an element's drawing method is unclear, ask before choosing.

In the shot plan, identify the action that carries the story beat, the part the viewer should follow, and the instant the result becomes visible. When studying a reference clip, use beginning, middle, and end frames to identify framing, changes in pose, and reveal timing. Write an original shot plan around the episode's own mechanism and stakes. [Kalem scene workflow](https://github.com/leodavincs/kalem/blob/main/.claude/skills/kalem/SKILL.md) · [Kalem reference breakdown](https://github.com/leodavincs/kalem/blob/main/.claude/skills/referans/SKILL.md)

| Shot | Drawing and motion method |
| --- | --- |
| Character handling a prop | Draw distinct poses for anticipation, contact, load, and recovery. Hold a pose when the reaction needs time to read. Use planted foot coordinates, prop-relative hand contacts, and fixed limb lengths. Redraw the hand when a grip opens or a finger presses. [Canvas 2D pose and contact method](https://github.com/alesha-pro/tools/blob/main/skills/hand-drawn-canvas-animation/references/redrawn-animation.md) · [Flood-gate engineer](../video_workflows/motion_labs_vnext/flood_gate.py) |
| Flow, a traced path, or a leader line | Reveal it by distance along the route. Keep moving markers behind the visible front. Use the shared `flow_path` helper when the geometry is a polyline. [Kalem Paper.js example](https://github.com/leodavincs/kalem/blob/main/ornek/ucan-makine/sahneler/01-paperjs/sayfa.html) · [Pixel renderer helper](../video_workflows/pixel_cutaway_beats.py) |
| Mechanism reveal or proof | Define fixed structure, moving parts, guides, and travel limits on one grid. Drive the exterior and cutaway from the same state. Show the input, the part responding, and the consequence in order. In a matched test, use the same starting conditions and advance both sides together. [Kalem Levha](https://github.com/leodavincs/kalem/blob/main/motorlar/levha/README.en.md) · [Flood-gate cutaway](../video_workflows/motion_labs_vnext/flood_gate.py) |

If a mechanism shot depends on a true 3D orbit or a complex vector stroke, test that element with the corresponding Kalem engine and match its framing, palette, and frame clock before compositing it. Place Foley cues on the frames where a grip closes, a part hits its stop, or water reaches an opening. Review normal-speed motion and consecutive frames around those contacts. A muted viewer should be able to identify the cause and the visible result.

## Direct the pixel art

- **Choose colors from the subject.** Start with the actual materials, finishes, and surroundings. Make the steel, rubber, plastic, upholstery, or painted surfaces recognizable before choosing the highlights. Use lighting and contrast to bring out each episode's palette. The differential uses a warm wood workshop and a green roadside test track. Magnet Brake uses copper, cool plastic, and a teal lab bench. [Original Pixel Cutaway picture guidance](the-motion-lab-pixel-cutaway-legacy.md#picture-and-sound)
- **Draw the world on the native grid.** Give the machine a place to sit, attach, or move. Draw the room, bench, road, props, shadows, and object at the same pixel scale. The scene adapter owns the backdrop, material colors, and outer matte. [Shared dithered backdrop helpers](../video_workflows/motion_labs_vnext/art.py)
- **Carry the setting into the cutaway.** Start on a moving or measurably changing subject. Register the housing and internals to the same camera and pose, establish the whole silhouette, then push in on the part that proves the mechanism. Keep material colors and lighting through the reveal. Use cyan, red, green, and amber accents for the motion, failure, fix, and selected part, with labels that read against the scene.
- **Review the art at phone size.** Inspect the opening, both sides of the X-ray scan, the proof, and the loop reset. Keep the focal part and comparison legible through camera moves. Composite captions and proof markers sharply over any atmospheric dithering.

[Differential workshop and road preview](../renders/previews/motion-labs-vnext/differential-pixel-art/preview.mp4) · [Magnet Brake lab preview](../renders/previews/motion-labs-vnext/magnet-brake-pixel-art/preview.mp4) · [Landscape art review](../renders/previews/motion-labs-vnext/pixel-art-direction/magnet-brake-landscape-test.jpg)

## Run and review locally

Run from the workspace root with Python, Pillow, NumPy, Kokoro ONNX, faster-whisper, FFmpeg, and FFprobe. Kokoro uses the existing cache under `%LOCALAPPDATA%\RenderAnything\kokoro`. The default Whisper model is cached `tiny.en`. Use `--voice-assets` or `--whisper-model` to select other local assets.

For the flood-gate story, the renderer captures the engineer's transparent frames in Chrome or Chromium before compositing. Set `CHROME` to the browser executable if automatic discovery fails.

```powershell
python -B .\video_workflows\render.py --preset pixel .\video_workflows\motion_labs_vnext\stories\differential-mode-a.json --run differential-review --whisper-model small.en
```

Each run writes a new folder with the MP4, contact sheet, narration, resolved beat and cue timing, `words.json`, captions, Whisper spelling corrections, and QA results. Choose a fresh `--run` name for a rerender. The render gate checks format, beat count, concept score, required alignment, caption length, title, narration gaps, and sampled stage motion. The contact sheet includes frame 0, frame 15, frame 95, all beat midpoints, SFX cues, transitions, and the final frame.

Compare two openings with the same payoff at phone size and muted. For each cut, answer two questions before approval.

1. What question does the first second pose?
2. What does the final payoff shot prove without narration?

Then play the last two seconds into the first two with sound at normal speed. Check the narration, action, and music across the seam. Review any Whisper corrections before approving the cut.

Technical verification checks the H.264 and AAC streams, frame count, resolution, A/V duration, loudness, and complete decode.

### Initial regression runs

| Test | Result | Review |
| --- | --- | --- |
| Mode A differential via Pixel Cutaway | 56.00 s · 1080 × 1920 · 1680 frames · −14.77 LUFS · −1.90 dBTP | [Preview](../renders/previews/motion-labs-vnext/differential-mode-a/preview.mp4) · [Contact sheet](../renders/previews/motion-labs-vnext/differential-mode-a/contact-sheet.jpg) · [QA](../renders/previews/motion-labs-vnext/differential-mode-a/qa.json) |
| Direct cutaway Short | 29.77 s · 1080 × 1920 · 893 frames · −14.12 LUFS · −1.32 dBTP | [Preview](../renders/previews/motion-labs-vnext/magnet-brake-short-9x16/preview.mp4) · [Contact sheet](../renders/previews/motion-labs-vnext/magnet-brake-short-9x16/contact-sheet.jpg) · [QA](../renders/previews/motion-labs-vnext/magnet-brake-short-9x16/qa.json) |
| Landscape layout test | 30.70 s · 1920 × 1080 · 921 frames · −14.21 LUFS · −1.32 dBTP | [Preview](../renders/previews/motion-labs-vnext/magnet-brake-landscape-test/preview.mp4) · [Contact sheet](../renders/previews/motion-labs-vnext/magnet-brake-landscape-test/contact-sheet.jpg) · [QA](../renders/previews/motion-labs-vnext/magnet-brake-landscape-test/qa.json) |

Run the regression checks with `python -B .\video_workflows\motion_labs_vnext\test_vnext.py -v`. The tests cover both Short formats, edge-to-edge artwork, landscape validation, registered art across the scan, narration timing, motion, the visual seam, captions, and transition endpoints.
