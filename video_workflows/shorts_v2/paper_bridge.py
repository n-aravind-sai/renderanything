"""Show how a paper bridge bends when the folds change direction."""

from dataclasses import dataclass
import math

from lab_test import LabTest, MONO, screw, travel
from pixel_experiments import arrow, box
from ratchet import AMBER, MINT, PAPER


HALF_SHEET = 47
FOLD_HEIGHT = 12
FOLD_PANELS = 10
UNFOLDED_HALF = math.hypot(HALF_SHEET, FOLD_HEIGHT * FOLD_PANELS / 2)
HALF_GAP = 32
BLOCK_DEPTH = 58
BLOCK_HEIGHT = 49
MARKED_PANEL = 9
CREAM = "#f7edcf"
EDGE = "#fff9e5"
GRAIN = "#84654e"
MARK = "#f2a04c"
GHOST = "#467285"
DARK = "#111e2d"


@dataclass(frozen=True)
class View:
    center: tuple
    scale: float
    skew: float = .25
    tilt: float = .51

    def point(self, x, y, z):
        return (round(self.center[0] + self.scale * (x + y * self.skew)),
                round(self.center[1] + self.scale * (y * self.tilt - z)))


@dataclass(frozen=True)
class Sheet:
    """A piece of paper parameterized in material coordinates, from -1 to 1."""

    fold: float = 1
    rotation: float = 0
    lift: float = 0
    sag: float = 0
    pinch: float = 0

    def point(self, u, v):
        rise = FOLD_HEIGHT * self.fold
        # Preserve the length of each panel as it folds into a zigzag.
        half_width = math.sqrt(UNFOLDED_HALF ** 2 - (rise * FOLD_PANELS / 2) ** 2)
        phase = ((v + 1) * FOLD_PANELS / 2) % 2
        height = rise * (1 - abs(phase - 1))
        x, y = u * HALF_SHEET, v * half_width
        c, s = math.cos(self.rotation), math.sin(self.rotation)
        x, y = (x * c - y * s) * (1 - self.pinch), x * s + y * c
        bend = max(0, 1 - abs(x) / HALF_GAP)
        bend += .26 * math.sin(math.pi * bend)
        return x, y, self.lift + height - self.sag * bend


def ruled_bay(draw, bounds):
    x1, y1, x2, y2 = bounds
    box(draw, (x1 + 2, y1 + 4, x2 + 2, y2 + 5), DARK, bevel=10)
    box(draw, bounds, "#304a5d", "#628092", bevel=10)
    box(draw, (x1 + 4, y1 + 4, x2 - 4, y2 - 4), "#112335", "#182f40", bevel=7)
    draw.line((x1 + 12, y1 + 1, x2 - 12, y1 + 1), fill="#8aa1aa")
    draw.line((x1 + 9, y2 - 5, x2 - 9, y2 - 5), fill="#284859")
    for y in range(y1 + 18, y2 - 8, 11):
        for x in range(x1 + 13, x2 - 11, 11):
            draw.point((x, y), fill="#264052")
    for x in (x1 + 8, x2 - 8):
        for y in (y1 + 8, y2 - 8):
            screw(draw, (x, y), 2)


def blocks(draw, view):
    p = view.point
    floor = -BLOCK_HEIGHT
    base = [p(x, y, floor - 1) for x, y in
            ((-55, -62), (55, -62), (55, 62), (-55, 62))]
    draw.polygon(base, fill="#0d1826", outline="#476476")
    draw.line((base[2], base[3]), fill="#537887", width=2)
    for y in range(-60, 61, 12):
        draw.line((p(-53, y, floor), p(53, y, floor)), fill="#1d3446")
    draw.line((p(0, -60, floor), p(0, 60, floor)), fill="#365e6e")

    for left, right in ((-53, -HALF_GAP), (HALF_GAP, 53)):
        back_left, back_right = p(left, -BLOCK_DEPTH, 0), p(right, -BLOCK_DEPTH, 0)
        front_left, front_right = p(left, BLOCK_DEPTH, 0), p(right, BLOCK_DEPTH, 0)
        foot_left, foot_right = p(left, BLOCK_DEPTH, floor), p(right, BLOCK_DEPTH, floor)
        # The same steel fixtures stay under the sheet in each view.
        draw.polygon((back_right, front_right, foot_right, p(right, -BLOCK_DEPTH, floor)),
                     fill="#2c4356", outline="#142739")
        draw.polygon((back_left, front_left, foot_left, p(left, -BLOCK_DEPTH, floor)),
                     fill="#3a546a", outline="#1a2c3d")
        draw.polygon((front_left, front_right, foot_right, foot_left),
                     fill="#2d465a", outline="#112636")
        draw.line((p(left + 2, BLOCK_DEPTH, -3), p(right - 2, BLOCK_DEPTH, -3)),
                  fill="#7c989f")
        draw.line((p(left + 3, BLOCK_DEPTH, floor + 5), p(right - 3, BLOCK_DEPTH, floor + 5)),
                  fill="#688a99", width=2)
        draw.polygon((back_left, back_right, front_right, front_left),
                     fill="#668699", outline="#a1b9bf")
        draw.line((p(left + 3, -55, 0), p(left + 3, 55, 0)), fill="#abc2c3")
        draw.line((p(right - 4, -55, 0), p(right - 4, 55, 0)), fill="#3f6176", width=2)
        screw(draw, p((left + right) / 2, BLOCK_DEPTH, floor + 15), 2)


