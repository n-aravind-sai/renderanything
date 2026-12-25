# V100 workshop benchmark

The user selected a silent five-second shot of an adult mechanic seating a 44 mm blank, tightening two turns with a removable spinner, and testing the hold. Render 150 frames at 30 fps in Blender Cycles on the RTX 4050 with OptiX denoising, 16 fixed samples per pixel and 1080 × 1920 output.

## Staging and reference

The [machinist vise diagram](https://www.sharpeninghandbook.info/Images/TM%209-243%20Care%20and%20Use%20of%20Hand%20and%20Measuring%20Tools%202004.pdf#page=89) identifies the workpiece placement and the tightening action. The description of [LittleMachineShop’s vise speed handle](https://www.youtube.com/watch?v=uQJqx5UDP2g) distinguishes a speed handle for rapid travel from a longer handle for high torque. [KIPP's revolving grip](https://www.kippwerk.de/en/products/OPERATING-PARTS/Handwheels-cranks-and-handles-for-handwheels-position-indicators/Crank-handles/Crank-handles-with-revolving-cylinder-grip/Crank-handles-with-revolving-cylinder-grip-locating-hole-without-slot/p/agid.31870) informs the cylindrical grip. This is an original kinematic illustration. There is no force simulation.

The locked camera shows the open vise, the blank descending onto the ways, the carriage advancing 8 mm, and the stock remaining still as the glove tests it and withdraws. The grip orbits the V100 spindle with its journal. The glove does not spin about its own wrist. The four anchor bolts and the fixed jaw provide stationary reference points.

## Reduced motion review

The 270 × 480 preview sampled every third frame plus the end pose. Pass for this benchmark. At 0 s the blank is above the open jaws. It seats at 0.97 s. The hand remains on the rotating grip from 1.13 s through 3.70 s as the sliding jaw closes the gap and the screw advances through the brass nut. The bar clears the bench and both gloves stay visible. Around 4.07 s the seating wrist tips slightly and returns. The block remains in place at 4.97 s as the hand clears it. The check is subtle at phone size. Sound and a loop are outside this standalone test.

## Final review

The silent H.264 export decoded to 150 frames at 1080 × 1920 and 30 fps. The decoded sequence shows the block seating, the crank orbiting twice, and the glove lifting away from the clamped block. Reopening the scene and checking all frames confirmed 52 to 44 mm travel and two complete turns. The grip check remains subtle, and the gloves and cuffs use simplified contact. The guard completed without a trip. Active render time was 371.38 s across six batches, with 383.54 s elapsed from first frame start to last frame completion. The report embeds a 540 × 960 copy for interactive playback. In headless Chrome some frames dropped during real-time playback. Frame stepping, chart seeking and the narrow layout were checked.
