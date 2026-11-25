"""Build the One Trip comedy Short as pixel animation on a paper set."""

import argparse
from functools import lru_cache
import math
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import master_audio
from one_bad_decision import EXPORT, FPS, mix_foley, ramp
from render import encode, verify


GRID = (180, 320)
PAPER = 3
SIZE = tuple(v * PAPER for v in GRID)
SECONDS = 16
GROUND = 263
INK = '#262331'
CREAM = '#fff1cd'
CORAL = '#d66654'
GOLD = '#f6bd62'
TEAL = '#3b7774'
PANTS = '#414653'
SKIN = '#bb7854'
CUES = {'lift': .85, 'unlock': 4.42, 'snag': 5.52, 'tear': 6.85, 'bounce': 7.55,
        'catch': 8.04, 'key': 8.54, 'close': 11.1, 'rattle': 12.22}


def xy(x, y):
    return round(x), round(y)


def between(a, b, p):
    return tuple(first + (last - first) * p for first, last in zip(a, b))


def polygon(draw, points, color):
    draw.polygon([xy(*point) for point in points], fill=color)


def piece(draw, x, y, points, color):
    polygon(draw, [(x + dx, y + dy) for dx, dy in points], color)


def rect(draw, x, y, w, h, color):
    draw.rectangle((*xy(x, y), *xy(x + w - 1, y + h - 1)), fill=color)


def joint(a, target, upper, lower, bend):
    """Solve a two-segment limb and constrain its endpoint to its reach."""
    ax, ay = a
    dx, dy = target[0] - ax, target[1] - ay
    reach = math.hypot(dx, dy)
    ux, uy = (dx / reach, dy / reach) if reach else (1, 0)
    span = min(upper + lower - .15, max(abs(upper - lower) + .15, reach))
    projection = (upper * upper - lower * lower + span * span) / (2 * span)
    offset = math.sqrt(max(0, upper * upper - projection * projection)) * bend
    return ((ax + ux * projection - uy * offset, ay + uy * projection + ux * offset),
            (ax + ux * span, ay + uy * span))


def limb(draw, base, target, lengths, bend, color, width):
    elbow, hand = joint(base, target, *lengths, bend)
    points = [xy(*p) for p in (base, elbow, hand)]
    draw.line(points, fill=INK, width=width + 2, joint='curve')
    draw.line(points, fill=color, width=width, joint='curve')
    return hand


def paper_piece(draw, points, face, edge):
    points = [(x * PAPER, y * PAPER) for x, y in points]
    draw.polygon([(x + 4, y + 6) for x, y in points], fill=edge)
    draw.polygon(points, fill=face)


@lru_cache(maxsize=1)
def set_background():
    image = Image.new('RGB', SIZE, '#d5ad9e')
    draw = ImageDraw.Draw(image)
    paper_piece(draw, [(0, 0), (110, 0), (105, 237), (0, 241)], '#edccac', '#c79b91')
    paper_piece(draw, [(0, 89), (33, 95), (82, 237), (53, 242), (0, 192)], '#f2d8b5', '#e8c4a5')
    paper_piece(draw, [(3, 104), (41, 99), (44, 232), (3, 236)], '#c19588', '#a57a76')
    paper_piece(draw, [(6, 106), (37, 102), (38, 231), (6, 233)], '#af817d', '#956e73')
    paper_piece(draw, [(0, 238), (180, 237), (180, 247), (0, 250)], '#a87371', '#8f605f')
    paper_piece(draw, [(0, 248), (180, 245), (180, 320), (0, 320)], '#bd877c', '#996b66')
    for x in range(-24, 225, 24):
        draw.line((PAPER * x, 749, PAPER * (x * 1.34 - 14), 960), fill='#ac786c', width=2)
    for y in (267, 289, 310):
        draw.line((0, y * PAPER, SIZE[0], y * PAPER - 9), fill='#a9756a', width=2)
    paper_piece(draw, [(120, 249), (163, 248), (175, 258), (115, 260)], '#d7af7c', '#926761')
    for y in range(251, 259, 2):
        draw.line((354, y * PAPER, 509, y * PAPER - 4), fill='#c39769', width=2)
    paper_piece(draw, [(61, 113), (95, 111), (98, 145), (64, 147)], '#aa776a', '#926660')
    paper_piece(draw, [(65, 116), (91, 115), (93, 141), (67, 143)], '#f8e5bc', '#8f6359')
    draw.polygon([(204, 419), (222, 373), (242, 410), (252, 389), (269, 418)], fill='#68908b')
    draw.ellipse((248, 353, 267, 372), fill='#db936b')
    return image


