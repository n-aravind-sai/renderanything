"""Render Motion LAB pixel-art cutaways to vertical MP4s or review frames."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

from delivery import is_delivery_path, output_path
from layout import PLATFORMS, SafeArea
import master_audio
from narration import Narration, read_words, transcribe
from pixel_scene import PixelScene, SIZE
from pixel_shorts import PixelShort
from presets import PRESETS, review_frames
from sound import write_score

ROOT = Path(__file__).resolve().parent


def validate(config):
    if config.get("kind") != "pixel":
        raise ValueError("The active renderer expects a Motion LAB pixel story.")
    if config["fps"] not in (24, 25, 30, 50, 60):
        raise ValueError("fps must be 24, 25, 30, 50 or 60")
    if config["mechanism"] not in ("wankel", "cam", "clipper", "oilrig", "carengine"):
        raise ValueError("mechanism must be wankel, cam, clipper, oilrig or carengine")
    if not 1 <= len(config["title"]) <= 2 or not 1 <= len(config["track"]) <= 4:
        raise ValueError("Use one or two title lines and one to four track cells")
    if not config["beats"] or config["max_rpm"] <= 0:
        raise ValueError("The pixel story needs beats and a positive max_rpm")
    expected_ratio = 3 if config["mechanism"] == "wankel" else 1
    if config["shaft_per_turn"] != expected_ratio:
        raise ValueError(f"The selected mechanism requires shaft_per_turn={expected_ratio}")
    for beat in config["beats"]:
        limits = beat.get("zoom", [1, 1])
        if (beat["seconds"] <= 0 or len(beat["speed"]) != 2 or len(beat["rpm"]) != 2 or
            not all(0 < speed <= 1 for speed in beat["speed"]) or
            not all(0 < rpm <= config["max_rpm"] for rpm in beat["rpm"]) or
            len(limits) != 2 or not all(0.7 <= scale <= 1.4 for scale in limits)):
            raise ValueError("Each beat needs seconds, two in-range RPM values, two positive playback speeds and valid zoom")
        if "highlight" in beat and not 0 <= beat["highlight"] < len(config["track"]):
            raise ValueError("highlight must index a track cell")
        if config["mechanism"] == "clipper" and beat.get("view") not in ("tool", "teeth", "cam", "power"):
            raise ValueError("clipper view must be tool, teeth, cam or power")
        if config["mechanism"] == "oilrig" and beat.get("view") not in ("platform", "derrick", "bop", "mud", "bit", "flow"):
            raise ValueError("oilrig view must be platform, derrick, bop, mud, bit or flow")
        if config["mechanism"] == "carengine" and beat.get("view") not in ("highway", "hood_zoom", "intake", "compression", "combustion", "exhaust", "crankshaft"):
            raise ValueError("carengine view must be highway, hood_zoom, intake, compression, combustion, exhaust or crankshaft")
    if config["mechanism"] == "clipper" and config.get("variant", "clipper") not in ("clipper", "saw"):
        raise ValueError("clipper variant must be clipper or saw")


def encode(out, mix, frames, source_size, target_size, fps, scaling="neighbor"):
    width, height = target_size
    source_width, source_height = source_size
    command = [
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size",
        f"{source_width}x{source_height}", "-framerate", str(fps), "-i", "-", "-i", str(mix),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "fast", "-crf", "17",
        "-vf", f"scale={width}:{height}:flags={scaling}:out_color_matrix=bt709,setsar=1", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
        "-c:a", "copy", "-movflags", "+faststart", str(out),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as job:
        try:
            for index, frame in enumerate(frames):
                job.stdin.write(frame.tobytes())
                if index % (fps * 5) == 0:
                    print(f"Compositing {index / fps:.0f}s", flush=True)
            job.stdin.close()
        except BaseException:
            job.kill()
            raise
        if job.wait():
            raise RuntimeError("FFmpeg encode failed")


def verify(path, size, fps, count):
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)
    ], text=True)
    streams = json.loads(probe)["streams"]
    video = next(s for s in streams if s["codec_type"] == "video")
    audio = next(s for s in streams if s["codec_type"] == "audio")
    if ((video["width"], video["height"]) != size or Fraction(video["avg_frame_rate"]) != fps or
        int(video["nb_frames"]) != count or video["codec_name"] != "h264" or
        audio["codec_name"] != "aac" or audio["channels"] != 2 or audio["sample_rate"] != "48000" or
        abs(float(video["duration"]) - float(audio["duration"])) > 1 / fps):
        raise RuntimeError("Output video or audio stream did not match the project's frame and format settings")
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"], check=True)
    master_audio.report(*master_audio.levels(master_audio.measure(path)))
    print(f"Verified {size[0]}×{size[1]} · {fps} fps · {count} frames · {count / fps:.2f}s · AAC stereo", flush=True)


def write_review_sheet(folder, frames, fps, platform):
    width, height, header = 180, 320, 22
    columns = min(4, len(frames))
    rows = (len(frames) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * width, rows * (height + header)), "#151b25")
    draw = ImageDraw.Draw(sheet)
    for index, frame in enumerate(frames):
        row, column = divmod(index, columns)
        x, y = column * width, row * (height + header)
        with Image.open(folder / f"frame_{frame:04d}.png") as still:
            sheet.paste(still.resize((width, height), Image.Resampling.LANCZOS), (x, y + header))
        draw.text((x + 6, y + 5), f"{platform} / f{frame} / {frame / fps:.2f}s", fill="#eef0f3")
    sheet.save(folder / "contact-sheet.jpg", quality=91)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story", type=Path, nargs="?", help="JSON story, or use the selected preset's starter")
    parser.add_argument("--preset", choices=PRESETS, help="Motion LAB pixel-art presets")
    parser.add_argument("--platform", choices=PLATFORMS,
                        help="overlay safe area (default: shorts for the channel preset, all elsewhere)")
    parser.add_argument("--output", type=Path, help="MP4 filename or preview path")
    parser.add_argument("--draft", action="store_true", help="720 × 1280 draft")
    preview = parser.add_mutually_exclusive_group()
    preview.add_argument("--stills", type=int, nargs="+", help="export these zero-based frames as PNGs")
    preview.add_argument("--review", action="store_true", help="export key frames and a contact sheet")
    parser.add_argument("--voice", type=Path, help="mix a recorded narration file beginning at frame zero")
    parser.add_argument("--words", type=Path, help="use supplied word timings instead of transcribing --voice")
    parser.add_argument("--whisper-model", default="tiny.en", help="cached Whisper model name or local model folder")
    parser.add_argument("--run", help="new preview folder name for a Motion Labs v3.1 story")
    parser.add_argument("--voice-assets", type=Path, help="local Kokoro assets for a Motion Labs v3.1 story")
    args = parser.parse_args()
    preset = PRESETS[args.preset] if args.preset else None
    if args.story is None and preset is None:
        parser.error("give a story JSON path or select --preset")
    story_path = args.story.resolve() if args.story else ROOT / "stories" / preset.story
    original = json.loads(story_path.read_text(encoding="utf-8-sig"))
    if original.get("schema_version") == "3.1" and original.get("channel") == "@The_Motion_Labs":
        if args.preset not in (None, "pixel") or any((args.platform, args.output, args.draft, args.stills,
                                                      args.review, args.voice, args.words)):
            parser.error("For Motion Labs v3.1 use --preset pixel, --run, --voice-assets or --whisper-model")
        command = [sys.executable, "-B", str(ROOT / "motion_labs_vnext" / "render_vnext.py"),
                   str(story_path), "--whisper-model", args.whisper_model]
        if args.run:
            command.extend(("--run", args.run))
        if args.voice_assets:
            command.extend(("--voice-assets", str(args.voice_assets)))
        raise SystemExit(subprocess.run(command).returncode)
    if args.run is not None or args.voice_assets is not None:
        parser.error("--run and --voice-assets require a Motion Labs v3.1 story")
    if preset and not preset.accepts(original):
        parser.error(f"{story_path.name} does not belong to the {args.preset} preset")
    channel = preset.channel if preset else None
    platform = args.platform or original.get("platform", "shorts" if channel else "all")
    if not isinstance(platform, str) or platform not in PLATFORMS:
        parser.error(f"platform must be one of {', '.join(PLATFORMS)}")
    try:
        validate(original)
        out = output_path(story_path, args.output, original["kind"], draft=args.draft,
                          stills=args.stills is not None or args.review)
    except ValueError as error:
        parser.error(str(error))
    fps = original["fps"]
    duration = sum(beat["seconds"] for beat in original["beats"])
    count = round(duration * fps)
    if count < 1 or abs(duration * fps - count) > 1e-5:
        parser.error("The total duration must resolve to a whole number of frames")
    if args.stills is not None and not all(0 <= i < count for i in args.stills):
        parser.error(f"--stills must be between 0 and {count - 1}")
    if args.voice and not args.voice.is_file():
        parser.error("--voice must point to an existing recording")
    if args.words and not args.words.is_file():
        parser.error("--words must point to an existing JSON transcript")
    try:
        words = []
        if args.words:
            words = read_words(args.words, fps)
        elif args.voice:
            words = transcribe(args.voice, fps, args.whisper_model)
        narration = Narration(words, fps, count)
        config = narration.apply(original)
        if config is not original:
            validate(config)
    except ValueError as error:
        parser.error(str(error))

    scene = PixelShort if config.get("treatment") == "short" else PixelScene
    pixel = scene(config, platform, channel)
    stills = review_frames(config, pixel.timeline, count, narration.cues) if args.review else args.stills
    if args.review and narration.words:
        positions = (0, len(narration.words) // 2, len(narration.words) - 1)
        stills = sorted(set(stills) | {narration.words[index].start for index in positions})
    size = (720, 1280) if args.draft else (1080, 1920)
    area = SafeArea.for_frame(SIZE, platform)

    def frame(index):
        words, active = narration.caption(index)
        image = pixel.frame(index, (words, active) if words else None)
        label = narration.label(index)
        if label:
            area.highlighted(ImageDraw.Draw(image), (area.center, round(SIZE[1] * .66)),
                             (label,), 0, round(SIZE[0] * .041), area.width)
        return image

    if stills is not None:
        out.mkdir(parents=True, exist_ok=True)
        for index in stills:
            frame(index).resize(size, Image.Resampling.NEAREST).save(out / f"frame_{index:04d}.png")
        if args.review:
            write_review_sheet(out, stills, fps, platform)
            print(out, flush=True)
        return

    out.parent.mkdir(parents=True, exist_ok=True)
    stage_parent = out.parent.parent if is_delivery_path(out) else out.parent
    with tempfile.TemporaryDirectory(prefix="video-stage-", dir=stage_parent) as name:
        work = Path(name)
        score = work / "score.wav"
        accents = [cue.frame / fps for cue in narration.cues if cue.accent]
        write_score(score, config, duration, pixel.timeline, accents)
        mix = master_audio.master(score, args.voice, work, duration)
        pending = work / "video.mp4"
        encode(pending, mix, (frame(i) for i in range(count)), SIZE, size, fps)
        verify(pending, size, fps, count)
        pending.replace(out)
        print(out, flush=True)


if __name__ == "__main__":
    main()
