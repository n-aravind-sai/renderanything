"""Exercise Motion LAB timing and review boundaries without a renderer or an episode."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import look_gate
import three_pipeline as runner
from script_gate import production_findings


SHORT = SimpleNamespace(aspect='9:16', width=1080, height=1920, fps=30)


class TimingTests(unittest.TestCase):
    def test_short_includes_exactly_three_minutes(self):
        clock = {'fps': 30, 'frame_count': 5400}
        self.assertEqual(runner.validate_timing(SHORT, clock), 5400)
        self.assertEqual(runner.validate_timing(SHORT, dict(clock, duration=180)), 5400)

    def test_check_both_frame_count_and_duration_before_rounding(self):
        for count, duration in ((5401, 180), (5400, 180.001)):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, '180 seconds'):
                runner.validate_timing(SHORT, {'fps': 30, 'frame_count': count, 'duration': duration})

    def test_landscape_is_not_a_short(self):
        landscape = SimpleNamespace(aspect='16:9', fps=30)
        clock = {'fps': 30, 'frame_count': 7200, 'duration': 240}
        self.assertEqual(runner.validate_timing(landscape, clock), 7200)

    def test_recording_can_end_between_frames(self):
        clock = {'fps': 30, 'frame_count': 755, 'duration': 25.15138}
        self.assertEqual(runner.validate_timing(SHORT, clock), 755)

    def test_invalid_clock_fails_before_render(self):
        clock = {'fps': 30, 'frame_count': 30}
        for change in ({'fps': 24}, {'frame_count': 0}, {'frame_count': True},
                       {'frame_count': 30.5}, {'duration': None}, {'duration': True},
                       {'duration': 'nan'}, {'duration': 'inf'}, {'duration': 1.04}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                runner.validate_timing(SHORT, {**clock, **change})

    def test_encoded_file_limit_applies_even_when_both_streams_fit(self):
        video = dict(codec_type='video', codec_name='h264', width=1080, height=1920,
                     avg_frame_rate='30/1', nb_frames='5400', duration='180', start_time='0')
        audio = dict(codec_type='audio', codec_name='aac', channels=2, sample_rate='48000',
                     duration='180', start_time='0')
        metadata = {'streams': [video, audio], 'format': {'duration': '180.001'}}
        with patch.object(runner, 'probe', return_value=metadata), patch.object(runner.subprocess, 'run') as decode:
            with self.assertRaisesRegex(ValueError, '180 seconds'):
                runner.verify(Path('candidate.mp4'), SHORT, 5400)
            decode.assert_not_called()


class WorkflowTests(unittest.TestCase):
    def test_documented_voice_passes_preflight(self):
        guide = runner.ROOT / 'docs' / 'the-motion-lab-raea-production-workflow.md'
        example = guide.read_text(encoding='utf-8').split('```json', 1)[1].split('```', 1)[0]
        self.assertEqual(production_findings(json.loads(example)), [])

    def test_still_sampling_does_not_require_seven_beats(self):
        for n in (3, 12):
            beats = [dict(start_frame=i * 30, end_frame=i * 30 + 29) for i in range(n)]
            frames = runner.sample_beat_frames({'beats': beats}, n * 30)
            self.assertLessEqual(len(frames), 7)
            self.assertEqual(frames, sorted(set(frames)))
            self.assertEqual((frames[0], frames[-1]), (15, n * 30 - 2))

    def test_only_fresh_stills_enter_the_next_review(self):
        with TemporaryDirectory() as folder:
            work = Path(folder)
            previous = runner.prepare_stills_dir(work)
            (previous / 'detail').mkdir()
            (previous / 'detail' / 'old.png').write_bytes(b'old image')
            current = runner.prepare_stills_dir(work)
            with self.assertRaisesRegex(ValueError, 'No rendered still'):
                look_gate.record_stills_inputs(work, 'scene')
            (current / 'new.png').write_bytes(b'new image')
            self.assertEqual(list(look_gate.record_stills_inputs(work, 'scene')), ['new.png'])
            self.assertEqual(next(work.rglob('old.png')).read_bytes(), b'old image')


if __name__ == '__main__':
    unittest.main()
