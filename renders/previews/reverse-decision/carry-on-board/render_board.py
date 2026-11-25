"""Render the suitcase pilot's static review panels with the channel's comic renderer."""

from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

OUTPUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUTPUT.parents[3] / "video_workflows"))

from one_bad_decision_comic import CHROME, INK as PALETTE, draw_comic_cat, rasterize_atlas, composite
from one_bad_decision_hybrid import GRID, GROUND, PAPER
from reverse_decision_batch_scenes import INK, GOLD, TEAL, pose, room, shirt
from reverse_decision_rewind import mono


def terminal():
    image = Image.new("RGB", GRID, "#b6c4bb")
    draw = ImageDraw.Draw(image)
    for x in (6, 43, 80, 117, 154):
        draw.rectangle((x, 165, x + 33, 225), fill="#d8e1ce", outline="#819793")
        draw.polygon([(x + 1, 218), (x + 9, 202), (x + 17, 218)], fill="#c3cec3")
        draw.line((x + 1, 204, x + 32, 204), fill="#849c99")
    draw.rectangle((0, 225, 180, 320), fill="#91a29a")
    draw.rectangle((0, 225, 180, 227), fill="#e5d9b8")
    for x in range(-30, 240, 23):
        draw.line((x, 228, 90 + (x - 90) * 2, 320), fill="#84948a")
    for y in (246, 266, 291):
        draw.line((0, y, 180, y), fill="#788d87")
    return image


def suitcase(draw, x, y, *, wide=29, tag=False, open_lid=False, bulge=False):
    draw.rectangle((x + 10, y - 5, x + 19, y + 1), outline=INK, width=2)
    draw.rounded_rectangle((x, y, x + wide, y + 23), radius=3, fill=TEAL, outline=INK)
    draw.rectangle((x + 3, y + 5, x + 5, y + 17), fill="#83a699")
    draw.ellipse((x + 3, y + 21, x + 8, y + 26), fill=INK)
    draw.ellipse((x + wide - 8, y + 21, x + wide - 3, y + 26), fill=INK)
    zipper = [(x + wide - 6, y + 3), (x + wide - 4 + bulge * 2, y + 12), (x + wide - 6, y + 20)]
    draw.line(zipper, fill=INK)
    draw.rectangle((x + wide - 7, y + 9, x + wide - 4, y + 12), fill="#e98a51")
    if open_lid:
        draw.polygon([(x + 1, y + 1), (x - 1, y - 11), (x + wide - 3, y - 18), (x + wide, y + 1)],
                     fill="#466770", outline=INK)
        draw.line((x + 4, y - 3, x + wide - 5, y - 11), fill="#8bada5")
    if tag:
        tag_at(draw, x + 20, y + 1)


def tag_at(draw, x, y):
    draw.line((x - 3, y - 4, x, y + 2), fill=INK)
    draw.rectangle((x - 2, y + 1, x + 5, y + 9), fill=GOLD, outline=INK)
    for dx, dy in ((0, 4), (2, 3), (4, 4), (2, 6), (3, 6)):
        draw.point((x + dx, y + dy), fill=INK)


def frame(kind):
    home = kind in ("choice", "tag", "return", "cat")
    bg = room("chair").copy() if home else terminal()
    scene = ImageDraw.Draw(bg)
    front = Image.new("RGBA", GRID)
    props = ImageDraw.Draw(front)
    parts = []

    def traveler(x, y, left, right, feet, *, mood=0, down=.6):
        pose(parts, scene, x, y, left, right, feet, 0.7, mood=mood, down=down)

    if kind in ("choice", "return"):
        scene.rectangle((88, 233, 125, 249), fill="#806b71", outline=INK)
        scene.rectangle((86, 231, 127, 234), fill="#ba9179", outline=INK)
        suitcase(scene, 92, 207, wide=32, tag=True, bulge=True)
        scene.polygon([(112,207),(114,201),(119,201),(120,205),(117,209)],fill="#f6dfac",outline=INK)
        scene.line((94, 210, 110, 210, 119, 214), fill=INK, width=2)
        scene.rectangle((102, 209, 106, 211), fill="#e98a51")
        traveler(79, 208, (94, 209), (102, 210), ((74, GROUND), (98, 234)), mood=6.1)
        scene.rectangle((129, 239, 146, 246), fill="#9f786f")
        scene.rectangle((132, 235, 144, 239), fill="#e0ad8b")
    elif kind == "tag":
        suitcase(scene, 91, 227)
        draw_comic_cat(parts, scene, 76, 0.7)
        props.line((109, 224, 98, 242), fill=INK)
        tag_at(props, 97, 242)
        props.line((90, 246, 93, 247), fill=GOLD)
        props.line((91, 241, 94, 243), fill=GOLD)
    elif kind == "cat":
        scene.ellipse((63, 242, 115, 263), fill="#a67976", outline=INK)
        scene.arc((66, 246, 89, 262), 172, 349, fill="#d0a18b", width=2)
        scene.arc((96, 246, 112, 259), 5, 154, fill="#d0a18b", width=2)
        draw_comic_cat(parts, scene, 89, 0.7)
    elif kind in ("jam", "burst", "stop", "rewind", "pass"):
        jammed = kind != "pass"
        spill = kind in ("burst", "stop", "rewind")
        scene.line([(94,218),(106,211),(145,211),(134,218),(94,218)], fill=INK, width=2)
        scene.line((145, 211, 145, 243), fill="#627879", width=2)
        suitcase(scene, 98 if jammed else 103, 220 if not spill else 218,
                 wide=34 if jammed else 22, tag=True, bulge=jammed, open_lid=spill)
        props.line([(94,218),(94,251),(134,251),(145,243),(145,211)], fill=INK, width=2)
        props.line((134,218,134,251), fill=INK, width=2)
        props.line((92,252,101,252), fill=INK, width=2)
        if spill:
            shirt(props, 125, 191 if kind != "rewind" else 202, .8)
            shirt(props, 141, 203 if kind != "rewind" else 210, .1)
        traveler(87 if jammed else 90, 216, (109, 216), (113, 216),
                 ((76, GROUND), (91, GROUND)), mood=6.2 if jammed else 2., down=.35 if spill else .8)
    else:
        scene.rectangle((146, 201, 175, 209), fill="#3d585e")
        scene.text((149, 200), "›", fill="#f1dbab")
        if kind == "swap":
            suitcase(scene, 56, 228)
            suitcase(scene, 99, 228, tag=True)
            traveler(91, 216, (86, 226), (110, 223), ((86, GROUND), (92, GROUND)), mood=1.4)
        elif kind == "hidden":
            suitcase(scene, 56, 228)
            suitcase(scene, 111, 225)
            traveler(100, 215, (93, 224), (123, 221), ((93, GROUND), (108, GROUND)), mood=1.4)
        else:
            suitcase(scene, 92, 228)
            suitcase(scene, 62, 228, tag=True)
            traveler(57, 215, (51, 228), (76, 224), ((51, GROUND), (62, GROUND)), mood=1.8)
            other_parts = []
            pose(other_parts, scene, 50, 215, (45, 227), (63, 224),
                 ((46, GROUND), (58, GROUND)), 0.7, down=.75, glasses=True)
            other_art = ''.join(other_parts)
            for name, tint in (("shirt", "#78949a"), ("shirt_dark", "#4f707a"), ("shirt_light", "#a0b3a7")):
                other_art = other_art.replace(PALETTE[name], tint)
            parts.append('<g transform="translate(170 0) scale(-1 1)">' + other_art + '</g>')
    zoom = (40, 203, 152, 266) if kind in ("tag", "cat") else (2, 162, 178, 261)
    return bg, front, zoom, ''.join(parts)


