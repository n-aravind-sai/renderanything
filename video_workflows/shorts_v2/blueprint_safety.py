"""Picture direction for the window fatigue and elevator overspeed Shorts."""

import math

from PIL import ImageColor

from blueprint_picture import (
    AMBER, BG, CYAN, FPS, GREEN, RED, STEEL, WHITE,
    BlueprintShort, arrow, between, dot, label, line, rect,
)


DARK = "#172333"
DEEP = "#22384d"
GLINT = "#dae7f2"
SKY = "#2194cd"
HOT = "#ff8572"
MINT = "#8af3d4"


def tinted(color, amount, base=BG):
    target = ImageColor.getrgb(color)
    background = ImageColor.getrgb(base)
    return tuple(round(lo + amount * (hi - lo)) for hi, lo in zip(target, background))


def corner(draw, x, y, tint=AMBER):
    line(draw, ((x - 9, y), (x - 3, y)), tint, 2)
    line(draw, ((x, y - 9), (x, y - 3)), tint, 2)
    line(draw, ((x + 3, y), (x + 9, y)), tint, 2)
    line(draw, ((x, y + 3), (x, y + 9)), tint, 2)


def rounded(draw, x, y, w, h, radius, fill, outline=None, width=1):
    draw.rounded_rectangle((round(x), round(y), round(x + w), round(y + h)),
                           round(radius), fill, outline, width)


class TimedScene(BlueprintShort):
    def mark(self, beat, fraction):
        end = self.starts[beat + 1] if beat + 1 < len(self.starts) else self.count
        return (self.starts[beat] + math.ceil((end - self.starts[beat] - 1) * fraction)) / FPS


WINDOW_CRACK = [(194, 90), (200, 84), (201, 76), (208, 73), (210, 65),
                (220, 59), (224, 51), (234, 46), (239, 38), (250, 36)]


def skin(draw, bounds, xray):
    x, y, w, h = bounds
    shade = .20 if xray else 1
    rounded(draw, x + 3, y + 5, w, h, 13, "#0a121e")
    rounded(draw, x, y, w, h, 13, tinted("#344f67", shade, DARK),
            tinted(STEEL, shade, DARK))
    rounded(draw, x + 4, y + 4, w - 8, h - 8, 10,
            tinted("#476278", shade, DARK), tinted("#253b50", shade, DARK))
    for edge in (y + 13, y + h - 13):
        line(draw, ((x + 15, edge), (x + w - 15, edge)), tinted("#8c9fb0", shade, DARK))
        for i in range(round(x + 19), round(x + w - 11), 11):
            dot(draw, i, edge + 3, 1, tinted("#b9c8d5", shade, DARK))


def window(draw, bounds, radius, *, xray=False, sky=False, solved=False):
    x, y, w, h = bounds
    rounded(draw, x - 5, y - 5, w + 10, h + 10, radius + 5, "#152334",
            "#6d90ad" if xray else "#8096a7")
    rounded(draw, x, y, w, h, radius, "#101c2b" if xray else "#164264",
            MINT if solved else "#98bbd0", 2)
    if sky:
        rounded(draw, x + 5, y + 6, w - 10, h - 12, max(2, radius - 5), "#2873aa")
        center = y + h * .61
        line(draw, ((x + w * .24, center + 7), (x + w * .43, center + 7),
                    (x + w * .52, center + 2), (x + w * .76, center + 2)), "#9ddff6", 2)
        line(draw, ((x + w * .33, center + 13), (x + w * .62, center + 13)), "#63b2d6")
    line(draw, ((x + radius + 4, y + 3), (x + w - radius - 4, y + 3)), GLINT)


def pressure(draw, centers, charge, distance=21):
    tint = tinted(CYAN, .50 + .50 * charge, "#254052")
    for x, y in centers:
        end = distance * (.55 + .45 * charge)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            arrow(draw, (x + dx * 6, y + dy * 6), (x + dx * end, y + dy * end), tint, 2, 6)
        dot(draw, x, y, 2, tint)


