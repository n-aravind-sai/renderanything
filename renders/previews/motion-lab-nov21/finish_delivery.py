"""Create the established Motion LAB cover pair and copy approved captions."""

from pathlib import Path

from PIL import Image, ImageFilter, ImageOps


HERE = Path(__file__).resolve().parent
DEST = Path("C:/clipping/The motion lab")
CASES = (
    ("cone-rolls-uphill", 37),
    ("paper-bridge-coins", 73),
    ("fiber-bend-light", 665),
)


def save_new(path, data):
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


for slug, frame_number in CASES:
    if not (DEST / f"{slug}.mp4").is_file():
        raise FileNotFoundError(f"Verified master missing: {slug}")

    preview = HERE / slug
    frame_file = preview / f"cover-{frame_number:03d}.png"
    with Image.open(frame_file) as source:
        frame = source.convert("RGB")
    if frame.size != (1080, 1920):
        raise ValueError((slug, frame.size))

    save_new(DEST / "thumbnails" / f"{slug}_frame.png", frame_file.read_bytes())

    rear = ImageOps.fit(frame, (1280, 720), method=Image.Resampling.LANCZOS)
    rear = rear.filter(ImageFilter.GaussianBlur(34))
    front = frame.resize((405, 720), Image.Resampling.LANCZOS)
    rear.paste(front, ((1280 - 405) // 2, 0))
    wide = DEST / "thumbnails" / f"{slug}_thumb.jpg"
    if wide.exists():
        raise FileExistsError(wide)
    wide.parent.mkdir(parents=True, exist_ok=True)
    rear.save(wide, quality=92, subsampling=0)

    caption = preview / "captions.en.srt"
    save_new(DEST / "captions" / f"{slug}.srt", caption.read_bytes())
    print(f"{slug}: frame {frame_number} at {frame_number / 30:.2f}s, captions and covers ready")
