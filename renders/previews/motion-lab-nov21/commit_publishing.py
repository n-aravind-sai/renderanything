"""Append three verified masters to the existing Motion LAB publishing log."""

from pathlib import Path


here = Path(__file__).resolve().parent
delivery = Path("C:/clipping/The motion lab")
log = delivery / "YouTube Publishing.md"
slugs = ("cone-rolls-uphill", "paper-bridge-coins", "fiber-bend-light")
for slug in slugs:
    for relative in (
        f"{slug}.mp4",
        f"captions/{slug}.srt",
        f"thumbnails/{slug}_frame.png",
        f"thumbnails/{slug}_thumb.jpg",
    ):
        if not (delivery / relative).is_file():
            raise FileNotFoundError(relative)

raw = log.read_bytes()
has_bom = raw.startswith(b"\xef\xbb\xbf")
original = raw.decode("utf-8-sig")
if any(f"[{slug}.mp4]" in original for slug in slugs):
    raise ValueError("One or more entries already exist")
newline = "\r\n" if b"\r\n" in raw else "\n"
anchor = f"{newline}## Audio review"
if original.count(anchor) != 1:
    raise ValueError("Expected one Audio review section")
entries = (here / "publishing-entries.md").read_text(encoding="utf-8")
entries = entries.rstrip().replace("\n", newline)
updated = original.replace(anchor, f"{newline}{entries}{newline}{newline}## Audio review", 1)
encoded = updated.encode("utf-8-sig" if has_bom else "utf-8")
log.write_bytes(encoded)
print(f"Added {len(slugs)} publishing entries to {log}")
