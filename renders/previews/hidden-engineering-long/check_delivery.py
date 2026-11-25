"""Review sampled frames and verify the published files for the landscape master."""

import json
from pathlib import Path
import math
import re
import subprocess

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
DEST = Path("C:/clipping/The motion lab")
SLUG = "4-hidden-engineering-tricks"
MASTER = DEST / f"{SLUG}.mp4"


def review():
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-of", "json", "-show_chapters",
                                              "-show_streams", str(MASTER)], text=True))
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert (video["width"], video["height"], video["avg_frame_rate"]) == (1920, 1080, "30/1")
    length = float(video["duration"])
    assert 360 <= length <= 420
    times = []
    updated_chapters = {}
    assert len(info["chapters"]) == 6
    for chapter in info["chapters"]:
        start, end = float(chapter["start_time"]), float(chapter["end_time"])
        times.extend((start + .6, start + .58 * (end - start)))
        minutes, seconds = divmod(math.floor(start + .5), 60)
        updated_chapters[chapter["tags"]["title"]] = f"{minutes}:{seconds:02d}"
        print(f"{start:.2f} {chapter['tags']['title']}")

    cover = DEST / "thumbnails" / f"{SLUG}_thumb.jpg"
    with Image.open(cover) as image:
        assert image.size == (1280, 720)
    captions = (DEST / "captions" / f"{SLUG}.srt").read_text(encoding="utf-8")
    timestamp = r"(\d\d):(\d\d):(\d\d),(\d\d\d)"
    stamps = [int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
              for h, m, s, ms in re.findall(timestamp, captions)]
    assert 0 <= min(stamps) < max(stamps) <= length
    assert all(start < end for start, end in zip(stamps[::2], stamps[1::2]))
    sheet = Image.new("RGB", (960, 4 * 198), "#101827")
    ink = ImageDraw.Draw(sheet)
    for i, t in enumerate(times):
        frame = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(MASTER),
                                         "-frames:v", "1", "-vf", "scale=320:180", "-pix_fmt", "rgb24",
                                         "-f", "rawvideo", "-"])
        x, y = i % 3 * 320, i // 3 * 198
        ink.text((x + 6, y + 2), f"{t:.2f}s", fill="white")
        sheet.paste(Image.frombytes("RGB", (320, 180), frame), (x, y + 18))
    sheet.save(HERE / "final-review.jpg", quality=93)
    notes = DEST / f"{SLUG}-publishing.md"
    original = notes.read_text(encoding="utf-8")
    updated = original
    for title, stamp in updated_chapters.items():
        updated, count = re.subn(rf"(?m)^\d+:\d{{2}} {re.escape(title)}$", f"{stamp} {title}", updated)
        assert count == 1
    if updated != original:
        notes.write_text(updated, encoding="utf-8")
    print(f"{length:.2f}s master, {len(stamps) // 2} captions, 6 chapter markers, thumbnail verified.")


def update_log():
    import os

    notes = (DEST / f"{SLUG}-publishing.md").read_text(encoding="utf-8")
    log = DEST / "YouTube Publishing.md"
    raw = log.read_bytes()
    newline = "\r\n" if b"\r\n" in raw else "\n"
    if f"]({SLUG}.mp4)".encode() not in raw:
        entry = "#" + notes.rstrip()
        addition = ("\n\n" + entry + "\n").replace("\n", newline).encode("utf-8")
        pending = log.with_name("YouTube Publishing.long.tmp")
        with pending.open("xb") as output:
            output.write(raw.rstrip(b"\r\n") + addition)
        os.replace(pending, log)
    assert log.read_bytes().count(f"]({SLUG}.mp4)".encode()) == 1


if __name__ == "__main__":
    review()
    update_log()
