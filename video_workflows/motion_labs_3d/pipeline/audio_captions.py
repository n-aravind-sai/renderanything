"""Voiceover synthesis (Kokoro / edge-tts), Whisper word alignment, captions, and SFX audio mastering."""

from __future__ import annotations

import asyncio
import json
import math
import os
from pathlib import Path
import re
import subprocess
from typing import Any
import urllib.request
import wave

import numpy as np

from .config import JobSpec, ToolchainPaths, WORKSPACE_ROOT, whisper_model


MASTER_RATE = 48000
KOKORO_RATE = 24000


def _write_wav_mono(path: Path, samples: np.ndarray, sample_rate: int) -> None:
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def _trim_silence(samples: np.ndarray, sample_rate: int, threshold: float = 0.008, pad_sec: float = 0.03) -> np.ndarray:
    if samples.size == 0:
        return samples
    idx = np.flatnonzero(np.abs(samples) > threshold)
    if idx.size == 0:
        return samples[: int(0.1 * sample_rate)]
    pad = int(pad_sec * sample_rate)
    start = max(0, int(idx[0]) - pad)
    end = min(samples.size, int(idx[-1]) + pad + 1)
    return samples[start:end]


def _resolve_kokoro_voice(engine: Any, voice_name: str, tools: ToolchainPaths, search_roots: tuple[Path, ...] = ()) -> Any:
    """Resolve either a built-in Kokoro voice ID or a custom local .npy blended voice style tensor."""
    if voice_name in engine.get_voices():
        return voice_name
    candidates: list[Path] = []
    raw = Path(voice_name)
    if raw.suffix == ".npy" and raw.is_absolute():
        candidates.append(raw)
    stem = raw.stem if raw.suffix == ".npy" else voice_name
    for root in search_roots:
        candidates.append(root / "assets" / "voices" / f"{stem}.npy")
        candidates.append(root / f"{stem}.npy")
    candidates.append(tools.kokoro_dir / f"{stem}.npy")
    for cand in candidates:
        if cand.is_file():
            return np.asarray(np.load(cand), dtype=np.float32)
    return voice_name


def _synth_kokoro_beat(engine: Any, text: str, voice_style: Any, speed: float, lang: str) -> tuple[np.ndarray, int]:
    audio, sr = engine.create(text, voice=voice_style, speed=speed, lang=lang)
    return np.asarray(audio, dtype=np.float32), int(sr)


