"""The same double cone and incline, with diverging and parallel guides."""

from bisect import bisect_right
from dataclasses import dataclass, replace
import math

from lab_test import LabTest, disc, screw, travel
from pixel_experiments import arrow, box, clamp, label
from ratchet import AMBER, GLINT, MINT, PAPER, STEEL


RAIL_MIN, RAIL_MAX = -119, 119
RELEASE_X, UPHILL_STOP, DOWNHILL_STOP = -23, 106, -109
RAIL_HEIGHT, INCLINE = 67, .15
HALF_GAP, FLARE = 40, .385
HALF_CONE, RADIUS, TIP_RADIUS = 100, 92, 3
TAPER = (RADIUS - TIP_RADIUS) / HALF_CONE
DARK = "#101f2d"
SHADOW = "#182936"
RULE = "#3d5869"
MUTED = "#93adba"
AMBER_DIM = "#aa7347"
MINT_DIM = "#438d84"
FACETS = 24


def rail_z(x):
    return RAIL_HEIGHT + INCLINE * x


def rail_gap(x, flare):
    return HALF_GAP + flare * (x - RELEASE_X)


@dataclass(frozen=True)
class Support:
    x: float
    z: float
    touch_x: float
    touch_gap: float
    touch_z: float
    radius: float


def support(x, flare):
    # A rail is tangent to the tapered surface slightly ahead of or behind
    # the axle. Solve in the rolling plane before projecting either view.
    taper_along_rail = TAPER * flare
    slope = INCLINE
    sine = (slope * math.sqrt(1 + slope ** 2 - taper_along_rail ** 2)
            - taper_along_rail) / (1 + slope ** 2)
    radius = (RADIUS - TAPER * rail_gap(x, flare)) / (1 + taper_along_rail * sine)
    touch_x = x + radius * sine
    z = rail_z(touch_x)
    return Support(x, z + radius * math.sqrt(1 - sine ** 2),
                   touch_x, rail_gap(touch_x, flare), z, radius)


def roll_angle(pose, flare):
    start = support(RELEASE_X, flare)
    sine = (start.touch_x - start.x) / start.radius
    cosine = math.sqrt(1 - sine ** 2)
    if not flare:
        return (RELEASE_X - pose.x) / (start.radius * cosine)
    taper_along_rail = TAPER * flare
    return (math.log(pose.radius / start.radius) * (1 + taper_along_rail * sine)
            / (taper_along_rail * cosine))


@dataclass(frozen=True)
class Projection:
    left: float
    baseline: float
    xx: float
    xd: float
    yx: float
    yd: float
    yz: float

    def __call__(self, x, depth, z):
        return (round(self.left + self.xx * x + self.xd * depth),
                round(self.baseline + self.yx * x + self.yd * depth - self.yz * z))

    def depth(self, x, depth, z):
        return (-self.xd * self.yz * x + self.xx * self.yz * depth
                + (self.xx * self.yd - self.xd * self.yx) * z)


WIDE = Projection(175, 380, .74, .99, -.040, .20, 1)
SIDE = Projection(175, 382, .87, 0, 0, 0, .87)
SPLIT_SIDE = Projection(175, 315, .87, 0, 0, 0, .66)
SECTION = Projection(175, 328, 0, 1.34, 0, 0, 1)
SECTION_WORLD = Projection(175, 410, 0, 1.34, 0, 0, 1)
PLAN = Projection(175, 302, 1.08, 0, 0, 1.13, 0)
PLAN_FIT = Projection(175, 302, .82, 0, 0, 1.13, 0)
SPLIT_PLAN = Projection(175, 393, 1.07, 0, 0, .39, 0)


def orbit_view(start, end, amount):
    """Move one orthographic camera through the same world coordinates."""
    return Projection(*(a + (b - a) * amount for a, b in zip(
        (start.left, start.baseline, start.xx, start.xd, start.yx, start.yd, start.yz),
        (end.left, end.baseline, end.xx, end.xd, end.yx, end.yd, end.yz))))


def polygon(draw, view, vertices, color, outline=None):
    draw.polygon([view(*point) for point in vertices], fill=color, outline=outline)


