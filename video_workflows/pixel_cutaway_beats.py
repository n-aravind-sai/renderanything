"""Reusable picture beats for the opt-in Motion LAB Pixel Cutaway workflow."""

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw

from layout import fit_text

SIZE = (360, 640)
STAGE = (14, 122, 298, 431)
FOCUS = (156, 277)
CAPTION_BASELINE = 468


def ease(progress):
    u = max(0, min(1, progress))
    return u * u * (3 - 2 * u)


@dataclass(frozen=True)
class Camera:
    x: float
    y: float
    zoom: float = 1

    def locate(self, xy):
        return (FOCUS[0] + (xy[0] - self.x) * self.zoom,
                FOCUS[1] + (xy[1] - self.y) * self.zoom)

    def crop(self, scene):
        scale = 1 / self.zoom
        transform = (scale, 0, self.x - FOCUS[0] * scale,
                     0, scale, self.y - FOCUS[1] * scale)
        return scene.transform(SIZE, Image.Transform.AFFINE, transform, Image.Resampling.NEAREST)


def pan_zoom(start, end, progress):
    weight = ease(progress)
    return Camera(start.x + (end.x - start.x) * weight,
                  start.y + (end.y - start.y) * weight,
                  start.zoom + (end.zoom - start.zoom) * weight)


def cutaway(opaque, exposed, reveal):
    """Fade the shell at a common world-space pose."""
    return Image.blend(opaque, exposed, reveal)


def comparison(draw, bounds=STAGE, *, fill="#26282b", edge="#b3b8bc"):
    """Create equally framed left and right drawing areas for a matched comparison."""
    left, top, right, bottom = bounds
    mid = (left + right) // 2
    areas = ((left + 3, top + 3, mid - 5, bottom - 3),
             (mid + 5, top + 3, right - 3, bottom - 3))
    for area in areas:
        draw.rounded_rectangle(area, 12, fill=fill, outline=edge, width=2)
    return areas


def flow_path(draw, points, color, phase, *, count=3, width=2, marker="#fffdf7", reveal=1.0):
    """Trace a path by distance and keep moving signals behind the visible front."""
    routes = np.asarray(points, dtype=float)
    lengths = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(routes, axis=0), axis=1))))
    total = lengths[-1]
    front = np.clip(reveal, 0, 1) * total
    if not front:
        return

    def point_at(distance):
        return (np.interp(distance, lengths, routes[:, 0]), np.interp(distance, lengths, routes[:, 1]))

    visible = [tuple(xy) for xy in routes[lengths < front]]
    draw.line([*visible, point_at(front)], fill=color, width=width)
    for index in range(count):
        travel = (phase + index / count) % 1 * total
        if travel <= front:
            x, y = point_at(travel)
            draw.ellipse((x - width, y - width, x + width, y + width), fill=marker)


class SpeedRamp:
    """Sample illustration and Foley from the same rate and integrated playhead."""

    def __init__(self, keys):
        self.times, self.speeds = map(np.asarray, zip(*keys))
        spans = np.diff(self.times)
        self.slopes = np.diff(self.speeds) / spans
        self.offsets = np.concatenate(([0], np.cumsum(spans * (self.speeds[:-1] + self.speeds[1:]) / 2)))

    def rate(self, time):
        return np.interp(time, self.times, self.speeds)

    def elapsed(self, time):
        bounded = np.clip(time, self.times[0], self.times[-1])
        section = np.clip(np.searchsorted(self.times, bounded, side="right") - 1, 0, len(self.slopes) - 1)
        delta = bounded - self.times[section]
        return self.offsets[section] + self.speeds[section] * delta + self.slopes[section] * delta**2 / 2


def before_after(before, after, bounds, progress):
    """Wipe between registered plates, starting at the left edge."""
    left, top, right, bottom = bounds
    edge = round(left + (right - left) * ease(progress))
    result = before.copy()
    if edge > left:
        result.paste(after.crop((left, top, edge, bottom)), (left, top))
    return result


def outlined_caption(draw, words, active, *, accent="#ffe45b", center=FOCUS[0], baseline=CAPTION_BASELINE):
    phrase = " ".join(words)
    if not phrase:
        return
    face, bounds = fit_text(phrase, "segoeuib.ttf", 20, "ls", 268, 34)
    x = round(center - (bounds[0] + bounds[2]) / 2)
    at = (x, baseline)
    draw.text((x, baseline + 1), phrase, font=face, fill="#161030", anchor="ls",
              stroke_width=3, stroke_fill="#161030")
    draw.text(at, phrase, font=face, fill="#fffdf6", anchor="ls", stroke_width=2, stroke_fill="#171338")
    if active >= 0:
        prefix = " ".join(words[:active]) + " " if active else ""
        draw.text((x + face.getlength(prefix), baseline), words[active], font=face,
                  fill=accent, anchor="ls", stroke_width=1, stroke_fill="#171338")

