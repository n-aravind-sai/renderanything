"""Generate speech narration with Kokoro ONNX and word-level timestamps with Faster-Whisper."""
import json
import os
from pathlib import Path
import wave
import numpy as np
from kokoro_onnx import Kokoro
from faster_whisper import WhisperModel

SCRIPT_LINES = [
    "How does an AI actually learn from its mistakes?",
    "It starts with random connections. Trillions of synthetic synapses firing numbers through layers of virtual neurons.",
    "To fix errors, it maps them onto a 3D loss landscape. Calculus calculates the slope, rolling weights downhill along the steepest gradient.",
    "With every epoch, the error drops. The evidence proves it: millions of tiny adjustments converge on the optimal answer.",
    "Until finally, chaotic noise seamlessly locks into clear understanding. That is backpropagation."
]

FULL_TEXT = " ".join(SCRIPT_LINES)

def main():
    out_dir = Path(__file__).resolve().parent
    model_dir = Path(os.environ['LOCALAPPDATA']) / 'RenderAnything' / 'kokoro'
    
    print("Loading Kokoro model...")
    kokoro = Kokoro(str(model_dir / 'kokoro-v1.0.int8.onnx'), str(model_dir / 'voices-v1.0.bin'))
    
    print("Generating speech audio...")
    # Generate line by line with natural pauses
    all_audio = []
    sr = 24000
    pause = np.zeros(int(sr * 0.35), dtype=np.float32) # 350ms pause between sentences
    
    for line in SCRIPT_LINES:
        samples, sample_rate = kokoro.create(line, voice="am_michael", speed=1.05)
        all_audio.append(samples)
        all_audio.append(pause)
        
    combined_audio = np.concatenate(all_audio)
    # Clip and convert to 16-bit PCM
    audio_int16 = (np.clip(combined_audio, -1.0, 1.0) * 32767).astype(np.int16)
    wav_path = out_dir / "narration.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(audio_int16.tobytes())
    duration = len(combined_audio) / sr
    print(f"Saved narration to {wav_path} ({duration:.2f}s)")
    
    print("Transcribing with Faster-Whisper for exact word timestamps...")
    # Resample from 24kHz to 16kHz for whisper using numpy interpolation
    num_samples_16k = int(len(combined_audio) * 16000 / sr)
    t_old = np.linspace(0, duration, len(combined_audio), endpoint=False)
    t_new = np.linspace(0, duration, num_samples_16k, endpoint=False)
    audio_16k = np.interp(t_new, t_old, combined_audio).astype(np.float32)

    whisper = WhisperModel("small.en", device="cpu", compute_type="int8")
    segments, info = whisper.transcribe(audio_16k, word_timestamps=True)
    
    words_data = []
    for segment in segments:
        for word in segment.words:
            clean_word = word.word.strip().upper()
            if clean_word:
                words_data.append({
                    "word": clean_word,
                    "start": round(word.start, 3),
                    "end": round(word.end, 3),
                    "probability": round(word.probability, 3)
                })
                
    json_path = out_dir / "words.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "duration": round(duration, 3),
            "sample_rate": sr,
            "text": FULL_TEXT,
            "words": words_data
        }, f, indent=2)
        
    print(f"Saved {len(words_data)} word timestamps to {json_path}")
    print("Done!")

if __name__ == "__main__":
    main()
