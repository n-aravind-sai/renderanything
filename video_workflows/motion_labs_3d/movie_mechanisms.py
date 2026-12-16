"""Approved film-mechanism scripts and word cues."""

import argparse

from induction_mode_a import record_mode_a
from mechanism_batch import WORK


SHIP, ISLAND, WORM = 'film-tether', 'film-island', 'film-worm'
FILMS = {
    SHIP: {
        'title': 'Why This Spaceship Splits in Two',
        'slug': 'why-this-spaceship-splits-in-two',
        'cover': 'WHY ARE THEY\nSTILL TIED TOGETHER?',
        'score': 9.75,
        'description': 'In Project Hail Mary, the fuel tanks and cabin separate on tethers to form a centrifuge. Follow the spin from space into the lab.',
        'tags': '#ProjectHailMary #Space #Physics',
        'refs': [('Project Hail Mary final shooting script', 'https://roar-assets-auto.rbl.ms/files/114593/Project-Hail-Mary-Final-Shooting-Script.pdf#page=50')],
        'shots': (
            ('open', 'This spaceship just split in two. So why are the fuel tanks still tied to it?',
             'Wide view of the separation with the tethers paying out between both sections.'),
            ('spin', 'The cabin and the tanks swing around a shared center. The cables keep pulling the cabin inward as it spins.',
             'Hold both sections and the entire tethers in one view as the rotation builds.'),
            ('cabin', 'Now watch the canister inside. The wall farthest from the center becomes the floor.',
             'In the same cabin, hold a fixed camera as a floating canister meets the outward wall and settles.'),
        ),
        'marks': {'split': ('open','split in two'), 'spin': ('spin','shared center'),
                  'tension': ('spin','pulling the cabin inward'), 'contact': ('cabin','becomes the floor')},
    },
    ISLAND: {
        'title': 'How the Hunger Games Island Spins Without the Shore Moving',
        'slug': 'how-the-hunger-games-island-spins',
        'cover': 'THE ISLAND MOVES.\nTHE SHORE STAYS STILL.',
        'score': 9.5,
        'description': 'A look at the rotating island from Catching Fire and an original engineering interpretation of what could turn it.',
        'tags': '#TheHungerGames #CatchingFire #Gears',
        'refs': [('Film production effects breakdown', 'https://www.fxguide.com/fxfeatured/catching-fire-meet-the-real-gamemaker/')],
        'shots': (
            ('open', 'That dock just swung past the same rock. The whole island is turning.',
             'Wide view of the island and its dock turning past a fixed rock on the shore.'),
            ('drive', 'Here’s one way it could work. A small gear drives a ring attached beneath the island. Rollers carry its weight while the ring turns.',
             'Underwater cutaway labeled Imagined mechanism. Hold gear, ring, rollers and fixed base through the motion.'),
            ('payoff', 'Now look back at that rock. The shore stays still as the island swings past.',
             'Return to the same wide view as the dock passes the rock again.'),
        ),
        'marks': {'drive': ('drive','small gear'), 'ring': ('drive','beneath the island'),
                  'roller': ('drive','rollers carry its weight'), 'pass': ('payoff','swings past')},
    },
    WORM: {
        'title': 'Why a Tiny Hook Rolls a Giant Sandworm',
        'slug': 'why-a-tiny-hook-rolls-a-giant-sandworm',
        'cover': 'TINY HOOK.\nGIANT SANDWORM.',
        'score': 9,
        'description': 'An original 3D illustration of how a maker hook turns a sandworm in the world of Dune.',
        'tags': '#Dune #Sandworm #MovieMechanisms',
        'refs': [('HBO sandworm scene', 'https://www.youtube.com/watch?v=WXFHNM-RuG8'),
                 ('Sandworm lore reference', 'https://windsofdune.net/dune_encyclopedia/DUNE_ENCYCLOPEDIA.pdf#page=509')],
        'shots': (
            ('open', 'This tiny hook makes a giant sandworm roll. Watch where it catches.',
             'Start wide on the Motion LAB technician alongside the moving worm, then close in on the hook side.'),
            ('hook', 'The hook lifts one plate and opens a gap in the armor. The worm rolls until that gap faces up, away from the sand.',
             'Hold the view through hook contact, plate lift and the gap rotating toward the sky.'),
            ('payoff', 'The rider was hanging off the side. Now the same roll has brought him onto its back.',
             'Pull back mid-roll and show the same technician rise onto the back with the hook still attached.'),
        ),
        'marks': {'lift': ('hook','lifts one plate'), 'gap': ('hook','opens a gap'),
                  'roll': ('hook','worm rolls'), 'up': ('hook','faces up'), 'back': ('payoff','onto its back')},
    },
}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episodes', nargs='+', choices=FILMS)
    for key in parser.parse_args().episodes:
        episode = FILMS[key]
        record_mode_a(WORK/key, episode['title'], episode['slug'], episode['cover'],
                      episode['shots'], episode['marks'], (.20,.24,.34))
