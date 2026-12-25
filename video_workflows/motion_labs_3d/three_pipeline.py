"""Run the Motion LAB ComfyUI, Three.js, and Raea production stages."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from look_gate import STILLS_DIR, clear_look_gate, record_stills_inputs, require_look_gate
from picture_review import PREVIEW_INPUTS, clear_preview_inputs, record_preview_inputs, require_picture_review
from process_monitor import watch_managed_process
from script_gate import SHORT_MAX_SECONDS, audit_script_and_job, production_findings


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PIPELINE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'video_workflows'))

PREP_STAGES = ('voice', 'comfy', 'assets', 'scene')
TIMING_FILES = ('timing.json', 'words.json', 'captions.srt', 'audio_master.wav')
MUTED = 'motion-proof-muted.mp4'
TIMED = 'motion-proof-with-sound.mp4'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def validate_timing(job, timing):
    """Use the locked frame clock, never an estimated reading time, for eligibility."""
    count = timing.get('frame_count')
    if type(count) is not int or count < 1 or timing.get('fps') != job.fps:
        raise ValueError('Expected a positive integer frame_count at the delivery frame rate.')
    raw_duration = timing.get('duration', count / job.fps)
    if isinstance(raw_duration, bool) or raw_duration is None:
        raise ValueError('A supplied duration must be a number of seconds.')
    duration = float(raw_duration)
    if not math.isfinite(duration) or duration <= 0 or abs(duration - count / job.fps) > 1 / job.fps + 0.0001:
        raise ValueError('Timing duration must match the locked frame count within one frame.')
    if job.aspect == '9:16' and (count > SHORT_MAX_SECONDS * job.fps or duration > SHORT_MAX_SECONDS):
        raise ValueError(f'The Short exceeds {SHORT_MAX_SECONDS} seconds. '
                         'Resolve the timing and any required approvals before continuing.')
    return count


def fingerprint(project, job_path):
    paths = [project / name for name in ('package.json', 'raea.lock', 'brief.ts', 'tsconfig.json')]
    for name in ('compositions', 'components', 'assets'):
        paths.extend(sorted((project / name).rglob('*')))
    digest = hashlib.sha256(job_path.read_bytes())
    for path in paths:
        if path.is_file():
            digest.update(str(path.relative_to(project)).encode())
            with path.open('rb') as stream:
                digest.update(hashlib.file_digest(stream, 'sha256').digest())
    return digest.hexdigest()


def _glsl_config(job_raw):
    """Return normalized GLSL PBR asset baking config, default-enabled unless opted out."""
    has_top = 'glsl_assets' in job_raw
    raea_cfg = job_raw.get('raea') or {}
    has_raea = 'glsl_assets' in raea_cfg
    if not has_top and not has_raea:
        return {'names': None, 'size': 1024, 'write_sheet': True}

    cfg = job_raw['glsl_assets'] if has_top else raea_cfg['glsl_assets']
    if cfg is False:
        return None
    if isinstance(cfg, dict):
        if cfg.get('enabled') is False:
            return None
        return {
            'names': cfg.get('names') or cfg.get('presets'),
            'size': int(cfg.get('size', 1024)),
            'write_sheet': bool(cfg.get('write_sheet', True)),
        }
    if isinstance(cfg, (list, tuple)) and len(cfg) == 0:
        return None
    return {
        'names': None if cfg in (None, True) else cfg,
        'size': 1024,
        'write_sheet': True,
    }


def _prepare_glsl_assets(job_raw, work, force=False):
    """Bake seamless glsl-studies PBR texture sets into work/glsl_assets when configured."""
    cfg = _glsl_config(job_raw)
    if not cfg:
        return None
    import glsl_raea_baker

    out_dir = work / 'glsl_assets'
    manifest_path = out_dir / 'manifest.json'
    names = glsl_raea_baker.resolve_preset_names(cfg['names'])
    if not force and manifest_path.is_file():
        try:
            existing = read_json(manifest_path)
            if (
                int(existing.get('size', 0)) == cfg['size']
                and list((existing.get('presets') or {}).keys()) == names
                and all(
                    (out_dir / f'{preset}_{suf}.png').is_file()
                    for preset in names
                    for suf in ('albedo', 'normal', 'roughness')
                )
            ):
                return out_dir
        except (ValueError, OSError):
            pass

    return glsl_raea_baker.bake_raea_pbr(
        out_dir,
        size=cfg['size'],
        names=names,
        write_sheet=cfg['write_sheet'],
    )


def _stage_glsl_assets(work, project):
    """Copy baked GLSL PBR maps into raea_project/assets/glsl and emit components/glslPbr.ts."""
    src_dir = work / 'glsl_assets'
    if not src_dir.is_dir():
        return
    pngs = sorted(src_dir.glob('*.png'))
    if not pngs:
        return
    import glsl_raea_baker

    dst_dir = project / 'assets' / 'glsl'
    dst_dir.mkdir(parents=True, exist_ok=True)
    for png in pngs:
        shutil.copy2(png, dst_dir / png.name)
    manifest = src_dir / 'manifest.json'
    if manifest.is_file():
        shutil.copy2(manifest, dst_dir / 'manifest.json')
    comp_dir = project / 'components'
    comp_dir.mkdir(parents=True, exist_ok=True)
    (comp_dir / 'glslPbr.ts').write_text(glsl_raea_baker.build_glsl_pbr_ts(), encoding='utf-8')


def run_raea_guarded(raea, project, options, safety_dir, log_path, output_path=None):
    """Run a Raea CLI command under GPU thermal/VRAM and stall protection."""
    from pipeline.gpu_guard import gpu_slot, watch_process_gpu

    command = [raea, *options]
    with gpu_slot() as initial, log_path.open('w', encoding='utf-8') as log:
        with subprocess.Popen(command, cwd=project, stdout=log, stderr=subprocess.STDOUT) as process:
            with (
                watch_process_gpu(process, safety_dir, initial) as gpu,
                watch_managed_process(
                    process,
                    safety_dir,
                    log_path=log_path,
                    output_path=output_path,
                ) as stall,
            ):
                try:
                    status = process.wait()
                finally:
                    if process.poll() is None:
                        process.terminate()
    if gpu['trip']:
        raise RuntimeError(f"{gpu['trip']} See {safety_dir / 'gpu-safety.json'}")
    if stall['trip']:
        raise RuntimeError(f"{stall['trip']} See {safety_dir / 'stall-monitor.json'}")
    if status:
        log = log_path.read_text(encoding='utf-8', errors='replace')
        # The tested Windows Raea build can fail its goal hook after a successful render.
        hook_failed = ("Could not find export 'spawn' in module 'raea:node/child_process'" in log
                       and 'raea render: 0 errors' in log)
        if not hook_failed:
            raise RuntimeError(f'Raea failed. See {log_path}\n{log[-4000:]}')


def render(raea, project, output, manifest, options):
    args = ['render', 'compositions/Main.tsx', '-o', str(output)]
    if manifest is not None:
        args.extend(['--manifest', str(manifest)])
    args.extend(options)
    run_raea_guarded(raea, project, args, output.parent, output.with_suffix('.log'), output_path=output)
    if not output.exists():
        raise RuntimeError(f'Raea did not write output {output}. See {output.with_suffix(".log")}')
    if manifest is not None and not manifest.is_file():
        raise RuntimeError(f'Raea did not write manifest {manifest}. See {output.with_suffix(".log")}')


def prepare_stills_dir(work):
    """Keep older stills, including nested detail images, out of the next review."""
    work = work.resolve()
    target = work / STILLS_DIR
    if target.resolve() != target:
        raise ValueError('Use a local check_stills folder inside the episode directory.')
    if target.is_dir():
        previous = work / f'{STILLS_DIR}-previous-{uuid4().hex}'
        target.rename(previous)
    target.mkdir()
    return target


def sample_beat_frames(timing, count, limit=7):
    """Pick representative frame indices across the Short's beats/events for quick still inspection."""
    frames = []
    if isinstance(timing.get('beats'), list) and timing['beats']:
        for idx, b in enumerate(timing['beats']):
            s = int(b.get('start_frame', b.get('frame', 0)))
            e = int(b.get('end_frame', b.get('stop', s)))
            frames.append(min(max(0, 15 if idx == 0 else (s + e) // 2), count - 1))
    else:
        for idx, val in enumerate((timing.get('starts') or {}).values()):
            frames.append(min(max(0, 15 if idx == 0 else int(val) + 12), count - 1))
        for val in (timing.get('events') or {}).values():
            frames.append(min(max(0, int(val)), count - 1))
    if not frames:
        frames = [round(i * (count - 1) / max(1, limit - 1)) for i in range(limit)]
    frames.append(max(0, count - 2))
    ordered = sorted(dict.fromkeys(frames))
    if len(ordered) <= limit:
        return ordered
    step = (len(ordered) - 1) / (limit - 1)
    return [ordered[round(i * step)] for i in range(limit)]


def probe(movie):
    return json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(movie)], text=True))


