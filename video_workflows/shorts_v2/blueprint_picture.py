"""Shared framing and scan transition for Motion Labs blueprint Shorts."""

from bisect import bisect_right
from functools import lru_cache
import math

from PIL import Image, ImageDraw

from layout import SafeArea, font


SIZE = (360, 640)
STAGE = (14, 108, 298, 412)
STAGE_SIZE = (284, 304)
SAFE = SafeArea(14, 60, 298, 490)
BG = "#0b101b"
GRID = "#162033"
STEEL = "#94a3b8"
WHITE = "#f8fafc"
CYAN = "#38bdf8"
RED = "#ef4444"
GREEN = "#10b981"
AMBER = "#f59e0b"
MONO = "consolab.ttf"
FPS = 30
SCAN_FRAMES = 18


def ease(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def between(value, start, stop):
    return ease((value - start) / (stop - start))


def mix(first, second, amount):
    return first + (second - first) * amount


def rect(draw, bounds, fill, outline=None, width=1):
    draw.rectangle(tuple(round(v) for v in bounds), fill=fill, outline=outline, width=width)


def dot(draw, x, y, radius, fill, outline=None, width=1):
    draw.ellipse(tuple(round(v) for v in (x - radius, y - radius, x + radius, y + radius)),
                 fill=fill, outline=outline, width=width)


def line(draw, points, fill, width=1):
    draw.line([(round(x), round(y)) for x, y in points], fill=fill, width=width, joint="curve")


def arrow(draw, start, end, color=CYAN, width=2, tip=6):
    if math.dist(start, end) < 2:
        return
    line(draw, (start, end), color, width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    sides = [(end[0] - tip * math.cos(angle + delta), end[1] - tip * math.sin(angle + delta))
             for delta in (-.55, .55)]
    draw.polygon([end, *sides], fill=color)


def label(draw, at, value, color=WHITE, size=12, anchor="mm"):
    draw.text(at, value, font=font(MONO, size), fill=color, anchor=anchor)


@lru_cache(maxsize=1)
def grid():
    stage = Image.new("RGB", STAGE_SIZE, "#101827")
    draw = ImageDraw.Draw(stage)
    for x in range(8, STAGE_SIZE[0], 14):
        draw.line((x, 0, x, STAGE_SIZE[1]), fill=GRID)
    for y in range(8, STAGE_SIZE[1], 14):
        draw.line((0, y, STAGE_SIZE[0], y), fill=GRID)
    return stage


class BlueprintShort:
    """Scene directors draw the same pose with the housing solid or cut away."""

    def __init__(self, story, narration):
        self.story = story
        self.narration = narration
        self.starts = [beat["frame"] for beat in story["beats"]]
        self.ambit = story.get("opening", "a")
        self.count = narration.count

    def stage(self, beat, progress, time, xray):
        canvas = grid().copy()
        self.draw_scene(ImageDraw.Draw(canvas), beat, progress, time, xray)
        return canvas

    def frame(self, index):
        beat = bisect_right(self.starts, index) - 1
        start = self.starts[beat]
        end = self.starts[beat + 1] if beat + 1 < len(self.starts) else self.count
        progress = (index - start) / max(1, end - start - 1)
        revealed = 2 <= beat < 4
        scanning = beat == 2 and index - start < SCAN_FRAMES
        time = index / FPS
        canvas = self.stage(beat, progress, time, revealed and not scanning)
        if scanning:
            detail = self.stage(beat, progress, time, True)
            y = round((index - start + 1) / SCAN_FRAMES * STAGE_SIZE[1])
            canvas.paste(detail.crop((0, 0, STAGE_SIZE[0], y)), (0, 0))
            ImageDraw.Draw(canvas).line((0, y, STAGE_SIZE[0], y), fill=CYAN, width=2)

        result = Image.new("RGB", SIZE, BG)
        result.paste(canvas, STAGE[:2])
        draw = ImageDraw.Draw(result)
        draw.rectangle((STAGE[0], STAGE[1], STAGE[2] - 1, STAGE[3] - 1), outline="#33465a")
        label(draw, (SAFE.center, 38), "THE MOTION LABS", "#8d96a3", 12)
        title = self.story["beats"][beat]["title"]
        if beat == 0 and self.ambit == "b":
            title = self.story.get("alternate_title", title)
        color = RED if beat == 1 else CYAN if revealed else GREEN if beat >= 4 else WHITE
        SAFE.text(draw, (SAFE.center, 68), title, 26, color, "mt", face=MONO)
        words, active = self.narration.caption(index)
        if words:
            SAFE.highlighted(draw, (SAFE.center, 453), words, active, 21, SAFE.width - 4, accent=AMBER)
        return result