def heat(draw, bounds, charge, *, rounder=False):
    x, y, w, h = bounds
    cx = x + w / 2
    if rounder:
        for offset in (8, 14, 20):
            bounds = (x - offset, y - offset, x + w + offset, y + h + offset)
            for angles in ((202, 329), (22, 149)):
                draw.arc(bounds, *angles, fill=tinted(GREEN, .40 + .60 * charge, DEEP), width=2)
        return
    for offset in (7, 13, 20):
        tint = tinted(RED if offset < 14 else AMBER, .46 + .54 * charge, DEEP)
        for edge, sense in ((y, -1), (y + h, 1)):
            line(draw, ((x - offset - 7, edge - 10 * sense), (x - 6, edge + offset * sense),
                        (cx, edge + offset * sense), (x + w + 6, edge + offset * sense),
                        (x + w + offset + 7, edge - 10 * sense)), tint, 2)
    for px in (x, x + w):
        for py in (y, y + h):
            dot(draw, px, py, 4 + 2 * charge, tinted(RED, .60 + .40 * charge, "#542631"))
            dot(draw, px, py, 2, HOT)


def fracture(draw, points, damage):
    end = damage * (len(points) - 1)
    full = int(end)
    if not damage:
        return
    path = points[:full + 1]
    if full + 1 < len(points):
        a, b = points[full:full + 2]
        path = [*path, tuple(x + (y - x) * (end - full) for x, y in zip(a, b))]
    line(draw, path, "#692733", 6)
    line(draw, path, RED, 3)
    line(draw, path, "#ffd0ad")
    dot(draw, *path[-1], 2, HOT)


def aircraft(draw, x, y, *, highlighted):
    # Cabin windows and wing stay identifiable against the navy sky.
    for offset in (0, 9, 15):
        line(draw, ((13 + offset, y + 47 + offset), (71 + offset * 2, y + 47 + offset)),
             "#263e57")
        line(draw, ((204 - offset, y - 63 + offset), (271 - offset, y - 63 + offset)),
             "#263e57")
    p = lambda a, b: (x + a, y + b)
    draw.polygon([p(-110, 5), p(-124, -39), p(-103, -35), p(-76, -5)],
                 fill="#536d86", outline="#95aec1")
    draw.polygon([p(-113, -5), p(69, -13), p(88, -12), p(110, -2), p(126, 9),
                  p(124, 16), p(98, 25), p(-96, 24), p(-120, 15)],
                 fill="#a9bfd0", outline=WHITE)
    draw.polygon([p(-115, 13), p(124, 10), p(108, 21), p(95, 25), p(-94, 23)],
                 fill="#57758d")
    draw.polygon([p(73, -8), p(89, -8), p(106, 0), p(107, 6), p(77, 4)],
                 fill="#173650", outline="#7aabba")
    draw.polygon([p(-4, 20), p(42, 17), p(18, 41), p(-36, 57), p(-58, 53)],
                 fill="#728fa6", outline="#c6dbe5")
    draw.polygon([p(2, 22), p(33, 23), p(26, 36), p(3, 37), p(-5, 30)],
                 fill="#49667c", outline="#9aacbe")
    for position in range(-74, 64, 12):
        rounded(draw, x + position, y + 1, 7, 10, 3, "#244c6d", "#d1e6ef")
    if highlighted:
        rounded(draw, x - 39, y - 3, 32, 18, 5, None, GREEN, 2)
        line(draw, (p(-22, -5), p(-22, -31), p(8, -58)), GREEN, 2)
        window(draw, (x + 7, y - 110, 45, 55), 14, sky=True, solved=True)