def mux_aac(picture, audio, output, duration):
    from master_audio import RATE, master

    aligned = output.parent / 'aligned.wav'
    samples = round(duration * RATE)
    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(audio),
                    '-af', f'aresample={RATE},apad,atrim=end_sample={samples}',
                    '-c:a', 'pcm_f32le', str(aligned)], check=True)
    encoded = master(aligned, None, output.parent, duration)
    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(picture), '-i', str(encoded),
                    '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy', '-shortest',
                    '-movflags', '+faststart', str(output)], check=True)


def verify(movie, job, count):
    from master_audio import levels, measure

    metadata = probe(movie)
    streams = metadata['streams']
    video = next((item for item in streams if item['codec_type'] == 'video'), {})
    audio = next((item for item in streams if item['codec_type'] == 'audio'), {})
    if (video.get('codec_name'), video.get('width'), video.get('height'),
        video.get('avg_frame_rate'), int(video.get('nb_frames', 0))) != (
            'h264', job.width, job.height, f'{job.fps}/1', count):
        raise ValueError('The encoded picture does not match the approved format and frame count.')
    if (audio.get('codec_name'), audio.get('sample_rate'), audio.get('channels')) != ('aac', '48000', 2):
        raise ValueError('The encoded mix must be 48 kHz stereo AAC.')
    frame_time = 1 / job.fps
    duration_sec = metadata.get('format', {}).get('duration')
    validate_timing(job, {'frame_count': count, 'fps': job.fps, 'duration': duration_sec})
    for stream in (video, audio):
        start, duration = float(stream['start_time']), float(stream['duration'])
        if (not math.isfinite(start) or abs(start) > frame_time
                or not math.isfinite(duration) or abs(duration - count * frame_time) > frame_time):
            raise ValueError('The picture or audio timestamps differ from the locked frame clock.')
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(movie), '-f', 'null', '-'], check=True)
    lufs, peak = levels(measure(movie))
    if not math.isfinite(lufs) or abs(lufs + 14) > 1 or not math.isfinite(peak) or peak > -1:
        raise ValueError(f'Encoded mix measures {lufs:.2f} LUFS and {peak:.2f} dBTP.')
    bitrate_mbps = round(int(video.get('bit_rate') or 0) / 1_000_000, 2)
    size_mb = round(movie.stat().st_size / (1024 * 1024), 2)
    return {
        'frames': count,
        'duration_sec': float(duration_sec),
        'lufs': lufs,
        'true_peak_dbtp': peak,
        'video_bitrate_mbps': bitrate_mbps,
        'file_size_mb': size_mb,
        'decoded': True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', type=Path, help='Approved episode job JSON')
    parser.add_argument('stage', choices=('dry-run', *PREP_STAGES, 'stills', 'preview', 'master'))
    parser.add_argument('--revision', action='store_true', help='Use the saved cast and voice for an approved existing cut')
    args = parser.parse_args()
    job_path = args.job.resolve()
    from workstation import configure_environment
    try:
        pipeline_root = configure_environment()
    except ValueError as exc:
        parser.error(str(exc))
    if not (pipeline_root / 'pipeline' / 'raea_run.py').is_file():
        parser.error(f'Cannot find pipeline/raea_run.py in {pipeline_root}. Set MOTION_LAB_PIPELINE_ROOT.')
    sys.path.insert(0, str(pipeline_root))
    from pipeline.config import JobSpec
    from pipeline.raea_run import _find_raea_exe

    job = JobSpec.from_file(job_path)
    work = job.work_dir
    project = work / 'raea_project'
    if not job.raw.get('work_dir') or ROOT / 'renders' not in work.parents:
        parser.error('Set the job work_dir to an episode folder inside renderanything/renders.')
    if job.raw.get('raea', {}).get('project_dir') or project in job.output_mp4.parents:
        parser.error('Use the default Raea project folder and keep the candidate MP4 outside it.')
    if not job.output_mp4.is_relative_to(work) or job.output_mp4.suffix.lower() != '.mp4':
        parser.error('Keep the candidate MP4 inside work_dir.')
    if job.output_mp4 in (work / MUTED, work / TIMED):
        parser.error('Use a candidate MP4 name distinct from the two preview clips.')
    size = {'9:16': (1080, 1920), '16:9': (1920, 1080)}[job.aspect]
    if (job.width, job.height, job.fps) != (*size, 30):
        parser.error(f'Motion LAB {job.aspect} production uses {size[0]} × {size[1]} at 30 fps.')

    script_stages = ('dry-run', 'voice', 'scene')
    if args.stage not in script_stages:
        findings = production_findings(job.raw, job_path, revision=args.revision)
        if findings:
            parser.error('\n'.join(item['says'] for item in findings))

    if args.stage == 'dry-run' or args.stage in PREP_STAGES:
        if args.stage in script_stages:
            gate = audit_script_and_job(job.raw, job_path=job_path, revision=args.revision)
            work.mkdir(parents=True, exist_ok=True)
            (work / 'script-gate.json').write_text(json.dumps(gate, indent=2) + '\n', encoding='utf-8')
            hs = gate.get('hookscore') or {}
            print(
                f"script_gate: {gate['estimated_words']}w ~{gate['estimated_duration_sec']:.1f}s | "
                f"hook={hs.get('verdict', 'n/a')}/100 ({hs.get('band', 'n/a')}) | "
                f"{gate['errors']} errors, {gate['warns']} warns"
            )
            for item in gate['findings']:
                print(f"  [{item['level'].upper()}] {item['code']}: {item['says']}")
            if gate['errors'] > 0:
                parser.error(f"script_gate failed with {gate['errors']} error(s); fix {work / 'script-gate.json'} before running {args.stage}.")
        if args.stage == 'dry-run' and pipeline_root == DEFAULT_PIPELINE:
            from check_setup import check_setup
            return check_setup(job_path, revision=args.revision)
        if args.stage == 'assets':
            _prepare_glsl_assets(job.raw, work, force=True)
        if args.stage == 'scene':
            for name in TIMING_FILES:
                if not (work / name).is_file():
                    parser.error(f'Stage the locked episode file first: {work / name}')
            validate_timing(job, read_json(work / 'timing.json'))
            clear_look_gate(work)
            clear_preview_inputs(work)
            _prepare_glsl_assets(job.raw, work, force=False)
        mode = ['--dry-run'] if args.stage == 'dry-run' else ['--stage', args.stage]
        env = os.environ.copy()
        env['RENDERANYTHING_ROOT'] = str(ROOT)
        rc = subprocess.run([sys.executable, '-B', '-m', 'pipeline.raea_run', str(job_path), *mode],
                            cwd=pipeline_root, env=env).returncode
        if rc == 0 and args.stage == 'scene' and _glsl_config(job.raw):
            _stage_glsl_assets(work, project)
        if rc == 0 and args.stage == 'voice':
            voice_cfg = job.raw.get('voice') or {}
            eq_mode = voice_cfg.get('eq', 'crisp')
            timing_file = work / 'timing.json'
            voice_file = work / 'voice.wav'
            raw_cues = (job.raw.get('sfx') or {}).get('cues') or []
            new_short = job.aspect == '9:16' and not args.revision
            if new_short and not raw_cues:
                raw_cues = job.sfx_events
            if (eq_mode not in ('none', 'raw', False, None) and timing_file.is_file()
                    and voice_file.is_file() and (new_short or raw_cues)):
                import channel_audio
                t_data = read_json(timing_file)
                beat_starts = {b['id']: float(b['start_sec']) for b in t_data.get('beats', []) if 'id' in b}
                resolved_cues = []
                for ev in raw_cues:
                    sec = float(ev['at_sec']) if 'at_sec' in ev else (
                        float(ev['at_frame']) / float(t_data['fps']) if 'at_frame' in ev else
                        beat_starts.get(ev.get('beat', ''), 0.0) + float(ev.get('offset_sec', 0.0))
                    )
                    cue = {'seconds': round(sec, 4), 'gain_db': float(ev.get('gain_db', 0.0))}
                    if 'file' in ev:
                        cue['file'] = ev['file']
                        if 'sync_at' in ev:
                            cue['sync_at'] = float(ev['sync_at'])
                    elif 'id' in ev:
                        cue['id'] = ev['id']
                    resolved_cues.append(cue)
                cues_dir = work / 'sound'
                cues_dir.mkdir(parents=True, exist_ok=True)
                (cues_dir / 'resolved-cues.json').write_text(json.dumps(resolved_cues, indent=2) + '\n', encoding='utf-8')
                amb_raw = (job.raw.get('music') or {}).get('path')
                amb_path = (job_path.parent / amb_raw).resolve() if amb_raw and not Path(amb_raw).is_absolute() else (Path(amb_raw) if amb_raw else None)
                mastered = channel_audio.build_mix(
                    voice_file, resolved_cues, float(t_data['duration']), work,
                    ambience=amb_path if amb_path and amb_path.is_file() else None, voice_eq=eq_mode,
                    base_dir=job_path.parent,
                )
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(mastered),
                                '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2',
                                str(work / 'audio_master.wav')], check=True)
        return rc

    if not job.raw.get('raea', {}).get('custom_tsx') or not (project / 'compositions' / 'Main.tsx').is_file():
        parser.error('Set raea.custom_tsx to the episode composition and run the scene stage first.')
    timing = read_json(project / 'compositions' / 'data' / 'timing.json')
    count = validate_timing(job, timing)
    raea = _find_raea_exe()
    proof_inputs = work / PREVIEW_INPUTS
    current = fingerprint(project, job_path)

    platform = ['--platform', 'shorts'] if job.aspect == '9:16' else []
    if args.stage == 'stills':
        clear_look_gate(work)
        clear_preview_inputs(work)
        frames = sample_beat_frames(timing, count)
        at_arg = ','.join(str(x) for x in frames)
        subprocess.run([raea, 'check', 'compositions/Main.tsx', '--quick',
                        '--shape', job.aspect, *platform, '-o', str(work / 'check-quick.json')],
                       cwd=project, check=True)
        stills_dir = prepare_stills_dir(work)
        render(raea, project, stills_dir, None, ['--at', at_arg, '--scale', '0.5'])
        if fingerprint(project, job_path) != current:
            raise ValueError('The episode inputs changed during stills. Render fresh stills.')
        stills = record_stills_inputs(work, current)
        print(
            f'Rendered {len(stills)} beat stills ({at_arg}) -> {stills_dir}. '
            f'HUMAN LOOK GATE PENDING: show stills to user and record explicit approval via look_gate.py before preview.'
        )
        return 0

    require_look_gate(work, current)

    if args.stage == 'preview':
        clear_preview_inputs(work)
        subprocess.run([raea, 'check', 'compositions/Main.tsx', '--quick',
                        '--shape', job.aspect, *platform, '-o', str(work / 'check-quick.json')],
                       cwd=project, check=True)
        for name in (MUTED, TIMED):
            with TemporaryDirectory(dir=work) as folder:
                movie = Path(folder) / name
                props = ['--props', '{"reviewMuted":true}'] if name == MUTED else []
                try:
                    render(raea, project, movie, movie.with_suffix('.json'), ['--scale', '0.35', *props])
                    streams = probe(movie)['streams']
                    video = next(item for item in streams if item['codec_type'] == 'video')
                    if (int(video['nb_frames']), video['avg_frame_rate']) != (count, f'{job.fps}/1'):
                        raise ValueError(f'{name} does not match the locked frame clock.')
                    has_audio = any(item['codec_type'] == 'audio' for item in streams)
                    if has_audio != (name == TIMED):
                        raise ValueError(f'Check the composition audio for {name}.')
                    movie.replace(work / name)
                finally:
                    if movie.with_suffix('.log').is_file():
                        movie.with_suffix('.log').replace(work / f'{movie.stem}.log')
                    safety = movie.parent / 'gpu-safety.json'
                    if safety.is_file():
                        safety.replace(work / f'{movie.stem}-gpu.json')
        if fingerprint(project, job_path) != current:
            raise ValueError('The episode inputs changed during preview. Render the previews again.')
        from short_review import cmd_qa
        qa_args = argparse.Namespace(
            video=work / TIMED, out=work / 'qa_preview',
            min_luma=0.34, min_sat=0.30, max_held_pct=60.0, strict=True,
        )
        if cmd_qa(qa_args) != 0:
            raise ValueError(f"Moving preview failed picture/telemetry gate; inspect {work / 'qa_preview' / 'report.md'}.")
        require_look_gate(work, current)
        record_preview_inputs(work, current, MUTED, TIMED)
        print(f'Play back {work / MUTED} and {work / TIMED}, then record the moving-preview verdict.')
        return 0

    if not proof_inputs.is_file() or proof_inputs.read_text(encoding='ascii').strip() != current:
        raise ValueError('The staged episode inputs changed. Render and review fresh previews.')
    require_picture_review(work, expected_files=(MUTED, TIMED))
    job.output_mp4.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=work) as folder:
        run = Path(folder)
        picture, manifest, master = (run / name for name in ('picture.mp4', 'render.json', 'candidate.mp4'))
        try:
            raea_cfg = job.raw.get('raea') or {}
            enc_opts = (['--kbps', str(int(raea_cfg['kbps']))] if raea_cfg.get('kbps')
                        else ['--quality', str(raea_cfg.get('quality', 'master'))])
            render(raea, project, picture, manifest, enc_opts)
            mux_aac(picture, project / 'assets' / 'audio_master.wav', master, count / job.fps)
            report = verify(master, job, count)
            check = run / 'check.json'
            subprocess.run([raea, 'check', str(master), '--manifest', str(manifest),
                            '--shape', job.aspect, *platform, '-o', str(check)], cwd=project, check=True)
            require_look_gate(work, current)
            require_picture_review(work, expected_files=(MUTED, TIMED))
            if fingerprint(project, job_path) != current:
                raise ValueError('The staged episode inputs changed during render. Review fresh previews.')
            master.replace(job.output_mp4)
            manifest.replace(work / 'render.json')
            check.replace(work / 'check.json')
            (work / 'delivery-check.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        finally:
            for artifact in (picture.with_suffix('.log'), run / 'gpu-safety.json'):
                if artifact.is_file():
                    artifact.replace(work / artifact.name)
    if report['video_bitrate_mbps'] > 28.0:
        print(
            f"Note: Video bitrate {report['video_bitrate_mbps']:.1f} Mbps ({report['file_size_mb']:.1f} MB) "
            "-- check noisy textures and file size before changing the approved quality setting."
        )
    print(
        f'{job.output_mp4} · {count} frames · {report["lufs"]:.2f} LUFS · {report["true_peak_dbtp"]:.2f} dBTP · '
        f'{report["video_bitrate_mbps"]:.1f} Mbps ({report["file_size_mb"]:.1f} MB)'
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
