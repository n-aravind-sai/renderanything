"""Stage, render, and finish the approved Motion LAB CatchNet Short."""

import argparse
from bisect import bisect_right
import json
import os
from pathlib import Path
import shutil
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from blender_comfy_pilot import WORKFLOW_JSON, _call_blender
from catchnet_voice import SLUG, TITLE, WORK
from comfy_bridge import managed_server, run_prompt_guarded
from episodes import FPS, ROOT, SIZE
from gpu_guard import START_MEMORY_MIB, sample_gpu
from motion_lab_type import AMBER, WHITE, _draw, caption, cover_title, face, wordmark


sys.path.append(str(ROOT/'video_workflows'))
SCENE = WORK/'scene.blend'
PLATE = WORK/'comfy_backplate'/'0000.png'
REVIEW_FRAMES = (9, 24, 52, 262, 381, 469, 718, 805, 857)
COVER_FRAME = 52


def blender(stage, statements, saved=True):
    cli = WORK/f'{stage}-cli'
    cli.mkdir(parents=True, exist_ok=True)
    if saved:
        seed = cli/'input.blend'
        if not seed.is_file():
            os.link(SCENE, seed)
    _call_blender(cli, [f'import catchnet_scene as c; {statement}' for statement in statements])


def stills():
    blender('build-stills', [f'c.build({str(SCENE)!r})',
            f'c.capture({str(WORK/"stills-revised")!r}, {REVIEW_FRAMES}, 45)',
            f'c.capture({str(WORK/"indirect-revised")!r}, (52, 469, 749), 45, indirect=True)'], saved=False)


def landscape():
    blender('outdoor-guide', [f'c.guide({str(WORK)!r})'])
    generate_landscape(PLATE)


def landscape_polish():
    generate_landscape(WORK/'landscape-study'/'0000.png', natural=True)


def generate_landscape(destination, *, natural=False):
    workflow = json.loads(WORKFLOW_JSON.read_text(encoding='utf-8'))
    workflow['9']['inputs']['text'] = (
        'natural documentary photography of distant conifer slopes at Teton Pass Wyoming, '
        'dark green lodgepole pine forest, pale exposed rock in places, midsummer sunny midday, '
        'clean blue sky and natural atmospheric perspective, American Rocky Mountains. Empty landscape.')
    workflow['10']['inputs']['text'] = (
        'road, lane markings, machines, automobile, truck, people, lettering, signs, watermark, '
        'buildings, rails, motion blur, distorted perspective, cartoon, night, snow')
    workflow['12']['inputs'].update(denoise=.48, seed=378618)
    if natural:
        workflow['9']['inputs']['text'] = (
            'photoreal outdoor documentary photograph of a densely forested slope in Teton Pass Wyoming, '
            'many natural dark green lodgepole pines growing on an uninterrupted brown-green hillside, '
            'fine branched conifer needles, small pale limestone flecks and patchy summer grass, '
            'sunlit mountain air, distant scenery beyond the roadside, consistent midday sun')
        workflow['10']['inputs']['text'] += ', lowpoly tree, polygon, faceted tree, checkerboard terrain'
        workflow['11']['inputs'].update(strength=.40, end_percent=.73)
        workflow['12']['inputs'].update(denoise=.75, seed=520914)
    if sample_gpu().used_mib >= START_MEMORY_MIB:
        raise RuntimeError('The Blender render has not released the GPU.')
    with managed_server(log_dir=destination.parent):
        _, status = run_prompt_guarded(workflow, [('4','image',WORK/'room_base'/'catchnet-rgb.png'),
            ('5','image',WORK/'room_depth'/'catchnet-depth.png')], '17', destination,
            destination.parent, timeout=120)
    if status.get('after_free_mib', START_MEMORY_MIB) >= START_MEMORY_MIB:
        raise RuntimeError('ComfyUI did not confirm GPU memory release.')
    with Image.open(destination) as plate:
        assert plate.size == SIZE
    print('ComfyUI background verified:', status, flush=True)


def take():
    return json.loads((WORK/'timing.json').read_text(encoding='utf-8'))


