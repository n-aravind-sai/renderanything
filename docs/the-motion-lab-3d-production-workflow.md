# The Motion LAB 3D production workflow

Use this workflow by default for new Motion LAB episodes. Blender renders the set, machines, props, lighting, effects, and foreground masks. Canvas 2D draws the characters at delivery resolution. Run Blender through `cli_blender` and time the picture, captions, and sound to one approved narration take. The channel promise is to show what moves, why it moves, and what the mechanism changes.

This is a standalone production path under the [Motion LAB master workflow](the-motion-lab-production-workflow.md). It carries over the material-led visual direction from [Pixel Cutaway](the-motion-lab-pixel-cutaway-workflow.md), the narration and review methods from [vNext](the-motion-labs-vnext-workflow.md), and the matched tests and continuous camera moves from the [original workflow](the-motion-lab-master.md). Use the [downloaded repo techniques](../renders/previews/pilatus-rtx/passenger-2d-drafts/downloaded-repo-techniques.md) when they solve a specific shot or review problem.

## 1. Choose the story and approve the exact action

Review online video references before production or revision. Record the opening, progress, turning point, and visible payoff. Verify the mechanism and factual claims with primary sources or a recorded test. Use the reference to judge timing and clarity, then stage the channel’s own scene. For a new batch, pitch three original ideas and score drawability, failure-to-fix, current interest, and evergreen reuse. Require at least 7/10 per the [channel blueprint](the-motion-labs-implementation-blueprint-v4.md).

| Format | Choose it when | Story structure |
| --- | --- | --- |
| Mode A, 50–62 seconds | A character makes a choice with a consequence and the engineering reverses an apparent early win. | Unexpected action → stakes → early win for the intuitive choice → failure or crisis → mechanism reveal → proven reversal and loop. |
| Mode B, 28–40 seconds | One unexpected motion or failure can open the video and a direct demonstration can explain it. | Visible question → cause → cutaway or changed condition → physical proof and loop. |
| 16:9 long-form | The explanation needs several mechanisms, views, or chapters. | Approve the format and chapter structure separately, then set duration from narration and demonstration. |

