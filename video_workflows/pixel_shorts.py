"""Pixel-art treatments for short, part-by-part mechanism reveals."""

import math
import random

from PIL import Image, ImageDraw

from layout import font
from pixel_scene import COLORS, GOLD, MINT, PAPER, PixelScene, Projector, SIZE, TAU, cis, dot

BACKGROUND = "#0e172a"
PLATE = "#15233b"
RULE = "#314866"
PENCIL = "#aec0d7"
STEEL = "#7790ad"
EDGE = "#bdcde0"
MONO = "consolab.ttf"


def plate(seed):
    canvas = Image.new("RGB", SIZE, BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    for y in range(130, 450):
        light = max(0, 1 - abs(y - 278) / 165)
        draw.line((0, y, 359, y), fill=(14 + round(light * 9), 23 + round(light * 13), 42 + round(light * 21)))
    for y in range(142, 443, 12):
        for x in range(18, 350, 12):
            draw.point((x, y), fill=RULE if (x + y) % 4 == 0 else "#263952")
    dots = random.Random(seed)
    for _ in range(164):
        x, y = dots.randrange(19, 344), dots.randrange(145, 440)
        draw.point((x, y), fill=dots.choice(("#1d2d46", "#253951", "#0d192c")))
    return canvas


def rect(draw, p, bounds, color, outline=None, radius=4, width=1):
    x0, y0, x1, y1 = bounds
    draw.rounded_rectangle((*p.point(complex(x0, y0)), *p.point(complex(x1, y1))), radius=radius,
                           fill=color, outline=outline, width=width)


def poly(draw, p, points, color, outline=None):
    draw.polygon(p.path([complex(x, y) for x, y in points]), fill=color, outline=outline)


def ruler(draw, start, end, color):
    x, y = start
    right, _ = end
    draw.line([start, end], fill=color, width=1)
    draw.line([(x + 5, y - 3), (x, y), (x + 5, y + 3)], fill=color)
    draw.line([(right - 5, y - 3), (right, y), (right - 5, y + 3)], fill=color)


def tag(draw, start, elbow, end, title, color):
    start = tuple(start)
    draw.line([start, elbow, end], fill=color)
    x, y = end
    face = font(MONO, 11)
    right = x + round(face.getlength(title)) + 6
    draw.rectangle((x - 2, y - 7, right, y + 8), fill=BACKGROUND)
    draw.text((x + 1, y), title, font=face, fill=color, anchor="lm")
    dot(draw, start, 1, color)


class Yoke:
    def draw(self, canvas, scale, turns, time, highlight, beat):
        draw = ImageDraw.Draw(canvas)
        p = Projector(scale, 0, (176, 275))
        angle = turns * TAU
        pin = 42 * cis(angle)
        x = pin.real
        rect(draw, p, (-126, -82, 132, 145), "#0a1323", radius=13)
        rect(draw, p, (-131, -90, 126, 137), "#24344c", "#657593", 13, 2)
        rect(draw, p, (-125, -84, 120, 131), "#1c2940", "#425879", 9)
        for cx in (-113, 108):
            for cy in (-72, 118):
                screw = p.point(complex(cx, cy))
                dot(draw, screw, max(2, round(3.8 * scale)), "#0b1725")
                draw.line((screw[0] - 2, screw[1] + 1, screw[0] + 2, screw[1] - 1), fill=STEEL)

        center = p.point(0j)
        dot(draw, p.point(3 + 4j), round(74 * scale), "#0d1a29")
        dot(draw, center, round(73 * scale), "#405069")
        dot(draw, center, round(69 * scale), "#8d9bb2")
        dot(draw, center, round(64 * scale), "#5f738e")
        dot(draw, center, round(58 * scale), "#4b5d7a")
        for i in range(10):
            a = angle + i * TAU / 10
            draw.line(p.path([61 * cis(a), 68 * cis(a)]), fill="#bdc7d6", width=max(1, round(2 * scale)))
        for i in range(4):
            hole = 26 * cis(angle + .76 + i * TAU / 4)
            dot(draw, p.point(hole), max(2, round(6.9 * scale)), "#30415b")
            dot(draw, p.point(hole - 1j), max(1, round(4.4 * scale)), "#1c2b41")
        for idx in range(40):
            a = idx * TAU / 40
            draw.line(p.path([42 * cis(a - .025), 42 * cis(a + .037)]),
                      fill="#72a2a1" if highlight != 0 else MINT)
        dot(draw, center, round(12 * scale), "#1f2e42")
        dot(draw, center, round(8 * scale), "#9dacc3")
        draw.line(p.path([-6 * cis(angle), 6 * cis(angle)]), fill="#3f526d", width=max(1, round(2.3 * scale)))

        active = "#ffe0a2" if highlight == 1 else "#e7b772"
        for side in (-1, 1):
            rect(draw, p, (x + side * 17 - 5, -59, x + side * 17 + 5, 63), "#1d1c2d", radius=4)
            rect(draw, p, (x + side * 17 - 5, -61, x + side * 17 + 3, 60), "#b58459", active, 3)
        for cy in (-58, 59):
            rect(draw, p, (x - 21, cy - 4, x + 20, cy + 4), "#b58459", active, 3)
        draw.line(p.path([complex(x, 61), complex(x, 101)]), fill="#6b524b", width=round(11 * scale))
        draw.line(p.path([complex(x, 61), complex(x, 101)]), fill=active, width=round(5 * scale))
        dot(draw, p.point(pin), max(3, round(10 * scale)), "#17443e")
        dot(draw, p.point(pin), max(3, round(7 * scale)), MINT)
        dot(draw, p.point(pin - 1 - 2j), max(1, round(2.5 * scale)), "#ebffde")

        rect(draw, p, (-114, 99, 114, 117), "#101b2c", "#667994", 4, 2)
        draw.line(p.path([-109 + 110j, 109 + 110j]), fill="#536986")
        blade = MINT if highlight == 2 else "#89b5b4"
        rect(draw, p, (x - 37, 100, x + 37, 114), "#3c746d", blade, 3)
        for i in range(-4, 5):
            xx = x + i * 7.6
            poly(draw, p, [(xx - 2, 112), (xx + 3, 112), (xx + 1, 121), (xx - 1, 121)], blade, "#243e4b")
        if highlight == 0:
            tag(draw, p.point(pin), (226, 182), (256, 182), "PIN", MINT)
        elif highlight == 1:
            tag(draw, p.point(complex(x + 17, -57)), (229, 173), (252, 173), "SLOT", GOLD)
        else:
            ruler(draw, p.point(-76 + 128j), p.point(76 + 128j), MINT)


def teeth(draw, p, y, step, half, slide, tint, edge):
    for i in range(-half, half + 1):
        x = step * i + slide
        poly(draw, p, [(x - .42 * step, y + .91 * step), (x - .27 * step, y + .09 * step),
                       (x - .15 * step, y), (x + .15 * step, y), (x + .27 * step, y + .09 * step),
                       (x + .42 * step, y + .91 * step)], tint, edge)
        draw.line(p.path([complex(x - .14 * step, y + 3), complex(x - .23 * step, y + .69 * step)]), fill=edge)


class ShearingClipper:
    def __init__(self):
        rng = random.Random(25)
        self.texture = [(rng.uniform(-1, 1), rng.random()) for _ in range(82)]

    def draw(self, canvas, scale, turns, time, highlight, beat):
        if beat["view"] == "tool":
            self.tool(canvas, scale, turns)
            return
        draw = ImageDraw.Draw(canvas)
        p = Projector(scale, 0, (173, 300))
        angle = turns * TAU
        stroke = math.cos(angle)
        fixed, edge = ("#7991ad", "#c2d3e1") if highlight != 0 else ("#9eaec7", "#e4eff5")
        moving = MINT if highlight == 1 else "#76baa9"
        rect(draw, p, (-135, -34, 135, 90), "#0b182c", radius=13)
        rect(draw, p, (-139, 13, 139, 80), "#304763", "#728da8", 11, 2)
        rect(draw, p, (-132, 16, 132, 62), fixed, edge, 6)
        teeth(draw, p, -55, 32, 4, 0, fixed, edge)
        draw.line(p.path([-128 + 59j, 128 + 59j]), fill="#192e48", width=2)
        for x in (-108, 108):
            dot(draw, p.point(complex(x, 49)), round(8 * scale), "#39516c")
            dot(draw, p.point(complex(x, 47)), round(5 * scale), EDGE)
            draw.line(p.path([complex(x - 3, 47), complex(x + 3, 47)]), fill=PLATE)

        shave = beat.get("shear", False)
        shear_progress = (turns % 1 - .75) / .20
        after = min(1, max(0, shear_progress)) if shave else 0
        for i in range(-3, 4) if shave else ():
            x = 32 * i + 16
            cut = shave and shear_progress >= 0 and i in (-2, 0, 2)
            tint = GOLD if i in (-2, 0, 2) else "#9b796c"
            if cut:
                dx = (5 + 6 * abs(i)) * after
                dy = (32 + 4 * abs(i)) * after
                draw.line(p.path([complex(x - 5 + dx, -110 - dy), complex(x + 1 + dx, -80 - dy / 2),
                                  complex(x + dx, -43 - dy)]), fill=tint, width=2 if i else 3)
                draw.line(p.path([complex(x, -22), complex(x - 2, 7)]), fill=tint, width=2)
            else:
                draw.line(p.path([complex(x - 10, -112), complex(x + 1, -74), complex(x, -33),
                                  complex(x - 2, 7)]), fill=tint, width=2 if i else 3)

        slide = 8 + 15 * stroke
        teeth(draw, p, -32, 32, 3, slide, moving, "#d2f6df")
        rect(draw, p, (slide - 110, -6, slide + 110, 32), "#357876", moving, 6, 2)
        for part in (-68, -37, 37, 68):
            draw.line(p.path([complex(slide + part, 8), complex(slide + part + 9, 8)]), fill="#a2ded0")
        rect(draw, p, (slide - 29, 34, slide + 29, 48), "#3d536e", "#aac4db", 4)
        for x, y in self.texture:
            draw.point(p.point(complex(x * 126, 55 + y * 15)), fill="#6f88a4")

        if shave and 0 <= shear_progress < .23:
            for x in (-48, 16, 80):
                point = p.point(complex(x, -33))
                reach = round(5 + 17 * shear_progress)
                for dx, dy in ((1, 0), (-1, -1), (1, -1), (0, -1)):
                    draw.line((point[0] + 2 * dx, point[1] + 2 * dy, point[0] + reach * dx, point[1] + reach * dy), fill="#fff5b8")
        if highlight == 0:
            tag(draw, p.point(-107 + 49j), (60, 400), (69, 400), "FIXED COMB", EDGE)
        elif highlight == 1:
            ruler(draw, p.point(-67 + 94j), p.point(67 + 94j), MINT)
            tag(draw, p.point(complex(slide + 54, 23)), (267, 400), (205, 400), "MOVING BLADE", MINT)

    def tool(self, canvas, scale, turns):
        draw = ImageDraw.Draw(canvas)
        p = Projector(scale, -.31, (174, 299))
        outline = [(-64, -71), (-51, 94), (-25, 120), (27, 120), (49, 96), (64, -71), (48, -99), (-49, -99)]
        poly(draw, p, [(x + 6, y + 8) for x, y in outline], "#0b1525")
        poly(draw, p, outline, "#302d3c", "#ba9979")
        poly(draw, p, [(-60, -70), (-45, 87), (-22, 110), (21, 110), (42, 89), (57, -70), (46, -95), (-46, -95)],
             "#b26d56", "#e3ad83")
        poly(draw, p, [(-48, -62), (-35, 79), (-19, 97), (19, 97), (33, 79), (46, -62), (36, -79), (-36, -79)],
             "#26354b", "#535e72")
        for y in range(43, 86, 4):
            a = 30 - (y - 42) / 3
            draw.line(p.path([complex(-a, y), complex(a, y)]), fill="#51657d")
        poly(draw, p, [(-13, -44), (14, -44), (14, -3), (-13, -3)], "#121b2b", "#76859a")
        poly(draw, p, [(-6, -33), (7, -33), (7, -18), (-6, -18)], MINT, "#afecd4")
        draw.line(p.path([-52 - 89j, 50 - 89j]), fill=EDGE, width=4)
        teeth(draw, p, -113, 12, 4, 0, STEEL, EDGE)
        teeth(draw, p, -106, 12, 3, 1.5 + 5 * math.cos(turns * TAU), "#598f88", MINT)


class PixelShort(PixelScene):
    def __init__(self, config, platform, channel):
        super().__init__(config, platform, channel or "The Motion LAB")
        self.base = plate(config["seed"])
        if config["mechanism"] == "cam":
            self.mechanism = Yoke()
        elif config["mechanism"] == "clipper":
            self.mechanism = ShearingClipper()

    def draw_overlay(self, canvas, state, time, spoken):
        area = self.area
        draw = ImageDraw.Draw(canvas)
        beat = state.beat
        active = beat.get("highlight")
        accent = beat.get("color") or (COLORS[active] if active is not None else MINT)
        x, right = area.left + 3, area.right - 3
        width = right - x
        top = area.top + 6
        draw.rectangle((0, 0, 359, top + 82), fill=BACKGROUND)
        draw.rectangle((x, top + 1, x + 4, top + 9), fill=MINT)
        area.text(draw, (x + 10, top), self.channel.upper(), 11, MINT, face=MONO)
        draw.line((x, top + 17, right, top + 17), fill=RULE)
        for i, line in enumerate(self.config["title"]):
            area.text(draw, (x, top + 24 + 27 * i), line, 28, PAPER if i == 0 else GOLD,
                      face=MONO, limit=width)

        panel = min(452, area.bottom - 82)
        draw.rectangle((0, panel, 359, 639), fill=BACKGROUND)
        draw.line((x, panel, right, panel), fill=RULE)
        draw.line((x, panel, x + 28, panel), fill=accent, width=2)
        area.text(draw, (x, panel + 8), beat["heading"], 20, accent, face="bahnschrift.ttf", limit=width)
        if spoken is None:
            area.text(draw, (x, panel + 33), beat["copy"], 13, PAPER, face="segoeuib.ttf", limit=width)
        elif spoken[0]:
            area.highlighted(draw, (x, panel + 31), *spoken, 13, width, align="left", accent=accent)

        cells = self.config["track"]
        step = width // len(cells)
        for i, cell in enumerate(cells):
            left = x + i * step
            selected = i == active
            fill = accent if selected else PLATE
            draw.rounded_rectangle((left, panel + 58, left + step - 4, panel + 73), radius=2, fill=fill)
            area.text(draw, (left + (step - 4) // 2, panel + 62), cell, 10, BACKGROUND if selected else PENCIL,
                      anchor="mt", face=MONO, limit=step - 8)
