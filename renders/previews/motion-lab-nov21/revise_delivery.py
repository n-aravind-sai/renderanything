"""Refresh cover files and upload copy after the two picture corrections."""

import os
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps


here = Path(__file__).resolve().parent
delivery = Path("C:/clipping/The motion lab")
cases = (
    ("cone-rolls-uphill", 96, "revised-cover-096.png"),
    ("fiber-bend-light", 665, "revised-cover-665.png"),
)
for slug, frame_number, filename in cases:
    episode = here / slug
    if not (episode / "previous-master.mp4").is_file():
        raise FileNotFoundError(f"Previous master not backed up: {slug}")
    if not (episode / "previous-cover-frame.png").is_file():
        raise FileNotFoundError(f"Previous cover not backed up: {slug}")
    source = episode / filename
    with Image.open(source) as image:
        frame = image.convert("RGB")
    if frame.size != (1080, 1920):
        raise ValueError((slug, frame.size))

    portrait = delivery / "thumbnails" / f"{slug}_frame.png"
    pending = portrait.with_suffix(".png.revision.tmp")
    pending.write_bytes(source.read_bytes())
    os.replace(pending, portrait)

    rear = ImageOps.fit(frame, (1280, 720), method=Image.Resampling.LANCZOS)
    rear = rear.filter(ImageFilter.GaussianBlur(34))
    front = frame.resize((405, 720), Image.Resampling.LANCZOS)
    rear.paste(front, ((1280 - 405) // 2, 0))
    wide = delivery / "thumbnails" / f"{slug}_thumb.jpg"
    pending = wide.with_suffix(".jpg.revision.tmp")
    rear.save(pending, format="JPEG", quality=92, subsampling=0)
    os.replace(pending, wide)
    print(f"Updated {slug} cover at frame {frame_number}")

log = delivery / "YouTube Publishing.md"
raw = log.read_bytes()
replacements = (
    ("[cone-rolls-uphill.mp4](cone-rolls-uphill.mp4) · 25.50 seconds · Cover frame **00:01.23**",
     "[cone-rolls-uphill.mp4](cone-rolls-uphill.mp4) · 25.50 seconds · Cover frame **00:03.20**"),
    ("A double cone appears to climb widening rails. Watch its amber center as the rails rise, then switch to parallel rails at the same incline and release it again. Which way will it roll?",
     "From the side, watch a double cone roll toward the high end of widening rails while its amber center drops. Then keep the incline, set the rails parallel, and release the same cone again. Which way will it roll?"),
    ("Keep the light source on and tighten one optical fiber. Watch its output tip dim, see a representative light path escape at the bend, then reopen the bend and watch the same tip brighten.",
     "Keep the source on while one optical fiber bends and its output tip dims. Zoom into that same bend to see a representative light path escape, then pull back and reopen it. Watch the same tip brighten."),
)
for old, new in replacements:
    old_bytes, new_bytes = old.encode("utf-8"), new.encode("utf-8")
    if raw.count(old_bytes) != 1:
        raise ValueError(f"Expected one matching publishing sentence: {old[:32]}")
    raw = raw.replace(old_bytes, new_bytes, 1)
pending = log.with_suffix(".md.revision.tmp")
pending.write_bytes(raw)
os.replace(pending, log)
print(f"Updated {log}")
