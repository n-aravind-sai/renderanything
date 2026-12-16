"""Approved Mode B narration and physical cues for the landing jet and snowplow."""
import argparse

from induction_mode_a import record_mode_a
from mechanism_batch import WORK


JET, PLOW = 'thrust-reverser', 'snowplow-trip-edge'
EPISODES = {
    JET: {
        'title': 'Why the Side of a Jet Engine Opens After Landing',
        'slug': 'why-the-side-of-a-jet-engine-opens-after-landing',
        'cover': 'WHY DOES THE\nENGINE OPEN?',
        'mode': 'B',
        'description': 'Follow the fan air through the sleeve, doors, and vanes that help a jet slow down on the runway.',
        'tags': '#Aviation #JetEngine #Engineering #HowItWorks',
        'editorial_score': '9.5/10',
        'refs': (
            ('FAA Powerplant Handbook', 'https://www.faa.gov/sites/faa.gov/files/AMT_Powerplant_Handbook_%2832B%29.pdf'),
            ('NASA cascade reverser diagrams', 'https://ntrs.nasa.gov/api/citations/20000112934/downloads/20000112934.pdf'),
            ('Trent 1000 nacelle demonstration', 'https://www.youtube.com/watch?v=NBFM8yCBqa4'),
            ('AAA U.S. Thanksgiving travel outlook', 'https://mwg.aaa.com/news/press-release/november-16-2026'),
        ),
        'shots': (
            ('touchdown', 'When this jet touches down, the side of its engine slides open. That opening changes which way the air pushes the plane.',
             'Show the whole airliner touching down on a daylight runway. Keep the near engine visible as its sleeve starts to slide back.'),
            ('normal', 'Look at the big fan in front. It sends air around the engine core and normally out the back.',
             'Move into an aligned side cutaway of that same engine. Show the normal path of the fan air around the core before the sleeve moves.'),
            ('reversal', 'Now watch the sleeve slide back. It exposes rows of angled vanes while doors swing across the rear path. The fan still spins the same way, and the hot exhaust still goes out the back. The vanes turn the fan air toward the nose.',
             'Hold one side view. Slow the sleeve and door movement together. Show the fan air turning outward and forward through the vanes while the core exhaust keeps flowing aft.'),
            ('rollout', 'That forward blast pushes back on the plane. It helps the wheel brakes slow the jet down.',
             'Pull back to the same airliner. Show the runway markings passing more slowly as the jet rolls forward and decelerates.'),
        ),
        'marks': {
            'touch': ('touchdown', 'touches down'), 'opens': ('touchdown', 'slides open'),
            'fan': ('normal', 'big fan'), 'bypass': ('normal', 'around the engine core'),
            'aft': ('normal', 'out the back'), 'deploy': ('reversal', 'sleeve slide back'),
            'vanes': ('reversal', 'angled vanes'), 'doors': ('reversal', 'doors swing across'),
            'spin': ('reversal', 'spins the same way'), 'core': ('reversal', 'hot exhaust'),
            'forward': ('reversal', 'toward the nose'), 'brakes': ('rollout', 'wheel brakes'),
        },
    },
    PLOW: {
        'title': 'What Happens When a Snowplow Hits a Manhole?',
        'slug': 'what-happens-when-a-snowplow-hits-a-manhole',
        'cover': 'THE SNOWPLOW\nHITS STEEL',
        'mode': 'B',
        'description': 'A low hinge and compression springs let a snowplow clear a raised cover and get straight back to scraping.',
        'tags': '#Snowplow #Winter #Engineering #HowItWorks',
        'editorial_score': '9.25/10',
        'refs': (
            ('Fisher HD2 trip-edge plow', 'https://fisherplows.com/products/hd2/'),
            ('Fisher trip-edge mechanism', 'https://fisherplows.com/trip-edge-protection/'),
            ('Western trip-edge animation', 'https://www.youtube.com/watch?v=Th7IUCXEgLs'),
            ('U.S. Thanksgiving storm coverage', 'https://apnews.com/article/bbf9dad3076a69b9bd18b7c0c80490ad'),
        ),
        'shots': (
            ('impact', 'This snowplow is about to hit a raised manhole. Watch the blade. The bottom edge folds back, and the truck keeps moving.',
             'Show the whole plow truck clearing a snowy street. Keep the raised cover in view as the cutting edge makes contact.'),
            ('approach', 'Here’s the hinge that lets it do that. On flat pavement, springs behind the blade keep the cutting edge down so it can scrape.',
             'Move to the exposed side of the same plow, just before contact. Keep the cover, cutting edge, hinge, and spring seats in frame.'),
            ('trip', 'When the edge hits the cover, it pivots up and back and squeezes the springs. That gives it room to pass over the lip while the big blade stays upright.',
             'Slow the impact within that same shot. Show the edge rotating on its hinge, the spring coils visibly drawing closer, and the edge clearing the lip.'),
            ('return', 'As soon as the edge clears the cover, the springs push it back down. The plow is already scraping again, and the snow is still in front of the blade.',
             'Hold the close-up through the edge returning to the pavement. Pull back to the same truck and show it clearing the road beyond the cover.'),
        ),
        'marks': {
            'watch': ('impact', 'watch the blade'), 'hinge': ('approach', 'here’s the hinge'),
            'springs': ('approach', 'springs behind the blade'), 'hits': ('trip', 'hits the cover'),
            'squeezes': ('trip', 'squeezes the springs'), 'over': ('trip', 'pass over the lip'),
            'upright': ('trip', 'blade stays upright'), 'clear': ('return', 'clears the cover'),
            'restored': ('return', 'back down'), 'scrape': ('return', 'scraping again'),
        },
    },
}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episodes', nargs='+', choices=EPISODES)
    for key in parser.parse_args().episodes:
        episode = EPISODES[key]
        record_mode_a(WORK/key, episode['title'], episode['slug'], episode['cover'],
                      episode['shots'], episode['marks'], (.15,.14,.18,.35), speed=1.0)
