"""Prepare the four verified Shorts with covers, captions, and YouTube copy."""

import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageFilter, ImageOps


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DESTINATION = ROOT / "renders" / "motion-labs-nov22"
SCORES = {
    "car-wheel-speeds": (24, 19, 19, 16, 11, "The tire scrub is immediate, and the same corner resolves two visible wheel speeds."),
    "rounded-airplane-windows": (24, 18, 19, 16, 11, "A growing crack gives the window shape a consequence, and the equal-load replay makes the difference visible."),
    "train-wheel-curve": (23, 18, 19, 17, 9, "The paired paint marks make the fixed axle easy to track while the contact radii change."),
    "elevator-overspeed": (24, 18, 19, 17, 9, "The accelerating cab sets up a clear question, and the continuous governor-to-rail chain pays it off."),
}


def media(slug, frame):
    mp4 = DESTINATION / f"{slug}.mp4"
    cover = DESTINATION / "thumbnails" / f"{slug}_frame.png"
    wide = DESTINATION / "thumbnails" / f"{slug}_thumb.jpg"
    captions = DESTINATION / "captions" / f"{slug}.srt"
    cover.parent.mkdir(parents=True, exist_ok=True)
    captions.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4), "-vf",
                    f"select=eq(n\\,{frame})", "-frames:v", "1", str(cover)], check=True)
    with Image.open(cover) as opened:
        image = opened.convert("RGB")
    assert image.size == (1080, 1920)
    rear = ImageOps.fit(image, (1280, 720), method=Image.Resampling.LANCZOS)
    rear = rear.filter(ImageFilter.GaussianBlur(34))
    rear.paste(image.resize((405, 720), Image.Resampling.LANCZOS), ((1280 - 405) // 2, 0))
    rear.save(wide, quality=93, subsampling=0)
    shutil.copyfile(HERE / slug / f"{slug}.srt", captions)


def entry(story, frame):
    slug, title, duration = story["id"], story["title"], story["duration"]
    a, b, c, d, e, rationale = SCORES[slug]
    links = " · ".join(f"[{'Trend' if i == 0 else 'Mechanism'} source {i + 1}]({url})"
                       for i, url in enumerate(story["sources"]))
    return f"""## {title}

**Final master** [{slug}.mp4]({slug}.mp4) · {duration:.2f} seconds · Cover frame **00:{frame / 30:05.2f}** · [English captions](captions/{slug}.srt) · [Portrait thumbnail](thumbnails/{slug}_frame.png) · [Wide thumbnail](thumbnails/{slug}_thumb.jpg)

**YouTube title**

{title}

**Description**

```text
{story['description']}

{story['hashtags']}
```

**Editorial virality score {a + b + c + d + e}/100** · Hook {a} · Escalation {b} · Payoff {c} · Freshness {d} · Evidence {e}. {rationale}

**Concept fit {story['concept_fit']}** Blueprint score **{sum(story['scores']):.2f}/10**. {story['trend']}

**Research** {links}

**Sound credits** Original RenderAnything synthesized score and Foley. Kokoro narration (am_michael and bm_daniel).
"""


def main():
    cover_frames = json.loads((HERE / "cover-frames.json").read_text(encoding="utf-8"))
    entries = []
    for slug, frame in cover_frames.items():
        story = json.loads((HERE / slug / "timing.json").read_text(encoding="utf-8"))
        media(slug, frame)
        entries.append(entry(story, frame))
        print(f"Prepared {slug}, cover {frame / 30:.2f}s")
    (DESTINATION / "YouTube Publishing.md").write_text("# The Motion Labs · November 22 batch\n\n" +
                                                       "\n".join(entries), encoding="utf-8")


if __name__ == "__main__":
    main()
