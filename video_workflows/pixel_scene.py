"""Frame-driven pixel diagrams. Time and type layout are shared by each mechanism."""

from bisect import bisect_right
from dataclasses import dataclass
import math
import random

from PIL import Image, ImageColor, ImageDraw

from layout import SafeArea

TAU = math.tau
INK = "#0d1528"
DEEP = "#141f37"
PAPER = "#fff0c5"
FAINT = "#9daecb"
GOLD = "#ffc568"
MINT = "#6de6d0"
SIZE = (360, 640)


@dataclass(frozen=True)
class State:
    beat: dict
    progress: float
    turns: float
    rpm: float
    scale: float


class Timeline:
    def __init__(self, config):
        self.ratio = config["shaft_per_turn"]
        self.starts, self.starts_at_turn = [], []
        time, turns = 0.0, 0.0
        self.beats = config["beats"]
        for beat in self.beats:
            turns = beat.get("reset_turns", turns)
            self.starts.append(time)
            self.starts_at_turn.append(turns)
            time += beat["seconds"]
            turns += self.advance(beat, 1)
        self.duration = time

    def advance(self, beat, p):
        r, end_r = beat["rpm"]
        s, end_s = beat["speed"]
        dr, ds = end_r - r, end_s - s
        return beat["seconds"] * (r * s * p + (r * ds + dr * s) * p**2 / 2 + dr * ds * p**3 / 3) / (60 * self.ratio)

    def angle(self, time):
        time = min(self.duration, max(0, time))
        index = bisect_right(self.starts, time + 1e-9) - 1
        beat = self.beats[index]
        p = max(0, (time - self.starts[index]) / beat["seconds"])
        rpm = beat["rpm"][0] + (beat["rpm"][1] - beat["rpm"][0]) * p
        scale = beat["speed"][0] + (beat["speed"][1] - beat["speed"][0]) * p
        return State(beat, p, self.starts_at_turn[index] + self.advance(beat, p), rpm, scale)


def cis(angle):
    return complex(math.cos(angle), math.sin(angle))


def housing(angle):
    # An apex traces this epitrochoid. The eccentric shaft turns three times per rotor turn.
    return 92 * cis(angle) + 17 * cis(3 * angle)


def tooth_ring(center, inner, outer, teeth, offset=0):
    return [center + (outer if index % 4 in (1, 2) else inner) * cis(offset + index * TAU / (4 * teeth))
            for index in range(4 * teeth)]


PHASES = ("INTAKE", "COMPRESSION", "POWER", "EXHAUST")
COLORS = (MINT, "#b4a2ff", GOLD, "#fc8663")
GAS = ("#274e55", "#473d63", "#6e342d", "#553c42")
SPIN = -1.08
HOUSING = tuple(housing(TAU * i / 192) for i in range(192))


def phase(angle):
    return int(((angle / TAU + 0.25) % 1) * 4)


def rotor_geometry(angle):
    center = 17 * cis(3 * angle)
    for side in range(3):
        a = angle + side * TAU / 3
        b = a + TAU / 3
        start, end = housing(a), housing(b)
        control = center + 70 * cis((a + b) / 2)
        edge = [(1 - p)**2 * start + 2 * p * (1 - p) * control + p**2 * end
                for p in (index / 24 for index in range(25))]
        cavity = [housing(a + (b - a) * index / 48) for index in range(49)] + edge[-2:0:-1]
        yield (a + b) / 2, edge, cavity


class Projector:
    def __init__(self, zoom, angle, center=(176, 307)):
        self.center = complex(*center)
        self.transform = zoom * cis(angle)

    def point(self, value):
        position = self.center + value * self.transform
        return round(position.real), round(position.imag)

    def path(self, values):
        return [self.point(point) for point in values]


def dot(draw, xy, radius, fill):
    x, y = xy
    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)


def plate_texture(size, seed):
    canvas = Image.new("RGB", size)
    draw = ImageDraw.Draw(canvas)
    for y in range(size[1]):
        mix = max(0, 1 - abs(y - 275) / 305)
        draw.line((0, y, size[0], y), fill=(10 + round(12 * mix), 17 + round(13 * mix), 33 + round(18 * mix)))
    for x in range(12, size[0], 16):
        draw.line((x, 0, x, size[1]), fill="#202d47")
    for y in range(0, size[1], 16):
        draw.line((0, y, size[0], y), fill="#202d47")
    rng = random.Random(seed)
    for _ in range(730):
        x, y = rng.randrange(size[0]), rng.randrange(size[1])
        draw.point((x, y), fill=rng.choice(("#26334d", "#10192c", "#324059")))
    return canvas


