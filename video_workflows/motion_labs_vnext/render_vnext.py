"""Render a Motion Labs v3.1 story into an isolated, verified preview folder."""

import argparse
import json
import math
from pathlib import Path
import re
import sys
import tempfile

# Import shared render and sound utilities without writing into the existing workflow.
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.extend([str(HERE.parent), str(HERE.parent / "shorts_v2")])

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from audio_vnext import VOICE_RATE, align, check_silence, make_take, mix
from canvas_characters import capture_characters
from layout_constants import FPS, LAYOUTS, WATERMARK
from picture_vnext import CAPTION_COLORS, SCENES, Picture, visual_beats
from render import encode, verify
from render_blueprint import trim_audio
from short_audio import MUSIC, SFX_ROOT, default_voice_assets, write_wav
from transitions import FRAMES

PREVIEWS = HERE.parents[1] / "renders" / "previews" / "motion-labs-vnext"
MODES = {
    "6_beat_genius_wrapper": (6, 50, 62),
    "fast_direct_cutaway": (4, 28, 40),
}
MINOR_WORDS = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "of",
               "on", "or", "the", "to", "with"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, low, high):
    return type(value) in (int, float) and low <= value <= high


def title_case(title):
    words = re.findall(r"[^\W_]+(?:[’'][^\W_]+)*", title)
    return bool(words) and all(word[0].isupper() or word[0].isdigit()
                               or (0 < index < len(words) - 1 and word in MINOR_WORDS)
                               for index, word in enumerate(words))


def read_story(path):
    story = json.loads(path.read_text(encoding="utf-8-sig"))
    require(story["schema_version"] == "3.1" and story["channel"] == "@The_Motion_Labs"
            and story["watermark"] == WATERMARK and story["fps"] == FPS,
            "Use Motion Labs schema 3.1 with the exact watermark and 30 fps")
    require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", story["id"]), "Use a lowercase hyphenated story ID")
    require(title_case(story["title"]), "Use Title Case for the episode title")
    require(story["format"] in LAYOUTS, "Use short_9x16 or long_16x9")
    require(story["mechanism"] in SCENES, f"No local scene adapter for {story['mechanism']}")
    require(story["music"] in MUSIC, "Choose an existing soundtrack preset")
    ui = story["ui_rules"]
    require(ui["header_text"].strip() and number(ui.get("header_max_sec", 3), .1, 3)
            and ui.get("caption_style", "1_to_2_words_bold") == "1_to_2_words_bold",
            "Use an opening title of at most three seconds and one- or two-word captions")
    audio = story["audio"]
    require(audio.get("whisper_align") is True, "Whisper alignment is required")
    if "narration_target_sec" in audio:
        require(number(audio["narration_target_sec"], 1, 7200), "Invalid fitted narration duration")
    if "max_phrase_pause_sec" in audio:
        require(number(audio["max_phrase_pause_sec"], .24, .5), "Invalid phrase pause limit")
    if "approved_shorter_cut" in story:
        require(type(story["approved_shorter_cut"]) is bool, "Approved shorter cut must be true or false")
    if story.get('voice_first'):
        require(hasattr(SCENES[story['mechanism']], 'plan_picture_timing'), 'This scene needs a voice-first cue plan')
    for key, default, low, high in (("speed", 1.12, .8, 1.35), ("trim_silence_db", -45, -60, -30),
                                    ("tail_pad_sec", .06, 0, .12), ("vo_target_db", -4, -24, 0),
                                    ("bgm_db", -26, -60, 0), ("sfx_db", -12, -60, 0)):
        require(number(audio.get(key, default), low, high), f"Invalid audio.{key}")
    bridge = story["trend_bridge"]
    scores = bridge["scores"]
    require(len(scores) == 4 and all(number(score, 0, 2.5) for score in scores)
            and sum(scores) >= 7 and math.isclose(sum(scores), bridge["rubric_score"]),
            "Record four concept scores (0–2.5 each) totaling at least 7/10")
    require(all(isinstance(bridge[key], str) and bridge[key].strip()
                for key in ("source_trend", "bridge_mode", "evergreen_longform_bucket")),
            "Record the trend evidence, bridge mode and evergreen long-form bucket")
    beats = story["beats"]
    require(beats and len({beat["id"] for beat in beats}) == len(beats), "Use unique beat IDs")
    cast = story.get("cast", {})
    require(isinstance(cast, dict) and all(re.fullmatch(r"[a-z]+", name) and isinstance(voice, str) and voice.strip()
                                           for name, voice in cast.items()), "Cast entries need a name and Kokoro voice")
    for beat in beats:
        if "dialogue" in beat:
            dialogue = beat["dialogue"]
            require(isinstance(dialogue, list) and dialogue and all(
                isinstance(line, dict) and line.get("speaker") in (*cast, "narrator")
                and isinstance(line.get("text"), str) and line["text"].strip() for line in dialogue
            ), f"Invalid dialogue in {beat['id']}")
            beat["narration"] = " ".join(line["text"] for line in dialogue)
    if story["format"] == "short_9x16":
        mode = story["story_arc"]
        require(mode in MODES and len(beats) == MODES[mode][0], "Use six beats for Mode A or four for Mode B")
        loop = story["loop_check"]
        require(loop["opening_clause"].strip() and beats[0]["narration"].startswith(loop["opening_clause"])
                and loop["final_clause"].strip() and beats[-1]["narration"].endswith(loop["final_clause"]),
                "The written loop clauses must match the start and end of narration")
    else:
        require(story["story_arc"] == "long_form", "Use the long_form story arc for 16:9")
    for index, beat in enumerate(beats):
        name = beat["id"]
        require(beat["narration"].strip() and beat["scene"] in SCENES[story["mechanism"]].SCENES
                and number(beat["min_visual_sec"], 0, 180), f"{name} needs narration, a valid scene and minimum duration")
        transition = beat.get("transition_in", "none")
        require(transition in FRAMES and (index or transition != "split_wipe_5f"), f"Invalid transition in {name}")
        delay = beat.get("transition_delay_sec", 0)
        require(number(delay, 0, 5) and (not delay or transition == "xray_scan_06s"),
                f"Invalid X-ray lead-in in {name}")
        require(number(beat.get("pad_after_sec", .08), 0, .50), f"Invalid voice pad in {name}")
        require(number(beat.get("punch_in", 1), 1, 1.2), f"Invalid camera punch-in in {name}")
        require(beat.get("speed_override") is None or number(beat["speed_override"], .8, 1.35),
                f"Invalid voice speed override in {name}")
        require(set(beat.get("caption_accents", {}).values()) <= CAPTION_COLORS.keys(), f"Invalid caption accent in {name}")
        for event in beat.get("sfx_events", []):
            kit = (SFX_ROOT / event["kit"]).resolve()
            require(kit.is_relative_to(SFX_ROOT.resolve()) and kit.suffix == ".wav" and kit.is_file(),
                    f"Unknown SFX Kit file in {name}: {event['kit']}")
            require(number(event["progress"], 0, 1) and number(event.get("gain", 1), 0, 2)
                    and number(event.get("pan", 0), -1, 1), f"Invalid SFX timing or level in {name}")
    require(any(beat.get("transition_in") == "xray_scan_06s" for beat in beats), "Include an X-ray reveal")
    return story