class Picture:
    def __init__(self, folder, *, titles=False, size=SIZE):
        self.folder, self.size, self.titles = folder, size, titles
        self.count = take()['count']
        self.frames = sorted(int(p.stem) for p in folder.glob('*.png'))
        self.opaque_frames = 0
        with Image.open(PLATE) as source:
            self.background = source.convert('RGBA').resize(size, Image.Resampling.LANCZOS)
        self.beats = take()['beats']
        words = json.loads((WORK/'words.json').read_text(encoding='utf-8'))
        self.pages = []
        page = []
        for word in words:
            if page and (len(page) >= 4 or page[-1]['word'].endswith(('.', '?'))
                         or word['start'] - page[-1]['end'] > .25):
                self.pages.append(page)
                page = []
            page.append(word)
        self.pages.append(page)
        self.starts = [p[0]['start'] for p in self.pages]

    def cast(self, selected):
        return {}

    def render(self, frame, cast=None, cover=False):
        index = max(0, bisect_right(self.frames, frame)-1)
        with Image.open(self.folder/f'{self.frames[index]:04}.png') as source:
            truth = source.convert('RGBA')
        if truth.size != self.size:
            truth = truth.resize(self.size, Image.Resampling.LANCZOS)
        mask = truth.getchannel('A').point([0]*255+[255])
        if not mask.getbbox():
            raise RuntimeError(f'Frame {frame} has an empty opaque foreground.')
        image = Image.alpha_composite(self.background, truth).convert('RGB')
        error = ImageChops.difference(image, truth.convert('RGB'))
        if ImageChops.multiply(error, Image.merge('RGB', [mask]*3)).getbbox():
            raise RuntimeError(f'Frame {frame} changed inside the opaque foreground.')
        self.opaque_frames += 1
        if self.titles:
            if cover:
                image = image.crop((22, 282, 832, 1722)).resize(SIZE, Image.Resampling.LANCZOS)
            draw = ImageDraw.Draw(image)
            wordmark(draw)
            if cover:
                cover_title(draw, ('BRAKES FAILED',))
                return image
            if self.beats[1]['frame'] <= frame < self.beats[1]['frame'] + 61:
                _draw(draw, (987, 262), 'Teton Pass, Wyoming', face(41, 'SemiBold'), WHITE, 'rs')
            if self.beats[2]['frame'] <= frame < self.beats[2]['frame'] + 61:
                _draw(draw, (987, 262), 'Slow-motion cutaway', face(41, 'SemiBold'), AMBER, 'rs')
            start = bisect_right(self.starts, frame/FPS)-1
            if start >= 0 and frame/FPS <= self.pages[start][-1]['end'] + .07:
                caption(draw, ' '.join(word['word'] for word in self.pages[start]))
        return image


def proof():
    count = take()['count']
    frames = sorted({*range(0, count, 4), *range(0, 61), *range(count-15, count), *REVIEW_FRAMES})
    statements = [f'c.capture({str(WORK/"proof")!r}, {frames[i:i+48]!r}, 35, truth=True)'
                  for i in range(0, len(frames), 48)]
    blender('proof', statements)
    review()


def review():
    from pilatus_rtx_finish import contact_sheet, make_movie

    picture = Picture(WORK/'proof', size=(378,672))
    make_movie(picture, range(picture.count), (378,672), WORK/'proof-muted.mp4', software=True)
    contact_sheet(picture, REVIEW_FRAMES, WORK/'proof-contact-sheet.jpg')


def loop_proof():
    from pilatus_rtx_finish import make_movie

    count = take()['count']
    numbers = [*range(0, 8), *range(count-11, count)]
    folder = WORK/'loop-proof'
    blender('loop-proof', [f'c.build({str(SCENE)!r})',
                           f'c.capture({str(folder)!r}, {numbers!r}, 35, truth=True)'], saved=False)
    picture = Picture(folder, size=(378,672))
    first, last = picture.render(0), picture.render(count-1)
    if ImageChops.difference(first, last).getbbox():
        raise RuntimeError('The pier must cover the same image at both sides of the loop.')
    make_movie(picture, [*numbers[8:], *numbers[:8]], (378,672), WORK/'proof-loop-muted.mp4', software=True)


def render_frames():
    count = take()['count']
    folder = str(WORK/'truth')
    statements = [f'c.capture({folder!r}, {list(range(i, min(i+42,count)))!r}, truth=True)'
                  for i in range(0, count, 42)]
    blender('render', statements)


def sound(plan):
    from finish import RATE, add, cue_sound, master, trim_audio, write_wav

    count = plan['count']
    size = round(count * RATE / FPS)
    clock = np.arange(size, dtype=np.float64)/RATE
    rng = np.random.default_rng(34091)
    wind = np.convolve(np.pad(rng.uniform(-1,1,size), (38,38), mode='wrap'),
                       np.hanning(77)/39, mode='valid')
    duration = count/FPS
    loop_start = plan['beats'][-1]['frame']/FPS
    progress = np.clip(clock/(loop_start-.3), 0, 1)
    wheel = np.sin(np.cumsum((23 + 16*(1-progress))/RATE)*np.pi*2)
    motion = (1-progress)**1.45
    road = motion*(.019*wheel + wind*.070)
    road *= np.clip(clock/.22, 0, 1)
    # Wrap only stationary air. The moving truck effects belong to the corresponding action.
    bed = np.stack((.033*wind+road, .031*np.roll(wind, 27)+road*.91), axis=1)
    scrape_time = np.clip((clock-.70)/(loop_start-.92), 0, 1)
    scrape = .029*np.sin(2*np.pi*(195*clock + 30*np.sin(clock*1.29)))*np.sin(np.pi*scrape_time)**.66
    bed[:, 0] += scrape
    bed[:, 1] += scrape*.74
    cues = [(19, 'thud', 84, .50), (28, 'metal', 136, .32),
            (plan['beats'][1]['frame']+7,'catch', 178,.22),
            (plan['beats'][2]['frame']+9,'metal', 188,.24),
            (plan['beats'][-1]['frame']-8,'catch',128,.12)]
    for frame, cue, pitch, gain in cues:
        add(bed, frame/FPS, cue_sound(cue, pitch, rng)*gain, -.08)
    write_wav(WORK/'foley.wav', bed, RATE)
    audio = WORK/'delivery-audio.m4a'
    if audio.is_file():
        return audio
    trim_audio(master(WORK/'foley.wav', WORK/'voice.wav', WORK, duration, control_foley=True),
               audio, duration)
    return audio


