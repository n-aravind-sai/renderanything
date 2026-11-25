"""Rainforest sets and cutout staging for the Amazon survival episode."""

import math
import random

from PIL import ImageDraw

from mini3d import Stage
from scenes3d import draw_character, ease


# Initial eye, final eye, focus, and vertical field of view for each shot.
CAMERAS = {
    "trail": ((2.55, 2.75, 7.0), (1.8, 2.46, 6.5), (0, 1.10, -.55), 4.65),
    "pause": ((.3, 1.85, 5.6), (-.35, 1.86, 5.3), (-.24, .97, .95), 3.25),
    "creek": ((2.95, 4.3, 7.0), (2.52, 3.9, 6.55), (0, .60, -.74), 5.75),
    "shelter": ((4.0, 2.65, 7.1), (2.7, 2.34, 6.2), (0, 1.04, .0), 4.5),
    "water": ((1.3, 1.85, 4.9), (.48, 1.77, 4.95), (.15, .9, .25), 2.55),
    "signal": ((.32, 1.48, 5.18), (-.17, 1.42, 5.06), (.13, .94, .22), 2.35),
    "night": ((-.96, 2.4, 6.8), (-.58, 2.3, 6.5), (0, 1.02, -.13), 4.05),
    "rescue": ((-.6, 2.48, 6.1), (-.95, 2.6, 6.55), (0, 1.13, .2), 4.35),
}

COLORS = {
    "storm": ("#081d22", "#4d8c7a", "#394840", "#335240", "#476e49"),
    "night": ("#08152a", "#416685", "#253643", "#284651", "#365257"),
    "dawn": ("#30524d", "#f9cb83", "#627453", "#6a814c", "#8d9c50"),
}


def sheet(stage, points, normal=(0, 1, 0)):
    return stage.mesh(points, [normal] * len(points))


