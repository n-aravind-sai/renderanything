"""Carry-on storyboard with continuous blocking for the gauge sequence."""

from dataclasses import dataclass
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

from render_board import (
    CHROME, GOLD, GRID, INK, PAPER, TEAL, composite, font, frame,
    mono, pose, rasterize_atlas, shirt, tag_at, terminal,
)

OUTPUT = Path(__file__).resolve().parent
FPS = 24
GAUGE_CROP = (20, 169, 180, 259)
FRAME_DARK = "#394f59"
FRAME_BLUE = "#567583"
FRAME_LIGHT = "#8dabb0"
HOME_TITLE = "ONE WEEK. ONE CARRY-ON."


@dataclass(frozen=True)
class Beat:
    time: float
    top: float
    squeeze: float
    lean: float
    foot: float
    opening: float = 0
    flight: float = 0


ACTION = (
    Beat(0.00, 183, 0, 0, 0),
    Beat(0.50, 195, 0, 1, 0),
    Beat(0.86, 203, .12, 2, 0),
    Beat(1.10, 203, .60, 3, 0),
    Beat(1.46, 208, 1, 4, 0),
    Beat(1.70, 208, .66, 2, 0),
    Beat(2.05, 205, .88, -2, .4),
    Beat(2.34, 205, .96, -4, 1),
    Beat(2.58, 204, 1, -5, 1),
    Beat(2.68, 204, 1, -4, 1, .12),
    Beat(2.83, 204, .83, -3, 1, .85, .18),
    Beat(3.20, 205, .48, 0, 1, 1, .65),
    Beat(3.52, 206, .34, 1, 1, 1, 1),
)


def sample(t):
    for left, right in zip(ACTION, ACTION[1:]):
        if t <= right.time:
            weight = max(0, (t - left.time) / (right.time - left.time))
            weight = weight * weight * (3 - 2 * weight)
            values = [getattr(left, name) + (getattr(right, name) - getattr(left, name)) * weight
                      for name in ("top", "squeeze", "lean", "foot", "opening", "flight")]
            return Beat(t, *values)
    return ACTION[-1]


def cradle_back(draw):
    # A molded spine and two rounded side rails. The foreground rim is drawn last.
    draw.polygon([(101,224),(107,216),(113,203),(124,202),(133,209),(137,225),
                  (130,232),(103,230)], fill=FRAME_BLUE, outline=FRAME_DARK)
    draw.line([(105,220),(112,206),(123,205),(133,212)], fill=FRAME_LIGHT, width=2)
    draw.polygon([(101,242),(132,242),(139,246),(131,250),(92,250),(89,247)],
                 fill=FRAME_DARK)
    draw.line((92, 247, 134, 247), fill=FRAME_LIGHT, width=2)
    draw.line([(139,244),(144,231),(146,218)], fill=FRAME_DARK, width=2)
    draw.rounded_rectangle((139,207,165,220), radius=4, fill=FRAME_BLUE, outline=FRAME_DARK)
    draw.rectangle((144,211,149,216), fill="#e9d4a6", outline=FRAME_DARK)
    draw.line((152,211,160,211), fill="#e9d4a6")
    draw.line((152,214,157,214), fill="#e9d4a6")


def cradle_front(draw):
    # Clear aperture is x=103..132. The shoes and torn fabric never cover both jaws.
    for route in ([(100,219),(99,231),(101,240),(107,244)],
                  [(135,219),(137,230),(135,240),(129,244)]):
        draw.line(route, fill=FRAME_DARK, width=6, joint="curve")
        draw.line(route, fill=FRAME_BLUE, width=3, joint="curve")
    draw.line([(101,239),(110,241),(126,241),(135,238)], fill=FRAME_DARK, width=4)
    draw.line([(103,238),(111,239),(126,239),(133,237)], fill=FRAME_LIGHT)
    draw.rounded_rectangle((96,217,103,223), radius=2, outline=FRAME_DARK, fill=GOLD)
    draw.rounded_rectangle((132,217,139,223), radius=2, outline=FRAME_DARK, fill=GOLD)


