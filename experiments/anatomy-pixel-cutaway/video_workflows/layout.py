"""Keep on-screen text clear of platform UI at every render size."""

from functools import lru_cache
import math
import os
from pathlib import Path
from typing import NamedTuple

from PIL import ImageFont


# Top, right, bottom, left at 1080 x 1920. The default is safe for all three.
PLATFORMS = {
    "all": (210, 120, 320, 60),
    "shorts": (120, 96, 300, 60),
    "reels": (210, 84, 310, 60),
    "tiktok": (108, 120, 320, 60),
}


@lru_cache
def font(name, size):
    folder = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    return ImageFont.truetype(str(folder / name), size)


@lru_cache(maxsize=8192)
def fit_text(value, face, size, anchor, width, height):
    while True:
        typeface = font(face, size)
        a, b, c, d = typeface.getbbox(value, anchor=anchor)
        if c - a <= width and d - b <= height:
            return typeface, (a, b, c, d)
        if size == 1:
            raise ValueError(f"Text cannot fit its safe area: {value!r}")
        scale = min(width / max(1, c - a), height / max(1, d - b))
        size = max(1, min(size - 1, int(size * scale)))


class SafeArea(NamedTuple):
    left: int
    top: int
    right: int
    bottom: int

    @classmethod
    def for_frame(cls, size, platform):
        width, height = size
        top, right, bottom, left = PLATFORMS[platform]
        # Leave room for the support of the scaling filter at a safe-area edge.
        return cls(math.ceil(left * width / 1080) + 2, math.ceil(top * height / 1920) + 2,
                   width - math.ceil(right * width / 1080) - 2, height - math.ceil(bottom * height / 1920) - 2)

    @property
    def center(self):
        return (self.left + self.right) // 2

    @property
    def width(self):
        return self.right - self.left

    def text(self, draw, at, value, size, color, anchor="lt", face="segoeuib.ttf", limit=None):
        value = " ".join(str(value).split())
        if not value:
            return
        width = self.width if limit is None else min(self.width, max(1, int(limit)))
        typeface, (a, b, c, d) = fit_text(value, face, size, anchor, width, self.bottom - self.top)
        x = max(self.left - a, min(round(at[0]), self.right - c))
        y = max(self.top - b, min(round(at[1]), self.bottom - d))
        draw.text((x, y), value, font=typeface, fill=color, anchor=anchor)

    def highlighted(self, draw, at, words, active, size, width, *, align="center",
                    face="segoeuib.ttf", accent="#ffd27a"):
        value = " ".join(words)
        pad = max(2, size // 5)
        width = max(1, min(width, self.width) - 2 * pad)
        typeface, (a, b, c, d) = fit_text(value, face, size, "ls", width, self.bottom - self.top - 2 * pad)
        x, y = at
        x = round(x - (a + c) / 2) if align == "center" else round(x) - a
        x = max(self.left + pad - a, min(x, self.right - pad - c))
        y = max(self.top + pad - b, min(round(y) - b, self.bottom - pad - d))
        draw.rounded_rectangle((x + a - pad, y + b - pad, x + c + pad, y + d + pad),
                               radius=pad, fill="#111720")
        draw.text((x, y), value, font=typeface, fill="#f6f4eb", anchor="ls")
        if active >= 0:
            prefix = " ".join(words[:active]) + " " if active else ""
            draw.text((x + typeface.getlength(prefix), y), words[active], font=typeface,
                      fill=accent, anchor="ls")
