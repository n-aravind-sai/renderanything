"""Voice, guarded Blender rendering, and export for the three mechanism Shorts."""
import argparse
from bisect import bisect_right
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from episodes import FPS, ROOT, SIZE


REVISION = os.environ.get('MOTION_LAB_NOV30_REVISION') == '1'
ORIGINAL_WORK = ROOT / 'renders/previews/motion-lab-zipper-a320-guardrail'
WORK = ORIGINAL_WORK / 'picture-revision' if REVISION else ORIGINAL_WORK
BRIEF = ROOT / 'docs' / ('motion-lab-zipper-a320-guardrail-revision.md' if REVISION else
                         'motion-lab-zipper-a320-guardrail-script-approval.md')
DEST = Path('C:/clipping/The motion lab')
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')
EPISODES = {
    'zipper': ('why-this-truck-swallows-a-concrete-wall', 'THIS TRUCK SWALLOWS\nA CONCRETE WALL',
               'A Golden Gate Bridge zipper truck shifts a continuous concrete median one lane sideways.',
               '#GoldenGateBridge #Engineering #HowItWorks', '9/10'),
    'a320': ('why-this-airliner-drops-a-tiny-propeller-into-the-wind', 'WHY DROP A TINY\nPROPELLER?',
             'The A320 uses a small wind-driven turbine to supply emergency electrical power.',
             '#A320 #Aviation #Engineering', '8.5/10'),
    'guardrail': ('why-this-guardrail-has-a-box-that-eats-steel', 'THIS BOX FLATTENS\nA STEEL GUARDRAIL',
                  'A controlled test animation shows how an extruding guardrail end terminal absorbs energy.',
                  '#RoadSafety #MechanicalEngineering #HowItWorks', '8/10'),
}
MARKS = {
    'zipper': {'lift': ('reveal', 'rollers catch'), 'curve': ('reveal', 'steel pins'),
               'set': ('proof', 'set the same blocks'), 'four': ('proof', 'become four')},
    'a320': {'drop': ('opening', 'drop'), 'blades': ('reveal', 'air spins'),
             'pump': ('reveal', 'hydraulic pump'), 'motor': ('reveal', 'to a motor'),
             'generator': ('reveal', 'emergency generator')},
    'guardrail': {'hit': ('setup', 'when it’s hit'), 'squeeze': ('reveal', 'squeezes'),
                  'exit': ('reveal', 'out to the side'), 'slow': ('proof', 'the car slows')},
}


def brief(key):
    sections = re.split(r'(?m)^## \d\. ', BRIEF.read_text(encoding='utf-8'))[1:]
    body = sections[list(EPISODES).index(key)]
    title = body.splitlines()[0]
    rows = re.findall(r'(?m)^\| (Opening|Stakes|Setup|Reveal|Proof) \| “(.+)” \| (.+) \|$', body)
    assert len(rows) == 4
    shots = tuple((beat.lower(), speech, action) for beat, speech, action in rows)
    sources = re.findall(r'\[([^\]]+)\]\((https?://[^)]+)\)', body)
    return title, shots, sources


def record(key):
    from induction_mode_a import record_mode_a

    title, shots, _ = brief(key)
    slug, cover, *_ = EPISODES[key]
    if REVISION and key != 'a320':
        source, work = ORIGINAL_WORK/key, WORK/key
        work.mkdir(parents=True, exist_ok=True)
        saved = json.loads((source/'timing.json').read_text(encoding='utf-8'))
        for beat, (name, speech, action) in zip(saved['beats'], shots, strict=True):
            if beat['id'] != name or beat['narration'] != speech:
                raise ValueError(f'{key} narration changed.')
            beat['action'] = action
        for filename in ('voice.wav','captions.srt','words.json'):
            shutil.copy2(source/filename,work/filename)
        (work/'timing.json').write_text(json.dumps(saved,indent=2,ensure_ascii=False),encoding='utf-8')
        return
    record_mode_a(WORK/key, title, slug, cover, shots, MARKS[key], (.18, .18, .28, 1.25),
                  aligner=align_airbus if key == 'a320' else None)


