"""Render the opt-in Motion LAB gasoline engine Short on the native pixel grid."""

import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image, ImageColor, ImageDraw

from car_opening import HighwayOpening, ease
from layout import SafeArea
from master_audio import master
from narration import read_words, transcribe
from pixel_scene import CarEngine, SIZE, Timeline
from render import encode, verify, write_review_sheet
from sound import RATE, TAU, add

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "shorts_v2"))
from blueprint_audio import BlueprintCaptions, reconcile, srt_time
from short_audio import cue_sound, default_voice_assets, narrate, write_wav

FPS = 30
REVEAL, COMPRESS, POWER, EXHAUST, DRIVE, RAMP, EXIT = 11, 16, 21, 26, 31, 36, 39
STROKES = ("intake", "compression", "combustion", "exhaust")
PHASE_NAMES = ("INTAKE", "COMPRESS", "POWER", "EXHAUST")
BG, GRID, WHITE = "#0b101b", "#162033", "#f8fafc"
CYAN, AMBER, GREEN, RED = "#38bdf8", "#f59e0b", "#5de8b1", "#fb6b6c"
PHASE_COLORS = (CYAN, AMBER, GREEN, "#fc9170")
TEXT = SafeArea(14, 60, 298, 490)
STAGE = (14, 121, 298, 421)
MONO = "consolab.ttf"

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
DITHER = np.tile(BAYER, (SIZE[1] // 4, SIZE[0] // 4)) / 16


def colors(start, finish, weight):
    a, b = ImageColor.getrgb(start), ImageColor.getrgb(finish)
    return tuple(round(x + (y - x) * weight) for x, y in zip(a, b))


def backdrop():
    sky = np.array([ImageColor.getrgb(color) for color in
                    ("#272748", "#4a3a64", "#724866", "#ab626d", "#dc8a78", "#f1ad86")])
    band = np.clip((np.arange(SIZE[1]) - 118) / 106, 0, 1) * (len(sky) - 1)
    index = np.minimum(np.floor(band[:, None]).astype(int) + (DITHER < band[:, None] % 1), len(sky) - 1)
    return sky[index].astype(np.uint8)


def view_of(canvas, center, scale, target, size, background):
    a = 1 / scale
    x = center[0] - target[0] * a
    y = center[1] - target[1] * a
    return canvas.transform(size, Image.Transform.AFFINE, (a, 0, x, 0, a, y),
                            Image.Resampling.NEAREST, fillcolor=background)


def stage_layer():
    layer = Image.new("RGB", SIZE, BG)
    draw = ImageDraw.Draw(layer)
    for x in range(4, SIZE[0], 12):
        draw.line((x, 123, x, 427), fill=GRID)
    for y in range(129, 427, 12):
        draw.line((4, y, 359, y), fill=GRID)
    return layer


class HiddenPartLabels:
    """The episode has one screen-space label set."""

    @staticmethod
    def text(*_args, **_kwargs):
        pass


class Picture:
    def __init__(self, story, captions=None):
        self.duration = story["duration"]
        self.rpm = story["model_rpm"]
        self.top_rpm = story["top_rpm"]
        self.spark = captions.word_frame("spark", "ignition") / FPS if captions else POWER
        slow_strokes = []
        bounds = (REVEAL, COMPRESS, self.spark, EXHAUST, DRIVE)
        for start, end in zip(bounds, bounds[1:]):
            duration = end - start
            speed = 30 / (self.rpm * duration)
            slow_strokes.append({"seconds": duration, "rpm": [self.rpm, self.rpm], "speed": [speed, speed]})
        running = 30 / self.rpm
        self.timeline = Timeline({
            "shaft_per_turn": 1,
            "beats": [
                *slow_strokes,
                {"seconds": RAMP - DRIVE, "rpm": [self.rpm, self.rpm], "speed": [running, running]},
                {"seconds": EXIT - RAMP, "rpm": [self.rpm, self.top_rpm], "speed": [running, 1]},
                {"seconds": self.duration - EXIT, "rpm": [self.top_rpm, self.top_rpm], "speed": [1, 1]},
            ],
        })
        self.engine = CarEngine({"cinematic_intro": True, "seed": 307}, HiddenPartLabels())
        self.road = HighwayOpening(307)
        self.blueprint = stage_layer()
        self.sky = backdrop()
        self.captions = captions

    def state(self, at):
        return self.timeline.angle(at - REVEAL)

    def road_layer(self, clock, push=0, close=0):
        canvas = Image.new("RGB", SIZE, "#221c38")
        if push > 0:
            point = self.road.draw(canvas, clock, push, "hood_zoom")
        else:
            point = self.road.draw(canvas, clock, .91, "highway")
        pixels = np.asarray(canvas).copy()
        empty_sky = np.all(pixels == (34, 28, 56), axis=2)
        pixels[empty_sky] = self.sky[empty_sky]
        canvas = Image.fromarray(pixels)
        scale = 1.06 + close * .28
        canvas = view_of(canvas, (181, 282), scale, (156, 269), SIZE, BG)
        return canvas, (round(156 + (point[0] - 181) * scale),
                        round(269 + (point[1] - 282) * scale))

    def parts(self, at, view=None, progress=None, zoom=1.0, impact=0):
        state = self.state(at)
        phase_pos = (state.turns % 2) * 2
        phase = min(3, int(phase_pos + 1e-9))
        if view is None:
            view = STROKES[phase]
        if progress is None:
            progress = max(0, phase_pos - phase)
        canvas = self.blueprint.copy()
        self.engine.draw(canvas, 1, state.turns, at, phase, {"view": view, "seconds": 5},
                         cut_progress=progress)
        if view == "combustion" and 0 <= at - self.spark < .14:
            draw = ImageDraw.Draw(canvas)
            draw.line(((181, 213), (177, 218), (182, 221), (178, 227)), fill=WHITE, width=2)
            draw.point((175, 223), fill="#ffdc84")
            draw.point((185, 224), fill="#fff4cb")
        if view == "exhaust" and at < REVEAL:
            draw = ImageDraw.Draw(canvas)
            plume = ease((at - 5) / 2)
            path = ((201, 222), (223, 201), (260, 186), (289, 176))
            draw.line(path, fill=colors("#703134", RED, plume), width=3, joint="curve")
            draw.polygon(((287, 171), (300, 172), (291, 181)), fill=RED)
            for i in range(16):
                x = (at * 42 + i * 11) % 105
                y = 221 - x * .45 + (i % 5 - 2) * (2 + x / 30)
                draw.rectangle((193 + int(x), int(y), 194 + int(x), int(y) + 1),
                               fill=("#fcac79", "#e25f59", "#933e50")[i % 3])
        return view_of(canvas, (180, 291), .91 * zoom, (156 + impact, 268), SIZE, BG)

    def accelerated(self, at):
        spread = min(.031, (at - RAMP) / 45)
        current = self.parts(at, "crankshaft")
        if spread > 0:
            for index, alpha in enumerate((.21, .14, .09), 1):
                previous = self.parts(max(RAMP, at - spread * index / 3), "crankshaft")
                current = Image.blend(current, previous, alpha)
        return current

    def link_diagram(self, draw, at):
        state = self.state(at)
        text_y = 396
        for i, (x, label) in enumerate(zip((66, 156, 244), ("CRANK", "GEARS", "WHEELS"))):
            angle = TAU * state.turns / ((1, 2, 3)[i])
            edge = (x + 7 * math.cos(angle), 378 + 7 * math.sin(angle))
            draw.ellipse((x - 8, 370, x + 8, 386), outline=GREEN, width=2)
            draw.line((x, 378, *edge), fill=WHITE, width=2)
            TEXT.text(draw, (x, text_y), label, 10, WHITE, "mt", MONO)
        for x in (99, 186):
            draw.line((x, 378, x + 25, 378), fill=GREEN, width=1)
            draw.polygon(((x + 25, 375), (x + 30, 378), (x + 25, 381)), fill=GREEN)

    def telemetry(self, draw, at):
        state = self.state(at)
        if state.scale >= .995:
            speed_label = "REAL SPEED"
        elif at >= RAMP:
            speed_label = f"{state.scale:.2f}x PLAYBACK"
        else:
            denominator = int(round(1 / state.scale, -1))
            speed_label = f"~1/{denominator} SPEED"
        draw.rounded_rectangle((16, 64, 296, 95), 3, fill="#141e2c", outline="#34445d")
        TEXT.text(draw, (25, 72), speed_label, 13, CYAN, "lt", MONO)
        TEXT.text(draw, (287, 70), f"{round(state.rpm):,} RPM", 13, WHITE, "rt", MONO)
        for i in range(10):
            x = 195 + 9 * i
            color = AMBER if i < round(state.rpm / self.top_rpm * 10) else "#324259"
            draw.rectangle((x, 85, x + 6, 88), fill=color)

        if at < DRIVE:
            active = min(3, int((state.turns % 2) * 2 + 1e-9))
            for i, (label, hue) in enumerate(zip(PHASE_NAMES, PHASE_COLORS)):
                x = 16 + i * 71
                color = hue if i == active else "#9aabc3"
                draw.rectangle((x, 103, x + 67, 117), fill="#121b29", outline=color)
                TEXT.text(draw, (x + 34, 106), f"{i + 1} {label}", 9, color, "mt", MONO)
        else:
            label = "FOLLOW THE ROTATION" if at < RAMP else "THROTTLE UP"
            TEXT.text(draw, (156, 105), label, 12, GREEN, "mt", MONO)

    def frame(self, index, opening="wide"):
        at = index / FPS
        cut = None
        if at < 2.0:
            scene, _ = self.road_layer(at, close=.86 if opening == "tight" else 0)
        elif at < 5:
            p = ease((at - 2) / 3)
            scene, hood = self.road_layer(at, push=p, close=.86 * (1 - p) if opening == "tight" else 0)
            if p > .35:
                cut = self.parts(at, "exhaust", .825)
                radius = 2 + round(364 * ease((p - .35) / .65))
                iris = Image.new("L", SIZE)
                bbox = (hood[0] - radius, hood[1] - radius, hood[0] + radius, hood[1] + radius)
                ImageDraw.Draw(iris).ellipse(bbox, fill=255)
                scene = Image.blend(scene, self.blueprint, .53 * ease((p - .25) / .75))
                scene.paste(cut, (0, 0), iris)
                ImageDraw.Draw(scene).ellipse(bbox, outline=GREEN, width=2)
        elif at < 9.8:
            scene = self.parts(at, "exhaust", .825)
        elif at < REVEAL:
            scene = self.parts(at, "intake", 0)
            top = self.parts(at, "exhaust", .825)
            y = round(421 - (421 - 121) * ease((at - 9.8) / (REVEAL - 9.8)))
            if y > 121:
                scene.paste(top.crop((0, 121, SIZE[0], y)), (0, 121))
                ImageDraw.Draw(scene).line((16, y, 296, y), fill=CYAN, width=2)
        elif at < DRIVE:
            since = at - self.spark
            shake = (2, -2, 1, -1, 0)[round(since * FPS)] if 0 <= since < 4 / FPS else 0
            zoom = 1 + .045 * ease((at - COMPRESS) / 4) * (1 - ease((at - EXHAUST) / 3))
            scene = self.parts(at, zoom=zoom, impact=shake)
        elif at < RAMP:
            scene = self.parts(at, "crankshaft")
        elif at < EXIT:
            scene = self.accelerated(at)
        else:
            p = ease((at - EXIT) / (self.duration - EXIT))
            road, _ = self.road_layer(at - self.duration, close=1.6 * (1 - p))
            scene = Image.blend(self.parts(at, "crankshaft", zoom=1 - .15 * p), road, p)

        frame = Image.new("RGB", SIZE, BG)
        frame.paste(scene.crop(STAGE), STAGE[:2])
        draw = ImageDraw.Draw(frame)
        draw.rectangle((14, 121, 297, 420), outline="#43516b")
        draw.line((14, 121, 57, 121), fill=AMBER, width=2)
        draw.line((255, 420, 297, 420), fill=GREEN, width=2)
        brand = SafeArea(14, 30, 298, 58)
        brand.text(draw, (156, 43), "THE MOTION LABS", 11, "#8da2bb", "mt", MONO)
        if at < 5 or at >= 40.45:
            TEXT.text(draw, (156, 72), "HOW DOES A CAR", 22, WHITE, "mt")
            TEXT.text(draw, (156, 95), "ENGINE WORK?", 23, WHITE, "mt")
        elif at < 9.8:
            TEXT.text(draw, (156, 71), "IF A VALVE STAYS OPEN", 20, WHITE, "mt")
            TEXT.text(draw, (156, 103), "PRESSURE ESCAPES", 12, RED, "mt", MONO)
        elif at < REVEAL:
            TEXT.text(draw, (156, 77), "X-RAY MODE", 21, CYAN, "mt")
            TEXT.text(draw, (156, 103), "ONE GASOLINE CYLINDER", 12, WHITE, "mt", MONO)
        elif at < 40.45:
            self.telemetry(draw, at)
        if DRIVE <= at < EXIT:
            self.link_diagram(draw, at)
        if self.captions:
            words, active = self.captions.caption(index)
            if words:
                TEXT.highlighted(draw, (156, 454), words, active, 19, 279, accent="#ffd083")
        return frame


def make_voice(story, work, model):
    voice_file = work / "voice.wav"
    narrate({"duration": story["duration"], "beats": story["narration"]}, voice_file, default_voice_assets())
    heard = transcribe(voice_file, FPS, model)
    expected = " ".join(row["voice"] for row in story["narration"]).split()
    words, changes = reconcile(expected, heard)
    if not words or [word.text for word in words] != expected:
        raise RuntimeError("Whisper alignment did not match the narration")
    serial = [{"word": w.text, "start": w.start / FPS, "end": w.end / FPS} for w in words]
    (work / "words.json").write_text(json.dumps(serial, indent=2), encoding="utf-8")
    print("Whisper reconciliation:", changes, flush=True)


def subtitle_file(story, work, caption):
    rows = [f"{i}\n{srt_time(page[0].start)} --> {srt_time(page[-1].end)}\n"
            + " ".join(word.text for word in page) for i, page in enumerate(caption.pages, 1)]
    (work / (story["slug"] + ".srt")).write_text("\n\n".join(rows) + "\n", encoding="utf-8")


def original_score(picture, work):
    duration = picture.duration
    rng = np.random.default_rng(707)
    t = np.arange(round(duration * RATE)) / RATE
    road = np.interp(t, (0, 2, 5, 38.9, 40.7, duration), (1, 1, 0, 0, 1, 1))
    # Whole-Hz harmonics meet at the seam of this integer-second Short.
    bed = .047 * np.sin(TAU * 58 * t) + .029 * np.sin(TAU * 116 * t) + .012 * np.sin(TAU * 174 * t)
    bed *= .23 + .77 * road
    stereo = np.column_stack((bed, bed))
    for beat in np.arange(5.0, RAMP, .5):
        index = round(beat * 2) % 8
        note = (55, 82.41, 110, 130.81, 55, 82.41, 98, 110)[index]
        pulse = np.arange(round(.16 * RATE)) / RATE
        melody = np.sin(TAU * note * pulse) + .19 * np.sin(TAU * note * 3 * pulse)
        gain = .018 if not 9.5 <= beat < 11 else .005
        add(stereo, beat, gain * melody * np.minimum(1, pulse * 500) * np.exp(-22 * pulse))
    cues = (
        (2.13, "rise", 234, .18, 0),
        (5.05, "fall", 260, .13, .25),
        (9.80, "zap", 540, .13, 0),
        (REVEAL, "metal", 780, .14, -.23),
        (COMPRESS, "metal", 520, .16, 0),
        (picture.spark, "zap", 1180, .20, 0),
        (picture.spark + 1 / FPS, "thud", 86, .31, 0),
        (EXHAUST, "fall", 210, .15, .22),
        (DRIVE, "metal", 410, .18, 0),
    )
    for at, style, pitch, gain, pan in cues:
        add(stereo, at, cue_sound(style, pitch, rng) * gain, pan)
    first = round(RAMP * RATE)
    clock = t[first:]
    # The four-cylinder engine has two power strokes per crankshaft revolution.
    step_count = np.array([picture.state(f / FPS).turns * 2 for f in range(round(RAMP * FPS), round(duration * FPS) + 1)])
    cycle = np.interp(clock, np.arange(len(step_count)) / FPS + RAMP, step_count)
    mix = np.interp(clock, (RAMP, RAMP + .22, EXIT, duration - .25), (0, 1, 1, 0))
    p = cycle % 1
    beat = (1 - np.exp(-p * 100)) * np.exp(-p * 11)
    rhythm = .22 * beat * np.sin(TAU * (91 * clock + p * .14)) + .07 * np.sin(TAU * cycle)
    riff = .026 * np.sin(TAU * 165 * clock) * beat
    stereo[first:, 0] += mix * (rhythm + riff)
    stereo[first:, 1] += mix * (rhythm - .55 * riff)
    # Keep encoder/filter phase shifts from creating a click on replay.
    edge = round(.065 * RATE)
    fade = np.sin(np.linspace(0, np.pi / 2, edge)) ** 2
    stereo[:edge] *= fade[:, None]
    stereo[-edge:] *= fade[::-1, None]
    score = work / "score.wav"
    write_wav(score, stereo, RATE)
    return score


def opening_review(picture, work):
    times = (0, 1, 2.0, 3.5)
    sheet = Image.new("RGB", (4 * 180, 2 * 346), "#151b25")
    draw = ImageDraw.Draw(sheet)
    for row, option in enumerate(("wide", "tight")):
        for col, at in enumerate(times):
            x, y = col * 180, row * 346
            frame = picture.frame(round(at * FPS), option)
            sheet.paste(frame.resize((180, 320), Image.Resampling.NEAREST), (x, y + 26))
            draw.text((x + 5, y + 5), f"{option} / {at:.1f}s", fill=WHITE)
    sheet.save(work / "opening-comparison.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--model", default="small.en")
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    story = json.loads((ROOT / "stories" / "car-engine-pixel-cutaway.json").read_text(encoding="utf-8"))
    count = round(story["duration"] * FPS)
    if args.prepare:
        make_voice(story, work, args.model)
    caption = BlueprintCaptions(read_words(work / "words.json", FPS), count)
    subtitle_file(story, work, caption)
    picture = Picture(story, caption)
    if args.review:
        opening_review(picture, work)
        frames = [round(at * FPS) for at in (0, 1, 2, 3.5, 6.5, 10.4, 13.2, 19.3, picture.spark, 22.27, 28.8,
                                             33, 36.7, 38.4, 39.7, 40.967)]
        for frame in frames:
            picture.frame(frame).save(work / f"frame_{frame:04}.png")
        write_review_sheet(work, frames, FPS, "Shorts")
    if args.output:
        output = args.output.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.exists():
            raise FileExistsError(output)
        score = original_score(picture, work)
        with tempfile.TemporaryDirectory(dir=work) as location:
            scratch = Path(location)
            mixed = master(score, work / "voice.wav", scratch, story["duration"], control_foley=True)
            pending = scratch / "car-engine.mp4"
            size = (1080, 1920)
            encode(pending, mixed, (picture.frame(i) for i in range(count)), SIZE, size, FPS)
            verify(pending, size, FPS, count)
            with output.open("xb") as delivered, pending.open("rb") as original:
                shutil.copyfileobj(original, delivered)


if __name__ == "__main__":
    main()

