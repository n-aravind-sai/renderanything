"""Render the two phone review openings for the Motion LAB wheel race."""

from bisect import bisect_left
import math
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
WORKFLOWS = HERE.parents[2] / "video_workflows"
sys.path[:0] = [str(WORKFLOWS), str(WORKFLOWS / "shorts_v2")]

from lab_test import disc, screw
from layout import font
from pixel_experiments import box
from ratchet import AMBER, MINT, NAVY, PAPER, STEEL

SIZE = (640, 360)
FPS = 30
FRAMES = 5 * FPS
LEFT, RIGHT = 105, 594
START, FINISH = 119, 555
RADIUS, DROP = 17, 74
GRAVITY = 490.0
LANES = ((111, AMBER, .19), (239, MINT, .80))
TRIM = "#3f596b"
DARK = "#172a3b"
MUTED = "#9db9ca"


def route(x):
    """The shared axle path; the tread is its radius-offset curve."""
    u = (x - LEFT) / (RIGHT - LEFT)
    over = max(0, (u - .86) / .14)
    return DROP * (1 - (1 - u) ** 3) - 2.5 * over ** 2


def surface(x, base):
    slope = (route(x + .01) - route(x - .01)) / .02
    normal = math.sqrt(1 + slope * slope)
    return round(x - RADIUS * slope / normal), round(base + route(x) + RADIUS / normal)


def sample_race(ballast):
    """Integrate distance and rolling time from the gate, holding total mass fixed."""
    mass_fraction = .58
    inertia = .23 + mass_fraction * ballast ** 2
    step = .5
    times, distances = [0.], [0.]
    gate_height = route(START)
    previous = 0.
    for i in range(1, 1 + round((RIGHT - START) / step)):
        x = START + i * step
        dist = math.hypot(step, route(x) - route(x-step))
        speed = math.sqrt(2 * GRAVITY * (route(x) - gate_height) / (1 + inertia))
        distances.append(distances[-1] + dist)
        times.append(times[-1] + 2 * dist / (speed + previous))
        previous = speed
    return times, distances, step


RACES = tuple(sample_race(lane[2]) for lane in LANES)


def position(race, t):
    times, distances, step = race
    i = min(len(times)-1, bisect_left(times, max(0, t)))
    if i == 0:
        return START, 0
    u = min(1, (t-times[i-1]) / (times[i]-times[i-1]))
    return START + (i-1+u) * step, distances[i-1] + u*(distances[i]-distances[i-1])


def text(draw, x, y, content, size, color=PAPER, *, mono=False):
    draw.text((x,y), content, anchor="lt", fill=color, font=font("consolab.ttf" if mono else "segoeuib.ttf", size))


def mark_line(draw, coords, color, width):
    draw.line(tuple(round(value) for value in coords), fill=color, width=width)


def track(draw, base, color):
    points = [surface(x, base) for x in range(LEFT, RIGHT + 1, 2)]
    floor = base + 99
    for x in (110, 168, 236, 312, 393, 474, 551, 588):
        px, py = surface(x, base)
        draw.polygon([(px-3,py), (px+3,py), (px+3,floor), (px-3,floor)], fill=TRIM)
        draw.line((px-2,py+7,px-2,floor), fill="#68818c")
        if py+12 < floor:
            draw.line((px,py+11,px+22,floor), fill=TRIM, width=2)
        draw.line((px-7,floor,px+7,floor), fill=TRIM, width=3)
    for x in range(LEFT + 5, RIGHT - 6, 8):
        px, py = surface(x, base)
        draw.line((px,py+3,px-2,py+7), fill="#293d50", width=3)
    draw.line(points, fill="#25384a", width=9, joint="curve")
    draw.line(points, fill=STEEL, width=4, joint="curve")
    draw.line([(x,y-1) for x,y in points], fill="#829baa", width=1)
    for x in range(184, 545, 58):
        sx, sy = surface(x, base)
        draw.point((sx,sy-1), fill=color)


def backdrop():
    image = Image.new("RGB", SIZE, NAVY)
    draw = ImageDraw.Draw(image)
    for _, (base, color, _) in enumerate(LANES):
        y = base - 28
        draw.rectangle((22,y,615,base+100), fill=DARK, outline="#294052", width=1)
        for x in range(42,610,22):
            draw.line((x,y+1,x,base+97), fill="#1d3446")
        for row in range(y+14,base+95,16):
            draw.line((23,row,614,row), fill="#1d3446")
        track(draw, base, color)
        pole(draw, base)
    return image


def pole(draw, base):
    x, y = surface(FINISH, base)
    draw.line((x,y-53,x,y-2), fill="#527183", width=3)
    draw.line((x,y-44,x+13,y-44), fill="#7f97a6", width=2)
    for row in range(3):
        for col in range(5):
            c = PAPER if (row+col)%2 == 0 else "#385468"
            draw.rectangle((x+2+4*col,y-51+4*row,x+5+4*col,y-48+4*row), fill=c)
    draw.line((x-3,y-3,x+3,y-3), fill=PAPER, width=2)


