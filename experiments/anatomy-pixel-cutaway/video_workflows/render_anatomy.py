"""Render the isolated electric toothbrush cutaway using Anatomy and FFmpeg."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave

import numpy as np
from PIL import Image

from layout import SafeArea
from master_audio import levels, master, measure
from narration import read_words
from render import encode, verify, write_review_sheet
from sound import RATE, add


ROOT = Path(__file__).resolve().parent.parent
ANATOMY = ROOT / "vendor/anatomy"
CACHE = ROOT / "renders/previews/pixel-cutaway/electric-toothbrush"
OUTPUT = ROOT / "renders/anatomy-gearbox"
FPS, FIRST, END = 30, 219, 390  # 7.30 to 13.00 s of the original voice take.
COUNT = END - FIRST
CAPTION_SIZES = (3, 3, 3, 2, 4)
FORMATS = {"short": ((360, 640), (1080, 1920)), "wide": ((640, 360), (1920, 1080))}


def make_page(folder, size):
    words = [(word.text, word.start - FIRST, word.end - FIRST)
             for word in read_words(CACHE / "words.json", FPS)
             if FIRST <= word.start < END]
    if " ".join(word[0] for word in words) != (
        "The gear carries an off-center pin. It slides in a slot and rocks the lever."
    ):
        raise ValueError("The cached voice window does not match the gearbox line.")
    captions = []
    first = 0
    for length in CAPTION_SIZES:
        captions.append(words[first:first + length])
        first += length
    cues = {text.strip("."): first for text, first, _ in words
            if text.strip(".") in {"gear", "pin", "slot", "lever"}}
    config = dict(width=size[0], height=size[1], fps=FPS, count=COUNT, captions=captions, cues=cues)
    html = (ROOT / "gearbox.html").read_text(encoding="utf-8")
    kit = (ANATOMY / "kit/iso-kit.mjs").read_text(encoding="utf-8").replace("</script", r"<\/script")
    html = (html.replace("__WIDTH__", str(size[0])).replace("__HEIGHT__", str(size[1]))
            .replace("__CONFIG__", json.dumps(config))
            .replace("__LICENSE__", (ANATOMY / "LICENSE").read_text(encoding="utf-8"))
            .replace("__ANATOMY__", kit)
            .replace("__SCENE__", (ROOT / "gearbox.mjs").read_text(encoding="utf-8")))
    page = folder / "gearbox.html"
    page.write_text(html, encoding="utf-8")
    return page, cues, captions


def drive(page, size, actions, temporary, *, export=True):
    script = temporary / "actions.json"
    script.write_text(json.dumps(actions), encoding="utf-8")
    result = subprocess.run(
        ["node", str(ANATOMY / "scripts/drive.mjs"), page.as_uri() + ("?export" if export else ""),
         "--width", str(size[0]), "--height", str(size[1]), "--actions", str(script)],
        capture_output=True, encoding="utf-8", errors="replace", check=False, timeout=150)
    if result.returncode or "console: clean" not in result.stdout:
        raise RuntimeError(f"Anatomy capture failed:\n{result.stderr}\n{result.stdout[-1600:]}")
    return [json.loads(line[6:]) for line in result.stdout.splitlines()
            if line.startswith("eval: ") and line != "eval: undefined"]


def capture(page, size, indices, checks, temporary, cues):
    width, height = size
    actions = [["until", "typeof window.framePng === 'function'"],
               ["eval", "window.timeline"],
               ["eval", "window.timeline.map(({frame}) => window.reviewFrame(frame))"]]
    for index in indices:
        actions.append(["frame", str(temporary / f"frame_{index:04}.png"), index])
    timeline, overlays, *_ = drive(page, size, actions, temporary)
    boxes = [box for frame in overlays for box in frame]
    if width == 360:
        safe = SafeArea.for_frame(size, "all")
        assert all(safe.left <= x - 2 and x + w + 2 <= safe.right
                   and safe.top <= y - 2 and y + h + 2 <= safe.bottom
                   for x, y, w, h in boxes), "Text crosses a platform safe zone"
    else:
        assert all(18 <= x - 2 and x + w + 2 <= 239 and y + h + 2 <= height - 18
                   for x, y, w, h in boxes), "Text crosses the landscape text lane"
    assert len(timeline) == COUNT
    assert [row["frame"] for row in timeline if row["cue"]] == [cues["pin"]]
    assert timeline[0]["rate"] == timeline[-1]["rate"] == 1
    assert timeline[cues["pin"]]["rate"] < .21
    for previous, row in zip(timeline, timeline[1:]):
        assert math.isclose(row["turns"] - previous["turns"], .8 * row["rate"] / FPS, abs_tol=1e-9)
        if row["tick"]:
            assert abs(math.dist(row["pin"], [74, 0]) - math.sqrt(64**2 - 10**2)) < 1.1
    replay = [["until", "typeof window.framePng === 'function'"]]
    if width == 360:
        companion_actions = replay + [["eval", """(() => {
          const scrub = document.querySelector("#scrub");
          scrub.value = 83;
          scrub.dispatchEvent(new Event("input"));
          const open = document.querySelector("#plate").innerHTML;
          document.querySelector("#cover").click();
          const closed = document.querySelector("#plate").innerHTML;
          document.querySelector("#play").click();
          return [scrub.value, open !== closed, document.querySelector("#play").textContent];
        })()"""], ["until", 'Number(document.querySelector("#scrub").value) > 83'],
            ["eval", 'document.querySelector("#play").click()']]
        assert drive(page, size, companion_actions, temporary, export=False)[0] == ["83", True, "Pause"]
    for index in reversed(checks):
        replay.append(["frame", str(temporary / f"repeat_{index:04}.png"), index])
    drive(page, size, replay, temporary)
    for index in checks:
        with Image.open(temporary / f"frame_{index:04}.png") as first, Image.open(temporary / f"repeat_{index:04}.png") as again:
            assert first.size == again.size == size
            assert first.tobytes() == again.tobytes(), f"Seeking changed frame {index}"
    return timeline


def soundtrack(timeline, temporary):
    samples = COUNT * RATE // FPS
    at = np.arange(samples) / RATE
    phase = np.interp(at, np.arange(COUNT) / FPS, [row["turns"] for row in timeline])
    speed = np.interp(at, np.arange(COUNT) / FPS, [row["rate"] for row in timeline])
    fade = np.minimum(1, np.minimum(at, COUNT / FPS - at) * 20)
    motor = (.074 * np.sin(math.tau * 173 * phase) + .025 * np.sin(math.tau * 323 * phase)) * fade * speed
    stereo = np.column_stack((motor, motor))
    click_time = np.arange(RATE // 26) / RATE
    rng = np.random.default_rng(26)
    strikes = []
    for row in timeline:
        if not (row["cue"] or row["tick"]):
            continue
        frame = row["frame"]
        pitch = (480 if row["cue"] else 340) + 200 * row["rate"]
        click = (np.sin(math.tau * pitch * click_time) + .32 * rng.uniform(-1, 1, len(click_time)))
        click *= np.exp(-145 * click_time) * np.minimum(1, 2500 * click_time)
        add(stereo, frame / FPS, click * (.55 if row["cue"] else .4), .04)
        strikes.append(frame)
    score = temporary / "foley.wav"
    with wave.open(str(score), "wb") as wav:
        wav.setparams((2, 2, RATE, samples, "NONE", "not compressed"))
        wav.writeframes(np.rint(np.clip(stereo, -1, 1) * 32767).astype("<i2").tobytes())
    voice = temporary / "voice-excerpt.wav"
    with wave.open(str(CACHE / "voice.wav"), "rb") as src, wave.open(str(voice), "wb") as dest:
        dest.setparams(src.getparams())
        src.setpos(FIRST * src.getframerate() // FPS)
        dest.writeframes(src.readframes(COUNT * src.getframerate() // FPS))
    return master(score, voice, temporary, COUNT / FPS, control_foley=True), strikes


def write_srt(path, captions):
    def stamp(frame):
        ms = round(frame * 1000 / FPS)
        whole, fraction = divmod(ms, 1000)
        return f"00:{whole // 60:02}:{whole % 60:02},{fraction:03}"

    lines = [f"{i}\n{stamp(page[0][1])} --> {stamp(page[-1][2])}\n" + " ".join(word[0] for word in page)
             for i, page in enumerate(captions, 1)]
    path.write_text("\n\n".join(lines) + "\n", encoding="utf-8")


def images(temporary):
    for index in range(COUNT):
        with Image.open(temporary / f"frame_{index:04}.png") as frame:
            yield frame.convert("RGB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("format", choices=FORMATS)
    parser.add_argument("--stills", action="store_true", help="check framing without encoding a video")
    args = parser.parse_args()
    native, target = FORMATS[args.format]
    folder = OUTPUT / args.format
    folder.mkdir(parents=True, exist_ok=True)
    page, cues, captions = make_page(folder, native)
    checks = (0, cues["gear"], cues["pin"], cues["slot"], cues["lever"], COUNT - 1)
    with TemporaryDirectory(dir=folder) as name:
        temporary = Path(name)
        print(f"Capturing {'review frames' if args.stills else f'{COUNT} frames'} at {native}", flush=True)
        timeline = capture(page, native, checks if args.stills else range(COUNT), checks, temporary, cues)
        for index in checks:
            (folder / f"frame_{index:04}.png").write_bytes((temporary / f"frame_{index:04}.png").read_bytes())
        if args.format == "short":
            write_review_sheet(folder, checks, FPS, "YouTube Shorts")
        if args.stills:
            return
        audio, strikes = soundtrack(timeline, temporary)
        pending = temporary / "gearbox.mp4"
        encode(pending, audio, images(temporary), native, target, FPS)
        verify(pending, target, FPS, COUNT)
        lufs, peak = levels(measure(pending))
        assert math.isfinite(lufs)
        pending.replace(folder / pending.name)
        write_srt(folder / "gearbox.srt", captions)
        results = dict(source_size=native, output_size=target, fps=FPS, frames=COUNT, duration=COUNT / FPS,
                       lufs=lufs, true_peak_dbtp=peak, aligned_words=cues, foley_frames=strikes,
                       deterministic_frames={index: sha256((folder / f"frame_{index:04}.png").read_bytes()).hexdigest()
                                             for index in checks})
        (folder / "verified.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
