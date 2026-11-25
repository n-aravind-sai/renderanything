"""Draw the two ways a wheel pair accommodates unequal paths through a turn."""

import math

from PIL import Image, ImageDraw

from blueprint_picture import (AMBER, CYAN, FPS, GREEN, RED, SCAN_FRAMES, STEEL,
                               WHITE, BlueprintShort, arrow, between, dot, grid,
                               label, line, mix, rect)


INK = "#0d1522"
PANEL = "#142235"
DARK_STEEL = "#2b4258"
MID_STEEL = "#536e87"
EDGE = "#acc2d0"
GHOST = "#2a3444"
RUBBER = "#202d3a"
OIL = "#162c3d"
CYAN_DIM = "#287c9e"
YELLOW = "#ffd080"


def shape(draw, points, fill, outline=None):
    draw.polygon([(round(x), round(y)) for x, y in points], fill=fill, outline=outline)


def panel(draw, x1, y1, x2, y2):
    points = [(x1 + 5, y1), (x2 - 5, y1), (x2, y1 + 5), (x2, y2 - 5),
              (x2 - 5, y2), (x1 + 5, y2), (x1, y2 - 5), (x1, y1 + 5)]
    shape(draw, points, PANEL, DARK_STEEL)


def ring(draw, point, radius=4, color=CYAN):
    dot(draw, *point, radius + 2, INK, color)
    dot(draw, *point, radius - 1, color)


def bolt(draw, x, y):
    dot(draw, x, y, 3, INK, STEEL)
    line(draw, ((x - 1, y + 1), (x + 1, y - 1)), EDGE)


def leader(draw, text, at, target, color=CYAN, size=11):
    x, y = at
    tx, ty = target
    elbow = (tx, y + (9 if ty > y else -8))
    line(draw, ((x, elbow[1]), elbow, target), color)
    dot(draw, tx, ty, 2, color)
    label(draw, at, text, color, size)


def curve_point(radius, angle, center=(47, 250)):
    return center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)


def curve_points(radius, start, stop, center=(47, 250), segments=42):
    return [curve_point(radius, mix(start, stop, i / segments), center) for i in range(segments + 1)]


def arc(draw, radius, start, stop, color, width=1):
    line(draw, curve_points(radius, start, stop), color, width)


def ellipse_arc(draw, center, rx, ry, start, stop, color, width=1, tip=False):
    x, y = center
    points = [(x + rx * math.cos(a), y + ry * math.sin(a))
              for a in (mix(start, stop, i / 24) for i in range(25))]
    line(draw, points, color, width)
    if tip:
        arrow(draw, points[-4], points[-1], color, width, 6)


def sparks(draw, point, age, seed):
    x, y = point
    for i in range(10):
        lag = (age * 3.3 + i * .17 + seed * .21) % 1
        if lag > .65:
            continue
        direction = -1 if (i + seed) % 3 else 1
        end = (x + direction * (7 + 38 * lag), y + (3 + i % 4 * 5) * lag)
        line(draw, ((end[0] - 6 * direction, end[1] - 2), end), YELLOW if i % 3 == 0 else RED, 2)
    ring(draw, point, 3, RED)


def shaft(draw, left, right, color=STEEL):
    line(draw, (left, right), INK, 15)
    line(draw, (left, right), DARK_STEEL, 12)
    line(draw, (left, right), color, 6)
    line(draw, ((left[0], left[1] - 2), (right[0], right[1] - 2)), EDGE)


