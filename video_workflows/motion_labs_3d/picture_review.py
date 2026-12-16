"""Require a recorded editorial decision for the exact moving previews under review."""

import argparse
import hashlib
import json
from pathlib import Path


REVIEW = 'picture-review.json'
CHECKS = ('opening', 'contact', 'payoff', 'sound')


def preview_digest(work, relative):
    preview = (work / relative).resolve()
    if not preview.is_relative_to(work.resolve()) or not preview.is_file():
        raise ValueError(f'Expected a moving preview inside {work}: {relative}')
    with preview.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def record_review(work, verdict, muted, timed, notes):
    if verdict not in ('pass', 'fail'):
        raise ValueError('Choose a pass or fail verdict.')
    if muted == timed or any(not notes.get(key, '').strip() for key in CHECKS):
        raise ValueError('Record both previews and evidence for each picture and sound check.')
    previews = {name: {'file': file, 'sha256': preview_digest(work, file)}
                for name, file in (('muted', muted), ('timed', timed))}
    result = {'verdict': verdict, 'previews': previews, 'evidence': notes}
    path = work / REVIEW
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return path


def require_picture_review(work):
    path = work / REVIEW
    if not path.is_file():
        raise ValueError(f'Full render and delivery require a passing moving-preview review: {path}')
    report = json.loads(path.read_text(encoding='utf-8'))
    if report['verdict'] != 'pass':
        raise ValueError(f'Picture review failed. Correct the cut and review the new previews. See {path}.')
    if any(not report['evidence'].get(key, '').strip() for key in CHECKS):
        raise ValueError(f'Picture review evidence is incomplete: {path}')
    previews = [report['previews'][role] for role in ('muted', 'timed')]
    if previews[0]['file'] == previews[1]['file']:
        raise ValueError('Review the muted and sound-on previews separately.')
    for preview in previews:
        if preview_digest(work, preview['file']) != preview['sha256']:
            raise ValueError(f"{preview['file']} changed after review. Review the changed cut.")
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
