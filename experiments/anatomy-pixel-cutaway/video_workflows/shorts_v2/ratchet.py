"""The Motion LAB's marked-socket test, using one clock for gear motion and sound."""

from bisect import bisect_right
from dataclasses import dataclass
import math
import random

from PIL import Image, ImageDraw

from layout import SafeArea
from pixel_experiments import SIZE, arc_arrow, arrow, ease

NAVY = "#0b1423"
SLATE = "#4a657c"
STEEL = "#7894a6"
GLINT = "#c4d9d8"
AMBER = "#ffbf64"
MINT = "#79edca"
PAPER = "#f3ead8"
ANGLE = 22.5
TEETH = 24
TEETH_PER_SWING = 3


@dataclass(frozen=True)
class Stroke:
    start: float
    end: float
    angle: float
    motion: float
    socket: float
    driving: bool


class RatchetMotion:
    def __init__(self, beats, narration):
        starts = [beat["start"] for beat in beats]
        self.fps = narration.fps

        def spoken(phrase, fallback, limits):
            try:
                at = narration.word_frame(phrase, "ratchet action") / self.fps
            except ValueError:
                return fallback
            return at if limits[0] <= at <= limits[1] else fallback

        self.flip = spoken("flip the selector", starts[3] + .34, (starts[3] + .06, starts[3] + 1.2))
        self.strokes = []
        angle, socket = ANGLE, 0.

        def swing(start, end, driving):
            nonlocal angle, socket
            motion = -2 * angle
            self.strokes.append(Stroke(start, end, angle, motion, socket, driving))
            socket += motion if driving else 0
            angle += motion

        step = (starts[1] - .20) / 4
        for i in range(4):
            swing(i * step, (i + 1) * step, i % 2 == 0)
        catch = spoken("catches a tooth", starts[1] + 2.6, (starts[1] + .9, starts[2] - 1.15))
        swing(catch, starts[2] - .20, True)
        reset = spoken("rides over the teeth", starts[2] + 1.35, (starts[2] + .45, starts[3] - 2.0))
        swing(reset, starts[3] - .42, False)
        for i in range(4):
            swing(starts[4] + i * 1.44, starts[4] + (i + 1) * 1.44, i % 2 == 1)
        self.starts = [stroke.start for stroke in self.strokes]

    def pose(self, time):
        stroke = self.strokes[max(0, bisect_right(self.starts, time) - 1)]
        fraction = ease((time - stroke.start) / (stroke.end - stroke.start))
        moving = stroke.start <= time < stroke.end
        handle = stroke.angle + fraction * stroke.motion
        socket = stroke.socket + (fraction * stroke.motion if stroke.driving else 0)
        teeth = fraction * TEETH_PER_SWING
        lift = math.sin(math.pi * (teeth % 1)) ** .85 if moving and not stroke.driving else 0
        flipped = ease((time - self.flip) / .42)
        return handle, socket, lift, flipped, moving, stroke

    def cues(self):
        for stroke in self.strokes:
            if stroke.driving:
                yield stroke.start, "metal", 630, .15, 0
                continue
            for tooth in range(1, TEETH_PER_SWING + 1):
                phase = .5 - math.sin(math.asin(1 - 2 * tooth / TEETH_PER_SWING) / 3)
                time = stroke.start + phase * (stroke.end - stroke.start)
                yield round(time * self.fps) / self.fps, "metal", 1480, .28, .12
        yield self.flip + .29, "metal", 850, .43, 0


def rotate(x, y, angle):
    theta = math.radians(angle)
    c, s = math.cos(theta), math.sin(theta)
    return x*c - y*s, x*s + y*c


def around(radius, angle):
    return rotate(radius, 0, angle)


def rim(radius, angles):
    return [around(radius, degree) for degree in angles]


def bench():
    image = Image.new("RGB", SIZE, NAVY)
    draw = ImageDraw.Draw(image)
    for y in range(144, 463):
        for x in range(360):
            light = max(0, 1-((x-111)/218)**2-((y-251)/202)**2)
            tone = (9 + round(30*light), 17 + round(33*light), 31 + round(34*light))
            draw.point((x, y), fill=tone)
    rng = random.Random(170)
    for _ in range(490):
        x, y = rng.randrange(7, 354), rng.randrange(154, 451)
        color = image.getpixel((x, y))
        draw.point((x, y), fill=tuple(channel + rng.randrange(4, 12) for channel in color))
    return image


NECK = [(-44, 26), (-29, 51), (-19, 66), (-14, 88), (-14, 159), (-11, 165),
        (11, 165), (14, 159), (14, 88), (19, 66), (29, 51), (44, 26)]
TEARDROP = rim(53, range(150, 391, 6)) + [(39, 39), (24, 67), (13, 78),
                                         (-13, 78), (-24, 67), (-39, 39)]
