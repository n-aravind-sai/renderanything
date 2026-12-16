"""Locked scripts and production references for the conveyor and jet bridge Shorts."""

import argparse

from induction_mode_a import record_mode_a
from mechanism_batch import WORK


SORTER = 'package-sorter'
BRIDGE = 'jet-bridge'
EPISODES = {
    SORTER: {
        'title': 'How One Box Turns Off a Moving Conveyor',
        'slug': 'how-one-box-turns-off-a-moving-conveyor',
        'cover': 'SAME CONVEYOR.\nTWO DIRECTIONS.',
        'score': 9.5,
        'refs': [('Hytrol sorter manual', 'https://cdn.hytrol.com/ProSort-LP-764.pdf'),
                 ('Hytrol ProSort demonstration', 'https://www.youtube.com/watch?v=tlUiyVMl5hk')],
        'staging': 'The Hytrol video establishes forward motion with an end-on view, then shows the take-away lane and hardware in closer views. The Short holds two cartons in one plane before showing the rail under the slats.',
        'look': 'Warm-neutral warehouse fixtures, daylight from a loading bay, satin aluminum, blue polymer pushers and kraft board.',
        'shots': (
            ('hook', 'This box slides sideways. The one right behind it goes straight. How does the conveyor pick?',
             'Open on both boxes in motion. The first slides onto a side conveyor. The second goes straight.'),
            ('shoe', 'Each pusher rides on a metal slat. Underneath, it has a steel pin.',
             'Follow one slat into a cutaway with its pusher and pin visible together.'),
            ('switch', 'A switch sends a few pins onto a diagonal rail. As the slats move forward, that rail slides the pushers sideways.',
             'Show the switch move before the first pin arrives, then track the pins down the diagonal rail and show the pushers touch the box.'),
            ('proof', 'Those pushers send the first box off. The switch resets, and the next box goes straight. The conveyor keeps moving the whole time.',
             'Return to the opening angle. Use the moving slats as a common reference while the boxes take different paths.'),
        ),
        'marks': {'straight': ('hook', 'one right behind'), 'pin': ('shoe', 'steel pin'),
                  'switch': ('switch', 'a switch'), 'diagonal': ('switch', 'diagonal rail'),
                  'contact': ('switch', 'pushers sideways'), 'reset': ('proof', 'switch resets'),
                  'next': ('proof', 'next box'), 'moving': ('proof', 'keeps moving')},
    },
    BRIDGE: {
        'title': 'Why a Parked Plane Makes the Jet Bridge Move',
        'slug': 'why-a-parked-plane-makes-the-jet-bridge-move',
        'cover': 'THE PLANE IS PARKED.\nWHY IS IT RISING?',
        'score': 9.25,
        'refs': [('Sydney Airport auto-leveler manual', 'https://assets.ctfassets.net/v228i5y5k0x4/79cdjsZa8niKxKDbYCpzUc/4b5dc1ce65912408cf5f107ea4967023/Aerobridge_Training_Manual_-_Terminal_1_International_V1.2023.pdf#page=25'),
                 ('FAA boarding equipment guidance', 'https://www.faa.gov/documentLibrary/media/Advisory_Circular/150_5220_21c.pdf'),
                 ('ShinMaywa boarding bridge demonstration', 'https://www.youtube.com/watch?v=uvCXIHtfSxU')],
        'staging': 'The ShinMaywa video establishes the full truss, then uses exterior panel reflections and interior views to hold orientation. The Short carries the docked cab and door sill from the apron view into the detail proof.',
        'look': 'Low afternoon sun, blue sky reflected in terminal glass, warm painted metal highlights, cool shadows and matte black rubber.',
        'shots': (
            ('hook', 'This plane is parked. So why is its doorway moving up?',
             'Show bags already traveling down a loader. Hold a fixed apron view of the rising doorway and docked bridge.'),
            ('gear', 'As bags come off, there’s less weight on the landing gear. The struts extend, and the plane rises a little.',
             'Show the polished strut extending while the tires remain planted.'),
            ('sensor', 'Beside the door, a little rubber wheel rests against the side of the plane. When the plane rises, the wheel rolls. A sensor picks that up and tells the bridge to lift.',
             'Show the small wheel rolling in contact with the skin. Follow its mount to the bridge lift columns as they extend.'),
            ('proof', 'Watch the two floor edges. The plane rises first. The bridge follows until they line up again.',
             'Replay from a fixed close angle with a thin horizontal reference through the two floor edges.'),
        ),
        'marks': {'up': ('hook', 'moving up'), 'struts': ('gear', 'struts extend'),
                  'wheel': ('sensor', 'rubber wheel'), 'rolls': ('sensor', 'wheel rolls'),
                  'lift': ('sensor', 'bridge to lift'), 'first': ('proof', 'plane rises first'),
                  'follow': ('proof', 'bridge follows'), 'line_up': ('proof', 'line up again')},
    },
}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', choices=EPISODES)
    key = parser.parse_args().episode
    ep = EPISODES[key]
    record_mode_a(WORK / key, ep['title'], ep['slug'], ep['cover'], ep['shots'], ep['marks'], (.14, .13, .17, .20))
