"""Geometry and animation for scan, touchscreen and survival storyboards."""

import math
import random

import moderngl as gl
import numpy as np
from PIL import ImageDraw

from mini3d import Stage, sphere_point, surface


def ease(p):
    p = min(1, max(0, p))
    return p * p * (3 - 2 * p)


def head_point(v, u):
    x, y, z = sphere_point(v, u)
    front = max(z, 0) ** 4

    def shape(cx, cy, sx, sy):
        return math.exp(-((x - cx) / sx)**2 - ((y - cy) / sy)**2)

    brow = shape(abs(x) - .32, 0.24, .19, .075) * .16
    socket = shape(abs(x) - .36, .105, .20, .11) * .15
    lid = (shape(abs(x) - .36, .094, .139, .047) - .52 * shape(abs(x) - .36, .085, .132, .018)) * .115
    nose = shape(0, -.10, .18, .27) * .32 + shape(0, -.20, .22, .105) * .18
    cheek = shape(abs(x) - .52, -.20, .22, .24) * .14
    mouth = shape(0, -.40, .42, .085) * .14 - shape(0, -.431, .36, .022) * .058
    chin = shape(0, -.68, .43, .17) * .24
    taper = 1 - .12 * max(0, -y) + .095 * shape(0, -.50, 1, .29)
    return x * .83 * taper, y * 1.13, z * .77 + front * (brow - socket + lid + nose + cheek + mouth + chin)


def vase_point(v, u):
    angle = u * math.tau
    radius = .40 + .39 * math.exp(-((v - .69) / .32)**2) - .19 * math.exp(-((v - .20) / .12)**2)
    radius *= 1 + .045 * math.cos(angle * 11)
    return radius * math.sin(angle), 1.02 - 2.14 * v, radius * math.cos(angle)


class Scan:
    def __init__(self, size, config):
        self.stage = Stage(size)
        self.subject = config["subject"]
        point = head_point if self.subject == "head" else vase_point
        points, normals, triangles, _ = surface(70, 100, point)
        self.skin = self.stage.mesh(points, -normals, triangles)
        points, normals, _, wires = surface(33, 50, point)
        self.wire = self.stage.mesh(points - normals * .018, -normals, wires)
        self.dots = self.stage.mesh(points[::2] - normals[::2] * .024, -normals[::2])

    def draw(self, beat, p, time):
        state = beat["view"]
        angle = math.radians(beat.get("angle", -17)) + .25 * (p - .5)
        s = self.stage
        s.begin((5.7 * math.sin(angle), 1.12, 5.7 * math.cos(angle)), (.12, -.06, 0),
                4.12, "#050910", "#162a38", (-.65, .72, .55))
        if self.subject == "head":
            s.draw("sphere", (-.10, -1.34, -.22), (.41, .50, .42), "#253b4b")
            s.draw("sphere", (-.10, -1.70, -.19), (.97, .30, .48), "#203648")
            for side in (-1, 1):
                s.draw("sphere", (-.10 + side * .78, -.09, -.03), (.13, .29, .12), "#334d60")
        base = {"light": "#263b50", "dots": "#292e3f", "depth": "#43d5d0", "mesh": "#0f1b26", "done": "#345164"}
        origin = (-.10, .04, 0)
        s.draw(self.skin, origin, (1, 1, 1), base[state], mode=int(state == "depth"), shine=.55)
        if state in ("dots", "done"):
            s.draw(self.dots, origin, (1, 1, 1), "#ffac6b" if state == "dots" else "#7be2d7",
                   primitive=gl.POINTS, mode=3, point_size=3.8 if state == "dots" else 2.4)
        if state == "mesh":
            s.draw(self.wire, origin, (1, 1, 1), "#74c1d0", primitive=gl.LINES, mode=2)
        if state in ("light", "dots"):
            x = 1.10 + .10 * ease(p)
            s.draw("box", (x, -.36, .57), (.15, .50, .073), "#546881", angle=-.36)
            s.draw("box", (x, -.36, .65), (.12, .43, .01), "#152835", angle=-.36)
            s.draw("sphere", (x -.04, .01, .68), (.035, .035, .026), "#ffa45d", mode=2)
        return s.image()


