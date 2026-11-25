# Video CREW

One Codex crew serves both channels. For new Motion LAB episodes, follow the [3D production workflow](the-motion-lab-3d-production-workflow.md) and the shared [master production workflow](the-motion-lab-production-workflow.md). For a revision, use the existing cut’s approved format. The [Pixel Cutaway guide](the-motion-lab-pixel-cutaway-workflow.md) and its [legacy render commands](the-motion-lab-pixel-cutaway-legacy.md) support existing cuts in that format.

For new Reverse Decision Shorts, use the [vNext workflow](reverse-decision-vnext-workflow.md) for creative direction, timing, motion-synced sound, and delivery. For repairs, follow the existing cut's approved format. The [original local workflow](reverse-decision-crew-brief.md) documents the earlier cuts. Verify dated examples, claims, and projections before using them.

The setup adapts the guide's department ownership, short previews, and blind visual review to the existing local render workflows. The picture director also owns color, and the animator also handles character poses and export checks. [The CREW Setup](</C:/Users/aravi/Desktop/CREW-guide.pdf>)

Open a chat in this workspace and use `$video-crew` with the channel and deliverable. Include the title of an existing episode. GPT-6.2 Sol with medium reasoning is a practical starting point for routine work in the model picker. Reserve Astra or higher reasoning for difficult directing or technical decisions. [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)

## Choose the scope first

| Request | Default path |
| --- | --- |
| Explain or review an existing episode | Main agent. Read the manifest or relevant shot notes. Use existing frames and audio where possible. |
| Fix one part of an existing cut | Main agent. Inspect the affected frames or cue and make the smallest edit. Reuse approved picture, voice, or stems where applicable. Check the affected beat and its adjacent cut. |
| Pitch or produce a new episode | Main agent. Follow the channel's default workflow and read the blueprint sections relevant to the requested stage. Carry forward the approved concept, source links, score, script, and shot plan as each becomes available. |
| Explicit specialist request or full crew run | Assign one owner per deliverable and pass only the relevant brief, files, and numbered preview frames. Start each role when its stage is ready and have the main agent use its result. |

Read the sections needed for the current stage. Reopen evidence or run another preview when a change or unresolved question calls for it. Use compact contact sheets and tool summaries for review, with a closer look around a specific fault. A draft or review request ends with the requested preview. A requested final export still gets the full delivery checks.

## Crew roles

| Role | Model | Output |
| --- | --- | --- |
| [Showrunner](../.codex/agents/video_showrunner.toml) | GPT-6.2 Astra | Idea recommendation, user approval, episode brief, and revision priority |
| [Researcher and hook writer](../.codex/agents/video_researcher.toml) | GPT-6.2 Sol | Trend evidence, three original ideas, two visual openings for the approved idea, and timed beats |
| [Picture and color director](../.codex/agents/video_picture_director.toml) | GPT-6.1 Terra | Shot plan, staging, color, and character continuity |
| [Animator and render integrator](../.codex/agents/video_animator_integrator.toml) | GPT-6.2 Sol | Local previews, animation, and verified export |
| [Sound designer](../.codex/agents/video_sound_designer.toml) | GPT-6.2 Sol | Frame-timed cue sheet, recorded or generated voice when needed, and final mix |
| [Blind visual reviewer](../.codex/agents/video_blind_reviewer.toml) | GPT-6.1 Terra | What the rendered opening promises, what the payoff shows, and one fix |

## Channel concept guardrails

Apply these **pass/fail checks before the 7/10 score**. A trending topic, strong hook, or high score cannot compensate for a failed channel identity check.

| Channel | Must remain true in the idea, script, and finished cut | Reject if the video becomes |
| --- | --- | --- |
| **The Motion Labs** | One accurate physical mechanism or engineering design that can be animated and understood on a phone. Show a recognizable opening in motion, a visible explanation of the cause, and a real-world engineering payoff. The trend only opens the door to that mechanism. | A tech-news recap, product review, general trivia quiz, unrelated pop-culture recap, or spectacle with no correct physical explanation. |
| **Reverse Decision** | Fictional shortcut, immediate retro-game fail, 45-frame VHS quick-load, and a changed choice that leads to a twist and loop. Inked characters over pixel art, with the black cat in every episode. | Exposition before danger, history narration, or a payoff with no visible connection to the choice. |

Write **concept fit: PASS/FAIL** and one sentence of visual evidence in each pitch and episode brief. If it fails, reject or rewrite the candidate before scoring it. Recheck at script lock and final review; if a rewrite changes the approved premise or payoff, obtain the user's approval for that change.

## Choose and approve the idea

