# Why This 737-200 Flies With a Gravel Ski (Upgraded Script & Staging Brief)

**Status:** Produced & QA-verified (`script_gate.py`: `62w`, `~22.8s`, `0 errors, 0 warns`; `hookscore.py`: **70/100 `WORKABLE`**; `raea check`: `0 errors, 2 warns`; `short_review.py qa --strict`: `QA_GATE PASS`). Target **Three.js + ComfyUI + Raea** pipeline (`video_workflows/motion_labs_3d/three_pipeline.py`).

## Clean Packaging & References

- **Title (`43` chars, Title Case, 0 hashtags):** `Why This 737 Carries a Ski Above Gravel`
- **Pinned Comment (`pinned_comment`):** `With modern engines hung even lower on newer 737s, what happens if you try landing one on these unpaved Arctic gravel strips without a kit like this?`
- **Real-World Documentation & Closest Coverage:**
  - Boeing documents the 737-200 nose-gear gravel deflector ("ski") and engine bleed-air vortex dissipators for unpaved runways ([Boeing deflector photo](https://secure.boeingimages.com/archive/737-200-Landing-Gear-with-Gravel-Deflector-Device-2F3XC5OHC5W.html), [Boeing 737 airport planning manual](https://www.boeing.com/resources/boeingdotcom/commercial/airports/acaps/737_RevA.pdf#page=30)).
  - **Nolinor Aviation** actively operates and refurbished `8–10` gravel-kitted Boeing 737-200 Combi jets serving unpaved Arctic mining strips in northern Canada (`Québec` / `Nunavut`), carrying forward earlier Alaska Airlines gravel service ([Alaska Airlines fleet history](https://news.alaskaair.com/alaska-airlines/how-to-buy-a-737/), [Museum of Flight explanation](https://blog.museumofflight.org/dispelling-myths-about-alaskan-bush-pilots)).
  - **Closest YouTube Coverage Difference:** Raw tarmac gear-swing and gravel landing clips show noise and dust clouds; none isolate a clean matched `DEFLECTOR OFF` vs `DEFLECTOR ON` stone-trajectory replay against a fixed fuselage belly line.

---

## Locked Micro-Beat Script (`62` words, `7` beats, `23.567s` / `707` frames finished master via Chatterbox RTX 4050 unhurried single-pass)

| Beat ID & Window | Words / Pad | Exact Spoken Line | `[ON SCREEN]` Visual State & Camera Move | Synchronized Audio / Foley Cue |
|---|---|---|---|---|
| **1. `opening`** (`0:00–0:02.84`) | `9w` / `0.08s` | *"Before your Boeing risks gravel—why add 1 ski?"* | Closer 3/4 nose-to-tail 737-200 rolling over Arctic slate-blue gravel; glowing orange ski halo + `WHY 1 SKI ABOVE GRAVEL?` pill (`0.0–2.40s`), clean metal nozzles & stationary runway texture. | `whoosh-fast-medium` + gravel tire crunch + sharp pebble ping |
| **2. `problem`** (`0:02.84–0:06.64`) | `9w` / `0.08s` | *"On loose runway stones, nose tires fire rocks straight upward."* | Smooth push onto nose tire contact patch flinging bright orange gravel upward as helical vortex suction ribbons & upward darts curl off the tarmac ahead of the lower lip straight into the compressor fan. | `fs-743260` gravel strike (`+0.45s`) |
| **3. `consequence`** (`0:06.64–0:10.65`) | `9w` / `0.08s` | *"Each ricochet slams toward fragile bellies and spinning turbofan blades."* | Zoom onto JT8D fan intake & belly seam with red hazard outline and sparks as upward-pointing vortex ribbons pull dust and pebbles into the spinning blades. | `metal-clang` fuselage hit (`+0.55s`) |
| **4. `fix_ski`** (`0:10.65–0:14.22`) | `10w` / `0.08s` | *"This orange gravel deflector floats cleanly above the contact patch,"* | Registered beat cut (`f 320`, zero pan) onto curved orange gravel ski deflecting rocks outward (`GRAVEL DEFLECTOR SKI` pill). | `mechanical-latch-light` reveal accent (`+0.20s`) |
| **5. `fix_jets`** (`0:14.22–0:18.10`) | `9w` / `0.08s` | *"while 55 PSI bleed-air jets blow intake vortices flat."* | Registered beat cut (`f 427`, zero pan) onto cylindrical machined probe collar firing flared cyan nozzle downwash streams that turn aft along the tarmac above caption safe area. | `fs-512470` compressed bleed-air hiss (`+0.25s`) |
| **6. `matched_proof`** (`0:18.10–0:21.38`) | `10w` / `0.06s` | *"Watch that stone: off hits intake; on stays low,"* | Stacked comparison (`f 543`): `DEFLECTOR OFF` (upward suction vortex + intake hit) vs `DEFLECTOR ON · BELLY LINE CLEAR` (55 PSI flat jets + low ski deflection). | Dual cue: `metal-clang` (`+0.85s`) -> `plate-ping` (`+2.05s`) |
| **7. `payoff_loop`** (`0:21.38–0:23.567`) | `6w` / `0.12s` | *"gliding cleanly across the Arctic strip."* | Pull smoothly back (`f 641–706`) to wide 737 nose rolling seamlessly into frame `0` (`MASTER_LOOP_DELTA_MEAN 0.00`). | `whoosh-fast-soft` (`+0.35s`) + Arctic turbine bed |

## Bright Cel Look & Audio Chain

- **Lighting (`scene.lighting`):** `exposure: 1.18`, `ambientIntensity: 0.36`, `hemiIntensity: 1.15`, `sunIntensity: 2.35`, `rimIntensity: 0.85` (overcast crisp Arctic daylight + slate-blue gravel reflectance, `luma=0.478`, `sat=0.412`).
- **Audio Chain:** Local RTX 4050 `ChatterboxTTS` unhurried single-pass continuous phrasing (`seed=2025`, `exaggeration=0.56`, `cfg_weight=0.56`, `speed=0.86`, Whisper word-DP beat alignment + RMS `tighten` `gap_sec: 0.11`, `tail_sec: 0.06` + `warm=True` baritone EQ in `channel_audio.py`) mixed to `-14.18 LUFS / -1.68 dBTP` (`short_review.py`: `-14.2 LUFS / -1.7 dBFS`).
