"""Check recovery from the two saved episodes without starting any production stage."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import recover_episode as recovery


def read(path):
    return json.loads(path.read_bytes())


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.renders = recovery.ROOT / 'renders'
        scratch = TemporaryDirectory(dir=self.renders)
        self.addCleanup(scratch.cleanup)
        self.work = Path(scratch.name) / 'new episode'

    def restore(self, episode, frames):
        folder, tsx = recovery.SNAPSHOTS[episode]
        source = self.renders / 'previews' / folder
        original = (source / 'job.json').read_bytes()
        path = recovery.recover(episode, self.work)
        self.assertEqual(path, self.work / 'job.json')
        self.assertEqual((source / 'job.json').read_bytes(), original)
        job = read(path)
        for field in ('voice', 'beats', 'fps', 'aspect', 'raea', 'scene', 'output_mp4'):
            self.assertEqual(job[field], json.loads(original)[field])
        project = self.work / 'raea_project'
        for name in ('voice.wav', 'audio_master.wav', 'timing.json', 'words.json', 'captions.srt', tsx):
            self.assertEqual((self.work / name).read_bytes(), (source / name).read_bytes())
        self.assertEqual((project / 'compositions/Main.tsx').read_bytes(), (source / tsx).read_bytes())
        self.assertEqual((project / 'assets/audio_master.wav').read_bytes(), (source / 'audio_master.wav').read_bytes())
        self.assertEqual(read(project / 'compositions/data/timing.json')['frame_count'], frames)
        manifest = read(self.work / 'comfy_assets/manifest.json')
        self.assertEqual(set(manifest), {item['id'] for item in job['comfy_assets']})
        for item in manifest.values():
            plate = Path(item['path'])
            self.assertEqual(plate.parent, Path('comfy_assets'))
            self.assertEqual((self.work / plate).read_bytes(), (source / plate).read_bytes())
            self.assertEqual((project / 'assets/comfy' / plate.name).read_bytes(), (source / plate).read_bytes())
        for name in ('look-gate.json', 'picture-review.json', 'check_stills', 'stills-inputs.sha256',
                     'preview-inputs.sha256', 'raea_project/node_modules', 'glsl_assets', 'script-gate.json'):
            self.assertFalse((self.work / name).exists())
        self.assertFalse(list(self.work.rglob('*.mp4')))
        return job

    def test_chicago_keeps_the_original_take_separate(self):
        self.restore('chicago', 755)
        take = self.work / 'sound/original-take'
        for name in ('voice.wav', 'timing.json', 'words.json'):
            self.assertTrue((take / name).is_file())
        self.assertNotEqual(read(take / 'timing.json'), read(self.work / 'timing.json'))

    def test_helicopter_restores_local_inputs_and_both_clocks(self):
        job = self.restore('helicopter', 931)
        self.assertEqual(job['comfy_assets'][0]['input_path'], 'comfy_assets/alpine_sky_backdrop.png')
        manifest = read(self.work / 'comfy_assets/manifest.json')
        self.assertEqual(manifest['alpine_helipad_tex']['path'], 'comfy_assets/alpine_helipad_ground_tile.png')
        for cues in (job['sfx']['cues'], read(self.work / 'sound/kit-cues.json'),
                     read(self.work / 'sound/resolved-cues.json')):
            external = {cue['file'] for cue in cues if not cue.get('id')}
            self.assertEqual(external, {'sound/rotor_chop.wav', 'sound/turbine_winddown.wav'})
            self.assertTrue(all((self.work / name).is_file() for name in external))
        project = self.work / 'raea_project'
        self.assertEqual(read(project / 'compositions/data/camera-timing.json')['frame_count'], 723)
        parts = list((self.work / 'mech_parts').glob('*.glb'))
        self.assertEqual(len(parts), 7)
        for part in parts:
            self.assertEqual(part.read_bytes(), (project / 'assets/models' / part.name).read_bytes())

    def test_rejects_overwrite_traversal_and_nesting_in_either_snapshot(self):
        self.work.mkdir()
        with self.assertRaises(FileExistsError):
            recovery.recover('chicago', self.work)
        self.assertEqual(list(self.work.iterdir()), [])
        for target in (self.renders, self.renders.parent / 'outside', self.work / '..' / 'other',
                       *(self.renders / 'previews' / name / 'new' for name, _ in recovery.SNAPSHOTS.values())):
            with self.subTest(target=target), self.assertRaises(ValueError):
                recovery.recover('chicago', target)

    def test_missing_input_and_failed_copy_leave_no_partial_job(self):
        with patch.object(recovery, 'ROOT', self.work.parent), self.assertRaises(FileNotFoundError):
            recovery.recover('chicago', self.work.parent / 'renders' / 'missing')
        with patch.object(recovery.shutil, 'copyfile', side_effect=OSError('test failure')):
            with self.assertRaises(OSError):
                recovery.recover('helicopter', self.work)
        self.assertEqual(list(self.work.parent.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
