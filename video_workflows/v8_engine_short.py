"""Render the Motion LAB's 30-second gasoline V8 Pixel Cutaway."""

import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import shutil
import tempfile

import numpy as np
from PIL import Image, ImageDraw

from car_engine_pixel_cutaway import (
    BlueprintCaptions, FPS, HiddenPartLabels, TAU, backdrop, cue_sound,
    make_voice, subtitle_file, view_of, write_wav,
)
from car_opening import HighwayOpening, ease
from delivery import output_path
from layout import SafeArea
from master_audio import master
from narration import read_words
from pixel_scene import CarEngine, SIZE
from render import encode, verify, write_review_sheet
from sound import RATE, add

ROOT = Path(__file__).resolve().parent
STORY = ROOT / "stories/v8-engine-short.json"
WORK = ROOT.parent / "renders/previews/pixel-cutaway/v8-engine"
ORDER = (1, 8, 4, 3, 6, 5, 7, 2)
FIRE = {cylinder: index / 4 for index, cylinder in enumerate(ORDER)}
DEPTHS = (63, 21, -21, -63)
STROKES = ("intake", "compression", "combustion", "exhaust")
LABELS = ("INTAKE", "COMPRESSION", "POWER STROKE", "EXHAUST")
COLORS = ("#69e4f2", "#f5c478", "#ffab53", "#f2a698")
INK, LIGHT, GOLD, MINT = "#091c27", "#eff9f3", "#ffd67d", "#83e8c3"
STAGE = (16, 140, 304, 427)
SAFE = SafeArea(24, 74, 297, 490)
MONO = "consolab.ttf"
REVEAL_START, REVEAL_END, ROAD_BACK = 1.7, 3.7, 28.5


def project(x, y, z):
    return round(159 + 1.13 * x - .32 * y), round(308 + .09 * x + .67 * y - .87 * z)


def bore_ring(side, depth, distance, radius):
    axis = side / math.sqrt(2)
    points = []
    for index in range(24):
        beta = index * TAU / 24
        radial = radius * math.cos(beta) / math.sqrt(2)
        points.append(project(axis * distance + radial, depth + radius * math.sin(beta),
                              distance / math.sqrt(2) - side * radial))
    return points


def crank_pin(station, turns):
    cylinder = 2 * station + 1
    angle = TAU * (FIRE[cylinder] - turns) - math.pi / 4
    return 19 * math.sin(angle), 19 * math.cos(angle)


def piston(side, pin):
    unit = side / math.sqrt(2), 1 / math.sqrt(2)
    axial = pin[0] * unit[0] + pin[1] * unit[1]
    distance = axial + math.sqrt(63**2 - 19**2 + axial**2)
    return distance * unit[0], distance * unit[1], distance


def stage_texture():
    image = Image.new("RGB", SIZE, INK)
    draw = ImageDraw.Draw(image)
    draw.rectangle(STAGE, fill="#163745")
    for i in range(-42, 375, 24):
        draw.line((i, 142, i + 100, 427), fill="#224452")
    for i in range(148, 428, 24):
        draw.line((16, i, 304, i), fill="#224452")
    draw.polygon(((27, 383), (85, 405), (279, 372), (231, 353)), fill="#0f2835")
    return image