def dashed(draw, path, color, dash=5, space=4):
    """Keep dash length constant through a projected polyline."""
    phase = 0.0
    period = dash + space
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        length = math.hypot(x2 - x1, y2 - y1)
        at = 0.0
        while at < length:
            visible = phase < dash
            step = min(length - at, (dash if visible else period) - phase)
            if visible:
                begin, end = at / length, (at + step) / length
                draw.line((x1 + (x2 - x1) * begin, y1 + (y2 - y1) * begin,
                           x1 + (x2 - x1) * end, y1 + (y2 - y1) * end), fill=color)
            at += step
            phase = (phase + step) % period


def mix(a, b, amount):
    return tuple(round(first + (second - first) * amount) for first, second in zip(a, b))


def paper(draw, view, sheet, *, ghost=False):
    u = [i / 8 for i in range(-8, 9)]
    v = [(2 * i / FOLD_PANELS - 1) for i in range(FOLD_PANELS + 1)]
    world = [[sheet.point(a, b) for a in u] for b in v]
    points = [[view.point(*point) for point in row] for row in world]
    if ghost:
        for row in (points[0], points[-1], [row[0] for row in points], [row[-1] for row in points]):
            dashed(draw, row, GHOST, 4, 3)
        return

    faces = []
    angle = sheet.rotation / (math.pi / 2)
    folds = min(1, sheet.fold * 3)
    shades = [
        mix((247, 237, 207), mix((231, 211, 174), (192, 150, 108), angle), folds),
        mix((247, 237, 207), mix((214, 188, 151), (247, 237, 207), angle), folds),
    ]
    for j, (back, front) in enumerate(zip(points, points[1:])):
        for i in range(len(u) - 1):
            corners = (back[i], back[i + 1], front[i + 1], front[i])
            depth = (world[j][i][1] + world[j + 1][i + 1][1]) / 2
            # The color changes with the facet normal as the paper turns.
            if j == MARKED_PANEL:
                tint = MARK
            elif not sheet.fold and sheet.sag > 10 and u[i] >= 0:
                tint = "#e6cfaa"
            else:
                tint = shades[j % 2]
            faces.append((depth, corners, tint))
    # Paper is thin. Only the perimeter needs the darker underside.
    for edge in (points[0], points[-1], [row[0] for row in points], [row[-1] for row in points]):
        draw.line([(x, y + 2) for x, y in edge], fill=GRAIN, width=2, joint="curve")
    for _, corners, tint in sorted(faces, key=lambda face: face[0]):
        draw.polygon(corners, fill=tint)
    for j, edge in enumerate(points):
        if j in (0, FOLD_PANELS, MARKED_PANEL) or sheet.fold > .15:
            draw.line(edge, fill=EDGE if j % 2 or j in (0, FOLD_PANELS) else "#9e7b55")
    for i in (0, -1):
        draw.line([row[i] for row in points], fill=EDGE)
    # This dark chip on the amber stripe is carried by the sheet during the turn.
    for a in (-.76, -.67):
        marker = [view.point(*sheet.point(a, b)) for b in (.84, .93)]
        draw.line(marker, fill="#754331", width=2)


