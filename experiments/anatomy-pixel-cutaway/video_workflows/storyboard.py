"""Editable beat timelines and captions for the four storyboard-based formats."""

from bisect import bisect_right
from dataclasses import dataclass
import math
import random

from PIL import Image, ImageDraw, ImageFilter

from layout import SafeArea, font

SIZE = (540, 960)
PALE = "#edf2f4"
FAINT = "#a4b1bf"

VIEWS = {
    "effects": {"compare", "build", "impact", "loop"},
    "scan": {"light", "dots", "depth", "mesh", "done"},
    "touch": {"phone", "grid", "field", "response"},
    "survival": {"outside", "door", "inside", "thermal"},
}
AMAZON_VIEWS = {"trail", "pause", "creek", "shelter", "water", "signal", "night", "rescue"}


def validate(config):
    kind = config["kind"]
    for field in ("title", "series"):
        if not isinstance(config.get(field), str) or not config[field].strip():
            raise ValueError(f"{field} needs text")
    if kind == "effects" and config.get("subject") not in ("flame", "spark"):
        raise ValueError("effects subject must be flame or spark")
    if kind == "scan" and config.get("subject") not in ("head", "vase"):
        raise ValueError("scan subject must be head or vase")
    views = VIEWS[kind]
    planned = kind == "survival" and "locations" in config
    if planned:
        from scene_plan import validate as validate_scene_plan
        validate_scene_plan(config)
    elif kind == "survival":
        if any(isinstance(beat, dict) and beat.keys() & {"location", "camera", "activate"} for beat in config.get("beats", [])):
            raise ValueError("Scene-driven survival beats need a top-level locations map")
        if len(config.get("cast", [])) != 2:
            raise ValueError("survival needs two cast colors")
        if config.get("biome") == "amazon":
            views = AMAZON_VIEWS
        elif config.get("biome") is not None:
            raise ValueError("Unknown survival biome. Use amazon or define a scene plan in locations.")
        elif config.get("weather") not in ("snow", "storm") or config.get("prop", "seedlings") not in ("seedlings", "radio"):
            raise ValueError("survival needs snow or storm weather and a supported prop")
    if not config.get("beats"):
        raise ValueError("Storyboard needs at least one beat")
    for beat in config["beats"]:
        seconds = beat.get("seconds", 0)
        if (type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds <= 0
                or abs(seconds*config["fps"] - round(seconds*config["fps"])) > 1e-6):
            raise ValueError("Each seconds field must be positive and resolve to whole frames")
        if not planned and beat.get("view") not in views:
            raise ValueError(f"{kind} view must be one of {', '.join(sorted(views))}")
        if not isinstance(beat.get("line"), str) or not beat["line"].strip():
            raise ValueError("Each beat needs a caption line")
        if kind == "touch":
            cell = beat.get("cell", [0, 0])
            if (len(cell) != 2 or any(not isinstance(n, int) or abs(n) > 2 for n in cell) or
                beat.get("contact", "finger") not in ("finger", "glove", "water", "pen", "none")):
                raise ValueError("touch needs cell [column, row] from -2 to 2 and a supported contact")
        if kind == "effects" and "peak_on" not in beat and not .18 <= beat.get("peak", .54) <= .82:
            raise ValueError("effects peak must be between 0.18 and 0.82")
        if kind == "survival" and not planned and any(actor not in (0, 1) for actor in beat.get("actors", [])):
            raise ValueError("survival actors may only contain cast indexes 0 and 1")


@dataclass(frozen=True)
class Beat:
    config: dict
    start: int
    frames: int


class Timeline:
    def __init__(self, config):
        self.fps = config["fps"]
        self.beats = []
        self.starts = []
        offset = 0
        for beat in config["beats"]:
            self.starts.append(offset)
            frames = round(beat["seconds"] * self.fps)
            self.beats.append(Beat(beat, offset, frames))
            offset += frames
        self.frames = offset
        self.duration = offset / self.fps

    def at(self, frame):
        index = bisect_right(self.starts, frame) - 1
        beat = self.beats[index]
        return beat, (frame - beat.start) / beat.frames


