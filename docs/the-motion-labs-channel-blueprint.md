# The Motion Labs (`@The_Motion_Labs`) — Channel Concept, Trend-Bridging Engine, Pipeline Architecture & Director's Blueprint

**Historical Pixel Cutaway blueprint.** The scoring rules, research prompt, voice settings, pilot scripts and timing targets below document the earlier workflow. For new episodes, use the [standing direction](../direction.md), [7.5/10 pitch rubric](the-motion-lab-idea-finding-prompt.md#return-three-pitches-and-recommend-one) and [master production workflow](the-motion-lab-production-workflow.md). After script lock, use [ComfyUI, Three.js, and Raea](the-motion-lab-raea-production-workflow.md).

## 1. Channel Positioning

* **Channel Name:** The Motion Labs
* **Handle:** `@The_Motion_Labs`
* **Format:** Programmatic Pixel Cutaway and physics explainers in vibrant real-world colors for Shorts and long-form.
* **One-Line Pitch:** *Hidden engineering tricks and counter-intuitive physics—simulated in clean retro schematics.*
* **Target Audience:** English-speaking curious minds, students, engineers, gamers, and STEM enthusiasts (US, UK, Canada, Australia) who watch *Veritasium*, *Real Engineering*, *Jared Owen*, *3Blue1Brown*, and *Branch Education*.
* **Ready-to-Use Channel Bio:**
  > Why don't trains fly off curves? How does an elevator stop with zero power?
  >
  > Bite-sized engineering schematics and counter-intuitive physics—broken down frame by frame. ⚙️📐

## 2. Why `@The_Motion_Labs` + `renderanything` Is an S-Tier Solo Moat

You are not producing generic AI video—you have a **deterministic procedural animation engine** (`JSON -> Python/Pillow -> Kokoro/Whisper -> FFmpeg`).

| Advantage | Why It Beats Generic Faceless Niches |
| --- | --- |
| **Visual identity** | A `360 × 640` pixel grid, subject-specific real-world color, and clear mechanical layers make the cause readable at phone size. |
| **Zero Marginal Cost** | Local Pillow, Kokoro, Whisper, and FFmpeg allow unlimited pacing iterations at \$0 rendering cost. |
| **Highest Ad-Serve Rate** | Education commands one of the highest monetized playback rates on YouTube (~77% of views serving ads vs. ~55% in entertainment). |
| **Premium Sponsor Pool** | STEM and mechanical cutaway channels attract high-paying recurring sponsors (*Brilliant, KiwiCo, Bambu Lab, Onshape, PCBWay, Ground News*) even below 50K subscribers. |
| **Single-Codebase Dual Scaling** | Procedural Python mechanical cutaways (Wankel engine, hair clippers, differentials, elevator brakes) can export to both `9:16` Shorts and `16:9` Long-Form from the same drawing functions. |

## 3. Signature Brand Assets & Visual Language

Lock your channel's visual system so any viewer recognizes a `@The_Motion_Labs` video in `0.5 seconds`—even muted.

### A. Standardized Branding Fix
* **Watermark Alignment:** Hardcode the in-video watermark constant across both `shorts_v2` and `render.py` to **`THE MOTION LABS`** (plural) so it matches `@The_Motion_Labs` 1-to-1. Render at `55%` opacity in a crisp small pixel/mono font so it never competes with the hook title.

### B. Color-Coded Physics Palette (Shared Constants Module)
Choose the object and setting colors from their real-world materials. Use a consistent meaning for diagram accents within the episode. The following swatches document the earlier schematic renderer:

```python
PALETTE = {
    "bg": "#0B101B",          # Deep Blueprint Navy / Slate canvas
    "grid": "#162033",        # Faint 1 px engineering grid lines
    "hardware": "#94A3B8",    # Neutral steel / housing
    "outline": "#F8FAFC",     # Crisp white wireframe / pixel edge
    "motion": "#38BDF8",      # Electric Cyan: motion, input, velocity vectors
    "danger": "#EF4444",      # Alert Coral Red: failure, stress, skid, friction
    "solved": "#10B981",      # Emerald Green: engineered fix, stable/locked state
    "accent": "#F59E0B",      # Schematic Amber: energy, key parts, active highlight
}
```

### C. Signature Story Mechanic (`BREAK IT -> X-RAY -> REAL-WORLD REVEAL`)
Start on a recognizable object or unexpected behavior already in motion. Follow the path into the internal cause and show a real-world result that proves the explanation. When the subject benefits from a visible failure, show how the design fixes it. Use the [current pacing and shot structure](the-motion-lab-pixel-cutaway-workflow.md#direct-the-short), including the payoff cut or matched loop.


## 4. The 3 Core Content Pillars

Rotate across these three pillars during your next 10 uploads to identify your highest-CTR topics:

* **Pillar A — Mechanical Cutaways & Everyday Engineering (`render.py` Superweapon):** Wankel rotary engine, hair clippers oscillating drive, car differential, elevator safety brakes, conical train wheels, pin-tumbler locks, ratchet wrenches, airplane round windows.
* **Pillar B — Counter-Intuitive Physics & Frontier Tech Mechanisms (`pixel_experiments.py`):** Solid-state battery dendrites vs. lithium-ion thermal runaway, radiation pressure on solar sails, magnet brake (eddy currents), uphill-rolling double cone, fiber-optic total internal reflection, vented water bottle flow.
* **Pillar C — Famous Design Failures & Engineering Fixes (Long-Form Anchors):** Why 1954 square plane windows failed, why manhole covers are round, bridge expansion joints, bulbous ship bows.

---

## 5. AI Trend-Bridging Engine ("Timely Hooks, Timeless Physics")

Random textbook experiments cap out in browse reach. Instead, wire a **Trend-Bridging Research Step** ahead of `stories/*.json` generation so every video attaches to something audiences are *actively searching or discussing right now*—**without ever turning `@The_Motion_Labs` into a tech-news channel.**

### A. The Concept-Protection Rule
* **NEVER** make a news-recap video (*"Toyota announced solid-state batteries in Q4 2026..."* or *"Here's my GTA 6 review..."*).
* **ALWAYS** isolate the **underlying physical law or mechanical cutaway** inside the trending topic, simulate it cleanly on the native `360 x 640` pixel grid, and frame the title as a clear question (matching YouTube's **Ask YouTube** conversational search).
* **The Blueprint Test:** Ask the AI: *"Can Pillow draw this using clean geometric primitives, force vectors, particles, or interlocking mechanical gears without needing real-world stock footage?"* If no, reject the trend immediately.

### B. The 3 Trend-Attachment Modes for `@The_Motion_Labs`

| Mode | How It Works | Example |
| --- | --- | --- |
| **Mode 1 — Mechanism Inside the Trend (Direct Build)** | The trending breakthrough or viral topic *is* a real physical mechanism you can simulate directly in `pixel_experiments.py` or `render.py`. | **Solid-State Batteries entering mass production** -> Simulate *Lithium-Ion Dendrites Puncturing a Separator (Thermal Runaway) vs. Solid Ceramic Barrier*. |
| **Mode 2 — Real-World Physics Behind Pop Culture / Gaming** | Take a mega-trending game, movie, or sports event and explain the *real* engineering inside it. | **GTA 6 Launch** -> Simulate *How Real Car Differentials & Suspension Geometry Let a Car Drift Without Flipping* (or *How Game Engines Stop Fast Cars From Clipping Through Walls*). |
| **Mode 3 — 3-Second Topical Wrapper on an Evergreen Cutaway** | Keep an evergreen cutaway (like `Airplane Windows` or `Elevator Brakes`) and open Beat 1 with a timely travel, weather, or aerospace news hook. | **Holiday Flight Travel Peak (Nov–Dec)** -> *"Flying home this week? Look closely at your airplane window—here's why it's NEVER square."* |

### C. Weekly AI Trend Radar Sources (Automated or Prompt-Driven)
Run every Monday before drafting new `stories/*.json` files:

1. **YouTube Studio -> Insights -> Research Tab:** Scan **5x+ Outlier** STEM, car-tech, aviation, and "how it works" videos published in the last 14 days.
2. **Science & Engineering Feeds:** *ScienceDaily (Engineering / Matter & Energy)*, *Hacker News*, *r/engineering*, *r/physics*, *IEEE Spectrum*.
3. **Consumer Tech, Auto & Gaming Spikes:** EV battery milestones, rocket launches, viral car/aviation incidents (mechanical causes only—never sensationalized tragedy), blockbuster game physics, seasonal peaks (holiday aviation, winter tire traction, Thanksgiving/Christmas kitchen physics like induction stoves or pressure cookers).

### D. Historical concept scoring

The original Pixel Cutaway threshold was 7/10. Use the [current pitch rubric](the-motion-lab-idea-finding-prompt.md#return-three-pitches-and-recommend-one) for new ideas.

| Gate | Scoring Rule (0–2.5 pts each) | Automatic Reject |
| --- | --- | --- |
| **1. Deterministic CAD Drawability** | Can the mechanism be simulated accurately with Python math + Pillow primitives (`360 x 640`)? | Requires organic human faces, photorealism, or subjective commentary. |
| **2. Visible hook → cause → payoff** | Can we show the surprising motion or failure, reveal its cause, and prove the outcome on screen? | Static trivia with no observable cause and effect. |
| **3. Trend Velocity + Search Intent** | Are people actively searching related keywords right now (or in the next 7–14 days)? | Obscure topic with zero current curiosity hook. |
| **4. 12-Month Evergreen Reuse** | Can the Python drawing function be re-exported in `16:9` for a future Long-Form compilation? | One-week spec-sheet announcement with zero physics depth. |

### E. Live Trend-to-Mechanism Examples (November 2026 Snapshot)

| Current Trending Topic | Off-Brand (DO NOT MAKE) | On-Brand `@The_Motion_Labs` Simulation | Engine Path & Mode |
| --- | --- | --- | --- |
| **Solid-State Batteries Entering Commercial Production (Q4 2026)** | *"Toyota's New EV Battery Specs!"* | **"Why EV Batteries Catch Fire—And How Solid-State Stops It"** — Animate spiky red lithium *dendrites* growing across liquid electrolyte to short-circuit a cell (`FAIL`), then trigger `X-RAY MODE` showing a rigid emerald solid barrier blocking them (`SOLVED`). | `pixel_experiments.py` / Mode 1 |
| **Interstellar Solar Sail Paradox at 75% Light Speed (Nov 2026 ScienceDaily)** | *"New Space Study Explained"* | **"How Light Pushes a Spaceship With Zero Fuel (And Why It Breaks at 75% Light Speed)"** — Simulate cyan photon packets transferring momentum to a reflective pixel sail, then red relativistic drag/blue-shift braking forces clamping down. | `pixel_experiments.py` / Mode 1 |
| **GTA 6 Launch Coverage** | *"GTA 6 Car Tier List"* | **Bridge to Short #3 (`Car Differential`):** *"When you drift a supercar in GTA 6 or real life, why doesn't your rear axle snap?"* -> Pure `render.py` open-differential cutaway! | `render.py` / Mode 2 |
| **Holiday Air Travel Surge (Thanksgiving / December)** | *"Worst Airports This Week"* | **Bridge to Short #1 (`Airplane Windows`):** *"Boarding a holiday flight? Look at your window—here's why square corners ripped jets apart."* | `pixel_experiments.py` / Mode 3 |
| **AI Data Center Power & Cooling Boom** | *"Nvidia's Latest Chip Benchmarks"* | **"How Liquid Immersion Cooling Stops AI Chips From Melting"** — Boiling dielectric fluid bubbles carrying heat off glowing red pixel silicon (`FAIL` air fan vs. `SOLVED` two-phase boiling loop). | `pixel_experiments.py` / Mode 1 |

### F. Archived trend-to-JSON research prompt

This example preserves the earlier scoring model and story schema.

```text
You are the Engineering Researcher & Concept Guardrail for `@The_Motion_Labs`.

CHANNEL & ENGINE CONSTRAINTS (NON-NEGOTIABLE):
- Aesthetic: Pixel cutaway rendered programmatically in Python and Pillow on a 360×640 native grid with 3× nearest-neighbor upscale. Choose a vibrant palette from the object's materials and setting.
- Palette: `#0B101B` navy bg, `#38BDF8` cyan motion, `#EF4444` red failure, `#10B981` green solved fix, `#F59E0B` amber energy/key part.
- Required arc: recognizable motion or failure → readable internal cause → visible real-world payoff. Aim for 22–35 seconds for Shorts. Use the Pixel Cutaway workflow for camera, pacing, speed ramps, and sound.
- Never turn the channel into tech news, product reviews, or commentary. Every video MUST stay 100% physics/mechanical engineering.

TASK:
1. Search current trending topics (last 7 days, US/UK focus) across automotive, aerospace, energy/batteries, space, gaming physics, AI hardware, and seasonal everyday life.
2. Select 5 trends that contain a genuine, mathematically drawable mechanism or physics paradox.
3. For each candidate, output a structured JSON brief containing:
   - `trend_source` (what is spiking right now and why)
   - `bridge_mode` (`mode_1_direct` | `mode_2_pop_culture` | `mode_3_seasonal_wrapper`)
   - `engine_path` (`pixel_experiments.py` or `render.py`)
   - `title` (Title Case, Ask-YouTube question style, <= 58 chars)
   - `fail_sim_visual` (exact red failure animation Pillow can draw)
   - `xray_fix_visual` (exact cyan/green/amber internal mechanism Pillow can draw)
   - `evergreen_longform_bucket` (which future 16:9 compilation this fits into)
   - `concept_fidelity_score` (0-10 across Drawability, Fail->Fix Arc, Trend Velocity, Evergreen Reuse)
4. Reject any candidate scoring below 7/10. Recommend the #1 video to build first.
```

---

## 6. `renderanything` Codebase Architecture & Refactor Spec

Use this section as the direct implementation guide to refactor `stories/*.json`, `short_audio.py`, `pixel_experiments.py`, `render_short.py`, and `render.py`. Fixing these layers in code permanently resolves dead-air tails, slow pacing, caption mismatches, trend drift, and layout collisions across every future video.

### Upgraded Pipeline Map
```text
[Optional AI Step] trend_scout brief (Mode 1/2/3 + Concept Guardrail >= 7/10)
  -> stories/*.json (v3 audio-driven story spec + trend_bridge metadata)
  -> short_audio.py (Per-beat Kokoro TTS + -45 dBFS trim + mandatory Whisper alignment + SFX Kit mix)
  -> pixel_experiments.py OR render.py (Pillow drawing on native 360x640 or 640x360 pixel grid)
  -> render_short.py OR render.py (3x nearest-neighbor upscale -> FFmpeg MP4 -> Retention & QA Gate)
```

### Upgrade 1: Audio-Driven Beat Engine (`stories/*.json` + `short_audio.py` + `render_short.py` + `render.py`)

**Problem to fix:** Hardcoded beat durations in `magnet-brake.json` cause `1.5s–3.5s` silent holds whenever Kokoro finishes speaking earlier than expected, hurting retention and killing Shorts loop rate.

**Required Architecture Change:** Flip timing from *JSON-duration-first* to **Audio-duration-first**.

1. **Per-Beat Synthesis:** Generate a separate Kokoro WAV clip for every beat that contains `"narration"`.
2. **Automatic Silence Trim:** Strip leading and trailing silence below `-45 dBFS` from every generated beat WAV.
3. **Computed Beat Duration:** Calculate each beat's exact final runtime dynamically:
   $$d_{\text{beat}} = \max(d_{\text{trimmed\_audio}} + d_{\text{pad}},\; d_{\text{min\_visual}})$$
   where default $d_{\text{pad}} = 0.10\text{ s}$ for interior beats, and $d_{\text{pad}} = 0.08\text{ s}$ on the final beat (zero silent tail).
4. **Normalized Physics & SFX Resolution:** Drawing code evaluates every beat over normalized progress $t \in [0, 1]$. Any mechanical sound cue (magnet landing, cable snap, gear click) is declared at normalized progress (e.g., `"progress": 0.65`) and resolved to exact milliseconds *after* beat durations are computed:
   $$t_{\text{sfx\_ms}} = \left(t_{\text{beat\_start}} + p_{\text{event}} \cdot d_{\text{beat}}\right) \times 1000$$

#### Upgraded Audio-Driven Story Schema (`stories/*.json` v3 — With `trend_bridge` Guardrail)

```json
{
  "id": "solid-state-dendrites",
  "format": "short_9x16",
  "fps": 30,
  "watermark": "THE MOTION LABS",
  "trend_bridge": {
    "trend_topic": "Solid-State EV Batteries Entering Mass Production (Q4 2026)",
    "bridge_mode": "mode_1_direct",
    "concept_fidelity_score": 9.5,
    "evergreen_longform_bucket": "How Future Energy Machines Work",
    "guardrail_verified": true
  },
  "audio": {
    "voice": "am_michael:0.65,bm_daniel:0.35",
    "speed": 1.10,
    "bgm_track": "dark_synth_pulse_115bpm",
    "bgm_db": -26.0,
    "vo_target_db": -4.0,
    "sfx_db": -12.0,
    "tail_pad_sec": 0.08
  },
  "beats": [
    {
      "id": "hook_fire",
      "header": "THERMAL RUNAWAY",
      "scene": "li_ion_dendrite_short",
      "narration": "Why can one microscopic metal spike turn an electric car battery into a blowtorch?",
      "min_visual_sec": 2.6,
      "pad_after_sec": 0.10,
      "allow_pause": false,
      "transition_in": "none",
      "sfx_events": [
        { "kit": "electric_arc_snap", "progress": 0.66, "db_offset": 0.0 },
        { "kit": "sub_thump", "progress": 0.68, "db_offset": -2.0 }
      ]
    },
    {
      "id": "xray_solid_barrier",
      "header": "SOLID ELECTROLYTE",
      "scene": "solid_state_ceramic_block",
      "narration": "Swap that liquid for a rigid solid ceramic... and those spiky metal needles hit a brick wall.",
      "min_visual_sec": 3.2,
      "pad_after_sec": 0.10,
      "allow_pause": false,
      "mute_bgm_pre_sec": 0.30,
      "transition_in": "xray_scan_06s",
      "sfx_events": [
        { "kit": "xray_sonar_sweep", "progress": 0.0, "db_offset": -1.0 },
        { "kit": "green_lock_chime", "progress": 0.78, "db_offset": -2.0 }
      ]
    }
  ]
}
```

### Upgrade 2: Kokoro Prosody, Voice Blending & Audio Mix (`short_audio.py`)

Kokoro ignores SSML tags, `[bracketed]` emotion cues, and ALL CAPS—its pacing and emphasis come from **speed, voice blend weights, chunk length, and punctuation**.

* **Default Speech Speed:** Set `speed = 1.10` (tunable per story within `1.08–1.15`). Eliminates the flat "museum kiosk" cadence without sounding robotic.
* **Proprietary Voice Blend:** Stop using a single stock voice. Configure a channel-specific weighted Kokoro voice blend in `short_audio.py` (for example, `am_michael:0.65,bm_daniel:0.35` or `am_adam:0.60,am_fenrir:0.40`) and lock it across every episode.
* **Chunking Rule:** Because synthesis runs per beat, every chunk stays well under `500` characters, preventing prosody drift.
* **Punctuation-for-the-Ear Script Rules:**
  * Use colons (`:`) for crisp anticipation beats before a twist.
  * Use ellipses (`...`) for deliberate `0.4s–0.7s` visual reveals.
  * Use short isolated sentences (`Same load. Same gap.`) to force punchy intonation resets.
* **Audio Mix Bus Targets:**
  * **Voiceover (VO):** Normalize to `-4 dB` peak / `-14 LUFS` integrated, subtle high-shelf/presence EQ boost around `3 kHz` for phone speakers.
  * **SFX Kit + Procedural SFX:** `-10 dB` to `-14 dB` (tactile mechanical clicks, gear ratchets, glass/metal creaks, air hisses, sub-thumps).
  * **BGM:** `-26 dB` ducked under VO; drop to `0%` volume for `0.30s` whenever a beat specifies `"mute_bgm_pre_sec": 0.30` before an `X-RAY MODE` reveal.

### Upgrade 3: Mandatory Whisper Alignment & Safe-Zone Layout Constants (`pixel_experiments.py` + `render.py`)

**Problem to fix:** Early videos had unaligned summary text at the bottom or four competing text zones (watermark + title + diagram labels + status pills + captions).

* **Make Whisper Mandatory on 100% of Renders:** Run local Whisper word-level timestamp alignment on every stitched narration track (or per-beat WAV with beat start offsets) inside `short_audio.py`, writing a sidecar `words.json` consumed by both `pixel_experiments.py` and `render.py`.
* **Kinetic 2–4 Word Captions:** Group consecutive Whisper words into chunks of `2–4` words (breaking cleanly on punctuation or pauses longer than `0.25s`). Render white text (`#FFFFFF`) with a crisp `1–2 px` dark outline on the native `360 x 640` grid, highlighting the currently spoken word in Cyan (`#38BDF8`) or Amber (`#F59E0B`).
* **Maximum 2 Active Text Zones Rule:** Delete redundant middle status pill banners whenever the diagram inside `STAGE_BOX` already displays the comparison clearly.

#### Shared Pixel-Grid Layout Constants (`layout_constants.py`)

Import these exact constants in both `pixel_experiments.py` and `render.py` so no sprite, callout, or caption ever overlaps YouTube's mobile overlay or right-hand button column:

```python
# ============================================================
# 1. SHORTS (9:16) — Native 360x640 grid (3x nearest -> 1080x1920)
# ============================================================
SHORT_W, SHORT_H = 360, 640
SHORT_SCALE = 3

# YouTube Mobile UI Safe-Zone Bounds (native 360x640 pixels)
SHORT_SAFE_TOP = 60          # Clears top status/search overlay
SHORT_SAFE_BOTTOM = 490      # Clears bottom channel/title/audio bar (y=490..640)
SHORT_SAFE_LEFT = 14
SHORT_SAFE_RIGHT = 298       # Clears right Like/Comment/Share column (x=298..360)

# Dedicated Zones (never cross into dead zones)
SHORT_WATERMARK_Y = 38       # Centered "THE MOTION LABS" at 55% opacity
SHORT_HEADER_Y = 68          # Max 4-word bold chapter/hook label
SHORT_STAGE_BOX = (14, 108, 298, 412)   # (x0, y0, x1, y1) simulation viewport
SHORT_CAPTION_Y = 442        # Whisper-synced 2-4 word active captions

# ============================================================
# 2. LONG-FORM (16:9) — Native 640x360 grid (3x nearest -> 1920x1080)
# ============================================================
LONG_W, LONG_H = 640, 360
LONG_SCALE = 3

LONG_WATERMARK_POS = (20, 14)           # Subtle top-left "THE MOTION LABS"
LONG_HEADER_POS = (20, 34)              # Active chapter/section label
LONG_STAGE_BOX = (20, 60, 440, 336)     # Main mechanical cutaway / physics canvas
LONG_TELEMETRY_BOX = (456, 60, 620, 336)# Side HUD: RPM, force vectors, state readout
```

### Upgrade 4: Reusable Procedural Transitions Module (`transitions.py`)

Implement these four deterministic Pillow frame filters so both `pixel_experiments.py` and `render.py` share one cohesive visual language:

1. **`hard_cut`:** Instant switch on the exact beat boundary (synced to a transient SFX).
2. **`xray_scan_06s` (`18 frames` at `30 fps`):** A glowing `2 px` cyan scan-line (6 px after 3x upscale) sweeps top-to-bottom across `STAGE_BOX`. Above the scan-line, draw the wireframe/internal layer (`20%` opacity housing + glowing cyan/amber internals); below it, draw the solid exterior layer. Flicker a tiny `[ X-RAY: ON ]` HUD badge in the top-left of `STAGE_BOX`.
3. **`split_wipe_5f` (`5 frames`):** Glowing `2 px` cyan divider sweeps horizontally or vertically across `STAGE_BOX` to split `FAIL (Red)` vs `FIX (Green)`.
4. **`impact_shake_6f` (`6 frames`):** Deterministic damped pixel offset `(dx, dy)` sequence `[(+3,-2), (-3,+2), (+2,+1), (-2,-1), (+1,0), (0,0)]` on the native grid + subtle `15%` red border vignette flash synced to failure SFX.

### Upgrade 5: Automated Retention, Concept-Guardrail & Visual QA Gate (`render_short.py` + `render.py`)

Extend your existing FFmpeg decode/format verification pass with automated **retention, trend-guardrail, and polish assertions** that fail (or warn loudly) before final export:

```python
QA_RULES = {
    "watermark_exact": "THE MOTION LABS",
    "max_tail_silence_sec": 0.15,        # Prevents dead-air tails that kill Shorts loops
    "max_internal_gap_sec": 0.60,        # Flag any beat gap > 0.60s unless beat.allow_pause == True
    "require_whisper_sync": True,        # 100% of narrated beats must have word timestamps
    "forbid_lowercase_title": True,      # Enforces Title Case metadata before upload
    "check_caption_bounds": True,        # Assert caption bbox stays inside SHORT_SAFE_* bounds
    "min_concept_fidelity_score": 7.0,   # Reject off-brand trend stories before rendering
}
```

* **Upgraded Contact Sheet Sampling:** Always include `frame 0`, `frame 15` (`0.5s`), `frame 45` (`1.5s`), the exact midpoint of every beat, every `sfx_events` frame, and the **very last frame** on the contact sheet so stray floating UI boxes or clipped labels are caught in 10 seconds of visual review.

### Upgrade 6: Dual-Format Mechanical Cutaway Engine (`render.py`)

Your `render.py` cutaway path (Wankel engine, hair clippers, differentials, etc.) is your highest-leverage asset for reaching **4,000 Long-Form Watch Hours** fast.

* **Shared Drawing Core:** Parameterize every mechanical drawing function as `draw_mechanism(img, box, t, state, xray=False)` where `box` is either `SHORT_STAGE_BOX` (`9:16`) or `LONG_STAGE_BOX` (`16:9`).
* **16:9 Telemetry Panel:** In `long_16x9` mode, automatically populate `LONG_TELEMETRY_BOX` with live numeric readouts (RPM, torque, pressure, cycle stage, force legend) driven by the exact same physics variables already computed in Python—zero extra artwork required.
* **Unify Audio & QA:** Point `render.py` to the exact same `short_audio.py` (Kokoro + Whisper + audio-driven beat solver) and QA validator used by `shorts_v2`.

---

## 7. Ordered Codebase Refactor Checklist

Follow this exact order to upgrade your local repository cleanly without breaking working episodes:

1. **Create `layout_constants.py` & `PALETTE`:** Lock `SHORT_*` and `LONG_*` safe-zone boxes, standardized `THE MOTION LABS` watermark string, and the 8-color physics palette.
2. **Refactor `short_audio.py`:**
   * Switch Kokoro synthesis to per-beat WAV generation with `speed=1.10` and a blended voice weight string.
   * Add `-45 dBFS` leading/trailing silence trimming and return computed `beat_durations` + absolute timestamps.
   * Make local Whisper word alignment mandatory and output `words.json`.
   * Resolve normalized `sfx_events` (`progress` in $[0, 1]$) to exact milliseconds and add `0.30s` pre-reveal BGM mute support.
3. **Update `render_short.py`:**
   * Run the audio timing pass *before* frame rendering so frame counts derive from actual audio durations (`tail_pad_sec = 0.08`).
   * Add `QA_RULES` assertions (`tail_silence_sec`, `max_internal_gap_sec`, `min_concept_fidelity_score`, watermark check, caption safe-zone check) and pin `frame 0 / 15 / 45 / last` onto the contact sheet.
4. **Update `pixel_experiments.py`:**
   * Constrain all simulation rendering to `SHORT_STAGE_BOX`, render Whisper kinetic 2–4 word captions at `SHORT_CAPTION_Y`, and remove redundant middle status pills.
   * Add the reusable `xray_scan_06s`, `split_wipe_5f`, and `impact_shake_6f` helpers.
5. **Unify `render.py` (Mechanical Cutaways):**
   * Connect `render.py` to the upgraded audio-driven `short_audio.py` and `layout_constants.py`.
   * Add a `--format short|long` CLI flag that switches between `360 x 640` (`SHORT_STAGE_BOX`) and `640 x 360` (`LONG_STAGE_BOX` + `LONG_TELEMETRY_BOX`) using the same mechanical drawing functions.
6. **Add Optional Pre-Production Step (`trend_brief` Check):** Before authoring any new `stories/*.json`, run the Section 5F Trend Research Prompt and populate the `"trend_bridge"` block so every Short carries both live curiosity and a Long-Form home.
7. **Regression Test on `magnet-brake.json`:** Re-render Magnet Brake through the upgraded v3 pipeline as a `720 x 1280` draft, inspect the contact sheet and audio waveform tail, and verify `tail_silence_sec <= 0.15` before producing Batch #1.

---

## 8. Pilot Sprint: Batch #1 — Fully Directed Scripts ("4 Hidden Tricks Keeping Your World From Breaking" + Live Trend Short #5)

These pilot scripts retain the original production timings and examples. For a new adaptation, apply the Pixel Cutaway workflow and verify any dated trend evidence. The four core topics can form a long-form compilation.

### SHORT #1: Why Airplane Windows Are Round (The Square Window Trap)
* **Title:** `Why Airplane Windows Are NEVER Square #shorts #engineering #physics`
* **Trend Bridge (Mode 3 — Seasonal Holiday Aviation Spike):** Perfect during peak holiday air-travel weeks (Nov–Dec); swap Beat 1 opener to *"Flying this week? Look at your airplane window—early jets had square ones..."* if launching during a travel peak.
* **Pinned Comment:** `Did you know the first commercial jetliners actually had square windows? Drop another everyday shape you want simulated 👇`
* **Target Runtime:** `~38–40 seconds` (audio-driven)
* **BGM:** Tense minimal dark-synth pulse (115 BPM) -> `0.30s` mute before X-Ray -> clean resolving tech arpeggio.
* **Procedural Draw Elements:** Pixel jet fuselage side-view, square window frame, oval window frame, glowing cyan cabin pressure arrows, amber-to-red stress streamlines, jagged fatigue crack polyline, pressurized circular cross-section.

#### Beat 1 — The Hook (`min_visual_sec: 3.5`)
* **VO:** "Early jetliners had square windows: until planes literally started ripping apart in mid-air."
* **Visual (`SHORT_STAGE_BOX`):** Retro 1950s fuselage panel (`1954 COMET`) with a sharp rectangular window. At `progress = 0.65`, a bright jagged red crack shoots diagonally out of the top-right corner.
* **Header (`SHORT_HEADER_Y`):** `SQUARE WINDOWS (1954)`
* **Motion / Transition:** `impact_shake_6f` at `progress = 0.65` with camera zoom `1.0x -> 1.22x` on the cracking corner.
* **SFX Events:** `jet_hum` (`0.0`), `metal_snap_tear` (`0.65`), `sub_thump` (`0.67`).

#### Beat 2 — Cabin Pressurization (`min_visual_sec: 6.0`)
* **VO:** "At cruising altitude, outside air is razor thin: so the cabin is pumped full of air like a giant aluminum balloon."
* **Visual:** Circular fuselage cross-section. Top-left tiny readout ticks `35,000 FT`. Cyan arrows push outward against the metal ring, flexing radius by `+4%` cyclically as a flight counter ticks `1 -> 500 -> 1,000`.
* **Header:** `PRESSURIZED CABIN`
* **Motion / Transition:** `hard_cut` in; rhythmic breathing scale synced to cycle counter.
* **SFX Events:** `pneumatic_hiss` (`0.25`), `metal_creak` (`0.55`, `0.80`).

#### Beat 3 — Why Sharp Corners Kill Metal (`min_visual_sec: 8.5`)
* **VO:** "Every takeoff stretches the skin, sending stress flowing across the fuselage. Hit a sharp 90-degree corner... and all that force bottlenecks into one microscopic point."
* **Visual:** `[ X-RAY: ON ]`. Horizontal amber stress streamlines flow across flat wireframe skin, bunching tightly around the square window corners and shifting amber (`#F59E0B`) -> crimson (`#EF4444`). Mini stress bar spikes into red (`3X STRESS`).
* **Header:** `STRESS CONCENTRATION`
* **Motion / Transition:** `xray_scan_06s` in (`mute_bgm_pre_sec: 0.30`); smooth zoom `1.0x -> 1.25x` onto top-right red hotspot.
* **SFX Events:** `xray_sonar_sweep` (`0.0`), `geiger_ticks` (`0.50`), `warning_ping` (`0.82`).

#### Beat 4 — The Round Window Fix (`min_visual_sec: 8.5`)
* **VO:** "Now curve those corners. With no sharp pinch points, the stress glides smoothly around the glass: spreading the load evenly across the skin."
* **Visual:** Split `SHORT_STAGE_BOX` vertically: Top = Square window pulsing red (`FAIL`); Bottom = Oval window where streamlines curve smoothly and turn emerald green (`#10B981`). At `progress = 0.45`, expand Bottom panel to full `SHORT_STAGE_BOX`.
* **Header:** `CURVED CORNERS`
* **Motion / Transition:** `split_wipe_5f` in.
* **SFX Events:** `wipe_whoosh` (`0.0`), `smooth_synth_chime` (`0.35`).

#### Beat 5 — Payoff & Instant Loop (`pad_after_sec: 0.08`)
* **VO:** "After two fatal Comet crashes in 1954, engineers rounded every window: saving countless lives just by deleting four sharp corners."
* **Visual:** Clean wide wireframe jet silhouette; oval windows light up emerald green in a wave from nose to tail.
* **Header:** `4 CORNERS DELETED`
* **Motion / Transition:** `hard_cut` in; slow zoom-out `1.10x -> 1.0x`; cut `0.08s` after "corners."
* **SFX Events:** `triple_confirm_chime` (`0.55`).

---

### SHORT #2: Why Train Wheels Are Secretly Cones
* **Title:** `Why Trains Don't Fly Off Curved Tracks #shorts #engineering #mechanics`
* **Pinned Comment:** `Almost everyone thinks those metal lips steer the train—were you surprised it's actually cone geometry? 👇`
* **Target Runtime:** `~38–41 seconds` (audio-driven)
* **BGM:** Crisp rhythmic mechanical chiptune pulse (120 BPM).
* **Procedural Draw Elements:** Front-view train wheel on rail with flange gap zoom inset, top-down curved track with inner/outer arc math, flat cylindrical wheelset skidding, tapered conical wheelset shifting laterally, glowing diameter comparison circles ($d_{\text{outer}} > d_{\text{inner}}$).

#### Beat 1 — The Hook (`min_visual_sec: 3.8`)
* **VO:** "Most people think train wheels stay on the tracks because of this metal lip. Nope: that's barely even touching."
* **Visual:** Front pixel schematic of wheel on rail. Red circle highlights inner flange; cyan inset magnifier reveals visible gap between flange and rail side with a crisp red `X`.
* **Header:** `NOT THE FLANGE`
* **Motion / Transition:** Zoom `1.0x -> 1.25x` onto the micro-gap at `progress = 0.55`.
* **SFX Events:** `rail_clack` (`0.10`), `ui_error_buzz` (`0.58`).

#### Beat 2 — The Solid Axle Problem (`min_visual_sec: 7.5`)
* **VO:** "Train wheels are locked onto one solid steel axle, so both spin at the exact same speed. On a curve, the outer rail is longer: so flat wheels instantly skid off."
* **Visual:** Top-down curve showing `OUTER` (amber, longer) vs `INNER` (cyan, shorter). Flat cylindrical wheelset enters curve, binds, sparks red, and derails off-track (`SKID`).
* **Header:** `SOLID AXLE PROBLEM`
* **Motion / Transition:** `hard_cut` in; `impact_shake_6f` at `progress = 0.80` on derailment.
* **SFX Events:** `steel_screech` (`0.68`), `sub_thump` (`0.82`).

#### Beat 3 — Conical Geometry Reveal (`min_visual_sec: 8.0`)
* **VO:** "The secret? Train wheels aren't flat cylinders: they're slightly angled cones. Wider on the inside... narrower on the outside."
* **Visual:** `[ X-RAY: ON ]`. Symmetrical wireframe front view of tapered wheelset on twin rails. Amber dimension lines highlight inner radius (`WIDE`) and outer radius (`NARROW`).
* **Header:** `CONICAL GEOMETRY`
* **Motion / Transition:** `xray_scan_06s` in (`mute_bgm_pre_sec: 0.30`); gentle zoom `1.0x -> 1.15x`.
* **SFX Events:** `xray_sonar_sweep` (`0.0`), `pop_tick` (`0.60`, `0.80`).

#### Beat 4 — Automatic Self-Steering (`min_visual_sec: 9.5`)
* **VO:** "Hit a curve, and momentum nudges the axle slightly outward. Now the outer wheel rides its bigger diameter, and the inner wheel rides its smaller one: making the train steer itself."
* **Visual:** Horizontal split inside `SHORT_STAGE_BOX`: Top = Front view shifting `10 px` right so outer wheel hits green `BIGGER` circle and inner wheel hits cyan `SMALLER` circle. Bottom = Top-down curve where conical axle glides smoothly in emerald green with zero sparks.
* **Header:** `AUTOMATIC STEERING`
* **Motion / Transition:** `split_wipe_5f` in.
* **SFX Events:** `wipe_whoosh` (`0.0`), `smooth_rail_hum` (`0.35`), `green_lock_chime` (`0.78`).

#### Beat 5 — Payoff & Instant Loop (`pad_after_sec: 0.08`)
* **VO:** "No computer. No steering wheel. No extra gears: just pure cone geometry guiding thousands of tons of steel down the track."
* **Visual:** Isometric wireframe train gliding smoothly around a glowing emerald S-curve with subtle cyan self-centering vectors beneath each axle.
* **Header:** `ZERO COMPUTERS NEEDED`
* **Motion / Transition:** `hard_cut` in; smooth zoom-out `1.14x -> 1.0x`; cut `0.08s` after "track."
* **SFX Events:** `bell_confirm` (`0.75`).

---

### SHORT #3: How Your Car Turns Without Skidding (The Differential Gear)
* **Title:** `How Your Car Turns Without Skidding #shorts #engineering #cars`
* **Trend Bridge (Mode 2 — Automotive / GTA 6 Driving Physics Wave):** Optional Beat 1 bridge line (*"Whether you're cornering in real life or drifting a supercar in GTA 6, one tire always travels farther than the other..."*) to catch gaming-auto browse traffic without losing evergreen longevity.
* **Pinned Comment:** `Try imagining inventing this in 1827 with zero CAD software—which car mechanism should we X-ray next? 👇`
* **Target Runtime:** `~39–42 seconds` (audio-driven)
* **BGM:** Tight retro synth-groove (122 BPM) synced to ticking gear teeth.
* **Procedural Draw Elements:** Top-down car rounding 90-degree turn with inner/outer tire path arcs, solid rear axle skidding with red smoke, procedural open differential (`render.py` ring gear + carrier + twin amber spider gears + twin cyan side gears), paired live RPM bars (`L` / `R`).

#### Beat 1 — The Hook (`min_visual_sec: 3.8`)
* **VO:** "Every time your car turns a corner, one tire travels farther than the other: so why doesn't your axle snap in half?"
* **Visual:** Top-down car turning 90 degrees. Rear tires trace cyan `SHORT PATH` vs amber `LONG PATH`. Pulsing amber `?` on rear axle center.
* **Header:** `THE TURNING PARADOX`
* **Motion / Transition:** Zoom `1.0x -> 1.20x` onto rear axle center at `progress = 0.65`.
* **SFX Events:** `tire_hum` (`0.05`), `digital_tick` (`0.40`, `0.55`).

#### Beat 2 — Solid Axle Failure (`min_visual_sec: 6.5`)
* **VO:** "Weld both rear wheels to one solid rod, and both spin at the exact same speed: grinding rubber off the road on every single turn."
* **Visual:** Rigid gray steel axle (`L: 50` / `R: 50`). Turning forces inner tire to chatter bright red (`SKID`), emit red smoke pixels, and twist torque arrows around the shaft.
* **Header:** `SOLID AXLE = SKID`
* **Motion / Transition:** `hard_cut` in; `impact_shake_6f` at `progress = 0.60`.
* **SFX Events:** `tire_screech` (`0.55`), `metal_groan` (`0.70`).

#### Beat 3 — Meet the Differential (Driving Straight) (`min_visual_sec: 8.0`)
* **VO:** "Enter the differential: a brilliant cluster of gears hidden in your axle. Driving straight, these center spider gears stay still, pushing both wheels together."
* **Visual:** `[ X-RAY: ON ]`. Procedural CAD cutaway of open differential (`render.py`). Outer ring gear rotates carrier; twin amber `SPIDER GEARS` orbit *without* spinning on their own pins; cyan side gears match (`L: 50 | R: 50`).
* **Header:** `GOING STRAIGHT`
* **Motion / Transition:** `xray_scan_06s` in (`mute_bgm_pre_sec: 0.30`).
* **SFX Events:** `xray_sonar_sweep` (`0.0`), `gear_hum_loop` (`0.25`).

#### Beat 4 — Turning Left (Spider Gears Wake Up) (`min_visual_sec: 11.0`)
* **VO:** "Now steer left. The inside tire slows down... which instantly wakes up the spider gears. As they spin on their own pins, every bit of speed the inside wheel loses goes straight to the outside wheel."
* **Visual:** Left cyan side gear slows (`L: 30`); amber spider gears immediately begin spinning briskly on their own axes with glowing rotation arrows; right gear accelerates in emerald green (`R: 70`). Top cage math flashes cleanly: `30 + 70 = 100`.
* **Header:** `TURNING LEFT`
* **Motion / Transition:** `hard_cut` in; smooth zoom `1.05x -> 1.22x` onto the spinning amber spider gears at `progress = 0.35`.
* **SFX Events:** `ratchet_spin_up` (`0.32`), `confirm_tick` (`0.82`).

#### Beat 5 — Payoff & Instant Loop (`pad_after_sec: 0.08`)
* **VO:** "One engine. Two independent speeds. Zero friction: all solved by four little gears invented nearly 200 years ago."
* **Visual:** Top-down emerald car carving an S-turn with a live mini X-Ray axle inset showing spider gears dynamically reversing spin left and right.
* **Header:** `INVENTED IN 1827`
* **Motion / Transition:** `split_wipe_5f` in; zoom-out `1.12x -> 1.0x`; cut `0.08s` after "ago."
* **SFX Events:** `engine_purr` (`0.15`), `triple_confirm_chime` (`0.78`).

---

### SHORT #4: How an Elevator Stops If Every Cable Snaps (Zero Electricity)
* **Title:** `How an Elevator Stops If Every Cable Snaps #shorts #engineering #safety`
* **Pinned Comment:** `Knowing this uses ZERO electricity makes riding tall elevators way calmer—what machine scares you most? 👇`
* **Target Runtime:** `~39–42 seconds` (audio-driven)
* **BGM:** Suspenseful minimal dark-tech pulse (118 BPM) -> sharp drop on snap -> confident locking rhythm.
* **Procedural Draw Elements:** Vertical shaft blueprint, cab suspended on 4 steel cables snapping sequentially, separate overspeed governor wheel with hinged centrifugal flyweights + outer ratchet ring, bottom serrated safety wedges clamping guide rails.

#### Beat 1 — The Hook (`min_visual_sec: 3.8`)
* **VO:** "What happens if every single cable on an elevator snaps... and the power goes out at the exact same second?"
* **Visual:** Vertical shaft schematic with 4 taut cables. At `progress = 0.45`, all 4 cables shear with red sparks (`SNAP!`) and background dims to dark blueprint (`POWER: 0%`). Cab begins dropping `12 px`.
* **Header:** `ZERO CABLES. ZERO POWER.`
* **Motion / Transition:** `impact_shake_6f` at `progress = 0.48`.
* **SFX Events:** `cable_snap_quad` (`0.42`), `power_down_whine` (`0.68`).

#### Beat 2 — Movie Myth vs. Reality (`min_visual_sec: 5.5`)
* **VO:** "In action movies, you plummet to the basement. In real life, the elevator stops itself in feet: using zero electricity."
* **Visual:** Vertical split: Left (`MOVIES`) red cab drops to crash icon (`FAIL`); Right (`REALITY`) emerald cab drops a few pixels and locks rock-solid mid-shaft (`STOPPED`). Expand Right side at `progress = 0.60`.
* **Header:** `100% MECHANICAL`
* **Motion / Transition:** `hard_cut` in.
* **SFX Events:** `fall_whistle_short` (`0.12`), `heavy_clank_lock` (`0.55`).

#### Beat 3 — The Overspeed Governor (`min_visual_sec: 10.0`)
* **VO:** "Connected to a separate rope at the top of the shaft sits a spinning wheel with weighted metal arms. Drop too fast, and centrifugal force flings those arms outward: jamming straight into ratchet teeth."
* **Visual:** `[ X-RAY: ON ]`. Overspeed governor wheel accelerates clockwise. As speed gauge hits red (`OVERSPEED`), amber outward arrows fling two hinged flyweights open until they slam into outer stationary ratchet teeth (`LOCKED`).
* **Header:** `OVERSPEED GOVERNOR`
* **Motion / Transition:** `xray_scan_06s` in (`mute_bgm_pre_sec: 0.30`); zoom `1.0x -> 1.22x` locking dead on ratchet impact at `progress = 0.80`.
* **SFX Events:** `xray_sonar_sweep` (`0.0`), `wheel_whir_accel` (`0.35`), `ratchet_clack_lock` (`0.80`).

#### Beat 4 — Self-Tightening Wedge Clamps (`min_visual_sec: 10.5`)
* **VO:** "That locked rope yanks up a lever under the floor, shoving two jagged steel wedges against the rails. The harder gravity pulls down... the tighter those wedges bite."
* **Visual:** Close-up X-Ray under cab beside vertical guide rails. Taut green governor rope pulls lever up (`PULL UP`), wedging serrated steel jaws into the gap. Red downward `WEIGHT` vectors convert into massive horizontal emerald `GRIP` vectors as the cab decelerates smoothly to a full stop.
* **Header:** `SELF-TIGHTENING WEDGES`
* **Motion / Transition:** Vertical slide/pan down the taut rope (`4 frames`); smooth downward tracking decelerating to `0 px/frame` at `progress = 0.85`.
* **SFX Events:** `lever_click` (`0.15`), `metal_brake_grind` (`0.40`), `solid_lock_thump` (`0.85`).

#### Beat 5 — Historical Payoff & Instant Loop (`pad_after_sec: 0.08`)
* **VO:** "Elisha Otis proved it in 1854 by cutting his own elevator rope live in front of a horrified crowd: and made modern skyscrapers possible."
* **Visual:** Wide blueprint skyline lighting up bottom-to-top in cyan/emerald with the locked elevator cab glowing safely mid-tower (`1854: SAFE`).
* **Header:** `THE 1854 SKYLINE TRICK`
* **Motion / Transition:** `hard_cut` in; upward pan across glowing skyline; cut `0.08s` after "possible."
* **SFX Events:** `heroic_synth_chord` (`0.45`), `bell_confirm` (`0.82`).

---

### BONUS LIVE-TREND SHORT #5 (Mode 1 Direct Build): Why Lithium Batteries Catch Fire—And How Solid-State Stops It
* **Trend Hook (Q4 2026 Mass-Production Wave):** Rides surging searches for **solid-state EV batteries** while staying 100% pure physics/CAD simulation in `pixel_experiments.py`.
* **Title:** `How Solid-State Batteries Stop Lithium Fires #shorts #engineering #physics`
* **Pinned Comment:** `Would you switch to an EV once solid-state batteries cut charging down to 10 minutes? 👇`
* **Target Runtime:** `~38–40 seconds` (audio-driven)
* **Beat Summary (Ready for `stories/solid-state-dendrites.json`):**
  * **Beat 1 (`min_visual_sec: 3.5`):** Red battery cell cross-section; a tiny metallic needle (`DENDRITE`) pierces the thin center film, triggering a sudden red flash (`SHORT CIRCUIT`). VO: *"Why can one microscopic metal spike turn a lithium battery into a blowtorch?"*
  * **Beat 2 (`min_visual_sec: 7.5`):** Normal charge cycles inside liquid electrolyte. Glowing cyan lithium ions shuttle left-to-right between cathode and anode; over hundreds of fast charges, jagged amber/red lithium needles sprout outward across the liquid (`LIQUID = FLAMMABLE`).
  * **Beat 3 (`min_visual_sec: 8.5` | `xray_scan_06s`):** Trigger `[ X-RAY: ON ]`. Liquid layer swaps to a dense emerald crystalline grid (`SOLID CERAMIC`). Spiky needles press against the solid wall and flatten harmlessly—zero flammable liquid, zero short circuit.
  * **Beat 4 (`min_visual_sec: 8.5` | `split_wipe_5f`):** Top (`LIQUID LI-ION`) = bulky separator + flame risk; Bottom (`SOLID-STATE`) = ultra-thin pure lithium metal anode packing `2X ENERGY` and fast `10-MIN CHARGE` bars filling smoothly in green.
  * **Beat 5 (`pad_after_sec: 0.08`):** Wide blueprint EV battery pack glowing emerald beneath a wireframe car chassis. VO: *"No flammable liquid. No runaway chain reaction: just one solid barrier unlocking the next decade of electric power."*

---

## 9. Long-Form #1 Assembly Map (`16:9` via `render.py` Dual-Format Export)

Once Shorts #1–#4 are validated, run your `--format long` (`640 x 360` -> 3x `1920 x 1080`) export to compile one **6–7 minute flagship video** reusing ~80% of the exact Python drawing functions:

* **Title:** `4 Brilliant Mechanical Tricks That Keep You Alive Every Day`
* **Thumbnail Concept:** Clean `#0B101B` blueprint split. Left: Square airplane window cracking in glowing red. Right: Glowing emerald differential gear + elevator wedge clamp. Bold 2-word cyan/white text: `GENIUS DESIGN`.
* **Episode Structure:**
  1. **`0:00–0:30` | Cold Open:** Rapid 4-clip montage of all four failure sims (*snapping cables, cracking square window, derailing train, skidding axle*) + hook (*"Four tiny geometric tricks that solve impossible problems without a single line of code."*).
  2. **`0:30–1:55` | Chapter 1: Why Airplane Windows Are Round** (Re-render Short #1 in `16:9` + `LONG_TELEMETRY_BOX` stress multiplier gauge + 40s bonus on rounded cabin door corners and the 1954 Comet investigation).
  3. **`1:55–3:20` | Chapter 2: Why Train Wheels Are Secretly Cones** (Re-render Short #2 in `16:9` + `LONG_TELEMETRY_BOX` live $d_{\text{outer}} / d_{\text{inner}}$ ratio + 40s bonus simulating inverted cones immediately throwing a train off the rails).
  4. **`3:20–4:45` | Chapter 3: How Cars Turn Without Skidding** (Re-render Short #3 in `16:9` + live `L/R RPM` gauges + 40s bonus on the open-differential ice trap and how a Limited-Slip Differential fixes it).
  5. **`4:45–6:10` | Chapter 4: How Elevators Stop With Zero Power** (Re-render Short #4 in `16:9` + live velocity/clamping-force readout + 40s bonus on bottom hydraulic buffers and 4–8x cable redundancy).
  6. **`6:10–6:35` | The Engineering Pattern & CTA:** Tie all four together (*"The best engineering doesn't fight physics with software—it uses geometry so physics fixes itself"*) and ask viewers which machine to X-Ray next.
* **Post-Upload Funnel:** In YouTube Studio, attach this Long-Form episode as the **Related Video** on Shorts #1, #2, #3, and #4 so Shorts views convert directly into Long-Form watch hours.

---

## 10. 10-Video Validation Tracker & Monetization Roadmap

Commit to **10 upgraded Shorts (mixing ~60% Trend-Bridged + ~40% Evergreen) + 2 compiled Long-Form videos** on `@The_Motion_Labs` before shifting strategy.

| Metric | Target Benchmark | Code / Script Fix If Below Target |
| --- | --- | --- |
| **Shorts: Stayed to Watch** | `72%+` | Beat 1 looks like a textbook quiz; attach a sharper Trend Bridge hook and start Frame 1 mid-failure (`snapping`, `cracking`, `skidding`) with immediate SFX. |
| **Shorts: Avg. % Viewed (APV)** | `95%+` (on ~40s Shorts) | Verify `QA_RULES` passed (`tail_silence_sec <= 0.15`), bump Kokoro speed to `1.12`, tighten any beat with `allow_pause: true`. |
| **Long-Form: Click-Through Rate (CTR)** | `6%+` | Increase thumbnail contrast: glowing red failure vs. glowing cyan/emerald blueprint fix, 2–3 words max. |
| **Like-to-View Ratio** | `2.5%+` (up from ~0.6%–1.6%) | Ensure the `xray_scan_06s` reveal delivers a genuine "ohhh, that's smart" visual payoff. |
| **Trend vs. Evergreen Lift** | Track 48-hr Browse/Search velocity | Compare Mode 1 (Direct Mechanism) vs. Mode 3 (Seasonal Wrapper) in YouTube Studio **Insights**; double down on top performers. |
| **Sponsor Outreach Trigger** | `15K–25K` avg. long-form views | Pitch *Brilliant.org*, *Onshape*, *PCBWay*, and *Bambu Lab* with a 1-page media kit showing Tier-1 STEM audience share. |
