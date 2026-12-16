"""Record, preview, and finish the three approved Motion LAB revisions."""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import shutil
import subprocess
import sys

from episodes import FPS, ROOT, SIZE


WORK = ROOT / 'renders/previews/motion-lab-approved-revisions'
ESCALATOR, SHIP, GUARDRAIL = 'comb-opening', 'tether-cutaway', 'guardrail-anchor'
EPISODES = {
    ESCALATOR: {
        'title': 'Why the Teeth on an Escalator Move',
        'slug': 'why-the-teeth-on-an-escalator-move-comb-opening',
        'cover': 'THESE YELLOW\nTEETH MOVE',
        'shots': (
            ('opening', 'Those yellow teeth just slid back.', 'Open tight on the comb as the orange block shifts it against the fixed gray seam.'),
            ('proof', 'That little movement trips a switch. The motor shuts off, and a brake slows the steps to a stop.', 'Widen into the aligned side cutaway and follow the comb, switch, brake, and step.'),
            ('replay', 'Watch that yellow edge again. The stop starts with the comb plate.', 'Replay from the same side and match back to the opening crop.'),
        ),
        'marks': {'switch': ('proof', 'trips a switch'), 'brake': ('proof', 'a brake'),
                  'stop': ('proof', 'to a stop')},
        'holds': (.55, .65, .98),
    },
    SHIP: {
        'title': 'Why This Spaceship Splits in Two',
        'slug': 'why-this-spaceship-splits-in-two-cabin-cutaway',
        'cover': 'WHY ARE THEY\nSTILL TIED TOGETHER?',
        'actions': (
            'Pull back from the amber cabin stripe to show both halves separating by two seconds.',
            'Show both tethers and the shared center before moving with the turning cabin.',
            'Reveal the canister in the same cabin, hold contact against the striped wall, and match the stripe into the opening.',
        ),
    },
    GUARDRAIL: {
        'title': 'Why This Guardrail Lets Go of Its Own Anchor',
        'slug': 'why-this-guardrail-lets-go-of-its-own-anchor',
        'cover': 'WHY DID THE\nANCHOR LET GO?',
        'shots': (
            ('opening', 'This guardrail just let go of its own anchor.', 'Open on the cable bracket separating from the rail at the striped terminal.'),
            ('side', 'Farther down the rail, a hit from the side leaves this cable attached. It holds the end of the rail to that post.', 'Show the farther-down side contact, then show the cable still attached at the end post.'),
            ('end', 'Now watch a hit on the end. The head slides down the rail, and the back of its guide pushes the release bracket.', 'Slow the moving head in one exposed side view as the guide pushes the bracket.'),
            ('proof', 'Watch the gap open. The cable comes free, and the head keeps going, kinking the rail as it moves.', 'Hold the same view through the gap, cable release, and kink, then match into the opening crop.'),
        ),
        'marks': {'side': ('side', 'a hit from the side'), 'impact': ('end', 'a hit on the end'),
                  'bracket': ('end', 'pushes the release bracket'), 'gap': ('proof', 'gap open'),
                  'kink': ('proof', 'kinking the rail')},
        'holds': (.40, .47, .44, .72),
    },
}

HANDOFF = {
    ESCALATOR: (
        'The orange block moves the yellow comb plate. Follow that small shift through the safety switch and brake.',
        '#Escalator #Engineering #HowItWorks #MotionLAB',
        'What other moving part of an escalator have you wondered about?',
        'KONE comb-plate test', 'https://konespares.com/tools/escalator-comb-plate-impact-fixture-test-kit/',
    ),
    SHIP: (
        'In Project Hail Mary, one wall of a tethered, rotating cabin becomes the floor. Follow the stripe and the canister. '
        'NASA tested the same basic tethered-spin principle at very low acceleration on Gemini XI.',
        '#ProjectHailMary #Space #Physics #Engineering #MotionLAB',
        'Which wall would you stand on as the cabin spins?',
        'NASA Gemini XI tether test', 'https://www.nasa.gov/history/55-years-ago-gemini-xi-achieves-one-orbit-rendezvous-record-altitude/',
    ),
    GUARDRAIL: (
        'A cable anchors this MFLEAT guardrail during qualifying side contact. In an end-on impact, '
        'the moving head releases that same anchor. The animation shows the bracket and the resulting gap.',
        '#RoadSafety #Engineering #HowItWorks #MotionLAB',
        'What other piece of roadside hardware should we open up?',
        'FHWA MFLEAT device description', 'https://highways.dot.gov/sites/fhwa.dot.gov/files/2022-07/cc143.pdf#page=5',
    ),
}


