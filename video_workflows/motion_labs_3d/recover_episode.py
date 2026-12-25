"""Restore a saved Motion LAB episode to a new work folder without rendering."""

import argparse
import json
from pathlib import Path, PureWindowsPath
import shutil
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2]
SNAPSHOTS = {
    'chicago': ('motion-lab-chicago-ledge', 'skydeck.tsx'),
    'helicopter': ('motion-lab-helicopter-sprag-soft-rotor', 'helicopter_sprag.tsx'),
}
PLATES = {
    'chicago': {'chicago_streets_below': 'chicago_streets_below.png'},
    'helicopter': {
        'alpine_sky_backdrop': 'alpine_sky_backdrop.png',
        'alpine_helipad_tex': 'alpine_helipad_ground_tile.png',
        'alpine_meadow_alt': 'alpine_meadow_alt_delit.png',
    },
}
MODELS = ('bolted_spider', 'gearbox_cradle', 'rotor_mast_assembly', 'sprag_cam',
          'sprag_inner_hub', 'sprag_outer_race', 'turbine_core_unit')
SOUNDS = ('rotor_chop.wav', 'turbine_winddown.wav')


def _copy_plan(episode):
    """Map each output to a specific source. Never copy a live project tree."""
    _, composition = SNAPSHOTS[episode]
    names = [
        composition, 'voice.wav', 'audio_master.wav', 'timing.json', 'words.json', 'captions.srt',
        'raea_project/package.json', 'raea_project/raea.lock', 'raea_project/brief.ts',
        'raea_project/tsconfig.json', 'raea_project/components/glslPbr.ts',
        'raea_project/compositions/data/scene_manifest.json',
    ]
    if episode == 'chicago':
        names.extend(['kit-cues.json', 'sound/resolved-cues.json', 'sound/original-take/voice.wav',
                      'sound/original-take/timing.json', 'sound/original-take/words.json'])
    else:
        names.extend(['surface-guide/flat-depth.png', 'surface-guide/ground-albedo.png',
                      'raea_project/compositions/data/camera-timing.json'])
        names.extend(f'sound/{name}' for name in SOUNDS)
        names.extend(f'mech_parts/{name}.forma' for name in MODELS)

    plan = {name: name for name in names}
    plan['raea_project/compositions/Main.tsx'] = composition
    plan['raea_project/assets/audio_master.wav'] = 'audio_master.wav'
    for name in ('timing.json', 'words.json'):
        plan[f'raea_project/compositions/data/{name}'] = name
    for name in PLATES[episode].values():
        plate = f'comfy_assets/{name}'
        plan[plate] = plate
        plan[f'raea_project/assets/comfy/{name}'] = plate
    if episode == 'helicopter':
        for name in MODELS:
            model = f'mech_parts/{name}.glb'
            plan[model] = model
            plan[f'raea_project/assets/models/{name}.glb'] = model
    return plan


def _localize_cues(cues):
    for cue in cues:
        if 'file' in cue and not cue.get('id'):
            # The archived cues refer to a previous run outside this checkpoint.
            name = PureWindowsPath(cue['file']).name
            if name not in SOUNDS:
                raise ValueError(f'Unknown external sound in helicopter checkpoint: {name}')
            cue['file'] = f'sound/{name}'


def _documents(source, episode):
    job = json.loads((source / 'job.json').read_bytes())
    if (job['work_dir'] != '.' or job['raea']['custom_tsx'] != SNAPSHOTS[episode][1]
            or job['raea'].get('project_dir') or PureWindowsPath(job['output_mp4']).name != job['output_mp4']):
        raise ValueError('Unexpected work, output or composition path in the saved job.')
    manifest = {}
    for spec in job['comfy_assets']:
        key = spec['id']
        plate = 'comfy_assets/' + PLATES[episode][key]
        if 'input_path' in spec:
            spec['input_path'] = plate
        manifest[key] = {'id': key, 'kind': spec['kind'], 'path': plate}
    if manifest.keys() != PLATES[episode].keys():
        raise ValueError('The saved job is missing a required image plate.')
    documents = {'job.json': job, 'comfy_assets/manifest.json': manifest, 'assets_manifest.json': []}
    if episode == 'helicopter':
        _localize_cues(job['sfx']['cues'])
        for name in ('sound/kit-cues.json', 'sound/resolved-cues.json'):
            cues = json.loads((source / name).read_bytes())
            _localize_cues(cues)
            documents[name] = cues
    return documents


def recover(episode: str, destination: Path) -> Path:
    """Return a new job path. Leave the source and any existing destination untouched."""
    if episode not in SNAPSHOTS:
        raise ValueError(f'Unknown episode: {episode}')
    renders = ROOT / 'renders'
    source = renders / 'previews' / SNAPSHOTS[episode][0]
    target = Path(destination).absolute()
    if ('..' in target.parts or target.resolve() != target or not target.is_relative_to(renders)
            or target == renders or any(target.is_relative_to(renders / 'previews' / folder)
                                        for folder, _ in SNAPSHOTS.values())):
        raise ValueError('Choose a new folder inside this checkout’s renders directory, outside both snapshots.')
    if target.exists():
        raise FileExistsError(f'Destination already exists: {target}')

    plan = _copy_plan(episode)
    required = set(plan.values()) | {'job.json'}
    if episode == 'helicopter':
        required.update(('sound/kit-cues.json', 'sound/resolved-cues.json'))
    for name in sorted(required):
        path = source / name
        if not path.is_file() or path.resolve() != path:
            raise FileNotFoundError(f'Missing or redirected checkpoint input: {path}')

    documents = _documents(source, episode)
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        work = Path(tmp) / 'episode'
        for name, original in plan.items():
            out = work / name
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / original, out)
        for name, data in documents.items():
            (work / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        work.rename(target)
    return target / 'job.json'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', choices=SNAPSHOTS)
    parser.add_argument('destination', type=Path, help='New work folder inside renders/')
    args = parser.parse_args()
    try:
        job = recover(args.episode, args.destination)
    except (KeyError, ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f'Restored locked inputs to {job.parent}. No approvals were copied.')
    print('When preparing an approved revision, install packages and bake textures with:')
    print(f'python -B "{Path(__file__).with_name("three_pipeline.py")}" "{job}" scene --revision')
    print('Run stills and obtain fresh user approval before any motion preview.')


if __name__ == '__main__':
    main()