class Picture:
    def __init__(self, captions):
        self.captions = captions
        self.bounds = tuple(captions.word_frame(word, word) for word in ("Intake", "Compression", "spark", "Exhaust", "Now"))
        self.crank_word = captions.word_frame("crankshaft", "crankshaft")
        self.road = HighwayOpening(507)
        self.cylinder = CarEngine({"cinematic_intro": True, "seed": 507}, HiddenPartLabels())
        self.stage = stage_texture()
        self.sky = backdrop()
        self.count = 30 * FPS
        wide_start = self.bounds[-1] / FPS
        self.turns = np.interp(np.arange(self.count + 1), (0, *self.bounds, 30 * FPS),
                               (-.7, 0, .5, 1, 1.5, 2, 2 + (30 - wide_start) * 1.1))
        elapsed = np.maximum(0, np.arange(self.count + 1) / FPS - wide_start)
        self.turns[self.bounds[-1]:] = (2 + .52 * elapsed + .58 * elapsed**2 / (30 - wide_start))[self.bounds[-1]:]
        self.fire_step = np.floor((self.turns - 1) * 4 + 1e-9).astype(int)
        self.fires = np.flatnonzero(np.diff(self.fire_step, prepend=self.fire_step[0]))

    def highway(self, at, reveal=0, tight=0):
        image = Image.new("RGB", SIZE, "#221c38")
        hood = self.road.draw(image, at, reveal if reveal else .90, "hood_zoom" if reveal else "highway")
        pixels = np.asarray(image).copy()
        sky = np.all(pixels == (34, 28, 56), axis=2)
        pixels[sky] = self.sky[sky]
        scale = 1.05 + tight * .25
        image = view_of(Image.fromarray(pixels), (181, 281), scale, (159, 270), SIZE, INK)
        return image, (round(159 + (hood[0] - 181) * scale), round(270 + (hood[1] - 281) * scale))

    def v_block(self, index, intro):
        image = self.stage.copy()
        draw = ImageDraw.Draw(image)
        theta = self.turns[index]
        for side in (-1, 1):
            draw.line((project(side * 64, -80, 66), project(side * 64, 80, 66)), fill="#0d2636", width=32)
            draw.line((project(side * 64, -80, 66), project(side * 64, 80, 66)), fill="#38566a", width=25)
        shaft = (project(0, -92, 0), project(0, 94, 0))
        active = ORDER[self.fire_step[index] % 8]
        last = bisect_right(self.fires, index)
        flash = bool(last and index - self.fires[last - 1] <= 3)
        shaft_bright = index >= self.crank_word
        numbers = []
        draw.line(shaft, fill="#081721", width=18)
        draw.line(shaft, fill="#e1a459" if shaft_bright else "#516d80", width=10)
        for station in reversed(range(len(DEPTHS))):
            depth = DEPTHS[station]
            pin = crank_pin(station, theta)
            for side, cylinder in ((-1, 2 * station + 1), (1, 2 * station + 2)):
                y = depth + side * 5
                top = bore_ring(side, y, 89, 14)
                base = bore_ring(side, y, 46, 14)
                x, z, dist = piston(side, pin)
                pin_point, small_end = project(pin[0], y, pin[1]), project(x, y, z)
                is_live = not intro and cylinder == active and flash
                tint = GOLD if is_live else MINT if intro and cylinder == 1 else "#9ab5c1"
                for i in (0, 12):
                    draw.line((base[i], top[i]), fill="#507487", width=2)
                draw.line((project(0, y, 0), pin_point), fill="#879ca6", width=7)
                draw.line((pin_point, small_end), fill="#0b212c", width=10)
                draw.line((pin_point, small_end), fill="#e8a95e" if is_live else "#a9bcc1", width=4)
                draw.polygon(bore_ring(side, y, dist + 3, 12), fill="#7798a9", outline="#0b212c")
                draw.polygon(bore_ring(side, y, dist + 8, 12), fill=tint, outline="#193744")
                draw.ellipse((pin_point[0]-4, pin_point[1]-4, pin_point[0]+4, pin_point[1]+4), fill="#e1ad72")
                center = project(side * 89 / math.sqrt(2), y, 89 / math.sqrt(2))
                if is_live:
                    draw.polygon(top, fill="#f39a43", outline="#ffdf9b", width=2)
                    draw.rectangle((center[0]-3, center[1]-3, center[0]+3, center[1]+3), fill="#fff8cb")
                else:
                    draw.line(top + top[:1], fill=tint, width=2)
                if intro:
                    numbers.append((center[0] + side * 18, center[1] - 3, cylinder, tint))
        end = shaft[-1]
        draw.ellipse((end[0]-17, end[1]-17, end[0]+17, end[1]+17), fill="#183442", outline="#9fc6cb", width=2)
        for spoke in range(4):
            angle = TAU * (theta + spoke / 4)
            dot = (round(end[0] + 10 * math.cos(angle)), round(end[1] + 10 * math.sin(angle)))
            draw.line((end, dot), fill=GOLD if shaft_bright else "#85aab8", width=2)
        for x, y, cylinder, tint in numbers:
            draw.rounded_rectangle((x-7, y-7, x+7, y+7), 3, fill=INK, outline=tint)
            SAFE.text(draw, (x, y), str(cylinder), 11, LIGHT, "mm", MONO)
        return image

    def section(self, index):
        stage = max(0, min(3, bisect_right(self.bounds, index) - 1))
        start, end = self.bounds[stage:stage + 2]
        progress = max(0, min(1, (index - start) / (end - start)))
        image = Image.new("RGB", SIZE, INK)
        self.cylinder.draw(image, 1, self.turns[index], index / FPS, stage,
                           {"view": STROKES[stage], "seconds": (end - start) / FPS}, cut_progress=progress)
        image = view_of(image, (180, 290), .95 + .08 * ease(progress), (159, 279), SIZE, INK)
        return image, stage

    @staticmethod
    def iris(base, detail, point, progress, show_ring=True):
        radius = 2 + round(485 * ease(progress))
        area = (point[0] - radius, point[1] - radius, point[0] + radius, point[1] + radius)
        mask = Image.new("L", SIZE)
        ImageDraw.Draw(mask).ellipse(area, fill=255)
        base.paste(detail, (0, 0), mask)
        if show_ring:
            ImageDraw.Draw(base).ellipse(area, outline=MINT, width=2)
        return base

    def frame(self, index, tight=0):
        at = index / FPS
        intake, _, _, _, wide = self.bounds
        if at < REVEAL_END:
            push = ease((at - REVEAL_START) / (REVEAL_END - REVEAL_START))
            scene, hood = self.highway(at, push, tight * (1 - push))
            if push > .4:
                scene = self.iris(scene, self.v_block(index, True), hood, (push - .4) / .6)
        elif index < intake:
            scene = self.v_block(index, True)
            if index >= intake - 15:
                scene = self.iris(scene, self.section(index)[0], project(-63, 58, 63),
                                  (index - intake + 15) / 15)
        elif index < wide:
            scene, stage = self.section(index)
        else:
            scene = self.v_block(index, False)
            if index < wide + 13:
                scene = self.iris(scene, self.section(wide - 1)[0], project(-63, 58, 63), (wide + 13 - index) / 13)
            if at > ROAD_BACK:
                pull = ease((at - ROAD_BACK) / (30 - ROAD_BACK))
                road = self.highway(at - 30, tight=(1 - pull) * 1.2)[0]
                scene = Image.blend(scene, road, pull)
        picture = Image.new("RGB", SIZE, "#0b1924")
        picture.paste(scene.crop(STAGE), STAGE[:2])
        draw = ImageDraw.Draw(picture)
        draw.rectangle(STAGE, outline="#517480")
        draw.line((16, 140, 61, 140), fill=GOLD, width=2)
        draw.line((270, 427, 304, 427), fill=MINT, width=2)
        SAFE.text(draw, (160, 78), "THE MOTION LABS", 11, MINT, "mt", MONO)
        if at < REVEAL_END or at >= 29.4:
            title, note, tint = "HOW A V8 WORKS", "8 PISTONS   /   1 SHAFT", GOLD
        elif index < intake:
            title, note, tint = "TWO BANKS", "4 CYLINDERS PER SIDE", MINT
        elif index < wide:
            title, note, tint = LABELS[stage], f"CYLINDER 1   /   {stage + 1} OF 4", COLORS[stage]
        else:
            title, note, tint = "FIRING IN SEQUENCE", "4 POWER STROKES PER TURN", GOLD
        SAFE.text(draw, (160, 97), title, 23, LIGHT, "mt")
        SAFE.text(draw, (160, 124), note, 12, tint, "mt", MONO)
        if wide + 13 <= index < round(ROAD_BACK * FPS):
            active = self.fire_step[index] % 8
            for rank, cylinder in enumerate(ORDER):
                x = 37 + 35 * rank
                shade = GOLD if rank == active else "#7198a7"
                draw.rounded_rectangle((x-11, 388, x+11, 407), 3, fill="#102833", outline=shade)
                SAFE.text(draw, (x, 392), str(cylinder), 12, shade, "mt", MONO)
        words, active = self.captions.caption(index)
        if words:
            SAFE.highlighted(draw, (160, 464), words, active, 20, 266, accent=GOLD)
        return picture