def carry_on(draw, top, squeeze, opening, *, slim=False, flare=True):
    y = round(top)
    if slim:
        left, right = 106, 129
    else:
        left, right = 104, 131
    bulge = 0 if slim or not flare else 5
    widest_left = left - round(bulge * (1 - .85 * squeeze))
    widest_right = right + round(bulge * (1 - .85 * squeeze))
    shoulder_left, shoulder_right = left - bulge, right + bulge
    draw.rounded_rectangle((107,y-6,124,y+1), radius=3, outline=INK, width=2)
    shell = [(left+2,y),(right-2,y),(shoulder_right,y+9),(widest_right,y+16),
             (right,y+21),(right-2,y+24),(left+2,y+24),(left,y+21),
             (widest_left,y+16),(shoulder_left,y+9)]
    draw.polygon(shell, fill=TEAL, outline=INK)
    draw.line([(left+4,y+4),(left+2,y+10),(left+3,y+18)], fill="#9ab8a7", width=2)
    draw.line([(right-1,y+6),(widest_right-2,y+15),(right-2,y+20)], fill="#284a53", width=2)
    draw.rectangle((right-4,y+12,right-1,y+15), fill="#f09255")
    if squeeze > .45 and not slim:
        # Wrinkles converge on the metal jaws so the deformation has a visible cause.
        draw.line([(left+2,y+11),(left+5,y+15),(left+2,y+19)], fill="#d9c194")
        draw.line([(right-2,y+11),(right-5,y+15),(right-2,y+19)], fill="#d9c194")
    for wheel in (left + 4, right - 6):
        draw.ellipse((wheel,y+22,wheel+4,y+27), fill=INK)
    if opening:
        lift = round(13 * opening)
        draw.polygon([(left,y+10),(left+2,y+4),(right+3,y+4-lift),
                      (right+3,y+12),(right-1,y+13)], fill="#233a43", outline=INK)
        draw.line([(left+2,y+5),(right+2,y+4-lift)], fill="#a8b9a3", width=2)
        draw.line([(left+2,y+10),(right+2,y+12)], fill="#eeac72")
    tag_at(draw, 113, y + 5)


def gauge(t, *, slim=False):
    beat = sample(t)
    if slim:
        descent = min(1, max(0, (t - 1.46) / .88))
        beat = Beat(t, 208 + 9*descent, 0, 1, 0)
    bg = terminal()
    ground = ImageDraw.Draw(bg)
    props = Image.new("RGBA", GRID)
    near = ImageDraw.Draw(props)
    comic = []
    cradle_back(ground)
    carry_on(ground, beat.top, beat.squeeze, beat.opening, slim=slim)
    actor_x = 89 + beat.lean * .70
    y = 201 + (beat.top - 183) * .60
    feet = ((actor_x - 8, 253),
            (actor_x + 5 + beat.foot * (93 - actor_x), 253 - beat.foot * 7))
    # The right wrist follows the handle even as the case recoils.
    grip_y = beat.top - 4
    pose(comic, ground, actor_x, y, (actor_x-10-beat.foot*2, y+10), (108, grip_y), feet,
         .71, mood=6.2 if not slim else 2, down=.70 - .90*beat.flight)
    cradle_front(near)
    if beat.flight > .08:
        flight = beat.flight
        shirt(near, 130 + 20*flight, 203 - 20*flight + 8*flight**2, .78)
        if flight > .14:
            s = (flight - .14) / .86
            shirt(near, 133 + 26*s, 205 - 37*s + 27*s**2, .1)
        if flight > .29:
            s = (flight - .29) / .71
            x, y = 130 + 24*s, 209 - 14*s + 21*s**2
            near.polygon([(x-3,y-2),(x+1,y-4),(x+3,y),(x+1,y+4),(x-4,y+3)],
                         fill="#d7b170", outline=INK)
    return bg, props, GAUGE_CROP, ''.join(comic)


def pack_board():
    # Boarded poses for the full episode. The gauge rows also sample one continuous action.
    return [
        ("01  CHOICE", "0:03 · Orange zipper, still under tension", frame("choice"), HOME_TITLE, ""),
        ("02  ALT OPEN", "0:00 · Open on the trapped seam", gauge(2.34), HOME_TITLE, ""),
        ("03  TAG", "0:12 · The cat bats the yellow tag", frame("tag"), "", ""),
        ("04  LOWER", "1:19.0 · Wheels enter first", gauge(.52), "", ""),
        ("05  CONTACT", "1:19.4 · Padded jaws meet the seam", gauge(.90), "", "KLANG"),
        ("06  PRESS", "1:20.0 · The fabric bunches", gauge(1.46), "", "SKRREE"),
        ("07  BRACE", "1:20.8 · Shoe pins the footplate", gauge(2.34), "", ""),
        ("08  TEAR", "1:21.2 · A split at the caught edge", gauge(2.72), "", "KRRIP"),
        ("09  RELEASE", "1:21.7 · Cloth follows the opening", gauge(3.20), "", "FWISH"),
        ("10  STOP", "1:22 · Identical pose held in mono", gauge(3.52), "TIME STOPPED", ""),
        ("11  REVERSE FLIGHT", "Source 1:21.7 · Cloth retracts", gauge(3.20), "<<  01:21", ""),
        ("12  REVERSE CONTACT", "Source 1:19.4 · Case rises off the jaws", gauge(.90), "<<  01:19", ""),
        ("13  RETURN", "1:45 · Exact match to the decision pose", frame("return"), "", ""),
        ("14  CLEARANCE", "2:21 · Same jaws, visible room both sides", gauge(1.46, slim=True), "", ""),
        ("15  SEAT", "2:22 · Slim case reaches the footplate", gauge(2.34, slim=True), "", "TUK"),
        ("16  WRONG HANDLE", "2:48 · Tagged bag at the start of the grab", frame("swap"), "", ""),
        ("17  TAG TURNS AWAY", "2:53 · Same case follows the grip", frame("hidden"), "", ""),
        ("18  HANDOFF", "3:45 · Each takes the correct handle", frame("payoff"), "", ""),
        ("19  CAT BUTTON", "4:17 · Discarded sweater becomes a bed", frame("cat"), "", ""),
    ]


