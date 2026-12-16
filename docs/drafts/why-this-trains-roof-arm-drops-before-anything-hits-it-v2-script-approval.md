# Why This 10 Bar Train Arm Drops Before Anything Hits It (v2 Script Rewrite)

**Status:** Draft v2 updated to pass **all tightened competitor & retention gates** (`script_gate.py --strict --strict-warns`: `0 errors, 0 warns`; supersedes the December 6 `31.40 s` / `80`-word v1 cut that dropped at `0:17` with `55.2%` APV and `59.5%` Stayed to Watch). Target **Three.js + ComfyUI + Raea** pipeline (`video_workflows/motion_labs_3d/three_pipeline.py`).

## Clean Packaging Metadata

- **Title (Clean Title Case, 0 hashtags, `54` chars):** `Why This 10 Bar Train Arm Drops Before Anything Hits It`
- **Description (hashtags stay here, never in title):**
  ```text
  A cracked carbon strip on top of a high-speed train can snag an overhead hanger unless the roof arm drops first. Instead of an electronic sensor, engineers pressurized the strip itself at up to 10 bar: one fracture vents air, trips the automatic dropping valve, and springs pull the entire arm clear.

  #Engineering #Trains #Railways #Mechanics #HowItWorks
  ```
- **Pinned Comment (`pinned_comment` in `job.v2.json`):** `The hollow 10 bar channel runs straight inside the brittle carbon wear strip itself—why do you think engineers trusted trapped air instead of a digital sensor?`

---

## Strict Gates Applied (Priority Over Legacy Presets)

| Gate | Legacy v1 / First Draft | Upgraded v2 Standard | How v2 Satisfies It |
|---|---|---|---|
| **Opening Speed** | `4.53s` / `14–15w` openers | `<= 11w` / `<= 3.55s` warn, `<= 13w` error | **`10w` (`~3.49s` raw, `~2.9s` tightened)** contradiction-first hook (`Before anything hits—...`) |
| **Visual Beat Cadence** | `18s` static camera (`beats_1.jpg`); `7.4s` single beat | Every beat after hook `<= 12w` / `<= 3.8s` (`<= 14w / 4.6s` error) | **7 micro-beats (`7–10w` each)** forcing distinct macro/cutaway/valve state changes every `2.0–3.6s` |
| **Cutaway Spoiler** | Early schematic drift | Exterior roof first (`0:00–0:06.8`), cutaway at `0:06.9` | Wide roof + snag first, peel-cutaway at Beat 3 (`0:06.9`), proof valve at Beat 5 (`0:13.3`) |
| **Brightness / Look** | `exposure: 1.0`, `ambient: 0.25` (`luma=0.309, sat=0.286`) | `exposure >= 1.12`, `ambient >= 0.32`, `hemi >= 1.0`, `qa --strict` (`luma >= 0.36`, `sat >= 0.30`) | `job.v2.json` upgraded to `exposure: 1.18`, `ambient: 0.36`, `hemi: 1.15`, `sun: 2.35`, `rim: 0.85` |
| **Pacing / Silence** | `0.90x` speed, `0.22–0.55s` gaps | `speed >= 1.0`, `pad <= 0.14s`, `voice.tighten` RMS strip | `af_heart` at **`1.06x`** + `tighten` (`gap_sec: 0.07`, `tail_sec: 0.05`) -> `~20.5–21.5s` final |
| **Captions & Foley** | `2w` (`<1.0s` warning), synth cues only | `words_per_cue: 4`, `min_cue_sec: 1.0`, `>= 4` synced `sfx.cues` | `8` beat-synced `sfx.cues` in `job.v2.json` with `foley_fetch.py` / `raea make sao` replacements |

---

## Hook Contenders (`hookscore.py` Verified)

> Priority rule: Short spoken hooks under **11 words (`<= 3.55s` raw)** override longer academic phrasing. Option A (`14` words naming `EN 50206`) scores `73/100 STRONG` numerically on general YouTube weights, while **Active Option B (`10` words)** clears BOTH `hookscore` (`67 WORKABLE`) AND the strict Short speed gate (`<= 11w`, `0 errors, 0 warns` in `script_gate.py --strict --strict-warns`).

