"""Approved scripts and the shared 30 fps frame clock."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'renders/previews/motion-lab-3d-chairlift-washer'
FPS = 30
SIZE = (1080, 1920)

EPISODES = {
    'chairlift': {
        'title': 'Why Ski Lifts Let Go of the Cable',
        'slug': 'why-ski-lifts-let-go-of-the-cable',
        'header': 'Why ski lifts let go\nof the cable',
        'beats': [
            ('approach', 'This chair slows down. Look at the cable.'),
            ('release', 'Inside the station, a rail presses a lever and opens the grip.'),
            ('boarding', 'The chair rides on its own track. A row of tires slows it for boarding.'),
            ('speed', 'Farther along, faster tires bring the chair back up to cable speed.'),
            ('grip', 'Once the speeds match, a spring closes the grip around the cable.'),
            ('proof', 'One chair creeps through the station while the other heads uphill at full speed. And here comes another.'),
        ],
    },
    'washer': {
        'title': 'The Ring of Salt Water That Steadies a Washer',
        'slug': 'the-ring-of-salt-water-that-steadies-a-washer',
        'header': 'Why this washer\nshakes less',
        'beats': [
            ('thump', 'One wet towel can make this whole washer shake.'),
            ('towel', 'The towel hugs one side of the spinning basket, making it wobble.'),
            ('ring', 'Around the top is a sealed ring, partly filled with salt water.'),
            ('brine', 'Once the basket spins fast enough, the salt water shifts to the side opposite the towel.'),
            ('counterweight', 'That moving water acts like a counterweight. The towel stays put.'),
            ('proof', 'Same load. Same speed. Watch how much less it shakes.'),
        ],
    },
}
