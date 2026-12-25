# V100 motion test

This is a silent renderer comparison with the existing approved object and camera. The requested proof is the change in jaw width on the fixed rule. The motion reference is the rotation and linear travel relationship described in [Formline's lead screw and slide demonstration](https://www.youtube.com/watch?v=0KYfkPoTB2c). The [cross-slide vise operating diagram](https://www.toolots.com/media/attachment/file/0/0/008_cross_slide_vise.pdf#page=6) identifies the handle, slide and tightening direction. The motion here follows the V100's own 4 mm lead.

## Reduced preview verdict

The reduced preview used the fixed studio camera. The two preview runs were excluded from timing.

Both 480 × 320 renderers passed inspection of 23 sampled poses each. The 0.00 s pose shows the whole vise and the brass pointer at 52 mm. By 0.27 s the bar has turned toward the camera while the screw passes through the stationary brass nut. At 0.67 s the pointer is halfway across the stroke. The interval from 1.33 to 1.63 s holds 44 mm, then the motion reverses. The first and last pose coincide. The jaws never make contact with each other. The full-resolution clips will show two revolutions per stroke at 30 fps. The camera, feet, shadows under the base and rule remain stationary, with the moving handle shadow visible. The preview established that Eevee's grain and reflections differ from Cycles. Keep the requested settings for the comparison. No sound, captions or story beats are part of the test.

## Export check

All three silent H.264 clips decoded to 90 frames at 30 fps over 3.00 seconds. The individual exports are 960 × 640. The 1920 × 728 comparison adds an 88 px header above the aligned pair. The browser playback and seek check reached frame 90. Both views showed the same handle position during the two strokes, pause and loop. The mean absolute first-to-last difference was under 0.01 levels per 8-bit channel for each original PNG pair. See V100-report.html for the comparison and measurements.
