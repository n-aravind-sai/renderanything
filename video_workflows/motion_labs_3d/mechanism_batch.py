"""Approved scripts for three explanatory Motion LAB Shorts."""

from episodes import FPS, ROOT, SIZE

WORK = ROOT / 'renders/previews/motion-lab-3d-induction-wing-tires'

SHORTS = {
    'induction': {
        'title': 'Why an Induction Stove Ignores One Pan',
        'slug': 'why-an-induction-stove-ignores-one-pan',
        'cover': 'WHY THIS PAN\nWON’T HEAT',
        'description': 'Two pans, one cooktop. A 3D cutaway shows how changing magnetic fields heat compatible cookware, and a magnet test shows how to check the pan you own.',
        'tags': '#InductionCooking #Physics #Engineering #HowItWorks #MotionLAB',
        'score': 9.5,
        'refs': [('EPRI induction demonstration', 'https://restservice.epri.com/publicdownload/000000000001008976/0/Product'),
                 ('Bosch cookware compatibility', 'https://www.bosch-home.com/us/owner-support/get-support/what-is-induction-cookware'),
                 ('Reference Short', 'https://www.youtube.com/watch?v=eSewPDHRVVs')],
        'shots': (
            ('swap', 6, 'Same stove, same amount of water. Why does only one pan boil?', 'Match-cut from a plain aluminum pan to a steel pan on the same burner. Show both water surfaces in a labeled time-compressed comparison.'),
            ('coil', 8, 'Under the glass, a copper coil creates a magnetic field that changes direction thousands of times a second.', 'Move below the glass into an aligned cutaway. Show the coil and the direction change in slow motion.'),
            ('heat', 10, 'That field drives loops of current through the steel pan’s base. The metal’s resistance turns that current into heat, right in the pan.', 'Follow the field to the steel base. Show current loops in the metal, then the base warming and bubbles rising.'),
            ('magnet', 12, 'This plain aluminum pan doesn’t work on this stove. Before you replace a pan, try a magnet. If it sticks firmly to the bottom, that’s a good sign.', 'Use two cold pans at the counter. Show the magnet dropping from aluminum and clicking onto steel.'),
        ),
    },
    'wing': {
        'title': 'Why Some Airplane Wings Inflate',
        'slug': 'why-some-airplane-wings-inflate',
        'cover': 'WHY THIS WING\nINFLATES',
        'description': 'A rubber boot hides along the front edge of some aircraft wings. See air inflate its channels, ice fracture, and the slipstream carry the broken ice away.',
        'tags': '#Aviation #Airplane #Engineering #HowItWorks #MotionLAB',
        'score': 9.25,
        'refs': [('NASA deicing systems and wind tunnel test', 'https://aircrafticing.grc.nasa.gov/1_1_3_7.html'),
                 ('AOPA winter aviation context', 'https://aopa.org/news-and-media/all-news/2026/november/10/warm-up-for-cold-weather-flying')],
        'shots': (
            ('window', 5, 'Watch this wing. That black strip just cracked the ice.', 'From a turboprop window, show the dark leading edge bulging and cracking the ice.'),
            ('air', 8, 'It’s called a deicing boot. Under the rubber skin are hollow channels that fill with compressed air.', 'Move toward the same part of the wing. Follow compressed air inside the hollow channels in an aligned cutaway.'),
            ('shed', 10, 'As those channels inflate, the rubber changes shape. The ice cracks and breaks loose, and the airflow sweeps the pieces away.', 'Hold the same close angle through inflation, fracture and downstream ice motion.'),
            ('replay', 12, 'Here’s that moment from the side. The boot pushes the ice up, then the air sweeps it back. The rubber settles flat against the wing again.', 'Replay from a side angle in slow motion. Hold the flattened boot with a few remaining ice flecks.'),
        ),
    },
    'tires': {
        'title': 'Why Winter Tires Have Tiny Slits',
        'slug': 'why-winter-tires-have-tiny-slits',
        'cover': 'THE TINY CUTS\nTHAT GRIP SNOW',
        'description': 'Look closely at where a winter tire touches packed snow. A matched 3D demonstration shows the extra biting edges that tread slits, called sipes, add.',
        'tags': '#WinterTires #Engineering #Snow #HowItWorks #MotionLAB',
        'score': 8.75,
        'refs': [('Michelin winter tire tread', 'https://www.michelinman.com/auto/auto-tips-and-advice/tire-buying-guide/what-is-a-winter-tire'),
                 ('November 2026 winter tire test', 'https://www.youtube.com/watch?v=MPqS8iRd_v8')],
        'shots': (
            ('brake', 6, 'Watch this tire brake on packed snow. The edges helping it grip are almost invisible.', 'Start with a moving wheel. Follow it down to the tread and snow contact patch while braking.'),
            ('sipes', 8, 'Those hairline cuts are called sipes. When the tread flexes against the snow, those cuts give it more edges to grip with.', 'Magnify one rubber block. Show the slits and trace the edges under load.'),
            ('match', 10, 'Here are two blocks made from the same rubber, pressed into the same snow. The only change is the slits.', 'Show the plain and siped sample blocks side by side. Press both into equally prepared snow under equal pressure.'),
            ('pull', 11, 'Pull both the same way. See how the snow bunches at those extra edges? Each slit gives the rubber more places to bite.', 'Move both blocks the same direction at the same speed. Hold on the snow pushing against the extra edges, then return to the rolling tire.'),
        ),
    },
}


def phase(value, start, stop):
    t = min(1., max(0., (value-start)/(stop-start)))
    return t*t*(3.-2.*t)