class Rainforest:
    def __init__(self, size, config):
        self.s = Stage(size)
        self.cast = config["cast"]
        self.size = size
        rng = random.Random(config["seed"])
        self.trees = [(side * rng.uniform(1.6, 6.0), -14.0 + row * 1.75 + rng.random(),
                       rng.uniform(.16, .43), rng.uniform(3.2, 5.7))
                      for row in range(10) for side in (-1, 1)]
        self.trees.extend([(-2.08, .5, .32, 4.6), (2.03, -.8, .39, 5.4), (-1.88, -3.6, .46, 4.9)])
        self.plants = [(side * rng.uniform(1.14, 3.2), rng.uniform(-9.5, 2.7), rng.uniform(.32, .75), rng.random()*math.tau)
                       for side in (-1, 1) for _ in range(10)]
        self.stones = [(rng.uniform(-5, 5), rng.uniform(-8, 2), rng.uniform(.10, .32)) for _ in range(22)]
        self.rain = [(rng.random(), rng.random(), rng.uniform(.42, 1.08)) for _ in range(150)]
        self.flow = [(rng.uniform(-6, 6), rng.uniform(-4.5, -.65), rng.uniform(.13, .65)) for _ in range(32)]
        self.leaf = sheet(self.s, [(0, 0, 0), (-.39, .29, .46), (0, .13, 1),
                                   (0, 0, 0), (0, .13, 1), (.39, .29, .46)])
        path = []
        for z in range(-15, 6):
            a, b = .7 * math.sin(z*.38), .7 * math.sin((z+1)*.38)
            w0, w1 = .61 + .10*math.cos(z), .61 + .10*math.cos(z+1)
            p, q, r, d = (a-w0,.005,z), (a+w0,.005,z), (b+w1,.005,z+1), (b-w1,.005,z+1)
            path.extend((p, q, r, p, r, d))
        self.path = sheet(self.s, path)
        ridge_front, ridge_back = (0, 2.0, .47), (0, 2.0, -1.82)
        self.tarp = []
        for side in (-1, 1):
            eave_front, eave_back = (side*1.45, .96, .47), (side*1.45, .96, -1.82)
            self.tarp.append(sheet(self.s, [ridge_front, eave_front, eave_back, ridge_front, eave_back, ridge_back],
                                   (side*.58, .82, 0)))

    def forest(self, tones, creek):
        s = self.s
        _, _, ground, bark, leaf = tones
        if creek:
            s.draw("box", (0, -.25, 4.2), (17, .25, 4.75), ground)
            s.draw("box", (0, -.30, -12.4), (17, .30, 7.7), ground)
        else:
            s.draw("box", (0, -.25, -4), (18, .25, 17), ground)
            s.draw(self.path, (0, 0, 0), (1, 1, 1), "#847455" if tones == COLORS["dawn"] else "#615949", shine=.6)
        for x, z, width, height in self.trees:
            if creek and -4.9 < z < -.5:
                continue
            far = z < -6
            trunk = "#4c776d" if far else bark
            s.draw("cylinder", (x, height*.46, z), (width, height*.52, width), trunk, shine=.18)
            s.draw("sphere", (x-.12, height-.17, z), (1.34, .65, 1.29), "#3c7266" if far else leaf)
            s.draw("sphere", (x+.53, height+.19, z-.5), (1.25, .49, 1.34), leaf, shine=.21)
            if not far:
                s.draw("cone", (x, .35, z), (width*2.15, .41, width*1.76), trunk, shine=.05)
                for side in (-1, 1):
                    s.draw("cylinder", (x+side*.54, height*.62, z+.31), (.023, height*.29, .027), "#537842", pitch=.11*side)
        for x, z, height, angle in self.plants:
            if creek and -5 < z < -.5:
                continue
            for j in range(4):
                s.draw(self.leaf, (x, height*.46, z), (.43, height, height), leaf if j % 2 else "#63904e",
                       angle=angle+j*math.tau/4, pitch=-.51, shine=.4)
        for x, z, size in self.stones:
            if not creek or not -5 < z < -.5:
                s.draw("sphere", (x, .033, z), (size, size*.34, size*.69), "#526254", shine=.5)

    def river(self, time):
        s = self.s
        s.draw("box", (0, -.22, -2.62), (16, .13, 2.31), "#3d7c78", shine=1.35)
        for x, z, length in self.flow:
            flow_x = (x + 2.55*time + 7) % 14 - 7
            s.draw("sphere", (flow_x, -.08, z), (length, .009, .025), "#a0c9bf" if length > .41 else "#579990",
                   angle=.08*math.sin(time*2+z), shine=.4)
        for x, z, radius in ((1.31, -.85, .44), (-1.25, -1.72, .37), (-.55, -3.32, .5)):
            s.draw("sphere", (x, -.06, z), (radius, radius*.51, radius*.68), "#677874", shine=.6)

    def camp(self, night):
        s = self.s
        for z in (.47, -1.82):
            s.draw("cylinder", (0, .99, z), (.040, 1.03, .040), "#b09064", shine=.22)
        for side, panel in enumerate(self.tarp):
            colors = ("#be803f", "#e1a557") if not night else ("#865746", "#a26944")
            s.draw(panel, (0, 0, 0), (1, 1, 1), colors[side], shine=.54)
            x = -1.44 if side == 0 else 1.44
            s.draw("cylinder", (x, .46, .47), (.021, .5, .021), "#ad966d", pitch=.24 if side == 0 else -.24)
        s.draw("box", (.55, .055, -.76), (.51, .039, .41), "#596d57")

    def gear(self, view):
        s = self.s
        s.draw("cylinder", (.1, .24, .15), (.79, .26, .62), "#755b43", shine=.25)
        s.draw("cylinder", (.1, .497, .15), (.78, .012, .61), "#b39968", shine=.12)
        s.draw("box", (-.58, .78, -.15), (.29, .28, .18), "#7a8651", angle=-.23)
        s.draw("box", (-.58, .86, .027), (.25, .074, .032), "#a3a665", angle=-.23)
        if view == "water":
            s.draw("cylinder", (.27, .84, .30), (.18, .34, .18), "#488eac", shine=.9)
            s.draw("cylinder", (.27, .86, .30), (.183, .14, .183), "#bad4c3", shine=.33)
            s.draw("cylinder", (.27, 1.19, .30), (.143, .047, .143), "#72a4b7", shine=.64)
            s.draw("cylinder", (.27, 1.26, .30), (.115, .054, .115), "#284455")
        else:
            s.draw("box", (.27, .92, .19), (.228, .41, .103), "#dd863e", shine=.72)
            s.draw("box", (.27, .976, .30), (.175, .215, .020), "#202e39", shine=.2)
            s.draw("box", (.27, .976, .326), (.135, .154, .012), "#4e7772", mode=2)
            s.draw("box", (.28, .661, .31), (.082, .041, .017), "#392e33")
            s.draw("cylinder", (.365, 1.365, .19), (.041, .128, .041), "#33353e", shine=.2)

    def draw(self, beat, progress, time):
        s = self.s
        shot = beat["view"]
        evening = shot == "night"
        tones = COLORS["night" if evening else "dawn" if shot == "rescue" else "storm"]
        eye0, eye1, focus, height = CAMERAS[shot]
        eye = tuple(a + (b-a)*progress for a, b in zip(eye0, eye1))
        s.begin(eye, focus, height, *tones[:2], light=(-.31, .82, .4))
        self.forest(tones, shot == "creek")
        if shot == "creek":
            self.river(time)
        elif shot in ("shelter", "night", "rescue"):
            self.camp(evening)
        elif shot in ("water", "signal"):
            self.gear(shot)

        image = s.image()
        ink = ImageDraw.Draw(image, "RGBA")
        if shot == "rescue":
            for offset, alpha in ((-110, 17), (-31, 24), (128, 15)):
                ink.polygon([(300+offset, 0), (328+offset, 0), (174+offset, 664), (98+offset, 712)],
                            fill=(255, 230, 162, alpha))
        accent = progress * beat["seconds"] - beat.get("accent_after", 0)
        for actor in beat.get("actors", [0]):
            if actor == 0:
                x = -.22 + .48*ease(progress) if shot == "trail" else -.35 if shot != "creek" else -.12
                z = 1.13 - .34*progress if shot == "trail" else 1.28
            else:
                arrival = ease(progress / .72)
                x, z = 1.22 - .74*arrival, .96 + .23*arrival
            feet = s.project((x, 0, z))
            shoulder = s.project((x, 1, z))
            size = math.dist(feet, shoulder)*.87
            expression = "smile" if shot == "rescue" else "worried" if shot in ("trail", "pause", "creek") else "quiet"
            walking = shot == "trail" or (actor == 1 and progress < .72)
            draw_character(image, feet, size, self.cast[actor], time, walk=walking,
                           expression=expression)
            if shot == "pause":
                px, py = feet[0]+size*.25, feet[1]-size*.69
                ink.polygon([(px-size*.29, py), (px+size*.15, py-size*.13), (px+size*.39, py+size*.12),
                             (px-size*.07, py+size*.19)], fill="#e0c996", outline="#484739", width=2)
                ink.line((px-size*.12, py+size*.05, px+size*.17, py+size*.06, px+size*.23, py),
                         fill="#7e7651", width=2)
            elif evening and 0 <= accent < 1.35:
                px, py = feet[0]+size*.24, feet[1]-size*1.33
                ink.ellipse((px-4, py-4, px+4, py+4), fill="#ffe3ac")
                for echo in range(3):
                    phase = accent*.90 - echo*.22
                    if not 0 < phase < 1:
                        continue
                    radius = phase * size*.79
                    ink.arc((px-radius, py-radius, px+radius, py+radius), -52, 52,
                            fill=(237, 213, 149, round(105*(1-radius/(size*.79)))), width=2)
        if shot == "signal":
            px, py = s.project((.27, .977, .344))
            if accent < 0:
                length = 16 + 5*math.sin(time*5)
                ink.arc((px-length, py-length, px+length, py+length), -90, 190, fill="#e5c979", width=4)
            else:
                ink.line((px-18, py+1, px-4, py+15, px+22, py-14), fill="#c4f6a4", width=6)
                for gap in (25, 42, 59):
                    fade = round(116*(1-((accent*1.6+gap/105) % 1)))
                    ink.arc((px-gap, py-gap, px+gap, py+gap), 220, 320, fill=(208, 252, 185, fade), width=2)
        if shot in ("trail", "pause", "creek", "shelter", "night"):
            width, height = self.size
            for x, y, rate in self.rain:
                px = ((x - .045*time*rate) % 1)*width
                py = ((y + .69*time*rate) % 1)*height
                ink.line((px, py, px-3.4*rate, py+17*rate), fill=(183, 226, 225, 44 if evening else 68), width=1)
        return image
