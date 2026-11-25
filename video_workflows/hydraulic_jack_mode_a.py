"""Render the approved Mode A workshop comparison with Maya."""
import argparse
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import wave

from hydraulic_jack_short import (
    CREAM, DELIVERY, FPS, GOLD, INK, INLET, MUTED, OUTLET, RATE, ROOT, STEEL, TEAL,
    JackPicture, add, ease, encode, flow, grip_points, master, np, piece, prepare_mix,
    recorded, rod, round_part, soundtrack, trim_audio, verify, write_wav,
)
from PIL import Image, ImageDraw

from audio_vnext import Captions
from canvas_characters import capture_pose_layers
from canvas_session import CanvasSession
from narration import read_words

OUTPUT = ROOT.parent / "renders/previews/motion-labs-hydraulic-jack-mode-a"
MAYA = ROOT / "motion_labs_vnext/jack_maya.js"
TARGET = .40
FIRST_LIFT = .098
LEVER_PIVOT = (-.48, 1.94, .25)
LEVER_RADIUS = .75
LEVER_STROKE = .366
FLOOR = -1.44


@dataclass(frozen=True)
class Shot:
    beat: str
    tool: str
    stroke: float
    rise: float
    cut: float = 0
    phase: str = ""
    concern: bool = False
    ready: float = 1


def lever_points(stroke):
    angle = math.asin(-.18 / LEVER_RADIUS + LEVER_STROKE * stroke / LEVER_RADIUS)
    x, y, z = LEVER_PIVOT
    tip = (x - 1.72 * math.cos(angle), y - 1.72 * math.sin(angle), z)
    inner = (x - 1.35 * math.cos(angle), y - 1.35 * math.sin(angle), z)
    toe = (x + LEVER_RADIUS * math.cos(angle), y + LEVER_RADIUS * math.sin(angle), z)
    return tip, inner, toe


