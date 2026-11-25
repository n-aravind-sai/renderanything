"""Finish the four-chapter Motion Labs landscape companion."""

import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import master_audio
from blueprint_audio import BlueprintCaptions, srt_time
from blueprint_foley import ELEVATOR, RESULT, SCAN, WHEELS, WINDOW, recorded, separate_mix
from blueprint_picture import AMBER, CYAN, FPS, RED, WHITE
from long_narration import MANIFEST
from long_picture import Landscape, SIZE, mono, title_lines
from narration import Word
from render import encode, verify
from render_blueprint import trim_audio
from short_audio import RATE, add, soundtrack, write_wav


ORDER = ("rounded-airplane-windows", "train-wheel-curve", "car-wheel-speeds", "elevator-overspeed")
CLIPS = dict(zip(ORDER, (WINDOW, WHEELS, WHEELS, ELEVATOR)))
SLUG = "4-hidden-engineering-tricks"
TITLE = "4 Hidden Engineering Tricks That Keep Your World Working"


def command(*args):
    subprocess.run(args, check=True)


def read_project(work, original, *, for_preview=False):
    originals = {key: json.loads((original / key / "timing.json").read_text(encoding="utf-8")) for key in ORDER}
    contents = json.loads(MANIFEST.read_text(encoding="utf-8"))
    sections = []
    for stub in contents["sections"]:
        take = work / stub["key"] / "timing.json"
        if for_preview and not take.exists():
            continue
        item = json.loads(take.read_text(encoding="utf-8"))
        item["starts"] = [beat["frame"] for beat in item["beats"]]
        sections.append(item)
    return Landscape(sections, originals)


def preview(work, project):
    intro = project.sections[0]
    silence = work / "silent.m4a"
    command("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-t", "4", "-c:a", "aac", str(silence))
    sheet = Image.new("RGB", (800, 478), "#121b2b")
    for row, option in enumerate(("a", "b")):
        encode(work / f"opening-{option}-mute.mp4", silence,
               (project.frame(intro, i, option) for i in range(120)), SIZE, (960, 540), FPS)
        for col, at in enumerate((15, 105)):
            x, y = col * 400, row * 239
            mono(ImageDraw.Draw(sheet), (x + 7, y + 5), f"{option.upper()} · {at / FPS:.1f}s")
            tile = project.frame(intro, at, option).resize((400, 225), Image.Resampling.LANCZOS)
            sheet.paste(tile, (x, y + 14))
    sheet.save(work / "opening-comparison.jpg", quality=93)


def cue_rows(project, section):
    key = section["key"]
    if key == "intro":
        count = section["beats"][0]["count"]
        clips = (WINDOW[0], WHEELS[0], WHEELS[3], ELEVATOR[0])
        for i, clip in enumerate(clips):
            yield math.ceil(i * count / 4) + 3, clip, .17, (-.22, -.08, .09, .22)[i]
        yield section["beats"][1]["frame"], SCAN, .15, 0
        return
    if key == "outro":
        yield 2, RESULT, .12, 0
        return

    rig = project.rigs[key]
    ends = project.ends[key]
    track = [(round(at * FPS), clip, pan) for (at, _, _, _, pan), clip in zip(rig.cues(), CLIPS[key], strict=True)]
    for beat in section["beats"]:
        scene = beat["scene"]
        if key == ORDER[0] and scene == 4:
            yield beat["frame"] + math.floor(.27 * (beat["count"] - 1)) + 1, WINDOW[0], .18, .19
            continue
        if not isinstance(scene, int):
            yield beat["frame"] + 2, RESULT, .12, 0
            continue
        start, end = ends[scene:scene + 2]
        for marked, clip, pan in track:
            if start <= marked < end:
                fraction = (marked - start) / max(1, end - start - 1)
                yield beat["frame"] + round(fraction * (beat["count"] - 1)), clip, .20 if scene != 2 else .16, pan
        if key == ORDER[3] and scene == 0:
            yield beat["frame"] + 12, ELEVATOR[0], .14, -.16


def audio(project, work):
    clips = []
    for chapter in project.sections:
        folder = work / chapter["key"]
        count = chapter["count"]
        duration = count / FPS
        cues = list(cue_rows(project, chapter))
        motif = ORDER[0] if chapter["key"] == "intro" else ORDER[2] if chapter["key"] == "outro" else chapter["key"]
        scan = next((frame for frame, clip, *_ in cues if clip == SCAN), None)
        story = {"id": motif, "duration": duration}
        if scan is not None:
            story["beats"] = [{}, {}, {"title": "X-RAY MODE", "frame": scan}]
        bed = folder / "music.wav"
        soundtrack(story, bed, ())
        effects = np.zeros((round(duration * RATE), 2))
        for index, clip, level, pan in cues:
            add(effects, index / FPS, recorded(clip, clip == SCAN) * level, pan)
        foley = folder / "effects.wav"
        write_wav(foley, effects, RATE)
        clips.append(separate_mix(bed, foley, folder / "voice.wav", folder, len(effects)))
    playlist = work / "mixes.ffconcat"
    with playlist.open("w", encoding="utf-8") as stream:
        stream.write("ffconcat version 1.0\n")
        for path in clips:
            stream.write(f"file '{path.resolve().as_posix()}'\n")
    combined = work / "program-mix.wav"
    command("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(playlist),
            "-c:a", "pcm_f32le", str(combined))
    count = sum(section["count"] for section in project.sections)
    mastered = master_audio.master(combined, None, work, count / FPS)
    exact = work / "program-audio.m4a"
    trim_audio(mastered, exact, count / FPS)
    return exact, count