class Touch:
    def __init__(self, size, config):
        self.s = Stage(size)
        self.arc = {}
        for rows in (3, 5):
            coordinates = []
            for col in range(-rows // 2 + 1, rows // 2 + 1):
                for segment in range(24):
                    for i in (segment, segment + 1):
                        a = math.pi * i / 24
                        coordinates.append((.23 * math.cos(a), .34 * math.sin(a), .11 * col))
            self.arc[rows] = self.s.mesh(coordinates, [(0, 1, 0)] * len(coordinates))

    def contact(self, x, z, height, material, phone=False):
        s = self.s
        if material == "water":
            for dx, dz, radius in ((0, 0, .24), (.28, .14, .12), (-.24, .21, .09)):
                coords = (x + dx, z + dz, height) if phone else (x + dx, height, z + dz)
                size = (radius, radius * .62, radius * .65)
                s.draw("sphere", coords, size, "#427eaa", shine=1.4)
        elif material == "pen":
            s.draw("cone", (x, height+.27, z), (.13, .24, .13), "#b6a16b", pitch=math.pi, shine=.65)
            s.draw("cylinder", (x, height + .81, z), (.17, .36, .17), "#435477", shine=.75)
        elif material != "none":
            color = "#bf7e65" if material == "finger" else "#647aa0"
            if phone:
                s.draw("sphere", (x + .21, z - .43, height + .10), (.24, .72, .19), color, angle=.06, pitch=-.26, shine=.48)
                s.draw("sphere", (x, z, height + .04), (.23, .285, .18), color, shine=.48)
            else:
                s.draw("sphere", (x + .15, height + .38, z + .44), (.23, .65, .23), color, angle=.30, pitch=.68, shine=.62)

    def draw(self, beat, p, time):
        s = self.s
        view = beat["view"]
        contact = beat.get("contact", "finger")
        col, row = beat.get("cell", [0, 0])
        x, z = col * .36, row * .34
        hit = ease((p - .08) / .40)
        power = (.04 if contact in ("pen", "none") else .24 if contact == "glove" else 1) * hit
        if view == "phone":
            s.begin((2.9 - .8*p, 2.6, 7.4), (0, .03, 0), 4.16, "#080d17", "#243445")
            s.draw("box", (0, 0, 0), (.77, 1.31, .095), "#7b8ca6", shine=.66)
            s.draw("box", (0, 0, .107), (.70, 1.23, .018), "#182e47", shine=.95)
            for i in range(12):
                xp = (i % 3 - 1) * .39
                yp = .73 - (i // 3) * .43
                color = ("#477b98", "#447078", "#875b75", "#6976a2")[i % 4]
                s.draw("box", (xp, yp, .139), (.108, .108, .009), color, shine=.46)
            s.draw("box", (0, -.98, .14), (.22, .032, .009), "#57989c", mode=2)
            self.contact(x, z, .20 + .59 * (1-hit), contact, phone=True)
        else:
            eye = (1.15, 5.8, 3.3) if view == "response" else (2.5 - .5*p, 3.1 if view == "grid" else 1.54, 4.7)
            s.begin(eye, (0, .19, 0), 3.63, "#080d16", "#1b3446")
            s.draw("box", (0, -.19, 0), (1.22, .082, 1.19), "#4b6d82", shine=.65)
            s.draw("box", (0, -.31, 0), (1.27, .039, 1.23), "#c0a970", shine=.23)
            s.draw("box", (0, -.43, 0), (1.28, .069, 1.25), "#2e465e", shine=.36)
            for cz in range(-3, 4):
                s.draw("box", (0, -.110, cz*.34), (1.18, .012, .018), "#9f9477", shine=.23)
                for cx in range(-3, 4):
                    distance = math.hypot(cx - col, cz - row)
                    level = power * math.exp(-distance * (1.1 if contact == "water" else 1.66))
                    color = "#f3cd78" if level > .47 else "#8dd2c3" if level > .16 else "#61788e"
                    s.draw("box", (cx*.36, -.083, cz*.34), (.138, .018, .126), color, shine=.48)
                    if view == "field" and (abs(cz - row) <= 1 or cz == -2):
                        s.draw(self.arc[5 if level > .35 else 3], (cx*.36, -.058, cz*.34), (.73, .48 + level, .58),
                               "#ffcb6e" if level > .35 else "#687f83", primitive=gl.LINES, mode=2, fade=.86)
            if view != "response" or contact == "water":
                self.contact(x, z, .07 + .83 * (1 - hit), contact)
        image = s.image()
        if view == "response":
            draw = ImageDraw.Draw(image)
            cx, cy = s.project((col*.36, -.058, row*.34))
            if power > .08:
                radius = 10 + 8 * math.sin(p*14)**2
                draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), outline="#fff0ae", width=2)
            draw.line((80, 691, 460, 691), fill="#313f4e", width=2)
            for i in range(-3, 4):
                level = power * math.exp(-abs(i-col) * (1.0 if contact == "water" else 1.7))
                x0 = 100 + (i+3)*51
                h = 7 + 53 * level
                draw.rounded_rectangle((x0, 690-h, x0+24, 689), radius=3, fill="#e2bc6f" if i == col else "#468d8c")
        return image


