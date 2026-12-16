"""Picture timeline for the six Reverse Decision Shorts in The Cracked Watch."""

from dataclasses import dataclass
import math


FPS = 30
TOTAL = 540
VISION = 153
RETURN = VISION + 45
FORK = 36
STRIKE = 61
SAVE = 223
CLUE = 349
NEXT = 514
W, H = 540, 960


@dataclass(frozen=True)
class Episode:
    number: int
    slug: str
    title: str
    cover: tuple[str, str]
    hook: str
    future: str
    change: str
    clue: str
    impact: str
    saved: str
    colors: tuple[str, str, str, str]


EPISODES = (
    Episode(23, 'the-key-at-the-drain', 'The Key at the Drain', ('KEY VS.', 'DRAIN'),
            'A brass key teeters on the edge of a stone ledge above the street drain.',
            'His reaching fingers knock it over. The key rattles once and disappears into the drain.',
            'He puts his free palm below the ledge first. The key drops into it and stays there.',
            'The cat paws at a thin shadow on the wall. He picks up the key and spots the service-map symbol stamped into its bow.',
            'impact-light-hard', 'click-latch-soft', ('#a3c2b7', '#678789', '#747775', '#d8af7a')),
    Episode(24, 'the-map-in-the-wind', 'The Map in the Wind', ('ONE LAST', 'GUST'),
            'The matching symbol is printed on a folded service map balanced beside a fence.',
            'He reaches for a loose corner. A gust lifts the sheet and carries it through the bars.',
            'He plants his thumb on the center fold before the edge can lift.',
            'The cat taps the circled door on the map. He hears the backward tick and looks down toward his pocket.',
            'foley-paper-slide', 'foley-paper-touch', ('#c8c09a', '#98926d', '#677369', '#e3ad71')),
    Episode(25, 'the-sign-that-swung-early', 'The Sign That Swung Early', ('THE SIGN', 'SWUNG FIRST'),
            'He follows the map to a service passage, key in hand beneath a hanging sign.',
            'The sign turns ahead of the breeze and hits the key out of his raised hand.',
            'He ducks early and drops his key hand below the arc. The sign passes over him.',
            'The cat tracks a long shadow stretching to the sign. He hears the tick and follows the shadow toward the service door.',
            'impact-light-hard', 'impact-light-soft', ('#9aa5b1', '#657885', '#574d64', '#d4a785')),
    Episode(26, 'the-door-that-opens-twice', 'The Door That Opens Twice', ('THE DOOR', 'SNAPPED SHUT'),
            'The key is in the lock on the half-open service door. He reaches to turn it.',
            'The shadow grabs the free edge. The door slams while the key is half turned and snaps the shaft.',
            'He plants his boot against the base of the door before turning the key. The door stops against the sole.',
            'He sees the shadow pull away from the door and into the dark. The cat slips past his boot and he follows.',
            'mechanical-latch-heavy', 'mechanical-latch-light', ('#7c9b96', '#54726f', '#3e515c', '#caa579')),
    Episode(27, 'the-clock-behind-the-wall', 'The Clock Behind the Wall', ('WAIT FOR', 'THE SWING'),
            'A brass pendulum sweeps in front of a handle on a wall cover. He reaches toward the handle.',
            'He reaches across its path too early. It clips his knuckles and swings on.',
            'He stops his reach short and lets the bob pass. He pulls the cover aside in the gap.',
            'The cat looks up at the exposed clock. He holds up his pocket watch and sees the same branching crack on both faces.',
            'impact-light-firm', 'mechanical-latch-light', ('#726f8a', '#4b4a65', '#333843', '#dab176')),
    Episode(28, 'the-watch-that-cast-the-shadow', 'The Watch That Cast the Shadow', ('IT WAS', 'THE WATCH'),
            'He holds the cracked watch in a pool of light in front of the exposed clock.',
            'The watch ticks backward. A hand-shaped shadow slips through the crack and reaches for the lamp.',
            'He covers the crack with his free palm an instant before the shadow escapes. It recoils into the watch and the light holds.',
            'The cat steps back into the light. He lifts one finger just enough to see the crack twitch, then closes his palm again.',
            'notification-failure-low', 'click-latch-firm', ('#665d80', '#45415c', '#31313c', '#e5b77d')),
)


def ramp(frame, start, end):
    return min(1.0, max(0.0, (frame - start) / (end - start)))


def smooth(frame, start, end):
    t = ramp(frame, start, end)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def between(a, b, t):
    return tuple(mix(x, y, t) for x, y in zip(a, b, strict=True))


