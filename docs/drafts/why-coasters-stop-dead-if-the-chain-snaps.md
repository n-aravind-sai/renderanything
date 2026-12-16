# Episode #54 Script & Shot Approval — Why Coasters Stop Dead If the Chain Snaps

**Status:** Approved & Delivered — Rebuilt (`Option B` opening, curved fiberglass coaster/track/oval-chain/station/trees + custom blocky riders with animated facial expressions, `91w` `ChatterboxTTS` audio at `148.0 WPM` / `36.900 s` with `115 Hz +8.0 dB` chest bass, Hard Human Look Gate passed, `raea check` `0` errors, `short_review.py qa --strict` `QA_GATE PASS`).

---

## 1. Real-World Engineering & Reference Video Audit

- **Mechanical Sources & Field References Reviewed:**
  - *Why Roller Coasters Click* (`f8Mm4E5rjDc`, `518,252` views) & *Chain Lift Hills: Explained* (`06jLTR6NVrM`, `141,609` views) plus **ASTM F2291** / B&M & Intamin under-bogie clearances.
  - **Key Engineering Takeaways Carried Into Geometry:**
    1. **Two Distinct Underside Mechanisms:** A pivoting central **chain dog** sits in the steel trough catching the moving lift chain, *separate* from the **anti-rollback (ARB) dogs** running beside/parallel over a stationary saw-tooth steel **ratchet rack** bolted down the spine.
    2. **ASTM F2291 Staggered Redundancy:** Coasters do not rely on a single pawl—at least **two independent staggered ARB dogs** drag along the saw-tooth rack so at least one dog is always seated cleanly behind a vertical tooth face, stopping backward drift within **~2 inches** even if the lift chain snaps completely.
    3. **Visible Stakes Context:** Tight unbanked loading station turns sit directly below the lift hill base (referenced cleanly in the wide background so the consequence feels immediately real).
  - **How Our Cut Beats Reference Videos:** Both reference videos are `3–12 minute` landscape essay videos opening with textbook narration (*"Chain lift hills are an extremely common element..."*). Ours opens inside immediate human lift-hill snap panic, isolates the distinct chain-dog vs staggered dual-ARB action in bright cel-shaded Three.js cutaway, and settles it with a side-by-side `DOGS OFF` vs `DOGS ON` fixed red-notch proof.

---

## 2. Two Distinct Opening Actions (`0:00–0:03.30`) — Choose One

- **Option A — First-Person Front-Row Rider POV Looking Up Skyward Track (`Pure Driver/Zack D Involvement`)**
  - **Visual (`0.0s–3.3s`):** Camera sits right between custom-built gloved hands gripping a bright signal-orange coaster restraint lap bar in seat #1, angled up `50°` tubular steel rails against clear blue theme-park sky as distant station awnings fall away beneath the rails. Lift chain links pull rapidly down the central steel trough (`clack-clack-clack`), then at `1.6s` a highlighted stressed chain link snaps sharply in two right in front of the coaster nose—train jerks motionless!
  - **Tradeoff:** Maximum 1st-person viewer adrenaline, though the train body silhouette itself stays mostly cropped off-screen behind the restraint bar at `0.0s` muted.
- **Option B (`Recommended`) — 3/4 Low Side-Front Tracking Shot on Lead Car + Bespoke Gripping Rider + Snapping Chain**
  - **Visual (`0.0s–3.3s`):** Camera tracks close alongside the right-front 3/4 nose of a cobalt-blue & off-white steel coaster lead car climbing crisp `50°` support pylons high above the crowded miniature loading station below. Inside row #1 sits our **custom-built stylized low-poly rider** (`torso + articulated head turning nervously back down the hill + arms/hands gripping the orange restraint bar`). Beneath the nose bogie, the heavy tensioned lift chain **snaps cleanly apart (`1.6s`)** and whips down the trough while the lead car freezes dead mid-hill (`subtle orange focus halo` stripped on `--cover` + crisp `"CHAIN SNAPS AT 200 FT"` pill).
  - **Why Recommended:** Immediately guarantees phone-size sound-off comprehension by `0:02` (identifiable coaster train + rider panic + steep drop + exposed chain failure) AND exports a crystal-clear clickable `--cover` still without abstract cropping.