def stroke(draw, view, vertices, color, width=1):
    draw.line([view(*point) for point in vertices], fill=color, width=width)


def dashed(draw, start, end, color, on=6, off=5):
    x, y = start
    dx, dy = end[0] - x, end[1] - y
    span = math.hypot(dx, dy)
    for i in range(0, math.ceil(span), on + off):
        stop = min(i + on, span)
        draw.line((round(x + dx * i / span), round(y + dy * i / span),
                   round(x + dx * stop / span), round(y + dy * stop / span)), fill=color)


def witness(draw, center, size=7):
    x, y = center
    disc(draw, center, size + 4, "#352d2c", AMBER_DIM)
    disc(draw, center, size + 1, "#36282c", AMBER)
    disc(draw, center, size - 3, AMBER)
    draw.point((x - 1, y - 1), fill=PAPER)


def contact(draw, point, active=False):
    disc(draw, point, 6 if active else 4, "#17453f", MINT_DIM)
    disc(draw, point, 3 if active else 2, MINT)
    if active:
        x, y = point
        draw.line((x, y - 10, x, y - 7), fill=MINT)
        draw.line((x - 10, y, x - 7, y), fill=MINT)
        draw.line((x + 7, y, x + 10, y), fill=MINT)


def cone(draw, view, x, z, angle, *, dim=False):
    # Circumferential bands and a single painted sector expose the rotation.
    rings = (-HALF_CONE, -91, -74, -5, -2, 2, 5, 74, 91, HALF_CONE)
    materials = ((81, 109, 125), (64, 90, 110), (87, 114, 130),
                 (175, 109, 57), (195, 129, 68), (175, 109, 57),
                 (75, 105, 124), (62, 87, 108), (78, 105, 122))
    angles = [angle + math.tau * index / FACETS for index in range(FACETS + 1)]

    def ring(depth):
        radius = RADIUS - TAPER * abs(depth)
        return [(x + radius * math.sin(theta), depth, z - radius * math.cos(theta))
                for theta in angles]

    contours = [ring(depth) for depth in rings]
    faces = []
    for band, material in enumerate(materials):
        for facet in range(FACETS):
            theta = (angles[facet] + angles[facet + 1]) / 2
            light = .98 - .30 * math.sin(theta) - .46 * math.cos(theta)
            paint = (73, 151, 135) if band in (2, 6) and facet in (13, 14) else material
            near_light = 1.09 if band >= 4 else .86
            exposure = light * near_light * (.73 if dim else 1)
            tint = tuple(min(255, round(value * exposure)) for value in paint)
            a, b = contours[band], contours[band + 1]
            corners = (a[facet], a[facet + 1], b[facet + 1], b[facet])
            depth = sum(view.depth(*point) for point in corners)
            faces.append((depth, corners, tint))
    for part in (contours[0], contours[-1]):
        faces.append((sum(view.depth(*point) for point in part) * 4 / len(part), part, GLINT))
    for _, vertices, tint in sorted(faces, key=lambda face: face[0]):
        polygon(draw, view, vertices, tint)


def rail(draw, view, side, flare, *, plan=False, locked=False):
    a, b = RAIL_MIN, RAIL_MAX
    da, db = side * rail_gap(a, flare), side * rail_gap(b, flare)
    za, zb = rail_z(a), rail_z(b)
    da_outer, db_outer = da + side * 7, db + side * 7
    polygon(draw, view, [(a, da_outer, za - 10), (b, db_outer, zb - 10),
                         (b, db_outer, zb), (a, da_outer, za)], "#314759", "#213343")
    polygon(draw, view, [(a, da, za), (b, db, zb), (b, db_outer, zb), (a, da_outer, za)],
            STEEL if side == 1 else "#637f91", "#263e50")
    stroke(draw, view, [(a, da, za), (b, db, zb)], GLINT if side == 1 else STEEL, 2)
    stroke(draw, view, [(a, da_outer, za), (b, db_outer, zb)], RULE)
    if plan:
        for x in (RAIL_MIN + 9, RELEASE_X, RAIL_MAX - 8):
            y = side * (rail_gap(x, flare) + 4)
            screw(draw, view(x, y, rail_z(x)), 2)
        p = view(RAIL_MAX - 4, db + 4 * side, zb)
        disc(draw, p, 3, MINT if locked else AMBER, DARK)
    else:
        for x in range(RAIL_MIN + 8, RAIL_MAX, 15):
            d, z = side * (rail_gap(x, flare) + 7), rail_z(x)
            stroke(draw, view, [(x, d, z - 3), (x + 2, d, z - 6)], "#476275")


