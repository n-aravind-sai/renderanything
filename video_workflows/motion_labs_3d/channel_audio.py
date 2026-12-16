"""Mix a locked Motion LAB take with frame-timed SFX Kit cues and an optional bed."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np


WORKFLOWS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(WORKFLOWS), str(WORKFLOWS / "shorts_v2")]

from blueprint_foley import separate_mix
from master_audio import levels, master, measure
from short_audio import RATE, SFX_ROOT, add, read_kit_sample, write_wav


CRISP_VOICE_FILTER = (
    "highpass=f=85,"
    "equalizer=f=130:t=q:w=1.0:g=-1.5,"
    "equalizer=f=270:t=q:w=1.0:g=1.8,"
    "equalizer=f=2400:t=q:w=1.1:g=1.8,"
    "equalizer=f=6500:t=q:w=1.2:g=0.8,"
    "acompressor=threshold=0.20:ratio=2.0:attack=8:release=70"
)

VOICE_FILTERS = {
    "crisp": CRISP_VOICE_FILTER,
}


def _read_external_sample(source: Path):
    """Decode any local WAV/MP3 mechanical Foley asset to 48 kHz 1D mono float samples for sound.add()."""
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(source), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
        check=True,
        capture_output=True,
    )
    arr = np.frombuffer(proc.stdout, dtype="<f4")
    if arr.size == 0:
        raise ValueError(f"Decoded empty audio stream from {source}")
    return arr.copy()


def mix_kit_cues(cues, samples, base_dir=None):
    stem = np.zeros((samples, 2))
    if not cues:
        return stem, []

    catalogue = json.loads((SFX_ROOT.parent / "sounds.json").read_text(encoding="utf-8"))
    by_id = {sound["id"]: sound for sound in catalogue["sounds"]}
    placed = []
    for cue in sorted(cues, key=lambda cue: cue["seconds"]):
        seconds = cue["seconds"]
        gain_db = cue["gain_db"]
        if not 0 <= seconds < samples / RATE or not math.isfinite(gain_db):
            raise ValueError(f"Invalid time or gain for SFX cue {cue!r}")

        if cue.get("file"):
            raw_path = Path(cue["file"])
            resolved = raw_path if raw_path.is_absolute() else (
                (base_dir / raw_path) if (base_dir and (base_dir / raw_path).is_file()) else (WORKFLOWS.parent / raw_path)
            )
            if not resolved.is_file():
                raise FileNotFoundError(f"External Foley file not found: {resolved}")
            sync_at = float(cue.get("sync_at", 0.0))
            samples_raw = _read_external_sample(resolved)
            label = str(cue["file"])
        else:
            sound = by_id[cue["id"]]
            source = Path(sound["file"]).relative_to("sounds")
            sync_at = float(sound["sync"]["at"])
            samples_raw = read_kit_sample(source)
            label = sound["file"]

        start = seconds - sync_at
        trim = max(0, round(-start * RATE))
        audio = samples_raw[trim:] * 10 ** (gain_db / 20)
        if trim:
            fade = min(len(audio), round(.01 * RATE))
            audio[:fade] *= np.linspace(0, 1, fade)
        add(stem, max(0, start), audio)
        placed.append({**cue, "file": label, "start": round(max(0, start), 6)})
    if not np.any(stem) or np.max(np.abs(stem)) >= .99:
        raise ValueError("Provide audible SFX Kit cues with enough headroom in the effects stem")
    return stem, placed


def build_mix(voice, cues, duration, work, *, ambience=None, crisp=True, voice_eq="crisp", **_legacy):
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Duration must be a positive number of seconds")
    work = Path(work) if work is not None else None
    samples = round(duration * RATE)
    stem, placed = mix_kit_cues(cues, samples, base_dir=work.parent if work else None)
    work.mkdir(parents=True, exist_ok=True)
    if not crisp or voice_eq in (None, "none", "raw", False):
        eq_name = None
    else:
        eq_name = str(voice_eq).lower()
    if eq_name is not None:
        if eq_name not in VOICE_FILTERS:
            raise ValueError(f"Unknown voice_eq preset {eq_name!r}; expected crisp or none")
        treated = work / f"voice-{eq_name}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(voice), "-af", VOICE_FILTERS[eq_name],
                        "-c:a", "pcm_f32le", str(treated)], check=True)
        voice = treated
    bed = work / "ambience-aligned.wav"
    if ambience is None:
        write_wav(bed, np.zeros_like(stem), RATE)
    else:
        length = f"apad=whole_len={samples},atrim=end_sample={samples}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ambience), "-ar", str(RATE),
                        "-af", f"aresample={RATE},{length}", "-c:a", "pcm_f32le", str(bed)], check=True)
    effects = work / "kit-foley.wav"
    write_wav(effects, stem, RATE)
    combined = separate_mix(bed, effects, voice, work, samples)
    output = master(combined, None, work, duration)
    (work / "kit-cues.json").write_text(json.dumps(placed, indent=2) + "\n", encoding="utf-8")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voice", type=Path, required=True)
    parser.add_argument("--cues", type=Path, required=True, help="JSON list of id, seconds and gain_db")
    parser.add_argument("--duration", type=float, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--ambience", type=Path)
    parser.add_argument("--eq", choices=("crisp", "none"), default="crisp", help="Voice EQ preset (default: crisp)")
    args = parser.parse_args()
    result = build_mix(args.voice, json.loads(args.cues.read_text(encoding="utf-8-sig")),
                       args.duration, args.work, ambience=args.ambience, voice_eq=args.eq)
    lufs, peak = levels(measure(result))
    print(f"{result} | {lufs:.2f} LUFS | {peak:.2f} dBTP")
