"""Match the existing Motion LAB sound cues to motion, contact and camera distance."""

import json
from pathlib import Path
import sys

import numpy as np


DESTINATION = Path(__file__).resolve().parent
BASELINE = DESTINATION.with_name("audio-remaster-v1")
SHORTS = DESTINATION.parents[2] / "video_workflows" / "shorts_v2"
sys.path[:0] = [str(BASELINE), str(SHORTS)]
from render_audio_revision import EPISODES, RATE, add, finish_episode
from render_short import WORD_ALIGNED_SHORTS, read_story
from narration import Narration, Word


def tracked_texture(foley, filename, start, end, position, take_at, sec_per_unit, speed_ref, level, pan, filters):
    """Use distance to read the sound and velocity to set its level."""
    sample_length = round((end - start) * RATE)
    sample_time = start + np.arange(sample_length) / RATE
    motion_time = np.linspace(start, end, max(2, round((end - start) * 60) + 1))
    positions = np.array([position(time) for time in motion_time])
    distance = np.r_[0, np.cumsum(np.abs(np.diff(positions)))]
    source = foley.clip(filename, filters)
    source_start = round(take_at * RATE)
    source_span = round(sec_per_unit * distance[-1] * RATE)
    source_stop = min(len(source), source_start + source_span + 2)
    take = source[source_start:source_stop]
    if len(take) < 2:
        raise ValueError(f"{filename} has no usable texture at {take_at:.2f}s")
    cursor = np.interp(sample_time, motion_time, distance) * RATE * sec_per_unit
    sound = np.interp(cursor, np.arange(len(take)), take, right=0)
    speed = np.interp(sample_time, motion_time, np.gradient(distance, motion_time))
    motion_gain = np.clip(speed / speed_ref, 0, 1.25) ** .65
    fade = np.minimum(1, np.arange(sample_length) / (.021 * RATE))
    fade *= np.minimum(1, np.arange(sample_length, 0, -1) / (.054 * RATE))
    sound *= motion_gain * fade * (level / np.sqrt(np.mean(take ** 2)))
    add(foley.track, start, sound, pan)
    foley.cues.append({"sound": filename, "at": start, "length": end - start, "distance": float(distance[-1])})


def idler(foley, cues, director):
    texture = "gear-recording.mp3"
    wide = "highpass=f=105,lowpass=f=1320"
    macro = "highpass=f=170,lowpass=f=3650"
    tracked_texture(foley, texture, 0, 3.49, director.spin, .55, .0134, 115, .105, -.11, wide)
    tracked_texture(foley, texture, director.starts[1], director.starts[2] - .28,
                    director.spin, 4.32, .033, 28, .086, 0, macro)
    tracked_texture(foley, texture, director.replay, director.replay + 3.75,
                    director.spin, 7.80, .0134, 115, .114, .11, wide)

    foley.kit("whoosh-fast-soft", director.starts[1] + .345, .095)
    foley.kit("click-latch-firm", director.highlight, .215, -.10)
    foley.kit("mechanical-latch-heavy", director.seat, .424)
    foley.kit("click-latch-firm", director.first_mesh, .266, -.18)
    foley.kit("mechanical-switch-light", director.second_mesh, .286, .16)
    foley.kit("tone-step-1", director.first_mesh, .074, -.10)
    foley.kit("tone-step-3", director.second_mesh, .088, .10)
    hits = (.1491, .8019, 1.698, 2.4482, 3.1921, 4.7165)
    # Quiet teeth in the wide view and individual contacts in the cutaway.
    for index, (at, _, _, _, pan) in enumerate(cues[7:]):
        close = director.starts[1] <= at < director.starts[2]
        foley.tick(at, hits[index % len(hits)], .174 if close else .086, pan)


def pulley(foley, cues, director):
    roller = "pulley-recording.mp3"
    rope = "rope-recording.mp3"
    drum_band = "highpass=f=120,lowpass=f=1510"
    rope_band = "highpass=f=420,lowpass=f=3900"

    def two_strands(time):
        return 2 * director.lift_at(time)

    tracked_texture(foley, roller, 0, 2.56, director.lift_at, 1.51, .071, 24, .085, .07, drum_band)
    tracked_texture(foley, rope, 0, 2.56, director.lift_at, .16, .055, 24, .055, .12, rope_band)
    _, _, settle, *_ = [cue[0] for cue in cues]
    tracked_texture(foley, roller, director.starts[2] - 1.50, settle, director.lift_at,
                    3.14, .051, 40, .064, -.10, drum_band)
    tracked_texture(foley, roller, director.replay, director.lift_end, two_strands,
                    12.2, .071, 24, .106, .07, drum_band)
    tracked_texture(foley, rope, director.replay, director.lift_end, two_strands,
                    4.64, .028, 24, .09, .13, rope_band)
    foley.kit("mechanical-latch-light", .22, .188, .08)
    foley.kit("whoosh-fast-soft", director.starts[1] + .31, .082)
    foley.kit("impact-medium-firm", settle, .291, -.11)
    foley.kit("click-clip-firm", director.share, .403, -.10)
    foley.kit("mechanical-latch-light", director.replay + .075, .20, .08)
    foley.kit("tone-step-3", director.distance, .113, .09)
    foley.kit("mechanical-latch-light", director.lift_end, .24, .09)


def ratchet(foley, cues, director):
    # The drive stroke has one loaded catch. The return sounds each pawl drop.
    foley.kit("whoosh-fast-soft", director.starts[1] + .425, .093)
    tick_hits = (.8372, 1.6424, 2.4911, 3.1921, 3.9557, 4.7553, 5.5496, 6.3094)
    for index, (at, _, pitch, _, pan) in enumerate(cues):
        if pitch == 1480:
            close = 9.8 < at < 14.8
            foley.tick(at, tick_hits[index % len(tick_hits)], .416 if close else .311, pan)
        elif pitch == 850:
            foley.kit("mechanical-switch-light", at, .422)
        else:
            foley.kit("mechanical-latch-light", at, .255, -.05)
    for stroke in director.motion.strokes:
        if stroke.driving:
            tracked_texture(foley, "gear-recording.mp3", stroke.start, stroke.end,
                            lambda time, s=stroke: director.motion.pose(min(time, s.end - .00001))[1],
                            5.01, .037, 56, .037, -.04, "highpass=f=125,lowpass=f=940")


DESIGN = dict(zip(EPISODES, (idler, pulley, ratchet)))


def run(name):
    stored = json.loads((BASELINE / name / "baseline.json").read_text(encoding="utf-8"))
    story, fps = read_story(SHORTS / "stories" / f"{stored['story']}.json")
    aligned = Narration([Word(**word) for word in stored["words"]], fps, round(story["duration"] * fps))
    director = WORD_ALIGNED_SHORTS[story["id"]](story, aligned)

    def sound_pass(foley, cues):
        DESIGN[name](foley, cues, director)

    finish_episode(name, design=sound_pass, destination=DESTINATION, music_gain=.56)


if __name__ == "__main__":
    for episode in sys.argv[1:] or EPISODES:
        run(episode)
