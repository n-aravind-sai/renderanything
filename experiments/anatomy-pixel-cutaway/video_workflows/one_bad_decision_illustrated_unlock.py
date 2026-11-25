"""Draw the 4.42 s grocery unlock as original vector illustrations."""

import argparse
from pathlib import Path
import subprocess
import tempfile


INK = {
    'line': '#282434', 'wall': '#f1d7ae', 'wall_side': '#c38d79', 'beam': '#f9e7c7',
    'floor': '#ae6b61', 'tile': '#824c55', 'edge': '#6f494d', 'trim': '#f5c98e',
    'door': '#336c72', 'panel': '#30606b', 'shine': '#76b4ac', 'shade': '#24444e',
    'rug': '#d49e61', 'skin': '#bd7854', 'light_skin': '#e6a777', 'dark_skin': '#974c40',
    'shirt': '#d26755', 'shirt_light': '#ec8866', 'shirt_dark': '#a54046',
    'pants': '#43505c', 'pants_dark': '#343142', 'hair': '#322834', 'hair_light': '#63404b',
    'bag': '#d4a36b', 'bag_light': '#e9be81', 'bag_dark': '#9d694f', 'carton': '#98bb9a',
    'green': '#557b59', 'leaf': '#8da161', 'fruit': '#ec7f34', 'fruit_light': '#ffba67',
    'gold': '#f1c56e', 'tag': '#e5504d', 'cream': '#fff2d7',
}

PAINT = {
    **INK, 'line': '#755a68', 'wall': '#d8d6d1', 'wall_side': '#b4abbe', 'beam': '#f7e5cf',
    'floor': '#ad8790', 'tile': '#8e758b', 'edge': '#8c7184', 'trim': '#e9c1a9',
    'door': '#617eaa', 'panel': '#526c9a', 'shine': '#afbfda', 'shade': '#435578',
    'rug': '#c17f8a', 'skin': '#b77659', 'light_skin': '#edb288', 'dark_skin': '#9e5f55',
    'shirt': '#bd5e73', 'shirt_light': '#da7f84', 'shirt_dark': '#8e4968',
    'pants': '#545e78', 'pants_dark': '#42435a', 'hair': '#3b3248', 'hair_light': '#846275',
    'bag': '#d8a976', 'bag_light': '#efc88f', 'bag_dark': '#ad8264', 'carton': '#a1beab',
    'green': '#638172', 'leaf': '#9ca56c', 'fruit': '#ef8e4d', 'tag': '#d94e62',
}


