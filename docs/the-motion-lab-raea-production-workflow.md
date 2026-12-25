# The Motion LAB ComfyUI, Three.js, and Raea production workflow

Use this pipeline for new Motion LAB video production after script lock. Start with the [standing direction](../direction.md) for the story format, color roles, and sound, and the [master workflow](the-motion-lab-production-workflow.md) for idea development, creative approvals, review, and delivery. Use the [finished Vending composition](../deliverables/vending-raea/compositions/vending.tsx) as a reference for cel materials, camera easing, proof framing, captions, and the loop. Start revisions from the saved renderer and timing for the approved cut.

## 1. Lock the story and timing

- Open inside a high-stakes witness POV or on the machine's unexpected action. Make the stakes or visual contradiction readable by `0:02` with sound off at phone size. Begin the narration over the visible action with a short, tense second-person scenario that states the contradiction or a direct question. Save the hidden mechanism and full payoff for later beats. Study how `@zackdfilms` makes the danger personal and how `@bru3D` moves from failure to fix in one connected world, then stage an original opening.
- Chain causal beats through **`Naive failure ("But...") -> Engineered fix & named part ("So...")`**. Repeat only when a second problem advances the opening tension. Resolve in one continuous proof view and loop cleanly back into the witness moment.
- Use the [Motion LAB pitch rubric](the-motion-lab-idea-finding-prompt.md#return-three-pitches-and-recommend-one) before script development. Get idea and format approval, then separate approval of the exact narration and visible actions. The script checker's hook score, estimated duration and pacing warnings help refine the take. They do not score a pitch or set the runtime.
- Allow time for each consequence, the payoff and the loop. Start with [ordinary edited gaps of 0.10–0.15 seconds and purposeful reveal or comparison pauses of 0.30–0.40 seconds](../direction.md#narration-foley-and-music). With the default continuous, unsplit multi-beat take, individual `pad_after_sec` values do not insert pauses. Make any needed edits in the recording and realign the timing, words, captions and mix.
- Use one frame clock. The runner checks the locked timing before staging and rendering, then the actual encoded file. For a 9:16 Short the [YouTube Shorts limit](https://support.google.com/youtube/answer/15424877) is 180 seconds, or 5,400 frames at 30 fps. This cap does not apply to approved 16:9 cuts. Resolve any conflict with the approved runtime and get approval for changed narration or actions before animation.

## 2. Build the location and light it as one scene

- Block the camera route before detailing the set. Build foreground edges or fixtures, the machine and its work area in the middle ground, and recognizable architecture, equipment, or terrain in the background. Cover the widest view and the return into the opening. Keep props where they plausibly belong and keep travel paths and contact points clear.
- Use depth and perspective on moving shots so nearby objects pass across the frame faster than distant ones. An orthographic side view can help compare travel or clearance during proof. Anchor the machine to the floor or mount with contact shadows. Establish light direction with the location's windows, sun, or practical sources. Background motion such as a conveyor, wind, or running equipment can support the location when it stays quieter than the proof.
- Use clean cel color bands, restrained outlines and baked seamless GLSL PBR textures. Build airflow and fluid paths with 3D curved `TubeGeometry` streamlines. Use cool bounce fill to keep the environment subdued. Reserve hot amber and cyan accents for the mechanism and hazard contact points. Check outline stability, light and contrast in the runner's stills and again in motion. Use the [Pilatus reference](references/pilatus-rtx-baseline.jpg) for scale, placement and physical contact, Vending for cel shading and Short #53 (`motion-lab-737-gravel-ski`) for the 3D opening.
- Use [field-technician.blend](../deliverables/motion-lab-field-technician/field-technician.blend) and `assets/models/` only as visual, proportion, and rig references. When a new episode calls for a witness, passenger, driver, worker, or first-person POV, build or substantially modify rigged character geometry and foreground assets in Blender or Three.js for that episode's setting, wardrobe, posture, and action. Verify proportions, skinning, and contact in Raea motion. Carry the approved cast into revisions.

ComfyUI generates still backdrops and surface textures. Keep seeds, prompts, model settings, and asset manifests with the job. Put the images on fixed Three.js surfaces and check perspective, parallax, lighting, and continuity through each camera move. Assemble and animate the scene in Three.js. For assets authored in Blender, import bespoke episode GLBs and use the prototype's glTF-Transform stage where normalization is appropriate. Check rigging, scale, and contacts after import. Use one deterministic Three.js frame clock for mechanism motion, characters, camera, and light, with the Raea composition driving frame selection.

### Create the production job

Run the [Motion LAB runner](../video_workflows/motion_labs_3d/three_pipeline.py) from this repository. It loads the [bundled preparation stages](../video_workflows/motion_labs_3d/pipeline/raea_run.py) by default. Follow [Windows setup and recovery](motion-lab-windows-setup.md) for local tools, model folders, the read-only setup check, and fresh working copies of Chicago or helicopter. For those revisions retain the saved take, plates and models and resume at scene preparation after approval.

The saved [Chicago job](../renders/previews/motion-lab-chicago-ledge/job.json) illustrates the JSON fields. Keep the original unchanged. Save each episode and its source under a new work folder in `renders/`. Set `work_dir` explicitly. Relative paths in the job resolve from the job file, so `"work_dir": "."` works when the job lives inside that folder. Use `"aspect": "9:16"` and 30 fps for Shorts, or `"16:9"` for an approved landscape cut. Copy the locked narration into `beats` and set `raea.custom_tsx` to the episode's authored composition. Configure `comfy_assets` for the location and `assets` for authored Three.js modules or episode-specific GLBs. Point `glb_path` at a bespoke episode asset.

Every runner stage checks new 9:16 jobs against the finalized channel voice. Add this `voice` block to `job.json`.

```json
{
  "voice": {
    "engine": "kokoro",
    "name": "motionlab_bru",
    "speed": 1.22,
    "continuous": true,
    "continuous_split_hook": false,
    "eq": "crisp",
    "tighten": { "gap_sec": 0.11, "tail_sec": 0.06, "min_run_sec": 0.22 }
  }
}
```

Run each command separately from the repository root and stop on a nonzero exit code. For an approved revision on this workflow, append `--revision` to each runner invocation and to any standalone script check. Preserve its locked recording, timing and cast. Skip voice generation when reusing the existing take. Approved landscape jobs use the voice chosen for that cut.

```powershell
$work = 'renders/previews/my-episode'
$job = "$work/job.json"
$tools = 'video_workflows/motion_labs_3d'
$runner = "$tools/three_pipeline.py"
python -B $runner $job dry-run
python -B $runner $job voice
```

**Stop to listen.** Audition `voice.wav` and the mix directly before locking shots or rendering motion. The runner applies the new Short's crisp EQ through [channel_audio.py](../video_workflows/motion_labs_3d/channel_audio.py) when building the mix, including an audition without Foley. Preserve the take, timed Foley and separate bed. Check `timing.json`, `words.json`, `captions.srt` and `audio_master.wav` in `work_dir` against the take. Set `frame_count` in `timing.json` to the approved count and `fps` to the job rate.

Keep the source composition and assets outside the staging copy. Once the take and timing are locked, prepare the location and assets, rebuild the Raea staging copy and render the review stills.

```powershell
python -B $runner $job comfy
python -B $runner $job assets
python -B $runner $job scene
python -B $runner $job stills
```

**Stop after stills.** Inspect the images in `check_stills/`, show the key rendered images directly to the user and wait for explicit visual approval before preview or master. Follow [the review steps below](#4-preview-render-and-verify).

Raea installs the project's pinned packages from its local cache or registry. On Windows it uses directory junctions during installation and rendering. A restricted shell may require approval to run those stages with junction access.

## 3. Move the camera between discoveries

- Plan framing around the approved beats. Move when the next discovery needs a new view. Match direct cuts to the locked action and keep a fixed landmark visible across changes of scale.
- Settle into the side or underside view before decisive contact. Keep the trigger, travel, actual contact and resulting change continuously visible. Slow the action in that view as needed. Keep narration at its recorded pace and sync Foley to the visible action.
- Match camera, input, scale and witness mark across the replay. Hold long enough to see the result, then check the last frame against the opening and play the join.

## 4. Preview, render, and verify

- Register one output composition backed by a Three.js `<Three program={...}>`. Take the output size from `./data/scene_manifest.json` and the frame count and rate from `./data/timing.json` in the staged project. Read `getInputProps<{ reviewMuted?: boolean }>().reviewMuted`. When true, hide the `<Audio>` layer, titles, captions, and explanatory labels. Both variants use the same camera, geometry and action timing. The default variant includes the staged `audio_master.wav` and the Motion LAB caption and label treatment.
- Build the 3D parts, linkages, cutaways, shaders and camera moves in the episode's Three.js composition. The [script checker](../video_workflows/motion_labs_3d/script_gate.py) blocks unsupported line and wireframe geometry. Use slim box or tube meshes. It warns about abrupt `% 1` position wraps and raw `CanvasTexture` usage.

### Human look approval

The `stills` stage runs `raea check --quick` and samples up to seven representative frames at half scale. The number of samples does not set the number of script beats. When refreshing the stills, the runner keeps the previous folder alongside the job as `check_stills-previous-<id>/`. The runner records the scene fingerprint in `stills-inputs.sha256` and the exact image hashes in `stills-digests.json`. Regenerating the scene or stills invalidates prior sign-off. If the user requests a change, address it and show the new stills for review.

Only after the user explicitly approves the displayed images, set `$userApproval` to the exact reply and record it. The runner checks the job, staged scene and approved images before preview and master.

```powershell
python -B "$tools/look_gate.py" $work --verdict pass --user-approval $userApproval
python -B $runner $job preview
python -B "$tools/short_review.py" qa "$work/motion-proof-muted.mp4" "$work/qa_muted"
```

### Moving-preview verdict

Play `motion-proof-muted.mp4` at phone size with overlays off. Check the stakes by 0:02 and follow the trigger through contact to the result in one view. Play `motion-proof-with-sound.mp4` to check voice, captions, Foley, payoff and loop. Inspect `qa_preview/report.md` and the contact sheets alongside playback.

Set `$verdict` to `pass` or `fail` from that review. Fill the four evidence variables with timestamps and observations following the [moving-preview verdict](../direction.md#moving-preview-verdict). For each failure include the earliest affected time and correction.

```powershell
python -B "$tools/picture_review.py" $work --verdict $verdict `
  --muted motion-proof-muted.mp4 --timed motion-proof-with-sound.mp4 `
  --opening $opening --contact $contact --payoff $payoff --sound $sound
```

Stop on a failed check. Resolve it, repeat affected approval steps and review the new pair. Each successful preview run records `preview-inputs.sha256` and `preview-digests.json`. A replacement clip or a new preview run requires fresh review. Retain the files and evidence used for approval.

### Master and handoff

Proceed only with a passing verdict for the current pair. Use the job's candidate MP4 path for `$candidate`. Keep `raea.quality` at its default `master` unless a different setting is approved. A bitrate above 28 Mbps prompts a file-size advisory.

```powershell
python -B $runner $job master
python -B "$tools/short_review.py" qa --strict $candidate "$work/qa_master"
```

The runner checks the approval and review again before saving the candidate. It attaches the locked mix as 48 kHz stereo AAC, checks the MP4 with FFprobe, a full decode, loudness measurement and `raea check`, and saves `delivery-check.json`. Review the encoded picture and audio at phone size, including safe areas, sync, the first and last frames and the join. Verify the cover frame and timed captions against this export. For compositions supporting a cover prop, set `$coverFrame` and `$coverPath` for the chosen shot and PNG.

```powershell
raea render "$work/raea_project/compositions/Main.tsx" -o $coverPath --frame $coverFrame --props '{"cover": true}'
```

Follow the [master workflow](the-motion-lab-production-workflow.md) for final checks and delivery. Place the verified MP4, cover PNG (`thumbnails/`) and timed SRT (`captions/`) in the [approved local delivery folder](motion-lab-windows-setup.md#delivery-and-release-records). Update `YouTube Publishing.md` there with the exact byte count, specs, measured loudness against the −14 LUFS target, verification results and episode-specific pinned question.

## 5. Retention, Foley, and Packaging Helpers (`motion_labs_3d`)

- **Preflight ([`script_gate.py`](../video_workflows/motion_labs_3d/script_gate.py)).** Every runner stage checks the finalized `voice` block for new Shorts and rejects raw library references for new cuts, including `glb_path`. The `dry-run`, `voice`, and `scene` stages also check packaging, spoken hook length, beat pacing, caption dwell, lighting, Foley cues, and the pinned comment, and save findings to `script-gate.json`. Check the two-second visual hook on the muted preview at phone size.
- **Audio.** Use [vo_tighten.py](../video_workflows/motion_labs_3d/vo_tighten.py) for silence trimming and check the realigned words and timing. [foley_fetch.py](../video_workflows/motion_labs_3d/foley_fetch.py) supports licensed CC0 and CC BY recordings. Keep source, license and any required attribution with the job. Use [channel_audio.py](../video_workflows/motion_labs_3d/channel_audio.py) for the mix. Alternate voice engines are for cuts with an approved exception or saved voice.
- **Picture checks.** The runner automatically runs [short_review.py](../video_workflows/motion_labs_3d/short_review.py) in strict mode on the sound-on preview. It checks mean luma ≥ 0.34, mean saturation ≥ 0.30, held frames ≤ 60%, no black or white frames and no freezes of 60 frames or longer. Use `beats` for phrase grids and `compare` for reference comparisons. Playback determines the editorial verdict.
- **GLSL PBR Texture Baking ([`glsl_raea_baker.py`](../video_workflows/motion_labs_3d/glsl_raea_baker.py)):** All 7 seamless presets (`gravel_arctic`, `aircraft_panels`, `brushed_alloy`, `cast_iron`, `board_concrete`, `sealed_floor`, `brushed_brass`) are **default-enabled** in `three_pipeline.py` (`assets` / `scene`), baking `albedo`/`normal`/`roughness` PNGs into `<work>/glsl_assets/` and staging `raea_project/assets/glsl/` + `components/glslPbr.ts` (override via `"glsl_assets"` in `job.json`, or `"glsl_assets": false` to opt out). New episode TSX files must import `loadGlslPbrSet` / `imageToTiledTexture` from `../components/glslPbr` (`tex.userData.src = staticFile(...)`; avoid raw `CanvasTexture` loops whose `toDataURL()` fallback balloons RAM and stalls `raea`). `script_gate.py` warns on raw `CanvasTexture` and errors if `glslPbr.ts` or its import is missing while `glsl_assets` are staged.
- **Process Stall & GPU Monitor ([`process_monitor.py`](../video_workflows/motion_labs_3d/process_monitor.py)):** Automatically guards `three_pipeline.py` renders (`stills`, `preview`, `master`) alongside `gpu_guard.py`, writing `stall-monitor.json` and terminating the process tree on repeated `gpu stall` logs, host RAM runaway (`>= 4,800 MiB` while GPU/output stalls), or zero-progress hangs. Standalone CLI: `python video_workflows/motion_labs_3d/process_monitor.py status | watch [--auto-kill] | kill-stalled`.