def chapters(project):
    offset = 0
    for section in project.sections:
        yield section, offset
        offset += section["count"]


def timestamp(frame):
    m, s = divmod((frame + FPS // 2) // FPS, 60)
    return f"{m}:{s:02d}"


def captions(project, work, path):
    rows = []
    for section, offset in chapters(project):
        source = work / section["key"] / "aligned.json"
        words = [Word(**word) for word in json.loads(source.read_text(encoding="utf-8"))]
        for page in BlueprintCaptions(words, section["count"]).pages:
            start, stop = offset + page[0].start, offset + page[-1].end
            rows.append(f"{len(rows) + 1}\n{srt_time(start)} --> {srt_time(max(stop, start + 1))}\n"
                        + " ".join(word.text for word in page))
    path.write_text("\n\n".join(rows) + "\n", encoding="utf-8")


def thumbnail(project, path):
    image = Image.new("RGB", SIZE, "#0b101b")
    draw = ImageDraw.Draw(image)
    mono(draw, (25, 23), "THE MOTION LABS", 18, WHITE)
    title_lines(draw, (25, 55), "HIDDEN ENGINEERING", 47, 594)
    for x, key, scene, color in ((25, ORDER[0], 2, RED), (322, ORDER[3], 2, CYAN)):
        pane = project.view(key, scene, .7)
        pane = pane.crop((0, 43, 284, 259)).resize((293, 222), Image.Resampling.NEAREST)
        image.paste(pane, (x, 121))
        ImageDraw.Draw(image).rectangle((x - 1, 120, x + 293, 343), outline=color, width=2)
    image.resize((1280, 720), Image.Resampling.NEAREST).save(path, quality=95, subsampling=0)


def metadata(project, path, duration):
    stamp = "\n".join(f"{timestamp(at)} {s['name']}" for s, at in chapters(project))
    path.write_text(f"""# {TITLE}

**Final master** [{SLUG}.mp4]({SLUG}.mp4) · {duration:.2f} seconds · [English captions](captions/{SLUG}.srt) · [Thumbnail](thumbnails/{SLUG}_thumb.jpg)

**Description**

```text
A rounded window, a tapered train wheel, a differential, and an elevator's rail brake. Four familiar machines hide surprising ways to manage stress, motion, and force. Follow each mechanism into X-ray, then see what changes on the replay.

{stamp}

#Engineering #HowItWorks #PixelArt
```

**Editorial score 86/100** · Hook 23 · Escalation 17 · Payoff 19 · Freshness 17 · Evidence 10. Recognizable failures open each chapter, and the added pressure, radius, speed, and braking comparisons carry the explanation beyond the Shorts.

**Sources** [FAA Comet case study](https://www.faa.gov/lessons_learned/transport_airplane/accidents/G-ALYV) · [FRA wheel and rail study](https://railroads.dot.gov/sites/fra.dot.gov/files/fra_net/14599/Analytical%20and%20Expermimental%20Determination%20of%20Nonlinear%20Wheel%20Rail%20Geometric%20Constraints%20Dec%201975.pdf) · [MIT differential explanation](https://www.mit.edu/course/2/2.972/www/reports/differential/differential.html) · [Otis elevator safety systems](https://www.otis.com/en/us/tools-resources/high-rise-safety-systems/)

**Sound credits** Kokoro af_heart voice, original RenderAnything score, and [SFX Kit by Wyzowl (CC0)](https://github.com/wyzowl/sfx-kit).
""", encoding="utf-8")


def master(project, work, destination):
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "captions").mkdir(exist_ok=True)
    (destination / "thumbnails").mkdir(exist_ok=True)
    mixed, count = audio(project, work)
    target = work / "picture-and-sound.mp4"
    frames = (project.frame(section, index) for section in project.sections for index in range(section["count"]))
    encode(target, mixed, frames, SIZE, (1920, 1080), FPS)
    marks = work / "chapters.ffmeta"
    with marks.open("w", encoding="utf-8") as output:
        output.write(";FFMETADATA1\n")
        for section, offset in chapters(project):
            output.write(f"[CHAPTER]\nTIMEBASE=1/30\nSTART={offset}\nEND={offset + section['count']}\n"
                         f"title={section['name']}\n")
    staged = work / f"{SLUG}.mp4"
    command("ffmpeg", "-v", "error", "-y", "-i", str(target), "-f", "ffmetadata", "-i", str(marks),
            "-map", "0:v", "-map", "0:a", "-map_chapters", "1", "-map_metadata", "1", "-c", "copy",
            "-movflags", "+faststart", str(staged))
    verify(staged, (1920, 1080), Fraction(FPS, 1), count)
    captions(project, work, destination / "captions" / f"{SLUG}.srt")
    staged.replace(destination / staged.name)
    thumbnail(project, destination / "thumbnails" / f"{SLUG}_thumb.jpg")
    metadata(project, destination / f"{SLUG}-publishing.md", count / FPS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("original", type=Path)
    parser.add_argument("mode", choices=("preview", "master"))
    parser.add_argument("--destination", type=Path)
    args = parser.parse_args()
    project = read_project(args.work, args.original, for_preview=args.mode == "preview")
    if args.mode == "preview":
        preview(args.work, project)
    else:
        if args.destination is None:
            parser.error("master requires --destination")
        master(project, args.work, args.destination)