def _synth_edge_tts_beat(text: str, voice_name: str, out_wav: Path, ffmpeg_exe: Path) -> tuple[np.ndarray, int]:
    import edge_tts

    mp3_path = out_wav.with_suffix(".mp3")

    async def _run() -> None:
        comm = edge_tts.Communicate(text, voice_name)
        await comm.save(str(mp3_path))

    asyncio.run(_run())
    subprocess.run(
        [str(ffmpeg_exe), "-y", "-v", "error", "-i", str(mp3_path), "-ac", "1", "-ar", str(KOKORO_RATE), str(out_wav)],
        check=True,
    )
    mp3_path.unlink(missing_ok=True)
    with wave.open(str(out_wav), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
        arr = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
        return arr, wf.getframerate()


def _synth_elevenlabs_beat(
    text: str,
    voice_id: str,
    model_id: str,
    out_wav: Path,
    ffmpeg_exe: Path,
    stability: float = 0.5,
    similarity_boost: float = 0.5,
) -> tuple[np.ndarray, int]:
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set; set it in the environment or use engine='kokoro'/'edge_tts'.")
    payload = json.dumps({
        "text": text,
        "model_id": model_id,
        "voice_settings": {"stability": stability, "similarity_boost": similarity_boost},
    }).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        data=payload,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    mp3_path = out_wav.with_suffix(".mp3")
    with urllib.request.urlopen(req, timeout=60) as resp:
        mp3_path.write_bytes(resp.read())
    subprocess.run(
        [str(ffmpeg_exe), "-y", "-v", "error", "-i", str(mp3_path), "-ac", "1", "-ar", str(KOKORO_RATE), str(out_wav)],
        check=True,
    )
    mp3_path.unlink(missing_ok=True)
    with wave.open(str(out_wav), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
        arr = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
        return arr, wf.getframerate()


def _tighten_waveform_rms(
    samples: np.ndarray,
    sr: int,
    *,
    gap_sec: float = 0.08,
    tail_sec: float = 0.18,
    quiet_db: float = -42.0,
    min_run_sec: float = 0.14,
) -> np.ndarray:
    """Shorten internal silence runs cleanly using 10ms RMS and 8ms equal-power crossfades."""
    if samples.size == 0:
        return samples
    win = max(1, int(round(0.01 * sr)))
    nwin = samples.size // win
    if nwin == 0:
        return samples
    rms = np.sqrt((samples[: nwin * win].reshape(nwin, win) ** 2).mean(axis=1) + 1e-12)
    db = 20.0 * np.log10(rms)
    active = np.flatnonzero(db >= quiet_db)
    if active.size == 0:
        return samples

    cuts: list[tuple[float, float]] = []
    first_idx, last_sec = int(active[0]), float((active[-1] + 1) * 0.01)
    idx = first_idx
    while idx < nwin:
        if db[idx] < quiet_db:
            j = idx
            while j < nwin and db[j] < quiet_db:
                j += 1
            q0, q1 = idx * 0.01, j * 0.01
            if q0 < last_sec and (q1 - q0) >= min_run_sec and (q1 - q0) > gap_sec + 0.02:
                cuts.append((q0 + gap_sec * 0.6, q1 - gap_sec * 0.4))
            idx = j
        else:
            idx += 1
    total_sec = samples.size / sr
    if last_sec + tail_sec < total_sec - 0.02:
        cuts.append((last_sec + tail_sec, total_sec))
    if not cuts:
        return samples

    n_xf = min(int(round(0.008 * sr)), samples.size // 4)
    fade = np.sin(np.linspace(0.0, np.pi / 2.0, n_xf, dtype=np.float32)) if n_xf else None
    out: list[np.ndarray] = []
    pos = 0
    for c0, c1 in cuts:
        a0, a1 = int(round(c0 * sr)), int(round(c1 * sr))
        seg = samples[pos:a0].copy()
        if out and fade is not None and seg.size > n_xf and out[-1].size >= n_xf:
            out[-1][-n_xf:] = out[-1][-n_xf:] * fade[::-1] + seg[:n_xf] * fade
            seg = seg[n_xf:]
        if seg.size:
            out.append(seg)
        pos = a1
    tail_seg = samples[pos:].copy()
    if out and fade is not None and tail_seg.size > n_xf and out[-1].size >= n_xf:
        out[-1][-n_xf:] = out[-1][-n_xf:] * fade[::-1] + tail_seg[:n_xf] * fade
        tail_seg = tail_seg[n_xf:]
    if tail_seg.size:
        out.append(tail_seg)
    return np.concatenate(out) if out else samples


def _room_air(n_samples: int, sample_rate: int, amp: float = 0.00055, seed: int = 91) -> np.ndarray:
    """Soft low-passed studio room noise avoiding dead-digital zero plateaus between clauses."""
    if n_samples <= 0:
        return np.zeros(0, dtype=np.float32)
    rng = np.random.default_rng(seed)
    white = rng.standard_normal(n_samples).astype(np.float32)
    kernel = np.ones(9, dtype=np.float32) / 9.0
    smooth = np.convolve(white, kernel, mode="same").astype(np.float32)
    peak = float(np.max(np.abs(smooth))) or 1.0
    fade = min(int(0.015 * sample_rate), n_samples // 4)
    out = (smooth / peak) * amp
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        out[:fade] *= ramp
        out[-fade:] *= ramp[::-1]
    return out


def _synth_chatterbox_batch(
    texts: list[str],
    work: Path,
    voice_cfg: dict[str, Any],
    ffmpeg_exe: Path,
) -> list[tuple[np.ndarray, int]]:
    """Run Chatterbox TTS in its isolated RTX 4050 CUDA virtualenv once for all phrases."""
    venv_py = Path(
        os.environ.get(
            "CHATTERBOX_PYTHON",
            str(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "RenderAnything" / "chatterbox-venv" / "Scripts" / "python.exe"),
        )
    )
    if not venv_py.is_file():
        raise FileNotFoundError(f"Chatterbox Python venv not found at {venv_py}")
    worker = Path(__file__).with_name("chatterbox_worker.py")
    if not worker.is_file():
        raise FileNotFoundError(f"Missing {worker}")

    spec_path = work / "_chatterbox_req.json"
    resp_path = work / "_chatterbox_resp.json"
    out_dir = work / "_chatterbox_tmp"
    out_dir.mkdir(parents=True, exist_ok=True)
    req = {
        "texts": texts,
        "out_dir": str(out_dir),
        "audio_prompt_path": voice_cfg.get("prompt_wav") or voice_cfg.get("audio_prompt_path"),
        "exaggeration": float(voice_cfg.get("exaggeration", 0.56)),
        "cfg_weight": float(voice_cfg.get("cfg_weight", 0.56)),
        "temperature": float(voice_cfg.get("temperature", 0.76)),
        "repetition_penalty": float(voice_cfg.get("repetition_penalty", 1.2)),
        "seed": voice_cfg.get("seed", 2025),
    }
    speed = float(voice_cfg.get("speed", 0.86))
    spec_path.write_text(json.dumps(req, indent=2), encoding="utf-8")
    try:
        subprocess.run([str(venv_py), str(worker), "--request", str(spec_path), "--response", str(resp_path)], check=True)
        wav_paths = json.loads(resp_path.read_text(encoding="utf-8"))["wavs"]
        results: list[tuple[np.ndarray, int]] = []
        for idx, raw_p in enumerate(wav_paths):
            norm_wav = out_dir / f"norm_{idx}.wav"
            cmd = [str(ffmpeg_exe), "-y", "-v", "error", "-i", raw_p]
            if abs(speed - 1.0) > 0.015:
                cmd.extend(["-af", f"atempo={max(0.5, min(2.0, speed)):.3f}"])
            cmd.extend(["-ac", "1", "-ar", str(KOKORO_RATE), str(norm_wav)])
            subprocess.run(cmd, check=True)
            with wave.open(str(norm_wav), "rb") as wf:
                arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
                results.append((arr, wf.getframerate()))
        return results
    finally:
        for p in (spec_path, resp_path):
            p.unlink(missing_ok=True)
        if out_dir.is_dir():
            for child in out_dir.iterdir():
                child.unlink(missing_ok=True)
            out_dir.rmdir()


def _whisper_transcribe_words(voice_wav: Path, voice_cfg: dict[str, Any], ffmpeg_exe: Path, fps: int) -> list[dict[str, Any]]:
    from faster_whisper import WhisperModel

    model_name = whisper_model(voice_cfg)
    local_only = bool(voice_cfg.get("whisper_local_only", True))
    model = WhisperModel(model_name, device="cpu", compute_type="int8", local_files_only=local_only)
    decoded = subprocess.run(
        [str(ffmpeg_exe), "-v", "error", "-i", str(voice_wav), "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        check=True,
        capture_output=True,
    )
    audio = np.frombuffer(decoded.stdout, dtype="<f4").copy()
    segments, _ = model.transcribe(audio, word_timestamps=True, vad_filter=True)
    words: list[dict[str, Any]] = []
    for seg in segments:
        for w in seg.words or []:
            token = " ".join(w.word.split())
            if not token:
                continue
            s = max(0.0, float(w.start))
            e = max(s + 0.04, float(w.end))
            words.append(
                {
                    "text": token,
                    "start": round(s, 3),
                    "end": round(e, 3),
                    "start_frame": math.floor(s * fps + 0.5),
                    "end_frame": max(1, math.floor(e * fps + 0.5)),
                }
            )
    return words


def _norm_tok(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", t.lower())


def _align_beats_to_words(
    beats: list[dict[str, Any]],
    words: list[dict[str, Any]],
    start_sec: float,
    end_sec: float,
    fps: int,
) -> list[dict[str, Any]]:
    """Partition Whisper words monotonically onto multi-beat continuous speech using boundary-token DP."""
    k = len(beats)
    if k == 0:
        return []
    m = len(words)
    if k == 1 or m < k:
        step = (end_sec - start_sec) / max(1, k)
        out: list[dict[str, Any]] = []
        for idx, b in enumerate(beats):
            s0 = start_sec + idx * step
            e0 = start_sec + (idx + 1) * step
            out.append(
                {
                    "id": str(b.get("id", f"beat_{idx}")),
                    "narration": str(b.get("narration", "")).strip(),
                    "start_sec": round(s0, 4),
                    "speech_end_sec": round(e0, 4),
                    "end_sec": round(e0, 4),
                    "start_frame": math.floor(s0 * fps + 0.5),
                    "end_frame": max(1, math.floor(e0 * fps + 0.5)),
                }
            )
        return out

    beat_toks = [[_norm_tok(tok) for tok in str(b.get("narration", "")).split() if _norm_tok(tok)] or [""] for b in beats]
    beat_lens = [len(t) for t in beat_toks]
    total_toks = max(1, sum(beat_lens))
    w_norms = [_norm_tok(w["text"]) for w in words]

    neg_inf = -1e9
    dp = [[neg_inf] * (m + 1) for _ in range(k + 1)]
    back = [[-1] * (m + 1) for _ in range(k + 1)]
    dp[0][0] = 0.0

    for bi in range(1, k):
        exp_len = m * beat_lens[bi - 1] / total_toks
        first_tok = beat_toks[bi][0]
        prev_last_tok = beat_toks[bi - 1][-1]
        for j in range(bi, m - (k - bi) + 1):
            b_bonus = 0.0
            if first_tok and w_norms[j]:
                if w_norms[j] == first_tok:
                    b_bonus += 4.2
                elif len(first_tok) >= 3 and w_norms[j].startswith(first_tok[:3]):
                    b_bonus += 2.0
            if prev_last_tok and w_norms[j - 1]:
                if w_norms[j - 1] == prev_last_tok:
                    b_bonus += 3.0
                elif len(prev_last_tok) >= 3 and w_norms[j - 1].startswith(prev_last_tok[:3]):
                    b_bonus += 1.4
            gap = words[j]["start"] - words[j - 1]["end"]
            if gap >= 0.06 or words[j - 1]["text"][-1:] in ".,;:!?":
                b_bonus += 1.6

            best_val = neg_inf
            best_p = -1
            for prev_j in range(bi - 1, j):
                if dp[bi - 1][prev_j] <= neg_inf / 2:
                    continue
                cand = dp[bi - 1][prev_j] + b_bonus - 0.38 * abs((j - prev_j) - exp_len)
                if cand > best_val:
                    best_val = cand
                    best_p = prev_j
            dp[bi][j] = best_val
            back[bi][j] = best_p

    exp_last = m * beat_lens[-1] / total_toks
    best_final = neg_inf
    best_last_split = k - 1
    for prev_j in range(k - 1, m):
        if dp[k - 1][prev_j] <= neg_inf / 2:
            continue
        cand = dp[k - 1][prev_j] - 0.38 * abs((m - prev_j) - exp_last)
        if cand > best_final:
            best_final = cand
            best_last_split = prev_j

    splits = [0] * (k + 1)
    splits[k] = m
    splits[k - 1] = best_last_split
    cur = best_last_split
    for bi in range(k - 1, 0, -1):
        splits[bi - 1] = back[bi][cur]
        cur = splits[bi - 1]

    records: list[dict[str, Any]] = []
    for bi, b in enumerate(beats):
        i0, i1 = splits[bi], max(splits[bi] + 1, splits[bi + 1])
        s0 = start_sec if bi == 0 else round(0.5 * (words[i0 - 1]["end"] + words[i0]["start"]), 4)
        sp1 = round(float(words[min(m - 1, i1 - 1)]["end"]), 4)
        e0 = end_sec if bi == k - 1 else round(0.5 * (words[i1 - 1]["end"] + words[i1]["start"]), 4)
        records.append(
            {
                "id": str(b.get("id", f"beat_{bi}")),
                "narration": str(b.get("narration", "")).strip(),
                "start_sec": round(s0, 4),
                "speech_end_sec": round(sp1, 4),
                "end_sec": round(e0, 4),
                "start_frame": math.floor(s0 * fps + 0.5),
                "end_frame": max(1, math.floor(e0 * fps + 0.5)),
            }
        )
    return records


def _load_kokoro(tools: ToolchainPaths):
    from kokoro_onnx import Kokoro
    from onnxruntime import InferenceSession, SessionOptions

    onnx_path = tools.kokoro_dir / "kokoro-v1.0.int8.onnx"
    voices_path = tools.kokoro_dir / "voices-v1.0.bin"
    if not onnx_path.is_file() or not voices_path.is_file():
        raise FileNotFoundError(f"Kokoro assets missing in {tools.kokoro_dir}")

    opts = SessionOptions()
    opts.intra_op_num_threads = 4
    session = InferenceSession(str(onnx_path), opts, providers=["CPUExecutionProvider"])
    return Kokoro.from_session(session, str(voices_path))


def generate_voiceover(job: JobSpec, tools: ToolchainPaths) -> dict[str, Any]:
    """Synthesize beat-by-beat narration and write voice.wav + timing.json."""
    work = job.work_dir
    work.mkdir(parents=True, exist_ok=True)

    voice_cfg = dict(job.voice)
    for key in ("prompt_wav", "audio_prompt_path"):
        if voice_cfg.get(key):
            voice_cfg[key] = str((job.job_dir / voice_cfg[key]).resolve())
    engine_name = str(voice_cfg.get("engine", "kokoro")).lower()
    voice_name = str(voice_cfg.get("name", "af_heart"))
    speed = float(voice_cfg.get("speed", 1.0))
    lang = str(voice_cfg.get("lang", "en-us"))
    tail_pad_sec = float(voice_cfg.get("tail_pad_sec", 0.25))

    if engine_name == "wav" and voice_cfg.get("wav_path"):
        src_wav = job.job_dir / voice_cfg["wav_path"]
        voice_wav = work / "voice.wav"
        subprocess.run(
            [str(tools.ffmpeg_exe), "-y", "-v", "error", "-i", str(src_wav), "-ac", "1", "-ar", str(KOKORO_RATE), str(voice_wav)],
            check=True,
        )
        with wave.open(str(voice_wav), "rb") as wf:
            duration = wf.getnframes() / wf.getframerate()
        total_frames = max(1, math.ceil(duration * job.fps))
        timing = {
            "fps": job.fps,
            "duration": duration,
            "frame_count": total_frames,
            "beats": [
                {
                    "id": b.get("id", f"beat_{i}"),
                    "narration": b.get("narration", ""),
                    "start_sec": 0.0 if i == 0 else None,
                    "end_sec": duration if len(job.beats) == 1 else None,
                    "start_frame": 0,
                    "end_frame": total_frames,
                }
                for i, b in enumerate(job.beats)
            ],
        }
        (work / "timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")
        return timing

    continuous = bool(voice_cfg.get("continuous", engine_name == "chatterbox"))
    use_phrases = continuous and len(job.beats) > 1 and all(str(b.get("narration", "")).strip() for b in job.beats)

    kokoro_engine = _load_kokoro(tools) if engine_name == "kokoro" else None
    resolved_kokoro_voice = (
        _resolve_kokoro_voice(
            kokoro_engine,
            voice_name,
            tools,
            search_roots=(WORKSPACE_ROOT, job.job_dir, work),
        )
        if kokoro_engine is not None
        else voice_name
    )
    sample_rate = KOKORO_RATE
    chunks: list[np.ndarray] = []
    beat_records: list[dict[str, Any]] = []
    cursor_samples = 0

    lead_silence_sec = float(voice_cfg.get("lead_silence_sec", 0.12))
    if lead_silence_sec > 0:
        lead = _room_air(int(lead_silence_sec * sample_rate), sample_rate)
        chunks.append(lead)
        cursor_samples += lead.size

    if use_phrases:
        custom_groups = voice_cfg.get("phrase_groups")
        split_hook = bool(voice_cfg.get("continuous_split_hook", engine_name != "chatterbox"))
        if isinstance(custom_groups, list) and custom_groups:
            phrase_specs = []
            for gi, grp in enumerate(custom_groups):
                g_beats = [job.beats[int(bi)] for bi in grp]
                g_text = " ".join(str(b.get("narration", "")).strip() for b in g_beats)
                g_pad = float(g_beats[-1].get("pad_after_sec", 0.14)) if gi < len(custom_groups) - 1 else 0.0
                phrase_specs.append((g_beats, g_text, g_pad))
        elif split_hook:
            phrase_specs = [
                (job.beats[:1], str(job.beats[0].get("narration", "")).strip(), float(job.beats[0].get("pad_after_sec", 0.08))),
                (job.beats[1:], " ".join(str(b.get("narration", "")).strip() for b in job.beats[1:]), 0.0),
            ]
        else:
            phrase_specs = [
                (job.beats, " ".join(str(b.get("narration", "")).strip() for b in job.beats), 0.0),
            ]
        phrase_texts = [p[1] for p in phrase_specs]

        if engine_name == "chatterbox":
            synthed = _synth_chatterbox_batch(phrase_texts, work, voice_cfg, tools.ffmpeg_exe)
        else:
            synthed = []
            for idx, txt in enumerate(phrase_texts):
                if kokoro_engine is not None:
                    synthed.append(_synth_kokoro_beat(kokoro_engine, txt, resolved_kokoro_voice, speed, lang))
                elif engine_name == "edge_tts":
                    tmp_wav = work / f"_tmp_phrase_{idx}.wav"
                    synthed.append(_synth_edge_tts_beat(txt, voice_name, tmp_wav, tools.ffmpeg_exe))
                    tmp_wav.unlink(missing_ok=True)
                elif engine_name == "elevenlabs":
                    tmp_wav = work / f"_tmp_phrase_{idx}.wav"
                    el_model = str(voice_cfg.get("model_id", "eleven_multilingual_v2"))
                    el_voice = str(voice_cfg.get("voice_id", voice_name))
                    synthed.append(
                        _synth_elevenlabs_beat(
                            txt,
                            el_voice,
                            el_model,
                            tmp_wav,
                            tools.ffmpeg_exe,
                            stability=float(voice_cfg.get("stability", 0.5)),
                            similarity_boost=float(voice_cfg.get("similarity_boost", 0.5)),
                        )
                    )
                    tmp_wav.unlink(missing_ok=True)
                else:
                    raise ValueError(f"Unsupported voice engine: {engine_name!r}")

        phrase_spans: list[tuple[list[dict[str, Any]], float, float]] = []
        tighten_cfg = voice_cfg.get("tighten")
        for (p_beats, _txt, p_pad), (raw_audio, sr) in zip(phrase_specs, synthed):
            if sr != sample_rate:
                raise ValueError(f"Unexpected TTS sample rate {sr}; expected {sample_rate}")
            spoken = _trim_silence(raw_audio, sample_rate, pad_sec=0.04)
            if tighten_cfg:
                t_opts = tighten_cfg if isinstance(tighten_cfg, dict) else {}
                spoken = _tighten_waveform_rms(
                    spoken,
                    sample_rate,
                    gap_sec=float(t_opts.get("gap_sec", 0.11)),
                    tail_sec=float(t_opts.get("tail_sec", 0.06)),
                    min_run_sec=float(t_opts.get("min_run_sec", 0.20)),
                )
            p_start = cursor_samples / sample_rate
            chunks.append(spoken)
            cursor_samples += spoken.size
            if p_pad > 0:
                pad_arr = _room_air(int(round(p_pad * sample_rate)), sample_rate)
                chunks.append(pad_arr)
                cursor_samples += pad_arr.size
            p_end = cursor_samples / sample_rate
            phrase_spans.append((p_beats, p_start, p_end))

        if tail_pad_sec > 0:
            tail = _room_air(int(tail_pad_sec * sample_rate), sample_rate)
            chunks.append(tail)
            cursor_samples += tail.size

        full_audio = np.concatenate(chunks)
        voice_wav = work / "voice.wav"
        _write_wav_mono(voice_wav, full_audio, sample_rate)
        duration = full_audio.size / sample_rate
        all_words = _whisper_transcribe_words(voice_wav, voice_cfg, tools.ffmpeg_exe, job.fps)
        for idx_p, (p_beats, p_s, p_e) in enumerate(phrase_spans):
            if len(p_beats) == 1:
                b = p_beats[0]
                p_words = [w for w in all_words if w["start"] >= p_s - 0.05 and w["start"] < p_e - 0.02]
                sp_end = p_words[-1]["end"] if p_words else max(p_s + 0.1, p_e - float(b.get("pad_after_sec", 0.08)))
                beat_records.append(
                    {
                        "id": str(b.get("id", "opening")),
                        "narration": str(b.get("narration", "")).strip(),
                        "start_sec": round(p_s, 4),
                        "speech_end_sec": round(sp_end, 4),
                        "end_sec": round(p_e, 4),
                        "start_frame": math.floor(p_s * job.fps + 0.5),
                        "end_frame": max(1, math.floor(p_e * job.fps + 0.5)),
                    }
                )
            else:
                upper_bound = None if idx_p == len(phrase_spans) - 1 else (p_e - 0.02)
                p_words = [
                    w for w in all_words
                    if w["start"] >= p_s - 0.05 and (upper_bound is None or w["start"] < upper_bound)
                ]
                mapped = _align_beats_to_words(p_beats, p_words, p_s, duration if idx_p == len(phrase_spans) - 1 else p_e, job.fps)
                beat_records.extend(mapped)

        frame_count = max(1, math.ceil(duration * job.fps))
        if beat_records:
            beat_records[-1]["end_sec"] = round(duration, 4)
            beat_records[-1]["end_frame"] = frame_count
        timing = {
            "name": job.name,
            "fps": job.fps,
            "duration": round(duration, 4),
            "frame_count": frame_count,
            "beats": beat_records,
            "_cached_words": all_words,
        }
        (work / "timing.json").write_text(json.dumps({k: v for k, v in timing.items() if not k.startswith("_")}, indent=2), encoding="utf-8")
        return timing

    for idx, beat in enumerate(job.beats):
        beat_id = str(beat.get("id", f"beat_{idx}"))
        text = str(beat.get("narration", "")).strip()
        min_sec = float(beat.get("min_sec", 0.0))
        pad_after = float(beat.get("pad_after_sec", 0.18))

        start_sec = cursor_samples / sample_rate
        if text:
            if kokoro_engine is not None:
                raw_audio, sr = _synth_kokoro_beat(kokoro_engine, text, resolved_kokoro_voice, speed, lang)
            elif engine_name == "edge_tts":
                tmp_wav = work / f"_tmp_beat_{idx}.wav"
                raw_audio, sr = _synth_edge_tts_beat(text, voice_name, tmp_wav, tools.ffmpeg_exe)
                tmp_wav.unlink(missing_ok=True)
            elif engine_name == "elevenlabs":
                tmp_wav = work / f"_tmp_beat_{idx}.wav"
                el_model = str(voice_cfg.get("model_id", "eleven_multilingual_v2"))
                el_voice = str(voice_cfg.get("voice_id", voice_name))
                raw_audio, sr = _synth_elevenlabs_beat(
                    text,
                    el_voice,
                    el_model,
                    tmp_wav,
                    tools.ffmpeg_exe,
                    stability=float(voice_cfg.get("stability", 0.5)),
                    similarity_boost=float(voice_cfg.get("similarity_boost", 0.5)),
                )
                tmp_wav.unlink(missing_ok=True)
            elif engine_name == "chatterbox":
                raw_audio, sr = _synth_chatterbox_batch([text], work, voice_cfg, tools.ffmpeg_exe)[0]
            else:
                raise ValueError(f"Unsupported voice engine: {engine_name!r}")

            if sr != sample_rate:
                raise ValueError(f"Unexpected TTS sample rate {sr}; expected {sample_rate}")
            spoken = _trim_silence(raw_audio, sample_rate)
            tighten_cfg = voice_cfg.get("tighten")
            if tighten_cfg:
                t_opts = tighten_cfg if isinstance(tighten_cfg, dict) else {}
                spoken = _tighten_waveform_rms(
                    spoken,
                    sample_rate,
                    gap_sec=float(t_opts.get("gap_sec", 0.08)),
                    tail_sec=float(t_opts.get("tail_sec", 0.05)),
                )
        else:
            spoken = np.zeros(int(max(0.5, min_sec) * sample_rate), dtype=np.float32)

        speech_end_sec = (cursor_samples + spoken.size) / sample_rate
        needed_total = max(spoken.size / sample_rate + pad_after, min_sec)
        pad_samples = max(0, int(round((needed_total - spoken.size / sample_rate) * sample_rate)))

        chunks.append(spoken)
        if pad_samples > 0:
            chunks.append(np.zeros(pad_samples, dtype=np.float32))
        cursor_samples += spoken.size + pad_samples
        end_sec = cursor_samples / sample_rate

        start_frame = math.floor(start_sec * job.fps + 0.5)
        end_frame = max(start_frame + 1, math.floor(end_sec * job.fps + 0.5))
        beat_records.append(
            {
                "id": beat_id,
                "narration": text,
                "start_sec": round(start_sec, 4),
                "speech_end_sec": round(speech_end_sec, 4),
                "end_sec": round(end_sec, 4),
                "start_frame": start_frame,
                "end_frame": end_frame,
            }
        )

    if tail_pad_sec > 0:
        tail = np.zeros(int(tail_pad_sec * sample_rate), dtype=np.float32)
        chunks.append(tail)
        cursor_samples += tail.size

    full_audio = np.concatenate(chunks) if chunks else np.zeros(sample_rate, dtype=np.float32)
    voice_wav = work / "voice.wav"
    _write_wav_mono(voice_wav, full_audio, sample_rate)

    duration = full_audio.size / sample_rate
    frame_count = max(1, math.ceil(duration * job.fps))
    if beat_records:
        beat_records[-1]["end_frame"] = frame_count

    timing = {
        "name": job.name,
        "fps": job.fps,
        "duration": round(duration, 4),
        "frame_count": frame_count,
        "beats": beat_records,
    }
    (work / "timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")
    return timing


def _format_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms_rem = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms_rem:03d}"


def align_captions(job: JobSpec, tools: ToolchainPaths, timing: dict[str, Any]) -> Path:
    """Align voice.wav with faster-whisper and emit words.json + captions.srt."""
    voice_wav = job.work_dir / "voice.wav"
    words = timing.pop("_cached_words", None)
    if words is None:
        words = _whisper_transcribe_words(voice_wav, job.voice, tools.ffmpeg_exe, job.fps)

    (job.work_dir / "words.json").write_text(json.dumps(words, indent=2), encoding="utf-8")

    # Group words into crisp SRT blocks (break early on sentence punctuation; respect optional min_cue_sec).
    caps_cfg = job.raw.get("captions", {})
    max_words = int(caps_cfg.get("words_per_cue", 4))
    min_cue_sec = float(caps_cfg.get("min_cue_sec", 0.0))
    total_dur = float(timing.get("duration", words[-1]["end"] if words else 0.0))

    raw_groups: list[list[dict[str, Any]]] = []
    group: list[dict[str, Any]] = []

    def flush_group() -> None:
        nonlocal group
        if group:
            raw_groups.append(group)
            group = []

    for w in words:
        if group and (w["start"] - group[-1]["end"] > 0.45):
            flush_group()
        group.append(w)
        if len(group) >= max_words or re.search(r"[.!?]$", w["text"]):
            flush_group()
    flush_group()

    if min_cue_sec > 0.0 and len(raw_groups) > 1:
        compacted: list[list[dict[str, Any]]] = []
        for g in raw_groups:
            if compacted and len(g) == 1 and (g[-1]["end"] - g[0]["start"]) < min_cue_sec * 0.65:
                compacted[-1].extend(g)
            else:
                compacted.append(g)
        raw_groups = compacted

    srt_lines: list[str] = []
    for cue_idx, g in enumerate(raw_groups, 1):
        start_t = g[0]["start"]
        end_t = g[-1]["end"]
        if min_cue_sec > 0.0:
            next_start = raw_groups[cue_idx][0]["start"] - 0.02 if cue_idx < len(raw_groups) else total_dur
            end_t = min(max(end_t, start_t + min_cue_sec), max(end_t + 0.05, next_start))
        text = re.sub(r"\s+([-,.;:!?])", r"\1", " ".join(item["text"] for item in g))
        srt_lines.append(f"{cue_idx}\n{_format_srt_time(start_t)} --> {_format_srt_time(end_t)}\n{text}\n")

    srt_path = job.work_dir / "captions.srt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
    return srt_path


def _load_sfx_catalog(tools: ToolchainPaths) -> dict[str, dict[str, Any]]:
    catalog_path = tools.sfx_kit_dir / "sounds.json"
    if not catalog_path.is_file():
        return {}
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    return {item["id"]: item for item in data.get("sounds", [])}


def _resolve_event_time(ev: dict[str, Any], timing: dict[str, Any]) -> float:
    if "at_sec" in ev:
        return float(ev["at_sec"])
    if "at_frame" in ev:
        return float(ev["at_frame"]) / float(timing["fps"])
    beat_id = ev.get("beat")
    if beat_id:
        for b in timing.get("beats", []):
            if b["id"] == beat_id:
                offset = float(ev.get("offset_sec", 0.0))
                return float(b["start_sec"]) + offset
    return 0.0


def _overlaps_speech(start_sec: float, end_sec: float, timing: dict[str, Any]) -> bool:
    for b in timing.get("beats", []):
        if not b.get("narration"):
            continue
        s0 = float(b["start_sec"])
        s1 = float(b.get("speech_end_sec", b["end_sec"]))
        if start_sec < s1 and end_sec > s0:
            return True
    return False


def mix_and_master_audio(job: JobSpec, tools: ToolchainPaths, timing: dict[str, Any]) -> Path:
    """Place sfx-kit cues with sync.at + speech ducking, mix with voice/music, and normalize to -14 LUFS."""
    voice_wav = job.work_dir / "voice.wav"
    if not voice_wav.is_file():
        raise FileNotFoundError(f"Missing {voice_wav}; run voice stage first.")

    catalog = _load_sfx_catalog(tools)
    duration = float(timing["duration"])
    out_wav = job.work_dir / "audio_master.wav"

    inputs: list[str] = ["-i", str(voice_wav)]
    filter_parts: list[str] = ["[0:a]aresample=48000,aformat=channel_layouts=stereo[voice]"]
    mix_labels: list[str] = ["[voice]"]

    idx = 1
    for ev in job.sfx_events:
        sfx_id = ev.get("id")
        file_override = ev.get("file")
        entry = catalog.get(sfx_id, {}) if sfx_id else {}
        if file_override:
            sfx_path = job.job_dir / file_override
        elif entry.get("file"):
            sfx_path = tools.sfx_kit_dir / entry["file"]
        else:
            raise FileNotFoundError(f"Unknown sfx-kit id or missing file: {ev}")
        if not sfx_path.is_file():
            raise FileNotFoundError(f"SFX file not found: {sfx_path}")

        event_sec = _resolve_event_time(ev, timing)
        sync_at = float(ev.get("sync_at", entry.get("sync", {}).get("at", 0.0)))
        sfx_dur = float(ev.get("duration", entry.get("duration", 1.5)))
        start_sec = event_sec - sync_at
        trim_start = 0.0
        if start_sec < 0.0:
            trim_start = -start_sec
            start_sec = 0.0

        gain_db = float(ev.get("gain_db", 0.0))
        if _overlaps_speech(start_sec, start_sec + max(0.05, sfx_dur - trim_start), timing):
            gain_db += float(entry.get("under_voiceover_db", -4.0))

        delay_ms = int(round(start_sec * 1000.0))
        inputs.extend(["-i", str(sfx_path)])
        label = f"[sfx{idx}]"
        chain = f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo"
        if trim_start > 0.0:
            chain += f",atrim=start={trim_start:.4f},asetpts=PTS-STARTPTS"
        if gain_db != 0.0:
            chain += f",volume={gain_db:.2f}dB"
        chain += f",adelay={delay_ms}|{delay_ms}{label}"
        filter_parts.append(chain)
        mix_labels.append(label)
        idx += 1

    music_path_raw = job.music.get("path")
    if music_path_raw:
        music_path = job.job_dir / music_path_raw
        if not music_path.is_file():
            raise FileNotFoundError(f"Music file not found: {music_path}")
        music_gain = float(job.music.get("gain_db", -18.0))
        inputs.extend(["-stream_loop", "-1", "-i", str(music_path)])
        fade_out_start = max(0.0, duration - 0.6)
        filter_parts.append(
            f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"atrim=0:{duration:.4f},volume={music_gain:.2f}dB,"
            f"afade=t=out:st={fade_out_start:.4f}:d=0.6[music]"
        )
        mix_labels.append("[music]")
        idx += 1

    if len(mix_labels) == 1:
        filter_parts.append(
            "[voice]loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json[outa]"
        )
    else:
        n_tracks = len(mix_labels)
        joined = "".join(mix_labels)
        filter_parts.append(
            f"{joined}amix=inputs={n_tracks}:duration=first:normalize=0,"
            f"loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json[outa]"
        )

    filter_complex = ";".join(filter_parts)
    cmd = [
        str(tools.ffmpeg_exe),
        "-y",
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        "[outa]",
        "-t",
        f"{duration:.4f}",
        "-ar",
        str(MASTER_RATE),
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ]
    res = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")

    loudness_report = {"master_wav": str(out_wav), "sfx_count": len(job.sfx_events), "stderr_tail": res.stderr[-1500:]}
    (job.work_dir / "audio_report.json").write_text(json.dumps(loudness_report, indent=2), encoding="utf-8")
    return out_wav
