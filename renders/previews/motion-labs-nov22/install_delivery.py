"""Copy finished Shorts into the channel folder and append their upload notes."""

import os
from pathlib import Path
import shutil


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / "renders" / "motion-labs-nov22"
DESTINATION = Path("C:/clipping/The motion lab")
SLUGS = ("car-wheel-speeds", "rounded-airplane-windows", "train-wheel-curve", "elevator-overspeed")


def install():
    log = DESTINATION / "YouTube Publishing.md"
    before = log.read_bytes()
    newline = b"\r\n" if b"\r\n" in before else b"\n"
    bundle = (SOURCE / "YouTube Publishing.md").read_text(encoding="utf-8")
    _, separator, entry_body = bundle.partition("\n\n")
    if not separator:
        raise ValueError("Publishing bundle has no entries")
    addition = entry_body.strip().encode("utf-8")
    entries = []

    for slug in SLUGS:
        if f"[{slug}.mp4]".encode() in before:
            raise FileExistsError(f"Publishing entry already exists for {slug}")
        entries.extend((Path(f"{slug}.mp4"), Path("captions") / f"{slug}.srt",
                        Path("thumbnails") / f"{slug}_frame.png",
                        Path("thumbnails") / f"{slug}_thumb.jpg"))

    for path in entries:
        if not (SOURCE / path).is_file():
            raise FileNotFoundError(SOURCE / path)
        if (DESTINATION / path).exists():
            raise FileExistsError(DESTINATION / path)

    for path in entries:
        with (SOURCE / path).open("rb") as source, (DESTINATION / path).open("xb") as output:
            shutil.copyfileobj(source, output)

    stage = log.with_name("YouTube Publishing.nov22.tmp")
    with stage.open("xb") as output:
        output.write(before.rstrip(b"\r\n") + newline * 2 + addition.replace(b"\n", newline) + newline)
    os.replace(stage, log)
    print(f"Delivered {len(SLUGS)} Shorts, {len(entries)} media files, and publishing notes.")


if __name__ == "__main__":
    install()
