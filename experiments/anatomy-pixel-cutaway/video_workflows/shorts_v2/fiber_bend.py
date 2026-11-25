"""Show an optical fiber losing and recovering light as its bend radius changes."""

import math

from lab_test import LabTest, disc, screw, travel
from pixel_experiments import arrow, box, label
from ratchet import AMBER, GLINT, MINT, PAPER


CENTER = 174
SOURCE = 74
OUTPUT = 275
FOOT = 368
APEX = 221
LOOSE = 63
TIGHT = 22
CYAN = (115, 255, 217)


def light(gain):
    return tuple(round(channel * gain) for channel in CYAN)


def cubic(a, b, c, d):
    points = []
    for i in range(28):
        u = i / 27
        v = 1 - u
        points.append(tuple(v**3 * w + 3 * v*v*u * x + 3 * v*u*u * y + u**3 * z
                            for w, x, y, z in zip(a, b, c, d)))
    return points


def arch(cx, cy, radius, count=40):
    return [(cx + radius * math.cos(math.pi + i * math.pi / count),
             cy + radius * math.sin(math.pi + i * math.pi / count)) for i in range(count + 1)]


def route(radius):
    cy = APEX + radius
    x1, x2 = CENTER - radius, CENTER + radius
    left = cubic((SOURCE, FOOT), (SOURCE, cy + 36), (x1, cy + 25), (x1, cy))
    right = cubic((x2, cy), (x2, cy + 25), (OUTPUT, cy + 36), (OUTPUT, FOOT))
    return [*left[:-1], *arch(CENTER, cy, radius), *right[1:]]


def stroke(draw, points, color, width):
    draw.line(points, fill=color, width=width, joint="curve")


def glass(draw, path, width):
    stroke(draw, [(x + 3, y + 4) for x, y in path], "#10202c", width + 3)
    stroke(draw, path, "#466f78", width)
    stroke(draw, path, "#24515c", width - 3)
    stroke(draw, path, "#15313b", width - 8)


def housing(draw, x, intensity, name):
    for radius, multiplier in ((34, .19), (26, .30), (18, .47)):
        disc(draw, (x, FOOT + 11), radius, light(intensity * multiplier + .025))
    box(draw, (x - 33, FOOT + 2, x + 34, FOOT + 46), "#233b48", "#6c8794", 6)
    box(draw, (x - 24, FOOT + 10, x + 23, FOOT + 35), "#102633", "#345765", 4)
    box(draw, (x - 11, FOOT - 1, x + 11, FOOT + 11), "#5c7987", GLINT, 3)
    indicator_radius = 13 if name == "TIP" else 8
    disc(draw, (x, FOOT + 23), indicator_radius, light(intensity * .77), "#33595a")
    disc(draw, (x, FOOT + 23), indicator_radius - 5, light(intensity))
    screw(draw, (x - 26, FOOT + 37), 2)
    screw(draw, (x + 26, FOOT + 37), 2)
    label(draw, (x, FOOT + 48), name, 12, PAPER)


def rail(draw, severity):
    box(draw, (47, 176, 302, 191), "#253948", "#527183", 4)
    draw.line((55, 184, 292, 184), fill="#142531", width=4)
    for x in range(67, 290, 13):
        draw.line((x, 188, x, 191), fill="#62808c")
    for x in (53, 296):
        screw(draw, (x, 183), 3)
    radius = LOOSE + (TIGHT - LOOSE) * severity
    for side in (-1, 1):
        position = CENTER + side * (radius + 21)
        elbow = CENTER + side * (radius * .68 + 4)
        draw.line((position, 183, position, 204, elbow, 218), fill="#6c8d97", width=8)
        draw.line((position - 2, 185, position - 2, 202, elbow - 1, 216), fill="#a3b9bb", width=2)
        box(draw, (position - 10, 173, position + 10, 192), "#52697b", "#859faa", 4)
        box(draw, (elbow - 7, 208, elbow + 7, 222), "#ae6836", AMBER, 3)


