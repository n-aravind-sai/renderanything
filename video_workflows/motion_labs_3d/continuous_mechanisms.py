"""Approved scripts and word cues for the continuous mechanism Shorts."""

import argparse

from induction_mode_a import record_mode_a
from mechanism_batch import WORK


SPACE, PHONE, BRAKE = 'cargo-capture', 'lens-shift', 'spring-brake'
EPISODES = {
    SPACE: {
        'title': 'How the Space Station Catches a Cargo Ship',
        'slug': 'how-the-space-station-catches-a-cargo-ship',
        'cover': 'HOW DO YOU CATCH\nA CARGO SHIP?',
        'score': 9.5,
        'description': 'Look inside Canadarm2 as three snare cables capture the grapple pin on a Cygnus cargo ship.',
        'tags': '#SpaceStation #Canadarm2',
        'refs': [('Canadian Space Agency mechanism demonstration', 'https://www.asc-csa.gc.ca/eng/multimedia/search/video/18210'),
                 ('NASA Cygnus capture', 'https://www.nasa.gov/blogs/spacestation/2026/04/13/canadarm2-reaches-out-and-captures-cygnus-xl-cargo-craft/')],
        'shots': (
            ('hook', 'This hollow ring is about to grab a cargo ship. Watch the metal pin.',
             'See the arm approaching Cygnus against sunlit Earth. Push in along the arm to the uncovered grip.'),
            ('capture', 'Once it’s inside, an inner ring turns, sweeping three cables around the pin. The cables pull the pin snug against the arm.',
             'Hold a near-side three-quarter cutaway through pin entry, synchronized cable closure and the mount seating flush.'),
            ('payoff', 'Now the arm can move the whole ship toward the station.',
             'Pull back to the coupled ship and arm and show them moving together toward the station.'),
        ),
        'marks': {'enter': ('capture', 'once it’s inside'), 'turn': ('capture', 'inner ring turns'),
                  'snares': ('capture', 'three cables'), 'seat': ('capture', 'pull the pin snug'),
                  'move': ('payoff', 'move the whole ship')},
    },
    PHONE: {
        'title': 'How Your Phone Fights a Shaky Hand',
        'slug': 'how-your-phone-fights-a-shaky-hand',
        'cover': 'SAME SHAKE.\nTWO DIFFERENT SHOTS.',
        'score': 8.5,
        'description': 'A matched test shows how a lens that slides inside the camera cuts down visible shake.',
        'tags': '#PhoneCamera #Optics',
        'refs': [('Samsung optical stabilization', 'https://www.samsung.com/ae/support/mobile-devices/what-is-the-difference-between-ois-and-vdis/')],
        'shots': (
            ('hook', 'Both cameras get the same shake. So why does the sign jump in only one shot?',
             'An identical tilt drives a split view of two recordings of the same street sign.'),
            ('lens', 'Inside the steadier camera, a motion sensor detects the tilt. A tiny actuator slides the lens sideways to counter it.',
             'Hold an open three-quarter view of the camera module with the case, the sideways travel and a live view of the sign. Ease the tilt into the slower demonstration.'),
            ('payoff', 'Watch the two recordings again. Same shake, but the sign moves a lot less.',
             'Repeat the opening input at its original pace and identify Lens fixed and Lens shifts.'),
        ),
        'marks': {'tilt': ('lens', 'detects the tilt'), 'shift': ('lens', 'slides the lens sideways')},
    },
    BRAKE: {
        'title': 'Why a Truck Brakes When It Loses Air',
        'slug': 'why-a-truck-brakes-when-it-loses-air',
        'cover': 'PRESSURE DROPS.\nTHE WHEEL STOPS.',
        'score': 9,
        'description': 'An inboard cutaway follows a truck spring brake from falling pressure to the shoes pressing on the drum.',
        'tags': '#Trucks #AirBrakes',
        'refs': [('California DMV air-brake handbook', 'https://qr.dmv.ca.gov/portal/file/california-commercial-driver-handbook-pdf'),
                 ('Bendix spring brake section', 'https://www.bendixvrc.com/itemDisplay.asp?documentID=7501')],
        'shots': (
            ('hook', 'The air pressure drops, and this truck wheel stops.',
             'The wheel turns on a test stand as the pressure needle drops. The wheel comes to rest.'),
            ('brake', 'Inside the brake chamber, air pressure was holding a spring compressed. When the pressure drops far enough, the spring extends and pushes a rod. That turns a cam, spreading the brake shoes against the drum. Losing air is what lets the spring put the brake on.',
             'Replay from the same starting pressure in one inboard cutaway. Keep the gauge, spring, pushrod, cam, shoes and drum visible until the wheel comes to rest.'),
        ),
        'marks': {'drop': ('brake', 'pressure drops far enough'), 'spring': ('brake', 'spring extends'),
                  'cam': ('brake', 'turns a cam'), 'contact': ('brake', 'against the drum')},
    },
}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episodes', nargs='+', choices=EPISODES)
    for key in parser.parse_args().episodes:
        ep = EPISODES[key]
        record_mode_a(WORK / key, ep['title'], ep['slug'], ep['cover'], ep['shots'], ep['marks'],
                      (.14,) * (len(ep['shots']) - 1) + (.25,))
