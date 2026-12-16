"""Approved exterior revisions and the edit map for the archived Blender plates."""
import argparse
import bisect
import json

from continuous_mechanisms import BRAKE, EPISODES, PHONE, SPACE
from induction_mode_a import record_mode_a
from mechanism_batch import WORK


SHOTS = {
    SPACE: (
        ('hook', 'The space station has to catch this cargo ship before it can unload it. Watch the arm reach out.',
         'Show the full ISS, Cygnus and the attached arm, then follow the arm into the same grip.'),
        ('capture', 'A metal pin on the ship enters the arm’s hollow grip. An inner ring turns, sweeping three cables around the pin. The grip pulls the mount snug.',
         'Hold one cutaway from pin entry to cable wrap and mount seating. Reuse the archived continuous capture.'),
        ('payoff', 'Now the arm can guide the whole ship toward its berth.',
         'Pull back along the same arm. Show Cygnus move toward the station berth in a wide view.'),
    ),
    PHONE: (
        ('hook', 'Watch the phone in his hand. It shakes, but look how little the sign moves in the recording.',
         'The field technician films the sign with the phone in his hands and checks the recording.'),
        ('lens', 'A sensor inside the phone detects the tilt, and a tiny actuator slides the lens sideways to counter it.',
         'Follow the same camera lens into the stabilized cutaway with the sign view visible.'),
        ('payoff', 'Here’s the same shake with the lens held still. Now you can see how much motion that little shift takes out.',
         'Return to the phone in his hands. Start with the fixed lens and compare to the shifting lens under the identical shake.'),
    ),
    BRAKE: (
        ('hook', 'This truck is rolling down a test lane when its air pressure drops. Why does it start slowing down?',
         'Show the full moving truck on the closed lane and the pressure starting to fall.'),
        ('brake', 'Inside the brake chamber, air pressure holds a spring compressed. Once the pressure drops far enough, the spring extends and pushes a rod. The rod turns a cam that spreads the brake shoes against the drum.',
         'Follow the rear axle into one continuous cutaway. Hold pressure, spring, rod, cam and the drum in view through contact.'),
        ('payoff', 'Watch the whole truck come to a stop.',
         'Pull back to the same moving truck and hold through the stop.'),
    ),
}
MARKS = {
    SPACE: {'enter': ('capture','pin on the ship enters'), 'turn': ('capture','inner ring turns'),
            'snares': ('capture','three cables'), 'seat': ('capture','pulls the mount snug'),
            'move': ('payoff','guide the whole ship')},
    PHONE: {'tilt': ('lens','detects the tilt'), 'shift': ('lens','slides the lens sideways'),
            'compare': ('payoff','same shake')},
    BRAKE: {'drop': ('brake','pressure drops far enough'), 'spring': ('brake','spring extends'),
            'cam': ('brake','turns a cam'), 'contact': ('brake','against the drum'),
            'stop': ('payoff','come to a stop')},
}


def revision_work(key):
    return WORK / key / 'whole-scene-revision'


def plan_at(path):
    return json.loads((path/'timing.json').read_text(encoding='utf-8'))


def alignment(key, new, old):
    """Align physical milestones while preserving the archive's complete shot."""
    n, o = new['beats'][1], old['beats'][1]
    source_cues = {'enter':-4,'turn':-4,'snares':22,'seat':24,'tilt':-5,'shift':7,
                   'drop':32,'spring':-8,'cam':10,'contact':4}
    first = old['events']['drop']-9 if key==BRAKE else o['frame']
    last = old['events']['contact']+16 if key==BRAKE else o['stop']-1
    points = [(n['frame'], first)]
    for name in MARKS[key]:
        if name in old['events'] and name in source_cues:
            now = new['events'][name]
            then = old['events'][name] + source_cues[name]
            if points[-1][0] < now < n['stop']-1 and points[-1][1] < then < last:
                points.append((now,then))
    points.append((n['stop']-1,last))
    return points


def archive_frame(frame, points):
    i = min(len(points)-2,max(0,bisect.bisect_right([p[0] for p in points],frame)-1))
    a,x = points[i]
    b,y = points[i+1]
    return x+(y-x)*min(1,max(0,(frame-a)/(b-a)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episodes',nargs='+',choices=SHOTS)
    for key in parser.parse_args().episodes:
        ep = EPISODES[key]
        record_mode_a(revision_work(key),ep['title'],ep['slug']+'-whole-scene',ep['cover'],
                      SHOTS[key],MARKS[key],(.23,.44,.42))
