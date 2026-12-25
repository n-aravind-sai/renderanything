# Track B (`B1` 9:16) — Shot Ledger & Sound Script
**Topic:** The 728-Ton Gold Damper Inside Taipei 101 (`20.000 s`, `1080x1920 @ 30 fps`)
**Narration:** Reused `taipei101_track_a/audio/voice.wav` (Kokoro `am_michael`, original 1× speed, aligned via Faster-Whisper `words.json`).

## Shot Ledger
1. **Hook (`0.00 - 4.40 s`, `shot-1`)**
   - **Speech:** "700 tons of gold steel / keep this skyscraper / from snapping in half."
   - **Portrait Intent:** Top Caveat heading ("728 TONS." -> "GOLD STEEL." + red underline) leads the eye into the cutaway Taipei 101 upper bay where the gold damper ball swings inside (`angle: -0.09 -> +0.09`), snapped crimson stress bolt pops at `2.8s`, and a shocked stickman points up (`0.0..4.4s` lean motion).
   - **Captioned Beats:** `0.00-1.92`, `1.92-3.36`, `3.36-4.35`.
2. **Typhoon (`4.40 - 10.25 s`, `shot-2`)**
   - **Speech:** "In 2015, a super typhoon / slammed Taipei 101, / bending the tower sideways."
   - **Portrait Intent:** Storm warning headline ("2015 TYPHOON" -> "100+ MPH") above the full Taipei 101 silhouette pivoting around its base (`0 -> +0.11 -> -0.04 -> +0.09`), as crimson wind gust arrows sweep left-to-right (`0.8..4.8s`) past a bracing stickman leaning against the wind.
   - **Captioned Beats:** `4.45-6.16`, `6.16-8.45`, `8.65-10.10`.
3. **Counterweight Physics (`10.25 - 14.65 s`, `shot-3`)**
   - **Speech:** "As the roof sways left, / that ball swings right, / like balancing on a skateboard."
   - **Portrait Intent:** Top cutaway hub bay sways left while the suspended gold ball swings right in opposite phase with sequential `"LEFT"` -> `"RIGHT"` force arrows; lower comparison reveals a stickman leaning opposite a rocking red skateboard (`2.0..4.4s`).
   - **Captioned Beats:** `10.35-11.65`, `11.75-13.00`, `13.08-14.55`.
4. **Payoff (`14.65 - 20.00 s`, `shot-4`)**
   - **Speech:** "It swung three feet, / saved the tower, / and became a tourist star."
   - **Portrait Intent:** Sequential result badges (`+3.3 FT SWING`, `40% LESS SWAY` + green check, `TOURIST STAR`) sit above the 88F observation rail where the giant gold ball settles peacefully while two cheerful stickman tourists snap a photo (flash star pop) and wave.
   - **Captioned Beats:** `14.68-15.80`, `15.90-16.75`, `16.78-18.25`.

## Scene Sound Script & Audio Rights
- **Music Bed (`0.00 - 20.00 s`):** `bgm-getting-it-done` ("Getting it Done" by Kevin MacLeod, `incompetech.com`, CC-BY-4.0), trimmed/excerpted at restrained `gain: 0.045` beneath speech.
- **Place Ambience:**
  - `0.00 - 4.40 s` & `10.25 - 20.00 s`: `AmbientNatureOutside.wav` (`CC-BY-4.0`, Antoine Goumain), gentle open-air bed (`gain: 0.025`).
  - `4.40 - 10.25 s`: `AmbientNatureStormRainThunder.wav` (`CC-BY-4.0`, Antoine Goumain), typhoon wind/storm swell (`gain: 0.065`, fadeIn/Out `0.3s`).
- **Sync Action SFX (all CC0-1.0):**
  - `1.25 s` (`kenney-interface-back-001`, gain `0.10`): Gold label reveal cue.
  - `3.15 s` (`kenney-rpg-book-flip1`, gain `0.18`): Snap stress bolt reveal.
  - `5.90 s` (`artisticdude-swishes-swish-1`, gain `0.22`): Typhoon gust sweep impact.
  - `8.50 s` (`kenney-interface-back-002`, gain `0.12`): Tower bend marker beat.
  - `11.75 s` (`artisticdude-swishes-swish-1`, gain `0.18`): Counter-phase ball swing pass.
  - `13.20 s` (`kenney-interface-back-001`, gain `0.12`): Skateboard balance transition.
  - `14.70 s` (`kenney-rpg-book-flip1`, gain `0.16`): Result badge flip.
  - `17.25 s` (`kenney-interface-back-002`, gain `0.15`): Tourist camera shutter snap.
  - `18.10 s` (procedural `chime`, gain `0.06`): Payoff hold punctuation.