def wheel(draw, x, y, phase, color, radius, ballast, show_weights):
    disc(draw, (x+2,y+1), radius+2, "#0a1722")
    disc(draw, (x,y), radius+1, "#263a4d", "#80a0ae")
    disc(draw, (x,y), radius-3, "#405c70", "#20384d")
    disc(draw, (x,y), radius-6, "#1a3043", "#7392a3")
    for spoke in range(4):
        a = phase + spoke*math.pi/2
        dx, dy = math.cos(a), math.sin(a)
        mark_line(draw, (x+3*dx,y+3*dy,x+(radius-5)*dx,y+(radius-5)*dy), "#94aeb8" if spoke else color, 2)
        if spoke in (0,2) and show_weights:
            bx,by = x+radius*ballast*dx,y+radius*ballast*dy
            disc(draw, (bx,by), 4, color, "#273746")
    jx,jy=x+(radius-1)*math.cos(phase),y+(radius-1)*math.sin(phase)
    disc(draw, (jx,jy), 2, color, "#172638")
    disc(draw, (x,y), 3, "#b1c4cc", color)


def gate(draw, base, opening, color):
    x = START + RADIUS - 2
    _,y = surface(x, base)
    draw.rectangle((x-4,y-48,x+4,y-35), fill=TRIM, outline="#7b95a2")
    screw(draw, (x,y-42), 2)
    y2 = y-10-round(opening*29)
    draw.line((x,y-35,x,y2), fill=color, width=3)
    draw.line((x-3,y2,x+3,y2), fill=color, width=2)


def ballast_detail(image, base, color, ballast, lane, amount):
    detail = image.copy()
    draw = ImageDraw.Draw(detail)
    box(draw, (383,base-13,592,base+41), "#182e40", "#466075", bevel=3)
    wheel(draw, 415, base+14, -.33, color, 20, ballast, True)
    text(draw, 451, base+4, "SAME WEIGHTS", 11, MUTED, mono=True)
    text(draw, 451, base+18, "NEAR AXLE" if lane == 0 else "NEAR RIM", 16, color, mono=True)
    area = (382,base-14,594,base+43)
    image.paste(Image.blend(image.crop(area), detail.crop(area), amount), area)


BACKDROP = backdrop()


def frame(index, variant):
    t = index/FPS
    release = .65 if variant == "race" else 1.35
    elapsed = max(0,t-release)
    image = BACKDROP.copy()
    draw = ImageDraw.Draw(image)
    text(draw, 23, 15, "THE MOTION LAB", 12, MUTED, mono=True)
    title = "WHICH WHEEL WINS?" if variant == "race" else "DOES THE WEIGHT POSITION MATTER?"
    text(draw, 22, 33, title, 27)
    # Align the shared conditions to the right without moving the race.
    badge = "SAME SIZE  /  SAME MASS"
    badge_font = font("consolab.ttf", 13)
    draw.text((614,14), badge, font=badge_font, fill=MUTED, anchor="ra")
    for lane, (base, color, ballast) in enumerate(LANES):
        race = RACES[lane]
        x, distance = position(race, elapsed)
        elapsed_finish = race[0][round((FINISH - START)/race[2])]
        if elapsed > elapsed_finish:
            fraction = min(1, (elapsed - elapsed_finish) / .53)
            x = FINISH + 26 * (1 - (1-fraction) ** 2)
            distance = race[1][round((FINISH - START)/race[2])] + x - FINISH
        if variant == "race":
            label = ("A" if lane == 0 else "B")
        else:
            label = ("A / HUB" if lane == 0 else "B / RIM")
        text(draw, 36, base-13, label, 16, color, mono=True)
        # The near rim witness rotates one radian per wheel radius of travel.
        wheel(draw, round(x), round(base+route(x)), distance/RADIUS-math.pi/2,
              color, RADIUS, ballast, variant == "ballast")
        gate(draw, base, min(1, elapsed/.16), color)
        if elapsed >= elapsed_finish:
            text(draw, 496, base+4, "1ST" if lane == 0 else "2ND", 18, color, mono=True)
        if variant == "ballast" and t <= release:
            ballast_detail(image, base, color, ballast, lane, min(1, (release-t)/.22))
    draw.line((23,343,615,343), fill=TRIM)
    draw.line((23,343,23+round(592*index/(FRAMES-1)),343), fill=MINT, width=2)
    return image


def render(variant):
    target = HERE / f"opening-{variant}.mp4"
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "640x360", "-r", str(FPS), "-i", "-",
        "-an", "-vf", "scale=1920:1080:flags=neighbor,setsar=1",
        "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(target),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for index in range(FRAMES):
            picture = frame(index, variant)
            if index in (0, FPS, 2*FPS, FRAMES-1):
                picture.resize((384,216), Image.Resampling.LANCZOS).save(HERE / f"{variant}-{index:03d}.png")
            encoder.stdin.write(picture.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError(f"Could not render {variant}")


def comparison():
    sheet = Image.new("RGB", (812, 250), NAVY)
    draw = ImageDraw.Draw(sheet)
    for i, (name, title) in enumerate((("race","A  |  RACE FIRST"),("ballast","B  |  WEIGHTS FIRST"))):
        x = 14 + 400*i
        text(draw, x, 9, title, 12, MUTED, mono=True)
        with Image.open(HERE / f"{name}-000.png") as image:
            sheet.paste(image, (x,25))
    sheet.save(HERE / "opening-comparison.png")


if __name__ == "__main__":
    for name in ("race", "ballast"):
        render(name)
    comparison()