class WindowsShort(TimedScene):
    def draw_scene(self, draw, beat, progress, time, xray):
        if beat == 0 and self.ambit == "b" and progress < .52:
            aircraft(draw, 142, 152, highlighted=True)
            return
        if beat == 5:
            if progress < .32:
                skin(draw, (16, 29, 252, 239), False)
                window(draw, (87, 78, 110, 144), 34, sky=True, solved=True)
            else:
                aircraft(draw, 142, 153, highlighted=True)
            return
        if beat in (3, 4):
            self.comparison(draw, progress, beat, xray)
            return
        if beat == 1:
            first = .06 + .24 * between(progress, .36, .51) if progress >= .36 else 0
            second = .08 + .62 * between(progress, .68, .88) if progress >= .68 else 0
            damage = first + second
            pressure_amount = math.sin(math.pi * 3 * progress) ** 2
        elif beat == 2:
            damage, pressure_amount = 1, .85
        else:
            damage = .18 + .64 * between(progress, .13, .87)
            pressure_amount = .54 + .40 * math.sin(time * 7) ** 2
        self.test_skin(draw, pressure_amount, damage, xray)

    @staticmethod
    def test_skin(draw, charge, damage, xray):
        bounds = (90, 90, 104, 128)
        skin(draw, (16, 29, 252, 239), xray)
        if xray:
            heat(draw, bounds, charge)
        window(draw, bounds, 2, xray=xray, sky=not xray)
        pressure(draw, ((142, 154),), charge, 40)
        fracture(draw, WINDOW_CRACK, damage)
        corner(draw, 194, 90)
        label(draw, (142, 287), "SKIN FATIGUE TEST", CYAN)

    @staticmethod
    def comparison(draw, progress, beat, xray):
        charge = .25 + .75 * math.sin(math.pi * 2 * progress) ** 2
        damage = .30 if beat == 3 else .30 + .70 * between(progress, .36, .73)
        for x, radius, color, name in ((12, 2, RED, "SHARP"), (146, 24, MINT, "ROUNDED")):
            case = (x + 30, 103, 66, 98)
            skin(draw, (x, 41, 126, 223), xray)
            heat(draw, case, charge, rounder=bool(radius > 2))
            window(draw, case, radius, xray=True, solved=radius > 2)
            pressure(draw, ((x + 63, 151),), charge, 23)
            if radius == 2:
                origin = case[0] + case[2]
                path = [(origin + u, 103 + v)
                        for u, v in ((0, 0), (4, -7), (5, -14), (10, -18), (12, -25), (19, -32))]
                fracture(draw, path, damage)
                corner(draw, origin, 103)
            label(draw, (x + 63, 244), name, color)
        label(draw, (142, 284), "QUALITATIVE STRESS", CYAN)

    def cues(self):
        yield self.mark(0, .53), "bite", 274, .34, .19
        yield self.mark(1, 1 / 6), "thud", 172, .26, 0
        yield self.mark(1, .36), "bite", 265, .37, .20
        yield self.mark(1, .50), "thud", 172, .26, 0
        yield self.mark(1, .68), "bite", 238, .53, .20
        yield self.mark(1, 5 / 6), "thud", 172, .26, 0
        yield self.mark(2, 0), "rise", 422, .16, 0
        yield self.mark(4, .36), "bite", 260, .35, -.25


LEFT_RAIL, RIGHT_RAIL = 72, 192
LOOP_LEFT, LOOP_RIGHT = 212, 264
TRIP, CLAMP, LINK, GRIP, STOP = .48, .65, .74, .22, .86
ROPE_ANCHOR = 112 + 39 * CLAMP + 62
LOCK_ANGLE = TRIP ** 1.4 * 45