def caption(draw, area, line, spoken, color=PALE):
    width = area.width - 12
    if spoken is not None:
        words, active = spoken
        if words:
            area.highlighted(draw, (area.center, area.bottom - 64), words, active, 31, width)
        return
    rows = [""]
    typeface = font("segoeuib.ttf", 33)
    for word in line.split():
        joined = (rows[-1] + " " + word).strip()
        if rows[-1] and draw.textlength(joined, font=typeface) > width:
            rows.append(word)
        else:
            rows[-1] = joined
    if len(rows) > 2:
        rows = [line]
    for j, value in enumerate(rows):
        bottom = area.bottom - 12 - 34 * (len(rows) - j - 1)
        area.text(draw, (area.center, bottom), value, 33, color, "mb", limit=width)


def smoothstep(x):
    x = min(1, max(0, x))
    return x*x*(3-2*x)


def flame(draw, center, width, height, time, plain=False):
    cx, cy = center
    palette = ("#df644a", "#ffa751", "#fff1ae") if plain else ("#6550ee", "#e352cf", "#ff9edf", "#fff2f8")
    for index, color in enumerate(palette):
        w, h = width * (1 - index * .205), height * (1 - index * .15)
        sides = []
        for side in (-1, 1):
            points = []
            for i in range(45):
                p = i / 44
                oscillation = (math.sin(time*4.5 + p*5.2) + .48*math.sin(time*5.3 - p*10.2)) * p**1.4
                spread = (.42 + .14*math.sin(15*p + time*4.7 + side)) * math.sin(math.pi*p**.56)**.82
                x = cx + w * (oscillation * .20 + spread * side * (1 - p*.32))
                y = cy - h*p + 7*index
                points.append((x, y))
            sides.append(points)
        draw.polygon(sides[0] + sides[1][::-1], fill=color)
    draw.ellipse((cx-width*.12, cy-16, cx+width*.12, cy+12), fill=palette[-1])


def spark(draw, center, width, height, time, plain=False):
    rng = random.Random(54)
    cx, cy = center
    palette = ("#a55548", "#e18c62", "#ffd799") if plain else ("#604df8", "#d35aff", "#ffbbed", "#fff2f8")
    for index in range(8):
        angle = index * math.tau / 8 + .14 * math.sin(time * 2)
        length = (.33 + .67 * rng.random()) * (1 + .14 * math.sin(time * 7 + index))
        end = (cx + width*math.cos(angle)*length*.59, cy + height*math.sin(angle)*length*.55)
        middle = (cx + (end[0]-cx)*.50 + 10*math.sin(time*8 + index), cy + (end[1]-cy)*.50)
        draw.line((cx, cy, *middle, *end), fill=palette[index % len(palette)], width=max(2, round(width*.035)))
    r = width * .10
    draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill=palette[-1])


class Effects:
    def __init__(self, size, config, area):
        self.config = config
        self.size = size
        self.area = area
        self.shape = {"flame": flame, "spark": spark}[config["subject"]]
        self.spark_y = config["subject"] == "spark"
        rng = random.Random(config.get("seed", 11))
        self.particles = [(rng.random(), rng.random(), rng.random()) for _ in range(30)]

    def draw(self, beat, progress, time):
        image = Image.new("RGB", self.size, "#130d1c")
        ink = Image.new("RGBA", self.size)
        draw = ImageDraw.Draw(ink)
        peak = beat.get("peak", .54)
        windup = smoothstep((progress - peak + .30) / .25) * (1 - smoothstep((progress - peak + .07) / .14))
        release = max(0, 1 - abs(progress - peak) / .155)
        directed_time = time * (1 + .05 * math.sin(time))
        view = beat["view"]
        if view == "compare":
            image_draw = ImageDraw.Draw(image)
            image_draw.line((270, 314, 270, 662), fill="#473453")
            a, b = (139, 541), (400, 541)
            self.shape(draw, a, 160 * (1 + release*.29), 195 * (1 - .30*windup + .28*release), directed_time)
            self.shape(draw, b, 164, 195, time * .95, True)
            for x, tag in ((139, "DIRECTED"), (400, "STEADY")):
                self.area.text(image_draw, (x, 637), tag, 16, "#ddc1df", "mt", "consolab.ttf")
        else:
            y = 474 if self.spark_y else 573
            width = 255 * (1 + .35 * release - .20 * windup)
            height = 262 * (1 - .31*windup + .42*release)
            self.shape(draw, (270, y), width, height, directed_time)
            if view in ("build", "impact"):
                radius = 82 + 90*release
                center = 477
                ruler = ImageDraw.Draw(image)
                ruler.ellipse((270-radius, center-radius, 270+radius, center+radius), outline="#65385f", width=2)
                ruler.line((117, 685, 423, 685), fill="#523853", width=2)
                ruler.line((117, 685, 117+306*progress, 685), fill="#d759ba", width=2)
                tick = 117+306*peak
                ruler.line((tick, 677, tick, 693), fill="#edb4e2", width=2)
            if view == "impact" and release > .06:
                for x, y, level in self.particles:
                    a = x * math.tau
                    dist = 67 + 134 * y * release
                    center = 478
                    px, py = 270 + math.cos(a)*dist, center + math.sin(a)*dist
                    draw.line((px, py, px+math.cos(a)*level*15, py+math.sin(a)*level*15), fill="#eaa2f5", width=2)
        image = Image.alpha_composite(image.convert("RGBA"), ink.filter(ImageFilter.GaussianBlur(13)))
        image.alpha_composite(ink)
        return image.convert("RGB")


