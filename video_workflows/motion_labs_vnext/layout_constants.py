"""Native layouts and semantic accents for Motion Labs vNext."""

from typing import NamedTuple

FPS = 30
CANVAS_SCALE = 5
WATERMARK = "THE MOTION LABS"
PALETTE = {
    "hardware": "#94A3B8",
    "outline": "#F8FAFC",
    "motion": "#38BDF8",
    "danger": "#EF4444",
    "solved": "#10B981",
    "accent": "#F59E0B",
}


class Layout(NamedTuple):
    size: tuple[int, int]
    stage: tuple[int, int, int, int]
    watermark: tuple[int, int]
    header: tuple[int, int]
    caption: tuple[int, int]
    caption_width: int
    telemetry: tuple[int, int, int, int] | None = None

    @property
    def stage_size(self):
        left, top, right, bottom = self.stage
        return right - left, bottom - top

    @property
    def output_size(self):
        return tuple(dimension * 3 for dimension in self.size)


LAYOUTS = {
    "short_9x16": Layout((360, 640), (0, 0, 360, 640), (174, 48), (174, 65), (174, 508), 276),
    "long_16x9": Layout((640, 360), (20, 60, 440, 336), (20, 14), (20, 34), (538, 270), 164,
                        (456, 60, 620, 336)),
}
