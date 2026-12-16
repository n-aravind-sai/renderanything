"""Approved Motion LAB scripts and alignment cues for two 3D Shorts."""

import argparse

from episodes import ROOT
from induction_mode_a import record_mode_a


WORK=ROOT/'renders/previews/motion-lab-damper-hydrant'
DAMPER='power-line-damper'
HYDRANT='dry-barrel-hydrant'

EPISODES={
    DAMPER:{
        'title':'Why a Power Line Has a Dumbbell Hanging From It',
        'slug':'why-a-power-line-has-a-dumbbell-hanging-from-it',
        'cover':'WHY IS THERE\nA DUMBBELL?',
        'description':'Two weights and a short steel strand help protect an overhead line from wind-driven vibration.',
        'tags':'#PowerLines #HiddenEngineering #HowItWorks',
        'editorial_score':'9.0/10',
        'refs':(
            ('Council Bluffs field example','https://www.iowapbs.org/education/initiatives/iowasciencephenomena/12510/stockbridge-dampers'),
            ('PLP damper engineering','https://plp.com/images/pdfs/Energy/Transmission/Motion_Control/VORTX_Vibration_Damper/EN-SS-1004_VORTX_Vibration_Damper.pdf'),
            ('Damper test rig video','https://www.youtube.com/watch?v=2r1t16fUfnw'),
        ),
        'shots':(
            ('opening','Why is there a dumbbell on this power line? Watch its ends shake.',
             'Open on two weights shaking below the line. Keep the tower in view for scale.'),
            ('support','Wind can make the line vibrate. All that tiny flexing can wear out the wire near its clamp.',
             'Move to the support and hold on the short section of wire flexing where it leaves the clamp.'),
            ('proof','The weights lag behind the line. That bends this short steel strand, and the little wires inside rub against each other.',
             'Hold one side view through cable motion, the lagging weights, and the bending steel strand. Slow and magnify relative motion at contacting wires.'),
            ('compare','Same tap. Same tension. With the damper, the line settles sooner.',
             'Release the same pulse on two simulated spans with equal tension. Hold on fixed witness marks as the damped span settles earlier.'),
        ),
        'marks':{'flex':('support','tiny flexing'),'lag':('proof','weights lag'),'bend':('proof','short steel strand'),
                 'rub':('proof','rub against each other'),'tap':('compare','same tap'),'settle':('compare','settles sooner')},
        'holds':(.35,.40,.49,2.0),
    },
    HYDRANT:{
        'title':'Why This Fire Hydrant Opens a Valve When You Shut It Off',
        'slug':'why-this-fire-hydrant-opens-a-valve-when-you-shut-it-off',
        'cover':'IT’S OFF.\nWHY IS WATER MOVING?',
        'description':'One stem shuts the supply and uncovers the buried drains in a dry-barrel fire hydrant.',
        'tags':'#FireHydrant #HiddenEngineering #HowItWorks',
        'editorial_score':'9.25/10',
        'refs':(
            ('U.S. dry-barrel hydrant','https://www.americanavk.com/en-us/products/series-27-dry-barrel-fire-hydrants'),
            ('Dry-barrel drainage and cold-weather context','https://www.avkvalves.eu/en/insights/product-insights/hydrants/wet-barrel-hydrants-and-dry-barrel-hydrants'),
            ('Manufacturer animation','https://www.youtube.com/watch?v=gOx-U5s0w9g'),
        ),
        'shots':(
            ('opening','This hydrant just shut off. So why is water still coming out underground?',
             'Show the test outlet stop at a winter curb as the exposed ground section reveals water draining into gravel.'),
            ('stem','The handle moves a long stem. The main valve is all the way down here, below the frost line.',
             'Follow the rotating operating nut and translating stem to the buried main valve. Keep water in the barrel visible.'),
            ('proof','As the main valve seats, the same movement uncovers two little drains. The water left in the barrel flows out through them.',
             'Replay from the same side. Slow the seat contact and the opening of both passages, then let the remaining water spill into gravel.'),
            ('payoff','Now the barrel is empty, and the supply water stays below the frost line.',
             'Pull back in the same cutaway as the remaining water drops in a labeled time lapse. Hold on the dry barrel and full main.'),
        ),
        'marks':{'closed':('opening','shut off'),'stem':('stem','moves a long stem'),
                 'depth':('stem','below the frost line'),'seat':('proof','main valve seats'),
                 'drain':('proof','uncovers two little drains'),'flow':('proof','flows out through them'),
                 'empty':('payoff','the barrel is empty')},
        'holds':(.40,.25,.60,1.63),
    },
}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episodes',nargs='+',choices=EPISODES)
    for key in parser.parse_args().episodes:
        ep=EPISODES[key]
        record_mode_a(WORK/key,ep['title'],ep['slug'],ep['cover'],ep['shots'],ep['marks'],ep['holds'])