def tire(draw, x, y, phase, color=CYAN):
    # The face is the tread projection of a tire rotating about this axle.
    outline = [(x - 12, y - 46), (x + 12, y - 46), (x + 19, y - 37), (x + 20, y + 36),
               (x + 13, y + 45), (x - 13, y + 45), (x - 20, y + 36), (x - 19, y - 37)]
    shape(draw, outline, RUBBER, MID_STEEL)
    rect(draw, (x - 12, y - 43, x + 11, y + 42), "#314152")
    for n in range(12):
        angle = phase + n * math.tau / 12
        if math.cos(angle) > 0:
            at = y + 43 * math.sin(angle)
            line(draw, ((x - 15, at - 1), (x - 5, at + 2), (x + 5, at - 1), (x + 14, at + 1)), INK, 2)
    line(draw, ((x - 17, y - 32), (x - 17, y + 33)), MID_STEEL)
    for n in (0, 1):
        angle = phase + n * math.pi
        if math.cos(angle) > 0:
            at = y + 43 * math.sin(angle)
            line(draw, ((x - 7, at), (x + 6, at)), color, 4)
            dot(draw, x - 6, at, 1, WHITE)


def gear(draw, center, rx, ry, angle, color, teeth):
    x, y = center
    profile = [(x + rx * r * math.cos(a), y + ry * r * math.sin(a))
               for n in range(teeth)
               for offset, r in ((0, .83), (.18, 1), (.63, 1), (.79, .83))
               for a in (angle + math.tau * (n + offset) / teeth,)]
    shape(draw, profile, color, INK)
    draw.ellipse((round(x - rx * .53), round(y - ry * .53), round(x + rx * .53), round(y + ry * .53)),
                 fill=OIL, outline=WHITE)
    line(draw, ((x, y), (x + rx * .76 * math.cos(angle), y + ry * .76 * math.sin(angle))), WHITE, 2)
    dot(draw, x, y, 2, INK, WHITE)


def floor(draw, y, x1=14, x2=270):
    rect(draw, (x1, y, x2, y + 13), INK, DARK_STEEL)
    line(draw, ((x1, y), (x2, y)), STEEL, 2)
    for x in range(x1 + 4, x2 - 5, 13):
        line(draw, ((x, y + 11), (x + 7, y + 4)), DARK_STEEL)


def speed_bars(draw, base, shift, left="INNER", right="OUTER"):
    for x, value, name, color in ((15, base - shift, left, CYAN), (153, base + shift, right, GREEN)):
        label(draw, (x, 253), name, color, 11, "lm")
        rect(draw, (x, 264, x + 115, 276), INK, DARK_STEEL)
        rect(draw, (x + 2, 266, x + 2 + value * 111, 273), color)
        for offset in (29, 57, 85):
            line(draw, ((x + offset, 266), (x + offset, 273)), PANEL)


def vehicle(draw, angle, radius, train, *, color=GREEN, lead=True):
    center = curve_point(radius, angle)
    # Long axis follows the tangent. Local u increases toward the nose.
    tangent = (-math.sin(angle), math.cos(angle))
    radial = (math.cos(angle), math.sin(angle))
    long, wide = (49, 45) if train else (43, 49)

    def point(u, v):
        return (center[0] + tangent[0] * u + radial[0] * v,
                center[1] + tangent[1] * u + radial[1] * v)

    def piece(bounds, fill, edge=None):
        a, b, c, d = bounds
        shape(draw, [point(a, b), point(c, b), point(c, d), point(a, d)], fill, edge)

    for u in (-long + 13, long - 16):
        for sign in (-1, 1):
            piece((u - 8, (wide - 7) * sign, u + 8, (wide + 3) * sign), INK, MID_STEEL)
    body = [(-long, -wide + 7), (-long + 6, -wide), (long - 12, -wide), (long, -wide + 11),
            (long, wide - 11), (long - 12, wide), (-long + 6, wide), (-long, wide - 7)]
    shape(draw, [point(u, v) for u, v in body], "#526f83" if train else "#266374", EDGE)
    piece((-long + 9, -wide + 7, long - 12, -wide + 11), color)
    piece((-long + 9, wide - 11, long - 12, wide - 7), color)
    if train:
        piece((-long + 10, -24, long - 18, 24), MID_STEEL, DARK_STEEL)
        piece((long - 15, -29, long - 7, 29), "#1b374b", CYAN_DIM)
        for u in (-32, -13, 6):
            piece((u, -35, u + 9, -26), "#29465c", MID_STEEL)
            piece((u, 26, u + 9, 35), "#29465c", MID_STEEL)
        for side in (-1, 1):
            dot(draw, *point(long - 3, side * 24), 3, YELLOW)
    else:
        shape(draw, [point(*p) for p in ((-26, -35), (-16, -34), (23, -31), (25, 31),
                                        (-16, 34), (-26, 35))], "#12293c", EDGE)
        piece((-14, -30, 8, 30), "#344f67", MID_STEEL)
        piece((12, -27, 20, 27), "#53798c", CYAN_DIM)
        for side in (-1, 1):
            dot(draw, *point(-long + 3, side * 32), 2, RED)
            dot(draw, *point(long - 6, side * 30), 2, YELLOW)
    if lead:
        ring(draw, point(-long + 13, 0), 3, AMBER)


