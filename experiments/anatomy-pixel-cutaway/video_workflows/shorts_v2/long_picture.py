"""A native landscape layout built around the four Motion Labs simulations."""

from bisect import bisect_right
from dataclasses import dataclass
import math
from textwrap import wrap

from PIL import Image, ImageDraw

from blueprint_picture import AMBER, BG, CYAN, FPS, GREEN, RED, STEEL, WHITE, arrow, dot, grid, label, line, rect
from blueprint_safety import ElevatorShort, WindowsShort
from blueprint_wheels import DifferentialShort, TrainShort, overhead
from layout import font


SIZE = (640, 360)
DIRECTORS = (WindowsShort, TrainShort, DifferentialShort, ElevatorShort)
LABELS = ("AIRCRAFT", "RAILWAY", "DRIVETRAIN", "ELEVATOR")
SECTION_LABELS = ("Window corners", "Train wheel treads", "Car differential", "Elevator safety")
LINE = "#283b51"
PANEL = "#101b2a"
X0, Y0 = 22, 35


@dataclass(frozen=True)
class FrameCount:
    count: int


def mono(draw, at, text, size=11, fill=STEEL):
    label(draw, at, text, fill, size, "lt")


def title_lines(draw, at, text, size=31, limit=263):
    face = font("segoeuib.ttf", size)
    x, y = at
    rows = [""]
    for word in text.split():
        joined = (rows[-1] + " " + word).strip()
        if face.getlength(joined) > limit and rows[-1]:
            rows.append(word)
        else:
            rows[-1] = joined
    for offset, row in enumerate(rows):
        draw.text((x, y + offset * (size + 3)), row, font=face, fill=WHITE, anchor="lt")
    return y + len(rows) * (size + 3)


