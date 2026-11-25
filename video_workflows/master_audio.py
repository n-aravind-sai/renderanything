"""Speech-band ducking and loudness verification for the delivered AAC."""

import json
import math
import re
import subprocess

from sound import RATE

TARGET_LUFS = -14.0
MAX_TRUE_PEAK = -1.0


def prepare_mix(score, voice, output, samples):
    filters = (
        "[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=0.38,"
        "acrossover=split=180 4200:order=4th[low][mid][high];"
        "[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
        f"apad=whole_len={samples},atrim=end_sample={samples},asplit[speech][key];"
        "[key]highpass=f=180,lowpass=f=4200[detect];"
        "[mid][detect]sidechaincompress=threshold=0.022:ratio=6:attack=12:release=240[ducked];"
        "[low][ducked][high][speech]amix=inputs=4:duration=first:normalize=0[mix]"
    )
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "wav", "-i", str(score), "-i", str(voice), "-filter_complex", filters,
                    "-map", "[mix]", "-c:a", "pcm_f32le", str(output)], check=True)


def measure(path, input_format=None):
    format_args = ["-f", input_format] if input_format else []
    job = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *format_args, "-i", str(path), "-map", "0:a:0",
                          "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                         check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    match = re.search(r'\{\s*"input_i"[^}]+\}', job.stderr)
    if match is None:
        raise RuntimeError(f"FFmpeg could not measure the audio in {path.name}")
    return json.loads(match.group())


def levels(stats):
    return float(stats["input_i"]), float(stats["input_tp"])


def meets_target(lufs, true_peak):
    return (not math.isfinite(lufs) or abs(lufs - TARGET_LUFS) <= 1) and true_peak <= MAX_TRUE_PEAK


def report(lufs, true_peak):
    if not meets_target(lufs, true_peak):
        raise RuntimeError(f"AAC audio is {lufs:.2f} LUFS and {true_peak:.2f} dBTP after mastering")
    if math.isfinite(lufs):
        print(f"Verified audio {lufs:.2f} LUFS · {true_peak:.2f} dBTP", flush=True)
    else:
        print(f"Integrated loudness is undefined for this short or silent mix · {true_peak:.2f} dBTP", flush=True)


def master(score, voice, work, duration, *, control_foley=False):
    source = score
    if voice:
        source = work / "voice-mix.wav"
        prepare_mix(score, voice, source, round(duration * RATE))

    stats = measure(source, input_format="wav")
    integrated, source_peak = levels(stats)
    if control_foley and math.isfinite(integrated) and source_peak - integrated > 20:
        controlled = work / "controlled-foley.wav"
        # Trim brief crests so the quieter details survive the final loudness pass.
        compression = ("acompressor=threshold=0.11:ratio=3.5:attack=0.35:release=30:"
                       "knee=2.5:detection=peak:link=maximum")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-af", compression,
                        "-c:a", "pcm_f32le", str(controlled)], check=True)
        source = controlled
        stats = measure(source, input_format="wav")
        integrated, source_peak = levels(stats)

    target = TARGET_LUFS
    ceiling = -2.0  # Reserve headroom for AAC and sample-rate conversion.
    mastered = work / "mastered.m4a"
    for _ in range(4):
        if math.isfinite(integrated) and math.isfinite(source_peak):
            filter_spec = (f"loudnorm=I={target:.2f}:TP={ceiling:.2f}:LRA=11:"
                           f"measured_I={integrated}:measured_TP={source_peak}:"
                           f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:linear=true")
        else:
            gain = min(0.0, ceiling - source_peak)
            filter_spec = f"volume={gain:.2f}dB"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "wav", "-i", str(source), "-map", "0:a:0", "-af", filter_spec,
                        "-ar", str(RATE), "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(mastered)], check=True)
        lufs, true_peak = levels(measure(mastered))
        if meets_target(lufs, true_peak):
            return mastered
        if true_peak > MAX_TRUE_PEAK:
            ceiling = max(-9.0, ceiling - (true_peak - MAX_TRUE_PEAK) - .2)
        if math.isfinite(lufs) and abs(lufs - TARGET_LUFS) > 1:
            target = min(-5.0, max(-70.0, target + TARGET_LUFS - lufs))
    report(lufs, true_peak)