def overhead(draw, progress, *, train, payoff=False, pulse=False):
    begin, stop = math.radians(-98), math.radians(-8)
    inner, middle, outer = 102, 152, 202
    phase = mix(begin + .19, stop - .18, progress)
    if train:
        for i in range(20):
            angle = mix(begin, stop, i / 19)
            a, b = curve_point(inner - 12, angle), curve_point(outer + 12, angle)
            line(draw, (a, b), DARK_STEEL, 6)
            line(draw, (a, b), MID_STEEL)
        for r in (inner, outer):
            arc(draw, r, begin, stop, INK, 8)
            arc(draw, r, begin, stop, STEEL, 4)
    else:
        road = curve_points(outer + 18, begin, stop) + curve_points(inner - 18, stop, begin)
        shape(draw, road, "#233548")
        for radius in (inner - 18, outer + 18):
            arc(draw, radius, begin, stop, MID_STEEL, 2)
        for i in range(8):
            a = begin + i * .19
            arc(draw, middle, a, a + .09, DARK_STEEL, 2)

    if payoff:
        for radius in (inner, outer):
            arc(draw, radius, begin, phase, GREEN, 3)
        vehicle(draw, phase, middle, train)
        if train and phase > begin + .90:
            vehicle(draw, phase - .69, middle, True, color=CYAN_DIM, lead=False)
        return

    for radius, color in ((inner, CYAN), (outer, AMBER)):
        arc(draw, radius, begin, stop, CYAN_DIM if radius == inner else "#79552b", 2)
        arc(draw, radius, begin, phase, color, 4)
        wheel = [curve_point(radius + d, phase + a) for d, a in
                 ((-7, -.08), (7, -.08), (7, .08), (-7, .08))]
        shape(draw, wheel, INK, color)
        ring(draw, curve_point(radius, phase), 7 if pulse else 4, color)
    line(draw, (curve_point(inner, phase), curve_point(outer, phase)), EDGE, 2)
    ring(draw, curve_point(middle, phase), 4, STEEL)
    leader(draw, "OUTER PATH", (140, 27), curve_point(outer, begin + .40), AMBER)
    leader(draw, "INNER PATH", (60, 200), curve_point(inner, begin + .83), CYAN)


