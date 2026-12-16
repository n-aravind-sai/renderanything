# Reverse Decision motion library

The hero and black cat each have a model with 26 named animation clips. `hero.glb` and `cat.glb` contain the meshes, articulated joint hierarchy, and all clips for that character. The GLBs use portable materials. The Three.js preview supplies the ink outlines and toon shading.

`catalog.json` lists the clip IDs, durations, loop settings, prop requirements, and timed movement cues. The two `*-clips.json` files contain baked Three.js `AnimationClip` data sampled at approximately 30 Hz. Apply a clip to its matching rig. The stored tracks use named joints.

- The hero and cat use Y up and face positive Z.
- Walk, run, and other repeating gaits are in place. `locomotion.speed` gives the travel rate in model units per second for a scene. `locomotion.axis` gives the direction.
- One-shot clips can end in a new pose or position. The cat's pounce and hop include displacement through the scene.
- The watch pickup, inspection, and set-down clips include the pocket watch. The other prop clips supply the gesture and timing for staging with an episode's own prop.

Regenerate the assets and browser library from the workspace root.

```powershell
node .\experiments\reverse-decision-character\bake-motion.mjs
node .\experiments\reverse-decision-character\build.mjs --motions
```

The browser preview is generated at `renders/reverse-decision/three-character-study/motion-library.html`. The source uses the workspace's existing Three.js and React dependencies.