class Wankel:
    def __init__(self, seed):
        rng = random.Random(seed)
        self.dust = [(rng.random(), rng.random(), rng.randrange(1, 3)) for _ in range(128)]
        self.stipple = [(radius * cis(angle), rng.choice(("#f6d794", "#b98d55", "#ecc480")))
                        for radius, angle in ((1 + rng.random() * .23, rng.random() * TAU) for _ in range(240))]

    def draw(self, canvas, scale, turns, time, highlight, beat):
        draw = ImageDraw.Draw(canvas)
        p = Projector(scale, SPIN)
        angle = TAU * (turns % 1)
        for parameter, tint in ((5.69, MINT), (3.90, "#e48765")):
            port = housing(parameter)
            outward = port / abs(port)
            tip = port + outward * 35 + outward * (14j if parameter > 5 else -11j)
            path = p.path([port, port + outward * 19, tip])
            draw.line(path, fill="#0a101d", width=round(19 * scale), joint="curve")
            draw.line(path, fill="#9b7956", width=round(15 * scale), joint="curve")
            draw.line(path, fill="#302c3b", width=round(10 * scale), joint="curve")
            draw.line(path, fill=tint, width=max(1, round(scale)))
            dot(draw, path[-1], max(2, round(2.4 * scale)), tint)

        plug = housing(math.pi / 2)
        plug_path = p.path([plug - 3j, plug + 44j])
        draw.line(plug_path, fill=INK, width=round(19 * scale))
        draw.line(plug_path, fill="#d4dbe4", width=round(13 * scale))
        for shift in (20, 25, 30, 35, 40):
            draw.line(p.path([plug + complex(-7, shift), plug + complex(7, shift)]), fill="#7f849c", width=max(1, round(2 * scale)))
        dot(draw, plug_path[-1], max(2, round(2.7 * scale)), GOLD)

        outer = p.path([point * 1.25 for point in HOUSING])
        shadow = [(x + 8, y + 10) for x, y in outer]
        draw.polygon(shadow, fill="#080e1d")
        draw.polygon(outer, fill="#7f6149", outline="#141829", width=max(1, round(3 * scale)))
        draw.polygon(p.path([point * 1.20 for point in HOUSING]), fill="#d4ab6b", outline="#ffdc9b", width=max(1, round(2 * scale)))
        draw.polygon(p.path([point * 1.13 for point in HOUSING]), fill="#ffe1a1", outline="#9e7d60", width=max(1, round(scale)))
        for position, tint in self.stipple:
            if abs(position) > 1.02:
                u = housing(math.atan2(position.imag, position.real)) * abs(position)
                draw.point(p.point(u), fill=tint)
        for i in range(12):
            screw = housing((i + 0.5) * TAU / 12) * 1.12
            x, y = p.point(screw)
            dot(draw, (x, y), max(1, round(scale * 2.25)), "#3a3440")
            draw.point((x - 1, y - 1), fill="#d6a95f")
        draw.polygon(p.path([point * 1.025 for point in HOUSING]), fill="#262437", outline="#37364d", width=max(1, round(3 * scale)))

        sides = list(rotor_geometry(angle))
        for index, (center_angle, _, cavity) in enumerate(sides):
            stage = phase(center_angle)
            polygon = p.path(cavity)
            active = ((center_angle / TAU - 0.25) % 1) < 0.043
            tracked = beat.get("mark_chamber") and index == 0
            gas_color = GAS[stage]
            if tracked:
                base = ImageColor.getrgb(gas_color)
                light = ImageColor.getrgb(COLORS[stage])
                strength = .44 if active else .26
                gas_color = tuple(round(a + (b - a) * strength) for a, b in zip(base, light))
            draw.polygon(polygon, fill=gas_color)
            if tracked:
                draw.line([*polygon, polygon[0]], fill=COLORS[stage], width=max(1, round(1.25 * scale)))
            mask = Image.new("1", SIZE)
            ImageDraw.Draw(mask).polygon(polygon, fill=1)
            x0, y0, x1, y1 = mask.getbbox() or (0, 0, 0, 0)
            color = "#fff0b5" if active else COLORS[stage]
            if highlight is not None and index != 0:
                color = GAS[(stage + 1) % len(GAS)]
            for dx, dy, radius in self.dust:
                x = int(x0 + (x1 - x0) * ((dx + time * (0.06 + 0.025 * stage)) % 1))
                y = int(y0 + (y1 - y0) * ((dy - 0.031 * time) % 1))
                if x < SIZE[0] and y < SIZE[1] and mask.getpixel((x, y)):
                    draw.point((x, y), fill=color)
                    if radius > 1 and (active or (dx < 0.26 and (highlight is None or index == 0))):
                        if x > 0 and mask.getpixel((x - 1, y)):
                            draw.point((x - 1, y), fill="#ff9b4f" if active else color)
                        if y > 0 and mask.getpixel((x, y - 1)):
                            draw.point((x, y - 1), fill=color)

        rotor = [point for _, side, _ in sides for point in side[:-1]]
        center = 17 * cis(3 * angle)
        draw.polygon(p.path(rotor), fill="#514d74", outline="#252638", width=max(1, round(3 * scale)))
        draw.polygon(p.path([center + (point - center) * .92 for point in rotor]),
                     fill="#8786a8", outline="#b6b8d2", width=max(1, round(1.2 * scale)))
        draw.polygon(p.path([center + (point - center) * .76 for point in rotor]), fill="#777a9d")
        for i, (_, edge, _) in enumerate(sides):
            tip = edge[0]
            pin = center + (tip - center) * .89
            dot(draw, p.point(pin), max(2, round(scale * 3.4)), (MINT, GOLD, "#c1a9ff")[i])
            draw.line(p.path([center + (point - center) * .95 for point in edge[3:11]]),
                      fill="#d7d8e9", width=max(1, round(scale)))
        if beat.get("mark_chamber"):
            mark = p.path(sides[0][1][3:-3])
            draw.line(mark, fill="#fff2bf", width=max(1, round(2.1 * scale)))
            dot(draw, mark[len(mark) // 2], max(2, round(3.4 * scale)), "#fff2bf")
        elif highlight is not None:
            mark = p.path(sides[0][1][2:-2])
            draw.line(mark, fill=COLORS[highlight], width=max(1, round(1.5 * scale)))
        draw.polygon(p.path(tooth_ring(center, 27, 31, 19, angle)), fill="#383f60", outline="#b0b5d4")
        dot(draw, p.point(0), max(3, round(17 * scale)), "#34394f")
        dot(draw, p.point(0), max(2, round(13 * scale)), "#a3a9c3")
        draw.line(p.path([-9 * cis(3 * angle), 9 * cis(3 * angle)]), fill="#252944", width=max(2, round(3 * scale)))
        if any(((mid / TAU - 0.25) % 1) < .030 for mid, _, _ in sides):
            x, y = p.point(plug - 5j)
            if beat.get("mark_chamber") and highlight == 2:
                for dx, dy in ((13, -6), (5, -13), (2, 10), (-10, 4), (-9, -7)):
                    draw.line((x, y, x + dx, y + dy), fill="#ffae60", width=2)
                dot(draw, (x, y), 4, "#ff8c59")
            for dx, dy in ((9, -3), (4, -8), (1, 7), (-6, -3)):
                draw.line((x, y, x + dx, y + dy), fill=GOLD, width=1)
            dot(draw, (x, y), 2, "#fff3c9")


class Cam:
    """Example of a different moving subject using the same cards, rate and audio."""

    def draw(self, canvas, scale, turns, time, highlight, beat):
        draw = ImageDraw.Draw(canvas)
        p = Projector(scale, 0, (180, 297))
        angle = turns * TAU
        pin = 31 * cis(angle)
        draw.rounded_rectangle((*p.point(complex(-101, -77)), *p.point(complex(101, 74))),
                               radius=12, fill="#352c42", outline="#c59e67", width=3)
        dot(draw, p.point(0j), round(60 * scale), "#5a5875")
        dot(draw, p.point(0j), round(51 * scale), "#9799b2")
        dot(draw, p.point(0j), round(9 * scale), "#38334b")
        sx = pin.real
        draw.rounded_rectangle((*p.point(complex(sx - 13, -59)), *p.point(complex(sx + 13, 59))),
                               radius=4, fill="#4a414d", outline=GOLD, width=3)
        dot(draw, p.point(pin), max(3, round(8 * scale)), MINT if highlight == 0 else "#a6bfbf")
        draw.line(p.path([complex(sx, 59), complex(sx, 98)]), fill=GOLD, width=8)
        draw.line(p.path([complex(-85, 103), complex(85, 103)]), fill="#6d7089", width=14)
        draw.line(p.path([complex(sx - 38, 103), complex(sx + 38, 103)]), fill=GOLD if highlight == 2 else "#b8935f", width=11)
        for x in range(-75, 76, 15):
            draw.line(p.path([complex(x, 106), complex(x, 116)]), fill=PAPER, width=2)


class Clipper:
    def __init__(self, config):
        self.variant = config.get("variant", "clipper")

    def draw(self, canvas, scale, turns, time, highlight, beat):
        draw = ImageDraw.Draw(canvas)
        view = beat["view"]
        center = (179, 306)
        p = Projector(scale, 0, center)
        angle = TAU * (turns % 1)
        stroke = math.cos(angle)
        shell = "#c66651" if self.variant == "clipper" else "#496ba6"
        top = (151, 102, 12) if view == "teeth" else (85, 66, 8)

        def polygon(points, fill, edge=None, line=1):
            draw.polygon(p.path([complex(x, y) for x, y in points]), fill=fill, outline=edge, width=line)

        def box(bounds, color, edge=None, radius=5):
            a, b, c, d = bounds
            draw.rounded_rectangle((*p.point(complex(a, b)), *p.point(complex(c, d))), fill=color, outline=edge, radius=radius)

        def teeth(half, y, length, step, slide, fill):
            if self.variant == "saw":
                sample = [(-half, y + length)]
                for x in range(-half, half, step):
                    sample.extend([(x, y + length), (x + step, y)])
                sample.extend([(half, y + length), (half, y + length + 13), (-half, y + length + 13)])
                polygon([(x + slide, h) for x, h in sample], fill, "#273143", 1)
            else:
                sample = [(-half, y + length)]
                for x in range(-half, half-step+1, step):
                    sample.extend([(x, y + length), (x + step*.22, y), (x + step*.60, y), (x + step*.77, y + length)])
                sample.extend([(half, y + length), (half, y + length + 15), (-half, y + length + 15)])
                polygon([(x + slide, h) for x, h in sample], fill, "#273143", 1)

        if view in ("tool", "power"):
            polygon([(-65, -80), (-41, 111), (-24, 132), (34, 132), (52, 112), (65, -80), (50, -104), (-50, -104)], "#24283b", "#a59b93", 3)
            body = [(-61, -86), (-43, 106), (-24, 121), (28, 121), (43, 104), (60, -86), (48, -103), (-49, -103)]
            if view == "tool":
                polygon(body, shell, "#f3cf9c", 2)
                polygon([(-55, -85), (-37, 90), (-35, 112), (-45, 103), (-60, -86)], "#e4af8a")
                box((-15, -19, 15, 34), "#2b3042", "#a29492", 8)
                box((-6, -5, 6, 12), "#c8d9d7", radius=3)
            else:
                box((-43, -82, 43, 68), "#15233b", "#6a7991", 14)
                box((-24, -69, 24, -14), "#857f9b", "#c8c5cd", 9)
                box((-20, 14, 20, 66), "#438777", "#b6d69d", 10)
                box((-15, 21, 15, 60), "#70ae85", radius=8)
                box((-17, -6, 17, 10), "#edba61", radius=5)
                for k in range(4):
                    y = 64 - ((time * 48 + k * 18) % 123)
                    dot(draw, p.point(complex(0, y)), 2, MINT)
        if view in ("tool", "power", "teeth"):
            width, y, step = top
            y = -y - (34 if view != "teeth" else -48)
            teeth(width, y, step * 2.0, step, 0, "#d09c52")
            teeth(width - step, y + step*.72, step*1.45, step, stroke * step * .50, "#f2d597")
            if view == "teeth":
                for i in range(-5, 6):
                    x = i * 21
                    draw.line(p.path([complex(x, -100), complex(x + 5 + stroke * 3, y + 22)]), fill="#8899b8", width=2)
                box((-127, 48, 127, 83), "#29334b", "#556889")
                draw.line(p.path([complex(-94, 64), complex(94, 64)]), fill="#9687a7", width=2)
                dot(draw, p.point(complex(stroke * 84, 64)), 4, GOLD)
        if view == "cam":
            pin = 34 * cis(angle)
            dot(draw, p.point(33j), round(84*scale), "#313b54")
            dot(draw, p.point(33j), round(68*scale), "#8793ac")
            dot(draw, p.point(33j), round(14*scale), "#52667e")
            x = pin.real
            box((x-15, -29, x+15, 96), "#3c3044", GOLD, 7)
            box((x-6, -18, x+6, 84), "#222c44", "#ca9662", 5)
            dot(draw, p.point(pin+33j), round(7*scale), MINT)
            polygon([(x-7, -32), (x+7, -32), (x+7, -73), (x-7, -73)], "#b07e62", GOLD)
            teeth(128, -125, 18, 13, 0, "#bc945a")
            teeth(112, -111, 12, 13, x, "#f2cc80")


class OilRig:
    def __init__(self, config, area):
        self.seed = config.get("seed", 88)
        self.area = area
        rng = random.Random(self.seed)
        self.sediment = [(rng.uniform(-140, 140), rng.uniform(-80, 100), rng.choice(("#1d2b45", "#16233b", "#223554"))) for _ in range(60)]
        self.mud_cuttings = [(rng.uniform(-18, 18), rng.uniform(0, 1), rng.choice(("#8a7967", "#5c4d3c", "#a89984", "#6d6255"))) for _ in range(40)]
        self.pore_droplets = [(rng.uniform(-135, 135), rng.uniform(-35, 95), rng.choice(("#111116", "#ffd54f", "#d97706", "#27272a"))) for _ in range(85)]
        self.starts = []
        t = 0.0
        for b in config.get("beats", []):
            self.starts.append(t)
            t += b["seconds"]

    def draw(self, canvas, scale, turns, time, highlight, beat):
        draw = ImageDraw.Draw(canvas)

        def label(draw, xy, value, color=PAPER, size=12, anchor="lt"):
            self.area.text(draw, xy, value, size, color, anchor, "consolab.ttf")

        view = beat.get("view", "platform")
        center = (180, 297)
        p = Projector(scale, 0, center)
        angle = TAU * (turns % 1)
        b_idx = bisect_right(self.starts, time + 1e-9) - 1 if self.starts else 0
        b_start = self.starts[b_idx] if 0 <= b_idx < len(self.starts) else 0.0
        progress = min(1.0, max(0.0, (time - b_start) / max(0.001, beat.get("seconds", 5.0))))
        is_slowmo = beat.get("speed", [1.0, 1.0])[0] < 0.1

        def polygon(points, fill, edge=None, line=1):
            draw.polygon(p.path([complex(x, y) for x, y in points]), fill=fill, outline=edge, width=line)

        def box(bounds, color, edge=None, radius=4):
            a, b, c, d = bounds
            draw.rounded_rectangle((*p.point(complex(a, b)), *p.point(complex(c, d))), fill=color, outline=edge, radius=radius)

        def rect(bounds, color, edge=None, width=1):
            a, b, c, d = bounds
            draw.rectangle((*p.point(complex(a, b)), *p.point(complex(c, d))), fill=color, outline=edge, width=width)

        if view == "platform":
            rect((-170, -145, 170, -10), "#0a1329")
            rect((-170, -10, 170, 145), "#09172e")
            rect((-170, 115, 170, 145), "#1c2536")

            wave = [complex(x, -10 + 2.5 * math.sin(x * 0.08 + time * 3.5)) for x in range(-165, 166, 6)]
            draw.line(p.path(wave), fill="#2563eb", width=2)

            heave = 2.2 * math.sin(time * 1.8)

            box((-115, 34 + heave, -45, 52 + heave), "#b45309", "#451a03", 4)
            box((45, 34 + heave, 115, 52 + heave), "#b45309", "#451a03", 4)

            rect((-95, -20 + heave, -65, 36 + heave), "#f59e0b", "#78350f", 2)
            rect((65, -20 + heave, 95, 36 + heave), "#f59e0b", "#78350f", 2)

            draw.line(p.path([complex(-65, -15 + heave), complex(65, 34 + heave)]), fill="#d97706", width=3)
            draw.line(p.path([complex(65, -15 + heave), complex(-65, 34 + heave)]), fill="#d97706", width=3)

            box((-130, -32 + heave, 130, -18 + heave), "#334155", "#f59e0b", 2)

            box((-125, -55 + heave, -75, -32 + heave), "#e2e8f0", "#64748b", 2)
            draw.line(p.path([complex(-135, -45 + heave), complex(-125, -45 + heave)]), fill=GOLD, width=2)

            draw.line(p.path([complex(90, -32 + heave), complex(120, -75 + heave)]), fill="#f59e0b", width=3)
            draw.line(p.path([complex(120, -75 + heave), complex(120, -45 + heave)]), fill="#94a3b8", width=1)

            polygon([(-26, -32 + heave), (26, -32 + heave), (12, -135 + heave), (-12, -135 + heave)], "#1e293b", "#f59e0b", 2)
            for y_t in range(int(-125 + heave), int(-35 + heave), 22):
                span = 14 + (y_t - (-135 + heave)) * 0.12
                draw.line(p.path([complex(-span, y_t), complex(span, y_t)]), fill="#f59e0b", width=1)
                draw.line(p.path([complex(-span, y_t), complex(span, y_t + 22)]), fill="#d97706", width=1)

            box((-12, -142 + heave, 12, -135 + heave), "#dc2626", "#7f1d1d", 2)
            if int(time * 3) % 2 == 0:
                dot(draw, p.point(complex(0, -144 + heave)), 3, "#f87171")

            rect((-4, -18 + heave, 4, 115), "#64748b", "#334155", 1)

            box((-20, 112, 20, 126), "#334155", "#94a3b8", 2)
            box((-10, 126, 10, 140), "#1e293b", "#475569", 2)

            label(draw, p.point(complex(30, -115 + heave)), "DERRICK", GOLD, 9)
            label(draw, p.point(complex(10, 45)), "MARINE RISER", MINT, 9)
            label(draw, p.point(complex(26, 118)), "SEABED WELLHEAD", PAPER, 9)

        elif view == "derrick":
            rect((-135, -140, -100, 135), "#1e293b", "#f59e0b", 2)
            rect((100, -140, 135, 135), "#1e293b", "#f59e0b", 2)
            for y_f in range(-130, 120, 35):
                draw.line(p.path([complex(-135, y_f), complex(-100, y_f + 35)]), fill="#d97706", width=1)
                draw.line(p.path([complex(100, y_f), complex(135, y_f + 35)]), fill="#d97706", width=1)
                draw.line(p.path([complex(-100, y_f), complex(100, y_f)]), fill="#334155", width=1)

            draw.line(p.path([complex(-45, -140), complex(-45, 80)]), fill="#64748b", width=2)
            draw.line(p.path([complex(45, -140), complex(45, 80)]), fill="#64748b", width=2)

            draw.line(p.path([complex(-12, -140), complex(-12, -65)]), fill="#94a3b8", width=2)
            draw.line(p.path([complex(12, -140), complex(12, -65)]), fill="#94a3b8", width=2)
            box((-28, -65, 28, -25), "#d97706", "#78350f", 4)
            for x_p in (-14, 0, 14):
                dot(draw, p.point(complex(x_p, -45)), 5, "#475569")

            box((-38, -25, 38, 26), "#0284c7", "#0369a1", 4)
            rect((-28, -15, 28, 15), "#0f172a")
            for fin in range(-24, 25, 6):
                draw.line(p.path([complex(fin, -15), complex(fin, 15)]), fill="#38bdf8", width=1)

            box((-24, 26, 24, 48), "#334155", "#64748b", 2)

            rect((-10, 48, 10, 135), "#94a3b8", "#1e293b", 1)
            spin_offset = (turns * 45) % 15
            for y_s in range(50, 130, 15):
                draw.line(p.path([complex(-9, y_s + spin_offset), complex(9, y_s + spin_offset - 5)]), fill="#475569", width=2)
                draw.line(p.path([complex(-9, y_s + spin_offset), complex(9, y_s + spin_offset - 5)]), fill=GOLD, width=1)

            box((-140, 80, 140, 135), "#0f172a", "#475569", 2)
            box((-50, 78, 50, 92), "#475569", "#f59e0b", 2)
            box((-22, 78, 22, 92), "#1e293b", GOLD, 1)

            box((80, 95, 125, 125), "#1e293b", "#38bdf8", 2)
            label(draw, p.point(complex(102, 100)), "TORQUE", "#38bdf8", 7, "mt")
            label(draw, p.point(complex(102, 110)), f"{int(beat['rpm'][0]*2.8)} kNm", PAPER, 8, "mt")

            label(draw, p.point(complex(45, -5)), "TOP DRIVE MOTOR", GOLD, 9)
            label(draw, p.point(complex(16, 62)), "ROTATING STRING", MINT, 9)
            label(draw, p.point(complex(-110, 95)), "DRILL FLOOR", PAPER, 9)

        elif view == "bop":
            rect((-170, -145, 170, 145), "#061325")
            for x_s, y_s, col in self.sediment:
                draw.point(p.point(complex(x_s, y_s)), fill=col)

            rect((-150, 95, 150, 140), "#1c2635", "#334155")

            box((-55, 68, 55, 96), "#334155", "#64748b", 3)

            box((-50, 25, 50, 62), "#1e293b", "#475569", 3)
            box((-45, 32, -20, 55), "#475569")
            box((20, 32, 45, 55), "#475569")

            box((-78, -25, 78, 18), "#1f2937", "#f59e0b", 3)
            box((-75, -18, -36, 11), "#0284c7", "#38bdf8", 2)
            box((36, -18, 75, 11), "#0284c7", "#38bdf8", 2)
            rect((-15, -25, 15, 18), "#0b0f17")

            ram_shift = min(8.0, progress * 10.0) if is_slowmo else 0.0
            draw.line(p.path([complex(-55, -3), complex(-36 + ram_shift, -3)]), fill="#38bdf8", width=4)
            draw.line(p.path([complex(55, -3), complex(36 - ram_shift, -3)]), fill="#38bdf8", width=4)
            polygon([(-36 + ram_shift, -12), (-16 + ram_shift, -12), (-8 + ram_shift, 0), (-16 + ram_shift, 12), (-36 + ram_shift, 12)], "#f1f5f9", "#cbd5e1", 1)
            polygon([(36 - ram_shift, -12), (16 - ram_shift, -12), (8 - ram_shift, 0), (16 - ram_shift, 12), (36 - ram_shift, 12)], "#f1f5f9", "#cbd5e1", 1)

            box((-48, -75, 48, -32), "#1e293b", "#64748b", 8)
            box((-28, -70, 28, -37), "#0f172a", "#d97706", 4)

            for y_b in (-60, -38, -16, 6):
                box((-108, y_b, -84, y_b + 16), "#eab308", "#713f12", 2)
                box((84, y_b, 108, y_b + 16), "#eab308", "#713f12", 2)
                draw.line(p.path([complex(-84, y_b + 8), complex(-78, y_b + 8)]), fill="#cbd5e1", width=1)
                draw.line(p.path([complex(84, y_b + 8), complex(78, y_b + 8)]), fill="#cbd5e1", width=1)

            if is_slowmo and ram_shift >= 8.0:
                rect((-6, -135, 6, -12), "#94a3b8", "#1e293b", 1)
                rect((-6, 12, 6, 115), "#94a3b8", "#1e293b", 1)
                draw.line(p.path([complex(-1, -12), complex(-1, 12)]), fill="#ef4444", width=2)
                dot(draw, p.point(complex(0, 0)), 3, "#f87171")
            else:
                rect((-6, -135, 6, 115), "#94a3b8", "#1e293b", 1)

            dot(draw, p.point(complex(-60, 45)), 3, MINT)
            dot(draw, p.point(complex(60, 45)), 3, MINT)

            label(draw, p.point(complex(0, -92)), "ANNULAR PACKER", PAPER, 9, "mt")
            label(draw, p.point(complex(0, -3)), "BLIND SHEAR RAMS", GOLD, 8, "mt")
            label(draw, p.point(complex(0, 110)), "SEABED WELLHEAD", FAINT, 9, "mt")
            if is_slowmo:
                status_text = "[ SHEAR BLADES SEALED ]" if ram_shift >= 8.0 else "[ HYDRAULIC ACTUATION ]"
                status_color = "#ef4444" if ram_shift >= 8.0 else "#38bdf8"
                label(draw, p.point(complex(0, -28)), status_text, status_color, 8, "mt")

        elif view == "mud":
            rect((-160, -145, -45, 145), "#261c16", "#453225")
            rect((45, -145, 160, 145), "#261c16", "#453225")
            for y_l in (-100, -50, 0, 50, 100):
                draw.line(p.path([complex(-160, y_l), complex(-45, y_l)]), fill="#5c4434", width=2)
                draw.line(p.path([complex(45, y_l), complex(160, y_l)]), fill="#5c4434", width=2)

            rect((-45, -145, -39, 145), "#475569")
            rect((39, -145, 45, 145), "#475569")
            rect((-39, -145, 39, 145), "#0b121e")

            rect((-14, -145, 14, 108), "#475569", "#94a3b8", 1)
            rect((-7, -145, 7, 108), "#064e3b")

            for i in range(14):
                y_m = ((time * 160 + i * 22) % 250) - 140
                dot(draw, p.point(complex(0, y_m)), 2.5, MINT)

            polygon([(-18, 108), (18, 108), (13, 126), (-13, 126)], "#334155", "#94a3b8", 1)
            draw.line(p.path([complex(-6, 122), complex(-26, 112)]), fill="#38bdf8", width=3)
            draw.line(p.path([complex(6, 122), complex(26, 112)]), fill="#38bdf8", width=3)

            for i, (dx, p_seed, col) in enumerate(self.mud_cuttings):
                y_c = 115 - ((time * 85 + i * 15) % 255)
                side_x = (26 if i % 2 == 0 else -26) + dx * 0.35
                dot(draw, p.point(complex(side_x, y_c)), 2, col)
                if i % 3 == 0:
                    dot(draw, p.point(complex(side_x + 1, y_c - 1)), 1, MINT)

            label(draw, p.point(complex(0, -95)), "MUD INJECT \u2193", MINT, 8, "mt")
            label(draw, p.point(complex(-95, -25)), "ANNULUS \u2191", GOLD, 9, "mt")
            label(draw, p.point(complex(-95, -10)), "+ CUTTINGS", FAINT, 8, "mt")
            label(draw, p.point(complex(95, -25)), "ROCK STRATA", PAPER, 9, "mt")
            label(draw, p.point(complex(0, 132)), "NOZZLE JETS", "#38bdf8", 8, "mt")

        elif view == "bit":
            rect((-160, 42, 160, 145), "#362419", "#573d2d")
            for y_r in (65, 95, 125):
                draw.line(p.path([complex(-160, y_r), complex(160, y_r)]), fill="#6b4c37", width=2)

            rect((-38, -145, 38, -35), "#334155", "#64748b", 2)
            draw.line(p.path([complex(-38, -120), complex(-25, -60)]), fill="#94a3b8", width=4)
            draw.line(p.path([complex(25, -120), complex(38, -60)]), fill="#94a3b8", width=4)

            polygon([(-44, -35), (44, -35), (32, 10), (-32, 10)], "#475569", "#94a3b8", 2)

            polygon([(-8, 8), (8, 8), (14, 44), (-14, 44)], "#0ea5e9", None)
            dot(draw, p.point(complex(0, 10)), 3, "#38bdf8")

            polygon([(-38, 8), (-8, 12), (-18, 46), (-42, 40)], "#1e293b", "#cbd5e1", 2)
            polygon([(38, 8), (8, 12), (18, 46), (42, 40)], "#1e293b", "#cbd5e1", 2)
            polygon([(-12, 16), (12, 16), (8, 48), (-8, 48)], "#334155", "#94a3b8", 2)

            t_spin = (turns * 4) % 1
            for i in range(5):
                t_x_l = -36 + i * 6 + t_spin * 5
                draw.line(p.path([complex(t_x_l, 41), complex(t_x_l + 2, 47)]), fill=GOLD, width=2)
                t_x_r = 14 + i * 6 - t_spin * 5
                draw.line(p.path([complex(t_x_r, 41), complex(t_x_r + 2, 47)]), fill=GOLD, width=2)

            for dx, dy in ((-25, 48), (-10, 52), (15, 49), (28, 51)):
                dot(draw, p.point(complex(dx, dy)), 2, GOLD)
                draw.line(p.path([complex(dx, dy), complex(dx + 4, dy + 6)]), fill="#ffedd5", width=1)

            if is_slowmo:
                draw.line(p.path([complex(-25, 52), complex(-38, 68), complex(-52, 75)]), fill="#f59e0b", width=2)
                draw.line(p.path([complex(15, 52), complex(32, 70), complex(45, 82)]), fill="#f59e0b", width=2)
                draw.line(p.path([complex(-10, 55), complex(-8, 72), complex(-20, 88)]), fill="#cbd5e1", width=1)
                draw.line(p.path([complex(28, 54), complex(38, 64), complex(58, 66)]), fill="#cbd5e1", width=1)
                for c_i, (c_x, c_y) in enumerate(((-32, 46), (-18, 56), (12, 54), (35, 48))):
                    dot(draw, p.point(complex(c_x + (progress * 14) % 8 - 4, c_y + (progress * 10) % 8)), 2, "#fbbf24")
                label(draw, p.point(complex(0, 122)), "[ ROCK FORMATION FRACTURE ]", "#f59e0b", 8, "mt")

            label(draw, p.point(complex(0, -95)), "DRILL COLLAR", FAINT, 9, "mt")
            label(draw, p.point(complex(0, -50)), "TRI-CONE BIT", GOLD, 9, "mt")
            label(draw, p.point(complex(0, 85)), "MUD JET FLUSH", MINT, 8, "mt")
            label(draw, p.point(complex(0, 105)), "CRUSHING STRATA", PAPER, 9, "mt")

        elif view == "flow":
            rect((-160, -145, 160, -45), "#0f172a", "#1e293b")
            draw.line(p.path([complex(-160, -45), complex(160, -45)]), fill="#334155", width=3)

            rect((-160, -45, 160, 145), "#271b12", "#4a3321")
            for x_p, y_p, col in self.pore_droplets:
                draw.point(p.point(complex(x_p, y_p)), fill=col)

            rect((-30, -145, -24, 145), "#475569")
            rect((24, -145, 30, 145), "#475569")
            rect((-18, -145, 18, 145), "#09090b")

            for y_h in (-20, 12, 44, 76, 108):
                draw.line(p.path([complex(-55, y_h), complex(-24, y_h)]), fill=GOLD, width=3)
                draw.line(p.path([complex(24, y_h), complex(55, y_h)]), fill=GOLD, width=3)
                dot(draw, p.point(complex(-24, y_h)), 2.5, "#f59e0b")
                dot(draw, p.point(complex(24, y_h)), 2.5, "#f59e0b")

            for i in range(16):
                y_oil = 135 - ((time * 190 + i * 18) % 275)
                x_oil = (i % 5 - 2) * 3
                draw.line(p.path([complex(x_oil, y_oil), complex(x_oil, y_oil - 10)]), fill=GOLD if i % 3 == 0 else "#1c1917", width=3)
                if i % 4 == 0:
                    dot(draw, p.point(complex(x_oil, y_oil - 6)), 2, "#fde68a")

            label(draw, p.point(complex(0, -85)), "CRUDE OIL SURGE \u2191", GOLD, 9, "mt")
            label(draw, p.point(complex(75, 45)), "PERFORATIONS", PAPER, 8, "lt")
            label(draw, p.point(complex(-145, 45)), "POROUS RESERVOIR", PAPER, 8, "lt")


class CarEngine:
    def __init__(self, config, area):
        self.seed = config.get("seed", 42)
        self.area = area
        self.opening = None
        if config.get("cinematic_intro"):
            from car_opening import HighwayOpening
            self.opening = HighwayOpening(self.seed)
            self.cutaway_plate = plate_texture(SIZE, self.seed)
        rng = random.Random(self.seed)
        self.stars = [(rng.uniform(-170, 170), rng.uniform(-140, -40), rng.choice(("#64748b", "#94a3b8", "#cbd5e1"))) for _ in range(35)]
        self.sparks = [(rng.uniform(-25, 25), rng.uniform(-10, 30), rng.choice((GOLD, "#ffedd5", "#f97316", "#ef4444"))) for _ in range(40)]
        self.fuel_particles = [(rng.uniform(-40, 40), rng.uniform(0, 1), rng.choice((MINT, "#38bdf8", "#0284c7", "#e0f2fe"))) for _ in range(60)]
        self.exhaust_particles = [(rng.uniform(-35, 35), rng.uniform(0, 1), rng.choice(("#ea580c", "#dc2626", "#78716c", "#44403c"))) for _ in range(50)]
        self.starts = []
        t = 0.0
        for b in config.get("beats", []):
            self.starts.append(t)
            t += b["seconds"]

    def draw(self, canvas, scale, turns, time, highlight, beat, *, cut_progress=None):
        draw = ImageDraw.Draw(canvas)

        def label(draw, xy, value, color=PAPER, size=12, anchor="lt"):
            self.area.text(draw, xy, value, size, color, anchor, "consolab.ttf")

        view = beat.get("view", "highway")
        center = (180, 297)
        p = Projector(scale, 0, center)
        angle = TAU * (turns % 1)
        b_idx = bisect_right(self.starts, time + 1e-9) - 1 if self.starts else 0
        b_start = self.starts[b_idx] if 0 <= b_idx < len(self.starts) else 0.0
        progress = min(1.0, max(0.0, (time - b_start) / max(0.001, beat.get("seconds", 5.0))))
        if cut_progress is not None:
            progress = cut_progress

        if self.opening and view in ("highway", "hood_zoom"):
            x, y = self.opening.draw(canvas, time, progress, view, beat.get("return", False))
            if view == "hood_zoom" and progress >= .57:
                radius = 18 + round(510 * min(1, max(0, (progress-.69)/.30))**1.42)
                bounds = (x-radius, y-radius, x+radius, y+radius)
                if progress >= .69:
                    plate = self.cutaway_plate.copy()
                    self.draw(plate, 1, turns, time, 0, {"view": "intake", "seconds": 1}, cut_progress=0)
                    mask = Image.new("L", canvas.size)
                    ImageDraw.Draw(mask).ellipse(bounds, fill=255)
                    canvas.paste(plate, (0, 0), mask)
                draw.ellipse(bounds, outline="#a5f3cf", width=2)
                if progress < .69:
                    label(draw, (min(228,x+24), y-5), "CYLINDER 1", "#a5f3cf", 9)
            return

        def polygon(points, fill, edge=None, line=1):
            draw.polygon(p.path([complex(x, y) for x, y in points]), fill=fill, outline=edge, width=line)

        def box(bounds, color, edge=None, radius=4):
            a, b, c, d = bounds
            draw.rounded_rectangle((*p.point(complex(a, b)), *p.point(complex(c, d))), fill=color, outline=edge, radius=radius)

        def rect(bounds, color, edge=None, width=1):
            a, b, c, d = bounds
            draw.rectangle((*p.point(complex(a, b)), *p.point(complex(c, d))), fill=color, outline=edge, width=width)

        if view == "highway":
            rect((-175, -145, 175, -35), "#080e1c")
            for sx, sy, sc in self.stars:
                draw.point(p.point(complex(sx, sy)), fill=sc)
            mountains = [(-175, -35), (-140, -58), (-90, -42), (-40, -68), (10, -48), (60, -72), (110, -46), (150, -64), (175, -35)]
            polygon(mountains, "#131b2e", "#1e293b", 1)

            polygon([(-175, 145), (-18, -35), (18, -35), (175, 145)], "#141d2e", "#334155", 2)
            draw.line(p.path([complex(-175, 125), complex(-18, -35)]), fill="#475569", width=2)
            draw.line(p.path([complex(175, 125), complex(18, -35)]), fill="#475569", width=2)
            for y_post in (-25, 0, 35, 80, 130):
                prg = (y_post + 35) / 165
                w_post = 18 + prg * 145
                draw.line(p.path([complex(-w_post, y_post), complex(-w_post, y_post - 8 * prg)]), fill=GOLD, width=max(1, round(2 * prg)))
                draw.line(p.path([complex(w_post, y_post), complex(w_post, y_post - 8 * prg)]), fill=GOLD, width=max(1, round(2 * prg)))

            speed_lane = 240.0
            for k in range(7):
                y_d = -35 + ((time * speed_lane + k * 35) % 175)
                h_d = max(3, round(12 * (y_d + 35) / 175))
                w_d = max(1, round(3 * (y_d + 35) / 175))
                draw.line(p.path([complex(0, y_d), complex(0, y_d + h_d)]), fill=PAPER, width=w_d)
                offset_x = (y_d + 35) * 0.45
                draw.line(p.path([complex(-offset_x, y_d), complex(-offset_x, y_d + h_d)]), fill="#64748b", width=max(1, w_d - 1))
                draw.line(p.path([complex(offset_x, y_d), complex(offset_x, y_d + h_d)]), fill="#64748b", width=max(1, w_d - 1))

            cz = 0.82 + 0.68 * (progress**1.6)
            cy = 40 + 38 * (progress**1.4)
            cx = 0

            polygon([(cx - 52 * cz, cy + 24 * cz), (cx + 52 * cz, cy + 24 * cz),
                     (cx + 44 * cz, cy + 30 * cz), (cx - 44 * cz, cy + 30 * cz)], "#060911")

            box((cx - 48 * cz, cy + 10 * cz, cx - 34 * cz, cy + 26 * cz), "#0f172a", "#1e293b", max(1, round(3 * cz)))
            box((cx + 34 * cz, cy + 10 * cz, cx + 48 * cz, cy + 26 * cz), "#0f172a", "#1e293b", max(1, round(3 * cz)))

            box((cx - 36 * cz, cy + 14 * cz, cx + 36 * cz, cy + 24 * cz), "#1e293b", "#0f172a", 2)
            ex_flicker = 3 + 2 * math.sin(time * 35)
            for ex_x in (-24 * cz, 24 * cz):
                draw.ellipse((*p.point(complex(ex_x - 4 * cz, cy + 17 * cz)), *p.point(complex(ex_x + 4 * cz, cy + 23 * cz))), fill="#475569", outline="#94a3b8")
                dot(draw, p.point(complex(ex_x, cy + 20 * cz)), max(1, round(2 * cz)), "#38bdf8")
                draw.line(p.path([complex(ex_x, cy + 22 * cz), complex(ex_x, cy + (22 + ex_flicker) * cz)]), fill="#f97316", width=max(1, round(2 * cz)))

            polygon([(cx - 46 * cz, cy + 16 * cz), (cx + 46 * cz, cy + 16 * cz),
                     (cx + 42 * cz, cy - 2 * cz), (cx - 42 * cz, cy - 2 * cz)], "#dc2626", "#7f1d1d", max(1, round(2 * cz)))
            box((cx - 42 * cz, cy - 2 * cz, cx + 42 * cz, cy + 14 * cz), "#b91c1c", "#7f1d1d", max(2, round(3 * cz)))
            draw.line(p.path([complex(cx - 38 * cz, cy + 2 * cz), complex(cx + 38 * cz, cy + 2 * cz)]), fill="#ef4444", width=max(2, round(3 * cz)))
            draw.line(p.path([complex(cx - 36 * cz, cy + 2 * cz), complex(cx - 18 * cz, cy + 2 * cz)]), fill="#fee2e2", width=max(1, round(2 * cz)))
            draw.line(p.path([complex(cx + 18 * cz, cy + 2 * cz), complex(cx + 36 * cz, cy + 2 * cz)]), fill="#fee2e2", width=max(1, round(2 * cz)))

            polygon([(cx - 32 * cz, cy - 2 * cz), (cx + 32 * cz, cy - 2 * cz),
                     (cx + 24 * cz, cy - 26 * cz), (cx - 24 * cz, cy - 26 * cz)], "#090d16", "#334155", max(1, round(2 * cz)))
            draw.line(p.path([complex(cx - 14 * cz, cy - 4 * cz), complex(cx + 8 * cz, cy - 24 * cz)]), fill="#475569", width=max(1, round(2 * cz)))

            box((cx - 22 * cz, cy - 28 * cz, cx + 22 * cz, cy - 24 * cz), "#dc2626", "#991b1b", 2)
            draw.line(p.path([complex(cx - 20 * cz, cy - 4 * cz), complex(cx - 22 * cz, cy - 14 * cz)]), fill="#0f172a", width=max(1, round(2 * cz)))
            draw.line(p.path([complex(cx + 20 * cz, cy - 4 * cz), complex(cx + 22 * cz, cy - 14 * cz)]), fill="#0f172a", width=max(1, round(2 * cz)))
            box((cx - 44 * cz, cy - 16 * cz, cx + 44 * cz, cy - 12 * cz), "#0f172a", "#334155", 2)

            for i in range(8):
                y_sl = -30 + ((time * 320 + i * 28) % 170)
                draw.line(p.path([complex(-120 - (i % 3) * 15, y_sl), complex(-110 - (i % 3) * 15, y_sl + 18)]), fill="#475569", width=1)
                draw.line(p.path([complex(110 + (i % 3) * 15, y_sl), complex(120 + (i % 3) * 15, y_sl + 18)]), fill="#475569", width=1)

            label(draw, p.point(complex(-155, -24)), "140 MPH \u2197", GOLD, 9)
            label(draw, p.point(complex(85, -24)), "HIGHWAY CRUISE", MINT, 9)
            label(draw, p.point(complex(-55, 98)), "ZOOMING INTO HOOD \u2193", PAPER, 9)

        elif view == "hood_zoom":
            rect((-155, -140, 155, 140), "#090d16", "#334155", 2)
            box((-145, -100, -95, 20), "#1e293b", "#475569", 6)
            box((95, -100, 145, 20), "#1e293b", "#475569", 6)
            draw.line(p.path([complex(-120, -40), complex(120, -40)]), fill="#94a3b8", width=4)

            box((-75, -95, 75, 45), "#1e293b", "#64748b", 8)
            box((-65, -85, 65, 35), "#334155", "#94a3b8", 6)
            draw.line(p.path([complex(-55, -70), complex(55, -70)]), fill="#ef4444", width=3)
            draw.line(p.path([complex(-55, -55), complex(55, -55)]), fill="#cbd5e1", width=2)
            draw.line(p.path([complex(-55, -40), complex(55, -40)]), fill="#cbd5e1", width=2)
            label(draw, p.point(complex(-38, -68)), "DOHC 16V", PAPER, 8)

            for i, x_coil in enumerate((-45, -15, 15, 45)):
                box((x_coil - 6, -20, x_coil + 6, 20), "#b91c1c" if i == 0 else "#475569", "#f87171" if i == 0 else "#94a3b8", 2)
                draw.line(p.path([complex(x_coil, -20), complex(x_coil, -32)]), fill="#ef4444" if i == 0 else "#64748b", width=2)

            box((-130, -30, -80, 50), "#0f172a", "#334155", 4)
            for i, y_run in enumerate((-15, 0, 15, 30)):
                draw.line(p.path([complex(-80, y_run), complex(-65, y_run)]), fill="#64748b", width=3)

            belt_angle = turns * TAU * 2.0
            box((-60, 60, 60, 105), "#0f172a", "#334155", 4)
            for px, py, pr in ((-35, 82, 14), (35, 82, 14), (0, 75, 10)):
                dot(draw, p.point(complex(px, py)), pr, "#475569")
                dot(draw, p.point(complex(px, py)), pr - 3, "#1e293b")
                spk = (pr - 4) * cis(belt_angle)
                draw.line(p.path([complex(px - spk.real, py - spk.imag), complex(px + spk.real, py + spk.imag)]), fill=GOLD, width=1)
            draw.line(p.path([complex(-35, 68), complex(35, 68)]), fill="#111827", width=3)
            draw.line(p.path([complex(35, 96), complex(-35, 96)]), fill="#111827", width=3)

            rect((-140, 115, 140, 135), "#1e293b", "#475569", 2)
            for rx in range(-130, 131, 15):
                draw.line(p.path([complex(rx, 117), complex(rx, 133)]), fill="#334155", width=1)

            reticle_r = 28 - 6 * progress
            dot_color = MINT if int(time * 6) % 2 == 0 else GOLD
            rcx, rcy = -45, -2
            draw.ellipse((*p.point(complex(rcx - reticle_r, rcy - reticle_r)),
                          *p.point(complex(rcx + reticle_r, rcy + reticle_r))), outline=dot_color, width=2)
            draw.line(p.path([complex(rcx - reticle_r - 8, rcy), complex(rcx + reticle_r + 8, rcy)]), fill=dot_color, width=1)
            draw.line(p.path([complex(rcx, rcy - reticle_r - 8), complex(rcx, rcy + reticle_r + 8)]), fill=dot_color, width=1)
            label(draw, p.point(complex(rcx + 32, rcy - 12)), "[CYLINDER 1 LOCKED]", MINT, 8)
            label(draw, p.point(complex(rcx + 32, rcy + 4)), "DIVE SECTION \u2193", GOLD, 8)

        elif view in ("intake", "compression", "combustion", "exhaust"):
            rect((-145, -140, 145, 138), "#0f172a", "#1e293b", 2)
            rect((-125, -125, -60, 95), "#1e293b", "#334155", 2)
            rect((60, -125, 125, 95), "#1e293b", "#334155", 2)
            rect((-115, -65, -85, 75), "#0284c7", "#0369a1", 1)
            rect((85, -65, 115, 75), "#0284c7", "#0369a1", 1)
            for wy in range(-55, 70, 20):
                draw.line(p.path([complex(-112, wy), complex(-88, wy)]), fill="#38bdf8", width=1)
                draw.line(p.path([complex(88, wy), complex(112, wy)]), fill="#38bdf8", width=1)

            draw.line(p.path([complex(-55, -95), complex(-55, 95)]), fill="#94a3b8", width=4)
            draw.line(p.path([complex(55, -95), complex(55, 95)]), fill="#94a3b8", width=4)
            draw.line(p.path([complex(-58, -95), complex(-58, 95)]), fill="#475569", width=2)
            draw.line(p.path([complex(58, -95), complex(58, 95)]), fill="#475569", width=2)

            polygon([(-55, -65), (0, -100), (55, -65), (55, -125), (-55, -125)], "#1e293b", "#64748b", 2)
            polygon([(-135, -125), (-55, -95), (-25, -98), (-75, -135)], "#090d16", "#38bdf8" if view == "intake" else "#334155", 2)
            polygon([(25, -98), (55, -95), (135, -125), (75, -135)], "#090d16", "#f97316" if view == "exhaust" else "#334155", 2)

            box((-8, -138, 8, -105), "#cbd5e1", "#475569", 2)
            box((-4, -105, 4, -92), "#94a3b8", "#334155", 1)
            draw.line(p.path([complex(0, -92), complex(0, -82)]), fill="#f8fafc", width=3)
            draw.line(p.path([complex(0, -82), complex(0, -78)]), fill="#cbd5e1", width=2)
            draw.line(p.path([complex(-4, -78), complex(0, -78)]), fill="#94a3b8", width=1)

            in_open = 14 if view == "intake" else 0
            ex_open = 14 if view == "exhaust" else 0

            draw.line(p.path([complex(-28, -132 + in_open), complex(-28, -84 + in_open)]), fill="#cbd5e1", width=3)
            polygon([(-38, -84 + in_open), (-18, -84 + in_open), (-22, -88 + in_open), (-34, -88 + in_open)], "#e2e8f0", "#64748b", 1)
            for sy in range(int(-125 + in_open), int(-98 + in_open), 5):
                draw.line(p.path([complex(-34, sy), complex(-22, sy + 3)]), fill="#94a3b8", width=1)

            draw.line(p.path([complex(28, -132 + ex_open), complex(28, -84 + ex_open)]), fill="#cbd5e1", width=3)
            polygon([(18, -84 + ex_open), (38, -84 + ex_open), (34, -88 + ex_open), (22, -88 + ex_open)], "#e2e8f0", "#64748b", 1)
            for sy in range(int(-125 + ex_open), int(-98 + ex_open), 5):
                draw.line(p.path([complex(22, sy), complex(34, sy + 3)]), fill="#94a3b8", width=1)

            if view == "intake":
                piston_y = -45 + 80 * progress
                crank_rot = math.pi * progress
            elif view == "compression":
                piston_y = 35 - 80 * progress
                crank_rot = math.pi * (1.0 + progress)
            elif view == "combustion":
                piston_y = -45 + 80 * (progress**0.7)
                crank_rot = math.pi * (2.0 + progress)
            else:
                piston_y = 35 - 80 * progress
                crank_rot = math.pi * (3.0 + progress)

            since_spark = progress * beat["seconds"] - beat.get("spark_after", 0)
            crank_r = 26
            if self.opening:
                stroke = ("intake", "compression", "combustion", "exhaust").index(view)
                travel = progress
                if view == "combustion":
                    travel = max(0, since_spark) / (beat["seconds"] - beat.get("spark_after", 0))
                crank_rot = math.pi * (stroke + travel)
                crank_r = 40
                rod = 101
                offset = crank_r * math.sin(crank_rot)
                piston_y = 118 - crank_r*math.cos(crank_rot) - math.sqrt(rod*rod-offset*offset) - 22

            ch_poly = [(-53, -65), (0, -98), (53, -65), (53, piston_y), (-53, piston_y)]
            if view == "intake":
                polygon(ch_poly, "#0c2838")
                draw.line(p.path([complex(-110, -115), complex(-45, -92), complex(-35, -72)]), fill="#38bdf8", width=4)
                for fx, fy, fc in self.fuel_particles:
                    px_f = fx * 0.95
                    py_f = -75 + ((fy + time * 0.7) % max(0.1, (piston_y + 75)))
                    if -50 < px_f < 50 and py_f < piston_y - 2:
                        draw.point(p.point(complex(px_f, py_f)), fill=fc)
                draw.arc((*p.point(complex(-30, -55)), *p.point(complex(10, -25))), 45, 230, fill="#38bdf8", width=2)
                label(draw, p.point(complex(-135, -55)), "AIR + FUEL" if self.opening else "INTAKE: 14.7:1", MINT, 8)
                label(draw, p.point(complex(-135, -43)), "VALVE OPEN" if self.opening else "VACUUM \u2193", PAPER, 8)

            elif view == "compression":
                squeeze_color = "#3b220c" if progress < 0.6 else "#5e3208"
                polygon(ch_poly, squeeze_color)
                for fx, fy, fc in self.fuel_particles:
                    px_f = fx * (1.0 - progress * 0.4)
                    py_f = -85 + ((fy + time * 0.9) % max(0.1, (piston_y + 85)))
                    if -48 < px_f < 48 and py_f < piston_y - 2:
                        draw.point(p.point(complex(px_f, py_f)), fill=GOLD if progress > 0.5 else "#38bdf8")
                bar_h = round(65 * progress)
                rect((68, 45 - bar_h, 78, 45), "#f59e0b", GOLD, 1)
                pressure = "PRESSURE" if self.opening else f"{round(14.7 + 165 * progress)} PSI"
                label(draw, p.point(complex(82, 10)), pressure, GOLD, 8)
                label(draw, p.point(complex(-135, -55)), "COMPRESSION", GOLD, 8)
                label(draw, p.point(complex(-135, -43)), "VALVES SHUT" if self.opening else "10:1 SQUEEZE \u2191", PAPER, 8)

            elif view == "combustion":
                lit = not self.opening or since_spark >= 0
                polygon(ch_poly, "#450a0a" if lit else "#4f290c")
                spark_visible = 0 <= since_spark < .27 if self.opening else progress < .35
                if spark_visible:
                    spark_x = (int(time * 35) % 3 - 1) * 2
                    draw.line(p.path([complex(0, -78), complex(spark_x, -74), complex(0, -70)]), fill="#ffffff", width=2)
                    dot(draw, p.point(complex(0, -74)), 4, "#38bdf8")
                if lit:
                    flame_h = max(10, min(piston_y + 85, 90))
                    draw.ellipse((*p.point(complex(-45, -95)), *p.point(complex(45, -95 + flame_h))), fill="#dc2626")
                    draw.ellipse((*p.point(complex(-34, -92)), *p.point(complex(34, -95 + flame_h * 0.85))), fill="#f97316")
                    draw.ellipse((*p.point(complex(-20, -90)), *p.point(complex(20, -95 + flame_h * 0.65))), fill="#fde047")
                    dot(draw, p.point(complex(0, -82)), 6, "#ffffff")
                    for sx, sy, sc in self.sparks:
                        draw.point(p.point(complex(sx, -75 + (sy % flame_h))), fill=sc)
                label(draw, p.point(complex(-135, -55)), "POWER STROKE", "#ef4444", 8)
                label(draw, p.point(complex(-135, -43)), "HOT GAS EXPANDS" if self.opening else "2 TONS FORCE \u2193", "#fde047", 8)

            elif view == "exhaust":
                polygon(ch_poly, "#291814")
                draw.line(p.path([complex(35, -72), complex(45, -92), complex(110, -115)]), fill="#f97316", width=4)
                for ex_x, ex_y, ex_c in self.exhaust_particles:
                    px_e = ex_x * 0.95
                    py_e = -80 + ((ex_y - time * 0.9) % max(0.1, (piston_y + 80)))
                    if -50 < px_e < 50 and py_e < piston_y - 2:
                        draw.point(p.point(complex(px_e, py_e)), fill=ex_c)
                label(draw, p.point(complex(65, -55)), "EXHAUST PURGE", "#f97316", 8)
                label(draw, p.point(complex(65, -43)), "VALVE OPEN" if self.opening else "1500 F SCAVENGE", PAPER, 8)

            box((-50, piston_y, 50, piston_y + 40), "#94a3b8", "#cbd5e1", 4)
            for ry in (piston_y + 6, piston_y + 12, piston_y + 18):
                draw.line(p.path([complex(-50, ry), complex(-46, ry)]), fill="#1e293b", width=2)
                draw.line(p.path([complex(46, ry), complex(50, ry)]), fill="#1e293b", width=2)
            pin_y = piston_y + 22
            box((-12, pin_y - 6, 12, pin_y + 6), "#334155", "#64748b", 2)
            dot(draw, p.point(complex(0, pin_y)), 3, "#cbd5e1")

            crank_cx, crank_cy = 0, 118
            crank_px = crank_cx + crank_r * math.sin(crank_rot)
            crank_py = crank_cy + (-1 if self.opening else 1) * crank_r * math.cos(crank_rot)
            if self.opening:
                dot(draw, p.point(complex(crank_cx, crank_cy)), 25, "#334155")
                draw.line(p.path([complex(crank_cx, crank_cy), complex(crank_px, crank_py)]), fill="#94a3b8", width=9)
            draw.line(p.path([complex(0, pin_y), complex(crank_px, crank_py)]), fill="#64748b", width=6)
            draw.line(p.path([complex(0, pin_y), complex(crank_px, crank_py)]), fill="#cbd5e1", width=2)
            dot(draw, p.point(complex(crank_px, crank_py)), 8, "#334155")
            dot(draw, p.point(complex(crank_px, crank_py)), 5, GOLD)

            if not self.opening:
                dot(draw, p.point(complex(crank_cx, crank_cy)), 22, "#1e293b")
                dot(draw, p.point(complex(crank_cx, crank_cy)), 16, "#475569")
            dot(draw, p.point(complex(crank_cx, crank_cy)), 5, "#94a3b8")

        elif view == "crankshaft":
            rect((-155, -140, 155, 140), "#090d16", "#334155", 2)
            box((-135, -80, 135, 120), "#1e293b", "#475569", 8)

            crank_angle = turns * TAU
            draw.line(p.path([complex(-110, 20), complex(110, 20)]), fill="#334155", width=14)

            for i, x_cw in enumerate((-85, -30, 30, 85)):
                cw_rot = crank_angle + (0 if i in (0, 3) else math.pi)
                cw_pts = []
                for a_deg in range(0, 190, 20):
                    a_rad = cw_rot + math.radians(a_deg)
                    cw_pts.append((x_cw + 34 * math.cos(a_rad), 20 + 34 * math.sin(a_rad)))
                cw_pts.append((x_cw, 20))
                polygon(cw_pts, "#64748b", "#cbd5e1", 2)
                dot(draw, p.point(complex(x_cw, 20)), 7, "#1e293b")

            for i, (x_rod, phase_off) in enumerate(((-85, 0), (-30, math.pi), (30, math.pi), (85, 0))):
                rod_angle = crank_angle + phase_off
                pin_x = x_rod + 22 * math.sin(rod_angle)
                pin_y = 20 + 22 * math.cos(rod_angle)
                top_piston_y = -65 - 28 * math.cos(rod_angle)
                if self.opening:
                    pin_y = 20 - 22 * math.cos(rod_angle)
                    rod_offset = pin_x - x_rod
                    top_piston_y = pin_y - math.sqrt(83**2 - rod_offset**2)
                draw.line(p.path([complex(pin_x, pin_y), complex(x_rod, top_piston_y)]), fill="#94a3b8", width=4)
                box((x_rod - 16, top_piston_y - 12, x_rod + 16, top_piston_y), "#cbd5e1", "#475569", 2)
                dot(draw, p.point(complex(pin_x, pin_y)), 4, GOLD if i == 0 else MINT)

            box((115, -45, 135, 85), "#334155", "#94a3b8", 4)
            for fy in range(-40, 80, 8):
                draw.line(p.path([complex(135, fy), complex(140, fy)]), fill=PAPER, width=2)

            torque_r = 45
            draw.arc((*p.point(complex(-torque_r, 20 - torque_r)), *p.point(complex(torque_r, 20 + torque_r))),
                     40, 310, fill=MINT, width=3)
            arrow_pt = p.point(complex(torque_r * math.cos(math.radians(310)), 20 + torque_r * math.sin(math.radians(310))))
            draw.polygon([arrow_pt, (arrow_pt[0] - 6, arrow_pt[1] - 8), (arrow_pt[0] + 6, arrow_pt[1] - 4)], fill=MINT)

            rect((135, 12, 165, 28), "#475569", GOLD, 2)
            label(draw, p.point(complex(0, -115)), "4-CYLINDER CRANKSHAFT", GOLD, 9, "mt")
            label(draw, p.point(complex(0, -98)), "RECIPROCATING \u2192 ROTATIONAL TORQUE", PAPER, 8, "mt")
            cycle_note = "POWER STROKES TAKE TURNS" if self.opening else "FIRING ORDER: 1 - 3 - 4 - 2"
            label(draw, p.point(complex(0, 75)), cycle_note, MINT, 8, "mt")
            label(draw, p.point(complex(65, 95)), "POWER TO WHEELS \u2192", GOLD, 8)


def gauge(draw, state, maximum, cx, cy):
    radius = 13
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill="#141f35", outline="#78664f", width=1)
    for i in range(13):
        direction = cis(math.pi * (0.76 + 1.48 * i / 12))
        center = complex(cx, cy)
        points = [(round(p.real), round(p.imag)) for p in (center + (9 if i % 3 else 8) * direction, center + 11 * direction)]
        draw.line(points, fill=GOLD if i % 3 == 0 else FAINT)
    direction = cis(math.pi * (0.76 + 1.48 * min(1, state.rpm / maximum)))
    draw.line((cx, cy, round(cx + 8 * direction.real), round(cy + 8 * direction.imag)), fill="#ff8058", width=1)
    dot(draw, (cx, cy), 1, PAPER)


def overlay(canvas, config, state, time, total, area, spoken, channel=None):
    draw = ImageDraw.Draw(canvas)
    left, right = area.left + 3, area.right - 3
    width = right - left
    top = area.top + 3
    subtitle_y = top + 17 + 22 * len(config["title"])
    target = state.beat.get("highlight")
    phase_color = COLORS[target % len(COLORS)] if target is not None else GOLD
    heading_color = phase_color if channel else GOLD

    def label(xy, value, color, size, anchor="lt", limit=width):
        area.text(draw, xy, value, size, color, anchor, "consolab.ttf", limit)

    draw.rectangle((0, 0, 359, max(127, subtitle_y + 11)), fill=INK)
    label((left, top), channel.upper() if channel else config["series"], MINT,
          12 if channel else 10, limit=width * .61)
    label((right, top), config["edition"], FAINT, 10, "rt", width * .35)
    draw.line((left, top + 12, right, top + 12), fill="#50607a")
    for index, line in enumerate(config["title"]):
        label((left, top + 17 + 22 * index), line, PAPER if index == 0 else GOLD, 23)
    label((left, subtitle_y), config["subtitle"], FAINT, 11 if channel else 10)
    badge_y = max(146, subtitle_y + 15)
    label((left, badge_y), state.beat["badge"], heading_color if channel else MINT, 10)

    panel = min(467, area.bottom - 73)
    for x, side in ((left, 1), (right, -1)):
        for y, direction in ((badge_y + 22, 1), (panel - 10, -1)):
            draw.line((x, y, x + 10 * side, y), fill="#607593")
            draw.line((x, y, x, y + 10 * direction), fill="#607593")

    draw.rectangle((0, panel, 359, 639), fill=INK)
    if not channel:
        draw.line((left, panel + 1, right, panel + 1), fill="#50607a")
    cutaway = config.get("cinematic_intro") and state.beat["view"] != "highway"
    copy_width = width if channel and cutaway else width - 35
    label((left, panel + 6), state.beat["heading"], heading_color, 15, limit=copy_width)
    if spoken is None:
        label((left, panel + 23), state.beat["copy"], PAPER, 12 if channel else 11, limit=copy_width)
    elif spoken[0]:
        words, active = spoken
        area.highlighted(draw, (left, panel + 23), words, active, 13, copy_width, align="left",
                         face="consolab.ttf" if channel else "segoeuib.ttf",
                         accent=phase_color if channel else "#ffd27a")
    if cutaway:
        label((left, panel + 38), "SIMPLIFIED VIEW" if state.beat["view"] == "hood_zoom" else "SLOW MOTION", FAINT, 9)
    else:
        label((left, panel + 38), f"{round(state.rpm):,} SHAFT RPM", FAINT, 9)
        gauge(draw, state, config["max_rpm"], right - 14, panel + 22)
    cells = config["track"]
    step = width // len(cells)
    for index, cell in enumerate(cells):
        x = left + index * step
        active = index == target
        draw.rectangle((x, panel + 49, x + step - 3, panel + 59), fill=COLORS[index % len(COLORS)] if active else "#1c2942")
        label((x + 3, panel + 50), cell, INK if active else FAINT, 10 if channel else 9, limit=step - 7)
    footer = panel + 64
    label((left, footer), config["footer"], FAINT, 9, limit=width - 32)
    label((right, footer), f"{int(time):02d}s", FAINT, 9, "rt", 28)
    bar = panel + 1 if channel else panel + 47
    draw.line((left, bar, right, bar), fill="#32435f")
    draw.line((left, bar, left + round(width * time / total), bar), fill=heading_color if channel else MINT)


class PixelScene:
    def __init__(self, config, platform="all", channel=None):
        self.config = config
        self.channel = channel
        self.area = SafeArea.for_frame(SIZE, platform)
        self.timeline = Timeline(config)
        self.base = plate_texture(SIZE, config["seed"])
        self.mechanism = {
            "wankel": lambda: Wankel(config["seed"]), "cam": Cam, "clipper": lambda: Clipper(config),
            "oilrig": lambda: OilRig(config, self.area),
            "carengine": lambda: CarEngine(config, self.area),
        }[config["mechanism"]]()

    def frame(self, time, spoken=None):
        state = self.timeline.angle(time)
        start, finish = state.beat.get("zoom", [1.0, 1.0])
        eased = state.progress**2 * (3 - 2 * state.progress)
        scale = start + (finish - start) * eased
        canvas = self.base.copy()
        if not self.config.get("cinematic_intro") and state.rpm * state.scale / (60 * self.timeline.ratio) > 1.3:
            # Sample the mechanism over a short exposure so high RPM doesn't strobe at the export FPS.
            last = None
            spread = min(0.13, state.rpm * state.scale / (60 * self.timeline.ratio * self.config["fps"]) * .68)
            for index in range(5):
                layer = self.base.copy()
                turns = state.turns + spread * (index / 4 - 0.5)
                self.mechanism.draw(layer, scale, turns, time, state.beat.get("highlight"), state.beat)
                last = layer if last is None else Image.blend(last, layer, 1 / (index + 1))
            canvas = last
        else:
            self.mechanism.draw(canvas, scale, state.turns, time, state.beat.get("highlight"), state.beat)
        self.draw_overlay(canvas, state, time, spoken)
        return canvas

    def draw_overlay(self, canvas, state, time, spoken):
        overlay(canvas, self.config, state, time, self.timeline.duration, self.area, spoken, self.channel)
