"""The approved Mode B parade balloon short and its cue phrases."""

from induction_mode_a import record_mode_a
from mechanism_batch import WORK as BATCH_WORK

KEY='parade-balloon'
WORK=BATCH_WORK/KEY
SLUG='why-wind-grounds-giant-parade-balloons'
TITLE='Why Wind Grounds Giant Parade Balloons'
COVER='WHY WIND GROUNDS\nGIANT BALLOONS'
SHOTS=(
    ('gust','A gust hits a giant parade balloon. Watch the ropes go tight.',
     'On an overcast New York street, an original orange sun-shaped balloon lurches sideways. '
     'Its tethers straighten as the Motion LAB technician looks up. Loose paper moves with the gust.'),
    ('reveal','Helium keeps it floating. The wind pushes on its wide side. That sideways push is called drag.',
     'Track in with one tether in view. Mark the upward lift and sideways wind drag.'),
    ('test','Here’s the same balloon at fifteen miles an hour, then thirty. Double the wind speed, and the sideways force can be about four times as strong.',
     'Neutral overhead lighting in a test bay. Keep the balloon, angle, and camera fixed. '
     'Compare 15 and 30 mph with a horizontal force indicator calibrated to 1× and about 4×.'),
    ('payoff','That’s why New York’s parade crews watch for gusts. When the wind gets too strong, the safest place for that balloon is on the ground.',
     'Return to the overcast street. The technician checks the wind gauge. Pull back to reveal '
     'the balloon held down under a weighted net. State the 2026 parade was moved after severe weather.'),
)
MARKS={
    'ropes':('gust','ropes go tight'),
    'lift':('reveal','helium keeps'),
    'drag':('reveal','wind pushes'),
    'fifteen':('test','fifteen miles'),
    'thirty':('test','then thirty'),
    'four':('test','four times'),
    'gauge':('payoff','watch for gusts'),
    'ground':('payoff','on the ground'),
}

if __name__=='__main__':
    record_mode_a(WORK,TITLE,SLUG,COVER,SHOTS,MARKS,(.12,.16,.14,.04))
