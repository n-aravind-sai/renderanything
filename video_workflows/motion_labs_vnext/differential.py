"""Dark pixel CAD views for the six-beat differential test."""

import math
from types import SimpleNamespace

from art import road_verge, workshop
from blueprint_picture import between, line, rect
from blueprint_wheels import (DifferentialShort, curve_point, gear, overhead,
                              ring, shaft, shape, sparks, tire)
from layout_constants import FPS, PALETTE

CYAN, RED, GREEN, STEEL, AMBER, WHITE = (
    PALETTE[key] for key in ("motion", "danger", "solved", "hardware", "accent", "outline")
)
SCENES = {"swap", "straight", "scrub", "crisis", "xray", "payoff"}
TELEMETRY = "DIFFERENTIAL"
MATTE = "#28251D"
FRAME_EDGE = "#746550"
DRAW_SIZE = (284, 316)
CUTAWAY = DifferentialShort({"beats": []}, SimpleNamespace(count=0))
OPENING = .16
PAYOFF_RESET_FRAMES = 12


def in_payoff_reset(beat, offset):
    return beat["stop"] - beat["frame"] - offset <= PAYOFF_RESET_FRAMES


def backdrop(size, beat, offset, *, art_top=0):
    scene = beat["scene"]
    if scene == "scrub" or (scene == "payoff" and not in_payoff_reset(beat, offset)):
        return road_verge(size)
    return workshop(size, art_top + 202 if art_top else None)


def bench_supports(draw):
    shape(draw, ((15, 200), (69, 198), (81, 209), (17, 211)), "#564739")
    shape(draw, ((223, 200), (274, 196), (283, 206), (225, 212)), "#564739")
    for x in (36, 244):
        rect(draw, (x - 14, 193, x + 14, 202), "#344441", "#273634", 2)
        line(draw, ((x - 13, 195), (x + 13, 195)), "#768778")


def axle(draw, phase, center_y=152):
    shaft(draw, (38, center_y), (246, center_y), STEEL)
    for x in (38, 246):
        tire(draw, x, center_y, phase, CYAN)


def swap(draw, label, progress):
    y = 152
    separation = round(13 * between(progress, 0, .7))
    shaft(draw, (39, y), (124 - separation, y))
    shaft(draw, (160 + separation, y), (246, y))
    for x in (38, 246):
        tire(draw, x, y, progress * 2, CYAN)
    label(142, 241, "ONE SHAFT BECOMES TWO", STEEL, 13)
    gear_y = round(74 + 78 * between(progress, .02, .64))
    gear(draw, (142, gear_y), 17, 17, progress * 5, AMBER, 12)
    if progress < .79:
        # Work glove withdrawing into the dark above the gear assembly.
        lift = round(80 * between(progress, .61, .79))
        shape(draw, ((180, gear_y - 26 - lift), (232, gear_y - 99 - lift),
                     (255, gear_y - 92 - lift), (206, gear_y - 17 - lift)),
              "#273C54", STEEL)
        shape(draw, ((170, gear_y - 34 - lift), (193, gear_y - 31 - lift),
                     (207, gear_y - 19 - lift), (186, gear_y - 2 - lift),
                     (160, gear_y - 8 - lift), (154, gear_y - 21 - lift)),
              "#657789", WHITE)
    ring(draw, (142, y), 4, AMBER)


def gauge(draw, label, left, right, inner_color=CYAN, outer_color=GREEN):
    for x, value, caption, color in ((72, left, "LEFT", inner_color), (212, right, "RIGHT", outer_color)):
        label(x, 237, f"{caption}  {value:02}", color, 14)
        rect(draw, (x - 51, 252, x + 51, 260), "#273C54")
        rect(draw, (x - 51, 252, x - 51 + value, 260), color)
    label(142, 283, "ILLUSTRATIVE RPM", STEEL, 11)


