# V100 bench vise

Open **V100.html** in a WebGL 2 browser. The page contains the complete GLB and Three.js and works offline. Drag to orbit, scroll or pinch to zoom, and adjust the opening with the slider. Arrow keys change the opening by 0.1 mm when the slider has focus. Reset view restores 52 mm.

- **V100.png** is the 1920 × 1280 Cycles studio still.
- **V100.glb** contains the model and its two Sand3D joints. Viewers that ignore joint metadata display the initial pose. There is no baked animation.
- **V100.blend** contains the editable assembly, studio lighting, camera and extra surface detail. The HTML page provides the interactive jaw control.
- **vise.py** defines the solid geometry, materials and motion in [Sand3D 1.8.0](https://github.com/Sandflow-ai/sand3d). The source uses millimetres. The GLB root converts the assembly to metres. **studio.py** adds the photographic setup after export.

The 100 mm jaw inserts have a modeled gap of 0–82 mm. The sliding carriage carries the spindle, which turns one revolution per 4 mm through a fixed bronze sleeve. The viewer reads the joint ratio from the GLB. This is an illustrative design. Internal nut threads, fastener shanks, axial retention and manufacturing tolerances are simplified or omitted. No load or contact simulation is implied.

## Rebuild in this workspace

The project-local copy of Sand3D is in `.cache/sand3d-study/site`. The runner uses the existing guarded Blender 5.3 launcher. The following commands replace the generated outputs in this sample folder. Run them from the repository root.

```powershell
python deliverables/sand3d-vise/run.py studio
node deliverables/sand3d-vise/viewer.cjs
python deliverables/sand3d-vise/run.py verify
```

The viewer bundle uses the existing Three.js and esbuild installation in taipei101_track_a. The HTML includes the Three.js license. No Dust model weights or generated scripts are involved.

Geometry checks used eight viewpoints spaced 45 degrees apart and three carriage positions. The presentation uses a darker cast finish, softbox reflections on steel and a brass index against the graduated scale. The WebGL page uses simpler real-time lighting than the studio render.