def compare_paths(draw, progress, train=False, pulse=False):
    # The bars are travel along the paths; each wheel's roll endpoint is marked.
    for y, solved in ((24, False), (160, True)):
        panel(draw, 13, y, 271, y + 119)
        accent = GREEN if solved else RED
        label(draw, (25, y + 15), ("TAPERED TREAD" if train else "OPEN DIFFERENTIAL") if solved
              else ("FLAT TREAD" if train else "LOCKED AXLE"), accent, 12, "lm")
        amount = between(progress, .04, .75)
        for side, (offset, length, name, tint) in enumerate(((52, 103, "IN", CYAN), (89, 149, "OUT", AMBER))):
            start = 104
            yy = y + offset
            label(draw, (25, yy), name, STEEL, 11, "lm")
            radius = 10 + side * 4 if solved and train else 12
            rolled = length if solved else 126
            phase = amount * math.tau * (rolled / 126 if not train else 1)
            dot(draw, 71, yy, radius, INK, tint)
            spoke = (71 + radius * math.cos(phase), yy + radius * math.sin(phase))
            line(draw, ((71, yy), spoke), tint, 2)
            dot(draw, *spoke, 2, WHITE)
            line(draw, ((start, yy), (start + length, yy)), DARK_STEEL, 6)
            line(draw, ((start, yy), (start + length * amount, yy)), tint, 2)
            p = (start + rolled * amount, yy)
            q = (start + length * amount, yy)
            if not solved and amount > .15:
                line(draw, (q, p), RED, 3)
            dot(draw, *q, 3, INK, tint)
            ring(draw, p, 5 if solved and pulse else 3, accent)


class WheelShort(BlueprintShort):
    def beat_frame(self, beat, progress):
        end = self.starts[beat + 1] if beat + 1 < len(self.starts) else self.count
        return self.starts[beat] + round(progress * (end - self.starts[beat] - 1))

    def cues(self):
        for frame, style, pitch, gain, pan in (
            (self.starts[0] + 3, "metal", 380, .15, 0),
            (self.beat_frame(1, .36), "fall", 285, .19, -.22),
            (self.starts[2], "rise", 398, .17, 0),
            (self.beat_frame(3, .24), "metal", 630, .16, .23),
            (self.beat_frame(4, .75), "bell", 690, .17, .17),
        ):
            yield frame / FPS, style, pitch, gain, pan

    def scrub(self, beat, time):
        frame = round(time * FPS)
        return (beat == 0 and frame >= self.starts[0] + 3 or
                beat == 1 and frame >= self.beat_frame(1, .36))

    def turn_progress(self, time, duration):
        start = self.beat_frame(3, .24) / FPS
        return between(time, start, start + duration)

    def return_to_rig(self, progress):
        return progress >= .86 and self.ambit != "b"

    def opening_progress(self, progress, time):
        if round(time * FPS) < self.starts[0] + 3:
            return 0
        return between(progress, 0, .92)

    def pulse(self, time, start):
        return 0 <= round(time * FPS) - start < 7