| Hook Option | Exact Spoken Opener | Words | `hookscore.py` | Gate Status |
|---|---|---|---|---|
| **Active (Recommended Shorts Gate)** | *"Before anything hits—why does your 10 bar train arm drop?"* | `10w` | **67/100 (`WORKABLE`)** | **PASS (`0 errors, 0 warns`)** |
| Alt B (Neutral Question) | *"Why does your 10 bar train arm drop before failure?"* | `10w` | **67/100 (`WORKABLE`)** | **PASS (`0 errors, 0 warns`)** |
| Alt C (`hookscore` max ref — fails strict speed gate) | *"Why did EN 50206 pressurize your train's roof strip to 10 bar before one crack fails?"* | `15w` | **73/100 (`STRONG`)** | Rejected by strict `slow-hook` gate (`> 13w`) |

---

## Locked Micro-Beat Script & `[ON SCREEN]` Proof (`64` words, `7` micro-beats, `~23.1s` raw / `~21s` tightened)

| Beat ID & Window | Words / Pad | Exact Spoken Line | `[ON SCREEN]` Visual State & Camera Move | Synchronized Audio / Foley Cue |
|---|---|---|---|---|
| **1. `opening`** (`0:00–0:03.5`) | `10w` / `0.10s` | *"Before anything hits—why does your 10 bar train arm drop?"* | Wide 3/4 roof of bright speeding passenger train approaching overhead gantry hanger; small chip spark flashes on upper collector at `0:01.0`, arm starts dropping early at `0:01.8` (no interior X-ray spoiler yet). | `whoosh-fast-medium` (`+0.10s`) / replace with `foley_fetch` `electric spark arc` |
| **2. `problem`** (`0:03.6–0:07.1`) | `10w` / `0.10s` | *"At speed, a cracked strip catches wires and snaps hangers."* | Snap tight onto solid orange block (`SOLID CARBON STRIP`) slamming an overhead dropper hanger; hanger bracket flexes under coral-red load flare. | `impact-heavy-hard` (`+0.35s`) / replace with `foley_fetch` `heavy metal latch slam` |
| **3. `rehook_cutaway`** (`0:07.2–0:10.7`) | `10w` / `0.10s` | *"Sensors react too slowly, so engineers hollow the strip itself."* | `0.4s` smash-peel cutaway slicing along the sacrificial carbon block to reveal the sealed internal gallery bore directly inside the contact zone. | `mechanical-latch-light` (`+0.15s`) |
| **4. `pressurize`** (`0:10.8–0:13.6`) | `8w` / `0.10s` | *"And lock ten bar of air right inside."* | Gallery fills electric cyan; `10 BAR` dial needle snaps crisp to green/cyan pressurized mark. | `mechanical-slider-light` (`+0.25s`) / pair with `raea make sao` compressor lock |
| **5. `proof_vent`** (`0:13.7–0:16.9`) | `9w` / `0.08s` | *"Watch the crack: trapped air vents out at once,"* | Freeze onto crack side cutaway at `1/4x` speed: cyan jet blasts cleanly out as white vent plume (`<Smoke>` / pressure drop gauge). | `transform-deflate` (`+0.30s`) / replace with `foley_fetch` `pneumatic air release hiss` |
| **6. `proof_valve`** (`0:17.0–0:20.6`) | `10w` / `0.08s` | *"tripping this valve so return springs yank the arm down—"* | Track pressure drop directly to brass plunger (`DROP VALVE`) snapping open; lower coil springs yank pantograph arms sharply clear beneath the red safety line. | `mechanical-switch-heavy` (`+0.20s`) + `move-spring` (`+1.10s`) |
| **7. `payoff_loop`** (`0:20.7–0:23.1`) | `7w` / `0.12s` | *"clearing live wires by inches right before"* | Smooth wide pullback to speeding train roof gliding safely beneath the intact gantry hanger, matching train speed and framing seamlessly back into `0:00`. | `whoosh-fast-soft` (`+0.40s`) sweeping cleanly into frame `0` |

## Freesound / SAO Sourcing Queries (`foley_fetch.py` / `raea setup-audio`)

- `"pneumatic air release hiss"` (`--max-duration 2`) → `proof_vent` (`air_vent`)
- `"electric spark arc"` (`--max-duration 1.5`) → `opening` chip spark (`+0.10s`)
- `"heavy metal latch slam"` (`--max-duration 1.5`) → `problem` hanger snag (`+0.35s`)