@lru_cache(maxsize=1)
def paper_grain():
    rng = np.random.default_rng(47)
    w, h = SIZE
    grain = rng.normal(0, 2.6, (h, w))
    fibers = rng.choice([0, 3, -4], size=(h, w), p=(.94, .035, .025))
    yy, xx = np.ogrid[:h, :w]
    return (grain + fibers - 21 * ((xx / w - .4)**2 + (yy / h - .48)**2)).astype(np.int16)[:, :, None]


def orange(draw, x, y, bright=True):
    piece(draw, x, y, [(-3, -4), (3, -4), (5, -2), (5, 3), (2, 5), (-3, 5), (-5, 2), (-5, -2)], '#733e41')
    piece(draw, x, y, [(-3, -3), (2, -3), (4, -1), (4, 2), (2, 4), (-2, 4), (-4, 2), (-4, -1)], '#ef7a36' if bright else '#cf713f')
    rect(draw, x - 2, y - 2, 3, 2, '#ffba5e')
    rect(draw, x + 1, y - 4, 3, 1, '#4b755c')


def key(draw, x, y):
    rect(draw, x - 1, y - 1, 12, 5, '#714044')
    rect(draw, x + 3, y, 7, 2, '#fff098')
    rect(draw, x + 8, y + 1, 2, 3, '#f6c66e')
    rect(draw, x, y - 3, 5, 7, '#ec655b')
    rect(draw, x + 1, y - 2, 2, 3, '#ffe1ac')


def carton(draw, x, y):
    piece(draw, x, y, [(-10, 0), (-7, -5), (6, -5), (10, -2), (9, 5), (-10, 5)], INK)
    piece(draw, x, y, [(-9, -1), (-6, -4), (5, -4), (9, -2), (8, 4), (-9, 4)], '#a7c394')
    rect(draw, x - 8, y, 17, 1, '#e5edba')
    for dx in (-5, -1, 3, 7):
        rect(draw, x + dx, y + 2, 2, 2, '#64897c')


def bag(draw, x, y, fill='produce', torn=False):
    """Position the bag by its handle so it can attach to a wrist or lever."""
    draw.line([xy(x - 5, y + 9), xy(x - 5, y + 2), xy(x + 4, y + 2), xy(x + 5, y + 9)], fill='#876253', width=2)
    if fill == 'produce':
        orange(draw, x + 4, y + 8)
        piece(draw, x, y, [(-7, 9), (-8, 2), (-5, 3), (-3, 7), (-1, 2), (1, 9)], '#6d8d63')
    elif fill == 'bread':
        piece(draw, x, y, [(-7, 10), (-8, 0), (-5, -4), (-1, -3), (1, 10)], GOLD)
        rect(draw, x - 6, y + 1, 4, 1, '#a37555')
        rect(draw, x - 5, y + 5, 4, 1, '#a37555')
    shape = [(-9, 8), (10, 8), (8, 24), (-7, 24)]
    if torn:
        shape = [(-9, 8), (10, 8), (6, 13), (8, 16), (1, 17), (4, 21), (-1, 24), (-7, 24)]
    piece(draw, x + 1, y + 1, shape, '#705044')
    piece(draw, x, y, shape, '#c89966')
    piece(draw, x, y, [(-9, 8), (-5, 10), (-4, 23), (-7, 24)], '#a77757')
    rect(draw, x + 1, y + 10, 5, 1, '#e8c18b')


def foot_at(x, distance, offset):
    step = (distance / 18 + offset) % 1
    if step < .5:
        return x + 4.5 - 18 * step, GROUND
    travel = (step - .5) * 2
    return x - 4.5 + 9 * travel, GROUND - 6 * math.sin(math.pi * travel)