class DifferentialShort(WheelShort):
    """Open bevel differential with one carrier phase and two half-shaft phases."""

    center = (142, 144)

    def stage(self, beat, progress, time, xray):
        if not xray:
            return super().stage(beat, progress, time, xray)
        scan_end = self.starts[2] + SCAN_FRAMES
        frame = round(time * FPS)
        push = between(frame, scan_end, scan_end + 30)
        pull = between(frame, self.starts[4] - 46, self.starts[4] - 1)
        focus = push * (1 - pull)
        if not focus:
            return super().stage(beat, progress, time, xray)

        # Scale the same rig about its axle witness. Draw annotation after the
        # camera move so the wording and speed readout stay at phone size.
        canvas = grid().copy()
        carrier, bank, rpm_offset = self.axle(ImageDraw.Draw(canvas), beat, time, xray, annotate=False)
        scale = 1 + .85 * focus
        x, y = self.center
        inverse = 1 / scale
        canvas = canvas.transform(canvas.size, Image.Transform.AFFINE,
                                  (inverse, 0, x * (1 - inverse), 0, inverse, y * (1 - inverse)),
                                  resample=Image.Resampling.NEAREST)
        self.gear_readout(ImageDraw.Draw(canvas), carrier, bank, rpm_offset, scale, focus)
        return canvas

    def draw_scene(self, draw, beat, progress, time, xray):
        if beat == 0 and self.ambit == "b":
            overhead(draw, self.opening_progress(progress, time), train=False,
                     pulse=self.pulse(time, self.starts[0] + 3))
        elif beat == 4:
            compare_paths(draw, progress, pulse=self.pulse(time, self.beat_frame(4, .75)))
        elif beat == 5 and not self.return_to_rig(progress):
            overhead(draw, between(progress, 0, .84), train=False, payoff=True)
        else:
            self.axle(draw, beat, time, xray)

    def axle(self, draw, beat, time, xray, *, annotate=True):
        _, y = self.center
        scrub = self.scrub(beat, time)
        # The side gears have equal tooth counts. Their speeds sum to twice
        # the carrier speed, and the spiders spin only in relative motion.
        carrier = .4 + time * 3.2
        turn_start = self.beat_frame(3, .24) / FPS
        elapsed = max(0, time - turn_start) if beat in (3, 5) else 0
        rpm_offset = min(elapsed / .7, 1) * 1.09
        bank = 1.09 * (elapsed ** 2 / 1.4 if elapsed < .7 else elapsed - .35)
        inside, outside = carrier - bank, carrier + bank
        shell = [(66, y - 20), (99, y - 22), (112, y - 47), (171, y - 47),
                 (187, y - 22), (218, y - 20), (218, y + 20), (183, y + 21),
                 (173, y + 43), (111, y + 43), (100, y + 22), (66, y + 20)]
        floor(draw, 191)
        shaft(draw, (39, y), (245, y), CYAN if xray else STEEL)
        tire(draw, 38, y, inside, RED if scrub else CYAN)
        tire(draw, 246, y, outside, GREEN if elapsed else CYAN)
        if xray:
            self.cutaway(draw, shell, carrier, bank, y, beat == 3 and self.pulse(time, self.beat_frame(3, .24)))
            if annotate:
                self.gear_readout(draw, carrier, bank, rpm_offset)
        else:
            shape(draw, shell, MID_STEEL, EDGE)
            line(draw, shell[:5], STEEL, 2)
            for x in (111, 171):
                for yy in (y - 29, y + 29):
                    bolt(draw, x, yy)
            if beat < 2:
                rect(draw, (61, y - 7, 223, y + 7), DARK_STEEL, STEEL)
                line(draw, ((64, y - 3), (219, y - 3)), STEEL, 2)
                for x in (73, 211):
                    rect(draw, (x - 4, y - 15, x + 4, y + 15), STEEL, MID_STEEL)
            speed_bars(draw, .61, 0 if beat < 4 else .27, "INNER", "OUTER")
            if beat < 2:
                leader(draw, "SOLID AXLE", (141, 62), (141, y - 12), STEEL)
            if scrub:
                sparks(draw, (38, 190), time, 0)
                arrow(draw, (38, 211), (67, 211), RED, 2, 6)
        ring(draw, (142, y), 4, AMBER)
        return carrier, bank, rpm_offset

    def spider_positions(self, carrier):
        x, y = self.center
        dx, dy = 14 * math.sin(carrier), 31 * math.cos(carrier)
        return (x + dx, y + dy), (x - dx, y - dy)

    def gear_readout(self, draw, carrier, bank, rpm_offset, scale=1, focus=0):
        x, y = self.center

        def on_screen(point):
            return (x + (point[0] - x) * scale, y + (point[1] - y) * scale)

        upper_spider = min(self.spider_positions(carrier), key=lambda point: point[1])
        leader(draw, "PINION", (mix(72, 44, focus), mix(54, 13, focus)), on_screen((125, y - 46)), STEEL)
        leader(draw, "SPIDER GEARS", (mix(194, 212, focus), mix(64, 35, focus)), on_screen(upper_spider), AMBER)
        speed_bars(draw, .61, rpm_offset * .25, "INNER" if bank else "LEFT", "OUTER" if bank else "RIGHT")

    def cutaway(self, draw, shell, carrier, bank, y, activate):
        shape(draw, shell, None, GHOST)
        pinion = (125, y - 46)
        shaft(draw, (95, y - 66), pinion, MID_STEEL)
        ellipse_arc(draw, (142, y), 24, 45, 0, math.tau, CYAN_DIM, 4)
        for i in range(14):
            angle = carrier + i * math.tau / 14
            p = (142 + 24 * math.cos(angle), y + 44 * math.sin(angle))
            q = (142 + 30 * math.cos(angle), y + 48 * math.sin(angle))
            line(draw, (p, q), CYAN if i % 4 == 0 else MID_STEEL, 2)
        spider_a, spider_b = self.spider_positions(carrier)
        line(draw, (spider_a, spider_b), YELLOW, 4)
        gear(draw, (113, y), 13, 27, carrier - bank, CYAN, 12)
        gear(draw, (171, y), 13, 27, carrier + bank, GREEN if bank else CYAN, 12)
        spiders = ((spider_a, -bank), (spider_b, math.pi + bank))
        for point, angle in sorted(spiders, key=lambda pair: pair[0][1]):
            gear(draw, point, 16, 10, angle, AMBER, 10)
        gear(draw, pinion, 9, 11, -carrier * 14 / 8, STEEL, 8)
        if bank or activate:
            ellipse_arc(draw, (142, y), 39, 55, -1.35, .28, YELLOW if activate else GREEN, 2, True)


