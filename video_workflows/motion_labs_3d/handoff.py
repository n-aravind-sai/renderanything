"""Package both verified masters for the existing Motion LAB delivery folder."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from episodes import EPISODES, FPS, WORK


PUBLISHING={
    'chairlift': {
        'description': 'A high-speed ski lift slows down for boarding while its cable keeps moving. Follow the detachable grip through the station to see how the guide rail, tires, and spring hand the chair back to the cable.',
        'hashtags': '#SkiLift #Engineering #HowItWorks #3DAnimation #MotionLAB',
        'cover_frame': 31,
        'concept_score': 9.75,
        'sources': [
            ('Terminal for a detachable-grip chairlift','https://patents.google.com/patent/CA1205036A/en'),
            ('Spring-loaded grip and station actuation','https://patents.google.com/patent/US5226368A/en'),
            ('Doppelmayr detachable chairlift footage','https://commons.wikimedia.org/wiki/File:Doppelmayr_detachable_chairlifts_2010.webm'),
        ],
    },
    'washer': {
        'description': 'A single wet towel can shake a top-load washer during the spin cycle. The cutaway reveals a sealed ring of salt water and a matched simulation shows how the moving liquid helps steady the basket.',
        'hashtags': '#WashingMachine #Engineering #Physics #HowItWorks #MotionLAB',
        'cover_beat_offset': 37,
        'concept_score': 9.0,
        'sources': [
            ('GE top-load washer balance ring','https://products.geappliances.com/appliance/gea-support-search-content?contentId=16836'),
            ('Dynamics of the fluid balancer','https://www.jstage.jst.go.jp/article/japannctam/60/0/60_0_259/_pdf'),
            ('Off-balance washer footage','https://www.youtube.com/watch?v=215oWzYugG8'),
        ],
    },
}


def packet(key, location):
    episode=EPISODES[key]
    data=PUBLISHING[key]
    work=WORK/key
    qa=json.loads((work/'qa.json').read_text(encoding='utf-8'))
    plan=json.loads((work/'timing.json').read_text(encoding='utf-8'))
    assert qa['full_decode']=='pass' and qa['frames']==plan['count']
    assert qa['blender_gpu']['renderer']=='NVIDIA GeForce RTX 4050 Laptop GPU'
    assert 28<=qa['duration_sec']<=40
    assert abs(qa['audio_lufs']+14)<=1 and qa['true_peak_dbtp']<=-1
    slug=episode['slug']
    video=location/f'{slug}.mp4'
    cover=location/'thumbnails'/f'{slug}.png'
    captions=location/'captions'/f'{slug}.srt'
    frame=data.get('cover_frame',plan['beats'][4]['frame']+data.get('cover_beat_offset',0))
    cast=' and Canvas 2D character cels' if key=='chairlift' else ''
    sources='\n'.join(f'- [{label}]({url})' for label,url in data['sources'])
    proof_note = ('The matched comparison is an illustrative simulation.'
                  if key=='washer' else 'The station and lift are an unbranded 3D illustration.')
    text=f"""## {episode['title']}

{data['description']}

{data['hashtags']}

- [MP4](<{video.as_posix()}>) · [Cover](<{cover.as_posix()}>) · [English captions](<{captions.as_posix()}>)
- Mode B, 1080 × 1920, 30 fps, {qa['duration_sec']:.2f} seconds, H.264 and 48 kHz stereo AAC.
- Cover frame {frame} at {frame/FPS:.2f}s. Editorial concept score {data['concept_score']}/10.
- Full decode passed. Integrated loudness {qa['audio_lufs']:.1f} LUFS and true peak {qa['true_peak_dbtp']:.1f} dBTP.
- Original Motion LAB Blender scenes{cast}, approved narration voiced with local Kokoro, and synthesized Foley. {proof_note}

### Research references

{sources}
"""
    files=[(work/f'{slug}.mp4',video),(work/'cover.png',cover),(work/'captions.srt',captions)]
    return text,files


def handoff(destination):
    destination=destination.resolve()
    notes=destination/'YouTube Publishing.md'
    present=notes.exists()
    existing=notes.read_text(encoding='utf-8-sig') if present else '# The Motion LAB YouTube publishing\n'
    packets=[packet(key,destination) for key in EPISODES]
    for _,files in packets:
        for source,target in files:
            if not source.is_file() or source.stat().st_size==0:
                raise RuntimeError(f'Cannot deliver {source}')
            if target.exists() and target.read_bytes()!=source.read_bytes():
                raise RuntimeError(f'Existing delivery differs at {target}')
    for _,files in packets:
        for source,target in files:
            target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():
                shutil.copy2(source,target)
            if target.stat().st_size!=source.stat().st_size:
                raise RuntimeError(f'Incomplete copy to {target}')
    additions=[text for text,_ in packets if text.splitlines()[0] not in existing.splitlines()]
    if additions:
        with notes.open('a' if present else 'w',encoding='utf-8') as output:
            output.write(('\n\n' if present else existing+'\n')+'\n\n'.join(additions))
    print(destination,flush=True)


def file_hash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def deliver_revision(destination):
    destination=destination.resolve()
    copies=[]
    for key,episode in EPISODES.items():
        work=WORK/key
        revision=work/'revision'
        qa=json.loads((revision/'qa.json').read_text(encoding='utf-8'))
        if qa['full_decode']!='pass' or not qa['audio_bit_identical_to_original']:
            raise RuntimeError(f'{key} needs revision verification.')
        name=episode['slug']
        pairs=((f'{name}.mp4',destination/f'{name}.mp4'),
               ('cover.png',destination/'thumbnails'/f'{name}.png'))
        for source,target in pairs:
            updated,previous=revision/source,work/source
            if file_hash(target) not in (file_hash(previous),file_hash(updated)):
                raise RuntimeError(f'The delivery file was changed separately: {target}')
            copies.append((updated,target))
        if file_hash(work/'captions.srt')!=file_hash(destination/'captions'/f'{name}.srt'):
            raise RuntimeError(f'The delivery captions differ from the approved {key} timing.')
    for source,target in copies:
        if file_hash(source)!=file_hash(target):
            incoming=target.with_name(target.name+'.pending')
            shutil.copy2(source,incoming)
            if file_hash(incoming)!=file_hash(source):
                raise RuntimeError(f'The staged file did not match {source}')
            incoming.replace(target)
    notes=destination/'YouTube Publishing.md'
    existing=notes.read_text(encoding='utf-8-sig')
    title='## Chairlift and washer picture revisions'
    if title not in existing.splitlines():
        with notes.open('a',encoding='utf-8') as output:
            output.write(f'\n\n{title}\n\n'
                         '- Chairlift grip release and closure reframed from the opposite side. '
                         'Skier legs track their corresponding skis through boarding.\n'
                         '- Washer balance-ring fluid uses a distinct blue tint for clarity.\n'
                         '- Both Shorts use outlined captions over the picture. The approved audio '
                         'and caption timing carry through the revision.\n')
    for source,target in copies:
        if file_hash(source)!=file_hash(target):
            raise RuntimeError(f'The delivered file did not match {source}')
    print(destination,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--revision',action='store_true')
    args=parser.parse_args()
    (deliver_revision if args.revision else handoff)(args.destination)