def actor(draw, x, y, left, right, feet, mood):
    """Draw a fixed-size sprite rig with fixed bone lengths."""
    rect(draw, x - 13, GROUND + 2, 29, 2, '#885f62')
    rect(draw, x - 9, GROUND + 4, 21, 1, '#a5716d')
    for dx, foot, color in ((-5, feet[0], '#343745'), (5, feet[1], PANTS)):
        fx, fy = limb(draw, (x + dx, y + 14), foot, (13, 13), -1, color, 7)
        piece(draw, fx, fy, [(-4, -3), (4, -3), (8, -1), (8, 2), (-4, 2)], INK)
        rect(draw, fx - 3, fy - 1, 10, 2, '#795757')
        rect(draw, fx - 3, fy + 1, 10, 1, CREAM)
    left = limb(draw, (x - 8, y - 3), left, (11, 11), 1, '#aa5148', 6)
    piece(draw, x, y, [(-10, -8), (8, -8), (12, -3), (11, 15), (8, 18), (-10, 18), (-12, 13), (-13, 0)], INK)
    piece(draw, x, y, [(-9, -7), (8, -7), (10, -3), (10, 14), (7, 16), (-10, 16), (-11, 12), (-11, 0)], CORAL)
    rect(draw, x - 10, y + 12, 17, 3, '#ae524b')
    rect(draw, x - 8, y + 1, 6, 2, '#ec8a68')
    rect(draw, x - 4, y - 13, 9, 6, '#a55d46')
    head_x, head_y = x + 2, y - 20
    piece(draw, head_x, head_y, [(-13, -7), (-8, -16), (6, -17), (13, -10), (15, 5), (10, 12), (4, 14), (-7, 13), (-13, 7)], INK)
    piece(draw, head_x, head_y, [(-11, -6), (-7, -13), (7, -14), (12, -8), (14, 4), (9, 11), (-4, 12), (-10, 8)], SKIN)
    piece(draw, head_x, head_y, [(-14, 2), (-15, -10), (-11, -15), (-7, -16), (-6, -19), (3, -20), (7, -17), (12, -17), (15, -11), (9, -10), (5, -12), (-1, -10), (-7, -11), (-9, -3)], '#342b37')
    rect(draw, head_x - 12, head_y + 1, 4, 5, '#d88e68')
    eye_height = 2 if mood == 'flat' else 6
    for dx in (-2, 7):
        rect(draw, head_x + dx - 2, head_y - 4, 6, eye_height, CREAM)
        rect(draw, head_x + dx + (0 if mood == 'flat' else 1), head_y - 4, 2, eye_height, INK)
        rect(draw, head_x + dx - 2, head_y - 7, 6, 2, '#462e36')
    rect(draw, head_x + 10, head_y + 2, 5, 3, '#dc9465')
    rect(draw, head_x + 4, head_y + 7, 5, 3 if mood == 'shock' else 1, INK)
    right = limb(draw, (x + 7, y - 4), right, (11, 11), 1, '#e98464', 6)
    for hx, hy in (left, right):
        rect(draw, hx - 2, hy - 2, 5, 5, '#df986e')
    return left, right


def draw_cat(draw, x, t):
    """A small cat scouts the orange, then exits carrying it."""
    taking = t >= 10.65
    y = 253
    body = '#54465b'
    tail = [(x - 6, y - 2), (x - 10, y - 7), (x - 12, y - 11 + 2 * math.sin(t * 16))]
    draw.line([xy(*p) for p in tail], fill=body, width=2)
    piece(draw, x, y, [(-7, -3), (6, -4), (8, 0), (5, 3), (-7, 3)], body)
    cx = x + 8
    crouch = 2 * (ramp(t, 10.29, 10.49) - ramp(t, 10.52, 10.65))
    cy = y - 3 + crouch
    piece(draw, cx, cy, [(-5, -2), (-4, -7), (-1, -4), (2, -4), (4, -7), (5, -2), (5, 3), (-4, 4)], body)
    rect(draw, cx + 2, cy, 1, 1, '#f8ddaa')
    for index, dx in enumerate((-5, 4)):
        stride = round(2 * math.sin(t * 18 + index * math.pi))
        rect(draw, x + dx + stride, y + 2, 2, 4, body)
    if taking:
        orange(draw, cx + 6, cy + 3)


