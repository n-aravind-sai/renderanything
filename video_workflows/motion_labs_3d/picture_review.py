"""Require a recorded editorial decision for the exact moving previews under review."""

import argparse
import hashlib
import json
from pathlib import Path
from uuid import uuid4


REVIEW = 'picture-review.json'
PREVIEW_INPUTS = 'preview-inputs.sha256'
PREVIEW_DIGESTS = 'preview-digests.json'
CHECKS = ('opening', 'contact', 'payoff', 'sound')


def preview_digest(work, relative):
    preview = (work / relative).resolve()
    if not preview.is_relative_to(work.resolve()) or not preview.is_file():
        raise ValueError(f'Expected a moving preview inside {work}: {relative}')
    with preview.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _preview_pair(work, muted, timed):
    previews = {name: {'file': file, 'sha256': preview_digest(work, file)}
                for name, file in (('muted', muted), ('timed', timed))}
    if (work / muted).samefile(work / timed):
        raise ValueError('Review the muted and sound-on previews separately.')
    return previews


def clear_preview_inputs(work):
    """Invalidate a previous render before replacing either clip. Keep the review as evidence."""
    (work / PREVIEW_INPUTS).unlink(missing_ok=True)
    (work / PREVIEW_DIGESTS).unlink(missing_ok=True)


def record_preview_inputs(work, inputs_sha256, muted, timed):
    """Bind both QA-checked outputs to this Motion LAB render before editorial review."""
    clear_preview_inputs(work)
    rendered = {
        'run': uuid4().hex,
        'inputs_sha256': inputs_sha256.strip(),
        'previews': _preview_pair(work, muted, timed),
    }
    (work / PREVIEW_DIGESTS).write_text(json.dumps(rendered, indent=2) + '\n', encoding='utf-8')
    (work / PREVIEW_INPUTS).write_text(inputs_sha256.strip() + '\n', encoding='ascii')


def _preview_run(work, previews):
    manifest = work / PREVIEW_DIGESTS
    if not manifest.is_file():
        return None  # Older cuts and other renderers have no Motion LAB render manifest.
    rendered = json.loads(manifest.read_text(encoding='utf-8'))
    inputs = work / PREVIEW_INPUTS
    if (not inputs.is_file() or not rendered.get('run')
            or inputs.read_text(encoding='ascii').strip() != rendered.get('inputs_sha256')
            or rendered.get('previews') != previews):
        raise ValueError('The clips or inputs differ from the rendered preview pair. Render and review fresh previews.')
    return rendered['run']


def record_review(work, verdict, muted, timed, notes):
    if verdict not in ('pass', 'fail'):
        raise ValueError('Choose a pass or fail verdict.')
    if any(not (notes.get(key) or '').strip() for key in CHECKS):
        raise ValueError('Record both previews and evidence for each picture and sound check.')
    previews = _preview_pair(work, muted, timed)
    result = {'verdict': verdict, 'previews': previews, 'evidence': notes}
    run = _preview_run(work, previews)
    if run:
        result['preview_run'] = run
    elif verdict == 'pass' and (work / 'stills-inputs.sha256').is_file():
        raise ValueError('A new Motion LAB verdict requires fresh previews. Run the preview stage first.')
    path = work / REVIEW
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return path


def require_picture_review(work, *, expected_files=None):
    path = work / REVIEW
    if not path.is_file():
        raise ValueError(f'Full render and delivery require a passing moving-preview review: {path}')
    report = json.loads(path.read_text(encoding='utf-8'))
    if report['verdict'] != 'pass':
        raise ValueError(f'Picture review failed. Correct the cut and review the new previews. See {path}.')
    if any(not (report['evidence'].get(key) or '').strip() for key in CHECKS):
        raise ValueError(f'Picture review evidence is incomplete: {path}')
    files = tuple(report['previews'][role]['file'] for role in ('muted', 'timed'))
    if expected_files is not None and (files != expected_files or not (work / PREVIEW_INPUTS).is_file()):
        raise ValueError('Review the current Motion LAB muted and sound-on clips in their correct roles.')
    previews = _preview_pair(work, *files)
    if previews != report['previews']:
        raise ValueError('A preview changed after review. Review the changed cut.')
    if _preview_run(work, previews) != report.get('preview_run'):
        raise ValueError('The moving-preview review belongs to a different render. Review the current clips.')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--verdict', choices=('pass', 'fail'))
    parser.add_argument('--muted')
    parser.add_argument('--timed')
    for key in CHECKS:
        parser.add_argument('--' + key)
    args = parser.parse_args()
    if not args.verdict:
        print(require_picture_review(args.work))
        return
    if not args.muted or not args.timed:
        parser.error('Recording a verdict requires --muted and --timed.')
    notes = {key: getattr(args, key) or '' for key in CHECKS}
    print(record_review(args.work, args.verdict, args.muted, args.timed, notes))


if __name__ == '__main__':
    main()