COVER = rim(47, range(150, 391, 6)) + [(34, 38), (20, 63), (12, 72), (-12, 72), (-20, 63), (-34, 38)]
PAWL = [(-21,-21), (-17,-27), (-12,-28), (-10,-24), (-6,-25), (-4,-20),
        (4,-20), (6,-25), (10,-24), (12,-28), (17,-27), (21,-21),
        (20,-11), (13,-6), (7,4), (-7,4), (-13,-6), (-20,-11)]


class RatchetShort:
    def __init__(self, story, narration):
        self.story = story
        self.narration = narration
        self.motion = RatchetMotion(story["beats"], narration)
        self.area = SafeArea.for_frame(SIZE, "all")
        self.starts = [beat["start"] for beat in story["beats"]]
        self.background = bench()

    def frame(self, time):
        index = bisect_right(self.starts, time) - 1
        beat = self.story["beats"][index]
        h, g, lift, flipped, moving, stroke = self.motion.pose(time)
        zoom = ease((time - self.starts[1] + .25) / 1.35) * (1 - ease((time - self.starts[4] + 1.7) / 1.7))
        opening = ease((time - self.starts[1] - .22)/1.08) * (1 - ease((time - self.starts[4] + 1.02)/1.02))
        scale = 1.24 + .50*zoom
        cx, cy = 173, 268 - 11*zoom
        aspect = .82 + .15 * zoom
        image = self.background.copy()
        draw = ImageDraw.Draw(image)

        def project(x, y, turn=0, depth=0):
            x, y = rotate(x, y, turn)
            return round(cx + scale*x), round(cy + scale*(aspect*y + depth))

        def path(points, turn=0, depth=0):
            return [project(x, y, turn, depth) for x, y in points]

        def shape(points, color, turn=0, depth=0, outline=None):
            draw.polygon(path(points, turn, depth), fill=color, outline=outline)

        def line(points, color, turn=0, depth=0, width=1):
            draw.line(path(points, turn, depth), fill=color, width=width)

        def disc(x, y, radius, color, turn=0, depth=0, outline=None):
            px, py = project(x, y, turn, depth)
            rx, ry = radius * scale, radius * scale * aspect
            draw.ellipse((px-rx, py-ry, px+rx, py+ry), fill=color, outline=outline)

        # The stationary base gives the socket's rotation a fixed reference.
        seat = [(-91, -74), (85, -74), (96, -63), (96, 51), (85, 61), (-91, 61), (-100, 51), (-100, -63)]
        shape(seat, "#101724", depth=17)
        shape(seat, "#293847", depth=12, outline="#486272")
        line(seat[:3], "#556975", depth=12)
        disc(0, 0, 65, "#182332", depth=11)
        for x, y in ((-76,-53), (74,-53)):
            disc(x, y, 5, "#182637", depth=12, outline="#738692")
            line([(x-2,y+2), (x+2,y-2)], "#9ea5a2", depth=12)
        for depth, color in ((10,"#121c2c"), (7,"#304052"), (3,SLATE), (0,STEEL)):
            shape(NECK, color, h, depth, "#263747")
            shape(TEARDROP, color, h, depth, "#263747")
        shape([(-12,82), (-7,80), (-8,154), (-11,160), (-13,156)], "#91a8b5", h)
        shape([(5,81), (12,87), (12,158), (8,162), (6,158)], "#425e75", h)
        for y in range(103, 155, 7):
            line([(-11,y), (12,y)], "#3f596e", h)
        line(TEARDROP[13:27], GLINT, h, width=2)
        line(TEARDROP[31:45], "#314b61", h, width=2)

        # The drive gear is keyed to the socket. Its angle only changes on a drive stroke.
        disc(0, 0, 47, "#192638", h, outline=GLINT)
        shape([(-30,17), (-26,58), (0,69), (27,58), (30,17)], "#162333", h)
        points = [around(radius, tooth * (360/TEETH) + frac * (360/TEETH) + 5.5)
                  for tooth in range(TEETH) for frac, radius in ((0,34), (.19,39), (.62,39), (.86,34))]
        shape(points, "#3b5368", g, 4)
        shape(points, "#98b0bb", g, outline="#c3d8d8")
        disc(0, 0, 32, "#5c788f", g, outline="#354e69")
        disc(0, 0, 27, "#435c74", g)
        for angle in range(0, 360, 45):
            line([around(23,angle), around(27,angle)], "#89a1b0", g, width=2)

        # The selector biases the rocker. The inactive tip clears the teeth.
        pawl_turn = (1 - 2*flipped) * (12 - 8*lift)
        pivot = (0, 58 + 4.0*lift)
        pawl = [(x+pivot[0], y+pivot[1]) for x,y in (rotate(*pt, pawl_turn) for pt in PAWL)]
        shape(pawl, "#7f472d", h, 3)
        shape(pawl, "#d3914c", h, outline="#ffe0a0")
        edge = pawl[:7] if flipped < .5 else pawl[7:14]
        line(edge, AMBER, h, width=2)
        disc(*pivot, 4.2, "#263648", h, outline="#ebbb76")

        # The cover follows the housing as it lifts away. The central witness mark stays visible.
        if opening < .99:
            cover_x, cover_y = 100 * opening, -74 * opening
            cap = [(x+cover_x,y+cover_y) for x,y in COVER]
            if opening > 0:
                shape(cap, "#41596b", h, 2, "#87a0ad")
                shape(cap, "#7592a3", h, outline="#bfd0d4")
                disc(cover_x, cover_y, 21, "#536d82", h, outline="#8ba1ac")
            else:
                shape(COVER, "#71899a", h, outline="#a1b7bd")
                shape([(-28,34), (3,40), (22,55), (10,70), (-11,70), (-20,59)], "#4b6276", h)
                disc(0, 0, 46, "#7f9aaa", h, outline=GLINT)
                disc(0, 0, 39, "#526e85", h, outline="#8da8b4")
                disc(0, 0, 34, "#5f7b90", h)
                shape([(-29,-17), (-21,-28), (12,-34), (-3,-13), (-19,4), (-31,0)], "#829ca9", h)
                shape([(-27,16), (-13,24), (13,27), (30,12), (17,31), (-6,33)], "#4c677c", h)

        # Output hub and paint mark remain in the same location through the cover reveal.
        shape(rim(19,[0,60,120,180,240,300]), "#304153", g, 4, "#233242")
        shape(rim(19,[0,60,120,180,240,300]), "#adc1c6", g, outline="#e3ebe0")
        shape(rim(11,[0,60,120,180,240,300]), "#3a526c", g, outline="#677f91")
        line([around(10,-90), around(18,-90)], AMBER, g, width=max(3, round(2.7*scale)))
        disc(0, 0, 3, "#8ba5b4")

        selector = -32 + 64*flipped
        disc(0, 67, 10, "#294259", h, depth=2, outline="#a5b8ba")
        sx, sy = rotate(0, 8, selector)
        line([(0,66), (sx,66+sy)], "#1d2c40", h, width=max(6, round(scale*8)))
        line([(0,64.5), (sx,64.5+sy)], MINT if flipped > .5 else AMBER, h, width=max(3, round(scale*5)))

        if moving and (index in (0, 4) or opening > .95):
            direction = 1 if stroke.motion > 0 else -1
            radius = 27 if opening > .95 and stroke.driving else 65
            arc_arrow(draw, (cx,cy), radius*scale,
                      -160 if direction > 0 else -20, direction*(82 if index in (0,4) else 102),
                      MINT if stroke.driving else "#a6b5bb", 2, aspect)

        # Trim the art where it meets the typeset heading and captions.
        draw.rectangle((0, 0, 359, 142), fill=NAVY)
        draw.rectangle((0, 462, 359, 639), fill=NAVY)
        area = self.area
        x = area.left + 9
        area.text(draw, (x, area.top+1), "THE MOTION LABS", 11, "#9eb7c3", face="consolab.ttf")
        for i, title in enumerate(beat["title"]):
            area.text(draw, (x, area.top+22+i*25), title, 24, PAPER if i == 0 else AMBER,
                      face="consolab.ttf", limit=area.width-18)
        if opening > .95 and index in (1,2):
            target = project(*(pawl[1] if flipped < .5 else pawl[12]), h)
            lead = (43, 345)
            draw.line(((lead[0]+38, lead[1]+9), (100, lead[1]+9), target), fill="#dda456", width=1)
            disc(*(pawl[1] if flipped < .5 else pawl[12]), 2, AMBER, h)
            if stroke.driving and 0 <= time - stroke.start < .16:
                px, py = target
                draw.line((px-7, py-5, px+6, py+3), fill="#ffe8b8", width=1)
                draw.line((px-3, py+6, px+3, py-7), fill=AMBER, width=1)
            draw.rectangle((lead[0]-5,lead[1]-4,lead[0]+37,lead[1]+14), fill=NAVY)
            area.text(draw, lead, "PAWL", 12, AMBER, face="consolab.ttf")
        if moving and (index != 0 or time > .90):
            status = "SOCKET TURNS" if stroke.driving else "SOCKET HOLDS"
            color = MINT if stroke.driving else "#b3c0c8"
            draw.rounded_rectangle((area.center-56, 437, area.center+56, 457), radius=3, fill=NAVY)
            area.text(draw, (area.center, 443), status, 12, color, "mt", "consolab.ttf")
        elif index == 3 and self.motion.flip <= time < self.motion.flip+.64:
            arrow(draw, (287,402), project(0,67,h), MINT, 2, 6)
        elif time >= 24.97:
            area.text(draw, (area.center, 443), "DRIVE DIRECTION REVERSED", 12, MINT, "mt", "consolab.ttf")

        words, active = self.narration.caption(round(time * self.narration.fps))
        if words:
            area.highlighted(draw, (area.center, 478), words, active, 21, area.width-13, accent=AMBER)
        y = area.bottom - 7
        right = area.right - 8
        draw.line((x,y,right,y), fill="#2c414f")
        draw.line((x,y, x+round((right-x)*time/self.story["duration"]), y), fill="#b18152")
        return image
