"""Approved checkout-scanner Short and its word-aligned picture cues."""

from induction_mode_a import record_mode_a
from mechanism_batch import WORK as BATCH_WORK


KEY = 'checkout-scanner'
WORK = BATCH_WORK / KEY
SLUG = 'the-laser-hits-the-barcode-why-wont-it-scan'
TITLE = 'The Laser Hits the Barcode. Why Won’t It Scan?'
COVER = 'THE LASER HITS.\nWHY NO BEEP?'
SHOTS = (
    ('hook', 'That laser hits the barcode. So why is there no beep?',
     'A box is already sliding past the checkout glass. One red sweep hits the sideways label. '
     'The register display stays blank and there is no beep.'),
    ('miss', 'The laser sweeps along the stripes. To read the code, it has to cross them.',
     'Push in and trace the sweep along the sideways bars. The sweep never traverses the code.'),
    ('optics', 'Under the glass, a spinning mirror sends one laser toward a row of angled mirrors. '
     'Each kicks the sweep out in a different direction.',
     'Track down through the registered counter into a cutaway. Follow the emitter, spinning '
     'polygon, and two fixed mirrors. Show where their different sweeps land on the same label.'),
    ('proof', 'Same box. Same pass. This time, one sweep crosses every bar and gap. '
     'The scanner reads the light that bounces back.',
     'Replay the original box path, angle, speed, and framing with the multi-angle pattern. '
     'Follow the complete sweep. The register adds the item and the scanner beeps.'),
)
MARKS = {
    'hits': ('hook', 'laser hits'),
    'along': ('miss', 'sweeps along'),
    'cross': ('miss', 'to read the code'),
    'spin': ('optics', 'spinning mirror'),
    'laser': ('optics', 'one laser'),
    'fixed': ('optics', 'angled mirrors'),
    'direction': ('optics', 'different direction'),
    'replay': ('proof', 'same box'),
    'sweep': ('proof', 'one sweep crosses'),
    'return': ('proof', 'light that bounces back'),
}


if __name__ == '__main__':
    record_mode_a(WORK, TITLE, SLUG, COVER, SHOTS, MARKS, (.16, .12, .16, .34))