def align_airbus(plan, work, model):
    from audio_vnext import align, transcribe

    words = transcribe(work/'voice.wav', FPS, model)
    tokens = [word.text.casefold().strip('.,?') for word in words]
    for parts, spelling in ((['jet','blue'],'JetBlue'), (['engine','-driven'],'engine-driven')):
        for i in range(len(words)-1):
            if tokens[i:i+2] == parts:
                words[i:i+2] = [replace(words[i], text=spelling, end=words[i+1].end)]
                tokens[i:i+2] = [spelling.casefold()]
                break
    for i, word in enumerate(words):
        if word.text.casefold() in ('a320','a320,'):
            words[i] = replace(word, text='A-three-twenty')
            break
    reveal = plan['beats'][2]['frame']
    for i, word in enumerate(words):
        if word.text.casefold() == 'air' and reveal-12 <= word.start < reveal:
            words[i] = replace(word, start=reveal, end=max(reveal+1,word.end))
            break
    return align(plan, work, model, heard=words)


def render(key, mode):
    from gpu_guard import gpu_slot, watch_gpu

    base = WORK/key
    if REVISION and mode == 'frames':
        require_picture_review(key, base)
    out = base/mode
    signature = source_signature(base) if REVISION and mode == 'proof' else None
    if signature and out.exists():
        source = out/'source-signature.txt'
        if not source.is_file() or source.read_text(encoding='ascii') != signature:
            out.rename(base/f'proof-superseded-{time.time_ns()}')
    out.mkdir(parents=True, exist_ok=True)
    if signature:
        (out/'source-signature.txt').write_text(signature,encoding='ascii')
    flags = ['--background', '--factory-startup', '--gpu-backend', 'vulkan',
             '--debug-gpu-backend-no-fallback', '--gpu-device', '10de/28a1/0',
             '--gpu-device-no-fallback', '--python-exit-code', '1']
    script = Path(__file__).with_name('nov30_scenes.py')
    args = [str(BLENDER), *flags, '--python', str(script), '--', key, mode]
    log_path = out/'blender.log'
    with gpu_slot() as sample, log_path.open('w', encoding='utf-8') as log:
        proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)
        with watch_gpu(proc, out, sample):
            code = proc.wait()
        if code or not (out/'anchors.json').is_file():
            raise RuntimeError(log_path.read_text(encoding='utf-8', errors='replace')[-5500:])
    if signature and source_signature(base) != signature:
        raise RuntimeError(f'{key} scene inputs changed during the proof render.')


def picture_frames(key, mode, every=1):
    base = WORK/key/mode
    return sorted(int(p.stem) for p in base.glob('*.jpg') if p.stem.isdecimal())[::every]


def review(key):
    from PIL import Image, ImageDraw

    base = WORK/key
    frames = picture_frames(key, 'proof')
    plan = json.loads((base/'timing.json').read_text(encoding='utf-8'))
    sample = []
    for beat in plan['beats']:
        a, b = beat['frame'], beat['stop'] - 1
        sample.extend(min(frames, key=lambda f: abs(f - (a + (b-a)*q))) for q in (.05, .42, .82))
    canvas = Image.new('RGB', (1008, 652), '#1b2731')
    draw = ImageDraw.Draw(canvas)
    for i, frame in enumerate(sample):
        x, y = (i % 6)*168, (i // 6)*326
        with Image.open(base/'proof'/f'{frame:04}.jpg') as plate:
            canvas.paste(plate.resize((164, 292), Image.Resampling.LANCZOS), (x+2, y+31))
        draw.text((x+8, y+8), f'{key}  {frame/FPS:.2f}s', fill='white')
    canvas.save(base/'proof-sheet.jpg', quality=93)
    target = base/'muted-proof.mp4'
    pipe = subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','image2pipe',
                             '-framerate','10' if REVISION else '6','-i','-','-vf','scale=288:512','-an',
                             '-c:v','libx264','-pix_fmt','yuv420p',str(target)], stdin=subprocess.PIPE)
    with pipe.stdin as stream:
        for frame in frames:
            stream.write((base/'proof'/f'{frame:04}.jpg').read_bytes())
    if pipe.wait():
        raise RuntimeError(f'Could not encode proof for {key}.')


