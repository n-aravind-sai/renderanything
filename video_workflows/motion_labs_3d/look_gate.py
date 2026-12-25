"""Require an explicit user visual sign-off on rendered check_stills before preview or master."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


LOOK_GATE = 'look-gate.json'
STILLS_INPUTS = 'stills-inputs.sha256'
STILLS_DIGESTS = 'stills-digests.json'
STILLS_DIR = 'check_stills'
IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.webp'}


def _file_digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def collect_stills(work: Path) -> dict[str, str]:
    """Return sorted relative path -> sha256 map for all rendered still images in check_stills."""
    stills_root = (work / STILLS_DIR).resolve()
    if not stills_root.is_dir():
        raise ValueError(f'Missing {STILLS_DIR} folder inside {work}. Run the stills stage first.')
    files = sorted(
        p for p in stills_root.rglob('*')
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    )
    if not files:
        raise ValueError(f'No rendered still images found in {stills_root}. Run the stills stage first.')
    return {p.relative_to(stills_root).as_posix(): _file_digest(p) for p in files}


def clear_look_gate(work: Path) -> None:
    """Invalidate any prior human look approval whenever scene/stills inputs regenerate."""
    for name in (LOOK_GATE, STILLS_INPUTS, STILLS_DIGESTS):
        (work / name).unlink(missing_ok=True)


def record_stills_inputs(work: Path, inputs_sha256: str) -> dict[str, str]:
    """Persist current stills input fingerprint and rendered still digests."""
    clear_look_gate(work)
    digests = collect_stills(work)
    rendered = {'inputs_sha256': inputs_sha256.strip(), 'stills': digests}
    (work / STILLS_DIGESTS).write_text(json.dumps(rendered, indent=2) + '\n', encoding='utf-8')
    (work / STILLS_INPUTS).write_text(inputs_sha256.strip() + '\n', encoding='ascii')
    return digests


def record_look_approval(
    work: Path,
    verdict: str,
    user_approval: str,
    notes: str = '',
) -> Path:
    """Record explicit user look-gate approval/rejection bound to exact stills & scene inputs."""
    work = work.resolve()
    if verdict not in ('pass', 'fail'):
        raise ValueError('Choose pass or fail for --verdict.')
    approval_text = user_approval.strip()
    if verdict == 'pass' and len(approval_text) < 8:
        raise ValueError(
            'Refusing pass without explicit user confirmation quote in --user-approval '
            '(show check_stills to the user first and wait for their reply).'
        )
    inputs_file = work / STILLS_INPUTS
    if not inputs_file.is_file():
        raise ValueError(f'Missing {STILLS_INPUTS} in {work}. Re-run `three_pipeline.py <job> stills` first.')
    inputs_sha = inputs_file.read_text(encoding='ascii').strip()
    stills = collect_stills(work)
    manifest = work / STILLS_DIGESTS
    if not manifest.is_file() or json.loads(manifest.read_text(encoding='utf-8')) != {
        'inputs_sha256': inputs_sha, 'stills': stills
    }:
        raise ValueError(
            'Missing or changed render-time stills. Re-run `stills` and show the result before recording approval.'
        )
    payload = {
        'verdict': verdict,
        'approved_by': 'user' if verdict == 'pass' else 'rejected',
        'approved_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'inputs_sha256': inputs_sha,
        'user_approval': approval_text,
        'notes': notes.strip(),
        'stills': stills,
    }
    out_path = work / LOOK_GATE
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return out_path


def require_look_gate(work: Path, expected_inputs_sha256: str) -> Path:
    """Verify user approved current check_stills before allowing costly preview/master renders."""
    work = work.resolve()
    gate_path = work / LOOK_GATE
    inputs_file = work / STILLS_INPUTS
    if not inputs_file.is_file() or not gate_path.is_file():
        raise ValueError(
            f'Hard Human Look Gate blocked render: missing {LOOK_GATE} or {STILLS_INPUTS} in {work}. '
            f'Run `stills`, show {work / STILLS_DIR} images to the user, and record explicit approval via look_gate.py.'
        )
    recorded_inputs = inputs_file.read_text(encoding='ascii').strip()
    if recorded_inputs != expected_inputs_sha256.strip():
        raise ValueError(
            'Scene or job inputs changed since `stills` were rendered. '
            'Re-run `stills`, show the new stills to the user, and get fresh look approval.'
        )
    report = json.loads(gate_path.read_text(encoding='utf-8'))
    if report.get('verdict') != 'pass' or report.get('approved_by') != 'user':
        raise ValueError(f'Hard Human Look Gate did not pass ({gate_path}). Rebuild geometry and re-run stills.')
    if report.get('inputs_sha256') != expected_inputs_sha256.strip():
        raise ValueError(
            f'Look approval in {gate_path} belongs to an older scene build. '
            'Show fresh check_stills images to the user for approval.'
        )
    if len(str(report.get('user_approval') or '').strip()) < 8:
        raise ValueError(f'Missing recorded user confirmation text inside {gate_path}.')
    current_stills = collect_stills(work)
    if report.get('stills') != current_stills:
        raise ValueError(
            f'Rendered images inside {work / STILLS_DIR} changed after user approval. '
            'Show the updated stills to the user and record fresh look approval.'
        )
    return gate_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path, help='Episode work directory')
    parser.add_argument('--verdict', choices=('pass', 'fail'))
    parser.add_argument('--user-approval', default='', help='Exact user confirmation quote or instruction approving the stills')
    parser.add_argument('--notes', default='', help='Optional geometry/look checklist summary shown to user')
    parser.add_argument('--expected-inputs', default='', help='Optional scene sha256 to validate against')
    args = parser.parse_args()
    if not args.verdict:
        sha = args.expected_inputs or (args.work / STILLS_INPUTS).read_text(encoding='ascii').strip()
        print(require_look_gate(args.work, sha))
        return
    print(record_look_approval(args.work, args.verdict, args.user_approval, args.notes))


if __name__ == '__main__':
    main()
