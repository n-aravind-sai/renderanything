"""Remix the four delivered Shorts without re-encoding their picture."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCES = HERE.with_name(HERE.name + "-voice")
ORIGINAL = ROOT / "renders" / "motion-labs-nov22-voice"
STAGE = HERE.with_name(HERE.name + "-foley")
CHANNEL = Path("C:/clipping/The motion lab")
SLUGS = tuple(json.loads((HERE / "cover-frames.json").read_text()))
sys.path.insert(0, str(ROOT / "video_workflows" / "shorts_v2"))

from render_blueprint import FPS, blueprint_mix, director_for, trim_audio, verify


def picture_hash(path):
    return subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0",
                                    "-c:v", "copy", "-f", "streamhash", "-"])


def digest(path):
    return sha256(path.read_bytes()).digest()


def build(slug):
    STAGE.mkdir(exist_ok=True)
    work = SOURCES / slug
    story = json.loads((work / "timing.json").read_text(encoding="utf-8"))
    director = director_for(story, work, "a")
    voice = work / "voice.wav"
    dry_hash = digest(voice)
    source = ORIGINAL / f"{slug}.mp4"
    with tempfile.TemporaryDirectory(dir=STAGE) as path:
        scratch = Path(path)
        mix = blueprint_mix(story, list(director.cues()), voice, scratch)
        audio = scratch / "exact.m4a"
        trim_audio(mix, audio, story["count"] / FPS)
        pending = scratch / "remix.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-i", str(audio),
                        "-map", "0:v:0", "-map", "1:a:0", "-c", "copy", "-movflags", "+faststart",
                        str(pending)], check=True)
        verify(pending, (1080, 1920), FPS, story["count"])
        assert dry_hash == digest(voice) and picture_hash(pending) == picture_hash(source)
        pending.replace(STAGE / source.name)
    print(slug, "identical voice take and encoded picture", flush=True)


def deliver():
    log = CHANNEL / "YouTube Publishing.md"
    old = b"Original RenderAnything synthesized score and Foley. Kokoro narration (af_heart)."
    new = (b"Original RenderAnything synthesized score and Foley, with recorded accents from "
           b"[SFX Kit by Wyzowl (CC0)](https://github.com/wyzowl/sfx-kit). Kokoro narration (af_heart).")
    raw = log.read_bytes()
    if raw.count(old) != len(SLUGS):
        raise ValueError("Expected the original sound credit on each of the four Shorts")
    for slug in SLUGS:
        name = f"{slug}.mp4"
        if digest(CHANNEL / name) != digest(ORIGINAL / name):
            raise ValueError(f"The delivered file changed since the narration revision: {name}")
        assert picture_hash(STAGE / name) == picture_hash(CHANNEL / name)
    for slug in SLUGS:
        name = f"{slug}.mp4"
        pending = CHANNEL / f"{slug}.foley.tmp"
        pending.write_bytes((STAGE / name).read_bytes())
        os.replace(pending, CHANNEL / name)
        assert digest(CHANNEL / name) == digest(STAGE / name)
    pending = log.with_suffix(".foley.tmp")
    pending.write_bytes(raw.replace(old, new))
    os.replace(pending, log)
    assert log.read_bytes().count(new) == len(SLUGS)
    print("Updated four audio tracks and their sound credits.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("build", "deliver"))
    parser.add_argument("--episode", choices=SLUGS)
    args = parser.parse_args()
    if args.stage == "build":
        for chosen in (args.episode,) if args.episode else SLUGS:
            build(chosen)
    else:
        deliver()
