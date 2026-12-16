"""Record, align, and mix the approved Pantograph ADD Short narration."""

import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(Path(__file__).resolve().parent),
    str(ROOT / "video_workflows"),
    str(ROOT / "video_workflows" / "shorts_v2"),
    str(ROOT / "video_workflows" / "motion_labs_vnext"),
]

from canadair_voice import FPS, InferenceSession, Kokoro, SessionOptions, align, make_take, write_wav
from audio_vnext import VOICE_RATE
from blueprint_audio import srt_time
from channel_audio import RATE, build_mix, levels, measure

SLUG = "why-this-trains-roof-arm-drops-before-anything-hits-it"
TITLE = "Why This Train's Roof Arm Drops Before Anything Hits It"
WORK = ROOT / "renders" / "previews" / "motion-lab-pantograph-add"
VOICE_ID = "am_michael"
VOICE_SPEED = 0.90

SCRIPT_BEATS = (
    ("opening", "Why did this train's roof arm drop, before anything hit it?", 0.22),
    ("problem", "That top block rides along a live wire at full speed.", 0.20),
    ("consequence", "A solid block stays pressed up when it chips: and snags the overhead hanger.", 0.36),
    ("fix", "Instead, a sealed air channel runs inside this carbon strip, straight to an automatic drop valve.", 0.28),
    ("proof", "Same crack. Same mast. Watch the strip. Air vents out, the valve trips, and springs pull the arm clear.", 0.22),
    ("payoff", "The roof arm folds clear before anything can snag.", 0.55),
)


def rail_ambience(path: Path, duration: float) -> None:
    """Create a quiet, steady high-speed rail and overhead-wire wind bed."""
    count = round(duration * RATE)
    rng = np.random.default_rng(20261206)
    hz = np.fft.rfftfreq(count, 1 / RATE)
    # Soft rolling bed below speech frequencies plus gentle slipstream air.
    raw = rng.normal(size=count)
    spec = np.fft.rfft(raw)
    shape = (hz / (hz + 60.0)) * np.exp(-((hz / 820.0) ** 2))
    air = np.fft.irfft(spec * shape, n=count)
    t = np.arange(count) / RATE
    rail_hum = 0.0022 * np.sin(2 * np.pi * 62.0 * t) + 0.0011 * np.sin(2 * np.pi * 124.0 * t)
    sleeper_pulse = 1.0 + 0.14 * np.sin(2 * np.pi * 6.5 * t)
    bed_l = air * (0.0065 / max(1e-6, float(air.std()))) * sleeper_pulse + rail_hum
    bed_r = np.roll(air, 211) * (0.0062 / max(1e-6, float(air.std()))) * sleeper_pulse + 0.94 * rail_hum
    stereo = np.column_stack((bed_l, bed_r)).astype(np.float32)
    write_wav(path, stereo, RATE)


def _find_word_frame(words, start_frame: int, end_frame: int, target: str) -> int:
    clean = target.lower()
    for w in words:
        token = re.sub(r"[^\w']", "", w.text.lower())
        if start_frame <= w.start < end_frame and token == clean:
            return w.start
    raise ValueError(f"Could not find word {target!r} between frames {start_frame} and {end_frame}")


