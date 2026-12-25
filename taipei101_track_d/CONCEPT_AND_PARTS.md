# Track D (`anatomy`) Concept & Parts List — Taipei 101 88F Tuned Mass Damper

## Concept
**Physical Object:** An isometric mechanical cutaway test rig of Taipei 101's 88th–92nd floor tuned mass damper (`Fig. 1 — Taipei 101 Mass Damper`), showing how a 728-short-ton (`660 t`) laminated steel pendulum suspended inside a steel gantry collar swings opposite lateral tower sway while four perimeter viscous hydraulic dampers absorb up to `40%` of wind-induced motion.

## Size & Delivery Target
- **Tier:** Hero Figure (`~60+` solid/tube/lathe parts with full `audit.mjs` depth/clearance verification and `lines.mjs` line-end check in both dark and `--light` themes).
- **Video Pipeline:** Standalone interactive HTML/SVG rig driven across `t = 0.00 .. 20.00 s` (`600` frames @ `30 fps`, `1080x1920` vertical portrait card) synced to `taipei101_track_a/audio/mix.wav`.

## Parts List (`world units ≈ 0.072 m`, floor `[x, y]`, vertical `+z`)
1. **Base Assembly (`stand.base`)**:
   - Soft ambient halo underneath (`haloOf`)
   - `4 ×` turned levelling feet (`cylinder` flange `r=9` `lo`, foot pad `r=6.8` `mid`)
   - Stepped structural floor deck slab (`[-136..136, -116..116, z=-16..0]`, bevel `1.6`, `mid`) with inset perimeter groove (`planOutline` `lo`) and `4 ×` corner anchor bolt rings + dots
   - Front sway-deflection ruler strip (`z=0..0.8`, `topTicks` every `4` units, major every `5th`, center zero marker)
   - Front-left engraved specification plate (`slabOf` + inset frame + `3` rule lines `free: true` + `2` rivet dots + tiny `FaceText` `"88F · 728T"`)
   - Central floor buffer bumper ring beneath sphere (`ringBand` + flange)
2. **Typhoon Force Dial & Actuator (`dial.*`, front-right deck)**:
   - Raised instrument pedestal block + 4 corner screw dots
   - Turned dial housing (`cylinder` `r=22, h=11`, bevel `0.8`, `hi`), `knurl` grip, inner bezel ring, `radialTicks` (`0..120 mph`), center cap, tiny `FaceText` `"MPH"`, live `lit` indicator needle (`free: "start"`)
   - Adjacent knurled Wind Load Adjuster Knob (`cylinder` + `knurl` + top indicator bar)
3. **Open Cutaway Suspension Gantry (`gantry.*`)**:
   - `4 ×` corner column mounting shoes bolted to deck (`slabOf` + 4 bolt dots each)
   - `2` full-height rear-corner steel columns (`z=4..152`, `mid`, horizontal splice seams `sideArc` `faint`) + `1` back-side column (`z=4..152`) + open front-right cutaway view
   - `1` cantilevered top structural cross-yoke portal (`z=152..166`, bevel `1.2`, `mid`) with upper bolted cap plates + `4` clevis cable lug bosses (`z=146..152`)
   - Top **Lateral Roof-Flex Scale Bar & `lit` Roof Deflection Pointer** showing building sway left/right opposite the ball's counter-swing
4. **728-Ton Laminated Steel Sphere (`damper.sphere`, `tone: "hi"`)**:
   - `G.sphereOf` smooth isometric ball (`centre = [0, 0, 82]`, `r = 35`)
   - Equatorial laminated plate seams (`sideArc` / curved bands ending cleanly on silhouette)
   - Upper cable suspension collar hub + `4` upper ear lugs + lower viscous damper yoke ring + bottom deflection pointer fin over the front ruler strip
5. **Steel Tension Cables & Hydraulic Viscous Dampers (`cables.*`, `pistons.*`)**:
   - `4 ×` steel wire suspension ropes (`tubePieces`, `r = 1.1`) linking upper gantry clevis bosses to the sphere upper collar lugs
   - `4 ×` angled hydraulic viscous damper barrels mounted on floor anchor shoes + `4 ×` **`lit` sliding piston rods** extending/retracting cleanly from barrel glands into the lower sphere yoke ring