class Workshop(JackPicture):
    def __init__(self, story, words):
        super().__init__(story, Captions(words, story))
        self.words = words
        self.count = story["count"]
        self.starts = [beat["frame"] for beat in self.beats]
        self.cues = (
            self.cue("hook", "maya raised"),
            self.cue("stakes", "long lever"),
            self.cue("early", "one push"),
            self.cue("early", "little jack"),
            self.cue("early", "maya went back"),
            self.cue("reversal", "maya raised"),
            self.cue("reversal", "block came right back down"),
            self.cue("reveal", "a push"),
            self.cue("reveal", "return stroke"),
            self.cue("reveal", "steel ball"),
            self.cue("reveal", "pump refilled"),
            self.cue("proof", "reached the line"),
            self.cue("proof", "because"),
        )

    def cue(self, beat_id, phrase):
        beat = next(b for b in self.beats if b["id"] == beat_id)
        words = [w for w in self.words if beat["frame"] <= w.start < beat["stop"]]
        keys = [re.sub("[^a-z]", "", w.text.lower()) for w in words]
        wanted = phrase.split()
        return next(w.start for i, w in enumerate(words) if keys[i:i+len(wanted)] == wanted)

    def shot(self, i):
        hook, pick, one, change, back, reset, fall, push, returns, seats, refills, reached, loop = self.cues
        stakes, early, reversal, reveal, proof = self.starts[1:]
        if i < stakes:
            stroke = 1 - ease((i + 6) / (hook + 23))
            return Shot("hook", "jack", stroke, TARGET)
        if i < early:
            return Shot("stakes", "lever", 0, 0, ready=ease((i - pick + 11) / 22))
        if i < reversal:
            if change <= i < back:
                stroke = ease((i - change - 4) / 23)
                return Shot("early", "jack", stroke, FIRST_LIFT * stroke)
            stroke = ease((i - one) / 28) if i < change else 1
            return Shot("early", "lever", stroke, LEVER_STROKE * stroke)
        if i < reveal:
            if i < fall:
                stroke = 1 - .12 * ease((i - reset) / (fall - reset))
            else:
                stroke = .88 * (1 - ease((i - fall) / 23))
            return Shot("reversal", "lever", stroke, LEVER_STROKE * stroke, concern=i >= reset)
        if i < proof:
            cut = ease((i - push + 8) / 22) * (1 - ease((i - proof + 20) / 20))
            if i < returns:
                stroke = ease((i - push - 3) / 34)
                return Shot("reveal", "jack", stroke, FIRST_LIFT * stroke, cut, "lift")
            # The outlet closes before the incoming oil reaches the pump.
            stroke = 1 - .05 * ease((i - returns) / 13) - .95 * ease((i - seats) / (refills - seats + 23))
            return Shot("reveal", "jack", stroke, FIRST_LIFT, cut, "sealed" if i < refills else "refill")
        part = min(3, (i - proof) / (reached - proof + 9) * 3)
        if part >= 3:
            return Shot("proof", "jack", 1-.014*ease((i-loop)/max(1, self.count-loop-1)), TARGET)
        cycle = int(part)
        step = part - cycle
        stroke = ease(step/.63) if step < .63 else 1 - ease((step-.63)/.37)
        if cycle == 2 and step >= .63:
            stroke = 1
        made = cycle + ease(step/.63)
        return Shot("proof", "jack", stroke, FIRST_LIFT + (TARGET-FIRST_LIFT)*made/3)

    def begin_stage(self, extent):
        focus = (-.87+.19*extent, .97-.16*extent, .07)
        eye = (focus[0]+.65-.42*extent, focus[1]+.74, 8.4)
        self.stage.begin(eye, focus, 8.68-1.54*extent, "#293434", "#7D7970",
                         (-.48, .79, .51))

    def box(self, position, half_size, color):
        self.stage.draw("box", position, half_size, color, shine=.34)

    def draw_fixture_base(self):
        self.box((0, FLOOR-.22, .45), (11, .22, 12), "#5F5950")
        self.box((0, 1.85, -1.33), (12, 3.6, .09), "#454B49")
        self.box((0, -.78, -1.217), (12, .042, .022), "#313B39")
        self.box((0, 2.96, -1.203), (12, .013, .018), "#5D6259")
        self.box((.06, -.13, .23), (1.68, .095, .86), "#6C5850")
        self.box((.06, -.034, .23), (1.69, .028, .86), "#817267")
        for x in (-1.47, 1.58):
            for z in (-.41, .87):
                self.box((x, -.77, z), (.078, .66, .067), "#464B46")
        self.box((.04, -.88, -.38), (1.52, .049, .05), "#474944")
        self.box((1.24, 1.56, .16), (.055, 1.55, .074), "#687771")
        for height, color in ((0, "#A6BDB4"), (FIRST_LIFT, "#ADBFAD"), (TARGET, "#FFCF65")):
            self.box((1.18, 2.09+height, .615), (.18, .014, .023), color)

    def draw_grip(self, grip, tip):
        end = tuple(a+(b-a)*1.46 for a,b in zip(tip,grip))
        super().draw_grip(end,tip)

    def draw_check_valves(self, phase):
        # The reservoir feeds leftward. The outlet feeds rightward.
        for x,y,z,active,direction in ((-.40,.32,.83,"refill",-1),(-.38,.49,.50,"lift",1)):
            self.box((x-.072*direction,y,z),(.017,.097,.082),"#657D73")
            ball = x + (.092*direction if active == phase else 0)
            self.stage.draw("sphere",(ball,y,z),(.067,.067,.067),STEEL,shine=.8)

    def lever(self, shot):
        self.begin_stage(0)
        self.draw_fixture_base()
        tip, inner, toe = lever_points(shot.stroke)
        self.box((-.48, .29, .25), (.41, .28, .32), "#384C4B")
        for z in (.07, .44):
            self.box((-.48, 1.26, z), (.105, .70, .064), "#667670")
        self.stage.draw("sphere", (-.48, LEVER_PIVOT[1], .44), (.105, .105, .054), "#C4B69B", shine=.7)
        rod(self.stage, tip, toe, .045, STEEL)
        rod(self.stage, tip, tuple(np.asarray(inner)+(.13,0,0)), .075, "#566D69")
        rod(self.stage, toe, (toe[0], 2.067+shot.rise, .25), .09, "#738781")
        self.box((toe[0], 2.067+shot.rise, .25), (.21, .022, .145), "#93A79D")
        self.draw_load(shot.rise)
        if shot.beat == "stakes":
            # The red body in the bay behind the plain lever is the second option.
            self.box((.62,.13,-.69), (.61,.09,.27), "#4B5350")
            round_part(self.stage,.73,.45,-.66,.30,.63,"#A44D39")
            round_part(self.stage,.73,.78,-.66,.13,.17,"#A1ABA1")
            rod(self.stage,(.46,.35,-.57),(-.19,.69,-.57),.045,"#986352")
        return self.stage.image()

    def project(self, point):
        return tuple(k*2 for k in self.stage.project(point))

    def pose(self, i):
        shot = self.shot(i)
        self.begin_stage(shot.cut)
        floor = (-2.54 if shot.tool == "lever" else -2.62, FLOOR, .62)
        origin = self.project(floor)
        unit = (origin[1]-self.project((floor[0], FLOOR+1, floor[2]))[1])*.034
        if shot.tool == "lever":
            tip, inner, _ = lever_points(shot.stroke)
        else:
            _, tip, inner = grip_points(shot.stroke)
        outer = tuple(a + (b-a)*.30 for a,b in zip(tip,inner))
        inside = tuple(a + (b-a)*1.27 for a,b in zip(tip,inner))
        hands = [self.project((x, y, z+.085)) for x,y,z in (outer,inside)]
        if shot.ready < 1:
            free = ((origin[0]+11*unit, origin[1]-72*unit),
                    (origin[0]+22*unit, origin[1]-76*unit))
            hands = [tuple(a+(b-a)*shot.ready for a,b in zip(home,handle)) for home,handle in zip(free,hands)]
        angle = math.atan2(hands[1][1]-hands[0][1], hands[1][0]-hands[0][0])
        react = ease((i-self.cues[6]-26)/21) if shot.concern else 0
        lean = shot.stroke * .49 * shot.ready + .19*react
        look = -.10 if shot.ready < .4 or shot.rise >= TARGET-.002 else .07+lean*.27+.29*react
        return {"origin": origin, "unit": unit, "hands": hands, "angle": angle,
                "lean": lean, "look": look,
                "blink": i % 143 in (67,68,69), "concern": shot.concern}

    def frame(self, i, layer, *, show_captions=True):
        shot = self.shot(i)
        if shot.tool == "lever":
            scene = self.lever(shot)
        elif shot.cut:
            opened = self.geometry(True, shot.stroke, shot.rise, shot.cut, shot.phase)
            scene = opened if shot.cut >= .998 else Image.blend(
                self.geometry(False, shot.stroke, shot.rise, shot.cut, shot.phase), opened, shot.cut)
        else:
            scene = self.geometry(False, shot.stroke, shot.rise, 0, "")
        image = scene.resize(DELIVERY, Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(image)
        if shot.cut > .8:
            self.draw_oil(draw, shot, i)
        with layer.open() as actor:
            image.paste(actor, (layer.x, layer.y), actor)
        draw = ImageDraw.Draw(image)
        self.titles(draw, shot, i)
        words, _ = self.captions.caption(i)
        if show_captions and words:
            message = " ".join(words)
            size = 53 if len(message) < 25 else 45
            piece(draw, message, (515, 1436), size, CREAM)
        return image

    def draw_oil(self, draw, shot, i):
        if shot.phase == "lift":
            if shot.stroke < .995:
                flow(draw, self.stage, OUTLET, i/FPS, GOLD)
            route, color = (.25, .73, .43), GOLD
        elif shot.phase == "refill":
            if shot.stroke > .015:
                flow(draw, self.stage, INLET, i/FPS, TEAL)
            route, color = (-.40, .32, .83), TEAL
        else:
            route, color = (-.38, .49, .51), GOLD
        x, y = self.project(route)
        draw.line(((x,y), (x+27,y+45), (x+66,y+45)), fill=color, width=3)
        draw.ellipse((x-11,y-11,x+11,y+11), outline=color, width=3)

    def titles(self, draw, shot, i):
        piece(draw, "THE MOTION LAB", (86, 191), 29, MUTED, anchor="lm")
        if shot.beat in ("hook", "proof") and shot.rise >= TARGET-.002:
            title, color = "THE BLOCK HOLDS", GOLD
        elif shot.cut > .8:
            title, color = {"lift": ("OIL UNDER THE PISTON", GOLD),
                            "sealed": ("OUTLET SEALED", GOLD),
                            "refill": ("PUMP REFILLS", TEAL)}[shot.phase]
        elif shot.beat == "reversal":
            title, color = ("THE LEVER RESETS", CREAM) if shot.rise > .02 else ("LIFT LOST", GOLD)
        elif shot.beat in ("early", "stakes"):
            title, color = ("PLAIN LEVER", CREAM) if shot.tool == "lever" else ("HYDRAULIC JACK", CREAM)
        else:
            title, color = "HYDRAULIC JACK", CREAM
        piece(draw, title, (83, 270), 57 if len(title)<20 else 51, color, anchor="lm")
        if shot.cut < .15:
            x,y = self.project((1.25, 2.09+TARGET, .64))
            color = GOLD if shot.rise >= TARGET-.002 else MUTED
            piece(draw, "TARGET", (x-1,y-28), 22, color)


def capture(picture, frames, session=None):
    poses = [(i, picture.pose(i)) for i in frames]
    if session is None:
        return capture_pose_layers(dict(poses), *DELIVERY, 1, MAYA)
    layers = {}
    for start in range(0,len(poses),16):
        layers.update(session.paint(poses[start:start+16], DELIVERY))
    if len(layers) != len(poses):
        raise ValueError("Canvas 2D did not return every character pose.")
    return layers


def review(picture):
    hook, pick, one, swap, back, reset, fall, push, returns, seats, refills, reached, loop = picture.cues
    frames = [0,hook+18,pick+20,one+28,swap+31,back+5,reset+7,fall+30,
              push+22,seats+7,refills+13,picture.starts[-1]+21,reached+12,picture.count-1]
    layers = capture(picture, frames)
    sheet = Image.new("RGB", (5*216, math.ceil(len(frames)/5)*413), INK)
    draw = ImageDraw.Draw(sheet)
    for j, i in enumerate(frames):
        x, y = j%5*216, j//5*413
        label = f"{j+1:02d}   {i/FPS:05.2f}s   {picture.shot(i).beat}"
        draw.text((x+8,y+7),label,fill=CREAM)
        image = picture.frame(i, layers[i]).resize((216,384), Image.Resampling.LANCZOS)
        sheet.paste(image, (x,y+25))
        if i in (0,push+22,seats+7,refills+13,picture.count-1):
            picture.frame(i, layers[i]).save(OUTPUT/f"review-{j+1:02d}.jpg", quality=93)
    sheet.save(OUTPUT/"contact-sheet.jpg", quality=94)
    cover_frame = hook + 18
    picture.frame(cover_frame, layers[cover_frame], show_captions=False).save(OUTPUT/"cover.png")


def motion_preview(picture, session):
    _, _, _, _, _, reset, fall, push, _, seats, refills, reached, _ = picture.cues
    ranges = (
        range(0, 94), range(reset-9, fall+49), range(push-20, push+58),
        range(seats-6, seats+42), range(refills-6, refills+42),
        range(reached-37, picture.count), range(0, 50),
    )
    size = (432, 768)
    command = [
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
        "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(OUTPUT/"motion-review-checked.mp4"),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as job:
        for frames in ranges:
            layers = capture(picture, frames, session)
            for i in frames:
                image = picture.frame(i, layers[i]).resize(size, Image.Resampling.LANCZOS)
                job.stdin.write(image.tobytes())
        job.stdin.close()
        if job.wait():
            raise RuntimeError("Could not encode the workshop motion preview.")


def render(picture, story, session):
    with tempfile.TemporaryDirectory(dir=OUTPUT) as directory:
        work = Path(directory)
        score = work/"score.wav"
        soundtrack({"id": "fiber-bend", "duration": story["duration"]}, score, ())
        with wave.open(str(score), "rb") as raw:
            data = np.frombuffer(raw.readframes(raw.getnframes()),dtype="<i2")
        bed = data.reshape(-1,2).astype(float)/32768 * .24
        _, _, one, swap, _, reset, fall, push, _, seats, refills, reached, _ = picture.cues
        light = "mechanical/mechanical-switch-light.wav"
        latch = "mechanical/mechanical-latch-light.wav"
        events = (
            (8,light,.055), (one+26,latch,.105), (swap+24,latch,.065),
            (reset-8,latch,.095), (fall+22,latch,.16), (push+25,latch,.08),
            (seats+2,light,.085), (refills+3,light,.045),
        )
        start = picture.starts[-1]
        period = (reached-start+9)/3
        for i,event,gain in (*events, *((int(start+(j+.60)*period),latch,.081) for j in range(3))):
            add(bed, i/FPS, recorded(event)*gain)
        write_wav(score, bed, RATE)
        combined = work/"combined.wav"
        prepare_mix(score, OUTPUT/"voice.wav", combined, len(bed))
        audio = work/"exact.m4a"
        trim_audio(master(combined,None,work,story["duration"]),audio,story["duration"])

        def frames():
            for start in range(0, picture.count, 120):
                batch = range(start, min(start+120, picture.count))
                layers = capture(picture, batch, session)
                for i in batch:
                    yield picture.frame(i, layers[i])

        out = work/"render.mp4"
        encode(out, audio, frames(), DELIVERY, DELIVERY, FPS, scaling="lanczos")
        verify(out, DELIVERY, FPS, picture.count)
        final = OUTPUT/"why-the-jack-doesnt-drop-maya.mp4"
        out.replace(final)
        print(final, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--motion-preview", action="store_true")
    args = parser.parse_args()
    story = json.loads((OUTPUT/"timing.json").read_text(encoding="utf-8"))
    picture = Workshop(story, read_words(OUTPUT/"words.json", FPS))
    if args.review:
        review(picture)
    else:
        browser = os.environ.get("CHROME", "C:/Program Files/Google/Chrome/Application/chrome.exe")
        with CanvasSession(browser, MAYA) as session:
            if args.motion_preview:
                motion_preview(picture, session)
            else:
                render(picture, story, session)