1. Run the selected blueprint's trend radar when starting a new batch. Reuse the batch's dated findings for pitches on the same topic and refresh entries that no longer support the pitch or fall outside its trend window. **Motion Labs:** check recent YouTube Studio STEM/how-it-works outliers, then engineering and science feeds, then current auto, energy, aerospace, gaming-physics, and seasonal spikes. **Reverse Decision:** check recent comedy Shorts for visual choices, disproportionate fails, and loop endings. If private Studio data is unavailable, say so and use public evidence. Verify any dated example before citing it as a current trend.
2. Search broadly before narrowing: aim for **five** drawable trend candidates for Motion Labs; for Reverse Decision look for recognizable situations that can support original fictional gags. Choose one blueprint bridge mode per candidate. Motion Labs uses direct mechanism, pop-culture physics, or a short topical wrapper on evergreen engineering. Reverse Decision can borrow a relatable setup or pacing reference from a trend. Record the trend source, date, observed search or outlier signal, bridge mode, timeless core, and a possible long-form bucket. Filter out topics disallowed by the selected blueprint.
3. For each viral Short used as an idea reference, list its link, publication date, visible performance signal relative to upload age, and **format**. Describe the format through the opening, sequence of beats, payoff, and loop or ending. Include approximate timing when observed. If the video itself cannot be viewed, label the format unverified and do not invent unseen beats from its title or thumbnail. Use the format as a pacing or staging reference, not a copied script or scene.
4. Apply the [channel concept guardrails](#channel-concept-guardrails) first. Then score each passing candidate **0–2.5 on each of the selected blueprint's four gates**, with a minimum **7/10** and no automatic disqualifier. Motion Labs gates are deterministic drawability, a visible failure-to-fix contrast, current interest, and evergreen reuse. Reverse Decision gates are frame-one clarity, instant-fail readability, the changed choice and payoff, and the loop.
5. Pitch the **top three distinct original ideas** with concept-fit PASS, its one-sentence evidence, trend evidence, and four-part score visible. Give each a working title, trend bridge or evergreen rationale, first visible action, payoff, long-form bucket, and the observed format element that helps it. A Motion Labs pitch needs a drawable mechanism, a moving opening, and a visible proof of the payoff. A Reverse Decision pitch needs a frame-one hazard, an instant fail, the alternate choice, the cat beat, and a final image that loops. Use the [three-frame mute check](reverse-decision-vnext-workflow.md#three-frame-mute-check) to confirm the wrong contact, changed contact, and visible result before pitching. The showrunner recommends one.
6. Ask the user which idea to make and end the pitch there. Continue once the user explicitly confirms the specific premise and video format. A clear selection such as “Go ahead with idea 2” counts when that pitch includes the format. Wait to script, develop the full storyboard, generate production assets, or render previews or masters until the idea is confirmed. For Motion Labs, a generic production request authorizes pitching. A new long-form adaptation of an approved Short is a separate video and requires confirmation. Carry approval forward when resuming the same approved video. A request to repair an existing cut authorizes the scoped repair. Confirm a material change to the premise or payoff before producing it.

## Select and lock the script

For The Motion Labs, send the complete narration and the on-screen actions to the user for explicit script approval after the idea and format are approved. Get approval before recording, storyboarding, animating, or rendering. For an existing cut, ask for approval of any revised script before producing it.

After idea approval, carry forward its evidence and write two opening options and one causal beat sheet. At script lock, refresh the chosen idea's trend signal if it is stale or the script depends on a current claim. Reuse verified sources and check factual claims introduced or changed by the script. Apply the [channel concept guardrails](#channel-concept-guardrails), check that the opening uses the selected bridge mode accurately, and confirm the visual payoff is achievable. Remove or rewrite any news-only line that will age poorly. For Reverse Decision, start with the [vNext 18-second grid](reverse-decision-vnext-workflow.md#lock-the-frame-grid), adapt the runtime to the approved action within 16–22 seconds, and choose the exact reset pose and final-to-first match. For Motion Labs, show the surprising behavior, reveal its cause in an aligned cutaway, and show the real-world result in that order. Record concept-fit PASS, its evidence, the final source links, selected mode, four gate scores, script hook, and long-form bucket in the episode brief. If verification changes the approved premise or payoff, return to the user for that material change before production.

## Episode handoff

1. Use the [script lock](#select-and-lock-the-script) before storyboarding. Set the audience, question or decision, and approved payoff. For a new episode, compare two three-to-five-second openings muted at phone size. Check that The Motion Labs opens on a recognizable subject already moving, then makes the cause clear in the selected layout. Check that Reverse Decision opens on a high-stakes choice or consequence and makes the premise legible in the first second. Use the same eventual payoff for both opening candidates. [Motion Labs shot direction](the-motion-lab-3d-production-workflow.md#3-build-the-3d-world-in-blender) · [Reverse Decision signature mechanic](reverse-decision-vnext-workflow.md#lock-the-frame-grid)
2. Record the chosen shots with time or frame range, focal detail, visible action, text, and contact cue in one table. For Reverse Decision, carry the [three pitch frames](reverse-decision-vnext-workflow.md#three-frame-mute-check) into the timed shot plan and recheck them on the muted preview. Track screen direction, gaze target, and head view at both ends of each turn, with one nose and clear eye placement. For The Motion Labs note the visible hook, camera target, movement through the mechanism, and real-world result.
3. For The Motion Labs, time the Kokoro narration and Whisper word timing before locking picture and Foley. For Reverse Decision, use the locked picture's contacts, pose changes, and sustained movement to time the score, Foley, and 45-frame quick-load. Use the selected workflow's mix and safe-zone targets, then measure and listen to the final output. [SFX Kit](../sfx-kit/GUIDE.md) · [Motion Labs picture and sound](the-motion-lab-pixel-cutaway-workflow.md#picture-and-sound) · [Reverse Decision sound direction](reverse-decision-vnext-workflow.md#score-the-movement)
4. Review picture and sound at full speed and rerun the [channel concept guardrails](#channel-concept-guardrails) against the actual cut. Compare key frames before, at, and after each contact or turn. A blind review receives only numbered rendered frames in a fresh context, including any text viewers see. Ask the reviewer what the opening promises, what the payoff shows, and where the action becomes unclear. Flag blank frames, continuity defects, and audio slips during the technical playback pass.
5. Prioritize the revision that makes the opening or payoff easier to read. Check the requested export for frame count, dimensions, codecs, audio sync, and full decode. Keep intermediate work under `renders/previews`. For every delivered video, add title, description, hashtags, cover frame, captions for voiced episodes, credits, and an editorial virality score to the channel output folder's publishing Markdown. [Motion LAB publishing and scoring](the-motion-lab-pixel-cutaway-workflow.md#publishing-and-measurement)

For upload copy, use a plain-language engineering question for The Motion Labs and a truthful high-stakes decision hook for Reverse Decision. Put hashtags in the description. Use the shortcut or gag for Reverse Decision’s copy. [Motion LAB publishing](the-motion-lab-pixel-cutaway-workflow.md#publishing-and-measurement) · [Reverse Decision publishing](reverse-decision-vnext-workflow.md#publishing-and-measurement)

## Production and review loop

Before changing an approved episode, name the specific shot, the expected visible result, and any uncertain assumption that affects the edit. Give the picture director a compact shot row with the frame range, focal subject, motion, cut, and sound contact. Reuse the channel palette and existing renderer. Add a new representation only when the shot requires it, such as a distinct profile head for a readable turn.

Keep shot and Foley timing on the same frame grid. Make frame sampling reproducible so the same time or frame yields the same pose during review. When the renderer supports targeted stills or review clips, inspect those before rendering the whole episode. Start with a sparse contact sheet for the opening, turns, contacts, rewind, and payoff. Inspect consecutive frames around a reported glitch. Record each defect as a timestamp, what is visible, and the owning role. [Animation skill's seekable-frame and contact-sheet examples](</C:/Users/aravi/Downloads/animation-skill/animation/SKILL.md>)

Fix the highest-impact defect in its owning source. Avoid unrelated changes and remove only code made unused by that fix. Verify the affected frames and the connected cut, then review the final export with sound. Each handoff should contain the result or blocker and the one next decision. This keeps repeated briefs and broad rerenders out of the loop. [Karpathy guidelines](</C:/Users/aravi/.agents/skills/karpathy-guidelines/SKILL.md>)

**Existing-cut directing review.** For the older Reverse Decision *One Trip* cut, prepare a short facing comparison around the door and lost key before repairing its shared face drawing. For The Motion Labs, use the ratchet's opening and repeat test as a comparison of readable focal markers. Use these references when repairing existing cuts.

### Source ownership

Assign exact paths before parallel edits. The picture director returns boards and shot notes. The animator owns scene and render code for the assigned episode. The sound designer owns the cue sheet and audio-specific source, coordinating changes inside shared files through the animator. The showrunner consolidates decisions and the integrator verifies the export. The user makes the release call.

For GPU-backed generation, verify the application is using NVIDIA and apply the current VRAM cap. Pause that job if the cap cannot be enforced, the NVIDIA device drops out, or the job switches to Ryzen. The existing procedural preview paths can run with their normal rendering settings.
