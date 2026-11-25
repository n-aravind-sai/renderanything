"""Draw the approved Pilatus pose with the checked-out hand-drawn cel runtime."""
import argparse
from base64 import b64decode
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DRAFTS = HERE.parent / 'passenger-2d-drafts'
REPO = HERE / 'alesha-tools'
ASSETS = REPO / 'skills/hand-drawn-canvas-animation/assets'
sys.path.insert(0, str(DRAFTS))
from assemble import CanvasSession, CHROME


def main(new_design=False):
    anchors = json.loads((DRAFTS / 'anchors.json').read_text(encoding='utf-8'))
    back = Image.open(DRAFTS / 'cabin.png').convert('RGBA')
    if new_design:
        drawing = [HERE / 'new_passenger_cel.js']
        expression = f'paintPassenger(...{json.dumps([*back.size, anchors])})[2]'
        save_as = 'pilatus-passenger-new-design'
    else:
        drawing = [DRAFTS / 'passenger_drafts.js', HERE / 'passenger_ink.js']
        pose = {**anchors, 'kind': 'A', 'faceKind': 'B'}
        expression = f'renderInkedPassenger(...{json.dumps([*back.size, 1, pose])})[2]'
        save_as = 'pilatus-passenger-ink'
    with CanvasSession(CHROME, ASSETS / 'core.js') as browser:
        for script in [ASSETS / 'studio.js', ASSETS / 'cels.js', *drawing]:
            browser.evaluate(script.read_text(encoding='utf-8'))
        result = browser.evaluate(expression)
        repeated = browser.evaluate(expression)
    assert result == repeated, 'The same pose inked differently when rendered twice'

    figure = Image.open(BytesIO(b64decode(result))).convert('RGBA')
    alpha = figure.getchannel('A')
    bounds = alpha.getbbox()
    assert bounds and figure.size == back.size
    if not new_design:
        approved = Image.open(DRAFTS / 'pilatus-passenger-final-layer.png').convert('RGBA')
        assert all(abs(a - b) <= 5 for a, b in zip(bounds, approved.getchannel('A').getbbox()))
        assert ImageChops.difference(figure, approved).getbbox(alpha_only=False), 'Repository ink made no visible change'
    figure.save(HERE / f'{save_as}-layer.png')
    scene = Image.alpha_composite(back, figure).convert('RGB')
    scene.save(HERE / f'{save_as}.png')

    sheet = Image.new('RGB', (846, 790), '#18232a')
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 16), 'Pilatus passenger', fill='#f5f0e6', font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 27))
    subtitle = 'New character study · hand-drawn ink' if new_design else 'Hand-drawn canvas ink'
    draw.text((24, 51), subtitle, fill='#b8c9ca', font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 21))
    sheet.paste(scene.resize((390, 693), Image.Resampling.LANCZOS), (24, 82))
    face_crop = (257, 690, 641, 978) if new_design else (245, 660, 629, 948)
    sheet.paste(scene.crop(face_crop), (438, 82))
    sheet.paste(scene.crop((264, 1000, 648, 1368)), (438, 385))
    sheet.save(HERE / f'{save_as}-review.jpg', quality=95, subsampling=0)

    revision = subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip()
    print(f'Rendered 1080×1920 using Hand-Drawn Canvas Animation {revision[:7]}. Repeated render matched.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--new-design', action='store_true', help='Render the original silver-haired passenger cel.')
    main(new_design=parser.parse_args().new_design)
