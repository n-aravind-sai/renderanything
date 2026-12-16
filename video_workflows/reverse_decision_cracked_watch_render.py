"""Render, review, and verify the six Cracked Watch Shorts without changing vNext."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

import master_audio
from render import encode, verify
from reverse_decision_cracked_watch import (CLUE, EPISODES, FORK, FPS, H, NEXT, RETURN, SAVE, STRIKE,
                                            TOTAL, VISION, W, cue_frame, solve_input)
from reverse_decision_cracked_watch_art import BONE, INK, PAPER, R, faces, font, shot
from reverse_decision_vnext_audio import Foley, Note, mix_motion


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'renders' / 'reverse-decision' / 'the-cracked-watch'
EXPORT = (1080, 1920)
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')
CHECKS = (0, 34, 60, 61, 62, 76, 88, 120, 162, 181, 197, 198, 209, 222, 223, 224, 249, 286, 348, 382, 430, 502, 538, 539)
COVERS = (221, 81, 73, 222, 78, 91)


def rig():
    input_path = WORK / 'rig-input.json'
    output_path = WORK / 'rig-frames.json'
    input_path.write_text(json.dumps({ep.number: [solve_input(ep.number, *cue_frame(f)) for f in range(TOTAL)]
                                      for ep in EPISODES}), encoding='utf-8')
    subprocess.run([str(BLENDER), '-b', '-t', '4', '--python-exit-code', '1', '--python',
                    str(Path(__file__).with_name('reverse_decision_cracked_watch_rig.py')), '--',
                    str(input_path), str(output_path)], check=True)


def sound(ep, folder):
    i = ep.number - 23
    motif = (74,73,71,69,66,64)[i]
    payoff = (250, SAVE, 235, SAVE, 257, SAVE)[i]
    effects = [Foley(STRIKE, ep.impact, -12, .20), Foley(payoff, ep.saved, -12, .14),
               Foley(41, 'foley-paper-touch' if i == 1 else 'impact-light-soft', -21, -.16, .92),
               Foley(VISION, 'notification-failure-low', -15, 0, 1-i*.05),
               Foley(VISION+17, 'reverse-whoosh-short-strong' if i<3 else 'reverse-whoosh-short-soft', -14, -.10, 1),
               Foley(CLUE+31, 'click-latch-soft', -20, .25, 1.25),
               Foley(NEXT+2, 'foley-paper-slide', -18, -.12, .83)]
    follow = (
        ((80,'click-latch-light'),(91,'impact-light-soft'),(250,'click-latch-soft')),
        ((74,'foley-paper-slide'),(84,'foley-paper-touch'),(238,'foley-paper-slide')),
        ((76,'impact-light-firm'),(93,'click-latch-soft'),(240,'reverse-whoosh-short-soft')),
        ((82,'impact-light-hard'),(229,'mechanical-latch-light'),(281,'click-latch-firm')),
        ((72,'impact-light-soft'),(253,'mechanical-latch-light'),(281,'mechanical-latch-heavy')),
        ((96,'reverse-whoosh-short-soft'),(113,'notification-failure-low'),(241,'click-latch-soft')),
    )[i]
    effects.extend(Foley(f, cue if cue != 'click-latch-light' else 'click-latch-soft', -17, .23) for f,cue in follow)
    if i > 0:
        effects.extend((Foley(37,'data-tick',-17,-.20,1.1),Foley(43,'data-tick',-19,-.10,.86),
                        Foley(CLUE+64,'data-tick',-16,-.13, .87)))
    notes = [Note(0,motif-12,21,-19,'bell'), Note(18,motif-5,16,-21,'pluck',-.16),
             Note(36,motif-2,27,-17,'bell',.08), Note(49,motif,13,-20,'pluck',.13),
             Note(STRIKE,motif-22,38,-14,'chip'), Note(83,motif-13,23,-17,'pluck',.17),
             Note(112,motif-17,28,-22,'bell'), Note(135,motif-23,16,-23,'bell'),
             Note(RETURN,motif,13,-16,'bell',-.09), Note(RETURN+13,motif-7,10,-20,'pluck',-.14),
             Note(payoff,motif-12,36,-15,'chip',.13), Note(payoff+24,motif-7,23,-18,'pluck'),
             Note(272,motif+2,30,-19,'bell',.16), Note(305,motif-2,20,-21,'pluck'),
             Note(383,motif+3,46,-16,'bell',.20), Note(432,motif-3,40,-19,'bell',-.16),
             Note(467,motif-12,31,-21,'pluck'), Note(538,motif-24,4,-22,'pluck')]
    notes.extend(Note(f,motif + 9-j*4,10,-19,'chip' if i<3 else 'bell',pan)
                 for j,(f,pan) in enumerate(zip((165,170,174,179),(-.24,.21,-.16,.12),strict=True)))
    return mix_motion(folder, TOTAL, FPS, effects, notes, (), 382)


def picture(ep, frame, baked, heads, first):
    original, reveal = shot(ep,frame,baked,heads)
    if reveal is None:
        return original
    # Slide an inked page edge over the ending. Its printed panel is the opening image.
    edge = round(W*(1-reveal))
    original.paste(first.crop((edge,0,W,H)),(edge,0))
    d=ImageDraw.Draw(original)
    d.polygon(((max(0,edge-18),0),(edge+3,0),(edge+3,H),(max(0,edge-8),H)),fill=INK)
    d.line((edge+4,72,edge+4,803),fill='#dec69e',width=2)
    return original


def sheet(stills, path, cols=6, width=145):
    height=round(width*H/W)
    canvas=Image.new('RGB',(width*cols,(height+24)*((len(stills)+cols-1)//cols)),INK)
    d=ImageDraw.Draw(canvas)
    for j,(frame, image) in enumerate(stills):
        x,y=j%cols*width,j//cols*(height+24)
        canvas.paste(image.resize((width,height),R.LANCZOS),(x,y+24))
        d.text((x+6,y+4),f'{frame:03} / {frame/FPS:.2f}s',fill=BONE,font=font(13))
    canvas.save(path)


def cover(ep, image, path):
    image=image.copy()
    d=ImageDraw.Draw(image)
    d.rectangle((24,72,516,235),fill=INK,outline='#b88e79',width=2)
    d.text((51,94),'REVERSE DECISION',fill='#dfad83',font=font(19,True))
    for j,line in enumerate(ep.cover):
        d.text((49,117+j*51),line,fill=PAPER,stroke_width=1,stroke_fill=PAPER,font=font(51,True))
    image.resize(EXPORT,R.LANCZOS).save(path,optimize=True)


def episode(ep, baked, heads, preview):
    prefix=f'{ep.number}-{ep.slug}'
    folder=WORK/prefix
    folder.mkdir(exist_ok=True)
    first=shot(ep,0,baked,heads)[0]
    fork=shot(ep,FORK,baked,heads)[0]
    restored=shot(ep,RETURN,baked,heads)[0]
    if ep.number <=25:
        # The HUD changes as it empties and refills. Leave it out of the pose comparison.
        fork= fork.crop((0,165,W,H))
        restored=restored.crop((0,165,W,H))
    assert fork.tobytes()==restored.tobytes(), f'{ep.number}: branch starts on a changed pose'
    assert picture(ep,TOTAL-1,baked,heads,first).tobytes()==first.tobytes()
    samples={f:picture(ep,f,baked,heads,first) for f in CHECKS}
    sheet(list(samples.items()),folder/'contact-review.png')
    if preview:
        contact = (*range(57,89), *range(218,251))
        sheet([(n,picture(ep,n,baked,heads,first)) for n in contact],folder/'consecutive-contacts.png',cols=13,width=96)
        return
    print(ep.title,flush=True)
    cover(ep,picture(ep,COVERS[ep.number-23],baked,heads,first),folder/f'{prefix}-cover.png')
    output=folder/f'{prefix}.mp4'
    with TemporaryDirectory(dir=folder) as staging:
        staging=Path(staging)
        audio=sound(ep,staging)
        candidate=staging/output.name
        encode(candidate,audio,(samples[f] if f in samples else picture(ep,f,baked,heads,first) for f in range(TOTAL)),
               (W,H),EXPORT,FPS,scaling='lanczos')
        verify(candidate,EXPORT,FPS,TOTAL)
        loudness, peak = master_audio.levels(master_audio.measure(candidate))
        assert -15 <= loudness <= -13 and peak <= -1, (ep.number,loudness,peak)
        candidate.replace(output)
    with output.open('rb') as master:
        checksum = hashlib.file_digest(master,'sha256').hexdigest()
    (folder/'verification.json').write_text(json.dumps({
        'format':'1080x1920 30fps H.264 / 48 kHz stereo AAC', 'frames':TOTAL, 'full_decode':True,
        'loudness_lufs':loudness, 'peak_dbtp':peak, 'matched_return_pose':True, 'matched_loop_frame':True,
        'sha256':checksum,
    },indent=2),encoding='utf-8')


def script(path):
    cue_rows=(
        'stone scrape → key rattle → drain ping → palm catch',
        'paper lift → fence flutter → thumb press → soft rustle',
        'chain strain → sign strike → key rattle → overhead sweep',
        'latch strain → door slam → boot thud → clean key turn',
        'pendulum tick → brass strike → held silence → cover scrape',
        'reverse tick → shadow sweep → palm contact → sustained light',
    )
    intro=("# Reverse Decision — The Cracked Watch\n\n"
           "Six 18-second vertical inked-comic Shorts. Dialogue-free. The same backwards tick, key, cat, and branching crack carry through the arc. "
           "Shots use a matched return to frame 36. The contact in the future vision is at frame 61, 25 frames after that decision pose. "
           "The 45-frame quick-load shows the memory clearing. Its appearance shifts from VHS to a watch-like trace as he understands the warning.\n\n")
    blocks=[]
    for ep, cue in zip(EPISODES,cue_rows,strict=True):
        blocks.append(f"## {ep.number} · {ep.title}\n\n"
                      "| Time | Picture and action |\n| --- | --- |\n"
                      f"| 0.00–1.20 | {ep.hook} |\n"
                      f"| 1.20–5.10 | Future glimpse. {ep.future} |\n"
                      "| 5.10–6.60 | Freeze on the consequence, step back through four poses, and clear back to the same decision pose. |\n"
                      f"| 6.60–11.63 | {ep.change} |\n"
                      f"| 11.63–17.13 | {ep.clue} |\n"
                      "| 17.13–18.00 | Turn the inked page back to the opening panel. |\n\n"
                      f"**Foley** · {cue}.\n")
    path.write_text(intro+'\n'.join(blocks),encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--episode',type=int,choices=range(23,29))
    parser.add_argument('--rebake',action='store_true')
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    WORK.mkdir(parents=True,exist_ok=True)
    script(WORK/'The Cracked Watch - Scripts.md')
    if args.rebake or not (WORK/'rig-frames.json').exists():
        rig()
    tracks=json.loads((WORK/'rig-frames.json').read_text(encoding='utf-8'))
    head_dir=WORK/'cast'
    head_dir.mkdir(exist_ok=True)
    heads=faces(head_dir)
    for ep in EPISODES:
        if args.episode is None or ep.number == args.episode:
            episode(ep,tracks[str(ep.number)],heads,args.preview)


if __name__=='__main__':
    main()
