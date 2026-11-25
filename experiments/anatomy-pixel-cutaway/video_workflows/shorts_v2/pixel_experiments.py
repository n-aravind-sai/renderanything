"""Draw the three Motion LAB experiments on a 360 × 640 pixel grid."""

from bisect import bisect_right
import math
import random

from PIL import Image, ImageDraw

from layout import SafeArea, font

SIZE = (360, 640)
INK = "#070e1e"
PANEL = "#111e34"
RULE = "#263c54"
PAPER = "#f8f0de"
PALE = "#aec5d5"
MINT = "#64f2cf"
GOLD = "#ffc168"
SKY = "#62d6ff"
PINK = "#ff8caa"
LAVENDER = "#aeaafa"

# Release and contact times measured from the start of each trial.
MAGNET_RELEASE = (.13, .40)
MAGNET_CONTACTS = ((.91, 2.56), (1.62, 2.68))
MAGNET_REPLAY_START = 17.1


def clamp(value):
    return max(0.0, min(1.0, value))


def ease(value):
    value = clamp(value)
    return value * value * (3 - 2 * value)


def label(draw, xy, value, size=11, color=PALE, anchor="mt"):
    draw.text(xy, value, fill=color, font=font("consolab.ttf", size), anchor=anchor)


def box(draw, bounds, color, border=None, bevel=4):
    x, y, r, b = bounds
    draw.polygon([(x + bevel, y), (r - bevel, y), (r, y + bevel), (r, b - bevel),
                  (r - bevel, b), (x + bevel, b), (x, b - bevel), (x, y + bevel)],
                 fill=color, outline=border)


