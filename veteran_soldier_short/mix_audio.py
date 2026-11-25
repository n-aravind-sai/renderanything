"""Synthesize tactical military Foley soundscape and mix with Kokoro narration."""
import json
import math
from pathlib import Path
import wave
import numpy as np

def generate_tactical_sfx(duration_s, sr=24000):
    n_total = int(duration_s * sr)
    sfx = np.zeros(n_total, dtype=np.float32)
    t_axis = np.linspace(0, duration_s, n_total, endpoint=False)
    
    # 1. Rain ambience: gentle continuous filtered noise
    np.random.seed(42)
    noise = np.random.randn(n_total).astype(np.float32)
    # Simple lowpass moving average
    kernel_size = 8
    kernel = np.ones(kernel_size) / kernel_size
    rain = np.convolve(noise, kernel, mode='same') * 0.045
    sfx += rain

    def add_thunder(start_t, dur_t=3.0, vol=0.22):
        idx0 = int(start_t * sr)
        n = int(dur_t * sr)
        if idx0 >= len(sfx) or n <= 0:
            return
        n = min(n, len(sfx) - idx0)
        t = np.linspace(0, dur_t, n, endpoint=False)
        # Low frequency rumble
        freq = 45.0 + np.sin(t * 3.0) * 15.0
        phase = 2 * np.pi * np.cumsum(freq) / sr
        env = (t / 0.4) * np.exp(-t * 0.9)
        env = np.clip(env, 0, 1.0) * np.exp(-t * 0.7)
        rumble = (np.sin(phase) + 0.3 * np.sin(phase * 1.5)) * env * vol
        sfx[idx0:idx0+n] += rumble.astype(np.float32)

    def add_heartbeat(start_t, vol=0.18):
        # Double thump: lub (at 0s), dub (at 0.12s)
        for offset, f, v in [(0.0, 52.0, vol), (0.13, 44.0, vol * 0.75)]:
            idx0 = int((start_t + offset) * sr)
            n = int(0.18 * sr)
            if idx0 >= len(sfx) or n <= 0:
                continue
            n = min(n, len(sfx) - idx0)
            t = np.linspace(0, 0.18, n, endpoint=False)
            tone = np.sin(2 * np.pi * f * t) * np.exp(-t * 22.0)
            sfx[idx0:idx0+n] += (tone * v).astype(np.float32)

    def add_searchlight_sweep(start_t, dur_t=4.5, vol=0.08):
        idx0 = int(start_t * sr)
        n = int(dur_t * sr)
        if idx0 >= len(sfx):
            return
        n = min(n, len(sfx) - idx0)
        t = np.linspace(0, dur_t, n, endpoint=False)
        hum = (np.sin(2 * np.pi * 60 * t) + 0.4 * np.sin(2 * np.pi * 120 * t))
        env = np.sin(np.pi * (t / dur_t)) ** 2
        sfx[idx0:idx0+n] += (hum * env * vol).astype(np.float32)

    def add_tactical_click(start_t, vol=0.25):
        idx0 = int(start_t * sr)
        n = int(0.08 * sr)
        if idx0 >= len(sfx):
            return
        n = min(n, len(sfx) - idx0)
        t = np.linspace(0, 0.08, n, endpoint=False)
        click = np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 140) + np.sin(2 * np.pi * 850 * t) * np.exp(-t * 80)
        sfx[idx0:idx0+n] += (click * vol).astype(np.float32)

    def add_radio_squawk(start_t, vol=0.07):
        idx0 = int(start_t * sr)
        n = int(0.25 * sr)
        if idx0 >= len(sfx):
            return
        n = min(n, len(sfx) - idx0)
        t = np.linspace(0, 0.25, n, endpoint=False)
        chirp = np.sin(2 * np.pi * (900 + 400 * np.sin(t * 30)) * t) * np.exp(-t * 12)
        sfx[idx0:idx0+n] += (chirp * vol).astype(np.float32)

    # Place tactical sound events
    add_thunder(0.2, dur_t=4.0, vol=0.25)
    add_radio_squawk(4.2, vol=0.06)
    
    # Heartbeat rhythm (every 1.25s = 48 BPM) from 5s to 24s
    for beat_time in np.arange(5.0, 25.0, 1.25):
        # Slightly louder when searchlight is closest (at ~9-12s)
        dist = abs(beat_time - 10.5)
        b_vol = 0.20 if dist < 3.0 else 0.14
        add_heartbeat(beat_time, vol=b_vol)

    add_searchlight_sweep(6.5, dur_t=5.0, vol=0.10)
    add_thunder(18.5, dur_t=3.5, vol=0.18)
    add_radio_squawk(21.0, vol=0.07)
    
    # Final tactical weapon arm / blade click at 27.2s
    add_tactical_click(27.4, vol=0.28)
    
    return sfx

def main():
    root = Path(__file__).resolve().parent
    wav_path = root / "narration.wav"
    
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)
        voice = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        
    duration = n_frames / sr
    sfx = generate_tactical_sfx(duration, sr)
    
    # Mix voice clear on top with rich atmospheric soundscape
    mixed = voice * 0.95 + sfx * 0.85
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
        
    print(f"Tactical sound design mix saved to {out_path} ({duration:.2f}s)")

if __name__ == "__main__":
    main()