def rail_section(draw, x, y):
    rail = [(x - 8, y), (x + 8, y), (x + 8, y + 8), (x + 5, y + 13),
            (x + 5, y + 33), (x + 18, y + 38), (x + 18, y + 43), (x - 18, y + 43),
            (x - 18, y + 38), (x - 5, y + 33), (x - 5, y + 13), (x - 8, y + 8)]
    shape(draw, rail, MID_STEEL, INK)
    line(draw, ((x - 7, y + 1), (x + 7, y + 1)), EDGE, 2)
    line(draw, ((x - 2, y + 13), (x - 2, y + 34)), STEEL, 2)


def flanged_wheel(draw, x, y, side, taper, phase, radius, xray, accent):
    # Inboard is positive for the left wheel and negative for the right.
    def edge(u, depth):
        return x + u * side, y + depth

    footprint = [(-31, -(radius - taper * 31)), (23, -(radius + taper * 23)),
                 (23, -radius - 12), (31, -radius - 12), (31, radius + 12),
                 (23, radius + 12), (23, radius + taper * 23), (-31, radius - taper * 31)]
    shape(draw, [edge(u, h) for u, h in footprint], "#203b50" if xray else MID_STEEL,
          CYAN_DIM if xray else EDGE)
    shape(draw, [edge(-27, -radius + taper * 27), edge(21, -radius - taper * 21),
                 edge(21, -11), edge(-27, -11)], "#305970" if xray else "#647f96")
    line(draw, (edge(24, -radius - 11), edge(24, radius + 11)), EDGE, 3)
    line(draw, (edge(-29, -radius + taper * 29), edge(-29, radius - taper * 29)), INK, 3)
    for n in range(10):
        a = phase + math.tau * n / 10
        if math.cos(a) > 0:
            h = math.sin(a)
            painted = n in (0, 5)
            line(draw, (edge(-26, h * (radius - taper * 26)), edge(19, h * (radius + taper * 19))),
                 accent if painted else DARK_STEEL, 3 if painted else 1)
    if xray:
        line(draw, (edge(-31, radius - taper * 31), edge(22, radius + taper * 22)), CYAN, 2)
        line(draw, (edge(-31, -radius + taper * 31), edge(22, -radius - taper * 22)), CYAN_DIM, 2)