def set_door(image, open_amount, interior_key, knob_offset):
    """Paint the key on the interior layer so the door occludes it on closing."""
    draw = ImageDraw.Draw(image)
    paper_piece(draw, [(113, 245), (113, 109), (118, 101), (170, 102), (174, 109), (174, 245)], '#a37769', '#916a64')
    paper_piece(draw, [(116, 244), (116, 108), (120, 105), (168, 105), (171, 109), (171, 245)], '#f1d3a6', '#9d7569')
    paper_piece(draw, [(120, 243), (120, 110), (168, 110), (168, 243)], '#39343d', '#654e50')
    if open_amount:
        paper_piece(draw, [(120, 228), (168, 225), (168, 243), (120, 243)], '#a98970', '#72565a')
        paper_piece(draw, [(120, 236), (155, 227), (165, 239), (120, 241)], '#d7ad77', '#a88463')
    if interior_key:
        sprite = Image.new('RGBA', GRID)
        key(ImageDraw.Draw(sprite), *interior_key)
        sprite = sprite.resize(SIZE, Image.Resampling.NEAREST)
        image.paste(sprite, (0, 0), sprite)
    edge = 120 + 29 * open_amount
    paper_piece(draw, [(edge, 111 + 13 * open_amount), (167, 111), (167, 241), (edge, 243 - 8 * open_amount)], TEAL, '#244b50')
    for y, h in ((124, 43), (180, 47)):
        corner = y + 10 * open_amount
        paper_piece(draw, [(edge + 3, corner), (163, y), (163, y + h), (edge + 3, corner + h - 9 * open_amount)], '#346765', '#2c5759')
        draw.line((PAPER * (edge + 4), PAPER * (corner + 1), 163 * PAPER, PAPER * y), fill='#72938a', width=3)
    hx = edge + 3
    hy = 214 - 2 * open_amount
    paper_piece(draw, [(hx, hy - 3), (hx + 5, hy - 3), (hx + 5, hy + 8), (hx, hy + 8)], '#9d7956', '#2d5557')
    draw.line((hx * PAPER, hy * PAPER, (hx + 9) * PAPER, (hy + knob_offset) * PAPER), fill='#f0ca7d', width=7)
    draw.line(((hx + 2) * PAPER, (hy + 5) * PAPER, (hx + 2) * PAPER, (hy + 7) * PAPER), fill=INK, width=3)
    return hx, hy


@lru_cache(maxsize=2)
def font(size):
    return ImageFont.truetype('arialbd.ttf', size)


def caption(image, text, y):
    draw = ImageDraw.Draw(image)
    face = font(33 if len(text) < 13 else 29)
    width = draw.textlength(text, font=face)
    x = (SIZE[0] - width) / 2
    draw.polygon([(x - 13, y), (x + width + 13, y - 4), (x + width + 15, y + 44), (x - 15, y + 48)], fill='#d19e82')
    draw.polygon([(x - 15, y - 4), (x + width + 14, y - 8), (x + width + 13, y + 39), (x - 17, y + 43)], fill=CREAM)
    draw.text((x, y + 1), text, fill=INK, font=face)


