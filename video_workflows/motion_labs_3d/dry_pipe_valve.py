"""Produce the approved dry-pipe sprinkler differential valve Short."""

import argparse
import json
import shutil
import subprocess
import sys
import time
import wave

from episodes import FPS, ROOT

KEY = 'dry-pipe-valve'
WORK = ROOT / 'renders/previews/motion-lab-dry-pipe-valve' / KEY
TITLE = 'Why 20 PSI of Air Holds Back 100 PSI of Water'
SLUG = 'why-20-psi-of-air-holds-back-100-psi-of-water'
COVER = '25 PSI AIR.\n100 PSI WATER.'
SHOTS = (
    ('opening',
     'Why does your garage stop 100 PSI of water with 25 PSI of air before pipes freeze and burst?',
     'In a snowy parking-garage riser room, the technician cracks the upper drain while AIR 25 PSI and WATER 100 PSI gauges stay readable.'),
    ('naive',
     'Put equal areas face to face, and 100 PSI blasts straight through immediately.',
     'Scan into a matched 1:1 equal-area flap under 25 PSI air and 100 PSI water; water forces it open and frosts the upper pipe.'),
    ('differential',
     'Instead, this stepped clapper uses two rings: water pushes a small center, while air pushes six times wider.',
     'Register the side cutaway on the 6:1 stepped differential clapper, highlighting the 1x inner water seat and 6x outer air seat.'),
    ('trip',
     'Pop one sprinkler bulb, and escaping air drops that top force below the water.',
     'Heat shatters an overhead glass bulb, air bleeds below 17 PSI, and slowed water lifts the clapper into its bronze latch.'),
    ('proof',
     'Watch that clapper clear its latch—and flood the dry pipe.',
     'Return to 1.0x speed as water floods the clear dry pipe and sprays the open head, then glide back to the closed dial gauges.'),
)
MARKS = {
    'drain': ('opening', 'garage stop'),
    'freeze': ('opening', 'pipes freeze'),
    'blast': ('naive', 'blasts straight through'),
    'water_ring': ('differential', 'small center'),
    'air_ring': ('differential', 'six times wider'),
    'bulb': ('trip', 'sprinkler bulb'),
    'bleed': ('trip', 'escaping air drops'),
    'watch': ('proof', 'watch that clapper'),
    'flood': ('proof', 'flood the dry pipe'),
}


def phrase_captions():
    from blueprint_audio import srt_time

    phrases = (
        'Why does your garage', 'stop 100 PSI of water', 'with 25 PSI of air',
        'before pipes freeze and burst?',
        'Put equal areas', 'face to face,', 'and 100 PSI', 'blasts straight through immediately.',
        'Instead,', 'this stepped clapper', 'uses two rings:',
        'water pushes', 'a small center,', 'while air pushes', 'six times wider.',
        'Pop one sprinkler bulb,', 'and escaping air', 'drops that top force', 'below the water.',
        'Watch that clapper', 'clear its latch—and', 'flood the dry pipe.',
    )
    words = json.loads((WORK / 'words.json').read_text(encoding='utf-8'))
    if ' '.join(phrases) != ' '.join(item['word'] for item in words):
        raise RuntimeError('The caption phrases must match the locked take.')
    pages = []
    index = 0
    for phrase in phrases:
        end = index + len(phrase.split())
        first = srt_time(round(words[index]['start'] * FPS))
        last = srt_time(round(words[end - 1]['end'] * FPS))
        pages.append(f'{len(pages) + 1}\n{first} --> {last}\n{phrase}')
        index = end
    (WORK / 'captions.srt').write_text('\n\n'.join(pages) + '\n', encoding='utf-8')


def prepare():
    from induction_mode_a import record_mode_a

    path = WORK / 'timing.json'
    if not path.exists():
        record_mode_a(WORK, TITLE, SLUG, COVER, SHOTS, MARKS, (0.30, 0.45, 0.55, 0.55, 0.04), speed=1.0)
    plan = json.loads(path.read_text(encoding='utf-8'))
    frames = max(31 * FPS, plan['count'], plan['events']['flood'] + 105)
    if frames > 35 * FPS:
        raise RuntimeError(f'Take + proof hold ({frames} frames / {frames/FPS:.2f}s) exceeds 35.00s ceiling.')
    if not plan.get('picture_events'):
        audio = WORK / 'voice.wav'
        with wave.open(str(audio), 'rb') as source:
            params = source.getparams()
            samples = source.readframes(params.nframes)
        pad = round(params.framerate * frames / FPS) - params.nframes
        if pad > 0:
            pending = audio.with_suffix('.pending.wav')
            with wave.open(str(pending), 'wb') as target:
                target.setparams(params)
                target.writeframes(samples + bytes(pad * params.sampwidth * params.nchannels))
            pending.replace(audio)
        plan['count'] = plan['beats'][-1]['stop'] = frames
        plan['duration'] = frames / FPS
        trip = plan['beats'][3]
        proof = plan['beats'][4]
        bulb_pop = plan['events']['bulb'] + 4
        latch_click = proof['frame'] + 12
        pipe_full = plan['events']['flood'] + 24
        loop_start = frames - 42
        plan['picture_events'] = {
            'xray_start': plan['beats'][1]['frame'] - 6,
            'naive_open': plan['events']['blast'],
            'bulb_pop': bulb_pop,
            'clapper_lift': plan['events']['bleed'] + 4,
            'latch_click': latch_click,
            'pipe_full': pipe_full,
            'loop_start': loop_start,
            'last': frames - 1,
        }
        path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding='utf-8')
    phrase_captions()
    print(f'Picture and natural-paced voice budget {plan["count"]/FPS:.2f}s ({plan["count"]} frames)', flush=True)


def selection(plan, stills):
    event = plan['events']
    picture = plan['picture_events']
    count = plan['count']
    spots = {
        0, 20, 45, 59,
        plan['beats'][1]['frame'], event['blast'], picture['naive_open'] + 18,
        plan['beats'][2]['frame'], event['water_ring'], event['air_ring'],
        plan['beats'][3]['frame'], picture['bulb_pop'], picture['clapper_lift'],
        plan['beats'][4]['frame'], picture['latch_click'], picture['pipe_full'],
        picture['loop_start'], count - 1,
    }
    if stills:
        return sorted(spots)
    return sorted({
        *range(0, count, 4),
        *range(0, 60),
        *range(picture['bulb_pop'] - 6, picture['latch_click'] + 12),
        *range(count - 24, count),
        *spots,
    })


def render_frames(run, plan):
    while run(KEY, 'frames', frame_limit=48):
        time.sleep(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=(
        'prepare', 'stills', 'stills-lighting', 'proof', 'proof-retake',
        'frames', 'finish', 'deliver', 'review-proof', 'review-proof-retake'
    ))
    stage = parser.parse_args().stage
    if stage == 'prepare':
        prepare()
    elif stage in ('frames', 'proof', 'proof-retake') or stage.startswith('stills'):
        from mechanism_render import run

        plan = json.loads((WORK / 'timing.json').read_text(encoding='utf-8'))
        if stage == 'frames':
            render_frames(run, plan)
        else:
            stills = stage.startswith('stills')
            run(KEY, stage, selection(plan, stills))
            if not stills:
                subprocess.run([sys.executable, '-u', __file__, f'review-{stage}'], check=True)
    else:
        from dry_pipe_valve_finish import assemble, deliver

        if stage == 'deliver':
            deliver()
        else:
            assemble('frames' if stage == 'finish' else stage.removeprefix('review-'))


if __name__ == '__main__':
    main()
