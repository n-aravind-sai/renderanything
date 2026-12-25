# The Motion LAB 3D production workflow

Use this workflow for Blender asset preparation, approved Blender shots, and Blender revisions. Use [ComfyUI, Three.js, and Raea](the-motion-lab-raea-production-workflow.md) for new Motion LAB video production after script lock. Author bespoke `.glb` character or hero assets in Blender for import into Three.js. For revisions, keep the approved cast, take, timing and renderer. For approved Blender shots, run Blender through `cli_blender` and time the picture, captions, and sound to one approved narration take.

This is a standalone production path under the [Motion LAB master workflow](the-motion-lab-production-workflow.md). It carries over the material-led visual direction from [Pixel Cutaway](the-motion-lab-pixel-cutaway-workflow.md), the review methods from [vNext](the-motion-labs-vnext-workflow.md), and the matched tests and continuous camera moves from the [original workflow](the-motion-lab-master.md). If the Pilatus drafts are available, consult `renders/previews/pilatus-rtx/passenger-2d-drafts/downloaded-repo-techniques.md` for shot and review techniques.

Pass the [mandatory production and release checks](the-motion-lab-production-workflow.md#mandatory-production-and-release-checks) at pitch, shot planning, review, and handoff.

## Blender skills by stage

Use the project-local skills in `.agents/skills/` when the approved shot reaches the corresponding stage. Open the selected `SKILL.md` files and the references that answer the shot's questions. For an existing cut, start with its saved scene, approved format, and affected frame range. If the shot already has the assets or rig it needs, use those directly.

| Stage | Skills to use | What to check |
| --- | --- | --- |
| Plan the shot | [Blender director](../.agents/skills/blender-director/SKILL.md) for a new scene or a shot that spans several specialties. [Camera cinematography](../.agents/skills/camera-cinematography/SKILL.md) for framing the opening, cutaway, and payoff. | Choose the proof angle and a landmark that carries through the reveal. |
| Build the machine and set | [Blender modeler](../.agents/skills/blender-modeler/SKILL.md) for the blockout. Add [hard-surface modeling](../.agents/skills/hard-surface/SKILL.md) for detailed mechanical parts or [scene assembly](../.agents/skills/scene-assembly/SKILL.md) when combining sets and reusable assets. | Check scale, clearances, pivots, and which housing needs to come away to expose the contact. |
| Block movement | [Animation](../.agents/skills/animation/SKILL.md) for mechanism motion and contact timing. Add [rigging](../.agents/skills/rigging/SKILL.md) when the approved character or mechanism needs new controls, or [physics simulation](../.agents/skills/physics-sim/SKILL.md) when the demonstration depends on simulated motion. | Match the approved frame cues. Keep inputs comparable for a matched test and show the full travel and result. |
| Light the proof | [Materials](../.agents/skills/materials/SKILL.md) and [lighting](../.agents/skills/lighting/SKILL.md) when the contact needs clearer surface separation or the scene needs lighting work. | Check the wide view and close-up against the Pilatus reference. Confirm that surfaces, shadows, and reflections stay readable through the movement. |
| Preview and render | [Rendering](../.agents/skills/rendering/SKILL.md) for sample frames and moving previews. [QA review](../.agents/skills/qa-review/SKILL.md) for inspecting the opening, decisive contact, and payoff. | Use the [phone-size moving proof](#5-review-a-short-moving-proof) for the picture decision. With that check passed, use the [guarded Blender CLI](#blender-cli-and-gpu) and the existing [delivery checks](#6-finish-and-verify-delivery). |

Apply the skills through the existing shot scripts and guarded `cli_blender` runner. Keep skill choices and the evidence they changed in the shot card or QA notes. Use compact scene summaries and numbered frames around the issue, then rerender only the affected range when a correction is local.

## 1. Choose the story and approve the exact action

Review online video references before production or revision. Record the opening, progress, turning point, and visible payoff. Verify the mechanism and factual claims with primary sources or a recorded test. Use the reference to judge timing and clarity, then stage the channel’s own scene. For new pitches, apply the [7.5/10 rubric](the-motion-lab-idea-finding-prompt.md#return-three-pitches-and-recommend-one) for witness and hook, failure and proof, staging, and evidence. For an open request, present three qualifying ideas and recommend one.

| Format | Choose it when | Story structure |
| --- | --- | --- |
| Short | A visible failure makes the hidden mechanism worth discovering. | Follow the approved structure for existing cuts. For a new approved Blender demonstration, follow the [default story format](../direction.md#default-story-format). |
| 16:9 long-form | The explanation needs several mechanisms, views, or chapters. | Apply the same progression to the demonstrations. Approve the format and chapters separately, then set duration from narration and proof. |

Get approval of the idea and format first. Then get separate approval of the exact narration and on-screen actions. For revisions, carry forward approved choices and get approval of revised narration or actions before production. Ask about unclear story, opening, character design, setting, continuity, or format. Continue reference research while waiting. [Video CREW approvals](video-crew.md#select-and-lock-the-script)

## 2. Lock narration and the shot plan

For new Shorts, use [the channel voice and treatment](../direction.md#narration-foley-and-music) with continuous Kokoro `motionlab_bru` at 1.22× and crisp EQ. Keep the approved voice and take on revisions. Audition the rendered WAV directly before locking shots or rendering motion. Check emphasis, pronunciation, and the gaps between sentences. Trim edge silence, then align the exact take with Whisper. Time the demonstration and loop to the approved take. Treat pacing estimates as guidance and check the selected format limit against actual duration. Give a hold a visible purpose such as letting a grip close or allowing the viewer to compare two positions. Resolve any mismatch with an agreed runtime before animation. Keep final-to-first timing in the edit plan for looping Shorts.

Use a 30 fps frame clock for Shorts. Store shot ranges as zero-based `[start, end)` and mark physical events on the same frame clock. Blender, captions, Foley, and any separate passes must agree on the frame mapping before exporting the first shot.

For new cuts, look up physical sounds in the [local SFX Kit](../sfx-kit/catalogue.md). Build a cue list from the locked shot plan using `id`, `seconds` (the action frame divided by 30), and `gain_db` for each kit sound. The [channel mixer](../video_workflows/motion_labs_3d/channel_audio.py) uses the catalogue sync point and renders an isolated kit stem, a cue report, and a mastered mix. Feed continuous scene ambience or music as a separate stem. The speech signal ducks the bed and the effects at different strengths.

```powershell
python video_workflows/motion_labs_3d/channel_audio.py --voice voice.wav --cues kit-cues-input.json --duration 30 --work audio --ambience ambience.wav
```

Use `--eq crisp` (default in `channel_audio.py`, or `--eq none` for untreated audio) when auditioning voice treatments. Match loudness and compare it against the same take with the same cues before approving that treatment for regular use.

| Shot card field | Record before animation |
| --- | --- |
| Narration and frames | Exact narration phrase or deliberate silent hold, start frame, end frame, and the word cue for any timed reveal. |
| Viewer’s question | The part or landmark to follow, what changes, and the frame that proves the result. |
| Hook, final proof, and loop | The action that makes the contradiction visible by 0:02 at phone size with sound off, the final “watch this spot” cue, and the landmark or action that connects the result back to the opening. |
| Failure and replay | The frame where the plain setup fails, the one feature revealed or changed, the shared initial state and input, and the fixed mark where the result differs. Record the approved proof if the episode uses a different format. |
| Camera and mechanism | Camera start and end, shared landmark, selected side for the continuous proof view, visible trigger and contact points, what visibly changes in each beat, and fixed conditions for replay. |
| Character | Where the character looks, which body part moves first, planted feet, seat or prop contact, hold, and release. |
| Environment, lighting, and effects | Location, time of day, weather, visible light sources, and the cause and timing of any effects. |
| Sound and review | Visible contact frame, Foley cue, caption lane, any part label and its appearance frame, any reveal accent and its sync frame, and frame numbers to inspect. |

Compare two opening actions for the same payoff during script development. After script lock and voice review, stage the approved opening and decisive contact. For Raea, inspect and show the rendered stills and get explicit user approval of the current build before `preview` or `master`. Verify framing and proof in an inexpensive moving preview at phone size with sound off before building the entire environment. Get approval before producing a different opening action.

## 3. Build the 3D world in Blender

- **Block the machine at believable scale.** Place the housing and moving parts in the real setting with dimensioned references. Check clearances, travel limits, the prop-to-hand scale, and vehicle silhouettes from the angles used in the edit.
- **Establish the machine and preserve the landmark.** A recognizable detail can carry the first two seconds. Establish the whole machine before the full reveal, then register the cutaway, isolate the contact, and show the result. Drive the exterior and cutaway from the same mechanism state and keep a distinctive landmark visible through the move. [Production reference](the-motion-lab-production-workflow.md#3-direct-the-picture-and-characters)
- **Use the camera to reveal information.** Move along the relevant physical path or orbit a registered landmark. Keep contact points and mechanism phase consistent across camera views. When a comparison proves the result, start both takes from the same state and hold angle, scale, and input steady for the decisive view.
- **Hold the decisive action in one view.** Position the camera on the side that exposes the active parts. Select a section plane or remove the near housing where needed. Keep the trigger, each moving part, their contact points, and the result visible from start to finish. Use a shared landmark through any move into the cutaway, and settle the camera before the decisive movement begins.
- **Slow the motion within the mechanism shot.** Ease into and out of the slower movement on the same camera. Slow related mechanism motion and contact Foley together, and keep narration at its recorded pace. Show the completed action in that shot before moving on. Use the [ski-lift Short](</C:/clipping/The motion lab/why-ski-lifts-let-go-of-the-cable.mp4>) for framing the grip in its larger system and the [electric toothbrush cut](</C:/clipping/The motion lab/how-an-electric-toothbrush-works-long-form-xray-reveal.mp4>) for the aligned cutaway and in-shot change of speed.
- **Light and dress each scene around its action.** Use the approved setting to choose practical lights, daylight, shadows, reflections, and atmosphere. For example, give an overcast ski run diffuse light and add snow spray at ski contact. In a kitchen, use light from windows and fixtures, with vapor starting at the heated water when the action calls for it. Match lighting and effects across connected angles. When lighting or weather is part of a demonstration, change the intended variable and hold the other conditions steady.
- **Choose colors from actual materials.** Carry surface color, finish, and light direction across the exterior and cutaway. Use high-contrast accents sparingly for motion, failure, the fix, and the key part. Leave enough room around the mechanism and a separate screen-space lane for readable text.
- **Keep render inputs repeatable.** Save a named shot copy, use stable names for cameras, props, and anchors, and evaluate motion by frame number. Cache or seed procedural effects that need to match across retakes. Keep the scene beauty, foreground mask, and any separate shadow pass on the same camera and frame range.

For scenes that need a natural-light look, take Golden Temple’s approach to lighting and materials. Choose a sun angle, make the sky and fill colors agree with it, and vary material color and roughness at a scale the camera can resolve. Use contact shadows to ground characters and props. Compare adjacent frames through camera moves to catch shimmer in fine details. [Golden Temple rendering and quality checks](https://github.com/Leonxlnx/golden-temple/blob/main/docs/ARCHITECTURE.md)

### Scene lighting

Build the main light, sky, and practical fixtures from the approved setting. In outdoor daylight, set the sun direction and sky together. Indoors, size the soft light to the opening or fixture that motivates it, and place the light on the same side of the set. Give a visible emissive fixture a matching area light when it needs to illuminate nearby objects. Keep lights in the scene as the camera moves. [Blender lighting helpers](../video_workflows/motion_labs_3d/environment_lighting.py) · [ThreeRT sun-room example](https://github.com/meshy-dev/ThreeRT/blob/main/scenes/sun-room.ts)

Compare EEVEE's optional screen-traced reflections and short-range bounce light with them disabled on the same shot. Use matching frame numbers, framing, resolution, and exposure. Check rough surfaces, reflective metal, the mechanism contact, and the frames where a reflected surface enters or leaves the view. Keep the lighting setup that reads clearly and stays stable during movement. Test at delivery resolution with the existing GPU guard before committing the render. [EEVEE ray tracing and limitations](https://docs.blender.org/manual/en/4.5/render/eevee/render_settings/raytracing.html)

### Pilatus realism benchmark

Use the saved [Pilatus RTX reference sheet](references/pilatus-rtx-baseline.jpg) for routine reviews. Left to right, it shows exterior scale at 0:02 and 0:05.5, cabin lighting and depth at 0:11, and contact between the rack and guide assembly at 0:28.5, 0:32, and 0:34. Open the master when refreshing the sheet or resolving a specific question about motion or continuity. [Pilatus RTX master](</C:/clipping/The motion lab/why-this-mountain-train-bites-the-track-sideways-rtx.mp4>)

Before the full render, compare the new muted proof once at phone size against the reference sheet. Check scale against the new shot's real-world references. Check that the location's light and reflections distinguish adjacent materials and that contact shadows and occlusion hold during movement. Step through the trigger, contact, and result against the mechanism reference or a fixed witness mark. Record the earliest frame of any mismatch and recheck that part after a retake.

### Blender CLI and GPU

Use the pinned `cli_blender` checkout and the local launch pattern already used for the Pilatus tests. Run a saved shot script with `exec`, return a short scene summary and file paths, and inspect numbered frames or one contact sheet. Use shot-specific work folders so a retake can be compared against its source. Reuse saved models, materials, poses, and scripts across shots. Load only the relevant code and captions during a retake.

For Blender picture on this workstation, start with Eevee on Vulkan and explicitly select the NVIDIA GeForce RTX 4050 Laptop GPU. Use the device selector verified on this machine and disable device and backend fallback. Read the renderer and vendor from Blender after a smoke frame before starting a frame sequence. The stock CLI auto-start can use Blender preferences, so use the explicit launch pattern for deliveries that require the NVIDIA device. [Tested CLI startup and device flags](../renders/previews/pilatus-rtx/blender-tool-benchmark/benchmark.py) · [Pilatus GPU assertion](../video_workflows/pilatus_rtx.py)

The pinned Blender launcher allows one managed GPU render at a time. It starts below 2,048 MiB of reported VRAM use and 65 °C, then monitors total GPU memory and temperature through NVIDIA telemetry. It stops its Blender process at 4,096 MiB, 74 °C, or lost telemetry. On the RTX 4050, NVIDIA reported 6,141 MiB total, so the stop point leaves about 2,045 MiB of nominal headroom for Windows, other GPU applications, and allocation spikes between readings. The graphics driver controls individual allocations. The mechanism renderer pauses between batches and resumes from verified frames after an interrupted run. [GPU guard](../video_workflows/motion_labs_3d/gpu_guard.py)

## 4. Author or pose the 3D character

For new cuts, create or substantially modify rigged character or POV geometry for the episode's approved wardrobe, posture, and actions, then verify the imported asset in Three.js and Raea. Record the model path, source, and license. A grip needs wrist and finger articulation. A seated pose needs separate thigh and shin controls and a clear view of both boots if they matter to the mechanism.

Use `assets/models/` and the field technician as visual, proportion, and rig references for new cuts. For a Blender revision with the approved field technician, use the saved `Motion LAB | Field technician` collection, hand poses, or walk and run actions and keep the approved face and work jacket. Light the character with the shot’s own set and fixtures. [Field technician Blender asset](../deliverables/motion-lab-field-technician/field-technician.blend)

1. **Block the contact in scene coordinates.** Give the floor, seat, or prop a named contact point. Pose the reach, contact, load, and release. Keep the finger, palm, boot, or seat registered to the moving prop during the hold. Follow the contact through the final camera before polishing secondary motion.
2. **Share the camera and light.** Use the same lens, frame clock, and scene lighting for character and mechanism. Check foreground occlusion, natural limb lengths, planted feet, and clear space around the part that proves the explanation.
3. **Verify the rig in motion.** Review the action muted at phone size. Check the frames immediately before and after contact, then check the first and last frames of the shot and both neighboring cuts. Keep verified poses and rig setups with the episode source for revisions.

### Existing cuts with approved Canvas 2D characters

Use a delivery-resolution transparent character layer with expressive inked faces and natural proportions. Keep the face and silhouette recognizable across front, three-quarter, and profile views. The approved Pilatus passenger has silver hair and rounded glasses. Use the reference when she returns and adapt her wardrobe, props, and acting to the approved story. [Approved passenger design](the-motion-lab-pilatus-passenger-design.md)

1. **Project the anchors per frame.** Give the floor and prop named contact points in the train or set coordinates. Export both boot positions, the grip point, and placement markers through the shot camera. Use the same resolution, frame, lens, and crop on both sides of the composite.
2. **Redraw whole poses.** Start with complete drawings for anticipation, reach, contact, load, and recovery. Draw a breakdown where the head leads or the weight shifts. Use the projected anchors and a simple limb guide to locate the pose, then redraw the continuous sleeve contour, elbow creases, thumb, fingertips, and overlaps. Keep the wrist and both boots on their anchors during contact. [Hand-Drawn Canvas Animation method](https://github.com/alesha-pro/tools/blob/main/skills/hand-drawn-canvas-animation/references/redrawn-animation.md)
3. **Composite for depth and shared light.** Use Blender’s foreground mask to put the seat or prop in front of the parts it hides. Split a hand into separate layers only when fingers must pass around the prop. Match the direction of the cabin light, use contact shadows under planted feet, and check the closest face view for a clean neck and jaw silhouette.
4. **Compare the face and contact during camera motion.** Inspect adjacent frames for sliding, flicker, limb length changes, and uneven occlusion. For a larger camera angle change, draw the corresponding head and body view and time the turn on the shot clock. [Pilatus contact checklist](../renders/previews/pilatus-rtx/passenger-2d-drafts/passenger-integration-checklist.md)

Give each drawing a cel ID and an exposure on the 30 fps shot clock. Hold both the artwork and its line texture for the chosen output frames. A fast action can change the drawing every frame. Keep the Blender camera and contact projection running at output cadence during a held drawing, and check the combined motion for jitter. Interpolate contours only where landmarks and point order correspond. Draw a replacement cel for a blink, a new head angle, or fingers changing sides of the seat edge. Review the pose sequence with a locked camera and sound off, then review it with the intended camera move. [Sketchbook Bird example](https://github.com/alesha-pro/tools/blob/main/skills/hand-drawn-canvas-animation/examples/sketchbook-bird.html) · [Exposure and stroke implementation](https://github.com/alesha-pro/tools/blob/main/skills/hand-drawn-canvas-animation/assets/cels.js)

## 5. Review a short moving proof

Record the [moving-preview verdict](../direction.md#moving-preview-verdict) against the exact muted and sound-on files. For new 3D Shorts, use `picture_review.py WORK --verdict pass --muted MUTED.mp4 --timed TIMED.mp4 --opening NOTE --contact NOTE --payoff NOTE --sound NOTE` after the four checks pass. Use `--verdict fail` to save an unsuccessful review. The preview paths are relative to the episode's work folder. The full-render and delivery entry points call `require_picture_review(WORK)`.

Record a picture decision before starting the full render. Play the decisive shot at phone size with audio, captions, and explanatory overlays off. Record what is visible and the frames that show it for each of these checks.

- **Contact and result.** Identify the parts touching, show the movement through contact, and hold until its visible result reads. A change recorded in animation data cannot pass this check on its own.
- **Motion in the setting.** Keep a stable real-world reference for a vehicle or an aircraft. Check whether it visibly changes position relative to the road, ground, or horizon. In a tracking shot, leave enough background in view to communicate speed and direction.
- **Materials and lighting.** Check one wide and one close-up against the saved Pilatus sheet. Look for a believable setting, recognizable depth, contact shadows, and material differences where parts touch. Repeat the moving proof after reframing or relighting a failed shot.

Keep this picture decision separate from encoding, frame continuity, and sound checks. Record who reviewed the moving proof, whether they knew the script, and the time of the earliest unclear action. Solo review is informed. A failed or ambiguous picture check sends the shot back for correction. Use a separate blind picture reviewer when running the full Video CREW. [Editorial picture review](the-motion-lab-editorial-direction.md#make-picture-review-decide-the-next-step)

Make a low-resolution timing cut with the locked narration and the full sequence of shots. Play it once with sound for reading pace and again muted for visible causality. Render the hardest motion at phone size before committing to delivery resolution. For a character shot include the reach, first solid contact, hold, and release. For a mechanism shot include the input, movement or contact, and resulting change. Diagnose a problem at the first affected frame, then rerender the smallest range and both sides of its relevant cut.

| Inspect | Pass condition |
| --- | --- |
| Opening, transition, and proof at phone size | The machine, its motion, and its result are readable muted. The focal marker survives the camera move. Titles and captions clear the face, moving part, and contact. |
| Hook, failure, and payoff | The first two seconds raise the question on their own. The ordinary setup visibly fails, one part changes the outcome, and the payoff reads at the same landmark before the cut loops. Check the start state, input, scale, and camera match across both runs. For an approved alternate proof, check the equivalent visible consequence. [Timing reference](the-motion-lab-production-workflow.md#jet-bridge-retention-reference) |
| Continuous mechanism view | At phone size with sound off, the viewer can follow the trigger, full travel of the moving parts, their contact, and the result in one shot. Reframe and check the motion again before the full render if any part of that sequence is obscured. |
| Before, at, and after a character contact | The hand lands on the intended prop, the seat mask hides the correct fingers, and planted feet and shadows stay registered throughout the hold. |
| Camera and cutaway endpoints | Exterior and internals line up on both sides of the reveal. There is no flash, unwanted phase jump, or lost landmark. |
| Lighting and effects across cuts | The light fits the location, shadows and reflections stay consistent within continuous action, and effects start at the visible cause and leave the mechanism readable. |
| Realism against the Pilatus RTX master | The setting establishes scale, moving surfaces keep consistent materials and light, and contact and occlusion hold up in the close-up and the return to the wide shot. |
| Voice and Foley at normal speed | The cause and audible hit occur at the intended frame. Narration survives the cut, the payoff has time to read, and the last two seconds flow into the first two on a loop. |

Use the shot card to fix the earliest frame where the problem starts. Rerender the affected range and verify adjacent cuts before committing the episode render. Keep numbered evidence at the opening, first result, critical contact, nearest face, reveal, payoff, and final frame.

## 6. Finish and verify delivery

- **Picture.** Render the approved range at delivery resolution. Composite any needed foreground masks and render antialiased text in the safe area. For new Shorts, use the shared [Motion LAB typography](../video_workflows/motion_labs_3d/motion_lab_type.py). Set sentence-case captions in Bahnschrift Semibold with warm white type and a compact shadow. Use Bold SemiCondensed for cover text and the small spaced `THE MOTION LABS` wordmark. Review text over the actual shot at phone size and keep it clear of the mechanism.
- **Sound and captions.** Use the locked narration and its word timings to create the English `.srt`. Align Foley by the audible sync point, especially for grips, clicks, and impacts. Slow local sound with any intentional slow-motion proof. Measure the final encoded mix against **−14 LUFS ±1** and **≤ −1 dBTP**.
- **Encode and check.** For a Short, check **1080 × 1920, 30 fps, H.264 and 48 kHz stereo AAC**. Verify frame count, duration against the approved frame range, A/V sync, no missing frames, and full stream decode. Watch the encoded export both muted and with sound at normal speed.
- **Handoff.** Keep the approved MP4, thumbnail, `.srt`, locked take, shot plan, contact sheet, cue timing, and QA report together in the run folder. Verify the encoded runtime and frame count against the approved cut. Record the title, description with hashtags, proposed pinned comment, sources, credits, cover time, editorial score, and delivery version in the channel handoff. Verify the public release slot against the [release checks](the-motion-lab-production-workflow.md#mandatory-production-and-release-checks) before publishing and pinning when requested.

## Winter-tire reference run

From the workspace root in PowerShell, record and align the approved narration, then render the selected motion checks and build the review clips.

```powershell
$env:PYTHONPATH = 'video_workflows;video_workflows/motion_labs_vnext'
python video_workflows/motion_labs_3d/tire_mode_a.py
python video_workflows/motion_labs_3d/mechanism_render.py tires-mode-a-paced proof
python video_workflows/motion_labs_3d/tire_mode_a_finish.py proof
```

The run folder is `renders/previews/motion-lab-3d-induction-wing-tires/tires-mode-a-paced`. Review `voice.wav`, the phone-size motion proof, and the numbered frames. Check that the gloved index finger follows the groove, the second sample stays in contact through the turn, the tread opens at the snow, and the orange line stays fixed across the replay. The glove and sleeve come from the downloaded Quaternius hoodie rig. [Quaternius character pack](https://quaternius.com/packs/ultimatemodularcharacters.html)

Use the same take and scene to render the two delivery ranges. The finish step encodes and verifies the export. The delivery step copies the verified assets to the channel folder.

```powershell
python video_workflows/motion_labs_3d/mechanism_render.py tires-mode-a-paced frames-a
python video_workflows/motion_labs_3d/mechanism_render.py tires-mode-a-paced frames-b
python video_workflows/motion_labs_3d/tire_mode_a_finish.py split
python video_workflows/motion_labs_3d/tire_mode_a_finish.py deliver
```

## Pilatus reference run

The [CLI benchmark](../renders/previews/pilatus-rtx/blender-tool-benchmark/run-20261125-122804/report.json) verifies the CLI on the Pilatus cabin scene. The [approved passenger review](../renders/previews/pilatus-rtx/passenger-hand-drawn/pilatus-passenger-new-design-review.jpg) shows the selected design and its placement on one Blender frame. The cabin render and Canvas compositing are separate local scripts.

From the workspace root, regenerate the approved still from the saved cabin and anchors with the existing Canvas session.

```powershell
python .\renders\previews\pilatus-rtx\passenger-hand-drawn\render_passenger.py --new-design
```

Use the existing [cabin render script](../renders/previews/pilatus-rtx/passenger-2d-drafts/render_backplate.py) as the reference for GPU rendering and anchor export. The first motion proof for this design is the seat brace with a camera move and a foreground seat mask. Verify both boot contacts, the hand wrap, and the track eyeline before using the design in a full episode. Each new mechanism needs a shot script that supplies its approved geometry, motion, and frame cues.