def scene_at(t, *, draw_actor=actor, draw_thief=draw_cat, second_tug=False):
    image = set_background().copy()
    opening = ramp(t, CUES['unlock'], 5.4) * (1 - ramp(t, 9.63, CUES['close']))
    key_travel = ramp(t, CUES['tear'], CUES['key'])
    key_x, key_y = 129 + 16 * key_travel, 219 + 19 * key_travel - 31 * math.sin(math.pi * key_travel)
    # The thrown key goes in front of the actor and then behind the door leaf.
    interior = (key_x, key_y) if CUES['key'] <= t < CUES['close'] else None
    rattle = ramp(t, 11.95, CUES['rattle']) * (1 - ramp(t, CUES['rattle'], 12.62))
    hx, hy = set_door(image, opening, interior, 4 * rattle)
    sprite = Image.new('RGBA', GRID)
    draw = ImageDraw.Draw(sprite)

    if 9.31 <= t < 12.67:
        xc = 8 + 38 * ramp(t, 9.31, 10.29) - 56 * ramp(t, 10.66, 12.50)
        draw_thief(draw, xc, t)

    distance = 63 * ramp(t, 1.10, 3.79)
    knee_dip = ramp(t, CUES['tear'], CUES['catch'])
    pull = ramp(t, CUES['snag'], CUES['tear'])
    if second_tug:
        pull = .46 * ramp(t, 5.63, 5.99) - .29 * ramp(t, 6.01, 6.27) + .83 * ramp(t, 6.30, CUES['tear'])
    step_in = 18 * ramp(t, 4.47, 5.38)
    recover = ramp(t, 10.82, 11.86)
    pocket = ramp(t, 12.66, 13.17) * (1 - ramp(t, 13.47, 14.28))
    walk_position = 35 + distance + step_in
    x = walk_position - 6 * pull - 5 * knee_dip + 6 * recover - 4 * pocket
    y = 224 + 11 * (ramp(t, .06, .72) - ramp(t, .76, 1.10))
    y += 8 * knee_dip * (1 - recover)
    y += 4 * pocket + 2 * ramp(t, 14.34, 15.08)
    if 1.1 <= t < 3.79:
        y -= 2 * abs(math.sin(distance * math.pi / 9))
    feet = (foot_at(walk_position, distance + step_in, 0), foot_at(walk_position, distance + step_in, .5))

    # Hold the bags above the knees so the alternating steps remain visible.
    hold_left = (x - 5, y + 1)
    hold_right = (x + 16, y + 1)
    last_x, last_y = 52, 236
    right = hold_right
    if t < 1.1:
        right = between(hold_right, (last_x, last_y), ramp(t, .13, CUES['lift']))
    elif t <= CUES['unlock']:
        right = between(hold_right, (124, 219), ramp(t, 3.79, CUES['unlock']))
    elif t < CUES['tear']:
        hand_up = ramp(t, 4.71, CUES['snag'])
        release = ramp(t, CUES['unlock'], 4.71)
        right = between(between((124, 219), hold_right, release), (hx - 5 - 7 * pull, hy + 8), hand_up)
    else:
        catch = ramp(t, 7.11, CUES['catch'])
        hold_left = between(hold_left, (x + 6, y + 11), catch)
        right = between((x + 22, y - 4), (x + 22, y + 11), catch)
        right = between(right, (hx + 1, hy + 2), rattle)
        right = between(right, (x + 8, y + 21), pocket)

    mood = 'flat' if t >= 12.62 else 'shock' if t >= CUES['snag'] else 'sure'
    left_hand, right_hand = draw_actor(draw, x, y, hold_left, right, feet, mood)
    if t < CUES['tear']:
        bag(draw, *left_hand, 'bread')
        bag(draw, left_hand[0] + 9, left_hand[1] - 3, None)
        carton(draw, left_hand[0] + 8, left_hand[1] + 4)
        if t < 1.1:
            position = between((last_x, last_y), right_hand, ramp(t, CUES['lift'], 1.1))
            bag(draw, *position)
        elif t < CUES['snag']:
            bag(draw, *right_hand)
        else:
            bx = hx + 4 - 7 * pull
            draw.line([xy(hx + 5, hy), xy(bx + 4, hy + 8)], fill='#876253', width=2)
            bag(draw, bx, hy - 1)
        if 3.53 <= t < CUES['unlock'] + .4:
            kx, ky = right_hand
            key(draw, kx - 8, ky + 1)
        elif CUES['unlock'] + .4 <= t < CUES['tear']:
            key(draw, right_hand[0] - 4, right_hand[1] + 1)
    else:
        fall = ramp(t, CUES['tear'], 7.65)
        bag(draw, 149 - 23 * fall, 211 + 29 * fall, None, torn=True)
        piece(draw, 89, 252, [(-8, 4), (-3, -2), (2, 0), (7, -2), (6, 4)], '#996d56')
        progress = ramp(t, CUES['tear'], CUES['catch'])
        held = (left_hand[0] + 7, left_hand[1] + 2)
        egg_x, egg_y = between((113, 229), held, progress)
        if right_hand[1] < left_hand[1] - 4 and t < CUES['catch']:
            egg_y -= 13 * math.sin(math.pi * progress)
        carton(draw, egg_x, egg_y)
        if t < CUES['key']:
            key(draw, key_x, key_y)
        bounce = ramp(t, CUES['tear'], 9.19)
        if t < 10.65:
            fall_age = max(0, t - CUES['tear'])
            oy = 252 - 32 * abs(math.cos(min(1.57, fall_age * 2.3)))
            oy -= 8 * abs(math.sin(fall_age * 7)) * max(0, 1 - fall_age / 2.1)
            orange(draw, 153 - 93 * bounce, oy)
        if t < 12.8:
            orange(draw, 141 + 27 * ramp(t, 7, 10), 258 - 34 * (1 - ramp(t, 7.01, 7.87)), False)
        if t < CUES['tear'] + .37:
            sparkle = ramp(t, CUES['tear'], CUES['tear'] + .37)
            for dx, dy in ((-8, -5), (8, -12), (12, 9)):
                rect(draw, 134 + dx * sparkle, 224 + dy * sparkle, 2, 2, CREAM)

    if 4.05 <= t < 6.85:
        crop = (53, 81, 179, 305)
    elif 8.27 <= t < 9.14:
        crop = (90, 139, 180, 299)
    elif t < 4.05:
        camera = round(38 * ramp(t, 1.28, 4.0))
        crop = (camera, 73, camera + 138, 318)
    elif 9.14 <= t < 12.77:
        crop = (8, 49, 160, 319)
    elif t >= 12.77:
        crop = (54, 96, 179, 318)
    else:
        crop = (35, 66, 177, 318)
    return image, sprite, crop


