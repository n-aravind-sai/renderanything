# The Motion Labs (`@The_Motion_Labs`) — Master Implementation Blueprint (v4)

Use the [default story format](../direction.md#default-story-format) and [mandatory production and release checks](the-motion-lab-production-workflow.md#mandatory-production-and-release-checks) for current episodes. After script lock, use the [ComfyUI, Three.js, and Raea production workflow](the-motion-lab-raea-production-workflow.md) for new episodes. The earlier modes, pitch scores, voice settings, timing grids and batch scripts below are historical examples for existing cuts.

## 1. Strategic Role & Positioning (80% Solo Bandwidth)

* **Channel Name:** The Motion Labs
* **Handle:** `@The_Motion_Labs`
* **Role in Portfolio:** **Primary Revenue & Long-Form IP Engine (80% of your weekly time).**
* **Format:** Mechanical cutaway explainers (`9:16` Shorts and `16:9` long-form). Follow the [production workflow](the-motion-lab-raea-production-workflow.md) for new episodes. The Pixel CAD implementation below documents the earlier Python/Pillow renderer.
* **Core Premise:** *Real-world engineering mysteries and counter-intuitive physics—wrapped in human stakes and revealed through clean dark-mode schematics.*
* **Target Audience:** Tier-1 English-speaking curiosity, STEM, gaming, and engineering audiences (US, UK, Canada, Australia).
* **Ready-to-Use Channel Bio:**
  > Why did they laugh at the engineer who shaved train wheels into cones? How does an elevator stop with zero electricity?
  >
  > Hidden engineering tricks and counter-intuitive physics—broken down frame by frame.

---

## 2. The Breakout Formula (Takeaways from Ricks Clips, `@fearpick` & Zack D. Films)

Your early Shorts stalled at ~1,300 views not because of the animation, but because **textbook quizzes** (*"Which bridge holds more coins?"*) lack narrative tension and dead-air tails kill rewatch loops. Breakout faceless channels in late 2026 (**Ricks Clips** at 167M+ views, **`@fearpick`** jumping from 1K to 33K in one week, and **Zack D. Films** at 47M+ per cutaway) prove two distinct, repeatable Short formats:

### Mode A — The 6-Beat "Trojan Horse Mechanism" (historical timing example)
Modeled on **Ricks Clips** (*Why Perfect Railroads Don't Work* — 31.3M; *This Shape Saved Roller Coasters* — 13.4M) and **`@fearpick`** (*The Prisoner Who Washed His Sheet* — 33.3K; *Why Warships Were Painted Like Zebras* — 9.6K). Wrap your dark-mode CAD simulation inside a real-world human conflict so viewers stay for the story and share for the engineering trick:

| Beat | Timing | Purpose | Execution Rule |
| :--- | :--- | :--- | :--- |
| **1. Absurd Action Hook** | `0:00–0:04` | Open mid-action with someone doing something that sounds crazy (or quoting a mocker in character). | Zero intros. Show the weird action immediately; top title disappears after `3.0s`. |
| **2. Stakes Setup** | `0:04–0:12` | Name the high-stakes race, danger, or disaster waiting to happen. | Anchor to real machines (cars, jets, trains, skyscrapers). |
| **3. The Mocker / Naive Design** | `0:12–0:24` | Show the "obvious" design or rival laughing at the hero. | Run your **RED Failure Simulation** (`#EF4444`) so viewers see intuition look right—then crack. |
| **4. Escalation / Crisis** | `0:24–0:36` | Raise tension to maximum right before the failure strikes. | Fast camera punch-in, warning pings, ticking timestamp badge (`1854`, `35,000 FT`). |
| **5. `"You See..."` X-Ray Reveal** | `0:36–0:52` | Trigger **`xray_scan_06s`** and reveal the clean mechanical/physics truth. | Drop your crisp dark-mode CAD cutaway (`#38BDF8` cyan / `#10B981` green / `#F59E0B` amber). |
| **6. Ironic Payoff + Seamless Loop** | `0:52–0:60` | The mockers lose or the disaster stops—and the **final spoken words connect grammatically straight back into Beat 1**. | End `0.08s` after the final syllable so the loop hits invisibly. |

### Mode B — The Fast Direct Cutaway (historical timing example)
Modeled on **Zack D. Films** (*This Invention Made Millions* — 47.1M). Use this when a **trending tech or physics mechanism** (like solid-state EV battery dendrites) doesn't have a historical rival, so the mechanism *itself* starts on Frame 1:
1. **Frame-1 Paradox/Failure (`0–4s`)** -> 2. **Why Normal Tech Breaks (`4–14s`)** -> 3. **X-Ray Fix (`14–28s`)** -> 4. **Real-World Payoff + Loop (`28–36s`)**.

### Critical Anti-Copycat Guardrail (YPP Safety)
Do **not** clone Ricks Clips's or `@fearpick`'s exact scripts/topics (railroad expansion gaps, clothoid roller-coaster loops, Spanish windlass sheet escape, zebra warships). Clones of viral scripts get hit by YouTube's **Reused / Inauthentic Content** filters. Steal the **6-beat tension engine**, **seamless loop**, and **visual pacing**—and apply them strictly to **your own original Python CAD cutaways** (`render.py` and `pixel_experiments.py`).

---

## 3. Visual & Audio Polish Rules (Direct Upgrades From Competitor Audits)

Implement these five rules directly in Python so every video inherits them automatically:

1. **3-Second Title Decay:** Display the bold top hook banner (`SHORT_HEADER_Y`) **only for `0.0s–3.0s`**, then fade/cut it out cleanly. Keeping four text zones on screen for 60 seconds causes visual fatigue.
2. **1–2 Word Bold Whisper Captions:** Switch from long subtitle sentences to **1–2 large bold words at a time** synced via local Whisper (`words.json`). Highlight action/emotion words in Amber (`#F59E0B`), Coral Red (`#EF4444`), or Cyan (`#38BDF8`).
3. **Zero Static Holds (Motion Every 2 Seconds):** Even during narration, continuously animate at least one element: camera micro-zoom (`1.0x -> 1.15x`), rotating gears, flowing force vectors, or popping 2-word milestone badges (`1827`, `1954`, `3X STRESS`).
4. **Theatrical Kokoro Delivery (Kill the "Museum Kiosk" Tone):**
   * Bump speed to `1.10–1.14`.
   * Use a distinct blended narrator voice (`am_michael:0.65,bm_daniel:0.35`).
   * Optional per-beat `"voice_override"` for spoken quotes by mockers/rivals (e.g., `bm_george:0.70,am_adam:0.30` at `speed: 1.15`) so dialogue pops with character contrast just like `@fearpick`.
   * Write punctuation for the ear: colons (`:`) for crisp pauses, ellipses (`...`) for tension beats, short isolated sentences for punchy resets.
5. **Engineered Seamless Loop Closers:** Every Short's final beat must end on a lead-in phrase that grammatically completes into Beat 1's opening sentence, with `tail_pad_sec = 0.08` so there is zero breath between the end and the restart.

---

## 4. `renderanything` Codebase Refactor Spec (v3.1)

Apply these changes across `stories/*.json`, `short_audio.py`, `pixel_experiments.py`, `render_short.py`, and `render.py`.

### A. Upgraded Pipeline Architecture
```text
trend_scout.py (Live RSS + Search Grounding + >= 7/10 Guardrail)
  -> stories/*.json (v3.1 Audio-Driven + 6-Beat Story Arc + Loop Connector)
  -> short_audio.py (Per-beat Kokoro + voice_override + -45 dBFS trim + mandatory Whisper words.json + SFX Kit)
  -> pixel_experiments.py OR render.py (Native 360x640 or 640x360 CAD grid + 3s header decay + 1-2 word captions)
  -> render_short.py OR render.py (3x NEAREST upscale -> FFmpeg MP4 -> Retention, Loop & QA Gate)
```

### B. Audio-Driven Beat Timing Math (`short_audio.py` -> `render_short.py`)
Never hardcode fixed video lengths. Generate Kokoro WAVs **per beat**, strip silence below `-45 dBFS`, and solve exact beat durations before rendering a single Pillow frame:

$$d_{\text{beat}} = \max\!\left(d_{\text{trimmed\_audio}} + d_{\text{pad}},\; d_{\text{min\_visual}}\right)$$

where $d_{\text{pad}} = 0.08\text{ s}$ for interior beats (tighter pacing, zero dead air) and $d_{\text{pad}} = 0.06\text{ s}$ on the final loop beat. Resolve normalized SFX progress $p_{\text{event}} \in [0, 1]$ to exact milliseconds after durations are calculated:

$$t_{\text{sfx\_ms}} = \left(t_{\text{beat\_start}} + p_{\text{event}} \cdot d_{\text{beat}}\right) \times 1000$$

### C. Shared Layout & Palette Constants (`layout_constants.py`)
Import into both `pixel_experiments.py` and `render.py`:

```python
WATERMARK_TEXT = "THE MOTION LABS"  # Exact match to @The_Motion_Labs

PALETTE = {
    "bg": "#0B101B",        # Deep Blueprint Navy
    "grid": "#162033",      # Subtle 1px CAD grid
    "hardware": "#94A3B8",  # Neutral steel / housing
    "outline": "#F8FAFC",   # Crisp white wireframe
    "motion": "#38BDF8",    # Electric Cyan: velocity, flow, X-ray scan
    "danger": "#EF4444",    # Coral Red: skid, crack, failure, rival error
    "solved": "#10B981",    # Emerald Green: engineered fix, locked/safe state
    "accent": "#F59E0B",    # Schematic Amber: key parts, active word highlight
}

# 9:16 SHORTS — Native 360x640 (3x NEAREST -> 1080x1920)
SHORT_W, SHORT_H, SHORT_SCALE = 360, 640, 3
SHORT_SAFE_TOP = 60
SHORT_SAFE_BOTTOM = 490     # Clears bottom title/channel bar
SHORT_SAFE_LEFT = 14
SHORT_SAFE_RIGHT = 298      # Clears right Like/Comment/Share buttons

SHORT_WATERMARK_Y = 38      # 55% opacity small mono watermark
SHORT_HEADER_Y = 68         # Shown ONLY for t <= 3.0s (then cleared!)
SHORT_STAGE_BOX = (14, 102, 298, 418)
SHORT_CAPTION_Y = 446       # 1-2 large bold Whisper-synced words

# 16:9 LONG-FORM — Native 640x360 (3x NEAREST -> 1920x1080)
LONG_W, LONG_H, LONG_SCALE = 640, 360, 3
LONG_WATERMARK_POS = (20, 14)
LONG_HEADER_POS = (20, 34)
LONG_STAGE_BOX = (20, 60, 440, 336)
LONG_TELEMETRY_BOX = (456, 60, 620, 336)
```

### D. Story JSON v3.1 Schema (`stories/*.json`)
```json
{
  "schema_version": "3.1",
  "id": "car-differential-genius",
  "channel": "@The_Motion_Labs",
  "watermark": "THE MOTION LABS",
  "story_arc": "6_beat_genius_wrapper",
  "format": "short_9x16",
  "fps": 30,
  "ui_rules": {
    "header_text": "WHY AXLES DON'T SNAP",
    "header_max_sec": 3.0,
    "caption_style": "1_to_2_words_bold",
    "remove_status_pills": true
  },
  "audio": {
    "voice": "am_michael:0.65,bm_daniel:0.35",
    "speed": 1.12,
    "trim_silence_db": -45,
    "bgm_db": -26.0,
    "vo_target_db": -4.0,
    "sfx_db": -12.0,
    "tail_pad_sec": 0.06,
    "whisper_align": true
  },
  "loop_check": {
    "final_clause": "...which is why rivals couldn't believe it when",
    "opening_clause": "a French watchmaker put clock gears inside a steam wagon's axle."
  },
  "trend_bridge": {
    "source_trend": "Dual-motor EV torque vectoring replacing mechanical axles",
    "bridge_mode": "3_SEC_BRIDGE",
    "rubric_score": 9.75,
    "evergreen_longform_bucket": "4 Brilliant Mechanical Tricks That Keep You Alive"
  },
  "beats": [
    {
      "id": "beat_1_hook",
      "role": "ABSURD_ACTION_HOOK",
      "narration": "a French watchmaker put clock gears inside a steam wagon's axle.",
      "voice_override": null,
      "speed_override": null,
      "badge": "1827",
      "min_visual_sec": 2.4,
      "pad_after_sec": 0.08,
      "allow_pause": false,
      "transition_in": "none",
      "sfx_events": [
        { "kit": "clock_gear_click", "progress": 0.45 }
      ]
    }
  ]
}
```

### E. Automated Retention & Quality QA Gate (`render_short.py` + `render.py`)
Add these hard checks right next to your existing FFmpeg decode test:
```python
QA_RULES = {
    "watermark_exact": "THE MOTION LABS",
    "max_tail_silence_sec": 0.12,        # Protects seamless loop restart
    "max_internal_gap_sec": 0.50,        # Catches dead air unless beat.allow_pause == True
    "require_whisper_sync": True,        # 100% of episodes use words.json
    "max_caption_words_per_pop": 2,      # Enforces 1-2 word bold pop-ins
    "header_clears_by_sec": 3.2,         # Confirms top banner clears stage
    "forbid_lowercase_title": True,      # Enforces Title Case metadata
    "min_concept_fidelity_score": 7.0,   # Matches trend_scout.py guardrail
}
```
* **Contact Sheet Pins:** Always capture `frame 0`, `frame 15` (`0.5s`), `frame 95` (`3.17s` to verify header cleared), every beat midpoint, every `sfx_events` frame, and the **final frame**.

### F. Reusable Procedural Transitions (`transitions.py`)
* **`xray_scan_06s` (`18 frames`):** Glowing `2 px` cyan scan-line sweeps top-to-bottom across `STAGE_BOX`, swapping solid exterior housing for `20%` wireframe + glowing internals + `[ X-RAY: ON ]` HUD badge. Mute BGM for `0.25s` right before entry.
* **`split_wipe_5f` (`5 frames`):** Vertical or horizontal `2 px` cyan divider splits `FAIL (Red)` vs. `FIX (Green)`.
* **`impact_shake_6f` (`6 frames`):** Damped offset `[(+3,-2), (-3,+2), (+2,+1), (-2,-1), (+1,0), (0,0)]` + brief red vignette on mechanical failures.

---

## 5. Trend-Bridging & Upload Priority Rubric

For new ideas, apply the [Motion LAB pitch tests](the-motion-lab-production-workflow.md#1-confirm-the-story) before using the [7.5/10 pitch rubric](the-motion-lab-idea-finding-prompt.md#return-three-pitches-and-recommend-one). A concept needs a documented real-world example, an unusual detail a viewer can see, and a mechanical answer they are unlikely to guess from the title and opening.

**Historical v4 rubric.** The original `trend_scout.py --channel motion_labs` proposal used four scores of up to 2.5 points each and a minimum of 7/10.
1. **Drawable (`0–2.5`):** The moving geometry can be animated repeatably and read at phone size in the selected production workflow.
2. **Failure to Fix (`0–2.5`):** Clear red failure state vs. cyan/green engineered fix.
3. **Current Interest (`0–2.5`):** Live search/browse tailwind (EVs, aviation, high-speed rail, batteries, space).
4. **Evergreen Reuse (`0–2.5`):** Stays accurate in 12+ months and can support a separately approved `16:9` long-form episode.

### Batch #1 Ranked Shipping Queue (Exact Build Order)
| Ship Order | Short | Drawable | Failure to Fix | Current Interest | Evergreen Reuse | Total | Format Mode |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **1** | **Car Differential** | `2.5` | `2.5` | `2.25` | `2.5` | **`9.75/10`** | Mode A (6-Beat Story) |
| **2** | **Airplane Windows** | `2.5` | `2.5` | `2.00` | `2.5` | **`9.50/10`** | Mode A (6-Beat Story) |
| **3** | **Train Wheels** | `2.5` | `2.5` | `1.50` | `2.5` | **`9.00/10`** | Mode A (6-Beat Story) |
| **4** | **Elevator Safety** | `2.5` | `2.5` | `1.25` | `2.5` | **`8.75/10`** | Mode A (6-Beat Story) |
| **5 (Bonus)** | **Solid-State Batteries** | `2.5` | `2.5` | `2.50` | `2.25` | **`9.75/10`** | Mode B (Fast Cutaway) |

---

## 6. Batch #1 Scripts — Historical Examples

Every script below is engineered so the **last line flows grammatically straight into Beat 1** when YouTube Shorts loops.

### SHORT #1 (Ship First — `9.75/10`): The Watchmaker Who Solved Turning Cars
* **Title:** `Why Every Car Still Uses a 1827 Clock Trick #shorts #engineering #cars`
* **Seamless Loop Check:** `[Beat 6]` *"...even modern electric cars still owe their turns to the day..."* -> `[Beat 1]` *"...a French watchmaker stuffed clock gears into a steam wagon's axle."*

| Beat | Narration (Kokoro Ready) | Visual Spec (`SHORT_STAGE_BOX` + Badges) | SFX / Transition |
| :--- | :--- | :--- | :--- |
| **1. Hook** (`0:00–0:04`) | "a French watchmaker stuffed clock gears into a steam wagon's axle." | Top header (`WHY AXLES DON'T SNAP`, clears at `3.0s`). Tiny amber clock gears drop into a rugged steel rear axle. Badge: `1827`. | `clock_gear_click` (`0.45`) |
| **2. Stakes** (`0:04–0:12`) | "Engine builders laughed at him. Why complicate a solid steel rod when one axle already spins both wheels?" | Smug rival builders point at a rigid gray steel shaft spinning two wheels cleanly in a straight line (`L: 50 | R: 50`). | `hard_cut`; `metal_clank` (`0.30`) |
| **3. Mocker Fails** (`0:12–0:22`) | "Until the wagon hit its first sharp turn. On a curve, the outside wheel has to travel way farther than the inside wheel." | Top-down 90-degree turn. Outer tire traces long amber arc; inner traces short cyan arc. Solid axle forces inner tire to chatter bright red (`SKID`) with red smoke. | `impact_shake_6f`; `tire_screech` (`0.65`) |
| **4. Escalation** (`0:22–0:32`) | "Locked to one solid rod, both tires fought the road... tearing off rubber and snapping axles clean in half." | Torque arrows twist violently around the red axle until a jagged crack snaps it in two (`AXLE FAIL`). | `metal_snap_tear` (`0.75`); `sub_thump` (`0.78`) |
| **5. `"You See..."` X-Ray** (`0:32–0:50`) | "You see... his watch gears weren't decoration. Going straight, these center spider gears stay frozen, pushing both wheels together. Turn left, and they wake up: spinning on their own pins to feed extra speed to the outside wheel." | Trigger **`xray_scan_06s`** (`render.py` open differential cutaway). Straight: amber spider gears orbit motionless (`50 / 50`). Turn left: spider gears spin briskly; gauges shift smoothly to `L: 30` (cyan) and `R: 70` (green). Math pop: `30 + 70 = 100`. | `xray_sonar_sweep` (`0.0`); `ratchet_spin_up` (`0.58`) |
| **6. Payoff + Loop** (`0:50–0:58`) | "One engine. Two speeds. Zero skidding. Even modern electric cars still owe their turns to the day..." | Top-down emerald car glides through an S-turn with live mini X-ray differential reversing smoothly. Cut `0.06s` after "day." | `triple_confirm_chime` (`0.40`) |

### SHORT #2 (Ship Second — `9.50/10`): The 4 Corners That Ripped Jets Apart
* **Title:** `Why Airplane Windows Are NEVER Square #shorts #engineering #aviation`
* **Seamless Loop Check:** `[Beat 6]` *"...which is why engineers still tell the story of how..."* -> `[Beat 1]` *"...four tiny 90-degree corners tore the world's first jetliners apart."*

| Beat | Narration (Kokoro Ready) | Visual Spec (`SHORT_STAGE_BOX` + Badges) | SFX / Transition |
| :--- | :--- | :--- | :--- |
| **1. Hook** (`0:00–0:04`) | "four tiny 90-degree corners tore the world's first jetliners apart." | Header (`WHY WINDOWS ARE ROUND`, clears at `3.0s`). 1954 fuselage window corner flashes red and rips diagonally. Badge: `1954`. | `impact_shake_6f`; `metal_snap_tear` (`0.55`) |
| **2. Stakes** (`0:04–0:13`) | "In 1952, Britain launched the Comet: the fastest, sleekest passenger jet on Earth. Its designers gave passengers big, stylish square windows." | Clean blueprint Comet jet climbs upward. Passengers admire a crisp rectangular window frame. Badge: `35,000 FT`. | `hard_cut`; `jet_hum` (`0.10`) |
| **3. Crisis** (`0:13–0:23`) | "At 35,000 feet, outside air is razor thin: so every flight pumped the cabin full of air like an aluminum balloon. Expand. Shrink. Repeat." | Circular fuselage cross-section flexing `+4%` cyclically with cyan outward arrows. Flight cycle counter ticks `1 -> 500 -> 1,000`. | `pneumatic_hiss` (`0.35`); `metal_creak` (`0.75`) |
| **4. Escalation** (`0:23–0:32`) | "Two jets vanished out of clear blue skies. Investigators dragged wreckage off the ocean floor... and stared straight at a square corner." | Radar blip blinks out (`SIGNAL LOST`); spotlight zooms tight onto a square window corner pulsing crimson red. | `radar_ping` (`0.20`); `warning_ping` (`0.80`) |
| **5. `"You See..."` X-Ray** (`0:32–0:49`) | "You see... stress flows through metal like water in a pipe. Hit a sharp 90-degree corner, and all that force bottlenecks into one microscopic point: multiplying stress three times over. Round the corner... and stress glides smoothly around the glass." | Trigger **`xray_scan_06s`**. Amber stress streamlines bunch violently into red at square vertices (`3X STRESS`). **`split_wipe_5f`** reveals oval window below turning streamlines smooth emerald green. | `xray_sonar_sweep` (`0.0`); `geiger_ticks` (`0.40`); `smooth_synth_chime` (`0.78`) |
| **6. Payoff + Loop** (`0:49–0:57`) | "Deleting four sharp corners saved millions of flyers—which is why engineers still tell the story of how..." | Full wireframe jet silhouette lights up oval windows emerald green from nose to tail. Cut `0.06s` after "how." | `triple_confirm_chime` (`0.45`) |

### SHORT #3 (Ship Third — `9.00/10`): Why Train Wheels Are Secretly Cones
* **Title:** `Why Trains Don't Fly Off Curved Tracks #shorts #engineering #physics`
* **Seamless Loop Check:** `[Beat 6]` *"...without a single computer—all because..."* -> `[Beat 1]` *"...engineers refused to build flat wheels for a 10,000-ton train."*

| Beat | Narration (Kokoro Ready) | Visual Spec (`SHORT_STAGE_BOX` + Badges) | SFX / Transition |
| :--- | :--- | :--- | :--- |
| **1. Hook** (`0:00–0:04`) | "engineers refused to build flat wheels for a 10,000-ton train." | Header (`NO STEERING WHEEL`, clears at `3.0s`). Front schematic zooms on tapered wheels sitting on twin rails; red `X` over a flat cylinder. | `rail_clack` (`0.20`) |
| **2. The Myth** (`0:04–0:13`) | "Most people think this inner metal lip keeps trains on the track. Look closer: there's an air gap. That lip barely even touches." | Cyan magnifier zooms into the wheel flange revealing clear empty air between flange and rail side (`GAP`). | `ui_error_buzz` (`0.65`) |
| **3. Naive Failure** (`0:13–0:24`) | "Here's the trap. Both wheels are welded to one solid axle, so they spin identically. Hit a curve where the outer rail is longer... and flat wheels instantly bind and jump the track." | Top-down curve (`OUTER: LONG` amber vs. `INNER: SHORT` cyan). Flat wheelset sparks crimson red and derails (`SKID`). | `impact_shake_6f`; `steel_screech` (`0.65`) |
| **4. `"You See..."` X-Ray** (`0:24–0:46`) | "You see... train wheels aren't flat cylinders: they're subtly angled cones. Wider on the inside, narrower on the outside. Hit a bend, and momentum nudges the axle outward. Instantly, the outer wheel rides its bigger diameter while the inner rides its smaller one: making the axle steer itself." | Trigger **`xray_scan_06s`**. Wireframe cone profile highlights `WIDE` vs. `NARROW`. **`split_wipe_5f`**: Top axle slides `10 px` outward showing glowing green `BIG` vs. cyan `SMALL` contact circles; bottom train glides smoothly around S-curve in green. | `xray_sonar_sweep` (`0.0`); `pop_tick` (`0.35`); `green_lock_chime` (`0.82`) |
| **5. Payoff + Loop** (`0:46–0:54`) | "No steering wheel. No differential gears. Just pure cone geometry guiding steel around curves without a single computer—all because..." | Isometric wireframe bullet train carving an emerald curve with glowing self-centering cyan vectors. Cut `0.06s` after "because." | `bell_confirm` (`0.55`) |

### SHORT #4 (Ship Fourth — `8.75/10`): The Man Who Cut His Own Elevator Rope
* **Title:** `He Cut His Own Elevator Rope Live on Stage #shorts #engineering #history`
* **Seamless Loop Check:** `[Beat 6]` *"...making every modern skyscraper possible the second..."* -> `[Beat 1]` *"...he yelled 'cut the rope!' four stories above a horrified crowd."*

| Beat | Narration (Kokoro Ready) | Visual Spec (`SHORT_STAGE_BOX` + Badges) | SFX / Transition |
| :--- | :--- | :--- | :--- |
| **1. Hook** (`0:00–0:04`) | "he yelled 'cut the rope!' four stories above a horrified crowd." | Header (`ZERO ELECTRICITY`, clears at `3.0s`). Badge: `1854`. An axe shears the single taut hoist cable above a platform; sparks flash red. | `impact_shake_6f`; `cable_snap_quad` (`0.40`) |
| **2. Stakes** (`0:04–0:13`) | "In 1854, nobody trusted tall buildings because one snapped rope meant certain death. So inventor Elisha Otis stepped onto his own hoist in New York... and had his assistant swing an axe." | Crowd silhouettes gasp below a tall wireframe tower; Otis stands calm on the platform (`40 FT UP`). | `hard_cut`; `crowd_gasp` (`0.60`) |
| **3. Movie Myth vs. Drop** (`0:13–0:21`) | "The rope snapped. The crowd screamed. The platform dropped just a few inches... and locked rock-solid in mid-air. Zero electricity." | Platform drops `10 px` in red, then flashes emerald (`STOPPED`) with a heavy mechanical shockwave. | `fall_whistle_short` (`0.15`); `heavy_clank_lock` (`0.58`) |
| **4. `"You See..."` X-Ray** (`0:21–0:46`) | "You see... Otis rigged a mechanical trap—and modern elevators use an even smarter version. A spinning overspeed wheel at the top carries hinged metal arms. Fall too fast, and centrifugal force flings them into ratchet teeth, yanking a lever under the floor. Two serrated steel wedges bite the rails: so the harder gravity pulls down... the tighter it locks." | Trigger **`xray_scan_06s`**. Top overspeed governor accelerates, flings amber flyweights into outer ratchet teeth (`LOCKED`). Pan down taut green rope to under-cab serrated wedges: red downward `WEIGHT` arrows convert into massive horizontal emerald `GRIP` arrows halting motion dead. | `xray_sonar_sweep` (`0.0`); `ratchet_clack_lock` (`0.48`); `solid_lock_thump` (`0.88`) |
| **5. Payoff + Loop** (`0:46–0:54`) | "Otis tipped his hat and said, 'All safe, gentlemen'—making every modern skyscraper possible the second..." | Blueprint New York skyline lights up bottom-to-top in glowing cyan/emerald with the locked cab safe mid-tower. Cut `0.06s` after "second." | `heroic_synth_chord` (`0.35`); `bell_confirm` (`0.75`) |

### BONUS SHORT #5 (Mode B Fast Cutaway — `9.75/10` Live Trend): Solid-State Batteries vs. Lithium Fires
* **Title:** `How Solid-State Batteries Stop Lithium Fires #shorts #engineering #ev`
* **Runtime:** `~34s` (Fast Zack D. Films cutaway pace, no rival story needed).
* **Seamless Loop:** End on *"...just one solid ceramic wall stopping the exact chain reaction where..."* -> loops into *"one microscopic metal spike turns a lithium battery into a blowtorch."*
* **Visuals (`pixel_experiments.py`):** Red cell cross-section -> spiky lithium `DENDRITE` punctures liquid separator (`SHORT CIRCUIT`) -> **`xray_scan_06s`** swaps liquid for dense emerald ceramic grid (`SOLID BARRIER`) flattening the spike harmlessly -> **`split_wipe_5f`** compares `LIQUID LI-ION` vs. `SOLID-STATE (10-MIN CHARGE)`.

---

## 7. Long-Form #1 Compilation & 10-Video Validation Tracker

### Long-Form #1 (`render.py --format long` -> `640 x 360` -> `1920 x 1080`)
* **Title:** `4 Genius Mechanical Tricks That Keep You Alive Every Day`
* **Structure (`6–7 min`):** `0:00–0:30` Cold Open montage -> `0:30–1:55` Car Differential (+ Open Diff on Ice vs. LSD bonus) -> `1:55–3:20` Airplane Windows (+ Comet investigation bonus) -> `3:20–4:45` Train Wheels (+ Inverted Cone derailment sim) -> `4:45–6:10` Elevator Safety (+ Hydraulic buffer bonus) -> `6:10–6:35` Closing pattern & CTA.
* **Post-Upload:** Link this Long-Form video as the **Related Video** on Shorts #1–#4 to convert Shorts views directly into **4,000 Long-Form Watch Hours**.

### Ordered Codebase & Launch Checklist
1. Build `layout_constants.py` (with `header_max_sec = 3.0`, `THE MOTION LABS`, `PALETTE`, and `SHORT_CAPTION_Y`).
2. Upgrade `short_audio.py` (per-beat Kokoro `speed=1.12`, voice blend + `voice_override`, `-45 dBFS` trim, `tail_pad_sec=0.06`, mandatory Whisper `words.json`).
3. Upgrade `pixel_experiments.py` & `render.py` (`1–2` word bold captions, 3-second header clear, `xray_scan_06s`, `--format short|long`).
4. Add `QA_RULES` to `render_short.py` and regression-test on `magnet-brake.json`.
5. For each current release, apply the [production and release checks](the-motion-lab-production-workflow.md#mandatory-production-and-release-checks). Track Stayed to Watch, average percentage viewed, and likes per view. Compare episodes at the same time since release.
