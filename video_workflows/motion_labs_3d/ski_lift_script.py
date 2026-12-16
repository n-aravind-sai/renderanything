"""Approved landscape narration and independently timed picture beats."""

from episodes import FPS, ROOT

SIZE = (1920, 1080)
WORK = ROOT / 'renders/previews/motion-lab-3d-ski-lift-long-form'
TITLE = 'How a Ski Lift Slows Down Without Slowing the Cable'
SLUG = 'how-a-ski-lift-slows-down-without-slowing-the-cable'

CHAPTERS = (
    ('Two speeds, one lift', (
        ('opening', 'Watch this chair. It’s moving slowly enough for a skier to sit down. Now look up the slope. Another chair on the same lift is already pulling away. Both are moving at the same time. So how does one slow down while the cable keeps going?',
         'Show the slow chair approaching the skier and the fast chair climbing in the same landscape frame.'),
        ('approach', 'The answer is above the seat. On the mountain, the chair hangs from a grip that clamps onto the cable. Inside the station, that grip can open. To see how the chair stays up, follow the orange panel on this empty chair as it comes down the line.',
         'Tilt up from the seat to its grip, pan to the orange chair and track it into the terminal. Fade the roof into the registered cutaway.'),
    )),
    ('What holds the chair up when it lets go?', (
        ('support', 'Before the grip opens, these little rollers meet a steel track. The track takes the weight of the chair through the rollers and the hanger. At this point, the cable is still pulling the chair forward. The station is already ready to carry it.',
         'Show the rollers in contact while the grip remains closed. Trace the load down the hanger to the chair.'),
        ('release', 'Then a separate rail presses the roller on this lever. The lever moves against the spring, and the lower jaw swings open. Watch the gap appear between the jaw and the cable. The chair stays on its track while the cable keeps moving.',
         'Hold the operating rail, lever, spring and lower jaw on the exposed side. Show the gap as the jaw swings and the cable clears it.'),
        ('handoff', 'There are two jobs here. The track holds the chair up. Something else has to move it through the station.',
         'Pull back from the support rollers to the first rubber drive tire, with the orange chair still in view.'),
    )),
    ('What moves the chair inside?', (
        ('tires', 'Above the chair is a flat drive plate. A spinning rubber tire presses against it and moves the chair along. As the chair passes from tire to tire, the next ones move more slowly. By the time the chair reaches the boarding area, it’s moving at an easy pace.',
         'Track the plate through successive rubber tires. Show a witness mark on the rotating tires and follow the chair toward the slow section.'),
        ('return', 'From above, you can see the split. The cable wraps around the big wheel and heads back uphill. The chair makes its own turn on the station track. For this part of the trip, the cable and the chair are on separate paths.',
         'Rise above the terminal. Follow the moving cable around the return wheel and the orange chair along the separate track. Hold both paths together.'),
        ('boarding', 'At the boarding lane, the skier stays in place while the seat comes up behind them. Their knees bend, the seat takes their weight, and both skis leave the platform together.',
         'Track the chair from boarding height. Keep both planted boots visible through seating, then follow both skis away from the platform.'),
    )),
    ('How does it grab the cable again?', (
        ('accelerate', 'Now the chair has to get back onto a fast-moving cable. The exit tires run progressively faster, bringing the chair up to the speed of the cable beside it. Watch the two marks. The cable mark pulls ahead at first. Then the chair catches up in speed, and the gap stops growing.',
         'Follow the grip through the exit tires. Track one marker on the chair and another on the cable until the relative gap stops changing.'),
        ('close', 'As the lever roller clears the rail, the spring closes the jaw around the cable. The grip closes while the chair is still supported by the station track. A moment later, the support rollers run out of track, and the cable carries the chair up the slope.',
         'Use the exposed lever-side view. Hold the jaw contact, then widen to show the support track ending and the occupied chair moving uphill.'),
    )),
    ('Why bother detaching?', (
        ('fixed', 'Here’s the difference side by side. Both chairs pass the boarding mark at the same speed. On the fixed-grip lift, the chair stays attached to the cable through the station. So at that cable speed, it keeps moving at the same pace up the line.',
         'Use a matched comparison with the same distance markers and a shared clock. Start both chairs at the boarding mark together.'),
        ('detachable', 'On the detachable lift, the station sets the chair’s boarding speed. The cable can already be moving faster. Once the chair leaves the station and grips the cable again, it covers more of the same uphill distance in the same time.',
         'Continue both runs on the shared clock. Hold the chairs’ final positions at the same elapsed time.'),
        ('ending', 'Back at the station, another chair is slowing down while our skier heads uphill. The track holds the chair, the tires set its speed, and the grip hands it back to the cable. That’s how one lift can board slowly and travel fast.',
         'Return to the opening wide angle. Follow the next orange chair into the station while the skier’s chair climbs. Keep both visible through the end.'),
    )),
)