COLORS = {"effects": "#ef91d7", "scan": "#77dace", "touch": "#eac679", "survival": "#ffca82"}
SUBHEADS = {
    "effects": {"compare": "TIMING STUDY", "build": "ANTICIPATION", "impact": "ACCENT", "loop": "SETTLE"},
    "scan": {"light": "01   LOW LIGHT", "dots": "02   PROJECTED DOTS", "depth": "03   DEPTH VIEW", "mesh": "04   SURFACE MESH", "done": "SCAN COMPLETE"},
    "touch": {"phone": "DEVICE VIEW", "grid": "ELECTRODE ARRAY", "field": "FIELD ILLUSTRATION", "response": "SENSOR RESPONSE"},
    "survival": {},
}


class Storyboard:
    def __init__(self, config, platform="all"):
        self.config = config
        self.timeline = Timeline(config)
        self.area = SafeArea.for_frame(SIZE, platform)
        self.shade = Image.new("RGBA", SIZE)
        draw = ImageDraw.Draw(self.shade)
        header = self.area.top + 150
        for y in range(header):
            alpha = round(203 * (1 - y/header)**.75)
            draw.line((0, y, 540, y), fill=(9, 12, 20, alpha))
        for y in range(689, 960):
            alpha = round(246 * min(1, (y-689)/142)**.82)
            draw.line((0, y, 540, y), fill=(9, 12, 20, alpha))
        kind = config["kind"]
        if kind == "effects":
            self.scene = Effects(SIZE, config, self.area)
        elif kind == "survival" and "locations" in config:
            from story_scene import StoryScene
            self.scene = StoryScene(SIZE, config)
        elif kind == "survival" and config.get("biome") == "amazon":
            from rainforest import Rainforest
            self.scene = Rainforest(SIZE, config)
        else:
            from scenes3d import Scan, Survival, Touch
            self.scene = {"scan": Scan, "touch": Touch, "survival": Survival}[kind](SIZE, config)

    def frame(self, index, spoken=None):
        beat, progress = self.timeline.at(index)
        spec = beat.config
        kind = self.config["kind"]
        color = COLORS[kind]
        image = self.scene.draw(spec, progress, index / self.timeline.fps)
        image = Image.alpha_composite(image.convert("RGBA"), self.shade)
        draw = ImageDraw.Draw(image)
        area = self.area
        left, right = area.left + 6, area.right - 6
        top = area.top + 8
        area.text(draw, (left, top), self.config["series"], 16, color, face="consolab.ttf", limit=area.width * .53)
        badge = spec.get("badge", SUBHEADS[kind].get(spec.get("view"), ""))
        if badge:
            area.text(draw, (right, top), badge, 13, PALE, "rt", "consolab.ttf", area.width * .41)
        draw.line((left, top + 23, right, top + 23), fill="#495460")
        area.text(draw, (left, top + 34), self.config["title"], 46, PALE, limit=right - left)
        if spec.get("detail"):
            area.text(draw, (area.center, area.bottom - 93), spec["detail"], 15, color, "mt", "consolab.ttf")
        caption(draw, area, spec["line"], spoken)
        progress_y = area.bottom - 6
        draw.line((left, progress_y, right, progress_y), fill="#3c4753", width=2)
        progress_x = left + round((right - left) * (index + 1) / self.timeline.frames)
        draw.line((left, progress_y, progress_x, progress_y), fill=color, width=2)
        return image.convert("RGB")