---

## 3. Custom Episode Character & World Spec (Reference-Only Rule)

- **Bespoke Rider Model (Custom Three.js / Blender Geometry):**
  - Strictly treats `assets/models/` and `field-technician.blend` as **silhouette/proportion references only (`0` raw library imports)**.
  - Custom-built stylized cel-shaded park rider seated in Row #1 (and silhouette companions in Row #2): casual teal/warm-gray jacket torso, articulated neck + clean head turn looking upward on climb -> darting downward in panic after chain snap -> relaxing at payoff, plus two-piece hinged arms + hands anchored firmly around the cobalt/orange lap restraint bar.
- **World, Lighting & Color Roles (`scene.lighting` `exposure: 1.18, ambient: 0.36, hemi: 1.15`):**
  - Bright sunny theme-park morning sky backdrop (`ComfyUI` clean painted horizon + distant coasters/trees, zero noisy clutter near rails) + structural coaster tower bents, tight station loop at base, and tubular cobalt/slate track spine.
  - **Color Discipline (`direction.md`):** Cobalt-blue coaster car & track rails, matte slate support pylons & ground, **Signal Orange** lap bar, saw-tooth ratchet teeth & ARB dogs, **Coral Red** snapped chain hazard & red lock notch, **Cyan** force/slip arrows & `"DOGS OFF"` vs `"DOGS ON"` highlight.

---

## 4. Exact 10-Beat Locked Script & `[ON SCREEN]` Action Plan (`91` words · `~33.38 s` · `ChatterboxTTS 0.86x` single-pass)

| Beat ID | Time Est. | Words / Pad | Exact Spoken Narration | `[ON SCREEN]` Visual Action & Camera Move | Foley / Audio Cue |
|---|---|---|---|---|---|
| **1. `opening`** | `0:00–0:03.30` | `9w` / `0.08s` | *"Your 200-foot coaster chain snaps, but nobody falls backward."* | **Option B (or A):** Steep 50° climb above station; rider clutches lap bar; central lift chain snaps cleanly at `1.6s` with spark burst and car jerks frozen. | Heavy chain tension + metallic `CLACK` rhythm -> sudden sharp **`KRAK`** snap + whip! |
| **2. `witness`** | `0:03.30–0:06.60` | `9w` / `0.08s` | *"Without engine brakes, fifty steep degrees should drop you."* | Tight cut onto row-1 rider whipping head down nervously past track side rails toward the tight loading station curve far below (`50°` incline callout). | Tense open high-altitude wind gust + creaking steel groan |
| **3. `problem`** | `0:06.60–0:09.90` | `9w` / `0.08s` | *"Look beneath the car: that broken chain hangs loose."* | Registered cut under nose bogie + translucent cutaway fairing: central **chain dog** drops free as broken slack chain slides harmlessly down the trough. | Slack chain clatter sliding away down steel channel |
| **4. `consequence`** | `0:09.90–0:13.56` | `10w` / `0.08s` | *"And smooth guide wheels offer zero grip up steel rails,"* | Side close-up zooming onto clean polyurethane running wheels & under-rail up-stop wheels flashing red slip arrows along smooth tubular rail. | High-pitched rubber/steel freewheel spin hum |
| **5. `runaway`** | `0:13.56–0:16.86` | `9w` / `0.08s` | *"normally hurling ten tons backward straight toward the station."* | Pull slightly back to ghosted/simulated unguarded runaway car shooting backward down `50°` toward station (`red threat path + alarm flash`). | Rising runaway wheel roar + sudden station danger horn swell |
| **6. `fix_ratchet`** | `0:16.86–0:20.52` | `10w` / `0.08s` | *"So engineers bolt saw-tooth steel ratchets straight down the spine."* | Registered cut to crisp bright **signal-orange saw-tooth steel ratchet rack** running parallel beside the chain trough down the track spine (`SAW-TOOTH RATCHET` pill). | Crisp mechanical latch highlight click |
| **7. `fix_dogs`** | `0:20.52–0:23.82` | `9w` / `0.08s` | *"Two staggered anti-rollback dogs click rhythmically over slanted teeth,"* | Orthographic side cutaway of car frame rolling gently forward up teeth: **two offset steel ARB dogs** (`front` & `rear` staggered `0.5` tooth pitch!) pivot up slanted ramps and drop cleanly tooth by tooth. | **Iconic crisp `CLACK... CLACK... CLACK...`** synced on each dog drop frame! |
| **8. `fix_lock`** | `0:23.82–0:27.12` | `9w` / `0.08s` | *"then bite dead flat the millisecond your train reverses."* | Track reverses barely `2 inches`: primary dog slams dead flat against the vertical tooth wall (`STAGGERED DUAL DOGS` pill) with golden compression flash; secondary sits poised halfway over next tooth. | Heavy dead-stop steel **`CLANG!`** impact lock! |
| **9. `matched_proof`** | `0:27.12–0:30.76` | `10w` / `0.06s` | *"Watch this red notch: dogs off crashes; dogs on freezes,"* | Stacked side-by-side comparison (`DOGS OFF` top track vs `DOGS ON` bottom track) aligned to identical fixed **yellow spine seam + red notch target**: off rockets backward off frame; on stops dead in 2 inches. | Dual matched cue: unguarded whoosh/crash vs sharp single **`CLANG!`** lock |
| **10. `payoff_loop`** | `0:30.76–0:33.38` | `7w` / `0.12s` | *"holding every rider safely inside two inches."* | Smooth pull back to Option B (or A) stationary front car with relieved rider relaxing hands cleanly, matching `0:00` incline position & sky into seamless loop. | Settling wind hush + soft coaster ascent click leading cleanly into `0:00`! |

