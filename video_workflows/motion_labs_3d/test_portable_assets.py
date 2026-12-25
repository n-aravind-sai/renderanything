"""Exercise local assets without rendering, downloading files or touching episode data."""

import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

import numpy as np

import channel_audio as audio
import foley_fetch
import glsl_raea_baker as shaders


class PortableAssetsTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="portable assets ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_aircraft_panels_use_bundled_sources(self):
        self.assertEqual(shaders.GLSL_STUDIES, Path(__file__).resolve().parent / "third_party" / "glsl-studies")
        fragment = shaders._build_panels_fragment_shader()
        self.assertIn("float hash11(", fragment)
        self.assertIn("vec2 wcell = mod(cell, 2.0);", fragment)
        self.assertIn("Panels p = panels(uv, s);", fragment)

    def test_file_only_mix_uses_job_directory_without_kit(self):
        job = self.root / "job folder"
        source = job / "sound" / "tap.wav"
        source.parent.mkdir(parents=True)
        source.touch()
        work = self.root / "separate work folder"
        cue = {"file": "sound/tap.wav", "seconds": 0.1, "gain_db": 0}
        with (
            patch.dict(os.environ, SFX_KIT_DIR=str(self.root / "missing kit")),
            patch.object(audio, "_read_external_sample", return_value=np.full(10, 0.2)) as decode,
            patch.object(audio, "write_wav"),
            patch.object(audio, "separate_mix"),
            patch.object(audio, "master"),
        ):
            audio.build_mix(job / "voice.wav", [cue], 0.2, work, base_dir=job, crisp=False)
        decode.assert_called_once_with(source)
        placed = json.loads((work / "kit-cues.json").read_text(encoding="utf-8"))
        self.assertEqual(placed[0]["file"], "sound/tap.wav")

    def test_legacy_mix_still_resolves_files_from_work_parent(self):
        sample = self.root / "tap.wav"
        sample.touch()
        cue = {"file": sample.name, "seconds": 0.1, "gain_db": 0}
        with (
            patch.object(audio, "_read_external_sample", return_value=np.full(10, 0.2)) as decode,
            patch.object(audio, "write_wav"),
            patch.object(audio, "separate_mix"),
            patch.object(audio, "master"),
        ):
            audio.build_mix(self.root / "voice.wav", [cue], 0.2, self.root / "sound", crisp=False)
        decode.assert_called_once_with(sample)

    def test_custom_kit_supplies_both_catalogue_and_pcm(self):
        root = self.root / "other kit"
        sound = {"id": "tap", "file": "sounds/mechanical/tap.wav", "sync": {"at": 0.02}}
        wav = root / sound["file"]
        wav.parent.mkdir(parents=True)
        (root / "sounds.json").write_text(json.dumps({"sounds": [sound]}), encoding="utf-8")
        with wave.open(str(wav), "wb") as f:
            f.setparams((1, 3, audio.RATE, 0, "NONE", "not compressed"))
            f.writeframes((1 << 21).to_bytes(3, "little") * 24)
        cue = {"id": "tap", "seconds": 0.10, "gain_db": 0}
        with patch.dict(os.environ, SFX_KIT_DIR=str(root)):
            stem, placed = audio.mix_kit_cues([cue], audio.RATE)
        self.assertEqual(placed[0]["start"], 0.08)
        self.assertEqual(placed[0]["file"], sound["file"])
        self.assertEqual(np.flatnonzero(stem[:, 0])[0], round(audio.RATE * 0.08))

    def test_kit_id_without_catalogue_explains_setup(self):
        with patch.dict(os.environ, SFX_KIT_DIR=str(self.root)), self.assertRaisesRegex(
            FileNotFoundError, "git submodule update --init -- sfx-kit.*SFX_KIT_DIR"
        ):
            audio.mix_kit_cues([{"id": "tap", "seconds": 0.1, "gain_db": 0}], audio.RATE)

    def test_optional_foley_helper_honors_checkout_override(self):
        helper = self.root / "assets" / "scripts" / "sfx-source.py"
        with patch.dict(os.environ, VIDEO_SHOTCRAFT_ROOT=str(self.root)), patch.object(
            foley_fetch.subprocess, "run"
        ) as run:
            with self.assertRaisesRegex(FileNotFoundError, "VIDEO_SHOTCRAFT_ROOT"):
                foley_fetch.main(["--help"])
            run.assert_not_called()
            helper.parent.mkdir(parents=True)
            helper.touch()
            run.return_value.returncode = 0
            self.assertEqual(foley_fetch.main(["--help"]), 0)
            run.assert_called_once_with([sys.executable, "-I", str(helper), "--help"])


if __name__ == "__main__":
    unittest.main()
