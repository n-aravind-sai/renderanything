# The Motion Labs · Pixel Cutaway

**Visual direction for Pixel Cutaway episodes.** The [3D production workflow](the-motion-lab-3d-production-workflow.md) is the default for new episodes. For Pixel Cutaway work, follow the [master production workflow](the-motion-lab-production-workflow.md) for approval, narration timing, character direction, and review. Use [Pixel Cutaway art direction](the-motion-labs-vnext-workflow.md#direct-the-pixel-art) for native pixel art, real-world materials, lighting, and settings. The vNext renderer runs through the Pixel Cutaway entry point. Use the [previous Pixel Cutaway guide](the-motion-lab-pixel-cutaway-legacy.md) or the [older test-and-replay workflow](the-motion-lab-master.md) to resume earlier cuts on their original production paths.

## Choose the hook before animating

Verify the mechanism with primary sources. Use the [crew process](video-crew.md#choose-and-approve-the-idea) for new episode ideas and approval. Score drawability, visible failure-to-fix, current interest, and evergreen reuse from 0 to 2.5 each. A concept needs at least 7/10 and a visible proof of the engineering payoff. Manual scoring is supported. A workflow regression can use an existing mechanism and record zero for current interest.

Compare opening shots around the same payoff. For Mode A, start mid-action with the choice that creates the story. Put a real machine and a consequence in view as soon as possible. Write an original story or a clearly framed demonstration. Verify any historical event, quote, date, or performance claim carried from a blueprint example.

## Direct the Short

| Format | Beat order | Runtime |
| --- | --- | --- |
| **Mode A · six-beat story** | Unexpected action → stakes → intuitive design fails → crisis → X-ray mechanism → payoff and loop | **50–62 s** |
| **Mode B · direct cutaway** | Frame-one paradox or failure → why it happens → X-ray fix → real-world payoff and loop | **28–40 s** |

Choose the Short format [from the idea at pitch stage](the-motion-labs-vnext-workflow.md#pick-the-format-and-lock-the-story). Plan Mode A around the blueprint's approximate boundaries of 0, 4, 12, 24, 36, and 52 seconds. Lock actual beat lengths to the voice and proof. For 16:9, plan the chapters and landscape scenes to the approved script.

For each shot, record what moves, what the viewer should notice, and which frame shows the contact or consequence. Use the [drawing and motion methods](the-motion-labs-vnext-workflow.md#plan-drawing-and-motion-by-shot) to choose how to stage character acting, trace a path, or reveal a mechanism. Review a short muted preview at phone size before rendering the full episode.

## Picture and sound

- Draw the machine and its setting on the 360 × 640 or 640 × 360 grid and upscale 3× by nearest neighbor. Choose colors from the subject's materials and surroundings, then carry them into the cutaway. Use red for failure, cyan for motion, emerald for the fix, and amber for the key part.
- Give each beat a visual change within two seconds. Use moving parts or force vectors by default. Push in quickly during the crisis when detail is needed, then use the 18-frame cyan X-ray scan on a registered housing and interior. Use the five-frame wipe for a clear comparison and the six-frame shake on an impact.
- Clear the bold hook title at three seconds. Keep the exact `THE MOTION LABS` watermark, a spaced safe-zone caption lane, and one or two bold Whisper-synced words with semantic highlights.
- Generate Kokoro per beat. Use the Michael/Daniel blend at 1.12× by default, and a local voice override when a sourced or clearly dramatized speaker needs contrast. Trim silence at −45 dBFS. Allow 0.08 seconds between beats and 0.06 seconds at the loop tail before frame rounding, using the blueprint's timing formula and schema example.
- Resolve sound cues from normalized beat progress and time them to visible contact. Mute the score for 0.25 seconds before the X-ray. Check the final AAC against −14 LUFS ±1 and ≤ −1 dBTP.
- Write the final clause into the opening sentence of each Short. Match the ending stage pose and direction to the opening. Play the last two seconds into the first two and check the voice, picture, and music seam.

## Run the local workflow

Use a [v3.1 story manifest](../video_workflows/motion_labs_vnext/stories/differential-mode-a.json) and a pixel scene adapter. [The renderer guide](the-motion-labs-vnext-workflow.md#author-a-v31-story) covers the schema, assets, and QA output.

~~~powershell
python -B .\video_workflows\render.py --preset pixel .\video_workflows\motion_labs_vnext\stories\differential-mode-a.json --run differential-review --whisper-model small.en
~~~

A new run folder under `renders/previews/motion-labs-vnext` contains the MP4, contact sheet, voice, captions, timing, and QA. The manifest chooses 9:16 or 16:9. Use the [previous Pixel Cutaway guide](the-motion-lab-pixel-cutaway-legacy.md#run-the-local-workflow) to render an older manifest or revise a previous cut.

Review frame 0, frame 15, frame 95, beat midpoints, SFX contacts, and the last frame. Check that the drawing shows the scripted cause, then verify runtime, frame count, export dimensions, title clearance, Whisper captions, dead-air gates, integrated loudness, and full decode.

## Publishing and measurement

For approved delivery, record the title, description, hashtags, cover frame, captions, sources, sound credits, and version in the publishing handoff. Keep technical tests in the preview folder. Publish only when requested.

Use the attachment's initial targets of 72% Stayed to Watch, 92% average percentage viewed on 55-second Shorts, 100% on 35-second Shorts, and 2.5% likes per view as hypotheses to test. Record the actual analytics alongside run time, release date, and delivery version. [Blueprint tracker](the-motion-labs-implementation-blueprint-v4.md#7-long-form-1-compilation--10-video-validation-tracker)

### Editorial virality score

Score hook, escalation, payoff, freshness, and evidence using the [editorial rubric](the-motion-lab-pixel-cutaway-legacy.md#editorial-virality-score). Keep that editorial review separate from the blueprint's 7/10 concept score.

### First YouTube benchmark

The [Bottle Race Studio record](the-motion-lab-pixel-cutaway-legacy.md#first-youtube-benchmark) provides the previous workflow's historical comparison.