def deck(draw, view, flare):
    floor = [(-126, -94, 0), (122, -94, 0), (122, 94, 0), (-126, 94, 0)]
    near = [(-126, 94, 0), (122, 94, 0), (122, 94, -13), (-126, 94, -13)]
    polygon(draw, view, near, "#202f3b", "#374f5e")
    polygon(draw, view, floor, "#21303a", "#476071")
    stroke(draw, view, floor[-2:], "#657b87")
    for depth in range(-84, 88, 12):
        stroke(draw, view, [(-121, depth, 0), (119, depth, 0)], "#283c49")
    for x in range(-118, 120, 15):
        stroke(draw, view, [(x, -88, 0), (x, 88, 0)], "#2b3e4b")
    for side in (-1, 1):
        for x in (-108, 98):
            depth, top = side * (rail_gap(x, flare) + 4), rail_z(x) - 8
            polygon(draw, view, [(x - 13, depth - 9, 1), (x + 13, depth - 9, 1),
                                 (x + 13, depth + 9, 1), (x - 13, depth + 9, 1)],
                    "#344b58", RULE)
            polygon(draw, view, [(x - 9, depth, 3), (x + 8, depth, 3),
                                 (x + 5, depth, top), (x - 5, depth, top)],
                    "#3a5263", "#5b7380")
            stroke(draw, view, [(x - 5, depth, 6), (x - 2, depth, top)], STEEL)
            stroke(draw, view, [(x + 3, depth, 4), (x + 2, depth, top)], "#253d4d", 3)
            screw(draw, view(x, depth, 8), 2)


def end_stop(draw, view, flare, side, high):
    stop_x = UPHILL_STOP if high else DOWNHILL_STOP
    x = support(stop_x, flare).touch_x
    width = 5 if high else -5
    z = rail_z(x)
    d = side * rail_gap(x, flare)
    d1, d2 = d - side, d + side * 6
    polygon(draw, view, [(x, d1, z), (x + width, d1, z), (x + width, d1, z + 8),
                         (x, d1, z + 8)], "#745238", SHADOW)
    polygon(draw, view, [(x, d1, z + 8), (x + width, d1, z + 8),
                         (x + width, d2, z + 8), (x, d2, z + 8)], AMBER_DIM, "#b98957")


def release_latch(draw, view, flare, time, release):
    start = support(RELEASE_X, flare)
    x, y = view(start.touch_x, start.touch_gap, start.touch_z)
    opened = travel(time, release, release + .18)
    side = 1 if flare else -1
    foot = (x - 10 * side, y + 4)
    elbow = (round(x - 10 * side + 7 * side * opened), round(y - 12 + 15 * opened))
    tip = (elbow[0] + 7 * side, elbow[1])
    draw.line((foot, elbow, tip), fill=DARK, width=5)
    draw.line((foot, elbow, tip), fill=AMBER_DIM if opened else AMBER, width=3)
    screw(draw, foot, 2)
    if release <= time < release + .14:
        draw.line((tip[0] + 3, tip[1] - 5, tip[0] + 6, tip[1] - 8), fill=MINT)
        draw.point((tip[0] - 2, tip[1] - 6), fill=MINT)


def frame_corners(draw, top, bottom):
    for x, sign in ((27, 1), (331, -1)):
        for y, dy in ((top, 9), (bottom, -9)):
            draw.line(((x, y + dy), (x, y), (x + 11 * sign, y)), fill=RULE)


def sample_x(start, end, segments=18):
    return (start + (end - start) * index / segments for index in range(segments + 1))


def center_trace(view, start, end, flare):
    return [view(pose.x, 0, pose.z) for pose in (support(x, flare) for x in sample_x(start, end))]


