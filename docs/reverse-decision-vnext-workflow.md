# Reverse Decision · vNext workflow

**Default for new Reverse Decision Shorts.** Use vNext for the frame grid, picture direction, motion-synced score, and delivery. For repairs, follow the existing cut's approved timing and consult the [original local workflow](reverse-decision-crew-brief.md).

## Plan and direct the Short

- Start with one immediately readable danger, a disproportionate cartoon fail, and a different choice that visibly changes the outcome. Use original fictional game logic or absurd escalation. A seasonal or game trend is optional if the premise reads on mute. For any real near-miss, verify the facts and establish the stakes visually.
- Carry forward the [crew approval and script lock](video-crew.md#choose-and-approve-the-idea). Score frame-one clarity, fail clarity, changed choice and payoff, and loop from 0 to 2.5 each. Pitch ideas that reach 7/10. Compare two muted openings at phone size with the same payoff.
- Board the opening pose, contact, visible consequence, peak fail, four descending rewind poses, changed choice, cat action, and closing image. Track the hand and prop through contact. Keep a visible cuff, clear grip, and single nose and eye placement through turns.
- Give the black cat a readable action in every Short. It can cause the first fail or sabotage the retry in the last 1.5 seconds. Show what the paw touches and what changes. Match the opening framing and primary motion at the loop cut.

### Pitch the visual reversal

Pick one prop or contact point the viewer can follow through both attempts. Start with the choice in frame one. Let the wrong move produce a visible consequence, then keep the same prop recognizable through quick-load so the viewer can see what the retry changes.

Use these references for staging and pacing. Create an original setup, action, art, and payoff for each pitch.

| Reference | What to use |
| --- | --- |
| **The Paint Explainer** | Give each beat one dominant drawing or action. Simplify the background when the hand, prop, or reaction needs to read immediately. [Philosophy video](https://www.youtube.com/watch?v=9D-4IT4OLoM) · [Science video](https://www.youtube.com/watch?v=FtYSOOpYjJw) |
| **STORY EXPLAINER** | Show the action, isolate the hidden detail, and let the next attempt make that detail matter. Keep the detail visible across quick-load. [Rope Loop Illusion](https://www.youtube.com/watch?v=x1L1JEQIqV8) |
| **Goonimation** | Use a concrete object with a visible change, like the coaster track, to focus a short gag. Treat the view-count gap between the coaster and sleep Shorts as a pitch signal. [Coaster](https://www.youtube.com/watch?v=kEpU3n88Lgc) · [Sleep](https://www.youtube.com/watch?v=EjO4oyGEhqk) |
| **Ricks Clips and the railroad variants** | Make the first choice look plausible until a visible condition makes it backfire. The Real flex and Laksh examples share opening footage with Ricks Clips. Use the reversal structure for an original gag with our own characters and assets. [Ricks Clips](https://www.youtube.com/watch?v=7xS87iActkU) · [Real flex](https://www.youtube.com/watch?v=Bbj4av1wsPg) · [Laksh Tarsariya Official](https://www.youtube.com/watch?v=54FmbTF7Qi8) |

#### Three-frame mute check

For each pitch, make three rough thumbnails as evidence for the existing fail and payoff scores. Save the full storyboard for the approved episode.

1. **Wrong contact.** Show what the character touches or does and the condition that makes it fail.
2. **Changed contact after quick-load.** Keep the prop or contact point recognizable and make the changed choice visible.
3. **Proof of the new outcome.** Show the physical result that follows from the change. If the cat undoes the fix, make the paw contact and its consequence clear in the next beat.

Look at the three frames in order at phone size, with sound off and the pitch text out of view. Ask what the character did differently and why the result changed. If the answer depends on the pitch or sound, revise the staging. After approval, carry the three moments into the storyboard, mark the exact rendered contact frames, and repeat the check on the muted preview before locking the score and Foley.

In the Blender proof, the button goes down with the lid off and the mixture erupts. On retry the lid seats before the button goes down, and the mixture stays inside. The cat then swipes the same lid. [Blender proof](../renders/previews/reverse-decision-vnext/blender-motion-audio/blender-motion-audio.mp4)

## Lock the frame grid

Use 18 seconds as the starting cut and keep the episode within 16–22 seconds. Number frames from zero at 30 fps. Episode-specific fail and retry cuts may change with the storyboard. The quick-load always occupies 45 frames.

| Default frames | Time | What to show |
| --- | --- | --- |
| 0–59 | 0–2 s | The character is already at the decision. Show the risky prop and immediate danger on frame 0. |
| 60–269 | 2–9 s | Show contact and its absurd consequence right away. Drop the HP bar to empty. |
| 270–281 | 9–9.4 s | Freeze the authored peak fail. Flash a red border over the empty health HUD and cue the death sound. |
| 282–299 | 9.4–10 s | Step backward through four selected story poses with VHS scanlines, RGB split, a `RETRY` flash, and a cassette zip. Pick the source poses to give the reset a roughly 5× feel. |
| 300–314 | 10–10.5 s | Clear the effect, restore full health, and land cleanly on the opening decision pose with a ding. |
| 315–539 | 10.5–18 s | Show the smarter or sneakier choice and its outcome. Make the cat beat read on mute. Align the end with frame 0. |

## Render and review locally

- Reuse the inked character art, pixel sets and [SFX Kit](../sfx-kit/GUIDE.md). Compose on a **360 × 640** grid and upscale 3× with nearest-neighbor sampling. Step character motion around 10–12 fps on the 30 fps timeline and pin authored contact frames.
- Keep the protagonist, danger prop, cat, and critical HUD inside **x 16–295 and y 70–475** on the native canvas. Keep **x 298–359** and **y 490–639** clear of story information. Use game symbols and an HP bar. Cap on-screen copy at three words total.
- Check the opening and final-to-first cut at phone size on mute. Inspect the frame before, on, and after hand and paw contacts. For the default cut, inspect frames 59/60, 269/270, 281/282, 299/300, 314/315, and 539/0. Verify H.264, 1080 × 1920, 30 fps, stereo 48 kHz AAC, the authored frame count, and a full decode. The local master targets −14 LUFS ±1 and a true peak at or below −1 dBTP.

### Score the movement

Mark the wind-up, exact contact, and visible follow-through during storyboarding. Use the first rendered frame of each action as the reference when the character animation is stepped. Let those marks determine the rhythm of the melody and Foley. Give environmental sounds their physical timing and put a percussion hit or musical accent on the decisions and consequences that carry the story.

| Technique | Application to Reverse Decision |
| --- | --- |
| **Hit the action on the beat.** Tango Gameworks timed the finish of attacks with a lead-in to a beat in *Hi-Fi Rush*. Epic's Sound Notifies tie Foley to animation keys. | Put the accents on the rendered button press, splash, seating the lid, and paw strike. Place a softer cue on the reach and leave a little space before the payoff. [Tango Gameworks interview](https://www.unrealengine.com/developer-interviews/hi-fi-rush-was-inspired-by-shaun-of-the-dead-and-futurama?lang=en-US) · [Epic's Animation Notifies](https://dev.epicgames.com/documentation/en-us/unreal-engine/animation-notifies-in-unreal-engine) |
| **Change the phrase with the scene.** Wwise cues can trigger short accents and transitions. Crystal Dynamics used percussion that changes with the action in *Rise of the Tomb Raider*. | Use a rising phrase for the reach, a bass drop for failure, four short reverse accents, and a brighter answer to the opening motif after the reset. Use the same pitches across episodes where they help viewers recognize the reset. [Audiokinetic's Wwise project guide](https://www.audiokinetic.com/download/documents/WwiseProjectAdventure_en.pdf) · [Crystal Dynamics' GDC session](https://www.gdcvault.com/play/1023215/Real-time-Procedural-Percussion-Scoring) |
| **Give sustained motion its own sound.** FMOD's vehicle tutorial varies the sound with engine speed. | Plot a pitch curve through visible startup, strain, and stop. The failed blender flares and stalls. With the lid seated, its pitch rises and settles. For new scenes, use the same motion curve for picture and sound where it is available. [FMOD integration tutorial](https://www.fmod.com/docs/unity/integration-tutorial.html) |
| **Vary the texture.** Erik Aadahl describes using cloth and material Foley to give animated characters personality. FMOD's event tools support several sounds for one trigger. | Use a soft cloth lift, hard plastic click, wet splat, and a light paw scrape. When a material repeats, vary pitch, speed, pan, and level with the force and direction of the movement. Anchor the sample to its catalog sync point, including after a speed change. [Erik Aadahl interview](https://designingsound.org/2010/03/16/erik-aadahl-special-animation-sound-design-exclusive-interview/) · [FMOD event authoring](https://www.fmod.com/docs/2.04/studio/authoring-events.html) |
| **Control which sound leads.** Randy Thom describes transferring attention between the score and effects in a scene. | Start key effects around −8 to −12 dBFS before mastering, with supporting details lower. Let each big hit own the moment and leave room for a quarter-second rest before the punchline. Keep the last cue within 0.05 s of the end. Compare the two mixes at matched volume, check the small-speaker transients in mono, and listen across the loop. [Randy Thom interview](https://designingsound.org/2013/03/05/collaborating-with-the-music-team-an-interview-with-randy-thom/) |

The Blender proof uses dialogue-free synthesized notes and local SFX Kit material. The four rewind accents come from the actual pose changes in the rendered timeline.

| Frames | What drives the sound |
| --- | --- |
| 0, 43–60 | Warning motif, cloth as the hand reaches, faster accents into the button click |
| 65, 78, 84, 92, 100 | Splash, loss sound, two differently pitched droplets, and the motor stopping |
| 270, 282/287/291/296, 300 | Power-down on the freeze, one accent per rewind pose, and a bell on refill |
| 365, 392–458 | Lid seats on a hollow click and the safer motor rises into a steadier pitch |
| 517, 522, 533, 539 | Silence opens into the swipe, lid clack, paw landing, and closing tap |

### Run the workflow proof

Run from the workspace root with the existing Python dependencies, Chrome, and FFmpeg.

```powershell
python -B .\video_workflows\reverse_decision_vnext.py
```

The command renders the Blender scene with the new score and writes the MP4, contact sheet, and verification record to `renders/previews/reverse-decision-vnext/blender-motion-audio`. The renderer checks that the clean refill, retry entry, and closing frame match the opening before encoding. Use `--output` for an alternate preview folder.

For an audio-only comparison, use `--picture` with the exact locked Blender cut. FFmpeg copies the picture track and replaces the audio.

```powershell
python -B .\video_workflows\reverse_decision_vnext.py --picture .\renders\previews\reverse-decision-vnext\blender-proof\blender-proof.mp4
```

[Motion-synced mix](../renders/previews/reverse-decision-vnext/blender-motion-audio/blender-motion-audio.mp4) · [Previous mix on the same picture](../renders/previews/reverse-decision-vnext/blender-proof/blender-proof.mp4) · [Numbered picture review](../renders/previews/reverse-decision-vnext/blender-proof/contact-review.png)

For an approved episode, set its action cues in the [picture timeline](../video_workflows/reverse_decision_vnext.py) and pass the Foley, score notes, and any sustained motion curves to the [audio renderer](../video_workflows/reverse_decision_vnext_audio.py).

## Publishing and measurement

The attachment proposes *Falling Elevator*, *The Unlabeled Red Button*, *10 Million Scoville Drop*, *Bear Encounter*, and *Reply All Boss Meme* for **Season 1: Wrong Choice**. Treat them as pitch candidates. Keep elevator and bear gags in fictional game logic and use distinct HUD symbols within the copy limit. Choose and approve each premise before production.

For an authorized release, prepare the same clean MP4 for Shorts and Reels and save the title, description, hashtags, cover, cat beat, sound credits, editorial score, and publishing dates in the [publishing log](</C:/clipping/One decision/One decision - Publishing.md>). Cap the trial at two Shorts per week and roughly 20% of production time. Compare Shorts at similar ages and review the sprint 72 hours after Short 5. The attachment's scale targets are 70% viewed, at least 95% average percentage viewed, and at least one Short above 10,000 views. If all five stall near 1,000–2,000 views with under 65% viewed, pause the slate. Review mixed results before choosing a next batch.