def finish():
    from finish import encoded_review, levels, measure
    from pilatus_rtx_finish import make_movie
    from render import verify

    plan = take()
    count = plan['count']
    assert count <= 35*FPS
    picture = Picture(WORK/'truth', titles=True)
    if picture.frames != list(range(count)):
        raise RuntimeError('The master needs every Blender frame.')
    audio = sound(plan)
    pending = WORK/'master-building.mp4'
    make_movie(picture, range(count), SIZE, pending, audio, software=True)
    verify(pending, SIZE, FPS, count)
    lufs, peak = levels(measure(pending))
    if abs(lufs+14) > 1 or peak > -1:
        raise RuntimeError(f'Unexpected final audio levels: {lufs} LUFS, {peak} dBTP.')
    picture.render(COVER_FRAME, cover=True).save(WORK/'cover.png')
    encoded_review(pending, [*REVIEW_FRAMES, count-1], WORK/'encoded-review.jpg', count)
    master = WORK/f'{SLUG}.mp4'
    pending.replace(master)
    (WORK/'qa.json').write_text(json.dumps({
        'frames':count, 'fps':FPS, 'runtime': count/FPS, 'lufs':lufs, 'dbtp':peak,
        'foreground_frames_verified':count, 'full_decode':'pass', 'loop_split_sample':plan['split_sample'],
        'gpu':json.loads((WORK/'truth'/'gpu.json').read_text(encoding='utf-8')),
    }, indent=2), encoding='utf-8')
    print(f'Export verified: {master}', flush=True)


def handoff():
    qa = json.loads((WORK/'qa.json').read_text(encoding='utf-8'))
    if qa['full_decode'] != 'pass' or qa['runtime'] > 35 or qa['foreground_frames_verified'] != qa['frames']:
        raise RuntimeError('The CatchNet Short has not passed its delivery checks.')
    destination = Path('C:/clipping/The motion lab')
    video = destination/f'{SLUG}.mp4'
    cover = destination/'thumbnails'/f'{SLUG}.png'
    captions = destination/'captions'/f'{SLUG}.srt'
    ledger = destination/'YouTube Publishing.md'
    old = ledger.read_text(encoding='utf-8-sig')
    heading = f'## {TITLE}'
    entry = f'''{heading}

A runaway truck hits a cable net at Teton Pass, Wyoming. This animated cutaway follows the net into the roadside box, where staggered pins bend steel tape to slow the truck.

#Engineering #RunawayTruckRamp #TetonPass #HowItWorks #MotionLAB

- [MP4](<{video.as_posix()}>) · [Cover](<{cover.as_posix()}>) · [English captions](<{captions.as_posix()}>)
- Mode B, {qa['runtime']:.2f}s at 1080 × 1920 and 30 fps. Cover at {COVER_FRAME/FPS:.2f}s. Editorial pitch score 9.5/10.
- H.264 video and 48 kHz stereo AAC. Full decode passed. Mix {qa['lufs']:.1f} LUFS and {qa['dbtp']:.1f} dBTP.
- Original Blender mechanism and animation, ComfyUI landscape, local Kokoro voice, and synthesized Foley. The cutaway illustrates the mechanism and compresses the motion for clarity.
- Pinned comment draft. Before the box opened, what did you think was absorbing the truck's energy?
- [WYDOT Teton Pass site and operation](https://safepass.wyoroad.info/education)
- [WYDOT CatchNET mechanism diagram](https://wyoroad.info/highway/TruckInfo/US16factsheet.pdf#page=1)
- [WYDOT vehicle arrestor test](https://www.youtube.com/watch?v=JwGdCpnMWkc)
'''
    for source, target in ((WORK/f'{SLUG}.mp4', video), (WORK/'cover.png', cover), (WORK/'captions.srt', captions)):
        target.parent.mkdir(exist_ok=True)
        if target.exists() and target.read_bytes() != source.read_bytes():
            raise FileExistsError(f'A different delivery already exists at {target}.')
        if not target.exists():
            pending = target.with_name(f'{target.name}.catchnet-pending')
            shutil.copyfile(source, pending)
            pending.replace(target)
        assert target.stat().st_size == source.stat().st_size
    if heading not in old.splitlines():
        with ledger.open('a', encoding='utf-8') as file:
            file.write('\n\n'+entry)
    assert heading in ledger.read_text(encoding='utf-8-sig').splitlines()
    (WORK/'publishing.md').write_text(entry, encoding='utf-8')
    print(f'Delivered {video}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    stages = {fn.__name__:fn for fn in (stills, landscape, landscape_polish, proof, review, loop_proof,
                                     render_frames, finish, handoff)}
    parser.add_argument('stage', choices=stages)
    stages[parser.parse_args().stage]()