SURVIVAL = {
    "snow": ("#122740", "#7590b0", "#9cb8ca", "#496580", "#324b61"),
    "storm": ("#101c32", "#4d6e84", "#5a7281", "#35555f", "#243a47"),
    "warm": ("#3a2737", "#c88056", "#7a5445", "#986449", "#513b45"),
    "thermal": ("#241932", "#45456b", "#313454", "#664578", "#40375c"),
}


def draw_character(image, position, size, coat, time, walk=False, thermal=False, expression="smile",
                   headwear="hood", signal=0, shadow=True):
    draw = ImageDraw.Draw(image)
    ox, oy = position
    outline = "#202739" if not thermal else "#49294b"
    skin = "#f0d2ac" if not thermal else "#ffd378"
    if thermal:
        coat = "#e47655"

    def rect(x0, y0, x1, y1):
        return (ox+x0*size, oy+y0*size, ox+x1*size, oy+y1*size)

    def segment(x0, y0, x1, y1, color, width):
        draw.line(rect(x0, y0, x1, y1), fill=color, width=max(2, round(size * width)))

    foot = math.sin(time * 13) * .18 if walk else 0
    shade = "#405166" if not thermal else "#413558"
    if shadow:
        draw.ellipse(rect(-.51, -.075, .55, .14), fill=shade)
    for side in (-1, 1):
        segment(.14*side, -.52, .19*side + foot*side, -.01, outline, .15)
        segment(.19*side + foot*side, -.035, .19*side + foot*side + .12, -.035, outline, .14)
    draw.rounded_rectangle(rect(-.34, -1.11, .34, -.41), radius=round(size*.18), fill=coat, outline=outline, width=max(2, round(size*.043)))
    for side in (-1, 1):
        raise_arm = signal if side == 1 else 0
        hand_x = (.39+.06*foot)*side + .13*raise_arm
        hand_y = -.57 - (.69 + .04*math.sin(time*12))*raise_arm
        segment(.24*side, -.95, hand_x, hand_y, outline, .155)
        segment(.24*side, -.95, hand_x, hand_y-.03, coat, .11)
        draw.ellipse(rect(hand_x-.07, hand_y-.09, hand_x+.07, hand_y+.08), fill=skin, outline=outline, width=2)
    y = -.018 * math.sin(time * 7)
    if headwear == "cap":
        draw.ellipse(rect(-.27, -1.56+y, .27, -.985+y), fill=skin, outline=outline, width=2)
        draw.chord(rect(-.30, -1.66+y, .30, -1.17+y), 180, 360, fill=coat, outline=outline, width=max(2, round(size*.031)))
        draw.rounded_rectangle(rect(-.22,-1.46+y,.38,-1.40+y),radius=max(2,round(size*.028)),fill=outline)
    else:
        draw.ellipse(rect(-.35, -1.65+y, .35, -.96+y), fill=coat, outline=outline, width=max(2, round(size*.042)))
        draw.ellipse(rect(-.255, -1.48+y, .255, -1.013+y), fill=skin, outline=outline, width=2)
    for x in (-.10, .10):
        draw.ellipse(rect(x-.023, -1.30+y, x+.023, -1.24+y), fill=outline)
    if expression == "worried":
        draw.arc(rect(-.07, -1.16+y, .07, -1.08+y), 180, 360, fill=outline, width=2)
    elif expression == "quiet":
        segment(-.06, -1.15+y, .06, -1.15+y, outline, .015)
    else:
        draw.arc(rect(-.09, -1.21+y, .09, -1.12+y), 0, 170, fill=outline, width=2)