def wheel(draw, x, y, radius, angle, weights, locked):
    scale = radius / 25
    stroke = round(2 * scale)
    dot(draw, x, y, radius + 3 * scale, "#21374b", "#63859b", stroke)
    dot(draw, x, y, radius, "#142536", CYAN, stroke)
    for index in range(8):
        theta = index * math.pi / 4
        mark = (x + math.cos(theta) * radius, y + math.sin(theta) * radius)
        dot(draw, *mark, scale, "#b6dbe8")
    for offset in (0, math.pi):
        at = angle + offset
        pin = (x + math.cos(at) * 8 * scale, y + math.sin(at) * 8 * scale)
        reach = (14 + 9 * weights) * scale
        end = (x + math.cos(at + .26 - .26 * weights) * reach,
               y + math.sin(at + .26 - .26 * weights) * reach)
        line(draw, (pin, end), AMBER, round(3 * scale))
        dot(draw, *end, 4 * scale, AMBER, "#ffe29c")
    dot(draw, x, y, 6 * scale, "#40647d", GLINT, stroke)
    if locked:
        line(draw, ((x + radius + 2 * scale, y - 9 * scale),
                    (x + radius - 3 * scale, y - 4 * scale),
                    (x + radius + 4 * scale, y + 2 * scale)), HOT, round(3 * scale))


def shaft(draw, y, xray=False):
    shade = .20 if xray else 1
    edge = tinted("#85a8bc", shade, DARK)
    rect(draw, (43, 21, 204, 286), tinted("#223850", shade, DARK), edge)
    for x in (48, 196):
        rect(draw, (x, 24, x + 4, 284), tinted(STEEL, shade, DARK))
    for level in range(34, 284, 34):
        line(draw, ((54, level), (194, level)), edge)
    for x in (LEFT_RAIL, RIGHT_RAIL):
        rect(draw, (x - 3, 22, x + 3, 286), "#557187", "#88a4b8")
        line(draw, ((x - 1, 22), (x - 1, 286)), "#b3d0dc")
        for level in range(28, 277, 24):
            rect(draw, (x - 5, level, x + 5, level + 2), "#304555")
    for x in (122, 128, 134):
        line(draw, ((x, 25), (x, y)), "#6d7d89")


def cab(draw, y, shade, anchor, grip):
    back = tinted("#56768d", shade, DARK)
    face = tinted("#3e576e", shade, DARK)
    edge = tinted(STEEL, shade, DARK)
    bounds = (85, y, 178, y + 70)
    rounded(draw, 87, y + 4, 96, 73, 4, "#111d2b")
    rounded(draw, bounds[0], bounds[1], 93, 70, 4, face, edge, 2)
    draw.polygon([(86, y + 5), (98, y - 4), (175, y - 4), (178, y + 5)],
                 fill=back, outline=edge)
    rect(draw, (98, y + 12, 165, y + 61), back, edge)
    line(draw, ((131, y + 13), (131, y + 60)), edge)
    rect(draw, (87, y + 65, 177, y + 72), "#305165", "#a1bac5")
    for x, side in ((LEFT_RAIL, 1), (RIGHT_RAIL, -1)):
        for start in (y + 12, y + 54):
            rect(draw, (x - 8, start, x + 8, start + 14), "#263848", "#b3c2c9")
            line(draw, ((x, start + 1), (x, start + 13)), "#92bfd1", 2)
        if shade < .50 or grip:
            length = 3 if grip else 10
            wedge_y = y + 67 - 12 * grip
            draw.polygon([(x + side * length, wedge_y), (x + side * (length + 12), wedge_y + 14),
                          (x + side * length, wedge_y + 14)],
                         fill=MINT if grip else AMBER, outline=GREEN if grip else "#ffe0a3")
            line(draw, ((x + side * 10, y + 79), (x + side * 10, wedge_y + 9)),
                 MINT if grip else AMBER, 2)
    if shade < .50 or grip:
        line(draw, ((82, y + 80), (182, y + 80), (199, y + 70),
                    (LOOP_LEFT, anchor)), MINT if grip else AMBER, 2)
    dot(draw, 173, y + 66, 2, AMBER)


