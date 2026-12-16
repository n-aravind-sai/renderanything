# The Motion LAB ComfyUI, Three.js, and Raea production workflow

Use this pipeline for new Motion LAB video production after script lock. Start with the [standing direction](../direction.md) for the story format, color roles, and sound, and the [master workflow](the-motion-lab-production-workflow.md) for idea development, creative approvals, review, and delivery. Use the [finished Vending composition](../deliverables/vending-raea/compositions/vending.tsx) as a reference for cel materials, camera easing, proof framing, captions, and the loop. Start revisions from the saved renderer and timing for the approved cut.

## 1. Lock the story and timing

- Open inside a high-stakes witness POV or on the machine's unexpected action. Make the stakes or visual contradiction readable by `0:02` with sound off at phone size. Begin the narration over the visible action with a short, tense second-person scenario that states the contradiction or a direct question. Save the hidden mechanism and full payoff for later beats. Study how `@zackdfilms` makes the danger personal and how `@bru3D` moves from failure to fix in one connected world, then stage an original opening.
- Chain causal beats through **`Naive failure ("But...") -> Engineered fix & named part ("So...")`**. Repeat only when a second problem advances the opening tension. Resolve in one continuous proof view and loop cleanly back into the witness moment.
- Get idea and format approval, then separate approval of the exact narration and actions. Crisp multi-beat scripts (`<= 11w` hook, `<= 3.8s` per beat, `~22–42s` total driven cleanly by the witness setup and proof) hit highest retention; use `three_pipeline.py` `dry-run` before generating audio or building geometry, and lock the scene and sound to one frame clock. Check the selected publishing format against [YouTube Shorts eligibility](https://support.google.com/youtube/answer/15424877).
- Allow time to see each consequence, cut beats that repeat an answer already understood, and verify exact frame timing across the opening, causal beats, matched replay, and loop.

## 2. Build the location and light it as one scene

- Block the camera route before detailing the set. Build foreground edges or fixtures, the machine and its work area in the middle ground, and recognizable architecture, equipment, or terrain in the background. Cover the widest view and the return into the opening. Keep props where they plausibly belong and keep travel paths and contact points clear.
- Use depth and perspective on moving shots so nearby objects pass across the frame faster than distant ones. An orthographic side view can help compare travel or clearance during proof. Anchor the machine to the floor or mount with contact shadows. Establish light direction with the location's windows, sun, or practical sources. Background motion such as a conveyor, wind, or running equipment can support the location when it stays quieter than the proof.
- Use clean cel color bands, baked seamless GLSL PBR textures (`loadGlslPbrSet` / `imageToTiledTexture` from `../components/glslPbr`, avoiding unbacked `CanvasTexture` loops while keeping `p01 >= 0.13`, `mean luma >= 0.34`, and `sat >= 0.30`), and restrained outlines. Build airflow/fluid phenomena as 3D curved `TubeGeometry` streamlines rather than flat floating spheres. Keep the environment subdued with cool realistic bounce fill so close-ups keep `sat >= 0.30`, and reserve hot amber/cyan accents for the mechanism and hazard contact points. Check lighting, outline stability, and contrast across 7 per-beat stills (`raea render .../compositions/Main.tsx -o check_stills --at ... --scale 0.5`) before rendering full motion previews. The [Pilatus reference](references/pilatus-rtx-baseline.jpg) is useful for scale, placement, and physical contact; Vending and Short #53 (`motion-lab-737-gravel-ski`) are the cel-shading and 3D-hook references.
- Use [field-technician.blend](../deliverables/motion-lab-field-technician/field-technician.blend) and `assets/models/` only as visual, proportion, and rig references. When a new episode calls for a witness, passenger, driver, worker, or first-person POV, build or substantially modify rigged character geometry and foreground assets in Blender or Three.js for that episode's setting, wardrobe, posture, and action. Verify proportions, skinning, and contact in Raea motion. Carry the approved cast into revisions.

ComfyUI generates still backdrops and surface textures. Keep seeds, prompts, model settings, and asset manifests with the job. Put the images on fixed Three.js surfaces and check perspective, parallax, lighting, and continuity through each camera move. Assemble and animate the scene in Three.js. For assets authored in Blender, import bespoke episode GLBs and use the prototype's glTF-Transform stage where normalization is appropriate. Check rigging, scale, and contacts after import. Use one deterministic Three.js frame clock for mechanism motion, characters, camera, and light, with the Raea composition driving frame selection.

### Create the production job

The [tested prototype](<../../image_gen testing/pipeline/README.md>) stays in the sibling checkout `C:\Users\aravi\projects\image_gen testing`. The [Motion LAB runner](../video_workflows/motion_labs_3d/three_pipeline.py) calls its `pipeline.raea_run` entry point. Set `MOTION_LAB_PIPELINE_ROOT` if the checkout moves. Run from the `renderanything` root. The prototype uses Python with Pillow and NumPy, local ComfyUI with the job's model files, Node for GLB preparation, and the Raea, FFmpeg, and FFprobe executables. Its shared tool discovery currently resolves a Blender executable during preparation.

Use the prototype's [Alpine job](<../../image_gen testing/pipeline/jobs/raea_three_sample.json>) to see the JSON shape. Save each episode and its source under a new work folder in `renders/`. Set `work_dir` explicitly. Relative paths in the job resolve from the job file, so `"work_dir": "."` works when the job lives inside that folder. Use `"aspect": "9:16"` and 30 fps for Shorts, or `"16:9"` for an approved landscape cut. Copy the locked narration into `beats` and set `raea.custom_tsx` to the episode's authored composition. Configure `comfy_assets` for the location and `assets` for authored Three.js modules or episode-specific GLBs. Point `glb_path` at a bespoke episode asset.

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

Audition the rendered `voice.wav` directly before locking shots or rendering motion. Put the locked `timing.json`, `words.json`, `captions.srt`, and `audio_master.wav` in `work_dir` before running `scene`. Set `frame_count` in `timing.json` to the approved frame count and use the same `fps` as the job. Preserve the locked take, timed Foley, and separate bed when building the mix with the [channel mixer](../video_workflows/motion_labs_3d/channel_audio.py). Its `three-track-mix.wav` can be staged as `audio_master.wav`. Keep source scenes and assets with the job because `scene` rebuilds the Raea staging copy.

Use `--revision` on the runner or standalone script gate only for an existing cut approved for revision on this workflow. Reuse its locked recording, timing, and approved cast. Carry the approved narration and actions forward, and get fresh approval for any material change. Approved landscape jobs use the voice chosen for that cut.

```powershell
$job = 'renders/previews/my-episode/job.json'
$runner = 'video_workflows/motion_labs_3d/three_pipeline.py'
python -B $runner $job dry-run
python -B $runner $job comfy
python -B $runner $job assets
python -B $runner $job scene
```

Raea installs the project's pinned packages from its local cache or registry. On Windows it uses directory junctions during installation and rendering. A restricted shell may require approval to run those stages with junction access.

## 3. Move the camera between discoveries

- Plan camera framing across the 7 beats so every frame earns attention:
  - Use **registered direct beat cuts** (matching exact `start_frame` transitions) when moving from wide/problem views into close-up mechanism parts or proof bays — never sweep slowly across empty featureless fuselage or walls between targets.
  - Keep a subtle continuous camera push/pull creep across every beat (`0%` held frames) while keeping motion readable on phone screens.
  - Land the final loop frame `frame_count - 1` cleanly back at `camOpen` (`LOOP_DELTA_MEAN < 10`).
- Settle into the useful side or underside before decisive contact. Keep the trigger, travel, actual contact, and resulting change continuously visible. Slow the action in that view as needed and time its Foley to the same action. Match camera, input, scale, and witness mark across the replay. Return to the opening framing or a matching movement at the loop.

## 4. Preview, render, and verify

- Register one output composition backed by a Three.js `<Three program={...}>`. Take the output size from `./data/scene_manifest.json` and the frame count and rate from `./data/timing.json` in the staged project. Read `getInputProps<{ reviewMuted?: boolean }>().reviewMuted`. When true, hide the `<Audio>` layer, titles, captions, and explanatory labels. Both variants use the same camera, geometry and action timing. The default variant includes the staged `audio_master.wav` and the Motion LAB caption and label treatment.
- After `voice`, always inspect `voice.wav`, `words.json`, `captions.srt`, and `audio_master.wav`. For new Shorts, the runner applies the channel's `crisp` EQ through `channel_audio.py`, including scratch auditions without Foley. Retain the stills and moving previews used for approval.
- **Keep Three.js in charge of picture craft (`<Three program>`):** Author bespoke 3D parts, linkages, fluid `TubeGeometry` streamlines, X-Ray cutaways, shaders, lighting, and camera moves inside Three.js `custom_tsx`, while using Raea strictly for deterministic GPU rendering, `bevy_ui` overlays, and pre-flight/`raea check` validation. Inside `<Three>`, never use `THREE.LineSegments`/`EdgesGeometry` (use slim 3D box/tube meshes) or single-frame `% 1` coordinate wraps on moving parts (`part-snap` risk)—both are enforced automatically by [`script_gate.py`](../video_workflows/motion_labs_3d/script_gate.py).
- **After `scene`, enforce the Hard Human Look Gate (`stills` -> user visual sign-off) before running 2× full-length previews:**
  - `python -B $runner $job stills` runs `raea check --quick` (~1s text/safe-zone check), clears prior `look-gate.json` / `preview-inputs.sha256`, and renders 7 per-beat stills at `--scale 0.5` into `<work>/check_stills/`, locking `stills-inputs.sha256`. **Pause here, show the key stills to the user, and wait for explicit look approval** before running `look_gate.py --verdict pass --user-approval "..."`. `three_pipeline.py preview` and `master` physically block until `look-gate.json` matches the current scene build and exact still digests.
  - Once the user clears the stills look, run `preview` and `short_review.py qa` on `motion-proof-muted.mp4`. At phone size with sound off, verify that the stakes or visual contradiction are readable by `0:02`. Inspect `qa_preview/sheet_*.jpg` and record `picture_review.py --verdict pass` before `master`.
  - Keep `raea.quality` at `"master"` (default) for razor-sharp thin outlines and captions; `verify()` reports `video_bitrate_mbps` and flags runs `> 28 Mbps` (such as busy scrolling gravel textures) where optional `"high"` (`VMAF 99.7`) trims file size without losing 1080p fidelity.

  ```powershell
  $job = 'renders/previews/my-episode/job.json'
  $work = 'renders/previews/my-episode'
  $runner = 'video_workflows/motion_labs_3d/three_pipeline.py'
  python -B $runner $job dry-run
  python -B $runner $job voice
  python -B $runner $job comfy
  python -B $runner $job assets
  python -B $runner $job scene
  python -B $runner $job stills
  # HARD HUMAN LOOK GATE: show check_stills images to user and wait for explicit reply!
  python -B video_workflows/motion_labs_3d/look_gate.py $work --verdict pass --user-approval '<verbatim user approval>'
  python -B $runner $job preview
  python -B video_workflows/motion_labs_3d/short_review.py qa "$work/motion-proof-muted.mp4" "$work/qa_muted"
  python -B video_workflows/motion_labs_3d/picture_review.py $work --verdict pass `
    --muted motion-proof-muted.mp4 --timed motion-proof-with-sound.mp4 `
    --opening '<opening evidence>' --contact '<contact evidence>' `
    --payoff '<payoff evidence>' --sound '<sound and loop evidence>'
  python -B $runner $job master
  python -B video_workflows/motion_labs_3d/short_review.py qa --strict "$work/<output>.mp4" "$work/qa_master"
  raea render "$work/raea_project/compositions/Main.tsx" -o "$work/<output>-cover.png" --frame 18 --props '{"cover": true}'
  ```

- `master` requires a passing verdict and matching staged inputs. It renders the approved range through Raea, attaches the locked mix as 48 kHz stereo AAC, checks the MP4 with FFprobe, full decode, loudness measurement and `raea check`, and saves the candidate in `work_dir`. Review the encoded picture and audio at phone size, including caption safe areas, sync, and the first and last frames. Deliver final `.mp4`, cover PNG (`thumbnails/`), and timed `.srt` (`captions/`) to `C:/clipping/The motion lab/` and update `C:/clipping/The motion lab/YouTube Publishing.md` with exact byte counts, specs, `-14 LUFS`, and verification results per the [master workflow](the-motion-lab-production-workflow.md).

## 5. Retention, Foley, and Packaging Helpers (`motion_labs_3d`)

- **Preflight ([`script_gate.py`](../video_workflows/motion_labs_3d/script_gate.py)).** Every runner stage checks the finalized `voice` block for new Shorts and rejects raw library references for new cuts, including `glb_path`. The `dry-run`, `voice`, and `scene` stages also check packaging, spoken hook length, beat pacing, caption dwell, lighting, Foley cues, and the pinned comment, and save findings to `script-gate.json`. Check the two-second visual hook on the muted preview at phone size.
- **RMS pause tightening & ElevenLabs / Freesound audio ([`vo_tighten.py`](../video_workflows/motion_labs_3d/vo_tighten.py), [`foley_fetch.py`](../video_workflows/motion_labs_3d/foley_fetch.py), [`channel_audio.py`](../video_workflows/motion_labs_3d/channel_audio.py)):** `voice.tighten` (or standalone `vo_tighten.py`) removes internal silence runs at `-42 dBFS` with `8 ms` crossfades while keeping `timing.json` and `words.json` aligned. `channel_audio.py` and `audio_captions.py` support real CC0/CC-BY recordings downloaded via `foley_fetch.py` (`{"file": "...", "sync_at": ...}`) alongside `sfx-kit` IDs, plus optional `engine: "elevenlabs"` when `ELEVENLABS_API_KEY` is configured.
- **Beat sheets & picture telemetry gates ([`short_review.py`](../video_workflows/motion_labs_3d/short_review.py)):** `three_pipeline.py preview` runs `short_review.cmd_qa(..., strict=True)` automatically on `motion-proof-with-sound.mp4` (`luma >= 0.34`, `sat >= 0.30`, `held <= 60%`, zero `>= 2s` freezes or black/white frames — calibrated to pass Jet Bridge `0.359 / 0.487` while catching flat cuts like Pantograph v1 `0.327 / 0.245`). Also run `beats` for sound-off phrase grids and `compare` against viral reference Shorts (`Jet Bridge`, `Animagraffs`).
- **GLSL PBR Texture Baking ([`glsl_raea_baker.py`](../video_workflows/motion_labs_3d/glsl_raea_baker.py)):** All 7 seamless presets (`gravel_arctic`, `aircraft_panels`, `brushed_alloy`, `cast_iron`, `board_concrete`, `sealed_floor`, `brushed_brass`) are **default-enabled** in `three_pipeline.py` (`assets` / `scene`), baking `albedo`/`normal`/`roughness` PNGs into `<work>/glsl_assets/` and staging `raea_project/assets/glsl/` + `components/glslPbr.ts` (override via `"glsl_assets"` in `job.json`, or `"glsl_assets": false` to opt out). New episode TSX files must import `loadGlslPbrSet` / `imageToTiledTexture` from `../components/glslPbr` (`tex.userData.src = staticFile(...)`; avoid raw `CanvasTexture` loops whose `toDataURL()` fallback balloons RAM and stalls `raea`). `script_gate.py` warns on raw `CanvasTexture` and errors if `glslPbr.ts` or its import is missing while `glsl_assets` are staged.
- **Process Stall & GPU Monitor ([`process_monitor.py`](../video_workflows/motion_labs_3d/process_monitor.py)):** Automatically guards `three_pipeline.py` renders (`stills`, `preview`, `master`) alongside `gpu_guard.py`, writing `stall-monitor.json` and terminating the process tree on repeated `gpu stall` logs, host RAM runaway (`>= 4,800 MiB` while GPU/output stalls), or zero-progress hangs. Standalone CLI: `python video_workflows/motion_labs_3d/process_monitor.py status | watch [--auto-kill] | kill-stalled`.
