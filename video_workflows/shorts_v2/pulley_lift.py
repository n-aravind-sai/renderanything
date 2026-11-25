"""Animate the same lift with one and then two load-bearing rope strands."""

import math

from lab_test import LabTest, MONO, disc, point_at, screw, travel
from pixel_experiments import arrow, box
from ratchet import AMBER, GLINT, MINT, PAPER, STEEL


UPPER = (190, 196)
UPPER_RADIUS = 22
LOWER_RADIUS = 21
SINGLE_X = UPPER[0] - UPPER_RADIUS
LOAD_X = SINGLE_X - LOWER_RADIUS
ANCHOR_X = LOAD_X - LOWER_RADIUS
PULL_X = UPPER[0] + UPPER_RADIUS
ANCHOR_Y = 174
LOAD_Y = 363
PULL_Y = 247
LIFT_DISTANCE = 40


def gantry(draw):
    for x in (53, 289):
        box(draw, (x - 11, 162, x + 15, 408), "#111f2d", bevel=5)
        box(draw, (x - 11, 159, x + 10, 405), "#334d60", "#536d7f", bevel=5)
        draw.line((x - 4, 171, x - 4, 393), fill="#79929e", width=2)
        draw.line((x + 6, 172, x + 6, 394), fill="#203343", width=3)
    box(draw, (43, 155, 301, 175), "#567083", "#8ba5b0", bevel=4)
    draw.line((49, 158, 294, 158), fill="#9cb2b9")
    draw.line((49, 170, 295, 170), fill="#304b60", width=4)
    box(draw, (36, 404, 306, 426), "#293e51", "#607d8a", bevel=5)
    draw.line((46, 407, 296, 407), fill="#819aa4")
    for center in ((54, 164), (289, 164), (55, 416), (289, 416), (ANCHOR_X, 164), (UPPER[0], 164)):
        screw(draw, center, 3)
    box(draw, (UPPER[0] - 9, 168, UPPER[0] + 9, 198), "#516c81", "#78939e", bevel=4)
    draw.line((ANCHOR_X, 167, ANCHOR_X, ANCHOR_Y - 2), fill=STEEL, width=4)
    disc(draw, (ANCHOR_X, ANCHOR_Y), 3, "#24394a", GLINT)


def sheave(draw, center, radius, angle):
    x, y = center
    disc(draw, (x + 2, y + 4), radius + 2, "#122333")
    disc(draw, center, radius + 2, "#5f7c90", "#9bb6bf")
    disc(draw, center, radius - 2, "#273f52", "#87a3af")
    for spoke in range(4):
        tip = point_at(center, radius - 6, angle + spoke * 90)
        draw.line((center, tip), fill="#5c788d", width=5)
        if spoke == 0:
            disc(draw, tip, 2, MINT)
    disc(draw, center, 7, "#b2c6c9", "#d7e0dc")
    screw(draw, center, 3)


def rope_arc(draw, center, radius, start, end):
    x, y = center
    bounds = (x - radius, y - radius, x + radius, y + radius)
    draw.arc(bounds, start, end, fill="#473a38", width=6)
    draw.arc(bounds, start, end, fill=AMBER, width=3)


def rope_line(draw, x, top, bottom):
    draw.line((x + 1, top, x + 1, bottom), fill="#161e29", width=6)
    draw.line((x, top, x, bottom), fill=AMBER, width=3)
    draw.line((x - 1, top, x - 1, bottom), fill="#fee0a4")


