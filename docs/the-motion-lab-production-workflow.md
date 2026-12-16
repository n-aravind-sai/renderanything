# The Motion LAB master production workflow

Start Motion LAB work with the [standing production direction](../direction.md) and apply the relevant checks at each stage.

[ComfyUI, Three.js, and Raea](the-motion-lab-raea-production-workflow.md) is the default for new video production after script lock. These shared stages cover new episodes and revisions. For existing cuts, carry forward the approved character treatment and use the original production guide.

The trial period is complete. Develop and release one high-quality Motion LAB Short at a time. Use the trial's strongest and weakest Shorts to choose the next subject and improve the opening, reveal, and payoff. Review those examples at comparable upload ages and use the available retention evidence to identify which moments held or lost viewers.

## Mandatory production and release checks

Apply these checks to new episodes and revisions prepared for release, in every production format. Record the evidence in the episode brief or publishing handoff at the stated stage. Resolve failures before advancing. If a revision needs a change to approved narration or on-screen actions, get approval for that change before production.

| Stage | Required evidence |
| --- | --- |
| Pitch, before scoring | Anchor the pitch in a witness/human stakes scenario or undeniable mechanical contradiction (`0–3 s`), state naive intuition (`But...`), the hidden engineered fix (`So...`), and the visible result. Check the nearest existing coverage (`@zackdfilms`, `@bru3D`, `@Animagraffs`) and published channel episodes. Reject textbook explanations and predictable payoffs. Cite a documented real-world example. [Lead tests](the-motion-lab-editorial-direction.md#find-leads-in-real-machines) |
| Script lock and muted moving preview | For a Short, show recognizable witness stakes or a visual contradiction within the first two seconds muted at phone size. Open the narration with a **tense second-person scenario + contradiction statement** (*"If you..., yet..."*) or a **direct spoken question** (`?`) locked to what is on screen. Save the hidden mechanism and full payoff for later beats. Reject definition-first intros and quiz openings. |
| Fast pre-flight stills (**Hard Human Look Gate**) | Run `three_pipeline.py <job> stills` after `scene`, show rendered `check_stills` images directly to the user, and record explicit user visual approval via `look_gate.py` (`look-gate.json`) BEFORE starting `preview` or `master`. |
| Story proof at script lock, moving preview, and final export | For the [default format](../direction.md#default-story-format), record each problem, visible hazard or consequence, fix, named part, and physical proof. Show how each additional fix advances the opening question. For a matched replay, record equal conditions and the spot where the result differs. Verify each result and the payoff loop on the muted phone-size preview and encoded master. Approve a different proof format with the idea when the mechanism calls for it. |
| Timed shot plan and final export | Set the runtime from the approved natural-paced narration, proof, final result, and loop. Verify the encoded duration and frame count against the approved plan and the current limits of the selected format. Secure approval for any change to approved narration or on-screen action. [YouTube Shorts eligibility](https://support.google.com/youtube/answer/15424877) |
| Publishing handoff and release | Prepare one Short for release at a time. Give it a title free of `#hashtags` and put hashtags in the description. Before making it public or scheduling it, check published and scheduled Motion LAB videos. Leave **more than 10 minutes** between public release times. Record the slot with its time zone when scheduled. |

## YouTube skills by task

Open the relevant project-local `SKILL.md` when its task and inputs fit the current work. Use its checks with the Motion LAB opening, runtime, approval, and release requirements above.

| Skill | When to use it |
| --- | --- |
| [yt-viral](../.agents/skills/yt-viral/SKILL.md) | Compare public reference videos against their own channel's typical results when enough comparable uploads are available. Review the actual footage for the opening, turning point, and payoff. |
| [yt-audit](../.agents/skills/yt-audit/SKILL.md) | Review the channel or a set of public uploads for recurring issues in their openings and packaging. |
| [yt-plan](../.agents/skills/yt-plan/SKILL.md) | Plan a requested release calendar around the channel's capacity to produce and release one Short at a time. |
| [yt-script](../.agents/skills/yt-script/SKILL.md) | Compare hook wording and draft narration once the episode premise and format are approved. Choose the hook with the clearest matching visible action. |
| [yt-shorts](../.agents/skills/yt-shorts/SKILL.md) | Find standalone beats in an existing longer video. For an original Short, apply the standalone hook, payoff, and loop checks. |
| [yt-edit](../.agents/skills/yt-edit/SKILL.md) | Build a timecoded cut list when an existing recording and transcript need an edit. Use the approved timing and shot actions as constraints. |
| [yt-package](../.agents/skills/yt-package/SKILL.md) | Review the title and cover together during the publishing handoff. |
| [yt-seo](../.agents/skills/yt-seo/SKILL.md) | Draft or revise the description and search metadata for a publishing handoff. Keep hashtags in the description. |
| [yt-chapters](../.agents/skills/yt-chapters/SKILL.md) | Build chapter timestamps for a long-form cut using its timed transcript. |
| [yt-comment](../.agents/skills/yt-comment/SKILL.md) | Draft an episode-specific pinned question or requested replies to available comments. |
| [yt-retention](../.agents/skills/yt-retention/SKILL.md) | Analyze an available YouTube Studio retention export. Match drops and replays to the opening, reveal, and payoff timestamps, then compare with the channel's Shorts reference. |

## 1. Confirm the story

- **DO NOT ASSUME.** Ask before deciding an unclear creative requirement. In revisions, identify the approved narration, staging, and format carried forward.
- Watch online references before production. Record how each establishes the opening, advances the action, introduces the turning point, and proves the payoff. Verify the engineering with primary sources and develop original staging.
- Use the [master idea-finding prompt](the-motion-lab-idea-finding-prompt.md) for new Short pitches and [Motion LAB editorial direction](the-motion-lab-editorial-direction.md) for script and picture review. Carry the same visible promise from pitch through the final proof.
- Compare original concepts for the next Short. Score drawability, visible failure-to-fix, current interest, and evergreen reuse. Require at least 7/10. Advance one concept to idea and format approval, then get separate approval of its exact narration and on-screen actions. Repeat script approval for material revisions.
- **Require high-stakes viewer involvement or unmistakable oddity before scoring.** Start from a scenario where a relatable person/viewer would fear failure (*"looks like a crash, jam, flood, or shred"*) or witness an immediate physical paradox, then connect cleanly into the mechanical reveal (`But -> So`). Write down the scenario/question, likely naive guess, hidden contact, and matched proof clue. Reject familiar explanations and pitches whose guessed answer already gives away the payoff. Give the decisive contact or motion its own readable close-up and prove the result under a comparable condition.
- **Verify a real-world example before scoring.** Cite a source that documents the model, site, or use and verifies the physical action. Search worldwide for the clearest evidence. The power-line damper in Council Bluffs, Iowa, shows how a field example can establish an evergreen clue. [Iowa PBS field example](https://www.iowapbs.org/education/initiatives/iowasciencephenomena/12510/stockbridge-dampers)
- Use the [default story format](../direction.md#default-story-format) for new episodes. A character's choice may set up the same test when it is essential to the story. For revisions, carry forward the approved story structure, including the historical Mode A or Mode B format where applicable. Approve the 16:9 chapter plan separately.

## 2. Lock voice and shot timing

- Start in urgent action or witness POV. Within the first two seconds of a Short, make the recognizable scenario and threat/contradiction readable muted at phone size. Begin either a tense scenario contradiction statement or direct opening question right over that action. Compare two distinct opening angles before script approval. Verify in the muted moving proof before polishing the set. [Jet-bridge retention reference](#jet-bridge-retention-reference)
- Lock the natural-paced narration before timing the picture. Trim excess silence at scene boundaries and keep spoken phrases at their recorded pace. Budget each distinct fix, the final proof, and the loop before animating. If the user set an exact runtime, resolve any timing mismatch before animating.
- Set cuts, camera moves, mechanism cues, and Foley against the final spoken take. Generate captions from that same take. When an approved revision adds one line, preserve the rest of the narration and verify the insertion in the playback and captions. Give deliberate holds a visible action or a result the viewer needs time to read.
- Keep one shot plan with the narration phrase, time or frames, focal part, camera move, mechanism state, actor gesture, and sound contact. Record what sets each scene’s look, including the environment, sources of light, and the action that triggers an effect. For a roughly 26-second direct explainer, use 0–2 seconds for the visual hook, roughly 2–19 for the causal chain, and roughly 19–26 for proof as a planning reference. Let the approved speech and the action set the actual length. Record the final watch cue, what visibly changes, and how that shot joins the opening.

## 3. Direct the picture and characters

- Establish the whole machine in its real setting before the full mechanism reveal. The opening can stay tight on the strange action if viewers can recognize the machine at phone size. Use dimensioned references to size props, people, and fixtures against a shared scale. Check handheld props against the character’s grip and the receiving fixture in the wide shot and at contact. For vehicles, compare the side and end profiles with reference drawings, then inspect both ends and the underframe from the opening and closing camera angles.
- Use the [approved Electric Toothbrush cut](</C:/clipping/The motion lab/how-an-electric-toothbrush-works-long-form-xray-reveal.mp4>) for **wide exterior → aligned whole-object X-ray → close-up on the active part → pullback to proof**. Match housing and internals in position, scale, and motion. Pan along a physical path or orbit around a registered landmark when the angle reveals information. Use the [Cone Rolls Uphill cut](</C:/clipping/The motion lab/cone-rolls-uphill.mp4>) for continuous camera motion and [Bottle Race](</C:/clipping/The motion lab/bottle-race.mp4>) for a same-input comparison.
- Treat `assets/models/` and `deliverables/motion-lab-field-technician/field-technician.blend` strictly as **proportion, look, and rig references only — never drop raw unmodified library packs straight into new 3D cuts.** Build or custom-modify bespoke rigged characters (witnesses, passengers, drivers, workers, 1st-person hands/props) tailored per episode in Blender or Three.js. Test silhouette, eyeline, posture, and physical contact from the intended camera. For existing cuts with approved Canvas 2D or existing approved cast, preserve continuity on revisions.
- Animate silent acting with anticipation, weight transfer, contact, and recovery. Keep feet planted through a reach, preserve limb lengths, anchor hands to the prop during contact, and let reactions travel through eyes, head, shoulders, and posture. Anchor the neck between the head and collar and inspect it at the closest camera crop and through each head turn. Use eased movement on the full frame clock and a deliberate hold when the reaction needs time to read.
- Show the one changed part fitted in the established setting. Keep a landmark visible through the push-in and aligned X-ray so the viewer can track the same machine. Stage the input, the failure, the moving part, and the result as distinct visible changes in the same setup. Replay the same input with the same camera and landmark so the feature under test accounts for the difference. Keep the landmark and mechanism state continuous when changing views. Give the result time to read before fading the cutaway or pulling back. Slow mechanism motion and its local sound together when detail needs time, then restore speed for the full-system result.

## 4. Preview, mix, and deliver

- Review a moving preview at phone size before the full render. Check the opening, the complete exterior-to-X-ray move, and the payoff with sound off. Step through the closest face turn, planted foot, and prop contact to verify anatomy and anchors throughout the motion.
- Play the encoded Short at normal speed and listen across every scene boundary for dragged or jumbled speech and unexplained gaps. Check that the watch cue names a spot the viewer can already see, then hold through the full result. Play the last two seconds directly into the first two, muted and with sound. Match a location, landmark, or motion across the join and verify Foley sync and narration intelligibility.
- Render captions and mechanism labels in antialiased type at delivery resolution. Keep short timed captions within the safe area and give mechanism labels their own space. Time a short part label to the moment its action is visible. If an accent helps mark a reveal or label, sync it to that frame and keep it below the narration and contact Foley. Verify legibility and separation on the encoded Short at phone size, especially when labels and captions coincide during a camera move.
- For Shorts, deliver 1080 × 1920 at 30 fps, H.264 video, and 48 kHz stereo AAC. Verify encoded runtime, frame count, full decode, audio sync, −14 LUFS ±1, and true peak no higher than −1 dBTP. Keep the current master in the delivery folder, the cover in `thumbnails`, and the English `.srt` in `captions`. Record the title, description with hashtags, asset links, cover timestamp, credits, editorial score, and open review notes in the existing shared [YouTube Publishing.md](</C:/clipping/The motion lab/YouTube Publishing.md>). Check release spacing before releasing when requested.
- Include one short, copy-ready pinned-comment question for each new Short. Ask about a detail viewers may have noticed or an adjacent mechanism they want explained. Use the description or comment to reinforce the channel’s focus on hidden engineering in everyday places. Keep the final video beat for the visual proof, and post and pin the comment after release when authorized.

Use the [ComfyUI, Three.js, and Raea workflow](the-motion-lab-raea-production-workflow.md) for new cel-shaded 3D. Use the [Blender workflow](the-motion-lab-3d-production-workflow.md) for Blender asset preparation, Canvas compositing, and Blender revisions. Use [Pixel Cutaway](the-motion-lab-pixel-cutaway-workflow.md) and [vNext](the-motion-labs-vnext-workflow.md) for existing cuts in those formats. The [original local workflow](the-motion-lab-master.md) records earlier examples and commands.

### Build and review the thumbnail

- Match the approved format. Use 9:16 for Shorts and 16:9 for landscape videos. Start with the frame where the machine and its surprising motion or decisive contact read most clearly. Record that frame or timestamp so the cover can be reproduced.
- When the finished frame makes the subject or the key part too small, use the episode's own wide and detail frames as references for a dedicated thumbnail, including an ImageGen pass when useful. Carry forward the approved machine, setting, cast, and mechanism state. Keep the relationship between the visible parts accurate. In the ski-lift cover, the chair hangs from the station track while the unbroken cable passes clear of the open grip.
- Check the cover at about 320 pixels on its long edge. The machine and the unusual detail should read at a glance. If text helps convey the question, keep it short and clear of the mechanism. Export PNG or JPEG in the approved aspect ratio. Save a new variant alongside the existing cover and link it in the episode's publishing entry. For a generated variant, record the source frames as references.

## 5. Review Shorts performance

- When a cut is dropped from release, record the reason, when known, and the check it changes in the [deleted-cut review](the-motion-lab-deleted-cuts.md).
- Compare similar Shorts over the same time since release, using the first 24 hours or the first seven days when data is available. Record views, engaged views, Stayed to Watch, average percentage viewed, retention at the reveal and payoff, and Shorts-feed share. Record likes, viewer comments, and net subscribers per 1,000 views, plus when the comment was pinned. YouTube calculates average percentage viewed among viewers who stayed past the initial seconds. Use it with the retention curve and other available data when assessing completion and possible replays. [YouTube Shorts metrics](https://support.google.com/youtube/answer/12220281) · [Studio Advanced Mode](https://support.google.com/youtube/answer/9717005)
- Use Stayed to Watch to test the opening and the retention curve to see where viewers leave. Compare both U.S. views and their share of the total when testing U.S.-oriented topics.

### Jet-bridge retention reference

The channel’s supplied Studio snapshot reported 15,410 views, 8,244 engaged views, 13.9× the channel median, 73.8% Stayed to Watch, and 95.5% average percentage viewed. Retention was 84–95% from seconds 8–19 and 68.6% at the end. The Short had 70 likes, zero comments, and six net subscribers, or 4.54 likes and 0.39 net subscribers per 1,000 views. Carry these as one episode’s benchmark and compare future Shorts at equal upload ages. [Studio snapshot reference](https://studio.youtube.com/video/HH4KeYRjb8g)

In the local 25.73-second cut, the nose and fixed height line make the rise visible as the opening question starts. The cut follows bags coming off, the strut extending, the rubber wheel rolling, and the bridge lifting. The final cue, “Watch the two floor edges,” begins at about 0:19.8. The viewer sees the plane rise first and the bridge follow until the edges align. Use the structure for new topics and give each episode its own visible evidence. [Local jet-bridge master](</C:/clipping/The motion lab/why-a-parked-plane-makes-the-jet-bridge-move.mp4>)

**Jet-bridge comment draft**

> The plane was parked, but the jet bridge still had to follow it. What else have you noticed moving around a parked plane?

## First workflow pilot (historical)

[Why the Water Pressure Rises When You Close the Tap](../renders/previews/motion-labs-vnext/water-pressure-clear-text/preview.mp4) demonstrates the 44.23-second voice-first revision, inked Canvas 2D technicians, full-resolution text, and a registered in-room valve reveal. The narrator introduces the regulator while the original pipe remains on screen. The installed valve appears in that pipe, and the picture and Foley follow the spoken action cues. [Technical checks](../renders/previews/motion-labs-vnext/water-pressure-clear-text/qa.json)