def source_signature(work):
    digest = hashlib.sha256()
    scripts = ('nov30_batch.py','nov30_scenes.py','nov30_vehicles.py','nov30_revision_scenes.py')
    code = tuple(Path(__file__).with_name(name) for name in scripts)
    textures = tuple(sorted((ROOT/'assets/the-motion-lab/realism').glob('*.*')))
    for item in (BRIEF, work/'timing.json', *code, *textures):
        digest.update(item.read_bytes())
    return digest.hexdigest()


def proof_signature(work):
    source = source_signature(work)
    if (work/'proof'/'source-signature.txt').read_text(encoding='ascii') != source:
        raise RuntimeError('The moving proof is older than its current scene inputs.')
    return hashlib.sha256(source.encode('ascii')+(work/'muted-proof.mp4').read_bytes()).hexdigest()


def require_picture_review(key, work):
    # A moving proof can pass only after the reviewer records what is visible on screen.
    path = work/'picture-review.json'
    if not path.is_file():
        raise RuntimeError(f'{key} cannot start a full render without a recorded picture review.')
    report = json.loads(path.read_text(encoding='utf-8'))
    if report.get('proof_signature') != proof_signature(work):
        raise RuntimeError(f'{key} picture review is missing or refers to a different proof.')
    if report.get('phone_preview') != {'dimensions':[288,512], 'audio':False, 'captions':False}:
        raise RuntimeError(f'{key} must be reviewed at phone size with sound and captions off.')
    criteria = ('mechanism_contact','result','world_motion','materials_and_setting')
    for criterion in criteria:
        item = report.get(criterion, {})
        if item.get('status') != 'pass' or not item.get('evidence'):
            raise RuntimeError(f'{key} cannot start a full render. Picture check: {criterion}')


def build_audio(key, work, plan):
    import numpy as np
    from mechanism_finish import RATE, add, cue_sound, master, trim_audio, write_wav

    count = plan['count']
    progress = np.arange(round(count/FPS*RATE), dtype=np.float64)/RATE
    rng = np.random.default_rng(301126)
    air = np.convolve(rng.uniform(-1,1,len(progress)), np.hanning(41)/20, mode='same')
    tone = {'zipper':44, 'a320':88, 'guardrail':54}[key]
    bed = .09*air + .011*np.sin(2*np.pi*tone*progress)
    e = plan['events']
    if key == 'zipper':
        cues = [(4,'metal',172,.15),(e['lift'],'catch',228,.18),
                (e['curve'],'crunch',146,.13),(e['set']+12,'thud',96,.20)]
    elif key == 'a320':
        cues = [(5,'catch',165,.15),(e['blades']+4,'rise',199,.18),
                (e['pump'],'glug',121,.13),(e['generator']+8,'metal',311,.12)]
    else:
        cues = [(5,'crunch',106,.25),(plan['beats'][2]['frame'],'thud',72,.36),
                (e['squeeze'],'crunch',92,.24),(e['exit'],'metal',240,.12)]
    mix = np.stack((bed,np.roll(bed,48)*.94),axis=1)
    for at, flavor, pitch, strength in cues:
        add(mix, at/FPS, cue_sound(flavor, pitch, rng)*strength, .11)
    fade = np.linspace(0,1,round(RATE*.05))[:,None]
    mix[:len(fade)] *= fade
    mix[-len(fade):] *= fade[::-1]
    foley = work/'foley.wav'
    write_wav(foley,mix,RATE)
    audio = work/'delivery-audio.m4a'
    trim_audio(master(foley,work/'voice.wav',work,count/FPS,control_foley=True),audio,count/FPS)
    return audio