def prepare() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    store = Path.home() / "AppData/Local/RenderAnything/kokoro"
    options = SessionOptions()
    options.intra_op_num_threads = 4
    session = InferenceSession(str(store / "kokoro-v1.0.int8.onnx"), options, providers=["CPUExecutionProvider"])
    engine = Kokoro.from_session(session, str(store / "voices-v1.0.bin"))

    beats = [
        dict(id=bid, narration=line, min_visual_sec=0, pad_after_sec=pad, sfx_events=[])
        for bid, line, pad in SCRIPT_BEATS
    ]
    tail_pad = SCRIPT_BEATS[-1][2]
    take, signal = make_take(
        dict(beats=beats, audio=dict(voice=VOICE_ID, speed=VOICE_SPEED, tail_pad_sec=tail_pad)),
        engine,
    )
    voice_wav = WORK / "voice.wav"
    write_wav(voice_wav, signal, VOICE_RATE)

    cache = Path.home() / ".cache/huggingface/hub/models--Systran--faster-whisper-small.en/snapshots"
    model = next(str(path) for path in cache.glob("*") if (path / "model.bin").is_file())
    captions, edits = align(take, WORK, model)

    starts = {b["id"]: b["frame"] for b in take["beats"]}
    stops = {b["id"]: b["stop"] for b in take["beats"]}
    words = captions.words

    chip_open = _find_word_frame(words, starts["opening"], stops["opening"], "arm")
    drop_open = _find_word_frame(words, starts["opening"], stops["opening"], "drop")
    chip_fail = _find_word_frame(words, starts["consequence"], stops["consequence"], "chips")
    snag_hit = _find_word_frame(words, starts["consequence"], stops["consequence"], "snags")
    valve_reveal = _find_word_frame(words, starts["fix"], stops["fix"], "automatic")
    chip_proof = _find_word_frame(words, starts["proof"], stops["proof"], "watch") - 4
    air_vent = _find_word_frame(words, starts["proof"], stops["proof"], "vents")
    valve_trip = _find_word_frame(words, starts["proof"], stops["proof"], "trips")
    arm_clear = _find_word_frame(words, starts["proof"], stops["proof"], "pull")
    loop_wipe = take["count"] - 18

    events = dict(
        chip_open=chip_open,
        drop_open=drop_open,
        chip_fail=chip_fail,
        snag_hit=snag_hit,
        valve_reveal=valve_reveal,
        chip_proof=chip_proof,
        air_vent=air_vent,
        valve_trip=valve_trip,
        arm_clear=arm_clear,
        loop=loop_wipe,
    )

    pages = [
        dict(
            start=p[0].start,
            end=p[-1].end,
            start_sec=round(p[0].start / FPS, 4),
            end_sec=round(p[-1].end / FPS, 4),
            text=" ".join(w.text for w in p),
        )
        for p in captions.pages
    ]

    word_tokens = [
        dict(
            text=w.text,
            word=w.text,
            start=round(w.start / FPS, 4),
            end=round(w.end / FPS, 4),
            start_frame=w.start,
            end_frame=w.end,
        )
        for w in words
    ]

    timing_payload = dict(
        title=TITLE,
        slug=SLUG,
        voice=VOICE_ID,
        speed=VOICE_SPEED,
        warm=True,
        fps=FPS,
        frame_count=take["count"],
        frames=take["count"],
        duration=take["duration"],
        starts=starts,
        stops=stops,
        events=events,
        beats=[
            dict(
                id=b["id"],
                narration=b["narration"],
                frame=b["frame"],
                stop=b["stop"],
                voice_end=round(b["voice_end"], 2),
            )
            for b in take["beats"]
        ],
        pages=pages,
        alignment_edits=edits,
    )
    (WORK / "timing.json").write_text(json.dumps(timing_payload, indent=2) + "\n", encoding="utf-8")
    (WORK / "words.json").write_text(json.dumps(word_tokens, indent=2) + "\n", encoding="utf-8")
    (WORK / "captions.srt").write_text(
        "\n\n".join(
            f"{i}\n{srt_time(p['start'])} --> {srt_time(p['end'])}\n{p['text']}"
            for i, p in enumerate(pages, 1)
        )
        + "\n",
        encoding="utf-8",
    )

    duration = take["duration"]
    ambience = WORK / "rail-bed.wav"
    rail_ambience(ambience, duration)

    cues = [
        dict(id="whoosh-medium-soft", seconds=0.06, gain_db=-19),
        dict(id="impact-light-hard", seconds=chip_open / FPS, gain_db=-10),
        dict(id="whoosh-fast-medium", seconds=drop_open / FPS, gain_db=-13),
        dict(id="mechanical-latch-light", seconds=(drop_open + 10) / FPS, gain_db=-12),
        dict(id="impact-light-hard", seconds=chip_fail / FPS, gain_db=-10),
        dict(id="impact-heavy-hard", seconds=snag_hit / FPS, gain_db=-8),
        dict(id="mechanical-switch-heavy", seconds=(snag_hit + 2) / FPS, gain_db=-12),
        dict(id="mechanical-slider-light", seconds=starts["fix"] / FPS + 0.15, gain_db=-16),
        dict(id="notification-attention-soft", seconds=valve_reveal / FPS, gain_db=-20),
        dict(id="impact-light-hard", seconds=chip_proof / FPS, gain_db=-10),
        dict(id="transform-deflate", seconds=air_vent / FPS, gain_db=-11),
        dict(id="mechanical-switch-heavy", seconds=valve_trip / FPS, gain_db=-10),
        dict(id="move-spring", seconds=arm_clear / FPS, gain_db=-14),
        dict(id="whoosh-fast-medium", seconds=(arm_clear + 2) / FPS, gain_db=-13),
        dict(id="mechanical-latch-heavy", seconds=(arm_clear + 14) / FPS, gain_db=-11),
        dict(id="whoosh-fast-soft", seconds=loop_wipe / FPS, gain_db=-16),
    ]
    sound_dir = WORK / "sound"
    mastered = build_mix(voice_wav, cues, duration, sound_dir, ambience=ambience, warm=True)
    audio_master = WORK / "audio_master.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(mastered),
            "-af",
            f"apad=whole_dur={duration:.6f}",
            "-t",
            f"{duration:.6f}",
            "-ar",
            str(RATE),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(audio_master),
        ],
        check=True,
    )
    lufs, peak = levels(measure(audio_master))
    if not (-15.0 <= lufs <= -13.0 and peak <= -1.0):
        raise RuntimeError(f"audio_master.wav out of spec: {lufs:.2f} LUFS / {peak:.2f} dBTP")
    speech_s = sum((b["voice_end"] - b["frame"]) / FPS for b in take["beats"])
    total_words = len(words)
    print(
        f"Locked {take['count']} frames ({duration:.2f}s), speech={speech_s:.2f}s "
        f"({total_words / speech_s * 60:.1f} WPM), mix={lufs:.2f} LUFS / {peak:.2f} dBTP",
        flush=True,
    )
    print("Starts:", starts, flush=True)
    print("Events:", events, flush=True)


if __name__ == "__main__":
    prepare()