def arrow(draw, start, end, color, width=2, cap=6):
    draw.line((start, end), fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    draw.polygon([end, (end[0] + cap * math.cos(angle + 2.55), end[1] + cap * math.sin(angle + 2.55)),
                  (end[0] + cap * math.cos(angle - 2.55), end[1] + cap * math.sin(angle - 2.55))], fill=color)


def arc_arrow(draw, center, radius, start, degrees, color, width=2, ratio=1):
    x, y = center
    points = [(round(x + radius * math.cos(math.radians(start + degrees * i / 24))),
               round(y + radius * ratio * math.sin(math.radians(start + degrees * i / 24))))
              for i in range(25)]
    draw.line(points, fill=color, width=width)
    arrow(draw, points[-5], points[-1], color, width, 7)


def plate(color):
    image = Image.new("RGB", SIZE, INK)
    draw = ImageDraw.Draw(image)
    rng = random.Random(40)
    for y in range(127, 445):
        level = max(0, 1 - abs(y - 280) / 175)
        draw.line((0, y, 359, y), fill=(7 + round(12 * level), 14 + round(17 * level), 30 + round(24 * level)))
    for y in range(148, 443, 9):
        for x in range(24, 339, 9):
            if rng.random() < .7:
                draw.point((x, y), fill="#283951" if y % 2 else "#1c3047")
    for x in (23, 331):
        draw.line((x, 148, x, 425), fill=RULE)
    for y in (148, 425):
        for x, dx in ((23, 1), (331, -1)):
            draw.line((x, y, x + dx * 9, y), fill=color)
    return image


def capsule(draw, x, y, radius):
    x, y, radius = round(x), round(y), round(radius)
    half_height = round(radius * .55)
    box(draw, (x - radius - 1, y - half_height, x + radius + 1, y + half_height),
        "#e6799c", PAPER, 3)
    draw.rectangle((x - radius + 2, y, x + radius - 2, y + half_height - 3), fill="#6479da")
    draw.line((x - radius + 4, y - half_height + 3, x + radius - 4, y - half_height + 3),
              fill="#ffe1e4")
    draw.line((x - radius + 3, y, x + radius - 3, y), fill="#22304a")


def tube(draw, x, top, bottom, radius, copper):
    outer, light, shade = ("#b06339", "#ffbc7b", "#6d392c") if copper else ("#657e93", "#c9e4ed", "#35495f")
    box(draw, (x - radius, top, x + radius, bottom), "#172039", outer, 4)
    for side in (-1, 1):
        inside = x + side * (radius - 10)
        edge = x + side * (radius - 2)
        draw.rectangle((min(inside, edge), top + 5, max(inside, edge), bottom - 5), fill=outer)
        draw.line((inside, top + 6, inside, bottom - 6), fill=shade, width=2)
        draw.line((edge, top + 4, edge, bottom - 5), fill=light, width=2)
        for yy in range(top + 8, bottom - 7, 7):
            draw.point((edge - side * 3, yy), fill=light)
    for yy in (top, bottom - 7):
        ms = 4 if radius > 31 else 3
        box(draw, (x - radius - 3, yy, x - radius + 12, yy + 8), light, shade, ms)
        box(draw, (x + radius - 12, yy, x + radius + 3, yy + 8), light, shade, ms)


def drop_y(time, start, end, top, bottom, braked):
    progress = clamp((time - start) / (end - start))
    if not braked:
        progress **= 1.75
    return round(top + (bottom - top) * progress)


def magnet_race(draw, elapsed, slit_trial):
    top, bottom = 192, 355
    for lane, x in enumerate((101, 250)):
        slit = slit_trial and lane == 0
        copper = lane == 1 or slit_trial
        start = MAGNET_RELEASE[slit_trial]
        done = MAGNET_CONTACTS[slit_trial][lane]
        accent = GOLD if copper else PALE
        name = ("SLIT COPPER", "INTACT COPPER")[lane] if slit_trial else ("PLASTIC", "COPPER")[lane]
        label(draw, (x, 154), name, 12, MINT if slit else accent)
        tube(draw, x, top, bottom, 31, copper)
        if slit:
            # Highlight the longitudinal cut through the left side of the tube wall.
            cut_x = x - 27
            draw.line((cut_x, top, cut_x, bottom), fill="#102238", width=3)
            draw.line((cut_x + 2, top, cut_x + 2, bottom), fill=MINT)
        draw.line((x, top + 1, x, bottom - 2), fill="#30415a")
        box(draw, (x - 42, 385, x + 42, 406), PANEL, RULE)
        y = drop_y(elapsed, start, done, top - 15, 367, copper)
        if lane == 0 and start + .3 < elapsed < done:
            for dx in (-9, 7):
                draw.line((x + dx, y - 31, x + dx, y - 12), fill="#687ea5")
        capsule(draw, x, y, 17)
        status = "LANDED" if elapsed >= done else "FALLING"
        label(draw, (x, 391), status, 10, accent if elapsed < done else MINT)
        if 0 < elapsed - done < .22:
            for side in (-1, 1):
                draw.line((x + side * 21, 364, x + side * (27 + 20 * (elapsed - done)), 358), fill=GOLD)
    draw.line((176, 163, 176, 410), fill=RULE)


def magnet_section(draw, elapsed, beat):
    x = 166
    tube(draw, x, 180, 392, 56, True)
    if beat == 1:
        y = 205 + round(155 * ease(elapsed / 3.1))
        draw.line((x, 190, x, 381), fill=RULE, width=2)
        arrow(draw, (x + 24, y - 7), (x + 37, y - 7), PALE, 1, 4)
        draw.line((x + 37, y - 7, 255, y - 30), fill=PALE)
        label(draw, (259, y - 36), "CLEAR GAP", 10, MINT, "lt")
    else:
        y = 231 + round(108 * clamp(elapsed / 4.65))
        for index, yy in enumerate((y - 23, y + 29)):
            color = GOLD if index else SKY
            arc_arrow(draw, (x, yy), 49, -110 + elapsed * 120, (-1 if index else 1) * 300,
                      color, 2, .31)
        leader = GOLD if beat == 2 else MINT
        if beat == 2:
            draw.line((214, y + 31, 253, y + 16, 315, y + 16), fill=leader)
            label(draw, (253, y + 1), "CURRENT", 11, leader, "lt")
        else:
            arrow(draw, (251, y + 40), (251, y - 32), leader, 4, 12)
            label(draw, (264, y - 19), "UPWARD", 11, leader, "lt")
            label(draw, (264, y - 3), "FORCE", 11, leader, "lt")
    capsule(draw, x, y, 25)


def magnet(draw, time, elapsed, beat):
    if beat == 0:
        magnet_race(draw, time, False)
    elif beat > 3:
        magnet_race(draw, time - MAGNET_REPLAY_START, True)
    else:
        magnet_section(draw, elapsed, beat)


def bottle(draw, image, x, top, scale, fill, flowing, bubbles, vent, time, blocked=False):
    def p(dx, dy):
        return round(x + dx * scale), round(top + dy * scale)

    silhouette = [p(dx, dy) for dx, dy in ((-38, 0), (37, 0), (45, 8), (45, 108), (39, 120),
                  (21, 135), (13, 141), (13, 157), (-13, 157), (-13, 141), (-21, 135),
                  (-39, 120), (-45, 108), (-45, 8))]
    draw.polygon(silhouette, fill="#172b46", outline="#66849b", width=2)
    if fill > 0:
        mask = Image.new("1", SIZE)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.polygon(silhouette, fill=1)
        water_y = round(top + scale * (155 - 135 * fill))
        mask_draw.rectangle((0, 0, 359, water_y - 1), fill=0)
        image.paste("#1558a0", mask=mask)
        if fill > .13:
            draw.line((p(-41, (water_y - top) / scale), p(41, (water_y - top) / scale)), fill=SKY, width=2)
            for j in range(19):
                dx, dy = ((j * 19) % 76 - 38), 14 + (j * 21) % 100
                if p(dx, dy)[1] > water_y + 5:
                    draw.point(p(dx, dy), fill="#419ad1")
    draw.line(silhouette + [silhouette[0]], fill="#9dbccd", width=2)
    draw.line((p(-39, 13), p(-39, 104)), fill="#e0f0ed", width=2)
    for dy in (27, 63, 99):
        draw.line((p(30, dy), p(43, dy)), fill="#6898b3")
    draw.line((p(-12, 155), p(12, 155)), fill=SKY if flowing else PALE, width=2)
    draw.rectangle((*p(-15, 146), *p(-12, 157)), fill="#c4d4d6")
    draw.rectangle((*p(12, 146), *p(15, 157)), fill="#c4d4d6")
    if flowing > .03:
        width = max(2, round(scale * (5 + flowing * 4)))
        y0 = p(0, 158)[1]
        for segment in range(3):
            y = y0 + segment * 14 + round(2 * math.sin(time * 14 + segment * 1.7))
            draw.line((x - segment, y, x - segment - 1, y + 15), fill="#357fd0", width=width)
            draw.line((x - segment - 2, y + 2, x - segment - 2, y + 12), fill=SKY, width=2)
        for j in range(7):
            age = (time * 2.6 + j / 7) % 1
            xx, yy = x + (j - 3) * 4 * age, y0 + 37 + 10 * age - 13 * math.sin(age * math.pi)
            draw.rectangle((xx, yy, xx + 2, yy + 1), fill=SKY)
    for i in range(4) if bubbles else ():
        progress = (time * 1.3 + i * .21) % 1
        if progress > .8:
            continue
        bx, by = p(math.sin(i + time * 5) * 10, 153 - progress * (25 + fill * 107))
        rr = round(2 + 7 * progress + i % 2)
        draw.ellipse((bx - rr, by - rr, bx + rr, by + rr), outline=PAPER, width=1)
    if vent:
        vx, vy = p(42, 10)
        draw.rectangle((vx - 2, vy - 3, vx + 4, vy + 3), fill=GOLD if blocked else MINT)
        draw.point((vx + 1, vy), fill=INK)


def glug(time, speed=1.82):
    phase = (time * speed) % 1
    return 1.0 if .06 < phase < .61 else .0


def glugged_volume(time, speed):
    turns = time * speed
    complete = math.floor(turns)
    return (complete * .55 + min(.55, max(0, turns - complete - .06))) / (.55 * speed)


def bottle_duel(draw, image, time, active=True):
    race_time = max(0, time - .25)
    left_fill = 1 - .76 * clamp(glugged_volume(race_time, 1.82) / 7.25) if active else .37
    right_fill = 1 - clamp(race_time / 6.25) if active else 0
    for lane, x in enumerate((98, 248)):
        vent = lane == 1
        water = right_fill if vent else left_fill
        color = MINT if vent else PALE
        label(draw, (x, 155), "EXTRA VENT" if vent else "NO EXTRA VENT", 11, color)
        flow = (1.0 if vent else glug(race_time)) if active and race_time > 0 and water > .01 else 0
        bottle(draw, image, x, 182, 1.03, water, flow, active and not vent and time > .4, vent, time)
        box(draw, (x - 49, 387, x + 49, 407), PANEL, RULE)
        status = "EMPTY FIRST" if water < .01 else "POURING" if flow else "GLUGGING" if active and time > .4 else "WATER LEFT" if not active else "READY"
        label(draw, (x, 394), status, 11, color)


def bottle_detail(draw, image, elapsed, beat):
    blocked = beat == 4 and 1.12 <= elapsed < 3.24
    vent = beat != 2
    if beat == 4:
        time_shut = max(0, min(elapsed, 3.24) - 1.12)
        water_fill = .80 - .119 * (elapsed - time_shut) - .078 * glugged_volume(time_shut, 2.4)
    else:
        water_fill = .80 - (.115 * elapsed if vent else .09 * glugged_volume(elapsed, 2.4))
    bottle(draw, image, 130, 167, 1.29, max(.11, water_fill), glug(elapsed, 2.4) if blocked or not vent else 1,
           blocked or not vent, vent, elapsed, blocked)
    if beat == 2:
        arrow(draw, (238, 362), (158, 362), PAPER, 2, 8)
        label(draw, (240, 354), "AIR IN", 14, PAPER, "lt")
        arrow(draw, (214, 372), (214, 407), SKY, 3, 8)
        label(draw, (228, 394), "WATER OUT", 11, SKY, "lt")
    else:
        color = GOLD if blocked else MINT
        if blocked:
            draw.line((188, 174, 198, 185), fill=color, width=2)
            draw.line((188, 185, 198, 174), fill=color, width=2)
        else:
            arrow(draw, (269, 180), (192, 180), color, 3, 8)
        label(draw, (269, 156), "VENT", 13, color, "rt")
        label(draw, (211, 235), "VENT SHUT" if blocked else "AIR IN", 13, color, "lt")
        if not blocked:
            for i in range(7):
                travel = (elapsed * 31 + i * 16) % 103
                dx, dy = (270 - travel, 178 + 11 * math.sin(travel / 90))
                draw.rectangle((dx, dy, dx + 3, dy + 1), fill=MINT)
        if beat == 4:
            label(draw, (211, 258), "GLUG" if blocked else "SMOOTH", 13, PAPER, "lt")


def bottles(draw, image, time, elapsed, beat):
    if beat < 2 or beat == 5:
        bottle_duel(draw, image, max(0, time - .15), beat < 2)
    else:
        bottle_detail(draw, image, elapsed, beat)


def wheel(draw, x, y, radius, angle, color, *, ghost=False, marker=False):
    steps = 8
    if not ghost:
        for amount, tone in ((1, "#3b485f"), (.91, "#1b273a"), (.79, color), (.71, "#101a2b")):
            r = round(radius * amount)
            draw.ellipse((x - r, y - r, x + r, y + r), fill=tone)
        for index in range(32):
            a = angle + index * math.tau / 32
            p = (round(x + radius * .95 * math.cos(a)), round(y + radius * .95 * math.sin(a)))
            q = (round(x + radius * .86 * math.cos(a)), round(y + radius * .86 * math.sin(a)))
            draw.line((p, q), fill="#8490ab" if index % 4 == 0 else "#4c5d73")
    for i in range(steps):
        a = angle + i * math.tau / steps
        r = .74 * radius
        outer = (round(x + r * math.cos(a)), round(y + r * math.sin(a)))
        tone = GOLD if marker and i == 0 else color
        draw.line(((x, y), outer), fill=tone, width=max(1, radius // (24 if ghost else 12)))
        if not ghost:
            intercept = (round(x + r * .54 * math.cos(a)), round(y + r * .54 * math.sin(a)))
            draw.line((outer, intercept), fill=PAPER if marker and i == 0 else "#8c989a", width=max(1, radius // 36))
    if not ghost:
        rr = max(2, round(.135 * radius))
        draw.ellipse((x - rr, y - rr, x + rr, y + rr), fill="#355571", outline=PAPER)


def speed_panel(draw, x, fps, time, *, camera):
    y = 270
    color = LAVENDER if fps == 10 else MINT
    box(draw, (x - 70, 171, x + 70, 357), PANEL, RULE, 8)
    label(draw, (x, 154), f"{fps} FPS", 13, color)
    shutter = math.floor((time + 1e-8) * fps) / fps
    wheel(draw, x, y, 59, math.tau * shutter, color)
    arc_arrow(draw, (x, y), 70, 235 if fps == 10 else 208, -72 if fps == 10 else 80, color)
    for i in range(10 if camera else 15):
        bx = x - 52 + i * (11 if camera else 7)
        if i == int(time * (10 if camera else 15)) % (10 if camera else 15):
            draw.rectangle((bx, 380, bx + 3, 399), fill=color)
        else:
            draw.line((bx, 387, bx, 395), fill=RULE)
    label(draw, (x, 409), "LOOKS BACKWARD" if fps == 10 else "LOOKS CLOCKWISE", 10, color)


def snapshots(draw, elapsed):
    xs = (78, 175, 272)
    for i, x in enumerate(xs):
        active = i <= int(elapsed / .8)
        focused = i == int(elapsed / .64) % 3
        label(draw, (x, 183), f"FRAME {i + 1}", 11, MINT if active else PALE)
        box(draw, (x - 46, 211, x + 46, 330), PANEL, GOLD if active and focused else MINT if active else RULE)
        if active:
            wheel(draw, x, 267, 40, math.radians(i * 36 - 90), LAVENDER, marker=True)
    label(draw, (175, 368), "0.1 SECOND BETWEEN FRAMES", 12, GOLD)
    for x in (125, 224):
        arrow(draw, (x - 8, 343), (x + 8, 343), GOLD, 1)


def spoke_detail(draw, elapsed, reverse):
    center = (174, 276)
    heading = -90
    wheel(draw, *center, 91, math.radians(heading), "#4e6179", marker=not reverse)
    wheel(draw, *center, 91, math.radians(heading + 36 * ease(elapsed / .67)), MINT, ghost=True,
          marker=not reverse)
    color = LAVENDER if reverse else GOLD
    angle = -9 if reverse else 36
    arc_arrow(draw, center, 105, heading, angle, color, 3)
    if reverse:
        label(draw, (124, 158), "−9°", 17, color)
    else:
        label(draw, (220, 174), "+36°", 17, color)
    draw.line((55, 400, 72, 400), fill="#657c95", width=3)
    label(draw, (80, 396), "OLD FRAME", 11, PALE, "lt")
    draw.line((194, 400, 211, 400), fill=MINT, width=3)
    label(draw, (220, 396), "NEW FRAME", 11, MINT, "lt")


def wheels(draw, time, elapsed, beat):
    if beat == 1:
        snapshots(draw, elapsed)
    elif beat in (2, 3):
        spoke_detail(draw, elapsed, beat == 3)
    else:
        right_fps = 30 if beat > 3 and (beat == 5 or elapsed >= 1.1) else 10
        speed_panel(draw, 99, 30, time, camera=False)
        speed_panel(draw, 252, right_fps, time, camera=True)


class PixelExperiment:
    def __init__(self, story):
        self.story = story
        self.starts = [beat["start"] for beat in story["beats"]]
        self.area = SafeArea.for_frame(SIZE, "shorts")
        self.accent = {"magnet-brake": GOLD, "bottle-race": MINT, "backward-wheel": LAVENDER}[story["id"]]
        self.background = plate(self.accent)

    def frame(self, time):
        index = bisect_right(self.starts, time) - 1
        beat = self.story["beats"][index]
        elapsed = time - beat["start"]
        image = self.background.copy()
        draw = ImageDraw.Draw(image)
        story_id = self.story["id"]
        if story_id == "magnet-brake":
            magnet(draw, time, elapsed, index)
        elif story_id == "bottle-race":
            bottles(draw, image, time, elapsed, index)
        else:
            wheels(draw, time, elapsed, index)

        accent = self.accent
        area = self.area
        draw.rectangle((0, 0, 359, 137), fill=INK)
        draw.rectangle((24, 47, 28, 55), fill=accent)
        label(draw, (33, 46), "THE MOTION LABS", 11, PALE, "lt")
        label(draw, (330, 46), "ANIMATED DEMO", 10, PALE, "rt")
        draw.line((24, 63, 330, 63), fill=RULE)
        for i, title in enumerate(beat["title"]):
            area.text(draw, (24, 72 + i * 28), title, 28, PAPER if i == 0 else accent,
                      face="consolab.ttf", limit=306)

        draw.rectangle((0, 440, 359, 639), fill=INK)
        draw.line((24, 440, 330, 440), fill=RULE)
        draw.line((24, 440, 69, 440), fill=accent, width=2)
        words = beat["caption"].split()
        face = font("segoeuib.ttf", 20)
        lines = [" ".join(words)]
        if len(words) > 1 and face.getlength(lines[0]) > 302:
            cuts = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
            lines = min(cuts, key=lambda pair: max(map(face.getlength, pair)))
        for i, line in enumerate(lines):
            area.text(draw, (24, 454 + 25 * i), line, 20, PAPER, limit=306)

        for i, start in enumerate(self.starts):
            end = self.starts[i + 1] if i + 1 < len(self.starts) else self.story["duration"]
            x = 24 + round(306 * start / self.story["duration"])
            right = 22 + round(306 * end / self.story["duration"])
            draw.rectangle((x, 520, right, 522), fill=RULE)
            progress = clamp((time - start) / (end - start))
            if progress:
                draw.rectangle((x, 520, x + round((right - x) * progress), 522), fill=accent)
        return image