def governor(draw, y, angle, weights, locked, clamped, anchor):
    wheel(draw, 238, 49, 25, angle, weights, locked)
    dot(draw, 238, 264, 25, "#1c2e3a", "#6b8aa0")
    dot(draw, 238, 264, 5, "#405a69", "#b5cbd2")
    for x in (LOOP_LEFT, LOOP_RIGHT):
        tint = MINT if clamped else CYAN
        line(draw, ((x, 49), (x, 264)), "#0a1726", 5)
        line(draw, ((x, 49), (x, 264)), tint, 2)
        phase = round((ROPE_ANCHOR - 62 if clamped else y) / 2) % 13
        for segment in range(68 + phase, 258, 13):
            line(draw, ((x, segment), (x, segment + 3)), GLINT)
    if clamped:
        for x, dx in ((LOOP_LEFT - 10, 1), (LOOP_LEFT + 10, -1)):
            line(draw, ((x, 87), (x + dx * 6, 91), (x, 96)), MINT, 3)
    dot(draw, LOOP_LEFT, anchor, 3, AMBER, WHITE)


def governor_detail(draw, angle, weights, tripped, clamped, size):
    center_x, center_y = 118, 69
    radius = 49 * size
    tint = MINT if clamped else CYAN
    half_w, half_h = 74 * size, 64 * size
    elbow = center_x + half_w, center_y - 27 * size
    line(draw, (elbow, (202, elbow[1]), (211, 49)), tint, 2)
    rounded(draw, center_x - half_w, center_y - half_h, 2 * half_w, 2 * half_h,
            7 * size, "#102033", "#527f9b")
    wheel(draw, center_x, center_y - 8 * size, radius, angle, weights, tripped)
    # The magnified clamp sits below the rim. Its continuous rope is in the shaft view.
    if clamped:
        dot(draw, center_x - radius - 6 * size, center_y + 32 * size, 3 * size, MINT)
        line(draw, ((center_x - radius - 6 * size, center_y - 8 * size),
                    (center_x - radius - 6 * size, center_y + 51 * size)), MINT, 2)
    if size > .75:
        label(draw, (center_x, center_y + 51 * size),
              "ROPE HELD" if clamped else "FLYWEIGHTS", tint, 10)