PANELS = [
    ("01   OPENING A", "0:03 · Forces the zipper", "choice", "ONE WEEK. ONE CARRY-ON."),
    ("02   OPENING B", "0:00 · The bag is stuck", "jam", "ONE WEEK. ONE CARRY-ON."),
    ("03   PLANT", "0:12 · The cat bats the tag", "tag", ""),
    ("04   JAM", "1:09 · Hands and frame stay in view", "jam", ""),
    ("05   BURST", "1:15 · The seam gives before the case clears", "burst", ""),
    ("06   STOP", "1:22 · Hold the failed attempt", "stop", "TIME STOPPED"),
    ("07   REWIND", "1:28 · Clothes pull back toward the case", "rewind", "01:17"),
    ("08   RETURN", "1:45 · Match panel 01 exactly", "return", ""),
    ("09   PASS", "2:21 · Clearance in the same sizer", "pass", ""),
    ("10   SWAP", "2:48–2:53 · Tag goes out of sight", "hidden", ""),
    ("11   PAYOFF", "3:45 · Each takes their own handle", "payoff", ""),
    ("12   CAT", "4:17 · The pile becomes a bed", "cat", ""),
]


def font(size, bold=False):
    return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)


def main():
    entries = [frame(kind) for _, _, kind, _ in PANELS]
    with tempfile.TemporaryDirectory(dir=OUTPUT) as work:
        atlas = rasterize_atlas([entry[3] or '<circle cx="1" cy="165" r="1"/>' for entry in entries],
                                Path(work), CHROME, 0)
        board = Image.new("RGB", (1500, 1430), "#211e27")
        sheet = ImageDraw.Draw(board)
        sheet.text((31, 20), "HE TRIED TO MAKE IT FIT", font=font(40, True), fill="#fff0ca")
        sheet.text((34, 71), "REVERSE DECISION  /  PICTURE BOARD V2  /  4:30 · 16:9",
                   font=font(20, True), fill="#c8b397")
        for i, (heading, caption, kind, overlay) in enumerate(PANELS):
            x, y = 32 + i % 3 * 485, 123 + i // 3 * 324
            source = entries[i]
            uncropped = (source[0], source[1], (0, 0, 180, 320), source[3])
            picture = composite(uncropped, atlas, i, i, ())
            picture = picture.crop(tuple(value * PAPER for value in source[2]))
            picture = picture.resize((464, 261), Image.Resampling.LANCZOS)
            if kind in ("stop", "rewind"):
                picture = mono(picture)
            if overlay:
                text = ImageDraw.Draw(picture)
                face = font(17 if kind in ("stop", "rewind") else 14, True)
                dark = kind in ("stop", "rewind")
                width = text.textlength(overlay, font=face)
                inset = 28 if dark else 0
                text.rectangle((10, 10, 24 + width + inset, 37), fill="#19171b" if dark else "#fff0ca")
                if kind == "stop":
                    for offset in (0, 7):
                        text.rectangle((18 + offset, 17, 21 + offset, 30), fill="white")
                if kind == "rewind":
                    for offset in (0, 8):
                        text.polygon([(16 + offset, 24), (24 + offset, 17), (24 + offset, 31)], fill="white")
                text.text((17 + inset, 11), overlay, font=face, fill="white" if dark else INK)
            board.paste(picture, (x, y + 30))
            sheet.text((x, y), heading, font=font(20, True), fill="#eab565")
            sheet.text((x, y + 294), caption, font=font(17), fill="#fff0ca")
        board.save(OUTPUT / "he-tried-to-make-it-fit-board-v2.png")


if __name__ == "__main__":
    main()
