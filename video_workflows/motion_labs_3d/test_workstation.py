"""Test portable Motion LAB staging without a GPU, TTS, network or live approvals."""

from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check_setup
from pipeline import gpu_guard, raea_scene_gen
from pipeline.config import JobSpec, WORKSPACE_ROOT
from pipeline.raea_run import load_comfy_manifest, prepare
import recover_episode
import workstation


class PortableSetupTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory(dir=WORKSPACE_ROOT / 'renders', prefix='portable test ')
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.env = patch.dict(os.environ, {'LOCALAPPDATA': str(self.folder)})
        self.env.start()
        self.addCleanup(self.env.stop)
        for key in ('MOTION_LAB_PIPELINE_ROOT', 'FFMPEG_EXE', 'FFPROBE_EXE', 'RAEA_EXE'):
            os.environ.pop(key, None)

    def test_root_includes_bundled_modules_without_sibling_checkout(self):
        self.assertEqual(workstation.configure_environment(), Path(__file__).resolve().parent)
        self.assertEqual(WORKSPACE_ROOT, workstation.ROOT)
        self.assertEqual(Path(os.environ['RENDERANYTHING_ROOT']), WORKSPACE_ROOT)
        os.environ['MOTION_LAB_PIPELINE_ROOT'] = str(self.folder)
        self.assertEqual(workstation.configure_environment(), self.folder)

    def test_bad_ffmpeg_override_does_not_silently_select_a_different_binary(self):
        os.environ['FFMPEG_EXE'] = str(self.folder / 'missing/ffmpeg.exe')
        with self.assertRaisesRegex(ValueError, 'FFMPEG_EXE'):
            workstation.configure_environment()

    def test_guard_requires_gpu_reading(self):
        with patch.object(gpu_guard, 'sample_gpu', return_value=None):
            with self.assertRaisesRegex(RuntimeError, 'nvidia-smi'):
                with gpu_guard.gpu_slot():
                    self.fail('Unmonitored GPU work should never start')

    def test_moved_input_only_job_uses_no_comfy_server(self):
        # The source and work directories intentionally differ.
        base = self.folder / 'source'
        base.mkdir()
        job_file = base / 'job.json'
        job_file.write_text(json.dumps({
            'name': 'fixture', 'work_dir': '../prepared', 'beats': [{'narration': 'fixture'}],
            'comfy_assets': [{'id': 'wall', 'input_path': 'wall.png'}]
        }))
        (base / 'wall.png').write_bytes(b'local plate')
        job = JobSpec.from_file(job_file)
        with patch('pipeline.comfy_assets.managed_comfy_server') as server, \
                patch('pipeline.comfy_assets._run_probe_and_delight', side_effect=lambda p, *_: (p, None, None)):
            prepare(job, 'comfy')
            server.assert_not_called()
        disk = json.loads((job.work_dir / 'comfy_assets/manifest.json').read_bytes())
        self.assertEqual(disk['wall']['path'], 'comfy_assets/wall.png')
        new = self.folder / 'moved'
        job.work_dir.rename(new)
        job.work_dir = new
        path = Path(load_comfy_manifest(job)['wall']['path'])
        self.assertEqual(path.read_bytes(), b'local plate')
        path.unlink()
        with self.assertRaisesRegex(FileNotFoundError, 'asset manifest'):
            load_comfy_manifest(job)

    def test_new_job_checker_reports_missing_assets_models_and_telemetry_together(self):
        path = self.folder / 'job.json'
        path.write_text(json.dumps({
            'name': 'fixture', 'work_dir': '.', 'beats': [{'narration': 'fixture'}],
            'assets': [{'ts_module': 'missing.ts'}],
            'comfy_assets': [{'id': 'wall', 'checkpoint': 'required.safetensors', 'upscale': False}],
            'sfx': {'cues': [{'file': 'missing.wav'}]},
        }))
        os.environ['COMFYUI_DIR'] = str(self.folder)
        os.environ['KOKORO_DIR'] = str(self.folder)
        output = StringIO()
        with patch('shutil.which', return_value=sys.executable), \
                patch('pipeline.gpu_guard.sample_gpu', return_value=None), redirect_stdout(output):
            self.assertEqual(check_setup.check_setup(path), 1)
        for message in ('missing.ts', 'missing.wav', 'required.safetensors', 'KOKORO_DIR', 'NVIDIA'):
            self.assertIn(message, output.getvalue())
        self.assertFalse((self.folder / 'script-gate.json').exists())

    def test_both_recovered_manifests_stage_from_local_inputs(self):
        os.environ['KOKORO_DIR'] = os.environ['COMFYUI_DIR'] = str(self.folder / 'absent')
        os.environ['SFX_KIT_DIR'] = str(self.folder / 'absent')
        for episode in ('chicago', 'helicopter'):
            with self.subTest(episode=episode):
                work = self.folder / episode
                path = recover_episode.recover(episode, work)
                job = JobSpec.from_file(path)
                manifest = work / 'raea_project/compositions/data/scene_manifest.json'
                expected = json.loads(manifest.read_bytes())
                with patch('shutil.which', return_value=sys.executable), \
                        patch('pipeline.gpu_guard.sample_gpu', return_value=gpu_guard.GpuSample('test', 10, 4096, 30)), \
                        redirect_stdout(StringIO()):
                    self.assertEqual(check_setup.check_setup(path, revision=True), 0)
                with patch.object(raea_scene_gen, '_ensure_raea_packages'):
                    prepare(job, 'scene')
                self.assertEqual(json.loads(manifest.read_bytes()), expected)
                self.assertFalse((work / 'look-gate.json').exists())
                self.assertFalse((work / 'picture-review.json').exists())
                (work / 'comfy_assets/manifest.json').unlink()
                with self.assertRaisesRegex(FileNotFoundError, 'recover'):
                    load_comfy_manifest(job)

    def test_scoped_dependencies_use_the_existing_raea_lock(self):
        (self.folder / 'raea.lock').write_text('{}')
        (self.folder / 'package.json').write_text(json.dumps({'dependencies': {'@scope/pkg': '1.2.3'}}))
        with patch.object(raea_scene_gen, 'find_raea', return_value='raea'), patch('subprocess.run') as run:
            raea_scene_gen._ensure_raea_packages(self.folder, ['@scope/pkg@1.2.3'])
            run.assert_called_once_with(['raea', 'install'], cwd=self.folder, check=True)


if __name__ == '__main__':
    unittest.main()