class Landscape:
    def __init__(self, sections, originals):
        self.sections = sections
        self.order = tuple(originals)
        self.rigs = {key: cls(story, FrameCount(story["count"]))
                     for (key, story), cls in zip(originals.items(), DIRECTORS)}
        self.ends = {key: [*rig.starts, rig.count] for key, rig in self.rigs.items()}

    def view(self, key, scene, progress, *, scan_fraction=0):
        if scene == "curve":
            canvas = grid().copy()
            overhead(ImageDraw.Draw(canvas), progress, train=key == self.order[1])
            return canvas
        if scene == "rpm":
            scene, progress = 3, .29 + .48 * progress
        begin, end = self.ends[key][scene:scene + 2]
        time = (begin + (end - begin - 1) * progress) / FPS
        rig = self.rigs[key]
        exposed = scene in (2, 3)
        if scan_fraction and exposed and progress < scan_fraction:
            visible = rig.stage(scene, progress, time, False)
            innards = rig.stage(scene, progress, time, True)
            height = round(304 * progress / scan_fraction)
            visible.paste(innards.crop((0, 0, 284, height)), (0, 0))
            rect(ImageDraw.Draw(visible), (0, height, 283, height + 1), CYAN)
            return visible
        return rig.stage(scene, progress, time, exposed)

    def frame(self, section, index, opening="a"):
        beats = section["beats"]
        slot = bisect_right(section["starts"], index) - 1
        beat = beats[slot]
        elapsed = index - beat["frame"]
        p = elapsed / max(1, beat["count"] - 1)
        key = section["key"]
        if key not in self.rigs:
            return self.montage(key, slot, p, opening)

        chapter = self.order.index(key)
        scene = beat["scene"]
        if chapter == 0 and slot == 4:
            picture = self.water_tank(p)
        else:
            scan_fraction = 18 / max(1, beat["count"] - 1) if scene == 2 else 0
            picture = self.view(key, scene, p, scan_fraction=scan_fraction)
        image = Image.new("RGB", SIZE, BG)
        image.paste(picture, (X0, Y0))
        draw = ImageDraw.Draw(image)
        rect(draw, (X0 - 1, Y0 - 1, X0 + 284, Y0 + 304), None, LINE)
        mono(draw, (22, 13), "THE MOTION LABS", 11)
        mono(draw, (333, 13), f"{chapter + 1:02d} / 04   {LABELS[chapter]}", 11, CYAN)
        title_lines(draw, (332, 42), beat["title"], 30)
        line(draw, ((332, 154), (610, 154)), LINE)
        mono(draw, (333, 167), "WHAT TO WATCH", 11, AMBER)
        for i, row in enumerate(wrap(beat["principle"], 31)):
            draw.text((333, 189 + i * 20), row, font=font("segoeuib.ttf", 17), fill=WHITE, anchor="lt")
        self.telemetry(draw, chapter, slot, p, scene, beat)
        for i in range(4):
            x = 332 + i * 70
            rect(draw, (x, 335, x + 62, 338), CYAN if i == chapter else LINE)
        return image

    @staticmethod
    def water_tank(p):
        canvas = grid().copy()
        draw = ImageDraw.Draw(canvas)
        mono(draw, (20, 20), "COMET · FUSELAGE TEST", 13, WHITE)
        rect(draw, (18, 66, 266, 238), "#132840", STEEL, 3)
        rect(draw, (22, 92, 262, 234), "#143953")
        for y in range(95, 235, 14):
            line(draw, ((24, y), (260, y)), "#1d4960")
        draw.rounded_rectangle((50, 116, 233, 199), radius=36, fill="#50637b", outline=STEEL, width=3)
        for x in range(76, 171, 22):
            rect(draw, (x, 145, x + 12, 159), "#203247", CYAN)
        rect(draw, (188, 137, 207, 162), "#203247", AMBER, 2)
        line(draw, ((197, 137), (215, 107), (253, 107)), AMBER, 2)
        mono(draw, (167, 80), "ESCAPE HATCH", 12, AMBER)
        charge = .5 - .5 * math.cos(p * math.tau * 3)
        for x in (83, 127, 171):
            arrow(draw, (x, 129), (x, 128 - charge * 18), CYAN, 2)
            arrow(draw, (x, 177), (x, 178 + charge * 18), CYAN, 2)
        if p > .27:
            points = [(207, 137), (211, 130), (218, 128), (220, 120), (228, 115)]
            line(draw, points[:min(5, 2 + int(p * 4))], RED, 2)
        mono(draw, (29, 257), "SCHEMATIC · REPEATED PRESSURE CYCLES", 11, CYAN)
        return canvas

    @staticmethod
    def telemetry(draw, chapter, slot, p, scene, beat):
        rect(draw, (332, 235, 610, 316), PANEL, LINE)
        if scene == "rpm":
            step = min(10, round(p * 18))
            for i, (name, speed, color) in enumerate((("INNER", 60 - step, CYAN), ("CARRIER", 60, WHITE),
                                                         ("OUTER", 60 + step, GREEN))):
                y = 244 + i * 21
                mono(draw, (345, y), name, 10, color)
                rect(draw, (411, y + 1, 411 + speed * 1.82, y + 8), color)
                mono(draw, (557, y), f"{speed} RPM", 10, color)
        elif chapter == 0 and scene == 1:
            trace = [(345 + px, 290 - 24 * math.sin(px / 126 * math.pi * 1.5) ** 2) for px in range(252)]
            cut = max(2, min(251, round(p * 252)))
            line(draw, trace, LINE, 2)
            line(draw, trace[:cut], CYAN, 2)
            dot(draw, *trace[cut - 1], 3, AMBER)
            mono(draw, (345, 301), "SCHEMATIC PRESSURE DIFFERENCE", 10)
        elif chapter == 0 and slot == 4:
            mono(draw, (345, 247), "WATER TANK TEST", 11, AMBER)
            mono(draw, (345, 264), "Forward escape hatch opening", 11, WHITE)
            mono(draw, (345, 288), "ELBA WRECKAGE · ROOF OPENING", 11, CYAN)
        elif chapter == 3 and scene in (2, 3, 4):
            stages = ("GOVERNOR TRIPS", "LEVER PULLS", "RAILS GRIP")
            for i, wording in enumerate(stages):
                y = 249 + i * 19
                current = scene - 2
                tint = AMBER if i == current else GREEN if i < current else STEEL
                dot(draw, 348, y + 4, 3, tint)
                mono(draw, (360, y), wording, 11, tint)
        else:
            for i, row in enumerate(wrap(beat["note"], 34)):
                mono(draw, (345, 255 + i * 20), row, 13, CYAN if i == 0 else WHITE)

    def montage(self, key, slot, p, opening):
        image = Image.new("RGB", SIZE, BG)
        draw = ImageDraw.Draw(image)
        mono(draw, (24, 19), "THE MOTION LABS   /   ENGINEERING IN X-RAY", 13)
        if key == "intro" and slot == 0 and (opening == "a" or p >= .30):
            cuts = ((0, 0), (2, 0), (1, "curve"), (3, 0))
            choice = min(3, int(p * 4))
            chapter, scene = cuts[choice]
            canvas = self.view(self.order[chapter], scene, .28 + .48 * (p * 4 - choice))
            image.paste(canvas, (22, 37))
            rect(draw, (21, 36, 306, 341), None, LINE)
            mono(draw, (333, 52), LABELS[chapter], 12, AMBER)
            title_lines(draw, (332, 76), ("A crack at a window", "A tire slips through a turn",
                                          "Two wheels turn as one", "A moving cab needs a brake")[choice], 36)
            mono(draw, (333, 275), "FOUR ENGINEERING TRICKS", 14, CYAN)
            return image

        title_lines(draw, (24, 43), "Four hidden engineering tricks" if key == "intro" else "Watch where the load goes", 33, 592)
        for i, episode in enumerate(self.order):
            x = 24 + i * 151
            scene = (2, 3, 3, 4)[i]
            pane = self.view(episode, scene, .42 + .21 * math.sin(p * math.pi))
            image.paste(pane.resize((137, 145), Image.Resampling.NEAREST), (x, 117))
            rect(draw, (x - 1, 116, x + 137, 262), None, LINE)
            mono(draw, (x, 273), SECTION_LABELS[i], 12, CYAN)
        mono(draw, (24, 319), "FAILURE   /   X-RAY   /   REAL-WORLD FIX", 13, AMBER)
        return image
