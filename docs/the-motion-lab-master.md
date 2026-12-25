# The Motion Labs local workflow · Archive

**Archived.** Use the [master production workflow](the-motion-lab-production-workflow.md) for new episodes and revisions. This guide preserves the previous production approach, test-and-replay examples, and renderer commands for existing cuts. Keep the approved cast, take, timing and renderer when revising those cuts.

Use [Bottle Race](</C:/clipping/The motion lab/bottle-race.mp4>) for test design, [Which Swing Turns the Bolt?](</C:/clipping/The motion lab/which-swing-turns-the-bolt.mp4>) for art and camera direction, and [Magnet Brake](</C:/clipping/The motion lab/magnet-brake.mp4>) for making impacts audible on a phone. The [publishing log](</C:/clipping/The motion lab/YouTube Publishing.md>) holds the copy, scores, captions, and credits for individual videos.

## Choose the hook before animating

For a new episode, verify the mechanism before applying the [7.5/10 pitch rubric](the-motion-lab-idea-finding-prompt.md#return-three-pitches-and-recommend-one). Get the user's approval of the premise and format, then separate approval of the exact narration and on-screen actions. After script lock, use [ComfyUI, Three.js, and Raea](the-motion-lab-raea-production-workflow.md) with the [channel voice](../direction.md#narration-foley-and-music). The recipes below document earlier experiments.

Write two openings for the same experiment. For each, specify the **first frame**, the **first visible action**, and the **opening line or on-screen question**. Show both versions muted at phone size. Use the version that lets a viewer name the object and make a prediction in the first second. Use the script to direct their eye to the moving part.

In the original experiment format, open on the apparent failure or impossible real-world result. Show the naive failure in red, scan to the internal mechanism, then prove the engineered fix and connect it to reality. A prediction question can help when the visual supports it. In a Shorts v2 manifest, include **0, 1, and 2 seconds** in `review` to check the opening frames alongside the reveal and payoff.

| Hook from the supplied list | When to use it | Motion LAB opening |
| --- | --- | --- |
| **#39 / #5 · Same input, two outcomes** | Both cases can share a frame and start together. | Two inverted bottles start draining. “Which bottle empties first?” |
| **#22 · Change one variable** | The viewer can see the change and the result in the same framing. | Two magnets drop. “Same magnets. What happens if one copper tube has a slit?” Put the slit comparison after the first race. |
| **#17 / #40 · A familiar object hides the cause** | One moving mark leads naturally into a cutaway. | Mark the socket, then move the ratchet. “Which swing actually turns the bolt?” |
| **#18 · Watch the proof** | A specific frame, marker, or contact resolves the question. | Two views of the same wheel disagree. “Watch the marked spoke.” |
| **#9 · Test an apparent constraint** | A counterintuitive trade is visible in two readouts. | Show the same load and a force gauge. “Can one extra pulley cut the pull in half?” |

Write down the promise before scoring the idea. **The viewer predicts ____. The cutaway reveals ____. We change ____. The replay proves ____.** If the ending only repeats the explanation, change the test or narrow the question.

## Direct the Short

The earlier blueprint used a 0–5 second impossible hook, 5–15 second failure, 15–35 second X-ray reveal, and 35–42 second payoff/loop as the starting structure. Adjust from the actual narration and visual proof. The table below documents the older test-and-replay structure for existing cuts.

| Approximate timing | What needs to read |
| --- | --- |
| **0–1 s · Prediction** | Open on the real test geometry at phone size. Show the two choices, one visible marker, or a part starting to move. |
| **1–6 s · First result** | Run the first test. Hold the mismatch or contact long enough for the viewer to register it. |
| **6–15 s · Cause** | Follow the same marker into the cutaway. Show one contact, airflow path, or force that explains the result. |
| **15–23 s · Change and replay** | Flip the selector, cover the vent, or change the geometry. Repeat the same input, angle, and scale. |
| **Final beat · Payoff** | Give the decisive frame room to read. Show the measured result or visible reversal before the cut. |

Verify mechanisms and experiment claims with a primary reference or a recorded test. Lock the conditions, marker, contact frames, and final comparison before polishing the scene.

## Picture and sound

- **Reusable camera direction · cone test.** Use the verified [cone master](</C:/clipping/The motion lab/cone-rolls-uphill.mp4>) as the camera reference. Start on the approved side view so the uphill rail and amber center's drop against a level datum read together. Carry the viewer's eye on the same amber center through continuous orbits into the along-rails view and then the top view; hold the cone and rail contacts in one consistent physical pose during each camera move. Keep the painted stripe, mint contact markers, rail ends, and uphill screen direction recognizable. Fade the height datum only after the side-view proof, and show the reset before changing the rails. For timed frame comparison, see the [orbit draft](../renders/previews/motion-lab-nov21/cone-rolls-uphill/orbit-full-draft.mp4) and [timed contact sheet](../renders/previews/motion-lab-nov21/cone-rolls-uphill/orbit-review/contact-sheet.jpg): side-to-along-rails orbit 8.40–9.40 s, along-rails-to-top 13.45–14.45 s, reset 14.50–15.15 s, rail shift 15.20–16.25 s, and top-to-side return 17.12–17.96 s.
- Start with **360 × 640** pixel art. Scale to **1080 × 1920** with nearest-neighbor sampling. The experiment palette used navy `#0B101B`, cyan motion, red failure, emerald fix, amber energy, steel housing, and exact **THE MOTION LABS** watermark. Keep the same focal part visible through the exterior and X-ray views.
- The blueprint used native-grid safe bounds of `x <= 298`, `y <= 490`, and caption placement around `y = 442`. Review at phone size against actual Shorts UI. The older margins used for existing cuts do not supersede those bounds.
- Keep the established English narration. Start with the action or apparent impossibility. Give the decisive drop, click, or landing an audible attack and space for it. On the Shorts v2 schema, set a beat's `voice_until` to reserve a gap. The earlier blueprint proposed audio-driven v3 timing, per-beat synthesis and mandatory Whisper alignment.
- Cue Foley on the visible frame. Give the main result a distinct attack and a short body the phone speaker can reproduce. Keep secondary clicks and music lower. A brief local impact accent can help when the contact is small or fast.
- Review the final AAC. Aim for **−14 LUFS ±1** integrated and **≤ −1 dBTP**. Listen at matched playback volume and keep the source and license with credited recordings. For an audio-only revision, start from the approved picture and narration take. [Motion-cued Foley example](../renders/shorts-v2/audio-remaster-v2/mix_motion_cues.py)

## Run the local workflow

Use PowerShell from the workspace root. The renderers use Python, FFmpeg and FFprobe on PATH, and the installed Windows fonts. Install the [Python requirements](../video_workflows/requirements.txt) and `kokoro-onnx` for narrated experiments. Kokoro reads `kokoro-v1.0.int8.onnx` and `voices-v1.0.bin` from `%LOCALAPPDATA%\RenderAnything\kokoro` or the directory passed to `--voice-assets`. For word-aligned previews, use the cached English `tiny.en` Whisper model. [Kokoro voice assets](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0)

**Experiments and tests**

```powershell
python .\video_workflows\shorts_v2\render_short.py .\video_workflows\shorts_v2\stories\ratchet.json --draft --review --output .\renders\previews\ratchet
python .\video_workflows\shorts_v2\render_short.py .\video_workflows\shorts_v2\stories\magnet-brake.json --draft --output .\renders\previews\magnet-brake-draft.mp4
```

Use the [existing experiment manifests](../video_workflows/shorts_v2/stories) for currently supported renders. They use a v2 fixed-duration schema. The blueprint's v3 audio-driven JSON and `trend_bridge` metadata are a **specification for future renderer changes**; the current renderer does not consume that schema. For a new mechanism, implement its drawing and cue timing before giving it a new ID. Keep that timing shared between the on-screen tests and their Foley.

**Mechanical cutaways**

```powershell
python .\video_workflows\render.py --preset pixel .\video_workflows\stories\wankel.json --draft --review --output .\renders\previews\wankel
```

Use the same pixel path for Wankel, Scotch yoke, hair clippers, oil rigs, and car engines. Existing cutaway manifests use `kind: "pixel"`, a `mechanism`, `fps`, and ordered beats with `seconds`, `speed`, and `rpm`. `--stills` selects zero-based frames. Use `--voice` for an approved recorded narration track and `--words` for corrected timings if needed. [Cutaway story files](../video_workflows/stories) · [Earlier pixel Shorts](../video_workflows/stories/shorts/README.md)

In a cutaway manifest, use a beat's `start_on` phrase to align the cut to narration. Use top-level `word_cues` for a phrase-timed label or sound accent. Preserve the total runtime and verify the mechanism's contact frame after changing the cue. [Narration timing source](../video_workflows/narration.py)

**Final export**

After preview approval, omit `--draft` and `--review`. Pass the intended upload filename with `--output`. A verified master with the same name replaces the file in `C:\clipping\The motion lab`. For example, the release filename for `ratchet.json` is `which-swing-turns-the-bolt.mp4`.

Both commands check frame count and full decode before saving. Shorts deliver **1080 × 1920, 30 fps, H.264, and 48 kHz stereo AAC**. Review at playback speed with sound and muted. Check first frame, first result, cutaway, variable change, and replay against the script. Export and review English `.srt` captions against the final narration.

## Publishing and measurement

For every video, add an entry to [YouTube Publishing.md](</C:/clipping/The motion lab/YouTube Publishing.md>) with the MP4, title, copy-ready description and hashtags, cover timestamp, timed English captions for narration, source and sound credits, and the editorial score. Use the saved Motion LAB upload settings in that file. Record the public URL and release time after upload.

Make the upload title a readable question or result about the test. Put the hashtags in the description.

### Editorial virality score

Score out of 100 before release. Use one sentence of evidence for the number.

| Hook | Escalation | Payoff | Freshness | Evidence |
| ---: | ---: | ---: | ---: | ---: |
| **25** · Can someone predict the result in the first second? | **20** · Does the changed condition renew the question? | **20** · Can someone see the answer in the replay? | **20** · Does the execution add a distinctive test or view? | **15** · Is there a close benchmark or relevant channel data? |

### First YouTube benchmark

In the supplied first-23-hour comparison, Bottle Race led the ten Shorts at **59.4% Stayed to watch**. The original test target was **above 60%**. Use the [jet-bridge retention reference](the-motion-lab-production-workflow.md#jet-bridge-retention-reference) for new openings. Check average percentage viewed and retention at the payoff alongside it.

The supplied Bottle Race Studio screenshot on **20 November 2026** showed **253 engaged views**, **53.4% stayed to watch**, **46.6% swiped away**, and **13 seconds average view duration** for the published **26-second** version. Its local master is **25 seconds**. The retention curve was processing at the time.

Log **Shown in feed**, **Stayed to watch**, **Engaged views**, average view duration, and retention at the reveal and replay at **24 hours** and **seven days**. Compare similar runtimes at the same post age. With few feed shows, the edit has limited data. When viewers swipe right away, revisit the first frame and question. When they watch the opening and leave before the demonstration, advance the first result. [YouTube Shorts analytics](https://support.google.com/youtube/answer/12942217?co=YOUTUBE._YTVideoType%3Dshorts&hl=en)

## Candidate episode · Which Paper Bridge Holds?

**Hook #39.** “Two sheets. Same weight. Which one holds?” Open on identical supports and matching stacks of weights above a flat sheet and a folded sheet.

1. Lower one identical weight onto the center of both bridges. Keep paper stock, sheet size, span, and load placement the same.
2. Cut to the side view. Show the flat sheet bending and the deeper accordion profile. Use a single highlighted cross-section to show where the shape changes.
3. Return to the opening angle. Add weights in matching steps and hold on the first visible failure. Use the counts from a real bench test in the animation.

Alternate opening for the animatic, **#22.** “Can folding the same sheet make it hold more?” Show the fold before replaying the exact same load. Give the weight contact a hard tap and the buckle a short crumple. [Australian National University paper-bridge experiment](https://science.anu.edu.au/engagement/science-lab-experiments-home-school/paper-bridge-challenge-science-strong-shapes)
