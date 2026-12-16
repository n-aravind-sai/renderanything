"""Approved Mode A winter-tire narration and visual beats."""

from mechanism_batch import SHORTS, WORK as BATCH_WORK
from induction_mode_a import record_mode_a

KEY='tires-mode-a-paced'
WORK=BATCH_WORK/KEY
SLUG='why-winter-tires-have-tiny-slits-mode-a-revision'
TITLE=SHORTS['tires']['title']
COVER='THE TINY CUTS\nTHAT GRIP SNOW'

SHOTS=(
    ('hook', 'He’s already on the brakes. Look at the orange line. The car slides right past it.',
     'Open on the rolling car at a closed track. Brake lamps are on as the front tire crosses the orange stop line.'),
    ('choice', 'He picked this tire for its big grooves. The other tread looks almost the same. Then he spots these tiny cuts across the rubber.',
     'A gloved hand traces the deep groove, then turns the second tread sample so the light picks out the tiny cuts.'),
    ('reveal', 'They’re called sipes. Watch what happens where the tire touches the snow. The rubber flexes, the cuts open slightly, and each one adds edges that can grip.',
     'Track from the tire down to the snow contact patch. Hold on the tread flexing under load.'),
    ('proof', 'Here’s the same rubber pressed into the same snow. Pull both blocks the same way. See where the snow catches along those extra edges?',
     'Matched plain and siped blocks press into equivalent packed snow. Both move together. Hold the snow collecting at the edges.'),
    ('payoff', 'Now watch the orange line again. Same car, same starting speed, same place on the brake. In this demonstration, the car stops short of the line. Those tiny cuts helped it get a grip.',
     'Repeat from the opening camera and brake point with siped tread. Show the stopped wheel and the orange line together. Label the comparison illustrated.'),
)

MARKS={
    'line':('hook','orange line'),
    'past':('hook','slides right past'),
    'grooves':('choice','big grooves'),
    'cuts':('choice','tiny cuts'),
    'sipes':('reveal','called sipes'),
    'contact':('reveal','touches the snow'),
    'flex':('reveal','rubber flexes'),
    'press':('proof','pressed into'),
    'pull':('proof','pull both blocks'),
    'edges':('proof','extra edges'),
    'replay':('payoff','same car'),
    'stop':('payoff','stops short'),
}

if __name__=='__main__':
    record_mode_a(WORK,TITLE,SLUG,COVER,SHOTS,MARKS,(.17,.17,.18,.22,.04))