def bow(draw, progress, seconds, label):
    y = 152
    phase = seconds * 3
    load = between(progress, 0, .69)
    bend = round(14 * load * math.sin(seconds * 13))
    axle(draw, phase)
    tube = ((62, y), (108, y + bend // 2), (142, y + bend),
            (176, y + bend // 2), (222, y))
    line(draw, tube, "#202D3A", 16)
    line(draw, tube, RED, 7)
    for side in (-1, 1):
        x = 142 + side * (15 + (seconds * 59) % 58)
        line(draw, ((x, y - 20), (x + side * 17, y - 20)), RED, 3)
        shape(draw, ((x + side * 23, y - 20), (x + side * 15, y - 25),
                     (x + side * 15, y - 15)), RED)
    if progress >= .72:
        shape(draw, ((138, y + bend - 9), (146, y + bend - 4), (140, y + bend),
                     (146, y + bend + 8), (138, y + bend + 9)), "#141C29", RED)
        sparks(draw, (142, y + bend), seconds, 1)
    label(142, 211, "TWISTING LOAD" if progress < .72 else "STRESS CAN DAMAGE PARTS", RED, 12)


def reveal(draw, label, progress, seconds, revealed):
    y = 144
    phase = .4 + seconds * 3.2
    turning_at = .57
    elapsed = max(0, seconds * (progress - turning_at) / max(progress, .001))
    bank = 1.28 * (elapsed ** 2 / 1.4 if elapsed < .7 else elapsed - .35)
    spread = round(20 * min(elapsed / .7, 1))
    shell = ((66, y - 20), (99, y - 22), (112, y - 47), (171, y - 47),
             (187, y - 22), (218, y - 20), (218, y + 20), (183, y + 21),
             (173, y + 43), (111, y + 43), (100, y + 22), (66, y + 20))
    shaft(draw, (39, y), (245, y), CYAN)
    tire(draw, 38, y, phase - bank, CYAN)
    tire(draw, 246, y, phase + bank, GREEN if spread else CYAN)
    if revealed:
        CUTAWAY.cutaway(draw, shell, phase, bank, y, bool(spread))
        anchor = min(CUTAWAY.spider_positions(phase), key=lambda point: point[1])
        line(draw, ((194, 63), (179, 76), anchor), AMBER)
        label(205, 57, "SPIDER GEARS", AMBER, 12)
    else:
        shape(draw, shell, "#52667A", STEEL)
        shape(draw, ((69, y - 17), (103, y - 19), (115, y - 43), (170, y - 43),
                     (184, y - 18), (215, y - 17), (215, y - 9), (69, y - 9)), "#829DA5")
        shape(draw, ((67, y + 8), (215, y + 8), (217, y + 18), (180, y + 20),
                     (171, y + 41), (113, y + 41), (101, y + 20), (67, y + 17)), "#364B50")
        for x in (119, 166):
            rect(draw, (x - 3, y - 30, x + 3, y - 24), "#BBC0AD", "#445451")
    gauge(draw, label, 50 - spread, 50 + spread, outer_color=GREEN if spread else CYAN)


def draw_scene(draw, label, size, beat, offset, progress, revealed):
    scene = beat["scene"]
    seconds = offset / FPS
    if scene in ("swap", "straight", "crisis", "xray"):
        bench_supports(draw)
    if scene == "swap":
        swap(draw, label, OPENING + (1 - OPENING) * progress)
    elif scene == "straight":
        axle(draw, seconds * 3)
        label(142, 72, "SOLID AXLE", WHITE, 15)
        gauge(draw, label, 50, 50, outer_color=CYAN)
    elif scene == "scrub":
        overhead(draw, progress, train=False, pulse=progress >= .50)
        if progress >= .50:
            phase = math.radians(-98) + .19 + progress * (math.radians(90) - .37)
            sparks(draw, curve_point(102, phase), seconds, 0)
            label(75, 259, "TIRE SCRUB", RED, 14)
        else:
            label(84, 259, "LOCKED AXLE", STEEL, 14)
    elif scene == "crisis":
        bow(draw, progress, seconds, label)
    elif scene == "xray":
        reveal(draw, label, progress, seconds, revealed)
    else:
        remaining = beat["stop"] - beat["frame"] - offset
        if in_payoff_reset(beat, offset):
            bench_supports(draw)
            swap(draw, label, OPENING - remaining / 330)
        else:
            overhead(draw, min(1, progress * 1.04), train=False, payoff=True)
            label(109, 273, "OPEN DIFFERENTIAL", GREEN, 14)
