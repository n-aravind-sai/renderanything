"""Render the connected Pixel Cutaway revision of the electric toothbrush Short."""

import argparse
import json
import math
from pathlib import Path
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

from electric_toothbrush import (
    CYAN, FPS, INK, LIME, MINT, PINK, SIZE, WHITE, YELLOW,
    arc_arrow, backgrounds, box, bristles, circle, gear, pill, point, sound_window, text, tooth,
)
from blueprint_audio import BlueprintCaptions, reconcile, srt_time, trim
from layout import SafeArea
from master_audio import master
from narration import read_words, transcribe
from pixel_cutaway_beats import (
    STAGE, Camera, SpeedRamp, before_after, cutaway, ease, flow_path, outlined_caption, pan_zoom,
)
from render import encode, verify, write_review_sheet
from short_audio import cue_sound, default_voice_assets, write_wav
from sound import RATE, TAU, add

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent / "renders/previews/pixel-cutaway/electric-toothbrush"
METADATA = ROOT / "stories/electric-toothbrush-pixel-cutaway.json"

MOTOR, PINION, CRANK, HEAD = (117, 322), (117, 263), (117, 225), (171, 174)
BATTERY = (117, 384)
REST_ANGLE = math.atan2(CRANK[1] - HEAD[1], CRANK[0] - HEAD[0])
CRANK_HZ = 8
REVEAL, MOTOR_IN, MOTOR_OUT = 4, 6.05, 8.10
ASSEMBLY, BRUSH_IN, SPARKLE = 13.02, 20.42, 23.87
FRAMINGS = (
    (0, Camera(132, 278, 1.02)), (3.52, Camera(132, 278, 1.02)),
    (4.04, Camera(123, 331, 1.31)),
    (5.96, Camera(123, 331, 1.31)), (6.43, Camera(*MOTOR, 2.96)),
    (7.79, Camera(*MOTOR, 2.96)), (8.42, Camera(141, 215, 1.92)),
    (12.82, Camera(141, 215, 1.92)), (13.38, Camera(137, 285, 1.07)),
    (19.92, Camera(137, 285, 1.07)), (20.49, Camera(*HEAD, 1.52)),
)
TOOTH_STAGE = (182, 210, 226, 365)
BRAND = SafeArea(14, 28, 298, 58)


def transition(at, start, end):
    return ease((at - start) / (end - start))


def framing(at):
    for (start, first), (stop, last) in zip(FRAMINGS, FRAMINGS[1:]):
        if at <= stop:
            return pan_zoom(first, last, (at - start) / (stop - start))
    return FRAMINGS[-1][1]