def frame_at(t):
    image, sprite, crop = scene_at(t)
    data = np.clip(np.asarray(image, dtype=np.int16) + paper_grain(), 0, 255)
    image = Image.fromarray(data.astype(np.uint8))
    # Crop the layers together. Nearest-neighbor keeps the pixel layer crisp.
    sprite = sprite.resize(SIZE, Image.Resampling.NEAREST)
    image.paste(sprite, (0, 0), sprite)
    image = image.crop(tuple(int(v * PAPER) for v in crop)).resize(SIZE, Image.Resampling.NEAREST)
    if t < 1.46:
        caption(image, 'ALL IN ONE TRIP.', 150)
    if t >= 14.25:
        caption(image, 'DID YOU SPOT THE THIEF?', 151)
    return image


def frames():
    for index in range(0, SECONDS * FPS, 2):
        image = frame_at(index / FPS)
        yield image
        yield image


def write_audio(path, *, retime=None, seconds=SECONDS):
    cues = dict(CUES)
    cues['walk'] = 1.66
    effects = [
        ('lift', 'foley-paper-touch', .67, -.28),
        ('unlock', 'click-tap-medium', .78, .40),
        ('snag', 'foley-fabric-slide', .85, .35),
        ('tear', 'props-page-turn', 1.19, .19),
        ('bounce', 'impact-light-firm', .7, -.20),
        ('bounce', 'impact-light-soft', .49, .38, .31),
        ('catch', 'foley-card-touch', .79, .03),
        ('key', 'click-tap-firm', .84, .36),
        ('close', 'props-book-close', 1.09, .38),
        ('rattle', 'click-tap-medium', .64, .40),
        ('rattle', 'click-tap-soft', .54, .40, .15),
    ]
    for delay in (0, .41, .69, .98, 1.24, 1.69):
        effects.append(('walk', 'impact-light-soft', .34, .03, delay))
    if retime is not None:
        effects.extend([
            ('snag', 'foley-paper-touch', .49, .27, .45),
            ('snag', 'foley-fabric-touch', .45, .26, .86),
            ('rattle', 'foley-fabric-touch', .48, .06, .94),
        ])
        timed_effects = []
        for index, (cue, name, gain, pan, *delay) in enumerate(effects):
            cue_id = str(index)
            timed_effects.append((cue_id, name, gain, pan))
            cues[cue_id] = retime(cues[cue] + sum(delay))
        effects = timed_effects
    mix_foley(path, cues, effects, seconds)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--stills', nargs='+', type=float)
    args = parser.parse_args()
    if args.stills:
        args.output.mkdir(parents=True, exist_ok=True)
        for time in args.stills:
            frame_at(time).save(args.output / f'frame-{time:05.2f}.png')
        return
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
        work = Path(work)
        audio = work / 'foley.wav'
        video = work / 'pilot.mp4'
        write_audio(audio)
        mix = master_audio.master(audio, None, work, SECONDS, control_foley=True)
        encode(video, mix, frames(), SIZE, EXPORT, FPS)
        verify(video, EXPORT, FPS, SECONDS * FPS)
        video.replace(args.output)


if __name__ == '__main__':
    main()
