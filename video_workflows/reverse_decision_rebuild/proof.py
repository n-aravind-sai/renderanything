"""Render the first Reverse Decision workflow rebuild proof and its model sheet."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from faces import sprites
from ink import H, INK, LANCZOS, PAPER, W, fonts, grip, hero, scene, sleeve, watch


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUTPUT=ROOT/'renders'/'reverse-decision'/'workflow-rebuild-proof'
BLENDER=Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')
FRAMES,FPS=240,30
EXPORT=(1080,1920)
REVIEW=(0,13,27,51,71,97,128,152,176,203,239)

sys.path.insert(0,str(HERE.parent))
from render import encode, verify
from reverse_decision_vnext_audio import Foley, Note, mix_motion


def cue_sheet(work):
    effects=[Foley(34,'foley-paper-touch',-22,-.14,.94),
             Foley(71,'click-latch-soft',-14,-.03,1.13),
             Foley(77,'foley-paper-slide',-19,.07,.89),
             Foley(100,'data-tick',-15,.16,1),
             Foley(117,'data-tick',-16,.27,.98),
             Foley(129,'data-tick',-18,.28,.91),
             Foley(151,'reverse-whoosh-short-soft',-17,.33,.78),
             Foley(175,'click-latch-soft',-20,.27,.83)]
    music=[Note(7,52,38,-20,'pluck',-.19), Note(30,59,32,-19,'bell',-.08),
           Note(48,62,28,-21,'pluck',.14), Note(71,67,43,-15,'bell',.03),
           Note(80,55,42,-20,'bell',-.12), Note(100,71,24,-19,'bell',.18),
           Note(115,64,35,-22,'pluck',.14), Note(142,53,36,-18,'bell',.3),
           Note(156,60,59,-16,'bell',.11), Note(172,61,35,-20,'bell',.35),
           Note(191,48,45,-14,'bell',-.2), Note(216,55,23,-20,'pluck',.12)]
    return mix_motion(work,FRAMES,FPS,effects,music,(),143)


def contact_sheet(poses,heads):
    _,_,mono=fonts()
    cols=4
    xsize,ysize=180,320
    sheet=Image.new('RGB',(cols*xsize,3*(ysize+29)),INK)
    marks=ImageDraw.Draw(sheet)
    for i, frame in enumerate(REVIEW):
        x,y=i%cols*xsize,i//cols*(ysize+29)
        sheet.paste(scene(poses[frame],heads,frame).resize((xsize,ysize),LANCZOS),(x,y+29))
        marks.text((x+9,y+4),f'{frame/FPS:4.2f} s · {frame:03}',fill=PAPER,font=mono)
    sheet.save(OUTPUT/'contact-and-shadow-review.png')


def model_sheet(poses,heads):
    big,label,mono=fonts()
    sheet=Image.new('RGB',(1260,970),'#ead4ac')
    d=ImageDraw.Draw(sheet)
    d.rectangle((24,24,1235,945),outline='#534051',width=3)
    d.text((52,49),'Reverse Decision · character proof',fill=INK,font=big)
    d.text((54,110),'One head design through three views. One fixed arm length through the reach.',fill='#634959',font=label)
    for i,name in enumerate(('Front','Three-quarter','Profile')):
        x=69+409*i
        d.rounded_rectangle((x,171,x+286,467),radius=13,fill='#d8bb94',outline='#8b6f62',width=2)
        d.line((x+19,318,x+266,318),fill='#b69477',width=2)
        head=heads[i].resize((225,246),LANCZOS)
        sheet.paste(head,(x+30,178),head)
        d.text((x+24,428),name,font=label,fill=INK)
    for i,(name,n) in enumerate((('Rest',12),('Reach',53),('Grip',71),('Hold',122))):
        x=45+300*i
        d.rounded_rectangle((x,507,x+277,901),radius=13,fill='#dbc098',outline='#8b6f62',width=2)
        card=Image.new('RGB',(W,H),'#dbc098')
        art=ImageDraw.Draw(card)
        hero(card,art,poses[n],heads,n)
        sleeve(art,poses[n])
        grip(art,poses[n])
        if n >= 71:
            watch(art,poses[n],n)
            grip(art,poses[n],top=True)
        for px,py in (poses[n][key] for key in ('shoulder','elbow','wrist')):
            art.ellipse((px-4,py-4,px+4,py+4),fill='#fff0bb',outline='#533641',width=2)
        portrait=card.crop((44,442,391,1092)).resize((188,352),LANCZOS)
        sheet.paste(portrait,(x+34,513))
        d.text((x+18,865),name,font=label,fill=INK)
    d.text((55,918),'The three joint markers show the shoulder, elbow and wrist.',fill='#634959',font=mono)
    sheet.save(OUTPUT/'character-model-sheet.png')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebake',action='store_true')
    parser.add_argument('--stills',action='store_true')
    args=parser.parse_args()
    OUTPUT.mkdir(parents=True,exist_ok=True)
    data=OUTPUT/'poses.json'
    if args.rebake or not data.is_file():
        subprocess.run([str(BLENDER),'-b','-t','3','--python-exit-code','1','--python',str(HERE/'blender_stage.py'),
                        '--',str(OUTPUT)],check=True)
    poses=json.loads(data.read_text(encoding='utf-8'))
    heads=sprites(OUTPUT)
    model_sheet(poses,heads)
    contact_sheet(poses,heads)
    if args.stills:
        return
    with TemporaryDirectory(dir=OUTPUT) as scratch:
        scratch=Path(scratch)
        mix=cue_sheet(scratch)
        master=scratch/'reverse-decision-workflow-proof.mp4'
        encode(master,mix,(scene(row,heads,f) for f,row in enumerate(poses)),(W,H),EXPORT,FPS,scaling='lanczos')
        verify(master,EXPORT,FPS,FRAMES)
        master.replace(OUTPUT/master.name)


if __name__=='__main__':
    main()
