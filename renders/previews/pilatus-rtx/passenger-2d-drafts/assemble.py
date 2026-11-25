"""Paint the drafts with the project's Canvas renderer and composite on the shared frame."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / 'video_workflows' / p) for p in ('motion_labs_vnext', 'shorts_v2', '.')]
from canvas_session import CanvasSession


STYLES = (
    ('A', 'Editorial ink', 'Angular face · fine contours'),
    ('B', 'Expressive cel', 'Rounder face · larger eye'),
    ('C', 'Graphic adventure', 'Square jaw · bold color blocks'),
)
CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe'


def filename(letter, name):
    return letter.lower() + '-' + name.lower().replace(' ', '-')


def main(final=False):
    anchors = json.loads((HERE / 'anchors.json').read_text(encoding='utf-8'))
    back = Image.open(HERE / 'cabin.png').convert('RGBA')
    assert back.size == (1080, 1920)
    poses = [('final', {**anchors, 'kind': 'A', 'faceKind': 'B'})] if final else [
        (letter, {**anchors, 'kind': letter}) for letter, _, _ in STYLES
    ]
    with CanvasSession(CHROME, HERE / 'passenger_drafts.js') as browser:
        layers = browser.paint(poses, back.size)

    if final:
        figure = layers['final'].open().convert('RGBA')
        draft_a = Image.open(HERE / 'a-editorial-ink-layer.png').convert('RGBA')
        difference = ImageChops.difference(figure, draft_a)
        changed = difference.getbbox(alpha_only=False)
        assert figure.size == back.size and changed and changed[3] < 980, changed
        figure.save(HERE / 'pilatus-passenger-final-layer.png')
        scene = Image.alpha_composite(back, figure).convert('RGB')
        scene.save(HERE / 'pilatus-passenger-final.png')
        make_final_sheet(scene)
        return

    for letter, name, _ in STYLES:
        figure = Image.open(BytesIO(layers[letter].png)).convert('RGBA')
        alpha = figure.getchannel('A')
        assert figure.size == back.size and 0 < alpha.histogram()[0] < back.width * back.height
        stem = filename(letter, name)
        figure.save(HERE / f'{stem}-layer.png')
        Image.alpha_composite(back, figure).convert('RGB').save(HERE / f'{stem}.png')
    make_sheet()


def make_final_sheet(scene):
    sheet = Image.new('RGB', (846, 790), '#18232a')
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 27)
    label = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 21)
    draw.text((24, 15), 'Pilatus passenger', font=title, fill='#f5f0e6')
    draw.text((24, 51), 'Draft B’s face with Draft A’s proportions', font=label, fill='#b8c9ca')
    sheet.paste(scene.resize((390, 693), Image.Resampling.LANCZOS), (24, 82))
    sheet.paste(scene.crop((245, 660, 629, 948)), (438, 82))
    sheet.paste(scene.crop((264, 1000, 648, 1368)), (438, 385))
    sheet.save(HERE / 'pilatus-passenger-final-review.jpg', quality=95, subsampling=0)


def make_sheet():
    sheet = Image.new('RGB', (1236, 1124), '#18232a')
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 27)
    label = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 24)
    detail = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 17)
    draw.text((24, 16), 'Pilatus passenger studies', font=title, fill='#f5f0e6')
    for i, (letter, name, caption) in enumerate(STYLES):
        scene = Image.open(HERE / f'{filename(letter, name)}.png')
        x = 24 + 402 * i
        draw.text((x, 61), f'{letter}  {name}', font=label, fill='#f5f0e6')
        draw.text((x, 94), caption, font=detail, fill='#b8c9ca')
        shot = scene.resize((384, 683), Image.Resampling.LANCZOS)
        sheet.paste(shot, (x, 126))
        face = scene.crop((245, 660, 629, 948)).resize((384, 288), Image.Resampling.LANCZOS)
        sheet.paste(face, (x, 820))
    sheet.save(HERE / 'passenger-drafts.jpg', quality=95, subsampling=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--final', action='store_true', help='Render the approved hybrid design.')
    main(final=parser.parse_args().final)