Get approval of the idea and format first. Then get separate approval of the exact narration and on-screen actions. For revisions, carry forward approved choices and get approval of revised narration or actions before production. Ask about unclear story, opening, character design, setting, continuity, or format. Continue reference research while waiting. [Video CREW approvals](video-crew.md#select-and-lock-the-script)

## 2. Lock narration and the shot plan

Record or synthesize the approved narration at a natural pace. Trim edge silence, keep the approved delivery, align the words, and correct technical terms before timing picture. Resolve shots from the take and the time needed to show the proof. If the take falls outside the approved format, confirm the shorter cut or get approval for revised narration. Keep final-to-first timing in the edit plan for looping Shorts.

Use a 30 fps frame clock for Shorts. Store shot ranges as zero-based `[start, end)` and mark physical events on the same frame clock. The Blender and Canvas adapters must agree on the frame mapping before exporting the first shot.

| Shot card field | Record before animation |
| --- | --- |
| Narration and frames | Exact narration phrase or deliberate silent hold, start frame, end frame, and the word cue for any timed reveal. |
| Viewer’s question | The part or landmark to follow, what changes, and the frame that proves the result. |
| Camera and mechanism | Camera start and end, shared landmark, mechanism state, and fixed conditions for replay. |
| Character | Where the character looks, which body part moves first, planted feet, seat or prop contact, hold, and release. |
| Sound and review | Visible contact frame, Foley cue, caption lane, and frame numbers to inspect. |

Compare two inexpensive openings of the same payoff at phone size with sound off. A viewer should be able to identify the subject and see what is unusual. Approve the framing and proof before building the entire environment.

## 3. Build the 3D world in Blender

- **Block the machine at believable scale.** Place the housing and moving parts in the real setting with dimensioned references. Check clearances, travel limits, the prop-to-hand scale, and vehicle silhouettes from the angles used in the edit.
- **Establish the whole machine before the close-up.** Use the sequence demonstrated in the Electric Toothbrush cut. Show the exterior, register the whole-object X-ray, isolate the active contact, then pull back to the demonstrated result. Drive the exterior and cutaway from the same mechanism state and keep a distinctive landmark visible through the move. [Production reference](the-motion-lab-production-workflow.md#3-direct-the-picture-and-characters)
- **Use the camera to reveal information.** Move along the relevant physical path or orbit a registered landmark. Keep contact points and mechanism phase consistent across camera views. When a comparison proves the result, start both takes from the same state and hold angle, scale, and input steady for the decisive view.
- **Choose colors from actual materials.** Carry surface color, finish, and light direction across the exterior and cutaway. Use high-contrast accents sparingly for motion, failure, the fix, and the key part. Leave enough room around the mechanism and a separate screen-space lane for readable text.
- **Keep render inputs repeatable.** Save a named shot copy, use stable names for cameras, props, and anchors, and evaluate motion by frame number. Cache or seed procedural effects that need to match across retakes. Keep the scene beauty, foreground mask, and any separate shadow pass on the same camera and frame range.

### Blender CLI and GPU

Use the pinned `cli_blender` checkout and the local launch pattern already used for the Pilatus tests. Run a saved shot script with `exec`, return a short scene summary and file paths, and inspect numbered frames or one contact sheet. Use shot-specific work folders so a retake can be compared against its source. Reuse saved models, materials, poses, and scripts across shots. Load only the relevant code and captions during a retake.

For Blender picture on this workstation, start with Eevee on Vulkan and explicitly select the NVIDIA GeForce RTX 4050 Laptop GPU. Use the device selector verified on this machine and disable device and backend fallback. Read the renderer and vendor from Blender after a smoke frame before starting a frame sequence. The stock CLI auto-start can use Blender preferences, so use the explicit launch pattern for deliveries that require the NVIDIA device. [Tested CLI startup and device flags](../renders/previews/pilatus-rtx/blender-tool-benchmark/benchmark.py) · [Pilatus GPU assertion](../video_workflows/pilatus_rtx.py)

## 4. Draw and register the Canvas 2D character

Use a delivery-resolution transparent character layer with expressive inked faces and natural proportions. Keep the face and silhouette recognizable across front, three-quarter, and profile views. The approved Pilatus passenger has silver hair and rounded glasses. Use the reference when she returns and adapt her wardrobe, props, and acting to the approved story. [Approved passenger design](the-motion-lab-pilatus-passenger-design.md)

1. **Project the anchors per frame.** Give the floor and prop named contact points in the train or set coordinates. Export both boot positions, the grip point, and placement markers through the shot camera. Use the same resolution, frame, lens, and crop on both sides of the composite.
2. **Redraw whole poses.** Start with complete drawings for anticipation, reach, contact, load, and recovery. Draw a breakdown where the head leads or the weight shifts. Use the projected anchors and a simple limb guide to locate the pose, then redraw the continuous sleeve contour, elbow creases, thumb, fingertips, and overlaps. Keep the wrist and both boots on their anchors during contact. [Hand-Drawn Canvas Animation method](https://github.com/alesha-pro/tools/blob/main/skills/hand-drawn-canvas-animation/references/redrawn-animation.md)
3. **Composite for depth and shared light.** Use Blender’s foreground mask to put the seat or prop in front of the parts it hides. Split a hand into separate layers only when fingers must pass around the prop. Match the direction of the cabin light, use contact shadows under planted feet, and check the closest face view for a clean neck and jaw silhouette.
4. **Compare the face and contact during camera motion.** Inspect adjacent frames for sliding, flicker, limb length changes, and uneven occlusion. For a larger camera angle change, draw the corresponding head and body view and time the turn on the shot clock. [Pilatus contact checklist](../renders/previews/pilatus-rtx/passenger-2d-drafts/passenger-integration-checklist.md)

Give each drawing a cel ID and an exposure on the 30 fps shot clock. Hold both the artwork and its line texture for the chosen output frames. A fast action can change the drawing every frame. Keep the Blender camera and contact projection running at output cadence during a held drawing, and check the combined motion for jitter. Interpolate contours only where landmarks and point order correspond. Draw a replacement cel for a blink, a new head angle, or fingers changing sides of the seat edge. Review the pose sequence with a locked camera and sound off, then review it with the intended camera move. [Sketchbook Bird example](https://github.com/alesha-pro/tools/blob/main/skills/hand-drawn-canvas-animation/examples/sketchbook-bird.html) · [Exposure and stroke implementation](https://github.com/alesha-pro/tools/blob/main/skills/hand-drawn-canvas-animation/assets/cels.js)

## 5. Review a short moving proof

Render the hardest short range before rendering the whole episode. Include enough frames to read the action before and after the critical point. For a character shot this usually means the reach, first solid contact, hold, and release. For a mechanism shot include the input, contact or movement, and the resulting change. Compare the same frames from locked and moving cameras when diagnosing anchor drift.

| Inspect | Pass condition |
| --- | --- |
| Opening, transition, and proof at phone size | The machine, its motion, and its result are readable muted. The focal marker survives the camera move. Titles and captions clear the face, moving part, and contact. |
| Before, at, and after a character contact | The hand lands on the intended prop, the seat mask hides the correct fingers, and planted feet and shadows stay registered throughout the hold. |
| Camera and cutaway endpoints | Exterior and internals line up on both sides of the reveal. There is no flash, unwanted phase jump, or lost landmark. |
| Voice and Foley at normal speed | The cause and audible hit occur at the intended frame. Narration survives the cut, the payoff has time to read, and the last two seconds flow into the first two on a loop. |

Use the shot card to fix the earliest frame where the problem starts. Rerender the affected range and verify adjacent cuts before committing the episode render. Keep numbered evidence at the opening, first result, critical contact, nearest face, reveal, payoff, and final frame.

## 6. Finish and verify delivery

- **Picture.** Render the approved range at delivery resolution. Composite Canvas and foreground masks over the scene and render antialiased text in the safe area. Preserve the established `THE MOTION LABS` watermark and the approved title timing.
- **Sound and captions.** Use the locked narration and its word timings to create the English `.srt`. Align Foley by the audible sync point, especially for grips, clicks, and impacts. Slow local sound with any intentional slow-motion proof. Measure the final encoded mix against **−14 LUFS ±1** and **≤ −1 dBTP**.
- **Encode and check.** For a Short, check **1080 × 1920, 30 fps, H.264 and 48 kHz stereo AAC**. Verify frame count, duration against the approved frame range, A/V sync, no missing frames, and full stream decode. Watch the encoded export both muted and with sound at normal speed.
- **Handoff.** Keep the approved MP4, thumbnail, `.srt`, locked take, shot plan, contact sheet, cue timing, and QA report together in the run folder. Record the title, description, hashtags, sources, credits, cover time, editorial score, and delivery version in the channel handoff. Publish when requested.

## Pilatus reference run

The earlier [Pilatus episode QA](../renders/previews/pilatus-rtx/qa.json) records a complete RTX 4050 render and decode. The newer [CLI benchmark](../renders/previews/pilatus-rtx/blender-tool-benchmark/run-20261125-122804/report.json) verifies the CLI on the same cabin scene. The [approved passenger review](../renders/previews/pilatus-rtx/passenger-hand-drawn/pilatus-passenger-new-design-review.jpg) shows the selected design and its placement on one Blender frame. The cabin render and Canvas compositing are separate local scripts.

From the workspace root, regenerate the approved still from the saved cabin and anchors with the existing Canvas session.

```powershell
python .\renders\previews\pilatus-rtx\passenger-hand-drawn\render_passenger.py --new-design
```

Use the existing [cabin render script](../renders/previews/pilatus-rtx/passenger-2d-drafts/render_backplate.py) as the reference for GPU rendering and anchor export. The first motion proof for this design is the seat brace with a camera move and a foreground seat mask. Verify both boot contacts, the hand wrap, and the track eyeline before using the design in a full episode. Each new mechanism needs a shot script that supplies its approved geometry, motion, and frame cues.