def pulse(draw, points, time, gain=1.0):
    for i in range(4):
        position = (time * .48 + i / 4) % 1
        index = round(position * (len(points) - 1))
        section = points[max(0, index - 2):index + 1]
        output_gain = gain if position > .55 else 1
        if len(section) > 1:
            stroke(draw, section, light(.97 * output_gain), 4)
        disc(draw, points[index], 2, light(output_gain))


def main_rig(draw, time, severity, mark=False):
    box(draw, (30, 159, 318, 438), "#142634", "#597586", 8)
    box(draw, (35, 165, 313, 433), "#132733", "#304b5d", 5)
    for x in (42, 306):
        for y in (171, 425):
            screw(draw, (x, y), 3)
    for y in range(205, 350, 15):
        draw.line((45, y, 304, y), fill="#193441")
    for x in range(58, 300, 16):
        draw.line((x, 198, x, 350), fill="#1a3441")

    radius = LOOSE + (TIGHT - LOOSE) * severity
    path = route(radius)
    dim = 1 - .92 * severity**1.65
    glass(draw, path, 17)
    midpoint = len(path) // 2
    stroke(draw, path[:midpoint + 1], light(.43), 5)
    stroke(draw, path[midpoint:], light(.46 * dim), 5)
    pulse(draw, path, time, dim)
    if severity > .22:
        for index in range(14):
            angle = math.radians(211 + index * 9)
            reach = radius + 11 + (index % 4) * 4 * severity
            x = CENTER + reach * math.cos(angle)
            y = APEX + radius + reach * math.sin(angle)
            disc(draw, (x, y), 1 + (index % 3 == 0), light((.18 + (index % 4) * .11) * severity))
    rail(draw, severity)
    housing(draw, SOURCE, 1, "INPUT")
    housing(draw, OUTPUT, dim, "TIP")
    if mark:
        draw.line((CENTER, APEX - 17, CENTER, APEX - 6), fill=AMBER)
        disc(draw, (CENTER, APEX - 3), 3, AMBER, "#7a602b")


def refracted_ray(cx, cy, radius, core_half, origin):
    """Refract a ray through the outer core/cladding boundary of this bend."""
    outer = radius + core_half
    offset = -.41 * radius
    height = math.sqrt(outer*outer - offset*offset)
    hit = (cx + offset, cy - height)
    normal = (offset / outer, -height / outer)
    incident = (hit[0] - origin[0], hit[1] - origin[1])
    length = math.hypot(*incident)
    incident = (incident[0] / length, incident[1] / length)
    projection = sum(a * b for a, b in zip(incident, normal))
    tangent = tuple(a - projection * b for a, b in zip(incident, normal))
    ratio = 1.49 / 1.40
    transmitted = ratio * math.hypot(*tangent)
    outward = math.sqrt(max(0, 1 - transmitted*transmitted))
    distance = 60
    end = tuple(p + distance * (outward * n + ratio * t) for p, n, t in zip(hit, normal, tangent))
    return hit, end


def bend_detail(draw, arrival, leaking, visibility):
    """Trace a representative ray inside the same fiber shown in the wide rig."""
    if visibility <= 0:
        return
    path = route(TIGHT)
    approach = path[18:34]
    shown = max(1, round((len(approach) - 1) * arrival * visibility))
    if shown > 1:
        stroke(draw, approach[:shown + 1], light(.96), 3)
        disc(draw, approach[shown], 3, light(1))
    if leaking <= 0:
        return
    hit, far = refracted_ray(CENTER, APEX + TIGHT, TIGHT, 6, approach[-1])
    draw.line((approach[-1], hit), fill=light(.84), width=3)
    disc(draw, hit, 4, AMBER, "#f3c184")
    target = tuple(a + (b - a) * .66 * leaking * visibility for a, b in zip(hit, far))
    arrow(draw, hit, target, MINT, 3, 7)


