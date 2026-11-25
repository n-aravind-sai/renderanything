"""Native pixel-art plates for the forest dam, workbench, and service bays."""

from functools import lru_cache
from random import Random

from PIL import ImageDraw

from art import lit_wall


@lru_cache(maxsize=4)
def forest_plate(size, origin, building=False):
    width, height = size
    sky = ("#4b9acc", "#d3e4bb") if building else ("#284d73", "#9cc8c7")
    image = lit_wall(size, *sky)
    draw = ImageDraw.Draw(image)
    rng = Random(27)

    def area(points, color):
        draw.polygon([(x, y + origin) for x, y in points], fill=color)

    def stroke(points, color, weight=1):
        draw.line([(x, y + origin) for x, y in points], fill=color, width=weight)

    def fir(x, foot, tall, dark, light):
        top = foot - tall
        radius = max(3, tall // 5)
        points = [(x, top), (x + radius // 2, top + tall // 3), (x + radius // 4, top + tall // 3),
                  (x + radius * 3 // 4, top + tall * 3 // 5), (x + radius // 2, top + tall * 3 // 5),
                  (x + radius, foot - 4), (x - radius, foot - 4), (x - radius // 2, top + tall * 3 // 5),
                  (x - radius * 3 // 4, top + tall * 3 // 5), (x - radius // 4, top + tall // 3),
                  (x - radius // 2, top + tall // 3)]
        stroke(((x, foot - 12), (x, foot + 3)), "#60492e" if building else "#34463c", 3)
        area(points, dark)
        area(((x, top + 2), (x - radius // 5, top + tall // 3), (x + 1, top + tall // 3),
              (x - radius * 2 // 3, top + tall * 3 // 5), (x - 2, top + tall * 3 // 5),
              (x - radius + 3, foot - 6), (x + 2, foot - 8)), light)

    cloud = "#e2e8cb" if building else "#719aa9"
    area(((0, -35), (62, -46), (96, -39), (142, -43), (230, -34), (width, -42),
          (width, -24), (178, -30), (91, -24), (0, -29)), cloud)
    area(((0, 61), (66, 14), (97, 40), (151, -5), (199, 31), (238, 19), (width, 60),
          (width, 152), (0, 152)), "#5c8a61" if building else "#476e76")
    area(((0, 77), (44, 42), (89, 70), (144, 43), (186, 66), (235, 41), (width, 75),
          (width, 152), (0, 152)), "#437b56" if building else "#35655c")
    for row, colors in enumerate((("#377453", "#518963"), ("#22644c", "#3b8656"), ("#135545", "#377a43"))):
        for x in range(-12 + row * 4, width + 18, 11 + row * 4):
            fir(x + rng.randrange(-4, 5), 112 + row * 15 + rng.randrange(-4, 5),
                rng.randrange(24 + row * 16, 43 + row * 21), *colors)
    for x, foot, tall in ((-3, 170, 115), (21, 157, 91), (width - 16, 139, 124)):
        fir(x, foot, tall, "#164f3f", "#477f46" if building else "#357045")

    # The retaining wall and channel establish the dam in the same valley in both timelines.
    area(((23, 135), (72, 123), (125, 124), (158, 142), (160, 152), (26, 156)),
         "#a8a99a" if building else "#607882")
    stroke(((26, 135), (73, 124), (124, 125), (157, 142)), "#c1c8b6", 3)
    for x in range(34, 151, 17):
        stroke(((x, 138), (x, 153)), "#536b68", 2)
    area(((0, 152), (76, 150), (142, 152), (175, 165), (129, 174), (50, 170), (0, 169)),
         "#397f8d" if building else "#367888")
    for x, y in ((11, 158), (48, 155), (88, 161), (116, 159), (142, 165)):
        stroke(((x, y), (x + 17, y - 1)), "#8ec0bc")

    floor = height - origin
    area(((0, 184), (104, 181), (170, 165), (width, 158), (width, floor), (0, floor)),
         "#7d7155" if building else "#3e5966")
    area(((0, 194), (104, 191), (171, 174), (width, 173), (width, floor), (0, floor)),
         "#97866a" if building else "#506b76")
    stroke(((0, 194), (104, 191), (171, 174), (width, 173)), "#bcb093" if building else "#8fa3a3", 2)
    stroke(((0, 240), (103, 221), (191, 199), (width, 194)), "#aa9878" if building else "#5a7885", 2)
    for _ in range(190):
        x, y = rng.randrange(width), rng.randrange(202, max(203, floor))
        stroke(((x, y), (x + rng.randrange(2, 8), y - 1)),
               rng.choice(("#887759", "#a89672", "#72695a")) if building else rng.choice(("#465e6d", "#67848b", "#476673")))
    for x, y, w in ((0, 222, 30), (28, 210, 28), (4, 263, 44), (width - 40, 244, 40)):
        area(((x, y + 9), (x + w // 3, y), (x + w - 3, y + 2), (x + w, y + 9),
              (x + w - 10, y + 14), (x, y + 15)), "#43674a" if building else "#284d45")
        stroke(((x + 2, y + 9), (x + w // 3, y + 2), (x + w - 5, y + 4)), "#78a04e" if building else "#5d874d", 2)
    return image


def construction(draw, label):
    draw.polygon(((179, 97), (206, 82), (283, 77), (283, 174), (180, 176)),
                 fill="#a2a39a", outline="#596b6b", width=2)
    draw.rectangle((222, 98, 269, 173), fill="#2f5258", outline="#53635c", width=3)
    for x in (182, 202, 260, 281):
        draw.line(((x, 87), (x, 173)), fill="#987044", width=7)
        draw.line(((x - 1, 88), (x - 1, 171)), fill="#d3a45b", width=2)
    draw.line(((176, 95), (281, 78)), fill="#c9934e", width=7)
    draw.line(((193, 153), (218, 113)), fill="#a16d3f", width=5)
    label(207, 59, "DAM CONTROL ROOM", "#fbebbc", 8)
    draw.polygon(((84, 146), (154, 146), (166, 154), (94, 158)), fill="#c69b62", outline="#594332", width=2)
    for x in (96, 156):
        draw.line(((x, 155), (x, 180)), fill="#654a36", width=6)
    # Circuit and trench drawings use different ink so the disagreement reads at phone size.
    draw.polygon(((94, 143), (116, 143), (124, 152), (102, 153)), fill="#f5e4b0", outline="#a08359")
    draw.line(((101, 148), (106, 146), (114, 146), (118, 150), (111, 151)), fill="#b56840", width=1)
    draw.ellipse((107, 146, 111, 150), outline="#a85c36")
    draw.polygon(((127, 143), (151, 143), (159, 152), (135, 154)), fill="#d4e6da", outline="#789b8f")
    draw.line(((132, 147), (138, 147), (142, 151), (151, 150), (147, 146)), fill="#37889a", width=1)
    draw.line(((148, 144), (151, 149)), fill="#4f6570", width=2)


@lru_cache(maxsize=4)
def control_room_plate(size, origin, powered):
    width, height = size
    image = lit_wall(size, "#203846", "#628487" if powered else "#435f69")
    draw = ImageDraw.Draw(image)

    def rect(x0, y0, x1, y1, color):
        draw.rectangle((x0, y0 + origin, x1, y1 + origin), fill=color)

    def area(points, color):
        draw.polygon([(x, y + origin) for x, y in points], fill=color)

    rect(8, 62, 275, 158, "#172d37")
    rect(13, 68, 270, 151, "#647e81")
    view = forest_plate((284, 316), 0).crop((0, 50, 284, 207)).resize((247, 76))
    image.paste(view, (18, 72 + origin))
    rect(15, 149, 270, 153, "#829293")
    rect(0, 161, width, 166, "#425b64")
    rect(0, 198, width, 204, "#334d54")
    area(((0, 206), (width, 206), (width, height - origin), (0, height - origin)), "#637e84")
    for x in (-38, 22, 83, 149, 220, 289):
        draw.line((148 + (x - 148) / 4, 206 + origin, x, height), fill="#4d6c75", width=2)
    rect(0, 224, width, 225, "#739097")
    rect(39, 49, 124, 54, "#395361")
    rect(43, 50, 118, 52, "#f4d7a2" if powered else "#607781")
    area(((186, 172), (233, 158), (269, 167), (247, 188), (186, 188)), "#405d65")
    area(((186, 187), (247, 187), (247, 220), (186, 222)), "#344d58")
    area(((247, 187), (269, 167), (269, 209), (247, 220)), "#2b424c")
    rect(197, 186, 239, 191, "#7c979a")
    rect(193, 203, 236, 205, "#29434c")
    rect(200, 206, 232, 209, "#576f76")
    return image


@lru_cache(maxsize=8)
def bay_plate(size, origin, wet, gate_up):
    width, height = size
    image = lit_wall(size, "#263c4b", "#789a8d" if wet else "#edc47b")
    draw = ImageDraw.Draw(image)

    def area(points, color):
        draw.polygon([(x, y + origin) for x, y in points], fill=color)

    def rect(x0, y0, x1, y1, color):
        draw.rectangle((x0, y0 + origin, x1, y1 + origin), fill=color)

    rect(16, 54, 139, 209, "#243e46")
    rect(26, 67, 128, 200, "#538574")
    area(((26, 133), (53, 105), (89, 118), (128, 95), (128, 200), (26, 200)), "#346858")
    area(((26, 169), (65, 160), (128, 166), (128, 200), (26, 200)), "#3b8595")
    if gate_up:
        rect(26, 154, 128, 200, "#748c8c")
        rect(27, 154, 127, 158, "#c0d0be")
        for y in (165, 178, 191):
            rect(27, y, 127, y + 1, "#8ca39b")
    area(((0, 248), (43, 203), (142, 204), (width, 242), (width, height - origin), (0, height - origin)),
         "#5b7881" if wet else "#b49f77")
    rect(206, 97, 263, 223, "#445b5c")
    rect(212, 105, 257, 210, "#647a74")
    rect(217, 116, 251, 145, "#2a404d")
    for x in (220, 229, 238, 247):
        rect(x, 122, x + 5, 127, "#61717a" if wet else "#a7bc7c")
    for y in (153, 164, 179, 197):
        rect(217, y, 251, y + 2, "#9ba598")
    rect(201, 216, 269, 225, "#333d43")
    if not gate_up:
        rect(172, 151, 195, 185, "#667d75")
        rect(175, 153, 192, 182, "#546861")
        rect(182, 183, 184, 228, "#405459")
    rect(153, 51, 236, 56, "#647776")
    rect(159, 52, 227, 54, "#84938f" if wet else "#ffe0a0")
    for x in range(20, width, 18):
        area(((x, 253), (x + 7, 251), (x + 15, 252), (x + 8, 254)), "#68828a" if wet else "#c4af83")
    for x in (8, width - 19):
        rect(x, 0, x + 8, 251, "#41575b")
        rect(x + 8, 0, x + 10, 249, "#8d9e8e")
    return image


@lru_cache(maxsize=4)
def corridor_plate(size, origin):
    width, height = size
    image = lit_wall(size, "#2a4350", "#75958e")
    draw = ImageDraw.Draw(image)

    def area(points, color):
        draw.polygon([(x, y + origin) for x, y in points], fill=color)

    def rect(x0, y0, x1, y1, color):
        draw.rectangle((x0, y0 + origin, x1, y1 + origin), fill=color)

    for left in (17, 88, 159):
        rect(left, 82, left + 61, 194, "#253e45")
        rect(left + 5, 89, left + 55, 187, "#78a29e")
        area(((left + 5, 151), (left + 19, 120), (left + 36, 138), (left + 55, 111),
              (left + 55, 187), (left + 5, 187)), "#356558")
        rect(left + 5, 165, left + 55, 187, "#438ea0")
        rect(left, 185, left + 61, 192, "#8e9b8c")
    area(((0, 218), (width, 218), (width, height - origin), (0, height - origin)), "#8e9280")
    rect(0, 218, width, 224, "#c2b485")
    rect(0, 250, width, 252, "#5c6860")
    for x in range(8, width, 26):
        area(((x, 251), (x + 14, 251), (x + 28, 274), (x + 13, 274)), "#a3a48b")
    rect(222, 98, 276, 218, "#27434a")
    rect(228, 103, 269, 217, "#d5bd7e")
    rect(229, 103, 233, 217, "#b49764")
    rect(219, 90, 277, 103, "#527763")
    return image