def check_picture(edit):
    count = edit.plan['count']
    phase = edit.plan['beats'][2]
    proof = [edit.anchors[str(f)] for f in range(phase['frame'],phase['stop'])]
    start,end = proof[0],proof[-1]
    if edit.key == 'a320':
        if not (start['deployment']<.1 and end['deployment']>.99):
            raise RuntimeError('The exposed A320 replay must show the full turbine swing.')
    else:
        if end['travel']<=start['travel'] or any(a['travel']>b['travel'] for a,b in zip(proof,proof[1:])):
            raise RuntimeError('The exposed mechanism travel is discontinuous.')
    if len(edit.anchors)!=count:
        raise RuntimeError('The Blender frame sequence is incomplete.')
    return {'proof_frames':len(proof),'total_frames':count}


def finish(key):
    from mechanism_finish import (CYAN, GOLD, WHITE, Edit, check_voice_sync, encoded_review,
                                  file_hash, levels, make_movie, measure, report, text, verify)
    from PIL import Image, ImageDraw

    class Short(Edit):
        def render(self, frame, layer=None, cover=False):
            with Image.open(self.frames/f'{frame:04}.jpg') as still:
                picture = still.convert('RGB')
            if picture.size != SIZE:
                picture = picture.resize(SIZE, Image.Resampling.LANCZOS)
            draw = ImageDraw.Draw(picture)
            text(draw, 'THE MOTION LABS', (69,144), 29, WHITE, 'ls')
            if cover:
                for row, line in enumerate(self.plan['cover'].splitlines()):
                    text(draw, line, (69,306+75*row), 61, GOLD if row == 0 else WHITE, 'ls')
                return picture
            info = self.anchors[str(frame)]
            if info['label']:
                text(draw, info['label'], (540, 411), 34, GOLD)
            if info['sub']:
                text(draw, info['sub'], (540, 1435), 34, CYAN)
            i = bisect_right(self.page_starts, frame)-1
            if i >= 0:
                start, stop, words = self.pages[i]
                edge = self.page_starts[i+1] if i+1 < len(self.pages) else stop+3
                if start <= frame < min(stop+3, edge):
                    text(draw, words, (540, 1625), 61)
            return picture

    edit = Short(key, 'frames', work=WORK/key)
    title, _, sources = brief(key)
    slug, _, description, tags, score = EPISODES[key]
    count = edit.plan['count']
    scene = check_picture(edit)
    audio = edit.work/'delivery-audio.m4a'
    if not audio.is_file():
        build_audio(key,edit.work,edit.plan)
    pending = edit.work/'encoding.mp4'
    make_movie(edit, list(range(count)), SIZE, pending, audio, software=True)
    verify(pending, SIZE, FPS, count)
    sync = check_voice_sync(pending, edit)
    integrated, peak = levels(measure(pending))
    report(integrated, peak)
    cover_at = min(count-1, {'zipper':17, 'a320':31, 'guardrail':11}[key])
    edit.render(cover_at, cover=True).save(edit.work/'cover.png')
    picks = sorted({0, cover_at, count-1, *edit.beat_starts, *edit.plan['events'].values()})
    encoded_review(pending, picks, edit.work/'encoded-review.jpg', count)
    safety = json.loads((edit.work/'frames'/'gpu-safety.json').read_text(encoding='utf-8'))
    if safety['trip']:
        raise RuntimeError(safety['trip'])
    qa = {'frames':count, 'duration_sec':count/FPS, 'lufs':integrated, 'dbtp':peak,
          'voice_sync':sync, 'full_decode':'pass', 'picture':scene, 'gpu_guard':safety}
    if REVISION:
        require_picture_review(key,edit.work)
        qa['phone_picture_review'] = json.loads((edit.work/'picture-review.json').read_text(encoding='utf-8'))
    (edit.work/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    movie = edit.work/f'{slug}.mp4'
    pending.replace(movie)
    release_slug = slug+'-revised' if REVISION else slug
    items = [('MP4', movie, DEST/f'{release_slug}.mp4'),
             ('Cover', edit.work/'cover.png', DEST/'thumbnails'/f'{release_slug}.png'),
             ('English captions', edit.work/'captions.srt', DEST/'captions'/f'{release_slug}.srt')]
    for _, source, target in items:
        if target.exists() and file_hash(source) != file_hash(target):
            raise RuntimeError(f'Existing delivery differs at {target}.')
    for _, source, target in items:
        if not target.exists():
            pending = target.with_suffix(target.suffix+'.pending')
            shutil.copyfile(source, pending)
            if file_hash(source) != file_hash(pending):
                raise RuntimeError(f'Copy check failed for {target}.')
            os.replace(pending, target)
    page = DEST/'YouTube Publishing.md'
    if REVISION:
        links = ' · '.join(f'[{name}](<{target.as_posix()}>)' for name, _, target in items)
        notes = page.read_bytes()
        heading = f'## {title}'.encode('utf-8')
        section = re.compile(rb'^'+re.escape(heading)+rb'\r?\n.*?(?=^## |\Z)',re.M|re.S)
        entry = section.search(notes)
        marker = b'### Revised picture master'
        if not entry:
            raise RuntimeError(f'Publishing entry is missing for {title}.')
        if marker not in entry.group(0):
            credit = ['[Poly Haven surfaces and sky](https://polyhaven.com/license)']
            if key=='a320':
                credit.append('[USGS National Map imagery](https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer)')
            addition = (f'\n\n### Revised picture master\n\n- {links}\n'
                        f'- {count/FPS:.2f}s. The moving phone-size picture review passed. '
                        f'Full decode passed. Mix {integrated:.1f} LUFS and {peak:.1f} dBTP.\n'
                        f'- Scene assets from {", ".join(credit)}.\n\n').encode('utf-8')
            updated = notes[:entry.start()] + entry.group(0).rstrip() + addition + notes[entry.end():]
            next_file = page.with_name('YouTube Publishing.nov30.pending')
            next_file.write_bytes(updated)
            if page.read_bytes() != notes:
                raise RuntimeError('Publishing notes were edited during delivery.')
            os.replace(next_file,page)
        print(items[0][2],flush=True)
        return
    if f'## {title}' not in page.read_text(encoding='utf-8-sig').splitlines():
        links = ' · '.join(f'[{name}](<{target.as_posix()}>)' for name, _, target in items)
        with page.open('a', encoding='utf-8') as note:
            note.write(f'\n\n## {title}\n\n{description}\n\n{tags} #MotionLAB\n\n'
                       f'- {links}\n- Direct mechanism Short, {count/FPS:.2f}s. '
                       f'Cover frame at {cover_at/FPS:.2f}s. Editorial score {score}.\n'
                       f'- Original Blender animation and Foley. Kokoro narration. '
                       f'Full decode passed. Mix {integrated:.1f} LUFS and {peak:.1f} dBTP.\n' +
                       ''.join(f'- [{name}]({url})\n' for name,url in sources))
    print(items[0][2], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('record','stills','proof','frames','audio','finish'))
    parser.add_argument('episodes', nargs='+', choices=EPISODES)
    args = parser.parse_args()
    for key in args.episodes:
        if args.mode == 'record':
            record(key)
        elif args.mode == 'audio':
            work = WORK/key
            plan = json.loads((work/'timing.json').read_text(encoding='utf-8'))
            print(build_audio(key,work,plan),flush=True)
        elif args.mode == 'finish':
            finish(key)
        else:
            render(key, args.mode)
            if args.mode == 'proof':
                review(key)
            time.sleep(1)
