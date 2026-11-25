"""Motion LAB pixel-art presets and review points."""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Preset:
    story: str
    kind: str
    mechanisms: tuple = ()
    channel: str | None = None

    def accepts(self, config):
        return config.get("kind") == self.kind and (not self.mechanisms or config.get("mechanism") in self.mechanisms)


PRESETS = {
    "pixel": Preset("wankel.json", "pixel", channel="The Motion LAB"),
    "rotary": Preset("wankel.json", "pixel", ("wankel", "cam")),
    "mechanical": Preset("clipper.json", "pixel", ("clipper", "oilrig", "carengine")),
}


def review_frames(config, timeline, count, spoken_cues):
    fps = config["fps"]
    frames = {0, round(.5 * fps), count - 1, *(cue.frame for cue in spoken_cues)}

    def around(frame, radius=1):
        frames.update((frame - radius, frame, frame + radius))

    def at(second):
        return math.ceil(second * fps - 1e-8)

    starts = [at(second) for second in timeline.starts]
    for index, (beat, start, end) in enumerate(zip(config["beats"], starts, [*starts[1:], count])):
        frames.update((start, (start + end) // 2, end - 1))
        if "spark_after" in beat:
            spark = at(timeline.starts[index] + beat["spark_after"])
            if start <= spark < end:
                around(spark)

    return sorted(frame for frame in frames if 0 <= frame < count)