def compare(draw, time, reveal=1.0):
    for x, name, amount, color in ((102, "TIGHT", 1.0, AMBER), (246, "OPEN", 1 - reveal, MINT)):
        box(draw, (x - 67, 166, x + 67, 429), "#152a35", "#486474", 6)
        label(draw, (x, 183), name, 17, color)
        radius = 22 + 27 * (1 - amount)
        path = [(x - radius, 341), *arch(x, 280, radius), (x + radius, 341)]
        glow = 1 - .92 * amount**1.65
        glass(draw, path, 14)
        split = len(path) // 2
        stroke(draw, path[:split + 1], light(.63), 3)
        stroke(draw, path[split:], light(.57 * glow), 3)
        pulse(draw, path, time, glow)
        disc(draw, (x, 280 - radius - 9), 3, AMBER)
        if glow > .45:
            disc(draw, (x + radius, 343), 19, light(.44 * glow))
        disc(draw, (x + radius, 343), 11, "#284750", "#557887")
        disc(draw, (x + radius, 343), 7, light(glow))
        disc(draw, (x - radius, 343), 5, MINT)
        label(draw, (x, 384), "DIM TIP" if glow < .55 else "BRIGHT TIP", 13, PAPER)


class FiberShort(LabTest):
    def __init__(self, story, narration):
        super().__init__(story, narration)
        self.tight_start = .32
        self.tight_end = 2.35
        self.leak = self.spoken_event("some escapes", self.starts[2] + 2.15, self.starts[2])
        self.open_start = self.spoken_event("open up", self.starts[3] + .62, self.starts[3])
        self.open_end = self.starts[4] + 1.25

    def spoken_event(self, phrase, fallback, beat_start):
        try:
            at = self.on(phrase)
        except ValueError:
            return fallback
        return at if beat_start <= at < beat_start + 4 else fallback

    def severity(self, time):
        squeeze = travel(time, self.tight_start, self.tight_end)
        return squeeze * (1 - travel(time, self.open_start, self.open_end))

    def draw_rig(self, draw, time, shot):
        if shot == 0 and self.story.get("opening") == "b":
            compare(draw, time, travel(time, .25, 1.8))
        elif shot == 2:
            main_rig(draw, time, self.severity(time), mark=True)
            arrival = travel(time, self.starts[2] + .48, self.leak)
            leaking = travel(time, self.leak, self.leak + .46)
            visibility = travel(time, self.starts[2] + .25, self.starts[2] + .50)
            visibility *= 1 - travel(time, self.starts[3] - .72, self.starts[3] - .42)
            bend_detail(draw, arrival, leaking, visibility)
        elif shot == 5:
            compare(draw, time)
        else:
            main_rig(draw, time, self.severity(time), mark=shot in (1, 3, 4))

    def camera(self, time):
        if self.starts[2] <= time < self.starts[3]:
            zoom_in = travel(time, self.starts[2], self.starts[2] + .32)
            zoom_out = 1 - travel(time, self.starts[3] - .48, self.starts[3] - .08)
            return (CENTER, APEX + 10), zoom_in * zoom_out, 2.58
        amount = travel(time, self.starts[4], self.starts[4] + .62)
        amount *= 1 - travel(time, self.starts[5] - .62, self.starts[5] - .08)
        return (190, 303), amount, 1.12

    def readout(self, time, shot):
        if shot == 2:
            return ("SAME SOURCE", MINT), ("LEAK AT BEND", AMBER)
        if shot == 5 or (shot == 0 and self.story.get("opening") == "b"):
            return ("TIGHT · DIM", AMBER), ("OPEN · BRIGHT", MINT)
        severity = self.severity(time)
        tip = "TIP DIM" if severity > .65 else "TIP BRIGHT"
        return ("INPUT ON", MINT), (tip, AMBER if severity > .65 else MINT)

    def cues(self):
        yield round(self.tight_start * 30) / 30, "slider", 0, .75, -.22
        yield round(self.tight_end * 30) / 30, "slider", 0, .81, .13
        yield self.leak + 1 / self.narration.fps, "optical", 0, .44, -.38
        yield self.open_start, "slider", 0, .61, 0
        yield round(self.open_end * 30) / 30, "optical", 0, .56, .44
