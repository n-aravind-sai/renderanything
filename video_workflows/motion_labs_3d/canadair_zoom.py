"""Replace only the Canadair intake shot's camera move on the locked timeline."""

import argparse
import hashlib
import json
import shutil
import subprocess

from canadair import CHANNEL, Edit, FPS, SIZE, SLUG, TITLE, WORK, contact_sheet, guarded, make_movie, timing, verify
from picture_review import require_picture_review


REVISION = WORK / 'scoop-zoom'
ORIGINAL = WORK / f'{SLUG}.mp4'
MASTER = REVISION / f'{SLUG}.mp4'


def range_for_shot():
    wet = timing()['events']['scoop_wet']
    return range(wet-21, wet+42)


def edit_for(base, overlay, titles):
    existing = Edit(base, titles)
    revised = Edit(overlay, titles)
    missing = set(range_for_shot()) - revised.files.keys()
    if missing:
        raise ValueError(f'Missing {len(missing)} frames from the scoped render.')
    existing.files.update(revised.files)
    existing.frames = sorted(existing.files)
    return existing


def preview():
    REVISION.mkdir(exist_ok=True)
    affected = range_for_shot()
    guarded('zoom-preview', 38, affected.start, affected.stop, scoop_zoom=True)
    sample = range(affected.start-18, affected.stop+36)
    sound = REVISION/'sound-window.m4a'
    subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{sample.start/FPS:.9f}','-i',str(ORIGINAL),
                    '-t',f'{len(sample)/FPS:.9f}','-map','0:a:0','-c:a','aac','-b:a','192k',str(sound)],check=True)
    make_movie(edit_for('preview-v2','zoom-preview',False),sample,(378,672),
               REVISION/'motion-proof-muted.mp4',software=True)
    with_titles=edit_for('preview-v2','zoom-preview',True)
    make_movie(with_titles,sample,(378,672),REVISION/'motion-proof-with-sound.mp4',sound,software=True)
    wet=timing()['events']['scoop_wet']
    contact_sheet(with_titles,[wet-21,wet-12,wet-4,wet,wet+9,wet+14,wet+21,wet+32,wet+39,wet+62],
                  REVISION/'zoom-contact-sheet.jpg')


def audio_checksum(path):
    return subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-c','copy',
                                    '-f','hash','-hash','sha256','-'],text=True).strip()


def finish():
    require_picture_review(REVISION)
    affected = range_for_shot()
    guarded('zoom-final', 100, affected.start, affected.stop, scoop_zoom=True)
    telemetry = WORK/f'zoom-final-run-{affected.start:04d}'/'gpu-safety.json'
    guard=json.loads(telemetry.read_text(encoding='utf-8'))
    if guard['trip']:
        raise ValueError('The scoped render stopped before its GPU check passed.')
    plan=timing()
    edit=edit_for('final','zoom-final',True)
    tmp=REVISION/'revision-building.mp4'
    make_movie(edit,range(plan['count']),SIZE,tmp,ORIGINAL,software=True)
    loudness,peak=verify(tmp,plan)
    if audio_checksum(tmp)!=audio_checksum(ORIGINAL):
        raise ValueError('The narration or Foley stream changed during the camera revision.')
    wet=plan['events']['scoop_wet']
    contact_sheet(edit,[wet-21,wet-12,wet-4,wet,wet+9,wet+14,wet+21,wet+32,wet+39,wet+62],
                  REVISION/'encoded-zoom-review.jpg')
    tmp.replace(MASTER)
    qa=dict(duration=plan['duration'],frames=plan['count'],replaced_frames=[affected.start,affected.stop],
            audio_identical=True,lufs=loudness,dbtp=peak,decoded=True,guard=guard)
    (REVISION/'qa.json').write_text(json.dumps(qa,indent=2)+'\n',encoding='utf-8')
    print(f'Verified {plan["duration"]:.2f}s and identical AAC; changed frames {affected.start}–{affected.stop-1}.')


def file_checksum(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def deliver():
    require_picture_review(REVISION)
    verify(MASTER,timing())
    ledger=CHANNEL/'YouTube Publishing.md'
    stored=ledger.read_bytes()
    old=stored.decode('utf-8-sig')
    heading=f'## {TITLE}'
    if not old.startswith('# The Motion LAB YouTube publishing') or old.splitlines().count(heading)!=1:
        raise ValueError('The existing Canadair publishing entry was not recognized.')
    update='- Camera revision. Push in at scoop contact and widen as the tank waterline begins rising.'
    line=f'- Local delivery. Illustrated Blender cutaway, {timing()["duration"]:.2f} seconds at 1080 × 1920 and 30 fps.'
    start=old.index(heading)
    next_heading=old.find('\n## ',start+len(heading))
    end=len(old) if next_heading<0 else next_heading
    entry=old[start:end]
    if entry.count(line)!=1:
        raise ValueError('The Canadair delivery line was not recognized.')
    destination=CHANNEL/f'{SLUG}.mp4'
    original_hash=file_checksum(ORIGINAL)
    revised_hash=file_checksum(MASTER)
    existing=file_checksum(destination)
    if existing not in (original_hash,revised_hash):
        raise ValueError('The channel master has changed since the approved original.')
    if existing!=revised_hash:
        staged=destination.with_suffix('.scoop-zoom-part')
        shutil.copyfile(MASTER,staged)
        if file_checksum(staged)!=revised_hash:
            raise IOError('The staged revision did not match its verified source.')
        staged.replace(destination)
    if update not in entry:
        newline='\r\n' if b'\r\n' in stored else '\n'
        revised=old[:start]+entry.replace(line,line+newline+update,1)+old[end:]
        pending=ledger.with_suffix('.scoop-zoom-part')
        pending.write_bytes(revised.encode('utf-8-sig' if stored.startswith(b'\xef\xbb\xbf') else 'utf-8'))
        pending.replace(ledger)
    if file_checksum(destination)!=revised_hash:
        raise IOError('The delivered MP4 differs from the revised master.')
    print(destination)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('preview','finish','deliver'))
    {'preview':preview,'finish':finish,'deliver':deliver}[parser.parse_args().stage]()