def coin_stack(draw, view, height):
    x, bottom = view.point(0, 0, height)
    radius = round(17 * view.scale)
    lip = max(3, round(5.5 * view.scale))
    step = max(3, round(4 * view.scale))
    for coin in range(5):
        y = bottom - (coin + 1) * step
        draw.ellipse((x - radius - 1, y - lip + step, x + radius + 1, y + lip + step),
                     fill="#603c2d", outline="#372b28")
        draw.rectangle((x - radius, y, x + radius, y + step), fill="#a86033")
        draw.ellipse((x - radius, y - lip, x + radius, y + lip),
                     fill="#eab45e", outline="#583b30")
        draw.arc((x - radius + 1, y - lip, x + radius - 1, y + lip + 1),
                 6, 173, fill="#ffdc89")
        for flute in range(-3, 4):
            dx = round(flute * radius / 4)
            dy = round(lip * math.sqrt(1 - (dx / radius) ** 2))
            draw.point((x + dx, y + dy + 1), fill="#ffcc79" if flute % 2 else "#d17a3c")
    draw.ellipse((x - radius + 4, y - lip + 2, x + radius - 4, y + lip - 2),
                 fill="#c38747", outline="#ffe3a1")
    draw.line((x - 3, y + 1, x, y - 1, x + 3, y + 1), fill="#f2c76e")
    return x, y - lip


def contact_marks(draw, view, z, elapsed):
    age = elapsed / .20
    if not 0 <= age < 1:
        return
    x, y = view.point(0, 0, z)
    distance = view.scale * (20 + 11 * age)
    for side in (-1, 1):
        start = round(x + distance * side)
        draw.line((start, y - 2, start + side * 5, y - 7), fill=MINT if age < .5 else GHOST, width=2)
        draw.point((start + side * 2, y + 3), fill=EDGE)


