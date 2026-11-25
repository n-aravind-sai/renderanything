"""Pixel sets, contact poses, and reversible action for three Reverse Decision Shorts."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from one_bad_decision_comic import draw_comic_pose, head_at
from one_bad_decision_hybrid import GRID, GROUND, between, foot_at, ramp, rect
from one_decision_episodes import cat, panel, polygon


PAPER = '#f8e8b6'
INK = '#312a3a'
RED = '#cd6158'
GOLD = '#eab565'
TEAL = '#527f83'


def pulse(t, start, peak, hold, end):
    return ramp(t, start, peak) * (1 - ramp(t, hold, end))


def crop(x, y, width):
    height = width * 16 / 9
    left = max(0., min(GRID[0] - width, x - width / 2))
    top = max(0., min(GRID[1] - height, y - height / 2))
    return left, top, left + width, top + height


def disc(draw, x, y, rx, ry, fill, outline=None):
    draw.ellipse((round(x-rx), round(y-ry), round(x+rx), round(y+ry)), fill=fill, outline=outline)


def mix_color(a, b, fraction):
    return tuple(round(v + (w-v) * fraction) for v, w in zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:])))


def feet_at(x, move=0., height=0., late_height=None):
    if move:
        return tuple((fx, fy - height) for fx, fy in (foot_at(x, move, 0), foot_at(x, move, .5)))
    return ((x-6, GROUND-height), (x+6, GROUND-(height if late_height is None else late_height)))


def pose(parts, draw, x, y, left, right, feet, t, *, mood=0, down=0., glasses=False):
    def face(cx, cy, time, expression):
        art = head_at(cx, cy, time, expression, clean_nose=True, look_down=down)
        if glasses:
            art += f'''<g transform="translate({cx+2:.2f} {cy-20:.2f})" fill="none" stroke="#53473c" stroke-width=".74">
            <path d="M-4.7-2.4 -.7-1.8m7.7 1.1h.9"/><rect x="-1.7" y="-3.9" width="6.6" height="7.6" rx="1.7"/><rect x="5.4" y="-3.9" width="6.7" height="7.6" rx="1.7"/>
            </g>'''
        return art
    return draw_comic_pose(parts, draw, x, y, left, right, feet, t, mood, face=face)


@lru_cache(maxsize=3)
def room(kind):
    colors = {
        'lid': ('#e1c9a7', '#b7c4aa', '#729293', '#986967', '#b98373'),
        'chair': ('#dccaad', '#bd9f8c', '#9a7f88', '#786377', '#a9867e'),
        'sock': ('#c4c8ad', '#a7b3aa', '#83958c', '#6b7e83', '#8c9a90'),
    }[kind]
    wall, inset, trim, grout, tile = colors
    im = Image.new('RGB', GRID, wall)
    d = ImageDraw.Draw(im)
    polygon(d, [(0, 0), (75, 0), (119, 240), (57, 247), (0, 147)], '#e5d0ae' if kind != 'sock' else '#d3d0aa')
    polygon(d, [(139, 0), (180, 0), (180, 248), (150, 242)], inset)
    rect(d, 0, 237, 180, 10, trim)
    rect(d, 0, 247, 180, 73, tile)
    for ix in range(-30, 240, 24):
        d.line((ix, 247, round(82+(ix-82)*1.6), 320), fill=grout)
    for iy in (260, 281, 308):
        d.line((0, iy+3, 179, iy), fill=grout)
    if kind == 'lid':
        for y in range(154, 237, 12):
            for x in range(96 - (6 if y % 24 else 0), 184, 16):
                rect(d, x, y, 15, 11, '#c7ccb2')
                rect(d, x+1, y+1, 13, 1, '#dfe0c5')
        panel(d, (112, 153, 55, 29), '#67918a', '#4d6c72', '#8d8e7c')
        for x in (139, 146):
            rect(d, x, 170, 2, 5, GOLD)
        panel(d, (101, 232, 79, 27), '#618383', '#496974', '#765c61')
        rect(d, 100, 229, 80, 5, '#e7ba81')
        for x in (117, 142, 166):
            rect(d, x, 239, 5, 2, '#a3b5a0')
        panel(d, (43, 154, 28, 29), PAPER, '#987963', '#ba9e83')
        disc(d, 57, 168, 7, 6, '#d38b56')
        polygon(d, [(55, 163), (57, 157), (63, 159), (58, 164)], '#658872')
    elif kind == 'chair':
        panel(d, (107, 155, 69, 86), '#997b77', '#74576a', '#8b6f70')
        for y in (174, 211, 239):
            rect(d, 105, y, 74, 4, '#d0a487')
            rect(d, 106, y+4, 72, 2, '#79596b')
        for i, col in enumerate(('#4d7d82', '#bb7965', '#e1ae70', '#6f8399')):
            rect(d, 148 + i*5, 191 - i%2*4, 4, 19 + i%2*4, col)
        panel(d, (56, 154, 29, 26), '#e6c18d', '#907368', '#b59a81')
        polygon(d, [(60, 176), (66, 162), (73, 168), (79, 159), (81, 176)], '#7d9b92')
        polygon(d, [(45, 261), (144, 255), (171, 277), (29, 283)], '#7c6577')
        for y in (266, 271, 276):
            d.line((40, y+3, 156, y-2), fill='#a88787')
    else:
        panel(d, (103, 157, 64, 29), '#718c82', '#537671', '#7a8c84')
        rect(d, 131, 171, 3, 4, PAPER)
        rect(d, 138, 171, 3, 4, PAPER)
        panel(d, (53, 158, 29, 28), PAPER, '#7e8a7b', '#9f9f87')
        rect(d, 59, 165, 19, 3, '#9cae9b')
        rect(d, 59, 171, 14, 3, '#9cae9b')
        rect(d, 59, 177, 9, 2, '#9cae9b')
        rect(d, 160, 230, 12, 15, '#9db17c')
        polygon(d, [(166, 231), (159, 219), (158, 214), (167, 220), (170, 210), (173, 218), (169, 231)], '#627f62')
    return im


def lid_shape(d, x, y, tilt=0):
    polygon(d, [(x-11, y), (x+11, y+tilt), (x+11, y+3+tilt), (x-11, y+3)], '#39545b')
    polygon(d, [(x-9, y), (x+9, y+tilt), (x+9, y+1+tilt), (x-9, y+1)], '#80a39c')
    rect(d, x-4, y-3, 8, 3, '#637f83')


def kitchen_cat(parts, draw, t):
    if t < 7.83:
        return
    approach = ramp(t, 7.83, 9.42)
    swat = ramp(t, 9.82, 10.00)
    chase = ramp(t, 10.11, 11.32)
    x = 35 + 19*approach + 4*swat + 10*chase
    cat(parts, x, 257, 1.1*approach + .18*swat + .82*chase)
    fall = ramp(t, 7.83, 8.68)
    roll = ramp(t, 9.94, 10.58)
    bx = 84 - 16*fall + 14*roll
    by = 232 + 29*fall - 5*math.sin(math.pi*fall) - 2.6*math.sin(math.pi*roll)
    disc(draw, bx, by, 3.1, 2.7, '#cb5c71', '#985867')
    rect(draw, bx+1, by-3, 2, 1, '#73966f')


def blender(d, t, on, fill, tip, fruit):
    panel(d, (116, 226, 24, 13), '#78928f', '#496674', '#4b5b65')
    rect(d, 117, 231, 5, 4, '#eea465' if on else '#a58a78')
    rect(d, 128, 231, 9, 2, '#536977')
    x = 128 + 13*tip + (.64*math.sin(t * 57) if on else 0.)
    y = 197+5*tip
    polygon(d, [(x+8, y+3+7*tip), (x+17, y+4+7*tip), (x+17, y+18), (x+10, y+21),
                (x+9, y+18), (x+14, y+15), (x+14, y+7+7*tip), (x+9, y+7+7*tip)], '#789b9d')
    polygon(d, [(x-11, y), (x+11, y+10*tip), (x+8, y+28), (x-8, y+28-5*tip)], '#8faea6')
    polygon(d, [(x-9, y+2), (x+9, y+2+10*tip), (x+6, y+26), (x-6, y+26-5*tip)], '#cad7c1')
    level = 26-16*fill
    if fill > .04:
        polygon(d, [(x-8, y+level), (x+8, y+level+.8*math.sin(t*24)*on+7*tip),
                    (x+6, y+26), (x-6, y+26-5*tip)], '#d37881')
        rect(d, x-5, y+level+3, 10, 1, '#ef9b9d')
    if fruit > .05:
        for i in range(4):
            fx = x-5+i*3 + 1.5*math.sin(t*21+i)*on
            fy = y+19+3*i%5-3*math.sin(t*17+i)*on
            disc(d, fx, fy, 2, 2, '#c64f60')
            rect(d, fx, fy-2, 2, 1, '#79936e')
    rect(d, x-10, y-1, 21, 2, '#f0e6c7')
    return x, y


def lid_scene(t, correct):
    stage = room('lid').copy()
    props = Image.new('RGBA', GRID)
    d = ImageDraw.Draw(props)
    parts = []
    startup = 3.76 if correct else 1.61
    erupt = 6.65
    on = startup <= t < (6.17 if correct else 9.08)
    glass = ramp(t, 7.65, 8.98) if correct else 0
    tip = pulse(t, 7.06, 7.65, 8.98, 9.63) if correct else 0
    lift = pulse(t, .75, 1.51, 1.77, 2.94) if correct else 0
    lid_x = 103+25*ramp(t, 1.34, 2.32) if correct else 103
    lid_y = 227-29*ramp(t, .8, 2.31)-6*lift if correct else 227
    reach = pulse(t, .57, startup, startup+.09, startup+.54)
    take_lid = pulse(t, .57, .82, 2.31, 3.12) if correct else 0
    recoil = pulse(t, erupt-.11, 7.17, 7.45, 9.04) if not correct else 0
    wipe = pulse(t, 10.0, 11.0, 11.42, 12.23) if not correct else 0
    walk = 8 * ramp(t, 6.17, 7.16) if correct else 0
    x = 94 + walk + 4*take_lid - 7*recoil
    y = 224 + 3*recoil - 1.6*reach
    right = between((x+13, y+6), (117, 232), reach)
    if correct:
        remove = ramp(t, 6.18, 7.02)
        lid_x, lid_y = between((lid_x, lid_y), (103,227), remove)
        right = between(right, (lid_x-7, lid_y-1), take_lid)
        right = between(right, (lid_x-6, lid_y-1), pulse(t, 5.96, 6.20, 7.03, 7.24))
        right = between(right, (125+13*tip, 209+6*tip), pulse(t, 7.06, 7.62, 9.3, 9.75))
    else:
        right = between(right, (x+8, y-13), wipe)
    left = between((x-4, y+8), (x-8, y-10), recoil)
    if not correct:
        kitchen_cat(parts, d, t)
    pose(parts, d, x, y, left, right, feet_at(94+walk, walk), t,
         mood=6.5 if (not correct and 6.5 < t < 8.45) else 13.95 if not correct and t > 8.45 else 0,
         down=.27 if t < 4 else 0., glasses=True)
    liquid = .58 + .08*ramp(t, startup, startup+2.) - .55*(glass if correct else ramp(t, erupt, 7.45))
    bx, by = blender(d, t, on, liquid, tip, 1-ramp(t, startup, startup+1.5))
    lid_shape(d, lid_x, lid_y)
    polygon(d, [(149, 214), (164, 214), (162, 230), (151, 230)], '#9caaa3')
    polygon(d, [(151, 217), (162, 217), (160, 229), (153, 229)], '#d8ddc7')
    if glass > .02:
        polygon(d, [(152, 229-11*glass), (161, 229-11*glass), (160, 229), (153, 229)], '#d57985')
        if 7.65 < t < 9.02:
            d.line((round(bx+9), round(by+8), 156, 228-round(9*glass)), fill='#d57e8a', width=2)
    if not correct and t >= erupt:
        for i in range(16):
            start = erupt+i*.045
            travel = max(0, t-start)
            dx = -44+6*i
            floor = 228 + i%4 if dx > -18 else 261 + i%3
            sx = 128 + dx*min(1, travel/.99)
            sy = 197 - (31+i%5*7)*math.sin(math.pi*min(1, travel/(1.05+i%3*.1))) + (floor-197)*min(1, travel/1.48)**1.7
            if t >= start and t < start+1.68:
                disc(d, sx, sy, 1.5+i%3*.5, 2+i%2, '#de7893')
            if t >= start+1.56:
                disc(d, 128+dx, floor, 3+i%3, 1, '#bd657b')
        paint = ramp(t, erupt+.49, erupt+.86)
        reduce = ramp(t, 11., 11.34)
        if paint > .01:
            disc(d, x+6, y-21, 4.3*paint, 2.8, '#df8095')
            if reduce < .6:
                disc(d, x+11, y-21, 3*paint, 2.6, '#e88d9b')
            rect(d, x+9, y-19, 2, 2+3*paint*(1-reduce), '#ca6b83')
    close = pulse(t, .2, 1.5, 2.28, 4.0)
    end = ramp(t, 5.4, 8.6) if correct else ramp(t, 4.6, 7.25)
    camera = crop(108+12*end+6*close, 181+17*close+14*end, 152-21*close-12*end)
    return stage, props, camera, ''.join(parts)


def chair(d, x):
    rect(d, x-12, 237, 28, 5, '#6a7991')
    rect(d, x-13, 233, 29, 5, '#8d9da9')
    polygon(d, [(x+10, 236), (x+12, 204), (x+17, 202), (x+17, 237)], '#536478')
    rect(d, x+10, 204, 8, 3, '#a1aca9')
    rect(d, x, 240, 4, 18, '#516276')
    d.line((x-10, 258, x+14, 258), fill='#485568', width=3)
    for fx in (-9, 12):
        disc(d, x+fx, 262, 3, 3, INK)
        rect(d, x+fx-1, 261, 2, 1, '#a1a9a8')


def stool(d, x):
    polygon(d, [(x-8, 240), (x-4, 240), (x-7, 263), (x-12, 263)], '#8d685b')
    polygon(d, [(x+6, 240), (x+10, 240), (x+15, 263), (x+11, 263)], '#8d685b')
    rect(d, x-9, 251, 21, 3, '#a98264')
    rect(d, x-12, 236, 25, 5, '#d7ad73')
    rect(d, x-11, 236, 23, 1, '#ffe2a1')


def party_box(d, x, y, tilt):
    polygon(d, [(x-13, y), (x+11, y+tilt), (x+10, y+16+tilt), (x-11, y+16)], '#b77a5d')
    polygon(d, [(x-13, y), (x+11, y+tilt), (x+9, y+4+tilt), (x-12, y+4)], '#e4b47c')
    rect(d, x-4, y+6+tilt*.4, 9, 5, '#f2d27f')
    rect(d, x-2, y+7+tilt*.4, 5, 1, '#b96364')
    rect(d, x-1, y+5+tilt*.4, 1, 5, '#b96364')


def shelf_cat(parts, draw, t):
    if t < 8.42:
        return
    prowl = ramp(t, 8.42, 10.08)
    retreat = ramp(t, 10.41, 12.95)
    x = 33 + 20*prowl - 17*retreat
    cat(parts, x, 257, 1.16*prowl - .94*retreat)
    flutter = ramp(t, 8.42, 9.36)
    if t < 10.27:
        rx, ry = 82 - 16*flutter, 220 + 42*flutter
    else:
        rx, ry = x+14, 259
    wave = math.sin(t*9) * (1 if t > 10.27 else 1-flutter)
    points = [(round(rx+i*2), round(ry+math.sin(i*1.3+wave)*1.7+wave)) for i in range(4)]
    draw.line(points, fill='#e0a7ca', width=2)


def chair_scene(t, correct):
    stage = room('chair').copy()
    d = ImageDraw.Draw(stage)
    parts = []
    props = Image.new('RGBA', GRID)
    fore = ImageDraw.Draw(props)
    wobble = pulse(t, 4.5, 5.62, 6.12, 6.64) if not correct else 0
    slip = ramp(t, 6.48, 7.47) if not correct else 0
    arrive = ramp(t, .92, 2.14)
    up = ramp(t, 2.08 if not correct else 3.14, 4.14 if not correct else 4.93)
    take = ramp(t, 5.27, 6.46)
    down = ramp(t, 7.1, 8.55) if correct else 0
    visible_stool = 52+52*ramp(t, .89, 2.96) if correct else 52
    chair_x = 105+35*slip + (1.5*math.sin(t*18)*wobble if not correct else 0)
    stool(d, visible_stool)
    chair(d, chair_x if not correct else 105+44*ramp(t, .56, 1.73))
    foot_touch = pulse(t, .55, 1.57, 2.17, 2.78) if not correct else 0
    height = (27 if correct else 29)*up*(1-slip)*(1-down)
    x = 89 + 15*arrive-14*slip+2.1*math.sin(t*14)*wobble
    if correct:
        # The first movement toward the chair stops, then he brings the stool forward.
        x = 89-17*pulse(t, .55, 1.43, 1.59, 3.06)+15*ramp(t, 2.42, 3.28)-5*down
    y = 224-height+9*slip-4*ramp(t, 8., 10.0)*slip
    feet = feet_at(x, 0, height, max(height, 30*foot_touch))
    if correct and .60 <= t < 3.13:
        feet = feet_at(x, 16*arrive)
    elif not correct and foot_touch > .03:
        feet = (feet[0], (100+4*arrive, GROUND-max(height, 30*foot_touch)))
    grip = pulse(t, 3.65, 5.63, 6.85, 7.68) if not correct else pulse(t, 4.32, 5.69, 7.17, 8.57)
    fall_box = ramp(t, 6.45, 8.39) if not correct else 0
    settle_box = ramp(t, 8.39, 9.22) if not correct else 0
    bx = 128 - 28*fall_box - 6*settle_box - (5*down if correct else 0)
    # The carry follows the hand down after the lift. The shelf lip is the spatial anchor.
    by = 159 - 2*take+43*fall_box+44*settle_box+(45*down if correct else 0)
    left = between((x-5, y+7), (x-4, y-18), slip)
    right = between((x+9, y+6), (bx-6, by+8), grip)
    if correct and t > 6.47:
        right = (bx-11, by+10)
    if correct and t < 3.0:
        move_stool = pulse(t, .68, 1.53, 2.86, 3.10)
        right = between(right, (visible_stool+8, 236), move_stool)
    if not correct:
        shelf_cat(parts, fore, t)
    left, right = pose(parts, fore, x, y, left, right, feet, t,
                       mood=6.55 if not correct and 5.5 < t < 8.8 else 13.75 if not correct and t > 8.8 else 0,
                       down=.30 if t < 2.0 else 0.)
    if correct and t > 6.47:
        bx, by = right[0]+11, right[1]-10
    party_box(fore, bx, by, 14*fall_box*(1-ramp(t, 8.6, 9.4)))
    if not correct and t > 7.29:
        colors = ('#dfa463', '#d87c72', '#94b9af', '#d5a2c7')
        for i in range(17):
            u = max(0., t-7.29-i*.045)
            if u <= 0:
                continue
            dx = i*5.1-39
            xx = 112+dx*min(1, u/1.72)
            yy = min(260+i%4, 188-(38+i%5*8)*min(1,u/.65)+32*u*u)
            col = colors[i%4]
            if i%3 == 0:
                fore.line((round(xx-3), round(yy+1), round(xx), round(yy-2), round(xx+3), round(yy+2)), col, 2)
            else:
                rect(fore, xx, yy, 2+i%3, 2, col)
    focus = pulse(t, 2.3, 4.66, 6.19, 7.55)
    end = ramp(t, 8.44, 9.78)
    return stage, props, crop(105+12*focus-8*end, 179-5*focus+7*end, 157-23*focus-8*end), ''.join(parts)


def sock_shape(d, x, y, color):
    polygon(d, [(x-2,y-9), (x+4,y-9), (x+3,y-2), (x+8,y), (x+8,y+4),
                (x+3,y+5), (x-2,y+1)], color)
    rect(d, x-1, y-8, 4, 1, '#f29b86')


def shirt(d, x, y, tint):
    fill = mix_color('#f5e9c5', '#e1a1b3', tint)
    edge = mix_color('#b0af98', '#b87a9d', tint)
    shape = [(x-6,y-11),(x+6,y-11),(x+14,y-6),(x+10,y+2),(x+7,y-1),(x+7,y+14),
             (x-7,y+14),(x-7,y-1),(x-10,y+2),(x-14,y-6)]
    polygon(d, [(a+1,b+1) for a,b in shape], edge)
    polygon(d, shape, fill)
    d.line((round(x-5), round(y-10), round(x), round(y-7), round(x+5), round(y-10)), fill=edge)
    rect(d, x-6, y+11, 12, 1, edge)


def laundry_cat(parts, draw, t):
    if t < 9.49:
        return
    peek = ramp(t, 9.49, 10.26)
    lower = ramp(t, 12.22, 12.94)
    if lower < 1.:
        cat(parts, 57, 251 - 13*peek + 13*lower, 1.1*peek+.3*lower)
        # The hamper stays in front of the mascot as it rises and ducks back down.
        panel(draw, (47,243,28,18), '#9f887a', '#786b77', '#6a777a')
        for i in range(3):
            rect(draw, 51+i*8, 247, 3, 9, '#bd9f8b')
    tumble = ramp(t, 10.64, 11.53)
    bx = 72 + 9*tumble
    by = 242 + 19*tumble - 5*math.sin(math.pi*tumble)
    disc(draw, bx, by, 3.6, 3.4, '#e6c37c', '#af916a')
    draw.line((round(bx-1),round(by-1),round(bx+1),round(by+1)), fill='#fbe1a0')


def washer(d, turn_time, spin, open_, pink):
    panel(d, (109, 189, 54, 68), '#d5d5bb', '#798e8d', '#5a747b')
    rect(d, 112, 195, 45, 8, '#acb7a9')
    rect(d, 116, 197, 12, 3, '#687c7b')
    if spin > .12:
        rect(d, 116, 197, 9*spin, 1, '#8cbb9f')
    disc(d, 151, 199, 3, 3, '#6f8786')
    disc(d, 136, 226, 18, 18, '#6a7d89', '#63737b')
    disc(d, 136, 226, 14, 14, '#617b87' if open_ < .5 else '#8b9999')
    for i in range(6):
        angle = i*math.tau/6 + 4.1*turn_time
        cx, cy = 136+8.4*math.cos(angle), 226+8.4*math.sin(angle)
        disc(d, cx, cy, 5, 3, mix_color('#e4d9b8','#d49aaa',pink))
        if spin > .05:
            rect(d, cx, cy, 2, 1, PAPER)
    if open_ > .01:
        disc(d, 136-24*open_, 226, max(2, 17-10*open_), 17, '#738b90', '#4d6975')
        disc(d, 136-24*open_, 226, max(1.,14-9*open_), 14, '#97abad')
    else:
        d.arc((122,212,150,239), 187, 300, '#b0c5be', 2)


def sock_scene(t, correct):
    stage = room('sock').copy()
    d = ImageDraw.Draw(stage)
    fore_im = Image.new('RGBA', GRID)
    fore = ImageDraw.Draw(fore_im)
    parts = []
    transfer = pulse(t, .50, 2.5, 2.84, 3.36)
    wash_in = 3.45 if not correct else 3.93
    wash_out = 8.8 if not correct else 7.51
    retrieve = ramp(t, wash_out+.41, wash_out+1.61)
    spin = ramp(t, wash_in, wash_in+.63)*(1-ramp(t, wash_out-.53, wash_out))
    open_ = 1-ramp(t, wash_in-.53, wash_in) + ramp(t, wash_out, wash_out+.59)
    pink = 0 if correct else ramp(t, wash_in+.88, wash_out-1.51)
    turn_time = min(max(0., t-wash_in), wash_out-wash_in)
    washer(d, turn_time, spin, open_, pink)
    panel(d, (47, 243, 28, 18), '#9f887a', '#786b77', '#6a777a')
    for i in range(3):
        rect(d, 51+i*8, 247, 3, 9, '#bd9f8b')
    move = 8*ramp(t, 1.34, 2.79)-6*retrieve
    x = 94 + move
    y = 224+3*transfer-2*retrieve
    right = between((x+12,y+3),(123,224), transfer)
    left = (x-4, y+7)
    put = pulse(t, .69, 2.07, 2.66, 3.30) if correct else 0
    if correct:
        x -= 13*put
        left = between((x-5,y+6),(67,239),put)
        right = between(right, (x+8,y+3), put)
    pull_shirt = ramp(t, wash_out+.18,wash_out+.72)
    right = between(right, (123-12*retrieve, 224-17*retrieve), pull_shirt)
    close = pulse(t, wash_in-.63,wash_in-.29,wash_in+.20,wash_in+.53)
    right = between(right, (113+4*(1-open_),221),close)
    if not correct:
        laundry_cat(parts, fore, t)
    _, palm = pose(parts, fore, x, y, left, right, feet_at(x), t,
                   mood=6.7 if not correct and wash_out+.63 < t < wash_out+2.7 else 0,
                   down=.26*(1-retrieve))
    if correct:
        drop = ramp(t, 2.62, 3.05)
        sx, sy = between((palm[0]-1,palm[1]+1),(61,247),put)
        sx, sy = between((sx,sy),(61,247),drop)
        sock_shape(fore, sx, sy, RED)
    elif t < 3.41:
        drop = ramp(t, 2.55, 3.41)
        sx, sy = between((palm[0],palm[1]+1),(136,231),drop)
        sock_shape(fore,sx,sy,RED)
    if retrieve > .06:
        sx, sy = between((136,228),(palm[0]+2,palm[1]+9),retrieve)
        shirt(fore, sx, sy, pink)
    zoom = pulse(t, wash_in-.40, wash_in+1.75,wash_out-.41,wash_out+1.40)
    reveal = ramp(t, wash_out+.48,wash_out+1.9)
    return stage, fore_im, crop(111+23*zoom-7*reveal, 184+34*zoom+6*reveal,
                               144-54*zoom-10*reveal), ''.join(parts)


SCENES = {
    'skipped-lid': lid_scene,
    'rolling-chair-shortcut': chair_scene,
    'one-red-sock': sock_scene,
}