def prepare_voice(story, count):
    from kokoro_onnx import Kokoro

    rate = 24000
    assets = default_voice_assets()
    engine = Kokoro(str(assets / "kokoro-v1.0.int8.onnx"), str(assets / "voices-v1.0.bin"))
    signal = np.zeros(count * rate // FPS)
    for index, line in enumerate(story["narration"]):
        start = line["start"] + (.10 if not index else .07)
        following = story["narration"][index + 1]["start"] if index + 1 < len(story["narration"]) else count / FPS
        limit = line.get("voice_until", following) - .04
        spoken, actual_rate = engine.create(line["voice"], voice="af_heart", speed=story["voice_speed"],
                                            lang="en-us", trim=False)
        if actual_rate != rate:
            raise ValueError(f"Unexpected Kokoro sample rate {actual_rate}")
        spoken = trim(spoken)
        spoken *= min(3.0, .66 / np.max(np.abs(spoken)))
        fade = np.linspace(0, 1, 96)
        spoken[:len(fade)] *= fade
        spoken[-len(fade):] *= fade[::-1]
        if start + len(spoken) / rate > limit:
            raise ValueError(f"Narration exceeds its picture slot at {start:.2f}s")
        position = round(start * rate)
        signal[position:position + len(spoken)] = spoken
    voice = WORK / "voice.wav"
    write_wav(voice, signal, rate)
    expected = " ".join(line["voice"] for line in story["narration"]).split()
    words, changes = reconcile(expected, transcribe(voice, FPS, "small.en"))
    if [word.text for word in words] != expected:
        raise ValueError(f"Whisper alignment needs review: {changes}")
    serial = [{"word": word.text, "start": word.start / FPS, "end": word.end / FPS} for word in words]
    (WORK / "words.json").write_text(json.dumps(serial, indent=2), encoding="utf-8")


def shell_image(swing):
    layer = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(layer)
    neck = [(103,312),(105,237),(119,216),(149,187),(175,190),
            (157,217),(137,243),(133,310)]
    draw.polygon(neck, fill="#1db8ad", outline=INK, width=3)
    draw.line([(115,296),(115,238),(139,212),(160,194)], fill=CYAN, width=5)
    draw.rounded_rectangle((76,286,164,429), 32, fill="#251760", outline=INK, width=3)
    draw.rounded_rectangle((72,280,160,424), 31, fill="#21dcc0", outline=INK, width=4)
    draw.rounded_rectangle((81,288,150,416), 24, fill="#84ffdb", outline="#167d9e", width=2)
    draw.rounded_rectangle((97,334,137,400), 16, fill="#6b34d1", outline=INK, width=2)
    for y in range(344, 394, 9):
        draw.line((103, y, 131, y), fill="#aa85fa", width=2)
    circle(draw, (117,318), 12, LIME, INK, 2)
    draw.arc(box((117,318),6), 40, 322, fill="#156f70", width=2)
    draw.line((117, 310, 117, 316), fill="#156f70", width=2)
    bristles(draw, HEAD, .78, swing)
    return layer


def rotor(draw, angle, trail):
    circle(draw, MOTOR, 25, "#17244f", "#c0ccff", 2)
    circle(draw, MOTOR, 20, "#2e316b")
    draw.arc(box(MOTOR,20), 135, 225, fill=CYAN, width=4)
    draw.arc(box(MOTOR,20), 315, 405, fill=PINK, width=4)
    if trail:
        first = math.degrees(angle) - trail
        draw.arc(box(MOTOR,15), first, first+trail, fill="#7d618e", width=3)
    for index in range(3):
        a = angle + index * TAU / 3
        draw.line((point(MOTOR,4,a), point(MOTOR,15,a)), fill="#e3a65a", width=5)
        for radius in (7,11,15):
            winding = point(MOTOR, radius, a)
            draw.line((point(winding,3,a+math.pi/2), point(winding,3,a-math.pi/2)), fill=YELLOW, width=2)
    circle(draw, MOTOR, 4, WHITE, CYAN)
    circle(draw, point(MOTOR, 10, angle), 2, MINT)


def diagram(angle, pin, axis, swing, trail, current_phase):
    layer = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(layer)
    outline = [(103,311),(105,243),(94,223),(118,200),(147,182),(162,150),
               (192,150),(203,175),(195,199),(154,223),(138,248),(133,308)]
    draw.polygon(outline, fill="#232662", outline="#ac81f4", width=2)
    draw.rounded_rectangle((74,280,160,423), 30, fill="#182c58", outline="#64edec", width=3)
    bx, by = BATTERY
    draw.rounded_rectangle((bx-23, by-20, bx+23, by+19), 9, fill="#39cd9f", outline=INK, width=2)
    draw.rectangle((bx-7,by-25,bx+7,by-19),fill=YELLOW,outline=INK)
    draw.line((bx-5,by,bx+5,by), fill=WHITE, width=2)
    draw.line((bx,by-5,bx,by+5), fill=WHITE, width=2)
    flow_path(draw, ((138,385),(152,385),(152,334),(139,334)), "#69dcff", current_phase, count=2)
    draw.line((117, 358, 117, 346), fill=YELLOW, width=4)
    draw.line((MOTOR, PINION), fill=INK, width=13)
    draw.line((MOTOR, PINION), fill=CYAN, width=6)
    for index in range(4):
        y = 273 + index * 8
        x = 117 + 2.65 * math.sin(angle + index * .7)
        draw.line((x-2,y+2,x+2,y-2), fill=WHITE, width=1)
    gear(draw, PINION, 16, 10, -angle * 1.8, CYAN)
    gear(draw, CRANK, 27, 18, angle, PINK)
    if trail:
        end = math.degrees(angle)
        draw.arc(box(CRANK, 13), end-trail, end, fill="#ba698b", width=3)
    bristles(draw, HEAD, .78, swing)
    draw.line((HEAD, point(HEAD,94,axis)), fill=INK, width=15)
    draw.line((HEAD, point(HEAD,94,axis)), fill=LIME, width=11)
    draw.line((point(HEAD,57,axis),point(HEAD,94,axis)), fill="#1b4548", width=5)
    circle(draw,pin,5,INK)
    circle(draw,pin,3,YELLOW)
    circle(draw,HEAD,8,"#33738d",CYAN,2)
    draw.line((HEAD,point(HEAD,6,axis)),fill=LIME,width=2)
    rotor(draw,-angle*1.8,trail)
    return layer


class Picture:
    def __init__(self, story, captions):
        self.captions = captions
        self.plates = backgrounds()
        self.ramp = SpeedRamp(((0,1), (6.78,1), (7.42,.25), (16.62,.25),
                               (20.25,1), (story["duration"],1)))
        self.dirty = Image.new("RGBA", SIZE)
        tooth(ImageDraw.Draw(self.dirty),0,0)
        self.clean = Image.new("RGBA", SIZE)
        tooth(ImageDraw.Draw(self.clean),0,1)

    def mechanism(self, at):
        angle = TAU * CRANK_HZ * float(self.ramp.elapsed(at)) + .62
        pin = point(CRANK, 13, angle)
        axis = math.atan2(pin[1]-HEAD[1], pin[0]-HEAD[0])
        return angle, pin, axis, axis - REST_ANGLE

    def backdrop(self, at):
        first, second, weight = (0,1,transition(at,3.50,4.22))
        if at > 7.74:
            first, second, weight = (1,2,transition(at,7.74,8.33))
        if at > 12.82:
            first, second, weight = (2,3,transition(at,12.82,13.38))
        if at > 20.30:
            first, second, weight = (3,4,transition(at,20.30,20.80))
        return Image.blend(self.plates[first], self.plates[second], weight)

    def scrub(self, at, swing):
        progress = max(0, min(1, (at - 20.9) / 2.35))
        teeth = before_after(self.dirty, self.clean, TOOTH_STAGE, progress)
        layer = Image.new("RGBA", SIZE)
        # Register the head to the end of the camera push before it moves onto the tooth.
        x = 156 - 24 * transition(at,20.55,21.02) + 62 * transition(at,21.12,23.30) - 43 * transition(at,23.45,23.82)
        y = 277 - 16 * transition(at,20.55,21.02)
        layer.alpha_composite(teeth)
        draw = ImageDraw.Draw(layer)
        draw.rounded_rectangle((x-19,y+29,x+18,419), 14, fill=CYAN, outline=INK, width=3)
        draw.line((x-9,y+47,x-9,405), fill=WHITE, width=3)
        bristles(draw, (x,y), 1.12, swing)
        if 21.25 < at < 23.30:
            for i in range(12):
                p = (at * 1.3 + i / 12) % 1
                fx = x + 37 + p * (19 + i % 3 * 7)
                fy = y - 14 - p * 47 + i % 5 * 8
                circle(draw, (fx,fy), 1 + i % 3, (CYAN,LIME,WHITE,PINK)[i%4], INK)
        if at >= SPARKLE:
            scale = transition(at,SPARKLE,SPARKLE+.09)
            r = 13 * scale
            sx, sy = 267, 221
            draw.polygon(((sx-r,sy),(sx-2,sy-2),(sx,sy-r),(sx+2,sy-2),
                          (sx+r,sy),(sx+2,sy+2),(sx,sy+r),(sx-2,sy+2)), fill=WHITE)
        return layer

    def label(self, draw, camera, origin, label, pos, hue, width):
        start = camera.locate(origin)
        end = (pos[0] - width/2, pos[1]+10) if pos[0] > start[0] else (pos[0] + width/2, pos[1]+10)
        if STAGE[0] <= start[0] <= STAGE[2] and STAGE[1] <= start[1] <= STAGE[3]:
            draw.line((start, (end[0],start[1]), end), fill=hue, width=1)
        pill(draw, pos[0], pos[1], label, hue, width)

    def frame(self, frame):
        at = frame / FPS
        camera = framing(at)
        angle, pin, axis, swing = self.mechanism(at)
        trail = 34 * transition(float(self.ramp.rate(at)),.75,1)
        opaque = shell_image(swing)
        exposed = diagram(angle, pin, axis, swing, trail, float(self.ramp.elapsed(at)) * 1.1)
        reveal = transition(at,3.70,4.45)
        scene = camera.crop(cutaway(opaque, exposed, reveal))
        if at >= BRUSH_IN:
            scene = Image.blend(scene,self.scrub(at,swing),transition(at,BRUSH_IN,20.84))
        backdrop = self.backdrop(at)
        region = scene.crop(STAGE)
        backdrop.paste(region, STAGE[:2], region)
        draw = ImageDraw.Draw(backdrop)
        BRAND.text(draw, (156, 39), "THE MOTION LABS", 11, "#e0d3ff", "mt", "consolab.ttf")
        if at < 3.53:
            text(draw,156,68,"HOW AN ELECTRIC",12,CYAN,mono=True)
            text(draw,156,88,"TOOTHBRUSH WORKS",27)
            arc_arrow(draw,camera.locate(HEAD),52,28,70,LIME,3)
            arc_arrow(draw,camera.locate(HEAD),52,199,241,PINK,3,True)
        elif 4.05 <= at < 5.98:
            text(draw,156,84,"INSIDE THE HANDLE",22,CYAN)
            if at > 4.45:
                self.label(draw,camera,(117,287),"SHAFT",(239,249),CYAN,70)
                self.label(draw,camera,MOTOR,"MOTOR",(239,302),PINK,76)
                self.label(draw,camera,BATTERY,"BATTERY",(239,375),LIME,83)
        elif 6.37 <= at < 7.84:
            text(draw,156,82,"THE MOTOR",24,CYAN)
            if at >= 6.43:
                self.label(draw,camera,(98,322),"MAGNET",(64,366),PINK,75)
                self.label(draw,camera,(117,322),"ROTOR",(240,366),YELLOW,68)
        elif 8.32 <= at < 12.84:
            text(draw,156,82,"SPIN TO ROCK",25,PINK)
            if at > 8.47:
                self.label(draw,camera,pin,"OFF-CENTER PIN",(78,383),YELLOW,116)
                self.label(draw,camera,point(HEAD,46,axis),"SLOTTED ROCKER",(228,347),LIME,124)
        elif 13.34 <= at < 20.03:
            text(draw,156,67,"THE CONNECTED MECHANISM",11,CYAN,mono=True)
            text(draw,156,87,"FROM MOTOR TO BRISTLES",20)
            self.label(draw,camera,HEAD,"BRISTLES",(67,157),CYAN,86)
            self.label(draw,camera,point(HEAD,46,axis),"ROCKER",(241,215),LIME,72)
            self.label(draw,camera,CRANK,"PIN",(59,254),YELLOW,55)
            self.label(draw,camera,MOTOR,"MOTOR",(240,322),PINK,74)
        elif at >= 21.10:
            text(draw,156,87,"THE SCRUB",25,LIME)
        if 6.45 <= at <= 20.42:
            rate = float(self.ramp.rate(at))
            if rate <= .251:
                label = "1/4 SPEED"
            elif at >= 20.25:
                label = "FULL SPEED"
            elif rate >= .999:
                label = "1x SPEED"
            else:
                label = "SPEEDING UP" if at > 16.6 else "SLOWING DOWN"
            pill(draw, 156, 406, label, LIME if rate < .99 else CYAN, 107)
        if self.captions:
            words, active = self.captions.caption(frame)
            outlined_caption(draw, words, active)
        return backdrop


def soundtrack(picture, captions, count):
    duration = count / FPS
    samples = count * RATE // FPS
    t = np.arange(samples) / RATE
    with wave.open(str(WORK / "voice.wav"), "rb") as stream:
        voice = np.frombuffer(stream.readframes(stream.getnframes()), dtype="<i2") / 32768
        voice_rate = stream.getframerate()
    voice = np.interp(t, np.arange(len(voice)) / voice_rate, voice)
    duck = np.ones(samples)
    for word in captions.words:
        duck = np.minimum(duck,1-.70*sound_window(t,word.start/FPS-.06,word.end/FPS+.10,.07,.095))
    phase = TAU * 192 * picture.ramp.elapsed(t)
    motor = .019*np.sin(phase) + .016*np.sin(2*phase+.2) + .022*np.sin(4*phase) + .010*np.sin(6*phase+.2)
    show_motor = (sound_window(t,-.08,3.50,.10,.16)+sound_window(t,6.41,7.79,.11,.12)
                  +sound_window(t,13.35,21.01,.09,.17))
    rate = picture.ramp.rate(t)
    motor *= show_motor * (.68 + .32*rate) * (.64+.36*duck)
    pattern = (82.41, 123.47, 164.81, 147, 73.42, 110, 146.83, 164.81)
    music = np.zeros(samples)
    for index, start in enumerate(np.arange(0,duration,.248)):
        at = round(start*RATE)
        length = min(samples-at,round(.22*RATE))
        clock = np.arange(length) / RATE
        frequency = pattern[index % len(pattern)]
        pulse = (np.sin(TAU * frequency*clock) + .33*np.sin(TAU*frequency*3*clock)
                 + .17*np.sin(TAU*frequency*5*clock))
        pulse *= np.minimum(1,clock*170) * np.exp(-19*clock)
        music[at:at+length] += pulse*(.044 if index%4 == 0 else .034)
    music *= duck * (1 - .42 * np.minimum(1,show_motor))
    stereo = np.column_stack((voice*.56 + motor + music, voice*.56 + motor*.95 + music*.93))
    rng = np.random.default_rng(25)
    cues = (
        (.15,"metal",760,.065,0), (4.06,"rise",410,.045,0), (6.43,"metal",610,.051,-.12),
        (8.36,"metal",490,.068,.18), (9.90,"catch",325,.043,-.12), (13.32,"bell",610,.051,.13),
        (21.03,"bite",180,.090,-.18), (21.53,"bite",205,.063,-.10),
        (22.07,"bite",217,.075, .0), (22.62,"bite",205,.070,.12), (SPARKLE,"bell",1030,.12,.28),
    )
    for at, kind, frequency, level, pan in cues:
        add(stereo,at,cue_sound(kind,frequency,rng)*level,pan)
    fade = round(.04 * RATE)
    stereo[-fade:] *= np.linspace(1,0,fade)[:,None]
    path = WORK / "mix.wav"
    write_wav(path,stereo,RATE)
    np.savez(WORK / "mix-review.npz", buzz=motor, music=music, voice=voice*.56)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    story = json.loads(METADATA.read_text(encoding="utf-8"))
    count = round(story["duration"] * FPS)
    WORK.mkdir(parents=True,exist_ok=True)
    if args.prepare:
        prepare_voice(story,count)
    captions = BlueprintCaptions(read_words(WORK/"words.json",FPS),count)
    picture = Picture(story,captions)
    if args.review:
        times = (0,.06,1.5,3.8,4.8,6.21,6.62,7.53,8.12,8.82,10.14,12.8,13.55,16.9,20.30,21.13,22.75,23.93)
        frames = [round(at*FPS) for at in times]
        for frame in frames:
            picture.frame(frame).save(WORK / f"frame_{frame:04}.png")
        write_review_sheet(WORK,frames,FPS,"Shorts")
    if args.output:
        output = args.output.resolve()
        if output.exists():
            raise FileExistsError(output)
        rows = [f"{i}\n{srt_time(page[0].start)} --> {srt_time(page[-1].end)}\n"
                + " ".join(word.text for word in page) for i,page in enumerate(captions.pages,1)]
        (WORK/(story["slug"]+".srt")).write_text("\n\n".join(rows)+"\n",encoding="utf-8")
        mix = soundtrack(picture,captions,count)
        with tempfile.TemporaryDirectory(dir=WORK) as path:
            scratch = Path(path)
            mastered = master(mix,None,scratch,count/FPS)
            pending = scratch / "pending.mp4"
            size = (1080,1920)
            encode(pending,mastered,(picture.frame(i) for i in range(count)),SIZE,size,FPS)
            verify(pending,size,FPS,count)
            pending.rename(output)


if __name__ == "__main__":
    main()

