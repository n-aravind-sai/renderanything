"""Magnet Brake in a native pixel-art lab with copper and plastic specimens."""

from art import lab_bench
from pixel_experiments import arc_arrow, capsule, tube

from layout_constants import FPS, PALETTE

CYAN, GREEN, AMBER = (PALETTE[key] for key in ("motion", "solved", "accent"))
WHITE = PALETTE["outline"]
SCENES = {"race", "gap", "current", "force", "slit"}
TELEMETRY = "MAGNET DROP"
MATTE = "#1B2F2F"
FRAME_EDGE = "#64877B"
OPENING_PHASE = .06


def backdrop(size, beat, offset):
    return lab_bench(size, size[1] - 192 if size[1] > size[0] * 1.5 else None)


def fall(progress, contact, top, bottom, power):
    return round(top + (bottom - top) * min(1, max(0, progress / contact)) ** power)


def race(draw, label, width, height, progress, slit):
    portrait = height > width * 1.5
    top, bottom = (160, height - 216) if portrait else (65, height - 80)
    colors = (CYAN if slit else WHITE, AMBER)
    names = ("SLIT COPPER", "INTACT COPPER") if slit else ("PLASTIC", "COPPER")
    for lane, x in enumerate((width // 4, width * 3 // 4)):
        contact = (.44 if slit else .30, .86)[lane]
        copper = slit or lane == 1
        color = colors[lane]
        label(x, top - 38, names[lane], color, 13)
        draw.rounded_rectangle((x - 33, bottom + 18, x + 33, bottom + 29), radius=3,
                               fill="#344946", outline="#293735", width=2)
        draw.line((x - 26, bottom + 20, x + 26, bottom + 20), fill="#74877C", width=2)
        tube(draw, x, top, bottom, 28, copper)
        if slit and lane == 0:
            draw.line((x - 24, top, x - 24, bottom), fill=CYAN, width=3)
        y = fall(progress, contact, top - 20, bottom + 12, 1 if lane == 1 else 1.65)
        capsule(draw, x, y, 13)
        length = round(52 * min(1, progress / contact))
        draw.rectangle((x - 26, bottom + 35, x + 26, bottom + 39), fill="#24364b")
        if length:
            draw.rectangle((x - 26, bottom + 35, x - 26 + length, bottom + 39),
                           fill=GREEN if progress >= contact else color)
        if progress >= contact:
            label(x, bottom + 54, "LANDED", GREEN, 10)
    draw.line((width // 2, top - 23, width // 2, bottom + 57), fill="#2c4158")


def section(draw, label, width, height, progress, seconds, scene, revealed):
    x = width // 2 - 28
    top, bottom = (137, height - 197) if height > width * 1.5 else (56, height - 37)
    y = fall(progress, 1, top + 30, bottom - 30, 1)
    tube(draw, x, top, bottom, 53, True)
    if not revealed:
        draw.rectangle((x - 48, top + 7, x + 48, bottom - 7), fill="#A56040", outline="#FFBC7B")
        draw.rectangle((x - 45, top + 8, x - 31, bottom - 8), fill="#D88D5E")
        draw.rectangle((x + 25, top + 8, x + 47, bottom - 8), fill="#7C4C3A")
        draw.line((x - 39, top + 10, x - 39, bottom - 10), fill="#F1AD77", width=3)
        return
    if scene == "gap":
        draw.line((x + 24, y - 2, x + 40, y - 2), fill=CYAN, width=2)
        draw.line((x + 40, y - 2, x + 83, y - 22), fill=CYAN, width=1)
        label(x + 111, y - 22, "CLEAR GAP", CYAN, 11)
    else:
        for index, offset in enumerate((-20, 25)):
            arc_arrow(draw, (x, y + offset), 48, seconds * 150 + index * 180,
                      305 if index == 0 else -305, CYAN if index == 0 else AMBER, 2, .29)
        if scene == "current":
            label(x + 108, y + 8, "CURRENT", AMBER, 12)
        else:
            arrow_x = x + 69
            draw.line((arrow_x, y + 23, arrow_x, y - 24), fill=GREEN, width=3)
            draw.polygon(((arrow_x, y - 30), (arrow_x - 6, y - 21), (arrow_x + 6, y - 21)), fill=GREEN)
            label(x + 111, y - 4, "UPWARD", GREEN, 10)
            label(x + 111, y + 9, "FORCE", GREEN, 10)
    capsule(draw, x, y, 23)


def draw_scene(draw, label, size, beat, offset, progress, revealed):
    width, height = size
    scene = beat["scene"]
    remaining = beat["stop"] - beat["frame"] - offset
    if scene == "slit" and beat.get("return_to_opening") and remaining <= 8:
        race(draw, label, width, height, OPENING_PHASE - remaining / (FPS * 6), False)
        return
    if scene in ("race", "slit"):
        if scene == "race":
            progress = OPENING_PHASE + (1 - OPENING_PHASE) * progress
        race(draw, label, width, height, progress, scene == "slit")
    else:
        section(draw, label, width, height, progress, offset / FPS, scene, revealed)
