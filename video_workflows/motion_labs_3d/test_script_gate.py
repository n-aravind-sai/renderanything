import unittest
from copy import deepcopy

from script_gate import ROOT, audit_script_and_job, production_findings


FINAL_VOICE = {
    "engine": "kokoro",
    "name": "motionlab_bru",
    "speed": 1.22,
    "continuous": True,
    "continuous_split_hook": False,
    "eq": "crisp",
    "tighten": {"gap_sec": 0.11, "tail_sec": 0.06, "min_run_sec": 0.22},
}


class ProductionGateTests(unittest.TestCase):
    def setUp(self):
        self.job = {"aspect": "9:16", "voice": deepcopy(FINAL_VOICE)}
        self.job_path = ROOT / "renders" / "previews" / "gate-test" / "job.json"

    def test_rejects_reference_library_glb_paths(self):
        stock_glb = ROOT / "assets" / "models" / "stock.glb"
        cases = (
            (str(stock_glb), self.job_path),
            (r"..\..\..\assets\models\stock.glb", self.job_path),
            ("models/stock.glb", ROOT / "assets" / "job.json"),
        )
        for glb_path, job_path in cases:
            with self.subTest(glb_path=glb_path):
                self.job["assets"] = [{"id": "witness", "glb_path": glb_path}]
                findings = production_findings(self.job, job_path=job_path)
                self.assertIn(("raw-library-asset-import", "error"), {
                    (finding["code"], finding["level"]) for finding in findings
                })

    def test_accepts_bespoke_glb_and_finalized_voice(self):
        self.job["assets"] = [{"id": "witness", "glb_path": "assets/models/witness.glb"}]
        self.assertEqual(production_findings(self.job, job_path=self.job_path), [])

    def test_rejects_each_noncompliant_voice_setting_for_new_shorts(self):
        overrides = (
            ("engine", "edge_tts"),
            ("name", "af_heart"),
            ("speed", 1.0),
            ("continuous", False),
            ("continuous_split_hook", True),
            ("phrase_groups", [[0], [1]]),
            ("eq", "raw"),
            ("tighten", {**FINAL_VOICE["tighten"], "gap_sec": 0.15}),
            ("tighten", {**FINAL_VOICE["tighten"], "tail_sec": 0.1}),
            ("tighten", {**FINAL_VOICE["tighten"], "min_run_sec": 0.2}),
        )
        for setting, value in overrides:
            with self.subTest(setting=setting, value=value):
                self.job["voice"] = {**FINAL_VOICE, setting: value}
                findings = production_findings(self.job, job_path=self.job_path)
                self.assertIn(("short-voice-preset", "error"), {
                    (finding["code"], finding["level"]) for finding in findings
                })

    def test_default_portrait_uses_same_preset_requirement(self):
        report = audit_script_and_job({"captions": {"words_per_cue": 3}})
        self.assertIn("short-voice-preset", {finding["code"] for finding in report["findings"]})
        self.assertGreater(report["errors"], 0)

    def test_landscape_and_approved_revision_keep_existing_voice(self):
        existing_voice = {"engine": "chatterbox", "speed": 0.86}
        self.job["voice"] = existing_voice
        self.assertEqual(production_findings(self.job, job_path=self.job_path, revision=True), [])
        self.job["aspect"] = "16:9"
        self.assertEqual(production_findings(self.job, job_path=self.job_path), [])


if __name__ == "__main__":
    unittest.main()
