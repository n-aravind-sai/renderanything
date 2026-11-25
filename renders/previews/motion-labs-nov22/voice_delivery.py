"""Prepare and replace this batch's masters after narration and timing revision."""

from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil

import prepare_delivery as delivery


HERE = Path(__file__).resolve().parent
OLD = delivery.DESTINATION
REVISED = OLD.with_name(OLD.name + "-voice")
WORK = HERE.with_name(HERE.name + "-voice")
CHANNEL = Path("C:/clipping/The motion lab")


def read_timing(root, slug):
    return json.loads((root / slug / "timing.json").read_text(encoding="utf-8"))


def build():
    covers = json.loads((HERE / "cover-frames.json").read_text(encoding="utf-8"))
    delivery.HERE = WORK
    delivery.DESTINATION = REVISED
    output = []
    for slug, cover in covers.items():
        original = read_timing(HERE, slug)
        revised = read_timing(WORK, slug)
        left = [b["frame"] for b in original["beats"]] + [original["count"]]
        right = [b["frame"] for b in revised["beats"]] + [revised["count"]]
        index = next(i for i in range(len(left) - 1) if left[i] <= cover < left[i + 1])
        progress = (cover - left[index]) / (left[index + 1] - left[index] - 1)
        frame = right[index] + round(progress * (right[index + 1] - right[index] - 1))
        delivery.media(slug, frame)
        output.append(delivery.entry(revised, frame).replace("am_michael and bm_daniel", "af_heart"))
        print(f"Prepared {slug} voice revision, {revised['duration']:.2f}s, frame {frame}")
    (REVISED / "YouTube Publishing.md").write_text("# The Motion Labs · November 22 batch\n\n" + "\n".join(output), encoding="utf-8")


def publish():
    covers = json.loads((HERE / "cover-frames.json").read_text(encoding="utf-8"))
    log = CHANNEL / "YouTube Publishing.md"
    raw = log.read_bytes()
    original = raw.decode("utf-8-sig")
    newline = "\r\n" if b"\r\n" in raw else "\n"
    new_log = (REVISED / log.name).read_text(encoding="utf-8").replace("\n", newline)
    old_log = (OLD / log.name).read_text(encoding="utf-8").replace("\n", newline)
    marker = f"{newline}## "
    for line in new_log.split(marker)[1:]:
        heading = line.split(newline, 1)[0]
        target = next(section for section in old_log.split(marker)[1:] if section.split(newline, 1)[0] == heading)
        old_section = marker + target.rstrip()
        if original.count(old_section) != 1:
            raise ValueError(f"Publishing entry changed externally: {heading}")
        original = original.replace(old_section, marker + line.rstrip(), 1)

    entries = []
    for slug in covers:
        entries.extend((Path(f"{slug}.mp4"), Path("captions") / f"{slug}.srt",
                        Path("thumbnails") / f"{slug}_frame.png", Path("thumbnails") / f"{slug}_thumb.jpg"))
    for path in entries:
        if not (REVISED / path).is_file():
            raise FileNotFoundError(REVISED / path)
        old_digest = sha256((OLD / path).read_bytes()).digest()
        if sha256((CHANNEL / path).read_bytes()).digest() != old_digest:
            raise ValueError(f"Refusing to replace a locally edited file: {path}")

    (WORK / "previous-publishing.md").write_bytes(raw)
    for path in entries:
        final = CHANNEL / path
        pending = final.with_name(final.name + ".voice.tmp")
        shutil.copyfile(REVISED / path, pending)
        os.replace(pending, final)
    pending = log.with_name(log.name + ".voice.tmp")
    pending.write_bytes(original.encode("utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"))
    os.replace(pending, log)
    print("Replaced the four masters, refreshed captions and covers, and updated publishing entries.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("build", "publish"))
    if parser.parse_args().stage == "build":
        build()
    else:
        publish()