def frames(entries, work, size):
    for start in range(0, len(entries), 36):
        group = entries[start:start+36]
        atlas = rasterize_atlas([row[3] for row in group], work, CHROME, start)
        for i, source in enumerate(group):
            uncropped = (source[0], source[1], (0, 0, *GRID), source[3])
            picture = composite(uncropped, atlas, i, start+i, ())
            picture = picture.crop(tuple(value * PAPER for value in source[2]))
            yield picture.resize(size, Image.Resampling.LANCZOS)


def decorate(picture, overlay="", effect=""):
    dark = bool(overlay and overlay != HOME_TITLE)
    if dark:
        picture = mono(picture)
    draw = ImageDraw.Draw(picture)
    if overlay:
        face = font(round(picture.width*.035), True)
        width = draw.textlength(overlay, font=face)
        draw.rectangle((9, 9, width+24, 33), fill=INK if dark else "#fff0ca")
        draw.text((16, 10), overlay, font=face, fill="white" if dark else INK)
    if effect:
        # Effects sit above/right of contact and travel with the eyeline, away from the seam.
        width, height = picture.size
        label = Image.new("RGBA", (round(width*.40), round(height*.23)))
        brush = ImageDraw.Draw(label)
        face = ImageFont.truetype("segoeuiz.ttf", round(width*.062))
        color = "#fff2be" if effect in ("KLANG", "TUK") else "#ffd677" if effect == "SKRREE" else "#fff0cd"
        brush.text((5, 2), effect, font=face, fill=color, stroke_width=2, stroke_fill=INK)
        rotated = label.rotate(10 if effect == "FWISH" else 6, expand=True, resample=Image.Resampling.BICUBIC)
        x = round(width*(.73 if effect in ("SKRREE", "KLANG", "TUK") else .61))
        y = round(height*(.20 if effect != "FWISH" else .04))
        picture.paste(rotated, (x,y), rotated)
    return picture


def storyboard(work):
    panels = pack_board()
    size = (464,261)
    board = Image.new("RGB", (1500, 115 + math.ceil(len(panels) / 3) * 327), "#211e27")
    sheet = ImageDraw.Draw(board)
    sheet.text((31,20), "HE TRIED TO MAKE IT FIT", font=font(40, True), fill="#fff0ca")
    sheet.text((34,71), "REVERSE DECISION  /  STORYBOARD V3  /  4:30 · 16:9",
               font=font(20, True), fill="#c8b397")
    shots = frames([row[2] for row in panels], work, size)
    for i, ((heading, caption, _, overlay, effect), picture) in enumerate(zip(panels,shots)):
        x, y = 32 + i%3*485, 115 + i//3*327
        board.paste(decorate(picture, overlay, effect), (x,y+30))
        sheet.text((x,y), heading, font=font(20, True), fill=GOLD)
        sheet.text((x,y+295), caption, font=font(17), fill="#fff0ca")
    board.save(OUTPUT / "he-tried-to-make-it-fit-board-v3.png")


def transition_proof(work):
    # Render each forward pose once. Hold the last raster, then seek backward through
    # those same artwork frames. This gives exact motion reversal, including hand contact.
    count = round(ACTION[-1].time * FPS) + 1
    forward = list(frames([gauge(i / FPS) for i in range(count)], work, (768,432)))
    cuts = [(0.84,1.12,"KLANG"),(1.32,1.61,"SKRREE"),(2.66,2.93,"KRRIP"),(3.04,3.42,"FWISH")]
    ordered = []
    for i, picture in enumerate(forward):
        cue = next((word for start, end, word in cuts if start <= i / FPS < end), "")
        ordered.append((picture, "", cue))
    ordered.extend((forward[-1], "TIME STOPPED", "") for _ in range(14))
    ordered.extend((forward[i], f"<<  01:{(188+i*10//FPS)//10:02d}", "") for i in range(count-1,-1,-1))
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is needed for the muted transition proof")
    command = [ffmpeg,"-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",
               "768x432","-r",str(FPS),"-i","-","-an","-c:v","libx264","-crf","18",
               "-pix_fmt","yuv420p","-movflags","+faststart",str(OUTPUT / "gauge-transition-proof.mp4")]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for picture, title, effect in ordered:
            encoder.stdin.write(decorate(picture.copy(), title, effect).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg could not encode the gauge proof")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=OUTPUT) as scratch:
        work = Path(scratch)
        storyboard(work)
        transition_proof(work)
