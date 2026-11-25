"""Make phone-size numbered sheets from the actual revised draft exports."""

from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


here = Path(__file__).resolve().parent
out = here / "revisions-numbered"
out.mkdir(exist_ok=True)
cases = {
    "a": ("cone-rolls-uphill", (0, 15, 39, 96, 132, 165, 237, 728)),
    "b": ("fiber-bend-light", (158, 239, 240, 246, 264, 307, 311, 360, 390, 399, 435, 504)),
}
for letter, (slug, indices) in cases.items():
    temporary = out / letter
    temporary.mkdir(exist_ok=True)
    selection = "+".join(f"eq(n\\,{number})" for number in indices)
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i",
         str(here / slug / "revision-full-draft.mp4"), "-vf", f"select={selection}",
         "-fps_mode", "vfr", str(temporary / "%03d.png")],
        check=True,
    )
    images = sorted(temporary.glob("*.png"))
    if len(images) != len(indices):
        raise RuntimeError((slug, len(images), len(indices)))
    columns = 4
    w, h, band = 180, 320, 24
    rows = (len(images) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * w, rows * (h + band)), "#0a1521")
    ink = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("consolab.ttf", 16)
    for i, path in enumerate(images):
        x, y = (i % columns) * w, (i // columns) * (h + band)
        ink.text((x + 5, y + 3), f"{i + 1:02d}", fill="white", font=font)
        with Image.open(path) as frame:
            small = frame.convert("RGB").resize((w, h), Image.Resampling.NEAREST)
        sheet.paste(small, (x, y + band))
    sheet.save(out / f"{letter}.jpg", quality=90)
    print(out / f"{letter}.jpg")
