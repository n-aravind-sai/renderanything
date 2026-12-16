"""Approved escalator and rail-sanding Shorts and their word-aligned cues."""

import argparse

from episodes import ROOT
from induction_mode_a import record_mode_a


WORK = ROOT / 'renders/previews/motion-lab-escalator-rail'
ESCALATOR = 'escalator'
RAIL = 'rail-sanding'

EPISODES = {
    ESCALATOR: {
        'title': 'Why the Teeth on an Escalator Move',
        'slug': 'why-the-teeth-on-an-escalator-move',
        'cover': 'WATCH THE\nYELLOW TEETH',
        'mode': 'B',
        'description': 'Follow the motion from the yellow comb plate to the switch and brake in an escalator cutaway.',
        'tags': '#Escalator #Engineering #HowItWorks',
        'editorial_score': '9.0/10',
        'refs': (
            ('KONE comb plate demonstration', 'https://konespares.com/tools/escalator-comb-plate-impact-fixture-test-kit/'),
            ('KONE safety and performance guide', 'https://www.kone.us/Images/kone-escalator-safety-and-performance-upgrades_tcm25-18807.pdf'),
        ),
        'shots': (
            ('opening', 'Watch these yellow teeth. They’re about to move.', 'Open at the top landing as a marked step carries the orange test block toward the comb.'),
            ('approach', 'Normally, the teeth fit between the grooves in each step. But this block catches and pushes the whole plate back.', 'Register the side cutaway to the comb and fixed reference mark. The steps mesh with the teeth and the block catches.'),
            ('proof', 'That little movement trips a switch. The motor shuts off, and a brake slows the steps to a stop.', 'Hold comb, switch, brake, and moving step in one side view. Slow the decisive contact and show the steps decelerating.'),
            ('replay', 'Watch that yellow edge again. The stop starts with the comb plate.', 'Replay from the same side view and hold the stopped step and shifted comb.'),
        ),
        'marks': {
            'catch': ('approach', 'this block catches'),
            'slide': ('approach', 'pushes the whole plate back'),
            'switch': ('proof', 'trips a switch'),
            'brake': ('proof', 'a brake'),
            'stop': ('proof', 'to a stop'),
        },
        'holds': (.45, .12, .72, 1.18),
    },
    RAIL: {
        'title': 'Why a Train Speeds Up When Its Wheel Slows Down',
        'slug': 'why-a-train-speeds-up-when-its-wheel-slows-down',
        'cover': 'THE WHEEL SLOWS.\nTHE TRAIN SPEEDS UP.',
        'mode': 'B',
        'description': 'A slipping passenger train gets help from a nozzle hidden beside the wheel. A matched simulation follows the change in wheelspin and distance traveled.',
        'tags': '#Trains #Railway #Engineering #HowItWorks',
        'editorial_score': '9.25/10',
        'refs': (
            ('Metro-North on slippery rail', 'https://www.mta.info/document/55406'),
            ('Knorr-Bremse sanding systems', 'https://www.knorr-bremse.us/en/products/braking-systems/sanding-systems/'),
            ('University of Sheffield wheel–rail footage', 'https://zenodo.org/records/10932746'),
            ('Cutaway pacing reference', 'https://www.youtube.com/watch?v=xGL3w7fP5nI'),
        ),
        'shots': (
            ('opening', 'This wheel is spinning, but the train is barely moving.', 'A passenger train pulls away on a wet autumn siding. Follow a white wheel mark and a fixed track marker.'),
            ('reveal', 'Crushed wet leaves can leave a slippery film on the rail. So the train carries sand.', 'Lower to the wet rail, then register a side cutaway onto the sand hopper and hose.'),
            ('proof', 'Compressed air blows it onto the rail just ahead of the wheel. As the wheel rolls over the grains, it gets more grip.', 'Hold the side view through the spray, rail contact, drop in slip, and acceleration past the markers.'),
            ('compare', 'Same throttle. With sand, less wheelspin and more motion down the track.', 'Show stacked simulations with identical starting position, throttle, camera, and elapsed time. Hold the difference in distance.'),
        ),
        'marks': {
            'film': ('reveal', 'slippery film'),
            'hopper': ('reveal', 'train carries sand'),
            'spray': ('proof', 'blows it onto the rail'),
            'grains': ('proof', 'rolls over the grains'),
            'grip': ('proof', 'gets more grip'),
        },
        'holds': (.57, .30, .58, 2.32),
    },
}


def closeup_span(key, plan):
    if key == ESCALATOR:
        replay=plan['beats'][3]['frame']
        return range(replay,replay+57)
    return range(28,plan['beats'][1]['frame']+63)


def brake_span(plan):
    return range(closeup_span(ESCALATOR,plan).stop,plan['count'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episodes', nargs='+', choices=EPISODES)
    for key in parser.parse_args().episodes:
        ep = EPISODES[key]
        record_mode_a(WORK / key, ep['title'], ep['slug'], ep['cover'], ep['shots'], ep['marks'], ep['holds'])
