"""Record, render, and finish the approved Motion LAB chain-wheel Short."""

import argparse
import json
import subprocess
import sys
import time

from episodes import FPS, ROOT

KEY = 'truck-chains'
WORK = ROOT / 'renders/previews/motion-lab-truck-chains' / KEY
TITLE = 'Why This Truck Has a Spinning Wheel That Never Touches the Road'
SLUG = 'why-this-truck-has-a-spinning-wheel-that-never-touches-the-road'
COVER = 'WATCH THE GAP'
SHOTS = (
    ('opening', 'Both wheels are spinning. Only one touches the ice.',
     'Open on the rolling rear tire beside the spinning chain wheel and its ice gap.'),
    ('engage', 'An arm swings the little wheel against the tire. The rubber sidewall makes it spin.',
     'Hold the side cutaway through arm motion, sidewall contact and spin-up.'),
    ('link', 'Watch the marked link. It swings in front of the tread. The tire pins it against the ice, then rolls off it.',
     'Keep the view through the marked link entering, pinning under and leaving the tread.'),
    ('compare', 'Watch the white marks. With the chains, the tire spins less for the same distance.',
     'Compare both simulated runs at the same finish stripe and expand the chains-on view into the loop.'),
)
MARKS = {
    'arm': ('engage', 'an arm swings'),
    'contact': ('engage', 'against the tire'),
    'swing': ('link', 'it swings'),
    'pin': ('link', 'pins it'),
    'release': ('link', 'rolls off it'),
    'compare': ('compare', 'watch the white marks'),
}


def prepare():
    from induction_mode_a import record_mode_a

    if not (WORK / 'timing.json').exists():
        record_mode_a(WORK, TITLE, SLUG, COVER, SHOTS, MARKS, (.30, .42, .50, 1.9))


def selection(plan, smoke=False):
    count = plan['count']
    events = plan['events']
    starts = [b['frame'] for b in plan['beats']]
    if smoke:
        return sorted({0, 17, 53, starts[1], events['contact']+7, events['swing']+12,
                       events['pin']+5, events['release']+6, starts[-1]+22,
                       count-36, count-10, count-1})
    detailed = (*range(0, 60), *range(events['pin']-10, events['pin']+19),
                *range(events['release']-8, events['release']+13), *range(count-24, count))
    return sorted({*range(0, count, 4), *detailed, *starts, *events.values()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('prepare', 'proof-smoke', 'proof-layout', 'proof-lighting', 'proof', 'proof-retake',
                                          'proof-final','review-proof','review-proof-retake',
                                          'review-proof-final', 'frames', 'finish', 'deliver'))
    stage = parser.parse_args().stage
    if stage=='prepare':
        prepare()
        return
    if stage.startswith('proof') or stage=='frames':
        from mechanism_render import run

        plan=json.loads((WORK/'timing.json').read_text(encoding='utf-8'))
        if not 0<plan['count']<=35*FPS:
            raise RuntimeError('The narration and loop exceed 35 seconds.')
        stills=stage in ('proof-smoke','proof-layout','proof-lighting')
        if stage=='frames':
            # Fresh guarded Vulkan sessions avoid a long-lived device stall between batches.
            while run(KEY,stage,frame_limit=34):
                time.sleep(2)
        else:
            run(KEY,stage,selection(plan,stills))
        if stage!='frames' and not stills:
            subprocess.run([sys.executable, '-u', __file__, f'review-{stage}'],check=True)
    else:
        from truck_chains_finish import assemble, deliver

        if stage=='deliver':
            deliver()
        else:
            assemble('frames' if stage=='finish' else stage.removeprefix('review-'))


if __name__=='__main__':
    main()
