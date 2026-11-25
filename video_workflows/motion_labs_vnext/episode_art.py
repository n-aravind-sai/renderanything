"""Shared drawing and pose helpers for the three mechanism episodes."""

from math import cos, radians, sin
from random import Random

from flood_gate import Pose, box, character_drawing, line, poly, ramp

DRAW_SIZE = (284, 316)
INK = "#24343a"
CREAM = "#fff0d2"
CYAN = "#78d9e5"
GREEN = "#a5e79a"
AMBER = "#ffc76f"
RED = "#ff927c"


def progress_of(beat, frame):
    return (frame - beat["frame"]) / max(1, beat["stop"] - beat["frame"] - 1)


def camera_crop(x, y, width):
    left = max(0, min(DRAW_SIZE[0] - width, x - width / 2))
    return round(left), round(y - 100), round(left + width), round(y + 100)


def align_action_frames(story, words, scene_cues):
    beats = []
    for beat in story['beats']:
        cues = scene_cues.get(beat['scene'], ())
        spoken = {}
        for word in words:
            token = word.text.casefold().strip('.,!?…')
            if token in cues and beat['frame'] <= word.start < beat['stop']:
                spoken.setdefault(token, word.start)
        beats.append({**beat, 'action_frames': spoken} if cues else beat)
    return {**story, 'beats': beats}


def cue_progress(beat, key, default):
    frame = beat.get('action_frames', {}).get(key)
    return progress_of(beat, frame) if frame is not None else default


def grain(draw, width, top, bottom, colors, seed, count=145):
    rng = Random(seed)
    for _ in range(count):
        x, y = rng.randrange(width), rng.randrange(top, bottom)
        draw.line((x, y, x + rng.randrange(2, 8), y), fill=rng.choice(colors))


def pipe(draw, points, metal, bright, width=12):
    line(draw, points, INK, width + 4)
    line(draw, points, metal, width)
    line(draw, [(x, y - 2) for x, y in points], bright, 2)


def arrow(draw, start, stop, color, width=2):
    x, y = stop
    dx, dy = x - start[0], y - start[1]
    length = max(1, (dx * dx + dy * dy) ** .5)
    ux, uy = dx / length, dy / length
    line(draw, (start, stop), color, width)
    poly(draw, ((x, y), (x - 7 * ux + 3 * uy, y - 7 * uy - 3 * ux),
                (x - 7 * ux - 3 * uy, y - 7 * uy + 3 * ux)), color)


def spring(draw, center, top, bottom, width, color, coils=6):
    points = [(center, top)]
    for step in range(1, coils * 2):
        points.append((center + width * (-1) ** step, top + (bottom - top) * step / (coils * 2)))
    points.append((center, bottom))
    line(draw, points, INK, 4)
    line(draw, points, color, 2)


def gear(draw, x, y, radius, teeth, angle, body, highlight, *, vertical=1):
    """Draw repeated flanks and separate the hub from the load-bearing teeth."""
    points = []
    for tooth in range(teeth):
        for phase, depth in ((.02, .79), (.23, 1), (.68, 1), (.87, .79)):
            a = radians(angle + 360 * (tooth + phase) / teeth)
            points.append((x + radius * depth * cos(a), y + radius * depth * sin(a) * vertical))
    poly(draw, points, body, INK, 2)
    r = radius * .56
    draw.ellipse((x - r, y - r * vertical, x + r, y + r * vertical), outline=highlight, width=2)
    for spoke in range(4):
        a = radians(angle + spoke * 90)
        line(draw, ((x + 5 * cos(a), y + 5 * sin(a) * vertical),
                    (x + (r - 2) * cos(a), y + (r - 2) * sin(a) * vertical)), highlight, 2)
    draw.ellipse((x - 5, y - max(3, 5 * vertical), x + 5, y + max(3, 5 * vertical)),
                 fill=highlight, outline=INK)


def standing(actor, x, ground, facing, frame, *, target=None, gesture="rest", angle=0, expression="focused"):
    hip = (x, ground - 40)
    shoulder = (x + 3 * facing, ground - 69)
    head = (x + 7 * facing, ground - 91, angle + .025 * sin(frame * .065))
    feet = ((x - 10 * facing, ground - 1), (x + 11 * facing, ground))
    pose = Pose(hip, shoulder, head, target or (x + 10 * facing, ground - 30))
    return character_drawing(pose, feet, gesture, actor, 0, facing,
                             frame % (121 if facing > 0 else 149) in (60, 61, 62),
                             reach_left=facing < 0, foot_direction=facing, expression=expression)


def lead(draw, label, name, at, target, color=CREAM, size=11):
    x, y = at
    side = 1 if target[0] > x else -1
    line(draw, ((x + 6 * side, y + 8), (x + 14 * side, y + 13), target), color)
    tx, ty = target
    box(draw, (tx - 1, ty - 1, tx + 1, ty + 1), color)
    label(x, y, name, color, size)