def cue_frame(frame):
    if frame < VISION:
        return frame, False
    if frame < VISION + 12:
        return 120, False
    if frame < VISION + 30:
        sample = (104, 83, STRIKE, 44)[(frame - VISION - 12) * 4 // 18]
        return sample, False
    if frame < RETURN:
        return FORK, False
    return FORK + frame - RETURN, True


def cover_motion(n):
    slide = smooth(n, 110, 145)
    return 258 - 48 * slide, 408 - 164 * slide


def solve_input(number, n, retry):
    """Author world-space tip and prop positions for one beat of each episode."""
    index = number - 23
    approach = smooth(n, 0, STRIKE)
    hit = smooth(n, STRIKE, 88)
    rest = smooth(n, 100, 140)
    chosen = smooth(n, FORK, STRIKE)
    after = smooth(n, STRIKE, 95)
    clue = smooth(n, 169, 226) if retry else 0
    duck = 0
    walk = 0
    foot = (151, 619)
    second = (190, 492)
    angle = 0
    target = (259, 456)
    contact = None
    if index == 0:
        # Both branches share finger contact at the ledge. The lower hand catches the falling key.
        key = (271 + 21 * hit, 461 + (42 if retry else 139) * hit)
        prop = between(key, (274, 456), clue) if retry else key
        angle = -1.05 * hit * (1 - clue)
        target = between((210, 426), (268, 454), approach * (1 - .60 * after))
        second = between(second, (292, 507), chosen) if retry else second
        if retry and n >= 88:
            target = between(target, (prop[0] - 2, prop[1]), clue)
            second = between(second, (prop[0], prop[1] + 4), clue)
            contact = ('second', 0, 4)
        elif n == STRIKE:
            contact = ('main', -3, -7)
    elif index == 1:
        t = hit if not retry else .0
        prop = (262 + t * 150, 456 - 89 * t + 20 * math.sin(math.pi * t))
        angle = -.9 * t
        edge = between((277, 449), (246, 435), chosen) if retry else (277, 449)
        target = between((199, 415), edge, approach)
        if retry and STRIKE <= n <= 178:
            contact = ('main', -16, -21)
        retreat = smooth(n, 126, 167) if not retry else smooth(n, 178, 211)
        target = between(target, (215, 451), retreat)
    elif index == 2:
        duck = 42 * chosen * (1 - smooth(n, 91, 135)) if retry else 4 * hit
        t = smooth(n, 49, 76) * (1 - smooth(n, 86, 128))
        prop = (303 - 55 * t, 409 + 13 * t)
        angle = .52 * t
        common = (mix(221, 248, approach), mix(424, 421, approach))
        if retry:
            key = between(common, (203, 497), chosen)
            key = between(key, (215, 438), smooth(n, 97, 142))
        else:
            key = (common[0] + 93 * hit, common[1] - 36 * hit + 105 * hit ** 3)
        target = (key[0] - 6, key[1] + 5) if retry or n <= STRIKE else (235 - 33 * rest, 433 + 14 * rest)
    elif index == 3:
        t = hit if not retry else .19 * hit
        prop = (284 - 33 * t, 457)
        angle = t
        target = between((205, 439), (270, 457), approach)
        if STRIKE <= n <= (111 if retry else 75):
            contact = ('main', -14, 0)
        target = between(target, (215, 450), smooth(n, 79, 127))
        if retry:
            foot = between(foot, (256, 619), chosen)
            walk = 40 * smooth(n, 212, 309)
            foot = between(foot, (213, 619), smooth(n, 212, 287))
            foot = (foot[0],foot[1]-12*math.sin(math.pi*smooth(n,212,287)))
    elif index == 4:
        t = smooth(n, 41, 73) * (1 - smooth(n, 82, 114))
        prop = (270 - t * 38 + (35 * smooth(n, 96, 122) if retry else 0), 451 - t * 10)
        target = between((202, 434), (253, 447), approach)
        if retry:
            target = between(target, (199, 444), chosen * (1 - smooth(n, 93, 107)))
            target = between(target, (cover_motion(n)[0] + 1, 446), smooth(n, 96, 110))
            target = between(target, (224, 408), clue)
        else:
            target = between(target, (211, 483), smooth(n, 64, 84))
    else:
        prop = between((225, 444), (260, 443), approach)
        target = between((213, 456), (248, 455), approach)
        contact = ('main', -12, 12)
        if retry:
            second = between(second, (264, 440), chosen)
            if n >= STRIKE:
                contact = ('both', -12, 12)
    shoulder = (154 + walk, 437 + duck)
    far = (168 + walk, 468 + duck)
    target = (target[0] + walk, target[1])
    second = (second[0] + walk, second[1])
    if index == 2:
        second = (second[0], second[1] + duck)
    peek = smooth(n, 288, 308) * (1 - smooth(n, 316, 339)) if index == 5 and retry else 0
    return {'prop': prop, 'angle': angle, 'target': target, 'second': second, 'shoulder': shoulder,
            'far': far, 'contact': contact, 'foot': foot, 'duck': duck, 'walk': walk, 'peek': peek}