class PulleyShort(LabTest):
    def __init__(self, story, narration):
        super().__init__(story, narration)
        self.share = self.on("two strands")
        self.replay = self.on("half the pull")
        self.distance = self.on("twice as far")
        self.lift_end = self.replay + 4.45

    def camera(self, time):
        push = travel(time, self.starts[1], self.starts[1] + .62)
        release = travel(time, self.starts[2] - 1.47, self.starts[2] - .12)
        return (177, 250), push * (1 - release), 1.50

    def lift_at(self, time):
        if time < self.starts[2]:
            lift = travel(time, -.07, 2.56)
            reset = travel(time, self.starts[2] - 1.50, self.starts[2] - .04)
            return LIFT_DISTANCE * lift * (1 - reset)
        return LIFT_DISTANCE * travel(time, self.replay, self.lift_end)

    def draw_rig(self, draw, time, shot):
        gantry(draw)
        lift = self.lift_at(time)
        attached = time >= self.share
        moving = travel(time, self.starts[2] + .17, self.share)
        load_x = SINGLE_X + (LOAD_X - SINGLE_X) * moving
        load_y = LOAD_Y - lift
        lower = (load_x - 79 * (1 - moving), load_y - 38 - 35 * (1 - moving))
        pull = lift * (2 if attached else 1)
        pull_y = PULL_Y + pull

        sheave(draw, UPPER, UPPER_RADIUS, math.degrees(pull / UPPER_RADIUS))
        if shot >= 2:
            lx, ly = lower
            box(draw, (lx - 7, ly + 6, lx + 7, ly + 36), "#4f6c80", "#819da8", bevel=3)
            sheave(draw, lower, LOWER_RADIUS, -math.degrees(lift / LOWER_RADIUS))
        if attached:
            rope_line(draw, ANCHOR_X, ANCHOR_Y + 2, lower[1])
            rope_arc(draw, lower, LOWER_RADIUS, 0, 180)
            rope_line(draw, SINGLE_X, UPPER[1], lower[1])
        elif shot >= 2 and time > self.starts[2] + .16:
            rope_line(draw, SINGLE_X, UPPER[1], 294)
            draw.arc((SINGLE_X - 8, 282, SINGLE_X + 7, 307), 0, 180, fill=AMBER, width=3)
        else:
            rope_line(draw, SINGLE_X, UPPER[1], load_y - 13)
        rope_arc(draw, UPPER, UPPER_RADIUS, 180, 360)
        rope_line(draw, PULL_X, UPPER[1], pull_y)

        self.draw_block(draw, load_x, load_y)
        self.draw_scale(draw, pull_y, 50 if attached else 100)
        cover = travel(time, self.starts[1], self.starts[1] + .74)
        if cover < 1:
            x, y = UPPER[0] + 56 * cover, UPPER[1] - 48 * cover
            box(draw, (x - 14, y - 10, x + 17, y + 17), "#173042", bevel=4)
            box(draw, (x - 16, y - 13, x + 16, y + 14), "#7894a6", "#a2b9c1", bevel=5)
            screw(draw, (x, y), 5)
        if shot == 1:
            midpoint = (UPPER[1] + load_y - 13) / 2
            arrow(draw, (SINGLE_X - 12, midpoint + 19), (SINGLE_X - 12, midpoint - 14), MINT, 2, 6)
        if attached and shot == 2:
            for x in (ANCHOR_X, SINGLE_X):
                arrow(draw, (x - 8, lower[1] - 20), (x - 8, lower[1] - 63), MINT, 2, 6)
        if shot in (0, 3):
            self.draw_travel(draw, lift, pull_y, time >= self.distance)

    def draw_block(self, draw, x, y):
        draw.line((x, y - 14, x, y - 4), fill=STEEL, width=4)
        disc(draw, (x, y - 11), 5, "#334d60", GLINT)
        disc(draw, (x, y - 11), 2, "#142536")
        box(draw, (x - 34, y - 4, x + 36, y + 41), "#465f72", "#a0b5bd", bevel=7)
        box(draw, (x - 34, y + 4, x + 32, y + 41), "#2b4658", "#6d8998", bevel=4)
        draw.line((x - 27, y + 2, x + 25, y + 2), fill="#b6c8c9", width=2)
        draw.line((x - 29, y + 34, x + 26, y + 34), fill="#171f2b", width=5)
        for offset in range(-23, 25, 10):
            draw.line((x + offset - 3, y + 36, x + offset, y + 32), fill="#b58750", width=2)
        self.area.text(draw, (x, y + 13), "100 N", 17, PAPER, "mt", MONO, 60)

    def draw_scale(self, draw, y, reading):
        x = PULL_X
        disc(draw, (x, y + 3), 4, "#142332", STEEL)
        box(draw, (x - 27, y + 7, x + 31, y + 33), "#193044", bevel=5)
        box(draw, (x - 28, y + 4, x + 29, y + 30), "#4b6377", "#98b2ba", bevel=5)
        box(draw, (x - 24, y + 8, x + 25, y + 25), "#101e2a", bevel=2)
        self.area.text(draw, (x, y + 10), f"{reading} N", 15, AMBER if reading == 100 else MINT, "mt", MONO, 48)

    def draw_travel(self, draw, lift, pull_y, show_comparison):
        x = 263
        draw.line((x, PULL_Y, x, PULL_Y + LIFT_DISTANCE * 2), fill="#56758a")
        for offset in range(0, LIFT_DISTANCE * 2 + 1, 10):
            draw.line((x, PULL_Y + offset, x + (8 if offset % 40 == 0 else 4), PULL_Y + offset),
                      fill="#67869a")
        self.area.text(draw, (x + 4, PULL_Y - 21), "PULL", 13, AMBER, "mt", MONO)
        self.area.text(draw, (85, LOAD_Y + 11), "LIFT", 13, MINT, "mt", MONO)
        if lift > 4:
            arrow(draw, (85, LOAD_Y), (85, LOAD_Y - lift), MINT, 2, 6)
            draw.line((PULL_X + 7, pull_y, x, pull_y), fill="#b28759")
            arrow(draw, (x - 5, PULL_Y), (x - 5, pull_y), AMBER, 2, 6)
        if show_comparison:
            for factor in (1, 2):
                y = PULL_Y + LIFT_DISTANCE * factor
                tint = AMBER if pull_y > y - 2 else GLINT
                self.area.text(draw, (x + 12, y), f"{factor}×", 12, tint, "lm", MONO)

    def readout(self, time, shot):
        if shot <= 1:
            return ("ONE STRAND", MINT), ("100 N PULL", AMBER)
        if shot == 2 and time < self.share:
            return ("SAME LOAD", PAPER), ("CLIP IN", AMBER)
        if time < self.distance:
            return ("TWO STRANDS", MINT), ("50 N PULL", AMBER)
        return ("HALF THE PULL", MINT), ("2× ROPE TRAVEL", AMBER)

    def cues(self):
        yield .22, "metal", 440, .14, .3
        yield self.starts[1], "rise", 273, .105, -.27
        yield self.starts[2] - .04, "thud", 175, .24, -.27
        yield self.share, "metal", 620, .32, -.15
        yield self.replay, "metal", 420, .14, .3
        yield self.distance, "bell", 550, .17, .30
        yield self.lift_end, "bell", 682, .145, .2
