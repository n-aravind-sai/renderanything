"""Generate speech narration with Kokoro ONNX and word-level timestamps with Faster-Whisper."""
import json
import os
from pathlib import Path
import wave
import numpy as np
from kokoro_onnx import Kokoro
from faster_whisper import WhisperModel

SCRIPT_LINES = [
    "Deep inside enemy wire. Three hundred meters behind the front lines. A veteran soldier remains motionless in the mud.",
    "He watches the perimeter searchlight sweep past his boots every four minutes. A rookie panics. A veteran counts the seconds.",
    "Between guard rotations, there is a six-second blind spot. His pulse is steady at forty-eight beats per minute. He isn't trapped.",
    "He is waiting for the commander to unlock the radio tent. In darkness, patience isn't survival. It's the weapon."
]

FULL_TEXT = " ".join(SCRIPT_LINES)

def main():
    out_dir = Path(__file__).resolve().parent
    model_dir = Path(os.environ['LOCALAPPDATA']) / 'RenderAnything' / 'kokoro'
    
    print("Loading Kokoro model...")
    kokoro = Kokoro(str(model_dir / 'kokoro-v1.0.int8.onnx'), str(model_dir / 'voices-v1.0.bin'))
    
    print("Generating deliberate military narration...")
    all_audio = []
    sr = 24000
    # Add 0.4s opening silence for thunder/rain intro
    all_audio.append(np.zeros(int(sr * 0.4), dtype=np.float32))
    pause = np.zeros(int(sr * 0.45), dtype=np.float32)
    
    for line in SCRIPT_LINES:
        # speed 0.98 for calm, controlled, gravelly tension
        samples, sample_rate = kokoro.create(line, voice="am_michael", speed=0.98)
        all_audio.append(samples)
        all_audio.append(pause)
        
    combined_audio = np.concatenate(all_audio)
    duration = len(combined_audio) / sr
    
    # Clip and write 16-bit PCM WAV
    audio_int16 = (np.clip(combined_audio, -1.0, 1.0) * 32767).astype(np.int16)
    wav_path = out_dir / "narration.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(audio_int16.tobytes())
    print(f"Saved narration to {wav_path} ({duration:.2f}s)")
    
    print("Transcribing with Faster-Whisper for exact word timestamps...")
    num_samples_16k = int(len(combined_audio) * 16000 / sr)
    t_old = np.linspace(0, duration, len(combined_audio), endpoint=False)
    t_new = np.linspace(0, duration, num_samples_16k, endpoint=False)
    audio_16k = np.interp(t_new, t_old, combined_audio).astype(np.float32)
    
    # Use cached tiny.en or small.en snapshot
    whisper = WhisperModel("tiny.en", device="cpu", compute_type="int8")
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
    print("Audio generation complete!")

if __name__ == "__main__":
    main()