def artwork(colors, *, comic):
    c = colors
    outline = 2.3 if comic else 1.15
    visibility = '.66' if comic else '.22'
    grain = '.27' if comic else '.44'
    paper = f'''<defs>
  <pattern id="hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
    <path d="M0 0v4" stroke="{c['line']}" stroke-width="0.60" opacity="{visibility}"/>
  </pattern>
  <pattern id="dots" width="3.7" height="3.7" patternUnits="userSpaceOnUse">
    <circle cx="1" cy="1" r=".45" fill="{c['line']}" opacity="{visibility}"/>
  </pattern>
  <filter id="paper" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".47 .62" numOctaves="3" seed="21" stitchTiles="stitch"/>
    <feColorMatrix type="saturate" values="0"/>
  </filter>
  <linearGradient id="day" x2="1" y2="1" gradientUnits="objectBoundingBox">
    <stop stop-color="{c['beam']}"/><stop offset=".51" stop-color="{c['wall']}"/>
    <stop offset="1" stop-color="{c['wall_side']}"/>
  </linearGradient>
  <linearGradient id="door" x2="1" y2=".4" gradientUnits="objectBoundingBox">
    <stop stop-color="{c['shine']}"/><stop offset=".63" stop-color="{c['door']}"/><stop offset="1" stop-color="{c['shade']}"/>
  </linearGradient>
  <radialGradient id="face" cx=".32" cy=".25" r=".9">
    <stop stop-color="{c['light_skin']}"/><stop offset=".71" stop-color="{c['skin']}"/><stop offset="1" stop-color="{c['dark_skin']}"/>
  </radialGradient>
  <linearGradient id="floor" x2="0" y2="1" gradientUnits="objectBoundingBox">
    <stop stop-color="{c['floor']}"/><stop offset="1" stop-color="{c['tile']}"/>
  </linearGradient>
  <linearGradient id="bag" x2=".88" y2="1">
    <stop stop-color="{c['bag_light']}"/><stop offset=".62" stop-color="{c['bag']}"/><stop offset="1" stop-color="{c['bag_dark']}"/>
  </linearGradient>
  <radialGradient id="orange" cx=".25" cy=".3" r=".75">
    <stop stop-color="{c['fruit_light']}"/><stop offset=".85" stop-color="{c['fruit']}"/><stop offset="1" stop-color="{c['shirt_dark']}"/>
  </radialGradient>
  <filter id="soft"><feGaussianBlur stdDeviation="4"/></filter>
</defs>'''

    wall = c['wall'] if comic else 'url(#day)'
    floor = c['floor'] if comic else 'url(#floor)'
    door = c['door'] if comic else 'url(#door)'
    skin = c['skin'] if comic else 'url(#face)'
    bag = c['bag'] if comic else 'url(#bag)'
    orange = c['fruit'] if comic else 'url(#orange)'
    texture = 'url(#hatch)' if comic else c['dark_skin']
    picture = f'''<g transform="translate(52 92) rotate(-5)">
        <path d="M3 5h96v96H3z" fill="{c['edge']}" opacity=".4"/>
        <rect width="94" height="92" rx="2" fill="{c['edge']}" stroke="{c['line']}"/>
        <rect x="5" y="5" width="84" height="81" rx="1" fill="{c['cream']}"/>
        <path d="m13 73 20-34 16 22 13-17 17 29z" fill="{c['shine']}"/>
        <path d="m36 74 18-24 14 12 12 12z" fill="{c['door']}"/>
        <circle cx="67" cy="24" r="8" fill="{c['fruit']}"/>
      </g>'''
    stage = f'''<rect width="360" height="640" fill="{wall}"/>
    <path d="M158 0H360V453L167 459z" fill="{c['wall_side']}" opacity=".57"/>
    <path d="M0 38 159 0 171 215 62 416 0 427z" fill="{c['beam']}" opacity=".56"/>
    <path d="M163 3 169 457M0 451l360-8" stroke="{c['edge']}" stroke-width="1.4" opacity=".42"/>
    <path d="M0 453 360 444v29L0 479z" fill="{c['edge']}"/>
    <path d="M0 454 360 446" stroke="{c['trim']}" stroke-width="2" opacity=".75"/>
    <path d="M0 476 360 468V640H0z" fill="{floor}"/>
    <path d="M0 526 360 505M0 583 360 557M28 640l89-166m-22 166 69-168m35 168 29-170m50 170-5-170m87 170-41-173" fill="none" stroke="{c['tile']}" stroke-width="1.3" opacity=".62"/>
    <path d="M167 5H360V450L170 454z" fill="url(#dots)" opacity="{'0.72' if comic else '.16'}"/>
    {picture}
    <path d="M178 474 326 463l26 34-181 14z" fill="{c['edge']}" opacity=".54"/>
    <path d="M177 470 326 461l21 32-179 13z" fill="{c['rug']}" stroke="{c['edge']}"/>
    <path d="m177 498 159-11m-155 5 151-10m-147 4 143-9m-141 3 137-9" stroke="{c['trim']}" stroke-width="1.4" opacity=".64"/>
    <g stroke="{c['line']}" stroke-width="{outline}" stroke-linejoin="round">
      <path d="M175 462V84l13-19 141 1 15 16 1 373z" fill="{c['edge']}"/>
      <path d="M180 459V85l11-14 135 1 12 13 2 367z" fill="{c['trim']}"/>
      <path d="M190 453V89l5-7 129 1 6 7 2 359z" fill="{c['shade']}"/>
      <path d="M194 452V91l5-6 124 1 4 6 2 354z" fill="{door}"/>
      <path d="M203 100 317 101 319 250 202 252zM202 266l117-2 1 172-119 5z" fill="{c['panel']}"/>
      <path d="m204 105 110-1 2 142m-112 25 113-3 1 162" fill="none" stroke="{c['shine']}" stroke-width="2" opacity=".7"/>
      <path d="M207 236h112v13l-115 1zM203 425l117-5v15l-119 5z" fill="url(#hatch)" stroke="none"/>
      <path d="M196 90v359M323 91l2 352" fill="none" stroke="{c['shine']}" stroke-width="1" opacity=".35"/>
      <path d="M210 371q5 0 5 6v23q-1 6-6 7-7 0-7-5v-25q0-5 8-6z" fill="{c['bag_dark']}"/>
      <path d="M208 379h21q4 0 3 4-1 3-5 3h-19z" fill="{c['gold']}"/>
      <path d="M208 395h4l1 3-1 4h-3l-1-4z" fill="{c['line']}" stroke="none"/>
      <path d="M209 381h19" stroke="{c['cream']}" stroke-width="1" opacity=".72"/>
    </g>'''

    character = f'''<ellipse cx="133" cy="534" rx="67" ry="10" fill="{c['edge']}" opacity=".42" {'filter="url(#soft)"' if not comic else ''}/>
    <g stroke="{c['line']}" stroke-width="{outline}" stroke-linejoin="round" stroke-linecap="round">
      <path d="M104 449q16-3 30 3l-4 32-6 37-16 1-4-39z" fill="{c['pants_dark']}"/>
      <path d="M127 451q13-7 29-2l-2 38-12 33-17-1 5-36z" fill="{c['pants']}"/>
      <path d="M136 469q5 11-6 36m17-27-7 26" fill="none" stroke="{c['shade']}" stroke-width="1.3" opacity=".7"/>
      <path d="M109 514q8-2 16 3 11-1 13 9l-1 5-34 1q-1-11 6-18z" fill="{c['hair_light']}"/>
      <path d="M130 516q11-2 17 1l15 4q6 3 5 10l-39 1q-4-5 2-16z" fill="{c['hair_light']}"/>
      <path d="m103 529 34-1m-8 2 38-1m-27-8 9 2m-11 0 10 2" stroke="{c['cream']}" fill="none" stroke-width="2"/>
      <path d="M101 391q-10 13-13 34 1 15 14 21l20-11-4-12-14 2 8-20z" fill="{c['shirt_dark']}"/>
      <path d="M110 380q19-8 43 3 15 12 12 37l-5 27q-4 11-11 13l-38 2q-13-3-13-16l6-52z" fill="{c['shirt']}"/>
      <path d="M105 399q-3 22-4 44 6 12 22 13l-11 3-11-4-3-12 3-33z" fill="{c['shirt_dark']}" stroke="none"/>
      <path d="M119 380v-20l21 4 1 18q-11 8-22-2z" fill="{c['dark_skin']}"/>
      <path d="M112 383q15 10 33-2m-36 68q20 2 43-2m-38-53 15 3" fill="none" stroke="{c['shirt_light']}" stroke-width="2"/>
      <path d="M147 386q14-7 25 1l9 9 17-7 6 11-26 14q-7 3-14-2l-17-13q-6-7 0-13z" fill="{c['shirt_light']}"/>
      <path d="M165 408q8 8 19 2l14-8-1-4-22 7z" stroke="none" fill="{c['shirt_dark']}" opacity=".85"/>
      <path d="M197 390q3-3 7-2l7 6q3 5-2 8l-9 1-3-4q-2-5 0-9z" fill="{skin}"/>
      <path d="M200 396q3-1 6 3" fill="none" stroke="{c['dark_skin']}" stroke-width="1"/>
      <path d="M102 333q-2-23 22-33 24-7 42 11 11 11 8 31-1 9 5 13-1 6-9 5-5 19-20 22-20 2-39-13-13-11-9-36z" fill="{skin}"/>
      <path d="M103 348q1 17 21 26 20 9 34 0-4 7-17 9-21-2-34-16z" fill="{texture}" opacity=".37" stroke="none"/>
      <path d="M105 352q-13 1-14-11 0-9 7-10 6 0 9 8z" fill="{c['light_skin']}"/>
      <path d="M96 339q5-4 8 4" fill="none" stroke="{c['dark_skin']}" stroke-width="1.3"/>
      <path d="M100 338q-9-2-7-12-7-12 2-20 0-12 14-15 5-8 17-7 9-8 22 0 13 1 18 11 12-1 16 10 0 12-10 15-8-3-15-10-6 7-15 3-9 4-16 0-6 4-13 3-4 7-9 10l3 10z" fill="{c['hair']}"/>
      <path d="M100 314q2-12 15-14 5-10 16-7m5 6q13-9 23 0m4 5q8-2 13 3" fill="none" stroke="{c['hair_light']}" stroke-width="2.3" opacity=".86"/>
      <path d="M130 334q4-11 12-10 8 0 10 10l-1 12q-2 6-10 6-8-1-11-9zM153 335q4-10 10-9 8 0 9 10l-1 10q-3 6-9 5-6 0-9-7z" fill="{c['cream']}" stroke-width="1.5"/>
      <ellipse cx="144" cy="338" rx="3.7" ry="7.4" fill="{c['line']}" stroke="none"/>
      <ellipse cx="166" cy="338" rx="3.3" ry="7.1" fill="{c['line']}" stroke="none"/>
      <circle cx="145" cy="334" r="1.2" fill="{c['cream']}" stroke="none"/><circle cx="167" cy="334" r="1.1" fill="{c['cream']}" stroke="none"/>
      <path d="M129 325q8-9 20-6m5 2q8-4 15 1" fill="none" stroke="{c['hair']}" stroke-width="3.6"/>
      <path d="M154 345q1-2 5 2l7 5q0 6-9 5" fill="{c['light_skin']}" stroke="{c['dark_skin']}" stroke-width="1.2"/>
      <path d="M147 365q9 5 18-3" fill="none" stroke="{c['line']}" stroke-width="1.7"/>
      <path d="M132 357l5 1m-3 3 4 1" stroke="{c['dark_skin']}" stroke-width="1" opacity=".6"/>
    </g>'''

    groceries = f'''<g stroke="{c['line']}" stroke-width="{outline}" stroke-linejoin="round" stroke-linecap="round">
    <g stroke="{c['bag_dark']}" stroke-width="3.1" fill="none">
      <path d="M92 431q-9-21 3-29 10-8 18 16l4 12m15 2q0-27 12-28 12-1 14 26m33 2q-11-18-2-30 9-12 20 3l10 20"/>
    </g>
    <path d="M91 438q-2-20 1-33 3-9 9-7 8 1 10 14l4 23z" fill="{c['gold']}"/>
    <path d="M96 408l8 4m-10 3 11 4m-10 3 12 4" fill="none" stroke="{c['bag_dark']}" stroke-width="1.7"/>
    <path d="M111 434q-3-18 4-30 4 7 6 18 1-13 11-19 2 19-9 33z" fill="{c['green']}"/>
    <path d="M189 433q-5-18 3-29 6 2 10 15 1-16 12-21 4 10-5 31z" fill="{c['green']}"/>
    <path d="M198 425q-2-9-5-15m12 13q0-9 7-19" fill="none" stroke="{c['leaf']}" stroke-width="1.5"/>
    <circle cx="215" cy="421" r="10" fill="{orange}"/><circle cx="205" cy="424" r="8" fill="{orange}"/>
    <path d="M213 413q0-5 6-6" stroke="{c['green']}" stroke-width="1.8" fill="none"/>
    <path d="M85 428l42-4 12 11-4 59-42 3z" fill="{bag}"/>
    <path d="M86 430l11 8 4 57-9 2z" fill="{c['bag_dark']}" stroke="none"/>
    <path d="M94 436l26-3m-21 51 12 3m20-41-6 38" fill="none" stroke="{c['bag_light']}" stroke-width="1.6"/>
    <path d="M126 435l39-7 10 11-4 57-45 3-6-53z" fill="{bag}"/>
    <path d="M121 446l10 2 5 50-10 1z" fill="{c['bag_dark']}" stroke="none"/>
    <path d="M137 452l26-4m-24 42 17-2m7-34 2 15" fill="none" stroke="{c['bag_light']}" stroke-width="1.5"/>
    <path d="M185 432l42-6 12 9-3 51-44 5-7-45z" fill="{bag}"/>
    <path d="M186 433l10 9 6 48-10 1z" fill="{c['bag_dark']}" stroke="none"/>
    <path d="M197 439l28-4m-27 44 17 3m14-43 3 19" fill="none" stroke="{c['bag_light']}" stroke-width="1.5"/>
    <path d="M116 425l10-13 29-3 16 9 1 13-47 6z" fill="{c['carton']}"/>
    <path d="M119 423l44-7 6 4m-44 10 42-5" fill="none" stroke="{c['cream']}" stroke-width="1.3"/>
    <path d="M133 427l1 4m7-5 1 4m7-5 1 4m7-5 1 4" stroke="{c['green']}" stroke-width="1.4"/>
    <path d="M108 425q-8-4-12 1l1 8 8 5q8-2 8-6 0-4-5-8z" fill="{skin}"/>
    <path d="M194 395q1-7 6-7 6 2 8 7-1 7-7 8-5-1-7-8z" fill="{skin}"/>
    <path d="M204 396h7v3h-2v3h-2v-2h-4z" fill="{c['gold']}" stroke-width=".9"/>
    <path d="M200 395q-5 0-5 4t5 3q3-1 3-4-1-3-3-3z" fill="none" stroke="{c['gold']}" stroke-width="1.8"/>
    <path d="M194 399q3-2 5 1v10q-3 3-7 0l1-7z" fill="{c['tag']}" stroke-width=".9"/>
    <path d="M195 403v4" stroke="{c['cream']}" stroke-width="1"/>
    </g>'''

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 360 640">
{paper}{stage}{character}{groceries}
<rect width="360" height="640" opacity="{grain}" filter="url(#paper)" style="mix-blend-mode:soft-light"/>
</svg>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--browser', type=Path, default=Path('C:/Program Files/Google/Chrome/Application/chrome.exe'))
    args = parser.parse_args()
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        scratch = Path(scratch)
        for name, colors, comic in (('01-inked-comic', INK, True), ('02-painted-storybook', PAINT, False)):
            scene = scratch / f'{name}.html'
            scene.write_text('<!doctype html><meta charset="utf-8"><style>html,body{margin:0;overflow:hidden}</style>'
                             + artwork(colors, comic=comic), encoding='utf-8')
            destination = folder / f'{name}.png'
            result = subprocess.run([str(args.browser), '--headless', '--disable-gpu', '--disable-background-networking',
                                     '--no-first-run', '--disable-extensions', '--hide-scrollbars',
                                     '--window-size=1080,1920', '--force-device-scale-factor=1',
                                     f'--user-data-dir={scratch / name}', f'--screenshot={destination}', scene.as_uri()],
                                    check=True, capture_output=True, text=True, timeout=45)
            if not destination.is_file():
                raise RuntimeError(result.stderr)
            print(destination, flush=True)


if __name__ == '__main__':
    main()
