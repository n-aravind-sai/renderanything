"""Isolated GPU worker for Resemble AI Chatterbox TTS synthesis."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import soundfile as sf
import torch


def _set_seed(seed: int | None) -> None:
    if seed is None:
        return
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--response", type=Path, required=True)
    args = parser.parse_args()

    req = json.loads(args.request.read_text(encoding="utf-8"))
    texts = [str(t).strip() for t in req["texts"]]
    out_dir = Path(req["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    exaggeration = float(req.get("exaggeration", 0.56))
    cfg_weight = float(req.get("cfg_weight", 0.56))
    temperature = float(req.get("temperature", 0.76))
    repetition_penalty = float(req.get("repetition_penalty", 1.2))
    prompt_raw = req.get("audio_prompt_path")
    prompt_path = str(Path(prompt_raw).resolve()) if prompt_raw and Path(prompt_raw).is_file() else None
    base_seed = req.get("seed")

    from chatterbox.tts import ChatterboxTTS

    model = ChatterboxTTS.from_pretrained(device=device)
    if prompt_path:
        model.prepare_conditionals(prompt_path, exaggeration=exaggeration)

    wav_paths: list[str] = []
    for idx, txt in enumerate(texts):
        if base_seed is not None:
            _set_seed(int(base_seed))
        wav = model.generate(
            txt,
            audio_prompt_path=None,
            exaggeration=exaggeration,
            cfg_weight=cfg_weight,
            temperature=temperature,
            repetition_penalty=repetition_penalty,
        )
        pcm = wav.squeeze(0).detach().cpu().numpy()
        out_wav = out_dir / f"phrase_{idx}.wav"
        sf.write(str(out_wav), pcm, int(model.sr), subtype="PCM_16")
        wav_paths.append(str(out_wav))

    args.response.write_text(json.dumps({"wavs": wav_paths, "sr": int(model.sr), "device": device}), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
