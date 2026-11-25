"""Render Reverse Decision's matching YouTube banner and avatar locally."""

import argparse
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw

from one_bad_decision_comic import CHROME, head_at


NAVY = '#1b202e'
DARK = '#222838'
CREAM = '#f9e6ba'
GOLD = '#f5b858'
CORAL = '#d26755'
TEAL = '#416c71'


def portrait():
    face = head_at(0, 20, 0, 6.6)
    return f'''<g stroke-linecap="round" stroke-linejoin="round">
    <circle cx="200" cy="200" r="187" fill="{DARK}"/>
    <circle cx="200" cy="200" r="160" fill="{TEAL}" stroke="#303d4b" stroke-width="3"/>
    <circle cx="200" cy="200" r="158" fill="url(#portrait-dots)"/>
    <path d="M74 217C52 146 113 79 172 70C213 64 253 77 281 101" fill="none" stroke="{GOLD}" stroke-width="13"/>
    <path d="m280 79 27 47-53-9z" fill="{GOLD}"/>
    <path d="M314 248c-11 40-46 69-85 82-32 10-67 9-100-4" fill="none" stroke="#df9561" stroke-width="13"/>
    <path d="m143 310-47 1 28 35z" fill="#df9561"/>
    <path d="M109 294q21-46 51-51l74 5q48 12 61 45-38 22-94 24-53-2-92-23z" fill="{CORAL}" stroke="{NAVY}" stroke-width="6"/>
    <path d="M159 246q36 21 71 4m-86 48q51 14 109 0" fill="none" stroke="#f29b73" stroke-width="6"/>
    <path d="M166 229v24q34 17 58-4l-5-25z" fill="#ac6247" stroke="{NAVY}" stroke-width="5"/>
    <g transform="translate(190 183) scale(7.4)">{face}</g>
    <path d="m318 155 16-14m-10 31 17-3m-47-38 8-14" fill="none" stroke="{CREAM}" stroke-width="6"/>
    <path d="M66 251h11v11H66zM325 209h9v9h-9zM85 107h7v7h-7z" fill="{CREAM}" opacity=".8"/>
    </g>'''


def svg(w, h, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
    <defs>
      <pattern id="portrait-dots" width="8" height="8" patternUnits="userSpaceOnUse">
        <circle cx="2" cy="2" r="1.1" fill="#233d4a" opacity=".55"/>
      </pattern>
      <pattern id="field-dots" width="14" height="14" patternUnits="userSpaceOnUse">
        <circle cx="3" cy="3" r="1.4" fill="#5a6174" opacity=".25"/>
      </pattern>
      <linearGradient id="field" x2="1" y2="1" gradientUnits="objectBoundingBox">
        <stop stop-color="#293849"/><stop offset=".55" stop-color="{NAVY}"/><stop offset="1" stop-color="#2a2435"/>
      </linearGradient>
    </defs>{body}</svg>'''


def banner():
    return svg(2560, 1440, f'''<rect width="2560" height="1440" fill="url(#field)"/>
    <rect width="2560" height="1440" fill="url(#field-dots)"/>
    <path d="M0 0h320v96h-96v96H128v96H0zM2560 1440h-320v-96h96v-96h96v-96h128z" fill="#364f5d" opacity=".66"/>
    <path d="M0 832h104v-96h104v-96h104v-96h104v-96h84v42h-42v96H354v96H250v96H146v96H0z" fill="#365563" opacity=".64"/>
    <path d="M2560 602h-104v96h-104v96h-104v96h-104v96h-98v-42h62v-96h98v-96h104v-96h104v-96h146z" fill="#513b47" opacity=".63"/>
    <path d="M384 1117h42v42h-42zm70-70h19v19h-19zm1711-743h32v32h-32zm52-58h16v16h-16z" fill="#bb8865" opacity=".6"/>
    <g transform="translate(562 545) scale(.86)">{portrait()}</g>
    <g font-family="Arial Black, Arial, sans-serif" font-weight="900" font-size="144" letter-spacing="-3">
      <text x="948" y="696" fill="{CREAM}" textLength="758" lengthAdjust="spacingAndGlyphs">REVERSE</text>
      <text x="948" y="838" fill="{GOLD}" textLength="851" lengthAdjust="spacingAndGlyphs">DECISION</text>
    </g>
    <path d="M1865 694h20v20h-20zm30 30h14v14h-14zm-30 23h12v12h-12z" fill="{CORAL}" opacity=".88"/>''')


def avatar():
    return svg(800, 800, f'''<rect width="800" height="800" fill="{DARK}"/>
    <g transform="scale(2)">{portrait()}</g>''')


def raster(source, size, destination, scratch, browser):
    html = scratch / f'{destination.stem}.html'
    html.write_text('<!doctype html><meta charset="utf-8"><style>html,body{margin:0;overflow:hidden}</style>'
                    + source, encoding='utf-8')
    w, h = size
    subprocess.run([str(browser), '--headless', '--disable-gpu', '--disable-background-networking',
                    '--no-first-run', '--disable-extensions', '--force-device-scale-factor=1',
                    f'--window-size={w},{h}', f'--user-data-dir={scratch / "chrome"}',
                    f'--screenshot={destination}', html.as_uri()], check=True, capture_output=True, timeout=40)
    with Image.open(destination) as image:
        if image.size != size:
            raise RuntimeError(f'Unexpected dimensions for {destination.name}: {image.size}')
        image.verify()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--proof', type=Path, required=True)
    parser.add_argument('--browser', type=Path, default=CHROME)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    banner_path = output / 'reverse-decision-banner.png'
    avatar_path = output / 'reverse-decision-profile.png'
    with tempfile.TemporaryDirectory() as work:
        raster(banner(), (2560, 1440), banner_path, Path(work), args.browser)
        raster(avatar(), (800, 800), avatar_path, Path(work), args.browser)
    if banner_path.stat().st_size > 6_000_000 or avatar_path.stat().st_size > 15_000_000:
        raise RuntimeError('Image exceeds the upload size limit')

    # YouTube's minimum-size safe area scaled to a 2560 × 1440 upload.
    with Image.open(banner_path) as image:
        mobile = image.crop((508, 509, 2052, 931)).resize((772, 211), Image.Resampling.LANCZOS)
    with Image.open(avatar_path) as image:
        icon = image.resize((98, 98), Image.Resampling.LANCZOS)
    proof = Image.new('RGB', (920, 235), '#10141b')
    proof.paste(mobile, (12, 12))
    circle = Image.new('L', (98, 98), 0)
    ImageDraw.Draw(circle).ellipse((0, 0, 97, 97), fill=255)
    proof.paste(icon, (803, 68), circle)
    args.proof.parent.mkdir(parents=True, exist_ok=True)
    proof.save(args.proof)


if __name__ == '__main__':
    main()