class PaperBridgeShort(LabTest):
    def __init__(self, story, narration):
        super().__init__(story, narration)
        self.alternate = story.get("opening") == "b"
        self.contact = self.on_frame(1.60)
        self.buckle = self.on_frame(1.87)
        self.buckle_end = self.on_frame(2.43)
        self.profile = self.on_frame(self.starts[1] + 1.04)
        self.span = self.on_frame(self.starts[2] + 1.51)
        self.lift = self.on_frame(self.starts[3] + .25)
        self.rotate_start = self.on_frame(self.starts[3] + .80)
        self.rotate_end = self.on_frame(self.starts[3] + 2.23)
        self.seat = self.on_frame(self.starts[3] + 3.23)
        self.replay = self.on_frame(self.starts[4] + 1.93)
        self.cross_bend = self.on_frame(self.replay + .18)
        self.cross_end = self.on_frame(self.starts[4] + 2.97)
        self.cover = self.on_frame(self.starts[5] + 1.33)

    def on_frame(self, time):
        return round(time * self.narration.fps) / self.narration.fps

    def camera(self, time):
        push = travel(time, self.starts[1], self.starts[1] + .68)
        pull = travel(time, self.starts[2] - .68, self.starts[2])
        return (self.area.center, 282), push * (1 - pull), 1.08

    def draw_rig(self, draw, time, shot):
        if shot == 0:
            self.opening(draw, time)
        elif shot == 1:
            self.cutaway(draw, time)
        elif shot == 2:
            self.spanning_ridges(draw, time)
        elif shot == 3:
            self.turn(draw, time)
        else:
            self.replay_test(draw, time)
        self.area.text(draw, (self.area.center, 164), "SCHEMATIC", 10, "#8aa8b8", "mt", MONO)

    def two_bays(self, draw, *, scale=.88, skew=.47, tilt=.62):
        left, right = self.area.left + 1, self.area.right - 1
        middle = self.area.center
        for x1, x2 in ((left, middle - 3), (middle + 3, right)):
            ruled_bay(draw, (x1, 184, x2, 430))
        return (View(((left + middle - 3) / 2, 301), scale, skew, tilt),
                View(((middle + 3 + right) / 2, 301), scale, skew, tilt))

    def one_bay(self, draw, *, center_y=294, scale=1.40, skew=.28, tilt=.51):
        ruled_bay(draw, (self.area.left + 5, 183, self.area.right - 5, 430))
        return View((self.area.center, center_y), scale, skew, tilt)

    def loaded_bridge(self, draw, view, sheet, time, descent, contact, *, ghost=None):
        blocks(draw, view)
        if ghost is not None:
            paper(draw, view, ghost, ghost=True)
        paper(draw, view, sheet)
        _, _, surface = sheet.point(0, 0)
        # Matching stack motion is measured from the paper's center.
        height = surface + 56 * (1 - travel(time, descent, contact))
        x, y = coin_stack(draw, view, height)
        if time < contact - .10:
            if y - 19 > 187:
                arrow(draw, (x, y - 18), (x, y - 5), MINT, 2, 5)
            else:
                side = round(31 * view.scale)
                arrow(draw, (x - side, y + 4), (x - side, y + 19), MINT, 2, 5)
        contact_marks(draw, view, surface, time - contact)

    def opening(self, draw, time):
        bend = .12 + .88 * travel(time, self.buckle, self.buckle_end) if time >= self.buckle else 0
        flat = Sheet(fold=0, sag=35 * bend, pinch=.22 * bend)
        folded = Sheet(sag=2 * travel(time, self.contact, self.contact + .23))
        if self.alternate:
            view = self.one_bay(draw, center_y=302, scale=1.35, skew=.43, tilt=.56)
            formed = travel(time, 0, .83)
            folded = Sheet(fold=.12 + .88 * formed, sag=folded.sag)
            self.loaded_bridge(draw, view, folded, time, .20, self.contact, ghost=flat)
        else:
            for view, sheet in zip(self.two_bays(draw), (flat, folded)):
                self.loaded_bridge(draw, view, sheet, time, -.14, self.contact)

    def cutaway(self, draw, time):
        view = self.one_bay(draw)
        x, y = view.center[0], 331
        # An edge-on section uses the same fold profile, enlarged to show depth.
        span = 96
        step = 2 * span / FOLD_PANELS
        z = 30
        profile = [(round(x - span + i * step), y - (z if i % 2 else 0))
                   for i in range(FOLD_PANELS + 1)]
        depth = (25, -26)
        draw.line((x - span, 237, x + span, 237), fill="#658291")
        for distance in (0, 4):
            edge = [(round(x + a * span), round(238 + 23 * (1 - abs(a)) + distance))
                    for a in (-1, -.75, -.5, -.25, 0, .25, .5, .75, 1)]
            draw.line(edge, fill=GRAIN if distance else CREAM, width=3, joint="curve")
        for i, (a, b) in enumerate(zip(profile, profile[1:])):
            ridge = [a, b, (b[0] + depth[0], b[1] + depth[1]),
                     (a[0] + depth[0], a[1] + depth[1])]
            tint = MARK if i == MARKED_PANEL else "#d0b48c" if i % 2 else CREAM
            draw.polygon(ridge, fill=tint, outline="#af9276")
            if i % 2:
                draw.line((ridge[0], ridge[3]), fill=EDGE)
            if i == MARKED_PANEL:
                for offset in (8, 12):
                    draw.line((a[0] + offset, a[1] - offset * .5,
                               a[0] + offset + 3, a[1] - offset * .5 + 6), fill="#754331", width=2)
        draw.line([(a, b + 3) for a, b in profile], fill=GRAIN, width=3, joint="curve")
        draw.line(profile, fill=EDGE, width=2, joint="curve")
        if time >= self.profile:
            ax = x + span + 18
            dashed(draw, [(x + span - step, y - z), (ax - 4, y - z)], GHOST)
            dashed(draw, [(x + span, y), (ax - 4, y)], GHOST)
            draw.line((ax, y - z, ax, y), fill=MINT, width=2)
            for yy in (y - z, y):
                draw.line((ax - 4, yy, ax + 4, yy), fill=MINT, width=2)

    def spanning_ridges(self, draw, time):
        view = self.one_bay(draw, scale=1.52)
        sheet = Sheet(sag=2)
        self.loaded_bridge(draw, view, sheet, time, self.contact - .1, self.contact)
        phase = travel(time, self.starts[2] + .28, self.span)
        for side in (-1, 1):
            if phase > .10:
                for v, base in ((0, .42), (.40, .18), (.80, .18)):
                    tip = base + (.81 - base) * phase
                    start = view.point(*sheet.point(base * side, v))
                    end = view.point(*sheet.point(tip * side, v))
                    arrow(draw, start, end, MINT, 2, 6)
            if time >= self.span:
                point = view.point(HALF_GAP * side, 52, 5)
                draw.line((point, (point[0], point[1] + 7)), fill=MINT, width=2)

    def turn(self, draw, time):
        view = self.one_bay(draw, center_y=288, scale=1.31, skew=.17, tilt=.66)
        lift = 32 * travel(time, self.lift, self.rotate_start)
        lift *= 1 - travel(time, self.rotate_end, self.seat)
        angle = math.pi / 2 * travel(time, self.rotate_start, self.rotate_end)
        blocks(draw, view)
        footprint = [view.point(17 * math.cos(i * math.pi / 12), 17 * math.sin(i * math.pi / 12), 13)
                     for i in range(25)]
        if self.lift <= time < self.seat:
            paper(draw, view, Sheet(), ghost=True)
            dashed(draw, footprint, MINT, 4, 3)
            path = [view.point(61 * math.cos(i * math.pi / 32), 61 * math.sin(i * math.pi / 32), 0)
                    for i in range(17)]
            draw.line(path[:-1], fill=GHOST, width=2)
            arrow(draw, path[-4], path[-1], MINT, 2, 6)
        sheet = Sheet(rotation=angle, lift=lift)
        paper(draw, view, sheet)
        if time < self.lift or time >= self.seat:
            dashed(draw, footprint, GHOST, 4, 3)
        contact_marks(draw, view, 6, time - self.seat)

    def replay_test(self, draw, time):
        aligned = Sheet(sag=2 * travel(time, self.replay, self.replay + .23))
        bend = .08 + .92 * travel(time, self.cross_bend, self.cross_end) if time >= self.cross_bend else 0
        crossed = Sheet(rotation=math.pi / 2, sag=34 * bend, pinch=.12 * bend)
        # A higher view with less skew gives both bridges room at the same scale.
        for view, sheet in zip(self.two_bays(draw, scale=1.2, skew=.08, tilt=.84), (aligned, crossed)):
            self.loaded_bridge(draw, view, sheet, time, self.starts[4] - .11, self.replay)
            if time >= self.cross_end:
                self.draw_deflection(draw, view, sheet)

    @staticmethod
    def draw_deflection(draw, view, sheet):
        # Both references are unnumbered and at the same height in the fixtures.
        p = view.point
        y = HALF_SHEET + 7
        start, end = p(-HALF_GAP, y, FOLD_HEIGHT), p(HALF_GAP, y, FOLD_HEIGHT)
        dashed(draw, [start, end], "#83adae", 5, 3)
        if sheet.sag > 5:
            origin = p(0, y, FOLD_HEIGHT - 2)
            bottom = p(0, y, FOLD_HEIGHT - sheet.sag)
            arrow(draw, origin, bottom, "#23494e", 4, 8)
            arrow(draw, origin, bottom, MINT, 2, 6)

    def readout(self, time, shot):
        if shot == 0:
            if self.alternate:
                return ("FLAT OUTLINE", "#a4bac8"), ("FOLDED", AMBER)
            if time >= self.buckle_end:
                return ("BUCKLES", PAPER), ("HOLDS", MINT)
            return ("FLAT", PAPER), ("FOLDED", AMBER)
        if shot == 1:
            return ("THIN SHEET", PAPER), ("DEEP FOLDS", AMBER)
        if shot == 2:
            return ("SAME LOAD", PAPER), ("RIDGES SPAN", MINT)
        if shot == 3:
            return ("SAME SHEET", PAPER), ("QUARTER TURN", MINT)
        if shot == 4:
            return ("RIDGES SPAN", MINT), ("RIDGES CROSS", AMBER)
        return ("LESS BEND", MINT), ("MORE BEND", AMBER)

    def cues(self):
        yield self.contact, "coins", 0, 1.0, 0 if self.alternate else -.40
        if not self.alternate:
            yield self.contact, "coins", 0, 1.04, .40
            yield self.buckle, "paper-flex", 0, .95, -.40
        yield self.profile, "metal", 560, .09, .20
        yield self.span, "metal", 620, .13, 0
        yield self.lift, "slider", 0, .57, -.15
        yield self.seat, "paper-flex", 0, .69, .14
        yield self.replay, "coins", 0, 1.0, -.40
        yield self.replay, "coins", 0, 1.04, .40
        yield self.cross_bend, "paper-flex", 0, .77, .40