def sound_score(picture, folder):
    rng = np.random.default_rng(507)
    at = np.arange(30 * RATE) / RATE
    phase = np.interp(at, np.arange(picture.count + 1) / FPS, picture.turns)
    level = np.interp(at, (0, 1.6, 4.2, 20, 23, 28.5, 30), (.17, .16, .025, .018, .07, .13, .16))
    motor = level * (.70 * np.sin(TAU * (52 * at + 2 * phase)) + .24 * np.sin(TAU * (105 * at + 4 * phase)))
    stereo = np.column_stack((motor, motor))
    intake, compression, spark, exhaust, wide = (frame / FPS for frame in picture.bounds)
    cues = (
        (REVEAL_START, "rise", 262, .33, -.14), (REVEAL_END, "metal", 445, .28, 0),
        (intake, "rise", 185, .30, -.22), (compression, "metal", 620, .31, 0),
        (spark, "zap", 1280, .40, 0), (spark, "thud", 106, .59, 0),
        (exhaust, "fall", 310, .38, .26), (wide, "rise", 280, .31, .04),
        (ROAD_BACK, "rise", 160, .32, 0),
    )
    for when, style, pitch, gain, pan in cues:
        add(stereo, when, cue_sound(style, pitch, rng) * gain, pan)
    for index in picture.fires:
        if wide * FPS <= index < ROAD_BACK * FPS:
            cylinder = ORDER[picture.fire_step[index] % 8]
            pan = -.23 if cylinder % 2 else .23
            add(stereo, index / FPS, cue_sound("thud", 104 + cylinder * 3, rng) * .23, pan)
    edge = round(.045 * RATE)
    fade = np.sin(np.linspace(0, math.pi / 2, edge)) ** 2
    stereo[:edge] *= fade[:, None]
    stereo[-edge:] *= fade[::-1, None]
    score = folder / "score.wav"
    write_wav(score, stereo, RATE)
    return score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    story = json.loads(STORY.read_text(encoding="utf-8"))
    if args.prepare:
        make_voice(story, WORK, "small.en")
    captions = BlueprintCaptions(read_words(WORK / "words.json", FPS), 30 * FPS)
    picture = Picture(captions)
    print(f"Word-aligned beat frames: {picture.bounds}; crankshaft {picture.crank_word}", flush=True)
    subtitle_file(story, WORK, captions)
    if args.review:
        frames = sorted({0, 30, 60, 105, 151, *picture.bounds, picture.bounds[2] + 12,
                         picture.bounds[-1] + 35, 769, 840, 899})
        for index in frames:
            picture.frame(index).save(WORK / f"frame_{index:04}.png")
        write_review_sheet(WORK, frames, FPS, "Shorts")
        for name, tight in (("wide", 0), ("tight", 1)):
            picture.frame(14, tight).save(WORK / f"opening-{name}.png")
    if args.final:
        output = output_path(STORY, Path(story["slug"] + ".mp4"), "pixel")
        if output.exists():
            raise FileExistsError(output)
        with tempfile.TemporaryDirectory(dir=WORK) as location:
            folder = Path(location)
            audio = master(sound_score(picture, folder), WORK / "voice.wav", folder, 30, control_foley=True)
            pending = folder / "verified.mp4"
            target = (1080, 1920)
            encode(pending, audio, (picture.frame(index) for index in range(picture.count)), SIZE, target, FPS)
            verify(pending, target, FPS, picture.count)
            with output.open("xb") as delivered, pending.open("rb") as verified:
                shutil.copyfileobj(verified, delivered)
            print(f"Delivered {output}", flush=True)


if __name__ == "__main__":
    main()