class ElevatorShort(TimedScene):
    def draw_scene(self, draw, beat, progress, time, xray):
        tripped = clamped = False
        weights, grip = 0, 0
        angle = progress ** 1.6 * 14
        shade = .20 if xray else 1
        if beat == 0 and self.ambit == "b" and progress < .55:
            self.shoe(draw, progress)
            return
        if beat == 0:
            y = 51 + 119 * progress ** 1.8
        elif beat == 1:
            y = 50 + 62 * progress ** 2
        elif beat == 2:
            y = 112 + 39 * progress
            angle = min(progress, TRIP) ** 1.4 * 45
            weights = between(progress, .19, TRIP)
            tripped, clamped = progress >= TRIP, progress >= CLAMP
        elif beat == 3:
            y = 151 + 17 * progress
            angle = LOCK_ANGLE
            weights, tripped, clamped = 1, True, True
        else:
            shade = .20
            angle = LOCK_ANGLE
            y = self.braking_position(progress) if beat == 4 else 203
            grip = (.35 + .65 * between(progress, GRIP, .55) if progress >= GRIP else 0) if beat == 4 else 1
            tripped = clamped = True
            weights = 1
        if beat == 5 and progress >= .78:
            self.return_to_shaft(draw, y)
            return
        shaft(draw, y, shade < .5)
        anchor = ROPE_ANCHOR if clamped else y + 62
        if (beat == 2 and xray) or beat > 2:
            governor(draw, y, angle, weights, tripped, clamped, anchor)
        else:
            for x in (LOOP_LEFT, LOOP_RIGHT):
                line(draw, ((x, 48), (x, 263)), "#427c98")
            dot(draw, 238, 49, 26, "#253447", "#698b9e")
            dot(draw, 238, 264, 26, "#253447", "#4b667f")
            for offset in (0, math.tau / 3, 2 * math.tau / 3):
                tip = (238 + 18 * math.cos(angle + offset), 49 + 18 * math.sin(angle + offset))
                line(draw, ((238, 49), tip), "#587688", 3)
            dot(draw, 238, 49, 5, STEEL)
        cab(draw, y, shade, anchor, grip)
        if beat <= 1:
            size = 25 + 32 * progress
            arrow(draw, (29, y + 34 - size / 2), (29, y + 34 + size / 2), RED, 4, 10)
            label(draw, (144, 294), "EMPTY TEST CAB", STEEL)
        elif beat == 2:
            if clamped:
                corner(draw, LOOP_LEFT, 91, MINT)
            elif tripped:
                corner(draw, 263, 45, AMBER)
            label(draw, (134, 293), "GOVERNOR ROPE" if clamped else "GOVERNOR", CYAN)
        elif beat == 3:
            corner(draw, LOOP_LEFT, anchor, MINT)
            if progress >= LINK:
                corner(draw, 183, y + 78, AMBER)
            label(draw, (134, 293), "BRAKE LINKAGE", AMBER)
        elif beat >= 4:
            if grip:
                for x, side in ((LEFT_RAIL, -1), (RIGHT_RAIL, 1)):
                    arrow(draw, (x + side * 16, y + 70), (x + side * 16, y + 32), MINT, 3, 8)
                    if beat == 4 and progress < GRIP + .10:
                        corner(draw, x, y + 63, MINT)
            label(draw, (131, 293), "RAIL GRIP" if grip else "OVERSPEED", MINT if grip else RED)
        if (beat == 2 and xray) or beat == 3:
            detail = 1 if beat == 2 else 1 - between(progress, .85, .98)
            if detail >= .24:
                governor_detail(draw, angle, weights, tripped, clamped, detail)

    @staticmethod
    def braking_position(progress):
        speed = 35 / (GRIP + (STOP - GRIP) / 2)
        if progress < GRIP:
            return 168 + speed * progress
        braking_time = STOP - GRIP
        elapsed = min(progress - GRIP, braking_time)
        return 168 + speed * (GRIP + elapsed - elapsed ** 2 / (2 * braking_time))

    @staticmethod
    def shoe(draw, progress):
        y = 112 + 58 * (progress / .55) ** 1.65
        rect(draw, (91, 16, 116, 285), "#607c93", "#9cb1be", 3)
        rect(draw, (98, 18, 106, 283), "#c1d5df")
        for mark in range(35, 281, 31):
            line(draw, ((94, mark), (113, mark)), "#36536b", 2)
        rounded(draw, 72, y - 28, 66, 55, 7, "#253b52", STEEL, 3)
        rect(draw, (90, y - 22, 117, y + 23), "#294a61", "#abc4d3", 2)
        rect(draw, (100, y - 22, 106, y + 23), "#c1d5df")
        draw.polygon([(130, y - 22), (229, y - 38), (240, y + 35), (132, y + 28)],
                     fill="#45667c", outline=GLINT, width=2)
        dot(draw, 138, y + 7, 4, AMBER, "#ffd696")
        if progress >= .18:
            line(draw, ((138, y + 27), (138, y + 53)), STEEL, 3)
            draw.polygon([(124, y + 39), (143, y + 57), (124, y + 57)],
                         fill=AMBER, outline="#ffe6a3")
        arrow(draw, (53, y - 31), (53, y + 31), RED, 4, 11)
        label(draw, (145, 283), "GUIDE RAIL", CYAN)

    @staticmethod
    def return_to_shaft(draw, y):
        shaft(draw, y)
        cab(draw, y, 1, y + 62, 0)
        rounded(draw, 81, y - 10, 104, 85, 7, None, MINT, 2)
        label(draw, (136, 292), "CAB STOPPED", MINT)

    def cues(self):
        yield self.mark(1, .60), "fall", 382, .28, 0
        yield self.mark(2, 0), "rise", 392, .21, .10
        yield self.mark(2, TRIP), "metal", 1120, .43, .36
        yield self.mark(2, CLAMP), "catch", 482, .49, .30
        yield self.mark(3, LINK), "metal", 630, .35, .10
        yield self.mark(4, GRIP), "bite", 278, .63, 0
        yield self.mark(4, STOP), "thud", 181, .42, 0
