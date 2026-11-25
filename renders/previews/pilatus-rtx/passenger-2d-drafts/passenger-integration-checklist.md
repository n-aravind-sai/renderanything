# Pilatus passenger integration checklist

Use the [approved silver-haired passenger design](../../../../docs/the-motion-lab-pilatus-passenger-design.md) as the character reference. The same 3D cabin and projected floor and seat anchors apply to the selected design.

| Source | Technique to reuse | What to check in the hybrid shot |
| --- | --- | --- |
| [Original workflow](../../../../docs/the-motion-lab-master.md) | Same-input replays and the Cone Rolls Uphill camera orbit | Compare the same pose and lighting with a locked camera and with the camera move. Keep the contact points fixed in train coordinates, and carry a recognizable landmark through the move. |
| [Original workflow](../../../../docs/the-motion-lab-master.md) | Muted phone-size review and impact Foley on the visible frame | Check that the viewer can see what the passenger is reacting to. Place the contact sound at the first firm grip or impact and leave time for the result to register. |
| [Pixel Cutaway](../../../../docs/the-motion-lab-pixel-cutaway-legacy.md#long-form-reference--seat-belt-retractor) | Material-led palette and registered cutaway geometry | Use the same cabin trim, upholstery, light direction, and prop landmark in the exterior and cutaway. Keep screen-space captions clear of the face, hand contact, and moving part. |
| [Pixel Cutaway](../../../../docs/the-motion-lab-pixel-cutaway-workflow.md#run-the-local-workflow) | Contact-sheet review | Sample the opening, beat changes, exact contact, transition endpoints, and final frame. Add the nearest face view and frames immediately before and after the grip. |
| [vNext](../../../../docs/the-motion-labs-vnext-workflow.md#plan-drawing-and-motion-by-shot) | Delivery-resolution Canvas layers, fixed limb lengths, and planted contacts | Use Blender-projected boot and seat anchors. Draw reach, contact, brace, and release. Inspect the thumb and fingertips at contact, and use the seat mask to hide the fingers that pass behind its lip. |
| [vNext regression tests](../../../../video_workflows/motion_labs_vnext/test_vnext.py) | Narration-driven picture, contact assertions, caption alignment, and export checks | Keep the approved narration and apply its resolved frame clock to picture, captions, and Foley. Reuse the flood-gate arm-length/contact test pattern. Check that the grip and feet stay fixed through the camera move, then verify frame count, A/V duration, and full decode on the episode export. |

Run the movement check on a short preview before rendering the episode. Review the grip frame at full resolution and the whole action at phone size. The approved still verifies the design and placement for one pose. Motion, occlusion through the shot, and audio timing require a moving preview.

The [downloaded repository techniques](downloaded-repo-techniques.md) add frame-addressable rendering, shot cards, transition endpoint tests, and sound sync markers. For the seat-brace preview, use one frame clock, compare the edit on the same source plate, and review the frames immediately before, at, and after the first firm grip.