class TrainShort(WheelShort):
    """Rigid train axle with equal wheel phase and distinct contact radii."""

    def draw_scene(self, draw, beat, progress, time, xray):
        if beat == 0 and self.ambit == "b":
            overhead(draw, self.opening_progress(progress, time), train=True,
                     pulse=self.pulse(time, self.starts[0] + 3))
        elif beat == 4:
            compare_paths(draw, progress, train=True, pulse=self.pulse(time, self.beat_frame(4, .75)))
        elif beat == 5 and not self.return_to_rig(progress):
            overhead(draw, between(progress, 0, .84), train=True, payoff=True)
        else:
            self.wheelset(draw, beat, time, xray)

    def wheelset(self, draw, beat, time, xray):
        rail_y, inner, outer, radius = 184, 60, 215, 46
        rotating = time * 3.45 + .64
        shift = 14 * self.turn_progress(time, 1.2) if beat in (3, 5) else 0
        taper = .38 if xray or beat == 5 else 0
        rx_inner, rx_outer = radius - taper * shift, radius + taper * shift
        left, right = (inner + shift, rail_y - rx_inner), (outer + shift, rail_y - rx_outer)
        body = [(21, 91), (39, 72), (62, 66), (222, 66), (246, 73), (264, 91),
                (264, 110), (231, 115), (49, 115), (21, 110)]
        shape(draw, body, None if xray else DARK_STEEL, GHOST if xray else STEEL)
        if not xray:
            line(draw, body[:6], MID_STEEL, 3)
            for x in (45, 85, 200, 239):
                bolt(draw, x, 96)
        floor(draw, 228)
        shaft(draw, left, right, CYAN if xray else STEEL)
        flanged_wheel(draw, *left, 1, taper, rotating, radius, xray, CYAN)
        flanged_wheel(draw, *right, -1, taper, rotating, radius, xray, CYAN)
        for x in (inner, outer):
            rail_section(draw, x, rail_y)
        ring(draw, ((left[0] + right[0]) / 2, (left[1] + right[1]) / 2), 4, AMBER)
        scrub = self.scrub(beat, time)
        if scrub:
            sparks(draw, (inner, rail_y), time, 0)
            sparks(draw, (outer, rail_y), time, 1)
        if xray:
            self.contacts(draw, rail_y, inner, outer, rx_inner, rx_outer, radius, shift, time)
        elif beat < 2:
            leader(draw, "ONE RIGID AXLE", (143, 43), (143, 138), STEEL)
            if scrub:
                arrow(draw, (91, 208), (112, 208), RED, 2)
                arrow(draw, (186, 208), (165, 208), RED, 2)
        if beat == 5:
            for x in (inner, outer):
                ring(draw, (x, rail_y), 4, GREEN)

    def contacts(self, draw, rail_y, inner, outer, rx_inner, rx_outer, neutral_radius, shift, time):
        origin, scale = 111, 2.6
        neutral = origin + neutral_radius * scale
        line(draw, ((neutral, 246), (neutral, 293)), STEEL, 1)
        for rail_x, radius, color, y, name in ((inner, rx_inner, CYAN, 256, "INNER RADIUS"),
                                               (outer, rx_outer, YELLOW, 280, "OUTER RADIUS")):
            contact_point = (rail_x, rail_y)
            axis_level = (rail_x, rail_y - radius)
            line(draw, (contact_point, axis_level), INK, 6)
            arrow(draw, contact_point, axis_level, color, 3, 8)
            ring(draw, contact_point, 4, color)
            label(draw, (19, y), name, color, 11, "lm")
            end = origin + radius * scale
            line(draw, ((origin, y - 6), (origin, y + 6)), STEEL, 2)
            arrow(draw, (origin, y), (end, y), color, 4, 9)
        if shift > .25:
            arrow(draw, (113, 96), (175, 96), AMBER, 2, 7)
        else:
            leader(draw, "TAPERED TREAD", (147, 39), (inner - 19, rail_y - 5), CYAN_DIM)
        if self.pulse(time, self.beat_frame(3, .24)):
            ring(draw, (outer, rail_y), 7, YELLOW)
