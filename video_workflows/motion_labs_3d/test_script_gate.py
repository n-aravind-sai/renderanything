import unittest
from copy import deepcopy
from unittest.mock import patch

from script_gate import ROOT, SHORT_MAX_SECONDS, audit_script_and_job, production_findings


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


class PlanningTests(unittest.TestCase):
    def setUp(self):
        # Keep tests independent of the optional YouTube skill and its scoring weights.
        scorer = patch("script_gate._load_hookscore")
        self.hookscore = scorer.start().return_value
        self.addCleanup(scorer.stop)
        self.hookscore.score.return_value = (
            dict.fromkeys(("STAKES", "ADDRESS", "CURIOSITY", "SPECIFICITY", "BREVITY"), 10),
            10, "Unclassified", [],
        )
        self.hookscore.band.return_value = "WEAK"
        self.job = {
            "voice": deepcopy(FINAL_VOICE),
            "beats": [
                {"id": "opening", "narration": "Your glass floor shatters. Why aren't you falling?"},
                {"id": "reveal", "narration": "Follow the bolts."},
            ],
            "pinned_comment": "Where do you think the floor is supported?",
            "sfx": {"cues": [{"id": f"cue-{i}"} for i in range(4)]},
        }

    def test_continuous_estimate_ignores_beat_padding_and_counts_lead_and_tail_once(self):
        self.job["voice"].update(lead_silence_sec=0.08, tail_pad_sec=0.14)
        self.job["beats"][0].update(pad_after_sec=0.35, min_sec=20)
        self.job["beats"][1]["pad_after_sec"] = 0.12
        report = audit_script_and_job(self.job)
        self.assertEqual(report["timing_mode"], "continuous")
        self.assertEqual(report["estimated_duration_sec"], round(11 * 60 / (132 * 1.22) + 0.22, 2))
        self.assertEqual(report["errors"], 0)
        self.assertIn("ignored-beat-padding", {f["code"] for f in report["findings"]})

    def test_single_beat_and_silent_proof_use_individual_synthesis(self):
        self.job["beats"] = [self.job["beats"][0]]
        self.job["beats"][0]["min_sec"] = 4.0
        report = audit_script_and_job(self.job)
        self.assertEqual(report["timing_mode"], "per-beat")
        self.assertEqual(report["estimated_duration_sec"], 4.37)
        self.job["beats"].append({"id": "proof", "narration": "", "min_sec": 2.0})
        for gap in (0.1, 0.15, 0.30, 0.35, 0.40, 1.20):
            with self.subTest(gap=gap):
                self.job["beats"][1]["pad_after_sec"] = gap
                report = audit_script_and_job(self.job)
                self.assertEqual(report["estimated_duration_sec"], round(4.37 + 2 + gap, 2))
                self.assertEqual(report["errors"], 0)
                codes = {f["code"] for f in report["findings"]}
                self.assertEqual("wide-interbeat-gaps" in codes, gap > 0.40)

    def test_estimated_runtime_and_long_spoken_beats_are_advisory(self):
        self.job["beats"][0]["narration"] = "Why does your glass floor crack " + "under you " * 14 + "?"
        for words in (145, 500):
            with self.subTest(words=words):
                self.job["beats"][1]["narration"] = "word " * words
                report = audit_script_and_job(self.job)
                self.assertGreater(report["estimated_duration_sec"], 58)
                self.assertEqual(report["estimated_duration_sec"] > SHORT_MAX_SECONDS, words == 500)
                self.assertEqual(report["errors"], 0)
                warnings = {f["code"] for f in report["findings"] if f["level"] == "warn"}
                self.assertTrue({"long-hook", "long-beat", "weak-hook-score"} <= warnings)
                self.assertIn("long-short-duration" if words == 500 else "borderline-short-duration", warnings)

    def test_advisory_pacing_keeps_required_checks(self):
        self.job["title"] = "How Glass Works #Shorts"
        self.job["beats"][0]["narration"] = "This is a glass floor."
        self.job["captions"] = {"words_per_cue": 2}
        self.job["voice"]["speed"] = 0.8
        report = audit_script_and_job(self.job)
        errors = {f["code"] for f in report["findings"] if f["level"] == "error"}
        self.assertEqual(errors, {
            "hashtag-in-title", "definition-first-hook", "short-caption-dwell", "short-voice-preset"
        })
        self.assertIn("narration-pace", {f["code"] for f in report["findings"] if f["level"] == "warn"})

    def test_long_form_and_revisions_do_not_inherit_short_pacing(self):
        self.job["beats"][0]["narration"] = "This is a long chapter. " * 140
        self.job["voice"] = {"engine": "chatterbox", "speed": 0.73}
        self.job["captions"] = {"words_per_cue": 2}
        for aspect, revision in (("16:9", False), ("9:16", True)):
            with self.subTest(aspect=aspect, revision=revision):
                self.job["aspect"] = aspect
                report = audit_script_and_job(self.job, revision=revision)
                self.assertGreater(report["estimated_duration_sec"], SHORT_MAX_SECONDS)
                self.assertEqual(report["findings"], [])
                self.assertIsNone(report["hookscore"])

    def test_legacy_chatterbox_uses_its_saved_engine_defaults(self):
        self.job["voice"] = {"engine": "chatterbox"}
        report = audit_script_and_job(self.job, revision=True)
        self.assertEqual(report["timing_mode"], "continuous")
        self.assertEqual(report["estimated_duration_sec"], round(11 * 60 / (195 * 0.86) + 0.37, 2))

    def test_legacy_phrase_padding_only_applies_at_phrase_boundaries(self):
        self.job["beats"].append({"narration": "Watch."})
        for beat, gap in zip(self.job["beats"], (0.10, 0.35, 1.0)):
            beat["pad_after_sec"] = gap
        for options, expected in (({"continuous_split_hook": True}, 0.10), ({"phrase_groups": [[0, 1], [2]]}, 0.35)):
            with self.subTest(options=options):
                self.job["voice"] = {**FINAL_VOICE, **options}
                report = audit_script_and_job(self.job, revision=True)
                self.assertEqual(report["estimated_duration_sec"], round(12 * 60 / (132 * 1.22) + 0.37 + expected, 2))

    def test_bad_phrase_override_preserves_voice_error(self):
        self.job["voice"]["phrase_groups"] = [[20], [1]]
        report = audit_script_and_job(self.job)
        self.assertIn("short-voice-preset", {f["code"] for f in report["findings"] if f["level"] == "error"})

    def test_approved_recording_ignores_synthesis_pauses(self):
        self.job["voice"] = {"engine": "wav", "wav_path": "existing-take.wav"}
        before = audit_script_and_job(self.job, revision=True)
        self.job["beats"][0].update(pad_after_sec=1.0, min_sec=20)
        self.job["voice"].update(lead_silence_sec=2.0, tail_pad_sec=3.0)
        after = audit_script_and_job(self.job, revision=True)
        self.assertEqual(after["timing_mode"], "recording")
        self.assertEqual(after["findings"], [])
        self.assertEqual(before["estimated_duration_sec"], after["estimated_duration_sec"])


if __name__ == "__main__":
    unittest.main()
