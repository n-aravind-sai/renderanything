"""Compose the Motion LAB test rig, shot titles, results and aligned captions."""

from bisect import bisect_right
import math

from PIL import Image, ImageDraw

from layout import SafeArea
from pixel_experiments import SIZE, box, ease
from ratchet import AMBER, MINT, NAVY, PAPER, bench


MONO = "consolab.ttf"
VIEW_TOP = 146
VIEW_BOTTOM = 449


def disc(draw, center, radius, fill, outline=None):
    x, y = center
    draw.ellipse((round(x - radius), round(y - radius), round(x + radius), round(y + radius)),
                 fill=fill, outline=outline)


def point_at(center, radius, degrees):
    angle = math.radians(degrees)
    return (center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle))


def screw(draw, center, radius=4):
    x, y = center
    disc(draw, (x, y + 1), radius + 1, "#142332")
    disc(draw, center, radius, "#4c6577", "#718a99")
    draw.line((x - 2, y + 2, x + 2, y - 2), fill="#152332")


def travel(time, start, stop):
    return ease((time - start) / (stop - start))


class LabTest:
    def __init__(self, story, narration):
        self.story = story
        self.narration = narration
        self.starts = [0, *(self.on(beat["start_on"]) if "start_on" in beat else beat["start"]
                            for beat in story["beats"][1:])]
        self.area = SafeArea.for_frame(SIZE, story.get("platform", "all"))
        self.background = bench()

    def on(self, phrase):
        return self.narration.word_frame(phrase, self.story["title"]) / self.narration.fps

    def frame(self, time):
        shot = bisect_right(self.starts, time) - 1
        scene = self.background.copy()
        self.draw_rig(ImageDraw.Draw(scene), time, shot)
        focus, amount, magnification = self.camera(time)
        if amount > 0:
            scale = 1 + (magnification - 1) * amount
            x, y = focus
            dx, dy = amount * (self.area.center - x), amount * (278 - y)
            scene = scene.transform(SIZE, Image.Transform.AFFINE,
                                    (1 / scale, 0, x - (x + dx) / scale,
                                     0, 1 / scale, y - (y + dy) / scale),
                                    resample=Image.Resampling.NEAREST, fillcolor=NAVY)

        image = Image.new("RGB", SIZE, NAVY)
        image.paste(scene.crop((0, VIEW_TOP, SIZE[0], VIEW_BOTTOM)), (0, VIEW_TOP))
        draw = ImageDraw.Draw(image)
        area = self.area
        left, right = area.left + 7, area.right - 7
        area.text(draw, (left, area.top + 1), "THE MOTION LABS", 12, "#9db9ca", face=MONO)
        title_y = area.top + 21
        for line, text in enumerate(self.story["beats"][shot]["title"]):
            area.text(draw, (left, title_y + 26 * line), text, 27, PAPER if line == 0 else AMBER,
                      face=MONO, limit=right - left)
        draw.line((left, VIEW_TOP, right, VIEW_TOP), fill="#3d5569")
        draw.line((left, VIEW_BOTTOM, right, VIEW_BOTTOM), fill="#3d5569")
        draw.line((left, VIEW_TOP, left + 19, VIEW_TOP), fill=AMBER, width=2)

        for index, (value, color) in enumerate(self.readout(time, shot)):
            middle = (left + right) // 2
            x1, x2 = (left, middle - 3) if index == 0 else (middle + 3, right)
            box(draw, (x1, 456, x2, 484), "#172837", "#2d4256", bevel=3)
            draw.line((x1 + 3, 463, x1 + 3, 478), fill=color, width=2)
            area.text(draw, ((x1 + x2) / 2, 465), value, 16, color, "mt", MONO, x2 - x1 - 12)

        words, active = self.narration.caption(round(time * self.narration.fps))
        if words:
            area.highlighted(draw, (area.center, area.bottom - 34), words, active, 22, area.width - 8, accent=AMBER)
        y = area.bottom - 3
        draw.line((left, y, right, y), fill="#243b4d")
        draw.line((left, y, left + round((right - left) * time / self.story["duration"]), y), fill=MINT)
        return image