- **Title (`41` chars, clean Title Case, 0 `#`):** `Why Coasters Stop Dead If the Chain Snaps`
- **Pinned Comment Draft:** *"That loud clicking up a roller coaster lift hill is actually two staggered steel dogs locking tooth by tooth. Have you ever stopped halfway up a steep climb?"*

---

## 5. Production & QA Verification (Rebuilt & Delivered `2026-12-08`)

- **Audio (`job.json` + `channel_audio.py`):** Paired beat groups (`[[0, 1], [2, 3], [4, 5], [6, 7], [8, 9]]`) at `speed: 0.78`, `gap_sec: 0.14`, `WARM_VOICE_FILTER` (`115 Hz +8.0 dB` warmth), `36.8966 s` (`91` words = `148.0 WPM`, `61.9%` `65–180 Hz` bass share), clean aligned SFX & `captions.srt`.
- **Hard Human Look Gate (`look-gate.json`):** `7` rebuilt `check_stills` (`15,251,349,582,824,941,1105`) verified (`raea check` `0` errors) and explicitly approved by user before `preview` and `master`.
- **Preview & Picture Review:** `0.35x` `motion-proof-muted.mp4` (`378x672`, `1107f`, `36.900s`, `QA_GATE PASS`, `PREVIEW_LOOP_DELTA_MEAN=2.60`) + `motion-proof-with-sound.mp4` (`-14.1 LUFS`, `LRA 1.6 LU`, `Peak -2.0 dBFS`, `raea check` `0` errors) recorded in `renders/previews/motion-lab-coaster-rollback/picture-review.json`.
- **Master (`1080x1920`, `30 fps`, `1107f`, `36.900s`):** `why-coasters-stop-dead-if-the-chain-snaps.mp4` (`24.5 Mbps`, `108.7 MB` / `114,006,592` bytes, `-14.03 LUFS`, `-2.09 dBTP`, `raea check` `0` errors / `3` warns, `QA_GATE PASS`, `luma=0.528`, `contrast=0.206`, `sat=0.430`, `MASTER_LOOP_DELTA_MEAN=4.69`).
- **Cover (`1080x1920`, frame `22`, `cover: true`):** `mean luma 0.55`, `p01 0.20`, `0.0% clip white`, `0.0% crush black` (`2,793,089` bytes).
- **Delivered Paths:**
  - `C:\clipping\The motion lab\why-coasters-stop-dead-if-the-chain-snaps.mp4`
  - `C:\clipping\The motion lab\thumbnails\why-coasters-stop-dead-if-the-chain-snaps.png`
  - `C:\clipping\The motion lab\captions\why-coasters-stop-dead-if-the-chain-snaps.srt`
