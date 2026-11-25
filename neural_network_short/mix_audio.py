"""Synthesize custom Foley SFX aligned to the video beats and mix with Kokoro narration."""
import json
import math
from pathlib import Path
import wave
import numpy as np

def generate_sfx(duration_s, sr=24000):
    t_total = np.linspace(0, duration_s, int(duration_s * sr), endpoint=False)
    sfx = np.zeros_like(t_total)
    
    def add_tone_sweep(start_t, dur_t, f_start, f_end, vol=0.15):
        idx0 = int(start_t * sr)
        n = int(dur_t * sr)
        if idx0 >= len(sfx) or n <= 0:
            return
        n = min(n, len(sfx) - idx0)
        t = np.linspace(0, dur_t, n, endpoint=False)
        freqs = np.linspace(f_start, f_end, n)
        phase = 2 * np.pi * np.cumsum(freqs) / sr
        env = np.sin(np.pi * np.linspace(0, 1, n)) # smooth bell envelope
        sfx[idx0:idx0+n] += (np.sin(phase) * env * vol).astype(np.float32)

    def add_whoosh(start_t, dur_t, vol=0.12):
        idx0 = int(start_t * sr)
        n = int(dur_t * sr)
        if idx0 >= len(sfx) or n <= 0:
            return
        n = min(n, len(sfx) - idx0)
        noise = (np.random.rand(n).astype(np.float32) * 2 - 1)
        # soft bandpass via sine modulation
        t = np.linspace(0, 1, n)
        env = (np.sin(np.pi * t) ** 2)
        sfx[idx0:idx0+n] += noise * env * vol

    def add_click(start_t, vol=0.25):
        idx0 = int(start_t * sr)
        n = int(0.04 * sr)
        if idx0 >= len(sfx):
            return
        n = min(n, len(sfx) - idx0)
        t = np.linspace(0, 0.04, n, endpoint=False)
        tone = np.sin(2 * np.pi * 1200 * t) * np.exp(-t * 120)
        sfx[idx0:idx0+n] += (tone * vol).astype(np.float32)

    def add_paper_tape(start_t, vol=0.15):
        idx0 = int(start_t * sr)
        n = int(0.12 * sr)
        if idx0 >= len(sfx):
            return
        n = min(n, len(sfx) - idx0)
        noise = (np.random.rand(n).astype(np.float32) * 2 - 1) * np.exp(-np.linspace(0, 4, n))
        sfx[idx0:idx0+n] += noise * vol

    # Cue 1: Intro whoosh
    add_whoosh(0.1, 0.8, vol=0.10)
    # Cue 2: Synapse spark at 3.2s
    add_tone_sweep(3.2, 0.6, 800, 1400, vol=0.08)
    add_whoosh(3.4, 0.5, vol=0.06)
    # Cue 3: 3Blue1Brown gradient descent roll (12.0s to 17.5s)
    add_tone_sweep(12.2, 2.5, 450, 180, vol=0.09)
    add_click(17.8, vol=0.18) # ball settle click
    # Cue 4: Paper desk drop & tape snap (20.8s, 22.0s)
    add_paper_tape(20.8, vol=0.12)
    add_paper_tape(22.2, vol=0.10)
    # Cue 5: Apple morph spring & chime (28.8s)
    add_tone_sweep(28.8, 0.45, 300, 750, vol=0.10)
    add_click(29.4, vol=0.15)
    # Cue 6: Payoff sub impact (34.8s)
    add_tone_sweep(34.8, 0.9, 120, 50, vol=0.16)
    
    return sfx

def main():
    root = Path(__file__).resolve().parent
    wav_path = root / "narration.wav"
    
    with wave.open(str(wav_path), "rb") as wf:
        n_channels = wf.getnchannels()
        sr = wf.getframerate()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)
        voice = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        
    duration = n_frames / sr
    sfx = generate_sfx(duration, sr)
    
    # Mix: voice slightly prominent, sfx sitting nicely underneath
    mixed = voice * 0.95 + sfx * 0.70
    peak = np.max(np.abs(mixed))
    if peak > 0.95:
        mixed = mixed * (0.95 / peak)
        
    out_path = root / "audio_mix.wav"
    out_int16 = (mixed * 32767).astype(np.int16)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(out_int16.tobytes())
        
    print(f"Generated and mixed audio saved to {out_path} ({duration:.2f}s)")

if __name__ == "__main__":
    main()