def picks(story):
    end = story["count"] - 1
    pins = {0, 15, 95, end}
    for beat in visual_beats(story):
        start, stop = beat["frame"], beat["stop"]
        pins.add((start + stop - 1) // 2)
        pins.update((turn["frame"] + turn["stop"]) // 2 for turn in beat.get("turns", ()))
        pins.update(event["frame"] for event in beat["sfx_events"])
        length = FRAMES[beat.get("transition_in", "none")]
        if length:
            scan = start + round(beat.get("transition_delay_sec", 0) * FPS)
            pins.update((scan, scan + length // 2, scan + length - 1))
    return sorted(frame for frame in pins if frame <= end)


def check_picture(picture):
    story = picture.story
    left, top, right, bottom = picture.layout.stage
    background = Image.new("RGB", picture.layout.size, picture.matte)
    before, after = background.copy(), background.copy()
    picture.title(ImageDraw.Draw(before), 0)
    picture.title(ImageDraw.Draw(after), round(story["ui_rules"].get("header_max_sec", 3) * FPS))
    require(ImageChops.difference(before, background).getbbox() and not ImageChops.difference(after, background).getbbox(),
            "The rendered opening title must clear by three seconds")

    stage_box = (left + 1, top + 1, right - 1, bottom - 1)
    step = FPS // 5
    previous, last_change, longest_hold = None, 0, 0
    for index in sorted({story["count"] - 1, *range(0, story["count"], step)}):
        sample = picture.frame(index, overlays=False).crop(stage_box).tobytes()
        if sample != previous:
            longest_hold = max(longest_hold, index - last_change)
            previous, last_change = sample, index
    longest_hold = max(longest_hold, story["count"] - 1 - last_change)
    require(longest_hold <= 2 * FPS, f"Stage is static for approximately {longest_hold / FPS:.1f}s")

    seam = None
    if story["format"] == "short_9x16":
        first = np.asarray(picture.frame(0, overlays=False).crop(stage_box))
        last = np.asarray(picture.frame(story["count"] - 1, overlays=False).crop(stage_box))
        seam = round(float(np.any(first != last, axis=-1).mean()) * 100, 2)
    return round(longest_hold / FPS, 2), seam


def review_sheet(picture, frames, path):
    width, height = tuple(dimension // 2 for dimension in picture.layout.size)
    columns, margin = 4, 22
    rows = (len(frames) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * width, rows * (height + margin)), "#152234")
    draw = ImageDraw.Draw(sheet)
    for number, frame in enumerate(frames, 1):
        row, column = divmod(number - 1, columns)
        x, y = column * width, row * (height + margin)
        draw.text((x + 5, y + 4), f"{number:02d}   f{frame:04d}   {frame / FPS:.2f}s", fill="white")
        sheet.paste(picture.frame(frame).resize((width, height), Image.Resampling.NEAREST), (x, y + margin))
    sheet.save(path, quality=94)


def render_preview(story, work, assets, model, *, locked_take=None):
    if locked_take is None:
        locked_take = record_take(story, assets)
    locked, signal = locked_take
    finish_preview(story, work, model, locked, signal)


def record_take(story, assets):
    from kokoro_onnx import Kokoro
    from onnxruntime import InferenceSession, SessionOptions

    options = SessionOptions()
    options.intra_op_num_threads = 4
    session = InferenceSession(str(assets / "kokoro-v1.0.int8.onnx"), options, providers=["CPUExecutionProvider"])
    engine = Kokoro.from_session(session, str(assets / "voices-v1.0.bin"))
    return make_take(story, engine)


def finish_preview(story, work, model, locked, signal):
    print(f"Voice locked at {locked['duration']:.2f}s", flush=True)
    tail = check_silence(locked, signal)
    if story["format"] == "short_9x16":
        _, low, high = MODES[story["story_arc"]]
        require(locked['duration'] <= high and (locked['duration'] >= low or story.get('approved_shorter_cut')),
                f"Voice locked at {locked['duration']:.2f}s. Confirm the runtime for the selected format.")
    write_wav(work / "voice.wav", signal, VOICE_RATE)
    captions, edits = align(locked, work, model)
    scene = SCENES[story['mechanism']]
    if story.get('voice_first'):
        locked = scene.plan_picture_timing(locked, captions.words)
    for beat in visual_beats(locked):
        transition_frames = FRAMES[beat.get("transition_in", "none")]
        delay = round(beat.get("transition_delay_sec", 0) * FPS)
        require(beat["stop"] - beat["frame"] >= transition_frames + delay,
                f"Transition is longer than beat {beat['id']}")
    (work / "timing.json").write_text(json.dumps(locked, indent=2), encoding="utf-8")
    require(captions.pages and all(1 <= len(page) <= 2 for page in captions.pages), "Invalid caption page length")
    if hasattr(scene, "character_poses"):
        print("Drawing Canvas 2D character frames", flush=True)
    characters = capture_characters(locked)
    picture = Picture(locked, captions, characters)
    static, seam = check_picture(picture)
    frames = picks(locked)
    review_sheet(picture, frames, work / "contact-sheet.jpg")
    with tempfile.TemporaryDirectory(prefix="mix-", dir=work) as scratch_dir:
        scratch = Path(scratch_dir)
        # The mix reads the verified narration, leaving transient stems in scratch.
        exact_audio = scratch / "delivery.m4a"
        trim_audio(mix(locked, scratch, work / "voice.wav"), exact_audio, locked["duration"])
        output = work / "preview.mp4"
        scale = 3 if characters else 1
        source_size = tuple(dimension * scale for dimension in picture.layout.size)
        encode(output, exact_audio, (picture.frame(i, scale=scale) for i in range(picture.count)),
               source_size, picture.layout.output_size, FPS)
        verify(output, picture.layout.output_size, FPS, picture.count)
    report = {"format": story["format"], "duration_sec": locked["duration"], "fps": FPS, "frames": picture.count,
              "output_size": picture.layout.output_size, "tail_silence_sec": tail, "longest_stage_hold_sec": static,
              "whisper_word_count": len(captions.words), "whisper_edit_groups": edits,
              "header_clears_sec": round(story["ui_rules"].get("header_max_sec", 3) * FPS) / FPS,
              "seam_changed_stage_pixels_pct": seam, "max_caption_words": max(map(len, captions.pages)),
              "concept_score": story["trend_bridge"]["rubric_score"], "review_frames": frames,
              "canvas_character_frames": len(characters), "decode": "pass"}
    report["max_scene_narration_gap_sec"] = round(max(
        ((beat["stop"] - beat["voice_end"]) / FPS for beat in locked["beats"][:-1]), default=0), 3)
    (work / "qa.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story", type=Path)
    parser.add_argument("--run", help="A new folder name under renders/previews/motion-labs-vnext")
    parser.add_argument("--voice-assets", type=Path, default=default_voice_assets())
    parser.add_argument("--whisper-model", default="tiny.en", help="Cached model name or local model folder")
    args = parser.parse_args()
    try:
        story = read_story(args.story)
        name = args.run or f"{story['id']}-{story['format'].replace('_', '-')}"
        require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name), "Use a lowercase hyphenated run ID")
        root = PREVIEWS.resolve()
        require(root == PREVIEWS, "The vNext preview directory must be local to this workspace")
        target = root / name
        require(not target.exists(), f"{target} already exists. Use --run with a new ID.")
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".working-", dir=root) as directory:
            work = Path(directory)
            render_preview(story, work, args.voice_assets, args.whisper_model)
            # Directory rename publishes the complete set of preview files together.
            work.rename(target)
        print(target / "preview.mp4", flush=True)
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.exit(1, f"vNext: {error}\n")


if __name__ == "__main__":
    main()
