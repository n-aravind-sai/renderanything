"""Render the Blockbuster grip, rewind, and alternate choice as a six-second test."""

from pathlib import Path
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from reverse_decision_blockbuster_art import (
    GOLD, INK, MINT, SIZE, boardroom, cat, controls, envelope,
    executive, mix, ramp, sample_sheet, store_badge, tag, title,
)
from reverse_decision_blockbuster import FPS, ROOT
from reverse_decision_blockbuster_score import kit
from short_audio import write_wav
from sound import RATE, add
from render import encode, verify
import master_audio


FORK = 20
STOP = 54
RESET = STOP + 75
COUNT = 180
WIDTH = 114
SHOULDER = (262, 315)
UPPER, FOREARM = 28, 34
WORK = ROOT / "renders" / "previews" / "reverse-decision" / "blockbuster-contact-test"


def action(frame, alternate):
    if alternate:
        x = mix(114, 143, ramp(frame, FORK, 46))
    else:
        x = mix(114, 90, ramp(frame, FORK, 43))
    away = 1 - ramp(frame, 0, 13) + ramp(frame, 44 if not alternate else 47, 53 if not alternate else 55)
    # The fingertips sit on the sleeve's top-right corner until release.
    tip = (x + WIDTH - 3 + round(12 * away), 351 - round(16 * away))
    return x, tip, away


def arm(d, tip):
    """Bend two fixed-length segments to a wrist offset from the fingertips."""
    sx, sy = SHOULDER
    wx, wy = tip[0] + 10, tip[1] - 5
    dx, dy = wx - sx, wy - sy
    distance = math.hypot(dx, dy)
    along = (UPPER**2 - FOREARM**2 + distance**2) / (2 * distance)
    height = math.sqrt(UPPER**2 - along**2)
    ex = sx + (dx * along + dy * height) / distance
    ey = sy + (dy * along - dx * height) / distance
    assert math.isclose(math.hypot(ex - sx, ey - sy), UPPER)
    assert math.isclose(math.hypot(wx - ex, wy - ey), FOREARM)
    joint = (sx, sy, round(ex), round(ey), wx, wy)
    d.line(joint, fill=INK, width=15, joint="curve")
    d.line(joint, fill="#3a527d", width=10, joint="curve")
    d.line((round(ex), round(ey)-3, wx, wy-3), fill="#6682aa", width=2)
    d.rectangle((wx-3,wy-5,wx+2,wy+5), fill="#e9daca", outline=INK)
    x, y = tip
    d.polygon([(x,y),(x,y-5),(x+5,y-9),(x+10,y-9),(x+13,y-5),(x+10,y+1),(x+4,y+3)],
              fill="#ffbf98", outline=INK, width=2)
    d.line((x+3,y-5,x+8,y-7), fill="#ffe3bc", width=2)


def desk(frame, alternate=False, labels=True):
    t = frame / FPS
    x, tip, _ = action(frame, alternate)
    image = boardroom().copy()
    d = ImageDraw.Draw(image)
    executive(d, 67, 298, 1, t, netflix=True)
    executive(d, 262, 298, -1, t)
    d.polygon([(62,327),(284,327),(361,469),(0,469)],fill="#6f465b")
    d.polygon([(62,326),(284,326),(361,453),(0,453)],fill="#9b5961")
    d.line((62,326,284,326),fill="#e69a76",width=3)
    for y in range(386,450,11):
        d.line((4,y,357,y-3),fill="#a56468")
    cat(d, 298, 351, t, paw=.6*ramp(frame, 47, 55) if alternate else 0)
    envelope(d, x, 348, WIDTH, 58, "$50 MILLION")
    shadow_x = tip[0]+4
    d.ellipse((shadow_x-3,356,shadow_x+14,360),fill="#6d4754")
    arm(d, tip)
    if labels:
        tag(d, "WHAT IF?  /  2000" if alternate else "BLOCKBUSTER  /  2000", 108,
            MINT if alternate else GOLD)
        title(d, "TEST THREE STORES" if alternate else "NETFLIX'S $50M OFFER", 155, 32)
        if alternate:
            for i, sx in enumerate((106,165,224)):
                if frame >= 40 + i*5:
                    store_badge(d, sx, 209, True)
            if frame >= 46:
                title(d, "PILOT FIRST", 424, 18, MINT, mono=True)
        elif frame >= 45:
            title(d, "OFFER DECLINED", 424, 18, "#ffc0ac", mono=True)
    return image


def picture(frame, labels=True):
    if frame < STOP:
        return desk(frame, labels=labels)
    if frame >= RESET:
        elapsed = frame-RESET
        return desk(FORK+elapsed, alternate=True, labels=labels and elapsed>0)
    step = frame-STOP
    source = 53 if step < 24 else mix(53,FORK,min(1,(step-24)/48))
    current = desk(source, labels=labels and step<24)
    graded = controls(current, step, bar_y=218)
    return Image.blend(graded, current, ramp(step,66,74)) if step >= 66 else graded


def soundtrack():
    buffer = np.zeros((COUNT*RATE//FPS, 2), np.float32)
    for frame, sound, gain, pan in (
        (13,"foley/foley-card-touch.wav",.24,.20),
        (21,"foley/foley-card-slide.wav",.41,-.17),
        (45,"impacts/impact-light-firm.wav",.30,-.2),
        (54,"foley/foley-plastic-touch.wav",.45,0),
        (66,"interface/click-button-medium.wav",.28,0),
        (78,"reverse-whooshes/reverse-whoosh-long-strong.wav",.44,0),
        (132,"foley/foley-card-slide.wav",.37,.19),
        (149,"notifications/notification-success-soft.wav",.21,0),
    ):
        sample = kit(sound)
        if frame == 78:
            # Cap the rewind tail before the forward decision.
            sample = sample[:round(1.6 * RATE)].copy()
            fade = min(len(sample), RATE//20)
            sample[-fade:] *= np.linspace(1, 0, fade)
        add(buffer, frame/FPS, gain*sample, pan)
    path = WORK / "foley.wav"
    write_wav(path, buffer, RATE)
    return master_audio.master(path, None, WORK, COUNT/FPS, control_foley=True)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    for frame in range(FORK, 44):
        x, tip, away = action(frame, False)
        assert tip == (x+WIDTH-3, 351) and away == 0
    for frame in range(FORK, 47):
        x, tip, away = action(frame, True)
        assert tip == (x+WIDTH-3, 351) and away == 0
    assert ImageChops.difference(picture(FORK, labels=False), picture(RESET-1)).getbbox() is None
    assert ImageChops.difference(picture(RESET-1), picture(RESET)).getbbox() is None
    frames = [picture(i) for i in range(COUNT)]
    marks = (9, 19, 37, 53, 70, 103, 128, 170)
    pairs = [(f"{i/FPS:.2f}s", frames[i]) for i in marks]
    sample_sheet([pairs[:4], pairs[4:]], WORK / "contact-review.png")
    output = WORK / "reverse-decision-blockbuster-contact-test.mp4"
    audio = soundtrack()
    encode(output, audio, frames, SIZE, (1080,1920), FPS)
    verify(output, (1080,1920), FPS, COUNT)


if __name__ == "__main__":
    main()

