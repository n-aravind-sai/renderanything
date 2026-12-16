"""Locked narration and mechanism cues for the late-November Shorts."""
import argparse

from induction_mode_a import record_mode_a
from mechanism_batch import WORK


CART, BOLT, PILOT = 'cart-wheel', 'wedge-bolt', 'pilot-valve'
PILOT_FULL = 'pilot-valve-full-cycle'
EPISODES = {
    CART: {
        'title': 'He Took the Shortcut. The Cart Stopped.',
        'slug': 'he-took-the-shortcut-the-cart-stopped',
        'cover': 'HE TOOK THE SHORTCUT.\nTHE CART STOPPED.',
        'mode': 'A',
        'tags': '#ShoppingCart #Engineering #HowItWorks',
        'description': 'A grocery run takes a turn when a buried boundary signal stops one wheel.',
        'editorial_score': '9/10',
        'refs': [('Gatekeeper CartControl demonstration','https://www.youtube.com/watch?v=waSVAFwWTeQ'),
                 ('Locking wheel mechanism','https://patents.google.com/patent/EP1542875B1/en')],
        'shots': (
            ('shortcut', 'Rain starts just as he heads for pickup. The sidewalk is the quickest way to the car, so he takes it.',
             'Follow the technician and his loaded cart toward the pickup car. Raindrops dot the pavement as he turns.'),
            ('catch', 'It works for about three seconds. Then one wheel stops, the cart swings sideways, and he has to catch the groceries.',
             'The near front wheel locks. The other wheels roll through the pivot. The technician catches the tipping bag.'),
            ('lock', 'Look under the pavement. A buried wire sends a signal that the front wheel picks up. Inside the hub, a pin slides into a ring that turns with the wheel. The wheel locks while the others are still rolling.',
             'Replay from the locking side and hold the exposed hub and wire through pin engagement.'),
            ('payoff', 'So much for the shortcut. He’s carrying the groceries the rest of the way.',
             'Return to the whole scene as he lifts the bags and walks the rest of the distance to the car.'),
        ),
        'marks': {'turn':('shortcut','so he takes it'),'stop':('catch','one wheel stops'),
                  'reach':('catch','catch the groceries'),'wire':('lock','a buried wire'),
                  'pin':('lock','a pin slides'),'lock':('lock','the wheel locks'),
                  'lift':('payoff','carrying the groceries')},
    },
    BOLT: {
        'title': 'Why This Bolt Pulls Harder When It Starts to Loosen',
        'slug': 'why-this-bolt-pulls-harder-when-it-starts-to-loosen',
        'cover': 'IT STARTS TO LOOSEN.\nTHEN IT PULLS HARDER.',
        'mode': 'A',
        'tags': '#Bolts #MechanicalEngineering #HowItWorks',
        'description': 'A matched vibration test shows why two ramped washers increase clamp force when a bolt starts to loosen.',
        'editorial_score': '9/10',
        'refs': [('Nord-Lock wedge-locking mechanism','https://www.nord-lock.com/nord-lock/technology/'),
                 ('Nord-Lock vibration test','https://www.youtube.com/watch?v=IKwWu2w1gGk')],
        'shots': (
            ('retry', 'He needs this mount to stay tight through one vibration test. It starts rattling, so he tightens the bolt again. For a moment, it works. Then the paint mark turns, and the rattle comes back.',
             'Show the technician tighten the rattling mount, restart the rig, and see the paint mark turn again.'),
            ('compare', 'He sets up two mounts with the same starting clamp force and gives one a pair of ramped washers.',
             'Show both mounts running on one platform with the same starting clamp force.'),
            ('ramps', 'When that bolt tries to loosen, one washer climbs the other. The ramps rise faster than the threads let the bolt back out, so it stretches and pulls harder.',
             'Hold an aligned side cutaway of both washers, the threads, stretch witness marks and the rising gauge.'),
            ('payoff', 'Back on the platform, one mount rattles. The other stays tight.',
             'Show both mounts shaking while only the plain mount rattles.'),
        ),
        'marks': {'tighten':('retry','tightens the bolt again'),'returns':('retry','paint mark turns'),
                  'test':('compare','same starting clamp force'),'rise':('ramps','one washer climbs'),
                  'stretch':('ramps','stretches and pulls harder')},
    },
    PILOT: {
        'title': 'How a Tiny Flame Keeps a Gas Valve Open',
        'slug': 'how-a-tiny-flame-keeps-a-gas-valve-open',
        'cover': 'THE PILOT WENT OUT.\nWHAT STOPS THE GAS?',
        'mode': 'B',
        'tags': '#WaterHeater #Engineering #HowItWorks',
        'description': 'A standing pilot generates a tiny current that holds a spring-loaded safety valve open.',
        'editorial_score': '8.5/10',
        'refs': [('Resideo thermocouple technical reference','https://customer.resideo.com/resources/Techlit/TechLitDocuments/60-0000s/60-2087.pdf'),
                 ('Bradford White valve reference','https://docs.bradfordwhite.com/Service_Manual/238-51542-00_A.pdf')],
        'shots': (
            ('hook', 'This water heater’s pilot flame just went out. So what shuts off the gas?',
             'Show the whole heater and the flame going dark behind the sight window.'),
            ('hold', 'While the flame burns, it heats this little probe. The heat makes a tiny electric current that lets a magnet hold the safety valve open.',
             'Replay the visible flame and follow its probe lead to the valve while the magnet holds the seal open.'),
            ('release', 'When the flame goes out, the probe cools and the current drops. The magnet lets go. A spring presses the valve shut, and the gas stops flowing.',
             'Hold the valve-side angle through loss of hold, seal travel, and flow stopping. Pull back to the same heater.'),
        ),
        'marks': {'pilot':('hook','pilot flame just went out'),'current':('hold','tiny electric current'),
                  'open':('hold','hold the safety valve open'),'cool':('release','probe cools'),
                  'release':('release','magnet lets go'),'seat':('release','valve shut'),
                  'stop':('release','gas stops flowing')},
    },
    PILOT_FULL: {
        'title': 'How a Tiny Flame Keeps a Gas Valve Open',
        'slug': 'how-a-tiny-flame-keeps-a-gas-valve-open',
        'cover': 'THE PILOT WENT OUT.\nWHAT STOPS THE GAS?',
        'mode': 'B',
        'tags': '#WaterHeater #Engineering #HowItWorks',
        'description': 'Two calls for heat show how a tiny pilot flame keeps a spring-loaded gas safety valve open.',
        'editorial_score': '9/10',
        'refs': [('Resideo standing-pilot control diagrams','https://customer.resideo.com/resources/Techlit/TechLitDocuments/68-0000s/68-0046.pdf'),
                 ('Bradford White operating sequence','https://docs.bradfordwhite.com/I%26O/238-48441-00_E.pdf'),
                 ('Standing pilot demonstration, 39:26 to 42:18','https://readray.ai/en/notes/103359')],
        'holds': (.14,.15,.21,1.65),
        'shots': (
            ('ignite', 'This tiny flame lights the whole burner. What happens when it goes out?',
             'Open on the whole heater. Show Call for heat beside the control and the small pilot igniting the main burner below.'),
            ('standby', 'Once the water is hot, the main burner turns off. The little flame stays lit. It heats a probe called a thermocouple, which makes just enough current for a magnet to hold the safety valve open.',
             'The main flame goes dark while the pilot keeps burning. Follow the probe copper lead into the same heater valve. Show the magnet holding the seal away from its seat and gas still flowing to the pilot.'),
            ('shutdown', 'Now the pilot goes out. The probe is still hot, so the valve stays open while it cools. When the current drops far enough, the magnet lets go. The spring presses the seal shut, cutting gas to the pilot and the main burner.',
             'Hold one side cutaway with the pilot, probe, valve and both gas paths visible. Mark the cooling time as compressed. Slow the spring and seal in the same shot. Hold on the seated seal as gas stops flowing past it.'),
            ('comparison', 'The water cools again. Same call for heat. This time, no gas reaches the burner.',
             'Return to the opening angle and show the same Call for heat indicator. Hold long enough to see that the burner stays dark.'),
        ),
        'marks': {'ignite':('ignite','lights the whole burner'),
                  'satisfied':('standby','the main burner turns off'),
                  'probe':('standby','called a thermocouple'),
                  'current':('standby','just enough current'),
                  'open':('standby','hold the safety valve open'),
                  'extinguish':('shutdown','the pilot goes out'),
                  'cool':('shutdown','while it cools'),
                  'release':('shutdown','the magnet lets go'),
                  'seat':('shutdown','the seal shut'),
                  'stop':('shutdown','cutting gas'),
                  'recheck':('comparison','same call for heat'),
                  'blocked':('comparison','no gas reaches the burner')},
    },
}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episodes',nargs='+',choices=EPISODES)
    for name in parser.parse_args().episodes:
        ep=EPISODES[name]
        holds=ep.get('holds',(.19,)*(len(ep['shots'])-1)+(.35,))
        record_mode_a(WORK/name,ep['title'],ep['slug'],ep['cover'],ep['shots'],ep['marks'],holds)
