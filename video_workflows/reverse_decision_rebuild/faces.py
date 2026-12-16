"""Hand-inked views of the Reverse Decision hero, drawn from one neck anchor."""

from pathlib import Path
import subprocess

from PIL import Image


W, H = 180, 197
CHROME = Path('C:/Program Files/Google/Chrome/Application/chrome.exe')


def path(data, fill='none', stroke='#231c27', width=3):
    return f'<path d="{data}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def eye(x, y, rx, ry, gaze, higher, blink=False):
    if blink:
        return path(f'M{x-rx} {y} Q{x} {y+9} {x+rx} {y}','none','#241e29',2.8)
    return f'''<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#fff0d5" stroke="#241e29" stroke-width="2.8"/>
    <ellipse cx="{x+gaze}" cy="{y+higher}" rx="{rx*.39}" ry="{ry*.59}" fill="#28202a"/>
    <circle cx="{x+gaze+1.4}" cy="{y+higher-3.4}" r="1.7" fill="#fff2d6"/>'''


def face(view, look=0, blink=False):
    skin, rim, dark, hair, hair_lit = '#bd7858','#e1a17a','#9c554b','#2b2330','#654450'
    if view == 'profile':
        # The outline owns the nose in profile. Its small nostril stays inside that outline.
        contour = 'M47 70 Q62 43 104 53 Q134 58 139 81 Q142 97 140 104 L156 117 Q158 122 149 125 L140 126 Q143 135 136 140 Q138 149 130 156 Q117 169 89 172 Q61 169 50 150 Q35 131 40 101 Z'
        shade = 'M44 99 Q49 141 78 152 Q103 164 132 150 Q118 171 91 171 Q58 171 46 145 Q37 125 44 99 Z'
        mouth = 'M119 140 Q128 142 136 138' if not look else 'M119 142 Q125 135 132 139 Q130 148 123 148 Z'
        brows = 'M98 85 Q110 79 126 84' if not look else 'M98 80 Q109 69 124 75'
        eyes = eye(116,101,12,16,2,-4*look,blink)
        nose = path('M145 121 l4 0','none',dark,2)
    else:
        front = view=='front'
        near = view=='near-profile'
        contour = ('M46 68 Q67 46 99 50 Q129 53 143 80 L144 116 Q145 149 129 165 Q114 179 89 177 Q63 176 49 154 Q39 134 40 108 Z'
                   if front else 'M46 69 Q64 46 101 51 Q132 57 143 79 Q149 97 149 120 Q148 150 131 165 Q115 175 88 174 Q62 176 48 154 Q37 135 40 102 Z')
        shade = 'M45 91 Q46 137 68 151 Q94 170 134 153 Q122 171 98 173 Q68 178 49 154 Q37 132 45 91 Z'
        brows = 'M65 87 Q78 79 91 84 M109 83 Q123 76 135 84'
        if look:
            brows = 'M62 84 Q77 74 93 79 M105 78 Q121 69 136 79'
        gaze = 0 if front else 4
        eyes = eye(80 if front else 97 if near else 87,104,14,17,gaze,-4*look,blink)
        eyes += eye(119 if front else 137 if near else 129,102,7 if near else 12,14 if near else 16,gaze-1,-3*look,blink)
        nx = 100 if front else 125 if near else 114
        nose = path(f'M{nx-4} 112 Q{nx} 109 {nx+2} 114 Q{nx+7} 120 {nx+11} 123 Q{nx+4} 131 {nx-5} 126',rim,dark,2.2)
        mouth = 'M86 144 Q101 146 113 141' if front else 'M94 145 Q110 148 127 142'
        if look:
            mouth = 'M104 145 Q114 138 124 143 Q122 153 112 153 Q106 152 104 145 Z'
    curls = ('M43 113 Q32 104 34 89 Q20 80 29 67 Q18 54 28 45 Q28 30 44 24 '
             'Q47 12 66 16 Q76 4 95 13 Q105 5 124 16 Q141 15 150 30 Q167 37 166 51 '
             'Q164 68 150 70 Q144 80 129 73 Q112 67 103 72 Q93 65 82 71 Q72 66 63 74 Q54 89 57 107 Z')
    strands = ('M31 52 Q41 33 56 35 Q62 24 76 31 Q85 20 95 30 M99 29 Q111 22 123 34 Q135 28 150 45 '
               'M42 70 Q53 52 71 55 M86 47 Q99 40 110 48 M122 48 Q135 44 148 56')
    art = path(contour,skin)+path(shade,dark,'none')
    art += path('M46 111 Q31 102 29 116 Q26 135 46 139 Q51 132 46 111 Z',rim)
    art += path('M35 119 Q42 118 43 129','none',dark,2.1)
    art += path(curls,hair)+path(strands,'none',hair_lit,3)
    art += eyes+path(brows,'none',hair,4.5)+nose
    art += path(mouth,'#613943' if look else 'none','#312631',2.8)
    art += path('M65 133 l8 3 m-5 3 6 1','none',dark,1.7)
    return art


def sprites(work):
    choices = [('front',0,False),('three-quarter',0,False),('profile',0,False),('profile',1,False),
               ('three-quarter',1,False),('near-profile',0,False),('near-profile',1,False),
               ('profile',0,True),('three-quarter',1,True)]
    tiles = ''.join(f'<g transform="translate({i*W} 0)">{face(view,look,blink)}</g>' for i,(view,look,blink) in enumerate(choices))
    markup = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*len(choices)}" height="{H}" viewBox="0 0 {W*len(choices)} {H}" '
              f'stroke-linecap="round" stroke-linejoin="round">{tiles}</svg>')
    target = work/'hero-views.svg'
    target.write_text(markup,encoding='utf-8')
    atlas = work/'hero-views.png'
    subprocess.run([str(CHROME),'--headless','--disable-gpu','--disable-background-networking','--hide-scrollbars',
                    '--no-first-run',f'--user-data-dir={work / "chrome-proof"}','--default-background-color=00000000',
                    '--force-device-scale-factor=1',f'--window-size={W*len(choices)},{H}',
                    f'--screenshot={atlas}',target.resolve().as_uri()],check=True,capture_output=True,timeout=35)
    with Image.open(atlas) as image:
        assert image.mode=='RGBA' and image.size==(W*len(choices),H)
        assert image.getpixel((0,0))[3]==0
        return [image.crop((i*W,0,(i+1)*W,H)) for i in range(len(choices))]