class Survival:
    def __init__(self, size, config):
        self.s = Stage(size)
        self.weather = config["weather"]
        self.cast = config["cast"]
        self.prop = config.get("prop", "seedlings")
        rng = random.Random(config.get("seed", 16))
        self.flakes = [(rng.random(), rng.random(), rng.uniform(.4, 1.28)) for _ in range(135)]
        self.trees = [(rng.choice((-1, 1)) * rng.uniform(1.45, 5.8), rng.uniform(-7.8, 1), rng.uniform(.57, 1.3))
                      for _ in range(19)]

    def draw(self, beat, p, time):
        s = self.s
        view = beat["view"]
        outside = view in ("outside", "door")
        dark, glow, floor, wall, trim = SURVIVAL[self.weather if outside else "thermal" if view == "thermal" else "warm"]
        eye = (4.6 - .85*p, 2.95, 7.6) if view == "outside" else (1.8 - .32*p, 2.22, 7.1)
        focus = (0, 1.32, -.1) if outside else (-.25, 1.25, .0)
        s.begin(eye, focus, 6.1 if view == "outside" else 4.44, dark, glow,
                (-.70, .65, .44) if outside else (-.4, .73, .84))
        s.draw("box", (0, -.155, -.95), (18, .14, 20), floor, shine=.18)
        if outside:
            for x, z, height in self.trees:
                s.draw("cylinder", (x, height*.37, z), (.08*height, height*.40, .08*height), trim, shine=.05)
                for level in (0, 1, 2):
                    radius = (.59 - .13*level) * height
                    s.draw("cone", (x, height*(.80 + .39*level), z), (radius, .52*height, radius), wall, shine=.12)
                    if self.weather == "snow":
                        s.draw("cone", (x, height*(.93 + .39*level), z), (radius*.77, .40*height, radius*.77), "#becedc", shine=.08)
            s.draw("box", (0, .78, -.62), (1.27, .80, .75), wall)
            s.draw("box", (0, 1.68, -.60), (1.37, .10, .88), trim, pitch=.12)
            if self.weather == "snow":
                s.draw("box", (0, 1.81, -.60), (1.34, .045, .85), "#bccdd8", pitch=.12)
            s.draw("box", (.34, .61, .148), (.34, .62, .041), trim)
            s.draw("box", (.34, .61, .199), (.28, .54, .022), "#586e85")
            s.draw("box", (.43, .58, .23), (.026, .040, .023), "#ffbf76", mode=2)
            s.draw("box", (-.62, .99, .15), (.28, .23, .044), trim)
            s.draw("box", (-.62, .99, .201), (.23, .175, .02), "#e7aa68", mode=2)
            for x in (-.74, -.51):
                s.draw("box", (x, 1.02, .227), (.009, .16, .016), "#725c5c", mode=2)
        else:
            s.draw("box", (0, 1.31, -1.05), (2.36, 1.40, .12), wall)
            s.draw("box", (-2.15, 1.30, -0.28), (.12, 1.40, .83), trim)
            for j in range(11):
                s.draw("box", ((j-5)*.46, 1.31, -.913), (.013, 1.4, .016), trim)
            s.draw("box", (.90, 1.31, -.88), (.62, .49, .052), trim)
            s.draw("box", (.90, 1.31, -.82), (.55, .41, .026), "#e2a16b" if view != "thermal" else "#f37d5b", mode=2)
            for dy in (-.20, .08):
                s.draw("box", (.9, 1.31 + dy, -.79), (.56, .013, .02), trim)
            s.draw("box", (-.77, .56, -.30), (.64, .066, .30), trim)
            for x in (-1.27, -.24):
                s.draw("box", (x, .26, -.30), (.044, .24, .22), trim)
            if self.prop == "radio":
                s.draw("box", (-.77, .79, -.28), (.29, .19, .15), "#4a706a")
                s.draw("box", (-.82, .81, -.121), (.16, .095, .013), "#283f46")
                for i in range(4):
                    s.draw("box", (-.82, .748+.039*i, -.103), (.125, .006, .006), "#b0ae8f")
                s.draw("sphere", (-.55, .83, -.109), (.026, .026, .020),
                       "#f8d582" if beat.get("powered") else "#88653c", mode=2)
                s.draw("cylinder", (-.96, 1.19, -.27), (.016, .33, .016), "#b4b39c", pitch=.14)
            else:
                for i in range(3):
                    x = .46 + i * .33
                    color = ("#8bc79d" if i % 2 else "#66a97b") if view != "thermal" else "#ffd361"
                    s.draw("cylinder", (x, .14, .28), (.12, .12, .12), "#7c4e4f")
                    for offset in (-.075, 0, .075):
                        s.draw("sphere", (x+offset, .29+abs(offset), .28), (.067, .16, .064), color, pitch=offset*6)
        image = s.image()
        actors = beat.get("actors", [0, 1] if not outside else [0])
        for i in actors:
            x = -.67 + .97*i + (.57 * ease(p) if outside else 0)
            if not outside and self.prop == "radio":
                x += .72 - .19*i
            xy = s.project((x, 0, 1.02 + i * .31))
            top = s.project((x, 1, 1.02 + i * .31))
            draw_character(image, xy, math.dist(xy, top) * .71, self.cast[i], time, outside, view == "thermal")
        if outside:
            draw = ImageDraw.Draw(image)
            w, h = image.size
            for x, y, scale in self.flakes:
                px = ((x + time*.035*scale) % 1)*w
                py = ((y + time*.097*scale) % 1)*h
                color = ("#819aac" if scale < .85 else "#c0d0db") if self.weather == "snow" else "#607c93"
                draw.line((px, py, px+scale*(2 if self.weather == "snow" else 4.5), py+scale*(1 if self.weather == "snow" else 8)),
                          fill=color, width=1 if scale < .95 else 2)
        return image