def prepare(key):
    work = WORK / key
    episode = EPISODES[key]
    if (work / 'timing.json').exists():
        return
    if key == SHIP:
        original = ROOT / 'renders/previews/motion-lab-3d-induction-wing-tires/film-tether'
        work.mkdir(parents=True, exist_ok=True)
        plan = json.loads((original / 'timing.json').read_text(encoding='utf-8'))
        for name in ('voice.wav', 'captions.srt'):
            shutil.copyfile(original / name, work / name)
        plan['count'] = plan['beats'][-1]['stop'] = 525
        plan['duration'] = plan['count'] / FPS
        plan['slug'] = episode['slug']
        for beat, action in zip(plan['beats'], episode['actions'], strict=True):
            beat['action'] = action
        voice_file = work / 'voice.wav'
        import wave
        with wave.open(str(voice_file), 'rb') as source:
            params = source.getparams()
            data = source.readframes(source.getnframes())
        with wave.open(str(voice_file), 'wb') as target:
            target.setparams(params)
            padding = round(plan['duration'] * params.framerate) - params.nframes
            target.writeframes(data + bytes(padding * params.sampwidth * params.nchannels))
        (work / 'timing.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding='utf-8')
    else:
        from induction_mode_a import record_mode_a
        record_mode_a(work, episode['title'], episode['slug'], episode['cover'],
                      episode['shots'], episode['marks'], episode['holds'])


def selection(plan):
    count = plan['count']
    focus = {0, 12, 29, 48, 59, count-1, count-14, *plan['events'].values()}
    focus.update(beat['frame'] for beat in plan['beats'])
    return sorted({*range(0, count, 3), *focus})


def assemble(key, kind):
    import av
    import numpy as np
    from PIL import Image, ImageDraw
    from mechanism_finish import (CYAN, GOLD, WHITE, RATE, Edit, add, check_voice_sync, cue_sound,
                                  encoded_review, levels, make_movie, master, measure, report, text,
                                  trim_audio, verify, write_wav, label as point_label)

    class RevisionEdit(Edit):
        def render(self, frame, layer=None, cover=False):
            with Image.open(self.frames / f'{frame:04}.jpg') as source:
                picture = source.convert('RGB')
            if kind.startswith('proof'):
                return picture
            row = self.anchors[str(frame)]
            draw = ImageDraw.Draw(picture)
            draw.line((73, 132, 123, 132), fill=CYAN, width=6)
            text(draw, 'THE MOTION LABS', (147,145),29,WHITE,'ls')
            if cover:
                for index, line in enumerate(self.plan['cover'].splitlines()):
                    text(draw,line,(73,263+index*74),61,GOLD if index==0 else WHITE,'ls')
                return picture
            label = row.get('label')
            if label and key==SHIP:
                point_label(draw,label,(775,690),row['points']['stripe'],GOLD)
            elif label:
                text(draw, label, (540, 270), 34, GOLD)
            page = bisect_right(self.page_starts, frame)-1
            if page>=0:
                start,end,line = self.pages[page]
                next_start = self.page_starts[page+1] if page+1<len(self.pages) else end+3
                if start<=frame<min(next_start,end+3):
                    text(draw,line,(540,1660),61)
            return picture

    work = WORK / key
    edit = RevisionEdit(key, kind, work=work)
    count = edit.plan['count']
    if not 0<count<=35*FPS:
        raise RuntimeError('Approved Short failed the 35-second export gate.')
    if kind.startswith('proof'):
        available = sorted(map(int,edit.anchors))
        repeat = [available[max(0,bisect_right(available,f)-1)] for f in range(count)]
        output = work / f'{kind}-muted.mp4'
        make_movie(edit,repeat,(432,768),output,software=True)
        with av.open(str(output)) as preview:
            assert not preview.streams.audio
            assert sum(1 for _ in preview.decode(video=0)) == count
        return

    from approved_revision_checks import check_picture, sound_cues
    motion = check_picture(key, edit.plan, edit.anchors)
    clock = np.arange(round(count*RATE/FPS))/RATE
    rng = np.random.default_rng(761)
    white = rng.uniform(-1,1,len(clock))
    noise = np.convolve(white,np.hanning(69)/34,mode='same')
    if key == ESCALATOR:
        events = edit.plan['events']
        running = np.clip((events['stop']-clock*FPS)/max(1,events['stop']-events['brake']),0,1)
        noise = .019*noise + running*(.014*noise + .018*np.sin(np.pi*192*clock))
    else:
        noise *= .030 if key == GUARDRAIL else .009
    mix = np.stack((noise,np.roll(noise,37)*.95),axis=1)
    cues = sound_cues(key,edit.plan)
    for frame, sample, pitch, gain in cues:
        add(mix,frame/FPS,cue_sound(sample,pitch,rng)*gain,-.08)
    edge = np.linspace(0,1,round(.045*RATE))[:,None]
    mix[:len(edge)] *= edge
    mix[-len(edge):] *= edge[::-1]
    foley = work/'foley.wav'
    audio = work/'delivery-audio.m4a'
    write_wav(foley,mix,RATE)
    (work/'foley-cues.json').write_text(json.dumps([{'frame':f,'cue':name} for f,name,_,_ in cues],indent=2),
                                       encoding='utf-8')
    trim_audio(master(foley,work/'voice.wav',work,count/FPS,control_foley=True),audio,count/FPS)
    pending = work/'encoding.mp4'
    make_movie(edit,range(count),SIZE,pending,audio,software=True)
    verify(pending,SIZE,FPS,count)
    sync = check_voice_sync(pending,edit)
    lufs,peak = levels(measure(pending))
    report(lufs,peak)
    picks = sorted({0,24,59,count-1,*(beat['frame'] for beat in edit.plan['beats']),
                    *edit.plan['events'].values()})
    encoded_review(pending,picks,work/'encoded-review.jpg',count)
    cover = {ESCALATOR:46,SHIP:61,GUARDRAIL:52}[key]
    edit.render(cover,cover=True).save(work/'cover.png')
    gpu = json.loads((edit.frames/'gpu.json').read_text(encoding='utf-8'))
    (work/'qa.json').write_text(json.dumps({'full_decode':'pass','duration':count/FPS,'frames':count,
                                         'lufs':lufs,'dbtp':peak,'voice_sync':sync,'picture':motion,
                                         'gpu':gpu,'cover_sec':cover/FPS},indent=2),encoding='utf-8')
    pending.replace(work/f'{edit.plan["slug"]}.mp4')


def deliver(key):
    from handoff import file_hash

    episode,work = EPISODES[key],WORK/key
    qa = json.loads((work/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode']!='pass' or qa['duration']>35 or abs(qa['lufs']+14)>1 or qa['dbtp']>-1:
        raise RuntimeError('The master failed its publishing checks.')
    folder = Path('C:/clipping/The motion lab')
    slug = episode['slug']
    files = (
        ('Current MP4',work/f'{slug}.mp4',folder/f'{slug}.mp4'),
        ('Cover',work/'cover.png',folder/'thumbnails'/f'{slug}.png'),
        ('English captions',work/'captions.srt',folder/'captions'/f'{slug}.srt'),
    )
    for _,source,destination in files:
        if destination.exists() and file_hash(source)!=file_hash(destination):
            raise RuntimeError(f'Delivery conflict at {destination}')
    for _,source,destination in files:
        if not destination.exists():
            staged=destination.with_suffix(destination.suffix+'.pending')
            shutil.copyfile(source,staged)
            if file_hash(source)!=file_hash(staged):
                raise RuntimeError(f'Incomplete delivery copy of {source.name}')
            staged.replace(destination)
    description,tags,question,source,url=HANDOFF[key]
    score,note={
        ESCALATOR:('9/10','The moving yellow edge establishes the hook, and the same seam marks the stop.'),
        SHIP:('8.5/10','The cutaway gives the fictional spin a visible payoff. Gemini XI is the historical parallel.'),
        GUARDRAIL:('8.5/10','The side and end tests set up the anchor release. The animation isolates the mechanism.'),
    }[key]
    links=' · '.join(f'[{label}](<{path.as_posix()}>)' for label,_,path in files)
    heading=f'## {episode["title"]}'
    credit='- Original Blender animation, local Kokoro narration and synthesized Foley.'
    if key==GUARDRAIL:
        credit+=' [Poly Haven surfaces and sky](https://polyhaven.com/license).'
    packet=(f'{heading}\n\n{description}\n\n{tags}\n\n- {links}\n'
            f'- {qa["duration"]:.2f}s at 1080 × 1920, 30 fps. Cover at {qa["cover_sec"]:.2f}s. '
            f'Full decode and narration sync passed. Mix {qa["lufs"]:.1f} LUFS and {qa["dbtp"]:.1f} dBTP.\n'
            f'- Editorial score {score}. {note}\n{credit}\n'
            f'- Pinned comment draft. {question}\n- [{source}]({url})\n')
    handoff = work/'publishing.md'
    previous_packet = handoff.read_text(encoding='utf-8').encode('utf-8') if handoff.exists() else b''
    registry=folder/'YouTube Publishing.md'
    existing=registry.read_bytes()
    updated=existing
    title=heading.encode('utf-8')
    if slug.encode('utf-8')+b'.mp4' not in existing:
        if title+b'\r\n' in existing or title+b'\n' in existing:
            start=existing.index(title)
            end=existing.find(b'\n## ',start+len(title))
            if end<0:
                end=len(existing)
            previous=existing[start+len(title):end].strip()
            updated=(existing[:start]+packet.encode('utf-8')+b'\n### Previous cut\n\n'+
                     previous+b'\n\n'+existing[end:])
        else:
            updated=existing.rstrip()+b'\n\n'+packet.encode('utf-8')
    elif previous_packet and previous_packet in existing:
        updated=existing.replace(previous_packet,packet.encode('utf-8'),1)
    if key==GUARDRAIL:
        old_title=b'## Why This Guardrail Has a Box That Eats Steel'
        superseded=b'Previous cut. The current candidate is [Why This Guardrail Lets Go of Its Own Anchor](#why-this-guardrail-lets-go-of-its-own-anchor).'
        if old_title in updated and superseded not in updated:
            updated=updated.replace(old_title,old_title+b'\n\n'+superseded,1)
    if updated!=existing:
        candidate=registry.with_suffix('.md.pending')
        candidate.write_bytes(updated)
        if registry.read_bytes()!=existing:
            raise RuntimeError('The publishing log changed while preparing the entry.')
        candidate.replace(registry)
    handoff.write_text(packet,encoding='utf-8')
    print(files[0][2],flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=EPISODES)
    parser.add_argument('stage',choices=('prepare','proof','proof-retake','proof-final','frames','finish','deliver',
                                        'review-proof','review-proof-retake','review-proof-final'))
    args = parser.parse_args()
    prepare(args.episode)
    if args.stage.startswith('proof') or args.stage=='frames':
        from mechanism_render import run
        plan = json.loads((WORK/args.episode/'timing.json').read_text(encoding='utf-8'))
        if not 0<plan['count']<=35*FPS:
            raise RuntimeError('The locked take and proof exceed the 35-second Short limit.')
        run(args.episode,args.stage,None if args.stage=='frames' else selection(plan))
    if args.stage.startswith('proof'):
        subprocess.run([sys.executable,'-u',__file__,args.episode,f'review-{args.stage}'],check=True)
    elif args.stage.startswith('review-proof') or args.stage=='finish':
        assemble(args.episode,'frames' if args.stage=='finish' else args.stage.removeprefix('review-'))
    elif args.stage=='deliver':
        deliver(args.episode)
