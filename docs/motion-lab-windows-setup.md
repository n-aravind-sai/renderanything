# Motion LAB on a second Windows PC

The [runner](../video_workflows/motion_labs_3d/three_pipeline.py) uses the [preparation code in this checkout](../video_workflows/motion_labs_3d/pipeline). A normal clone can live anywhere, including a folder with spaces. A short checkout path leaves more room for Raea's nested Windows packages. Run the examples in PowerShell at the repository root. Stop if a command fails.

## Choose the work you need

| Goal | Required locally |
| --- | --- |
| Recover the Chicago or helicopter sources, inspect the jobs and run script checks | Python 3.11 or newer and the saved source files in this repo |
| Prepare an approved revision using the saved take and plates | Python with NumPy, Pillow and ModernGL, Raea with its cached packages or registry access, FFmpeg, FFprobe and an NVIDIA driver with `nvidia-smi` for guarded production |
| Produce a new Short | The above plus Kokoro, faster-whisper, ComfyUI and the specific model files the job uses. Initialize SFX Kit for sound IDs. Install Node dependencies for GLB preparation. |

The active workflow has no Blender executable requirement. Use the [Blender setup](../README.md#set-up-blender-for-asset-work-and-revisions) for bespoke Blender asset work and existing Blender cuts. Leave `MOTION_LAB_PIPELINE_ROOT` unset for the bundled workflow. Its explicit compatibility override still selects an external folder containing `pipeline/raea_run.py`.

## Check a workstation

The checker reads local paths and metadata. It does not install packages, start ComfyUI, generate audio, render frames, change approvals or publish. It reports missing prerequisites together. The no-job check covers the default new-Short setup. Use the revision check below if you only need locked source recovery.

```powershell
$tools = 'video_workflows/motion_labs_3d'
python -B "$tools/check_setup.py"
```

The production dependencies need Python 3.12 or newer. Local checks used Python 3.14.6, Raea 0.1.17-rc4 and Node 24.18.0. The local ComfyUI checkout is at revision [82994d9c](https://github.com/comfyanonymous/ComfyUI/tree/82994d9cb928d3d88cbf1c0e02d87a715aca6398). For a clean Python environment, install the [tested direct dependencies](../video_workflows/motion_labs_3d/requirements.txt). Existing package caches can be reused. Heavy applications, GPU drivers and model weights belong on the workstation.

```powershell
py -3.14 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r "$tools/requirements.txt"
& $python -B "$tools/check_setup.py"
```

Use the same interpreter throughout. For an already configured environment, set `$python = 'python'`. Put Raea, FFmpeg and FFprobe on PATH. The runner also looks under `~/.raea/bin`. Raea uses Windows junctions when laying out packages. If a restricted shell cannot create them, run package installation from a shell that can. With a warm cache, `raea install --offline` from the recovered `raea_project` uses its saved lockfile. The scene stage normally installs missing packages itself.

## Recover either saved episode

Run either or both commands. Pick a fresh destination under `renders/`. The [recovery tool](../video_workflows/motion_labs_3d/recover_episode.py) refuses an existing folder or either original snapshot. It needs no sibling checkout, Git metadata, previous render cache or network access.

```powershell
$tools = 'video_workflows/motion_labs_3d'
$python = 'python'  # or the Python executable in your virtual environment
& $python -B "$tools/recover_episode.py" chicago renders/previews/recovered-chicago
& $python -B "$tools/recover_episode.py" helicopter renders/previews/recovered-helicopter
```

The new job keeps its locked take, mix, frame clock, word alignment, captions, composition, plate files and Raea package records. Chicago keeps the original audio timing. The helicopter copy uses local rotor and turbine cues and sky plate. Its separate 723-frame camera timeline and seven GLBs are preserved alongside the 931-frame output clock. Generated manifests use work-folder-relative paths. The original job files remain unchanged. No prior approval, preview, master or publishing entry is copied into the new work folder.

Check the copy you intend to use. Substitute `recovered-chicago` for the other job.

```powershell
$job = 'renders/previews/recovered-helicopter/job.json'
& $python -B "$tools/check_setup.py" $job --revision
& $python -B "$tools/three_pipeline.py" $job dry-run --revision
```

The second command also checks script and production settings and writes `script-gate.json` in the copy. A setup pass covers local prerequisites. It does not approve production or establish GPU, network or playback quality.

Only for an authorized revision, follow the [current production guide](the-motion-lab-raea-production-workflow.md#1-lock-the-story-and-timing). Preserve the locked inputs. After any required approvals, resume at `scene --revision` to stage the project and bake textures. Use `stills --revision`, show the actual images and wait for fresh user sign-off before moving previews. The two current previews still need a passing review before master and handoff. Do not run the generation stages over a locked take or plate set during recovery.

## New production dependencies

- For SFX Kit IDs, run `git submodule update --init -- sfx-kit`. The submodule pins [SFX Kit at 92780e7a](https://github.com/wyzowl/sfx-kit/tree/92780e7ab0cdfb557497a988089c47f46e8c7412). For a transfer without Git metadata, use that checkout and set SFX_KIT_DIR. A mix using local WAVs alone can skip it.
- For new local GLBs, install Node 22 or newer and run `npm ci --prefix video_workflows/motion_labs_3d/pipeline --ignore-scripts --no-audit --no-fund`. Check it with `node video_workflows/motion_labs_3d/pipeline/gltf_prep.mjs --check`. Local TypeScript modules and the seven recovered helicopter GLBs skip this stage.
- Provide the Kokoro model and voice bank listed below. The channel's [blended voice](../assets/voices/motionlab_bru.npy) travels with the project. The default transcription model is faster-whisper `small.en`. Use an existing local model directory or a complete Hugging Face cache. For an online machine with faster-whisper installed, `& $python -c "from faster_whisper.utils import download_model; download_model('small.en')"` populates that cache.
- Use a local ComfyUI installation with the checkpoint, VAE and optional upscaler and depth ControlNet named by the job. Check the actual job with `& $python -B "$tools/check_setup.py" $job`. The checker inspects the conventional local models folders. A separately running server with a custom model search path needs a separate model check. Local `input_path` images skip image generation.
- The two [GLSL sources](../video_workflows/motion_labs_3d/third_party/glsl-studies/THIRD_PARTY_NOTICES.md) and [img2threejs image helpers](../video_workflows/motion_labs_3d/third_party/img2threejs/README.md) include upstream attribution and licenses. The optional Freesound search helper is external. Set `VIDEO_SHOTCRAFT_ROOT` to a video-shotcraft checkout containing `assets/scripts/sfx-source.py` if needed.

## Local path overrides

Keep machine paths in the environment. Set them before launching Python, for example `$env:KOKORO_DIR = 'D:\Models\Kokoro'`. Keep episode files relative to `job.json` and the generated asset manifest paths relative to `work_dir`. Use `"work_dir": "."` when these are the same folder.

| Variable | Location |
| --- | --- |
| `RAEA_EXE`, `FFMPEG_EXE`, `FFPROBE_EXE` | Local executables. Use the standard ffmpeg.exe and ffprobe.exe names for shared audio and QA tools. |
| `KOKORO_DIR` | Folder with `kokoro-v1.0.int8.onnx` and `voices-v1.0.bin`, normally `%LOCALAPPDATA%\RenderAnything\kokoro` |
| `MOTION_LAB_WHISPER_DIR` | Local faster-whisper small.en folder containing model.bin, config.json and tokenizer.json |
| `COMFYUI_DIR`, `COMFYUI_PYTHON` | Folder containing main.py and the Python executable in ComfyUI's own environment. Defaults are `comfyui/ComfyUI` and `comfyui/.venv/Scripts/python.exe` in this checkout. |
| `SFX_KIT_DIR` | Folder containing sounds.json and sounds/, normally `sfx-kit/` |
| `MOTION_LAB_DELIVERY_DIR` | The approved local Motion LAB handoff folder with its current publishing ledger. Used for manual handoff only. |

## Delivery and release records

The runner always writes a candidate inside the episode folder. On the original workstation the handoff location is `C:/clipping/The motion lab/`. On another PC use the approved handoff folder and its current `YouTube Publishing.md`. Set `MOTION_LAB_DELIVERY_DIR` to identify it locally. If the live ledger is unavailable, retain the candidate in the work folder until the handoff location is resolved. The [checked-in archive](../deliverables/motion-lab) is a historical reference. Confirm release status, scheduling and authorization from the live channel records.
