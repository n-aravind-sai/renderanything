"""Tighten narration pauses directly from audio RMS with click-free equal-power crossfades."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import wave

import numpy as np


def _read_pcm16_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        if sw != 2:
            raise ValueError(f"Expected 16-bit PCM WAV, got {sw * 8}-bit: {path}")
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)
    audio = (raw.astype(np.float32) / 32768.0).reshape(-1, ch)
    return audio, sr


def _write_pcm16_wav(path: Path, samples: np.ndarray, sr: int) -> None:
    arr = np.clip(samples, -1.0, 1.0)
    pcm = (arr * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1 if arr.ndim == 1 else arr.shape[1])
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _word_start(item: dict) -> float:
    return float(item["start"] if "start" in item else item["s"])


def _word_end(item: dict) -> float:
    return float(item["end"] if "end" in item else item["e"])


def _word_text(item: dict) -> str:
    return str(item.get("text", item.get("word", item.get("w", "")))).strip()


def _detect_quiet_runs(
    mono: np.ndarray,
    sr: int,
    first_word_sec: float,
    quiet_db: float = -42.0,
    min_run_sec: float = 0.12,
) -> list[tuple[float, float]]:
    win = max(1, int(round(0.01 * sr)))
    nwin = len(mono) // win
    if nwin == 0:
        return []
    rms = np.sqrt((mono[: nwin * win].reshape(nwin, win) ** 2).mean(axis=1) + 1e-12)
    db = 20.0 * np.log10(rms)
    runs: list[tuple[float, float]] = []
    idx = max(0, int(first_word_sec / 0.01))
    while idx < nwin:
        if db[idx] < quiet_db:
            end_idx = idx
            while end_idx < nwin and db[end_idx] < quiet_db:
                end_idx += 1
            if (end_idx - idx) * 0.01 >= min_run_sec:
                runs.append((idx * 0.01, end_idx * 0.01))
            idx = end_idx
        else:
            idx += 1
    return runs


def compute_cuts(
    mono: np.ndarray,
    sr: int,
    words: list[dict],
    *,
    gap_sec: float = 0.08,
    stop_sec: float = 0.14,
    tail_sec: float = 0.18,
    quiet_db: float = -42.0,
    min_run_sec: float = 0.12,
) -> list[tuple[float, float]]:
    """Return silent spans [(c0, c1), ...] to excise while preserving natural breaths and punctuation."""
    if not words:
        return []
    runs = _detect_quiet_runs(mono, sr, _word_start(words[0]), quiet_db=quiet_db, min_run_sec=min_run_sec)
    last_end = _word_end(words[-1])
    total_sec = len(mono) / sr
    cuts: list[tuple[float, float]] = []

    for q0, q1 in runs:
        if q0 >= last_end:
            break
        prev = [w for w in words if _word_start(w) < q0]
        punct = bool(prev and _word_text(prev[-1])[-1:] in ",.;:!?")
        keep = stop_sec if punct else gap_sec
        if q1 - q0 > keep + 0.02:
            cuts.append((q0 + keep * 0.6, q1 - keep * 0.4))

    end_keep = last_end + tail_sec
    if end_keep < total_sec - 0.02:
        cuts.append((end_keep, total_sec))
    return cuts


def shift_time(t: float, cuts: list[tuple[float, float]]) -> float:
    """Map a timestamp from the uncut timeline onto the tightened timeline."""
    removed = 0.0
    for c0, c1 in cuts:
        if t >= c1:
            removed += c1 - c0
        elif t > c0:
            removed += t - c0
    return max(0.0, t - removed)


def splice_audio(samples: np.ndarray, sr: int, cuts: list[tuple[float, float]], crossfade_sec: float = 0.008) -> np.ndarray:
    """Splice kept segments using equal-power sine crossfades to prevent boundary clicks."""
    if not cuts:
        return samples.copy()
    n_xf = max(0, int(round(crossfade_sec * sr)))
    fade = np.sin(np.linspace(0.0, np.pi / 2.0, n_xf, dtype=np.float32))[:, None] if n_xf else None
    out: list[np.ndarray] = []
    cursor = 0

    def _append_seg(seg: np.ndarray) -> None:
        if out and fade is not None and len(seg) > n_xf and len(out[-1]) >= n_xf:
            out[-1][-n_xf:] = out[-1][-n_xf:] * fade[::-1] + seg[:n_xf] * fade
            seg = seg[n_xf:]
        if len(seg) > 0:
            out.append(seg)

    for c0, c1 in cuts:
        a0, a1 = int(round(c0 * sr)), int(round(c1 * sr))
        _append_seg(samples[cursor:a0].copy())
        cursor = a1
    _append_seg(samples[cursor:].copy())
    return np.concatenate(out, axis=0) if out else samples.copy()


def _format_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms_rem = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms_rem:03d}"


def build_safe_srt(
    words: list[dict],
    total_duration: float,
    *,
    words_per_cue: int = 4,
    min_cue_sec: float = 1.0,
) -> str:
    """Group aligned words into readable cues meeting min_cue_sec without overlapping the next cue."""
    groups: list[list[dict]] = []
    buf: list[dict] = []

    def flush() -> None:
        nonlocal buf
        if buf:
            groups.append(buf)
            buf = []

    for w in words:
        if buf and (_word_start(w) - _word_end(buf[-1]) > 0.38):
            flush()
        buf.append(w)
        if len(buf) >= words_per_cue or _word_text(w)[-1:] in ".!?":
            flush()
    flush()

    merged: list[list[dict]] = []
    for g in groups:
        if merged and (_word_end(g) - _word_start(g[0]) if False else False):
            pass
        merged.append(g)

    # Merge tiny isolated tail words (< 0.65s) into adjacent short group when safe.
    compacted: list[list[dict]] = []
    for g in merged:
        dur = _word_end(g[-1]) - _word_start(g[0])
        if compacted and len(g) == 1 and dur < 0.65 and len(compacted[-1]) <= words_per_cue:
            compacted[-1].extend(g)
        else:
            compacted.append(g)

    lines: list[str] = []
    for idx, g in enumerate(compacted, 1):
        s = _word_start(g[0])
        raw_e = _word_end(g[-1])
        next_s = _word_start(compacted[idx][0]) - 0.02 if idx < len(compacted) else total_duration
        e = min(max(raw_e, s + min_cue_sec), max(raw_e + 0.05, next_s))
        text = " ".join(_word_text(w) for w in g)
        lines.append(f"{idx}\n{_format_srt_time(s)} --> {_format_srt_time(e)}\n{text}\n")
    return "\n".join(lines)


def _shift_word_record(item: dict, cuts: list[tuple[float, float]], fps: int) -> dict:
    updated = dict(item)
    ns = round(shift_time(_word_start(item), cuts), 4)
    ne = round(max(ns + 0.04, shift_time(_word_end(item), cuts)), 4)
    if "start" in updated or "end" in updated:
        updated["start"] = ns
        updated["end"] = ne
        if "start_frame" in updated:
            updated["start_frame"] = int(round(ns * fps))
        if "end_frame" in updated:
            updated["end_frame"] = max(updated.get("start_frame", 0) + 1, int(round(ne * fps)))
    if "s" in updated or "e" in updated:
        updated["s"] = ns
        updated["e"] = ne
    return updated


def _shift_timing(timing: dict, cuts: list[tuple[float, float]], duration: float) -> dict:
    out = dict(timing)
    fps = int(out.get("fps", 30))
    frames = max(1, int(np.ceil(duration * fps)))
    out["duration"] = round(duration, 4)
    if "frame_count" in out:
        out["frame_count"] = frames
    if "frames" in out:
        out["frames"] = frames

    if isinstance(out.get("beats"), list):
        new_beats = []
        for b in out["beats"]:
            nb = dict(b)
            if "start_sec" in nb and nb["start_sec"] is not None:
                nb["start_sec"] = round(shift_time(float(nb["start_sec"]), cuts), 4)
            if "speech_end_sec" in nb and nb["speech_end_sec"] is not None:
                nb["speech_end_sec"] = round(shift_time(float(nb["speech_end_sec"]), cuts), 4)
            if "end_sec" in nb and nb["end_sec"] is not None:
                nb["end_sec"] = round(shift_time(float(nb["end_sec"]), cuts), 4)
            if "frame" in nb:
                nb["frame"] = int(round(shift_time(float(nb["frame"]) / fps, cuts) * fps))
            if "stop" in nb:
                nb["stop"] = max(nb.get("frame", 0) + 1, int(round(shift_time(float(nb["stop"]) / fps, cuts) * fps)))
            if "voice_end" in nb:
                nb["voice_end"] = round(shift_time(float(nb["voice_end"]) / fps, cuts) * fps, 2)
            if "start_frame" in nb and "start_sec" in nb and nb["start_sec"] is not None:
                nb["start_frame"] = int(round(nb["start_sec"] * fps))
            if "end_frame" in nb and "end_sec" in nb and nb["end_sec"] is not None:
                nb["end_frame"] = max(nb.get("start_frame", 0) + 1, int(round(nb["end_sec"] * fps)))
            new_beats.append(nb)
        out["beats"] = new_beats

    for key in ("starts", "stops", "events"):
        if isinstance(out.get(key), dict):
            out[key] = {k: int(round(shift_time(float(v) / fps, cuts) * fps)) for k, v in out[key].items()}
    return out


def tighten_dir(
    work_dir: Path,
    *,
    gap_sec: float = 0.08,
    stop_sec: float = 0.14,
    tail_sec: float = 0.18,
    quiet_db: float = -42.0,
    min_run_sec: float = 0.12,
    words_per_cue: int = 4,
    min_cue_sec: float = 1.0,
) -> dict:
    """Tighten voice.wav + words.json (+ timing.json if present) cleanly with uncut backups."""
    uncut_wav = work_dir / "voice_uncut.wav"
    uncut_words = work_dir / "words_uncut.json"
    uncut_timing = work_dir / "timing_uncut.json"

    if not uncut_wav.is_file():
        shutil.copy2(work_dir / "voice.wav", uncut_wav)
        shutil.copy2(work_dir / "words.json", uncut_words)
        if (work_dir / "timing.json").is_file():
            shutil.copy2(work_dir / "timing.json", uncut_timing)

    samples, sr = _read_pcm16_wav(uncut_wav)
    words = json.loads(uncut_words.read_text(encoding="utf-8"))
    mono = samples.mean(axis=1)
    cuts = compute_cuts(
        mono, sr, words, gap_sec=gap_sec, stop_sec=stop_sec,
        tail_sec=tail_sec, quiet_db=quiet_db, min_run_sec=min_run_sec,
    )
    tight = splice_audio(samples, sr, cuts)
    _write_pcm16_wav(work_dir / "voice.wav", tight, sr)

    fps = 30
    timing_data = None
    if uncut_timing.is_file():
        timing_data = json.loads(uncut_timing.read_text(encoding="utf-8"))
        fps = int(timing_data.get("fps", 30))

    new_dur = len(tight) / sr
    shifted_words = [_shift_word_record(w, cuts, fps) for w in words]
    (work_dir / "words.json").write_text(json.dumps(shifted_words, indent=2) + "\n", encoding="utf-8")

    if timing_data is not None:
        shifted_timing = _shift_timing(timing_data, cuts, new_dur)
        (work_dir / "timing.json").write_text(json.dumps(shifted_timing, indent=2) + "\n", encoding="utf-8")

    if words_per_cue > 0:
        srt_text = build_safe_srt(shifted_words, new_dur, words_per_cue=words_per_cue, min_cue_sec=min_cue_sec)
        (work_dir / "captions.srt").write_text(srt_text, encoding="utf-8")

    tighten_map = {
        "orig_duration_sec": round(len(mono) / sr, 4),
        "tight_duration_sec": round(new_dur, 4),
        "saved_sec": round(len(mono) / sr - new_dur, 4),
        "cuts": [[round(a, 4), round(b, 4)] for a, b in cuts],
        "anchors": [[round(_word_start(o), 4), round(_word_start(n), 4)] for o, n in zip(words, shifted_words)],
    }
    (work_dir / "tighten_map.json").write_text(json.dumps(tighten_map, indent=2) + "\n", encoding="utf-8")
    return tighten_map


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work_dir", type=Path)
    parser.add_argument("--gap", type=float, default=0.08)
    parser.add_argument("--stop", type=float, default=0.14)
    parser.add_argument("--tail", type=float, default=0.18)
    parser.add_argument("--quiet", type=float, default=-42.0)
    parser.add_argument("--minrun", type=float, default=0.12)
    parser.add_argument("--words-per-cue", type=int, default=4)
    parser.add_argument("--min-cue-sec", type=float, default=1.0)
    args = parser.parse_args()

    res = tighten_dir(
        args.work_dir.resolve(),
        gap_sec=args.gap,
        stop_sec=args.stop,
        tail_sec=args.tail,
        quiet_db=args.quiet,
        min_run_sec=args.minrun,
        words_per_cue=args.words_per_cue,
        min_cue_sec=args.min_cue_sec,
    )
    print(f"Tightened {res['orig_duration_sec']:.2f}s -> {res['tight_duration_sec']:.2f}s (saved {res['saved_sec']:.2f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