class ConeShort(LabTest):
    def __init__(self, story, narration):
        super().__init__(story, narration)
        self.opening_b = story.get("opening") == "b"
        _, proof, section, setup, replay, result = self.starts
        self.release = self.on_frame(.20)
        self.first_stop = self.on_frame(proof + min(1.30, (section - proof) * .44))
        self.side_orbit_start = self.on_frame(section - .20)
        self.side_orbit_end = self.on_frame(section + .80)
        self.section_start = self.on_frame(self.side_orbit_end + .13)
        self.section_end = self.on_frame(setup - .95)
        self.top_orbit_start = self.on_frame(setup - .25)
        self.top_orbit_end = self.on_frame(setup + .75)
        self.reset_start = self.on_frame(self.top_orbit_end + .05)
        self.reset_end = self.on_frame(setup + 1.45)
        self.shift = self.on_frame(self.reset_end + .05)
        self.lock = self.on_frame(setup + 2.55)
        self.seated = self.on_frame(self.lock + .50)
        self.return_start = self.on_frame(replay - .58)
        self.replay = self.on_frame(replay + .26)
        self.second_stop = self.on_frame(result - min(.43, (result - replay) * .21))

    def on_frame(self, time):
        fps = self.narration.fps
        return round(time * fps) / fps

    def camera(self, time):
        shot = bisect_right(self.starts, time) - 1
        if shot == 1:
            amount = travel(time, self.starts[1], self.starts[1] + .48)
            amount *= 1 - travel(time, self.side_orbit_start - .30, self.side_orbit_start)
            return (180, 278), amount, 1.07
        return (175, 278), 0, 1

    def run(self, time, reverse=False):
        start, stop = (self.replay, self.second_stop) if reverse else (self.release, self.first_stop)
        progress = clamp((time - start) / (stop - start))
        if reverse:
            return RELEASE_X + (DOWNHILL_STOP - RELEASE_X) * progress ** 1.24
        # Come off the latch from rest and cover more of the ramp before
        # the side cut, leaving the remaining travel for the proof shot.
        ramp = .065
        released = progress ** 2 / (2 * ramp) if progress < ramp else progress - ramp / 2
        fraction = 1 - (1 - released / (1 - ramp / 2)) ** 1.43
        return RELEASE_X + (UPHILL_STOP - RELEASE_X) * fraction

    def draw_rig(self, draw, time, shot):
        if shot == 0:
            pose = support(self.run(time), FLARE)
            if self.opening_b:
                self.split_opening(draw, pose, time)
            else:
                self.side_proof(draw, SIDE, pose, FLARE, time, opening=True)
        elif shot == 1 and time < self.side_orbit_start:
            pose = support(self.run(time), FLARE)
            self.side_proof(draw, SIDE, pose, FLARE, time, stopped=self.first_stop <= time < self.first_stop + .23)
        elif time < self.side_orbit_end:
            amount = travel(time, self.side_orbit_start, self.side_orbit_end)
            view = orbit_view(SIDE, SECTION_WORLD, amount)
            self.side_proof(draw, view, support(UPHILL_STOP, FLARE), FLARE, time,
                            phase="to_section", orbit=amount)
        elif time < self.top_orbit_start:
            view = SECTION_WORLD
            pose = support(UPHILL_STOP, FLARE)
            self.side_proof(draw, view, pose, FLARE, time, phase="section")
            self.section_diagnostic(draw, view, pose, time)
        elif time < self.top_orbit_end:
            amount = travel(time, self.top_orbit_start, self.top_orbit_end)
            view = orbit_view(SECTION_WORLD, PLAN_FIT, amount)
            pose = support(UPHILL_STOP, FLARE)
            self.side_proof(draw, view, pose, FLARE, time, phase="to_top", orbit=amount)
            fade = 1 - travel(time, self.top_orbit_start, self.top_orbit_start + .38)
            self.section_diagnostic(draw, view, pose, time, fade=fade)
        elif time < self.return_start:
            pose, flare, lift = self.setup_pose(time)
            self.side_proof(draw, PLAN_FIT, pose, flare, time, phase="top", lifted=lift > 1,
                            stopped=self.seated <= time < self.seated + .23)
        elif time < self.replay:
            amount = travel(time, self.return_start, self.replay)
            view = orbit_view(PLAN_FIT, SIDE, amount)
            self.side_proof(draw, view, support(RELEASE_X, 0), 0, time,
                            phase="to_side", orbit=amount)
        elif shot == 4:
            pose = support(self.run(time, reverse=True), 0)
            self.side_proof(draw, SIDE, pose, 0, time, stopped=self.second_stop <= time < self.second_stop + .23)
        else:
            self.comparison(draw)

    def setup_pose(self, time):
        flare = FLARE * (1 - travel(time, self.shift, self.lock))
        moved = travel(time, self.reset_start + .16, self.reset_end)
        x = UPHILL_STOP + (RELEASE_X - UPHILL_STOP) * moved
        lift = 24 * travel(time, self.reset_start, self.reset_start + .16)
        lift *= 1 - travel(time, self.lock, self.seated)
        pose = support(x, flare)
        return replace(pose, z=pose.z + lift), flare, lift

    def section_diagnostic(self, draw, view, pose, time, *, fade=1):
        if fade <= 0:
            return
        progress = travel(time, self.section_start, self.section_end) * fade
        if progress <= 0:
            return
        old = support(UPHILL_STOP, 0)
        old_center = view(old.x, 0, old.z)
        current_center = view(pose.x, 0, pose.z)
        target = tuple(a + (b - a) * progress for a, b in zip(old_center, current_center))
        disc(draw, old_center, 5, DARK, AMBER)
        arrow(draw, old_center, target, AMBER, 3, 8)
        for side in (-1, 1):
            earlier = view(UPHILL_STOP, side * old.touch_gap, old.touch_z)
            now = view(pose.touch_x, side * pose.touch_gap, pose.touch_z)
            target = tuple(a + (b - a) * progress for a, b in zip(earlier, now))
            disc(draw, earlier, 4, DARK, MINT_DIM)
            arrow(draw, earlier, target, MINT, 3, 7)

    def wide_opening(self, draw, pose, time):
        frame_corners(draw, 164, 426)
        deck(draw, WIDE, FLARE)
        for side in (-1, 1):
            p, q = WIDE(-119, side * rail_gap(-119, FLARE), 2), WIDE(116, side * rail_gap(116, FLARE), 2)
            dashed(draw, p, q, "#425b68", 4, 8)
        rail(draw, WIDE, -1, FLARE)
        end_stop(draw, WIDE, FLARE, -1, True)
        cone(draw, WIDE, pose.x, pose.z, roll_angle(pose, FLARE))
        rail(draw, WIDE, 1, FLARE)
        end_stop(draw, WIDE, FLARE, 1, True)
        release_latch(draw, WIDE, FLARE, time, self.release)
        origin = WIDE(RELEASE_X, 67, 4)
        current = WIDE(pose.x, 67, 4)
        draw.line((origin[0], origin[1] - 4, origin[0], origin[1] + 4), fill=MINT_DIM, width=2)
        if current[0] - origin[0] > 6:
            arrow(draw, origin, current, MINT, 2, 8)
        witness(draw, WIDE(pose.x, 0, pose.z), 8)

    def split_opening(self, draw, pose, time):
        box(draw, (23, 156, 333, 325), "#192936", RULE, bevel=5)
        self.side_proof(draw, SPLIT_SIDE, pose, FLARE, time, compact=True)
        box(draw, (23, 337, 333, 437), "#152735", RULE, bevel=5)
        label(draw, (34, 347), "TOP VIEW", 10, MUTED, "lt")
        draw.line((49, 393, 304, 393), fill=RULE)
        for side in (-1, 1):
            rail(draw, SPLIT_PLAN, side, FLARE, plan=True)
        cone(draw, SPLIT_PLAN, pose.x, pose.z, roll_angle(pose, FLARE), dim=True)
        for side in (-1, 1):
            contact(draw, SPLIT_PLAN(pose.touch_x, side * pose.touch_gap, pose.touch_z),
                    self.release <= time < self.release + .19)
        witness(draw, SPLIT_PLAN(pose.x, 0, 0), 5)

    def side_proof(self, draw, view, pose, flare, time, *, compact=False, stopped=False,
                   opening=False, phase="side", orbit=0, lifted=False):
        datum = view(RELEASE_X, 0, support(RELEASE_X, flare).z)[1]
        base = view(0, 0, 0)[1]
        if not compact:
            frame_corners(draw, 163, 435)
            for y in range(174, 395, 19):
                draw.line((28, y, 330, y), fill="#243949")
            for x in range(32, 331, 24):
                draw.line((x, 178, x, 386), fill="#263b4a")
            deck(draw, view, flare)
        else:
            draw.line((35, base, 320, base), fill=RULE)
            for x in range(50, 306, 22):
                draw.line((x, 175, x, 312), fill="#233746")
        if phase != "side" and (phase != "to_section" or orbit > 0):
            rail(draw, view, -1, flare)
        cone(draw, view, pose.x, pose.z, roll_angle(pose, flare), dim=not bool(flare))
        rail(draw, view, 1, flare)
        end_stop(draw, view, flare, 1, bool(flare))
        release_latch(draw, view, flare, time, self.release if flare else self.replay)
        if not lifted and phase != "side" and (phase != "to_section" or orbit > .1):
            for side in (-1, 1):
                contact(draw, view(pose.touch_x, side * pose.touch_gap, pose.touch_z))
        height_guide = phase in ("side", "to_section") or (phase == "to_side" and orbit > .65)
        if height_guide:
            a, b = (36, datum), (312, datum)
            if phase == "to_section":
                z = support(RELEASE_X, flare).z
                left = view(RAIL_MIN, 0, z)
                right = view(RAIL_MAX, 0, z)
                a = tuple(u + (v - u) * orbit for u, v in zip(a, left))
                b = tuple(u + (v - u) * orbit for u, v in zip(b, right))
            elif phase == "to_side":
                size = travel(orbit, .65, 1)
                a, b = (175 - 139 * size, datum), (175 + 137 * size, datum)
            if math.dist(a, b) > 6:
                dashed(draw, a, b, MUTED, 6, 5)
        start = view(RELEASE_X, 0, support(RELEASE_X, flare).z)
        dot = view(pose.x, 0, pose.z)
        if height_guide and math.dist(dot, start) > (4 if compact else 16):
            trail = center_trace(view, RELEASE_X, pose.x, flare)
            draw.line(trail, fill="#4e382b", width=5 if compact else 10)
            draw.line(trail, fill=AMBER, width=2 if compact else 5)
            if compact:
                disc(draw, start, 4, SHADOW, AMBER)
            else:
                disc(draw, start, 10, DARK, AMBER)
                disc(draw, start, 5, PAPER)
                label(draw, (start[0], start[1] - 22), "START", 11, AMBER)
                if dot[1] - start[1] >= 8:
                    direction = 1 if flare else -1
                    gauge_x = dot[0] + 32 * direction
                    draw.line((dot[0], dot[1], gauge_x, dot[1]), fill=AMBER_DIM, width=2)
                    arrow(draw, (gauge_x, start[1]), (gauge_x, dot[1]), AMBER, 2, 6)
        witness(draw, dot, 5 if compact else 10)
        if stopped:
            contact(draw, view(pose.touch_x, 0, pose.touch_z), True)
        if compact:
            label(draw, (35, 167), "LEVEL DATUM", 10, MUTED, "lt")
            return
        top_view = phase == "top" or (phase == "to_top" and orbit >= .65) or (phase == "to_side" and orbit < .35)
        end_view = phase == "section" or (phase == "to_section" and orbit >= .65) or (phase == "to_top" and orbit < .65)
        name = "TOP VIEW" if top_view else "VIEW ALONG RAILS" if end_view else "SIDE VIEW"
        label(draw, (38, 166), name, 11, MUTED, "lt")
        if height_guide and (phase == "side" or phase == "to_section" and orbit < .35 or
                             phase == "to_side" and orbit > .8):
            label(draw, (323, datum - 17), "LEVEL DATUM", 10, MUTED, "rt")
        if opening:
            arrow(draw, (43, 423), (301, 390), MINT, 3, 9)
            label(draw, (296, 376), "UPHILL", 13, MINT, "rt")
        else:
            self.key(draw, (45, 412), "RAIL TOP", MINT)
            self.key(draw, (179, 412), "CENTER PATH", AMBER)
        if phase in ("side", "to_section", "to_side"):
            x0, x1 = (-53, -91) if not flare else (47, 84)
            arrow(draw, view(x0, 0, rail_z(x0) + 12), view(x1, 0, rail_z(x1) + 12), MINT, 2, 6)

    def section(self, draw, time):
        progress = travel(time, self.section_start, self.section_end)
        pose = support(RELEASE_X + (UPHILL_STOP - RELEASE_X) * progress, FLARE)
        initial = support(RELEASE_X, FLARE)
        height = pose.z - pose.touch_z
        frame_corners(draw, 163, 434)
        label(draw, (35, 169), "VIEW ALONG RAILS", 11, MUTED, "lt")
        for y in range(188, 385, 16):
            draw.line((32, y, 323, y), fill="#26394a")
        for depth in (-100, -75, -50, -25, 0, 25, 50, 75, 100):
            x, _ = SECTION(0, depth, 0)
            draw.line((x, 185, x, 379), fill="#283d4e")
        datum = SECTION(0, 0, 0)[1]
        dashed(draw, (36, datum), (313, datum), MUTED, 5, 5)
        cone(draw, SECTION, pose.x, height, roll_angle(pose, FLARE), dim=True)
        axle = SECTION(pose.x, 0, height)
        dashed(draw, (43, axle[1]), (307, axle[1]), GLINT, 4, 6)
        for side in (-1, 1):
            old_x, _ = SECTION(0, initial.touch_gap * side, 0)
            new_x, _ = SECTION(0, pose.touch_gap * side, 0)
            if abs(new_x - old_x) > 6:
                disc(draw, (old_x, datum), 3, DARK, MINT_DIM)
                arrow(draw, (old_x, datum + 25), (new_x, datum + 25), MINT, 2, 7)
            box(draw, (new_x - 9, datum, new_x + 9, datum + 14), "#536e81", STEEL, bevel=2)
            draw.line((new_x - 6, datum + 2, new_x + 6, datum + 2), fill=GLINT, width=2)
            pulse = (self.section_start <= time < self.section_start + .24
                     or self.section_end <= time < self.section_end + .24)
            contact(draw, (new_x, datum), pulse)
        bracket = axle[0] + 16
        draw.line((bracket, axle[1], bracket, datum), fill=AMBER, width=2)
        for y in (axle[1], datum):
            draw.line((bracket - 4, y, bracket + 4, y), fill=AMBER, width=2)
        witness(draw, axle, 7)
        self.key(draw, (43, 409), "CONTACT", MINT)
        self.key(draw, (153, 409), "SUPPORT RADIUS", AMBER)

    def plan(self, draw, time):
        shift = travel(time, self.shift, self.lock)
        flare = FLARE * (1 - shift)
        locked = time >= self.lock
        seated = time >= self.seated
        frame_corners(draw, 164, 434)
        label(draw, (35, 169), "TOP VIEW", 11, MUTED, "lt")
        box(draw, (38, 187, 312, 419), "#1c2c36", RULE, bevel=9)
        for x in range(49, 306, 15):
            draw.line((x, 191, x, 413), fill="#2a4050")
        for y in range(197, 405, 15):
            draw.line((44, y, 306, y), fill="#293f4c")
        for x in (RAIL_MIN + 11, RELEASE_X, RAIL_MAX - 9):
            at = PLAN(x, 0, 0)[0]
            draw.line((at, 195, at, 407), fill="#374d58", width=11)
            draw.line((at, 198, at, 404), fill=DARK, width=4)
            screw(draw, (at, 199), 2)
            screw(draw, (at, 405), 2)
        for side in (-1, 1):
            rail(draw, PLAN, side, flare, plan=True, locked=locked)
        pose = support(RELEASE_X, flare)
        cone(draw, PLAN, pose.x, pose.z, 0, dim=not seated)
        if seated:
            for side in (-1, 1):
                contact(draw, PLAN(pose.touch_x, side * pose.touch_gap, pose.touch_z), time < self.seated + .25)
        else:
            x, y = PLAN(RELEASE_X, 0, 0)
            for side in (-1, 1):
                y1, y2 = y + side * 82, y + side * 97
                draw.line((x - 14, y1, x + 14, y1), fill=AMBER_DIM, width=4)
                draw.line((x - 14, y1, x - 14, y2), fill=AMBER_DIM, width=3)
                draw.line((x + 14, y1, x + 14, y2), fill=AMBER_DIM, width=3)
        if self.shift <= time < self.lock:
            for side in (-1, 1):
                p = PLAN(94, side * rail_gap(94, flare), 0)
                arrow(draw, (p[0], p[1] + 18 * side), (p[0], p[1] + 4 * side), MINT, 2, 6)
        witness(draw, PLAN(RELEASE_X, 0, 0), 6)

    def comparison(self, draw):
        for top, name, flare, stop in ((163, "WIDENING RAILS", FLARE, UPHILL_STOP),
                                       (303, "PARALLEL RAILS", 0, DOWNHILL_STOP)):
            box(draw, (26, top, 329, top + 128), "#162733", RULE, bevel=5)
            label(draw, (39, top + 11), name, 12, PAPER, "lt")
            view = Projection(175, top + 119, .95, 0, 0, 0, .67)
            a, b = view(RAIL_MIN, 0, rail_z(RAIL_MIN)), view(RAIL_MAX, 0, rail_z(RAIL_MAX))
            draw.line((a, b), fill=RULE, width=5)
            draw.line((a, b), fill=MINT, width=2)
            trail = center_trace(view, RELEASE_X, stop, flare)
            y = trail[0][1]
            dashed(draw, (54, y), (302, y), MUTED, 5, 5)
            draw.line(trail, fill=AMBER_DIM, width=5)
            draw.line(trail, fill=AMBER, width=2)
            arrow(draw, trail[-5], trail[-2], AMBER, 2, 7)
            disc(draw, trail[0], 4, DARK, AMBER)
            witness(draw, trail[-1], 5)
            label(draw, (317, top + 11), "ROLLS RIGHT" if flare else "ROLLS LEFT", 11, MINT, "rt")

    @staticmethod
    def key(draw, point, name, color):
        x, y = point
        draw.line((x, y + 5, x + 15, y + 5), fill=color, width=2)
        label(draw, (x + 22, y), name, 11, color, "lt")

    def readout(self, time, shot):
        if shot == 0:
            return ("RAILS RISE", MINT), ("WATCH CENTER", AMBER)
        if shot == 1:
            return ("RAILS RISE", MINT), ("CENTER FALLS", AMBER)
        if shot == 2:
            return ("CONTACTS OUT", MINT), ("RADIUS SHRINKS", AMBER)
        if shot == 3:
            phase = "PARALLEL" if time >= self.lock else "SHIFT GUIDES" if time >= self.shift else "RESET CONE" if time >= self.reset_start else "SAME CONE"
            return (phase, MINT), ("SAME INCLINE", PAPER)
        if shot == 4:
            return ("ROLLS LEFT", MINT), ("CENTER FALLS", AMBER)
        return ("OPPOSITE ROLLS", MINT), ("CENTER FALLS", AMBER)

    def cues(self):
        yield self.release, "cone-release", 0, 1.05, -.12
        yield self.first_stop, "cone-contact", 0, 1.35, .34
        yield self.section_start, "bell", 524, .13, -.13
        yield self.section_end, "bell", 702, .14, .19
        yield self.on_frame(self.reset_start + .16), "slider", 0, .35, -.20
        yield self.shift, "slider", 0, .57, .20
        yield self.lock, "slider", 0, .78, .28
        yield self.seated, "cone-contact", 0, 1.10, -.16
        yield self.replay, "cone-release", 0, 1.05, -.20
        yield self.second_stop, "cone-contact", 0, 1.35, -.34
