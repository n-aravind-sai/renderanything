"""Draw the narrated Reverse Decision branding on a local pixel grid."""

import argparse
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFont


INK = "#101124"
GOLD = "#ffd779"
TEAL = "#79e6d1"
CREAM = "#f8ecd9"
TITLE = {
    "R": (30,17,17,30,20,18,17),
    "E": (31,16,16,30,16,16,31),
    "V": (17,17,17,17,17,10,4),
    "S": (15,16,16,14,1,1,30),
    "D": (30,17,17,17,17,17,30),
    "C": (15,16,16,16,16,16,15),
    "I": (31,4,4,4,4,4,31),
    "O": (14,17,17,17,17,17,14),
    "N": (17,25,21,21,19,17,17),
}


def word(draw, text, x, y, color, scale=4):
    for i, letter in enumerate(text):
        for row, code in enumerate(TITLE[letter]):
            for col in range(5):
                if code & (16 >> col):
                    left, top = x+(i*6+col)*scale, y+row*scale
                    draw.rectangle((left,top,left+scale-1,top+scale-1), fill=color)


def mascot():
    image = Image.new("RGB", (100, 100), INK)
    d = ImageDraw.Draw(image)
    ring = [(30,9),(70,9),(70,12),(80,12),(88,20),(92,30),(94,30),(94,70),
            (91,70),(91,80),(80,90),(70,90),(70,93),(30,93),(30,90),(20,90),
            (10,80),(10,71),(7,71),(7,31),(10,31),(10,20),(20,12),(30,12)]
    d.polygon(ring, fill="#2b4359")
    d.polygon([(30,11),(69,11),(82,16),(89,28),(91,60),(88,78),(76,88),
               (60,90),(31,89),(18,81),(11,69),(10,34),(16,21)], fill="#20304b")
    d.line((14,34,14,24,23,16,33,16), fill="#5d948e", width=2)
    d.line((66,86,77,86,86,77,86,66), fill="#4cbbae", width=2)
    d.line((67,13,76,13,84,21), fill="#ad8671", width=2)
    for x, y in ((17,37),(79,39),(74,63),(22,66),(19,72),(84,45),(21,27)):
        d.rectangle((x,y,x+2,y+1), fill="#65808a")
    shape = [(20,48),(25,42),(25,19),(31,19),(42,30),(57,30),(67,20),(74,20),
             (74,43),(79,48),(79,59),(74,63),(70,63),(66,68),(35,68),(31,64),(25,64),(20,59)]
    d.polygon(shape, fill="#0c0d19", outline="#9d8aa2")
    d.line((27,21,27,43,22,49), fill="#b5959f", width=2)
    d.line((71,21,73,24,73,42,77,48), fill="#776d93", width=2)
    d.polygon([(29,26),(36,33),(29,37)], fill="#7e466d")
    d.polygon([(69,26),(62,33),(69,37)], fill="#7e466d")
    d.polygon([(35,35),(64,34),(71,42),(66,45),(32,44)], fill="#242238")
    d.polygon([(26,54),(34,58),(42,58),(47,62),(61,60),(73,54),(71,63),
               (65,66),(36,66),(29,62)], fill="#19192e")
    for x in (32,55):
        d.rectangle((x,46,x+12,52), fill=GOLD)
        d.rectangle((x+6,46,x+8,52), fill="#69404f")
        d.point((x+2,47), fill=CREAM)
    d.rectangle((48,54,51,56), fill="#d67ea0")
    d.line((45,59,48,60,50,58,52,60,55,59), fill="#7b627c")
    d.line((23,55,29,56), fill="#757086")
    d.line((70,56,76,55), fill="#757086")
    for x in (33,51):
        d.polygon([(x,77),(x+13,70),(x+13,84)], fill="#122126")
        d.polygon([(x+1,77),(x+12,71),(x+12,82)], fill=TEAL)
        d.line((x+5,75,x+11,72),fill="#c1f5dc")
    return image


def background():
    image = Image.new("RGB", (640, 360), INK)
    d = ImageDraw.Draw(image)
    for y in range(360):
        for x in range(0, 640, 4):
            glow = max(0, 1 - ((x-357)/382)**2 - ((y-170)/241)**2)
            grain = 1 if y % 3 == 0 else 0
            d.line((x,y,x+3,y), fill=(15+int(glow*10),16+int(glow*14),33+int(glow*23)+grain))
    rng = random.Random(74)
    for _ in range(790):
        x, y = rng.randrange(1,638), rng.randrange(0,359)
        if 132 < x < 510 and 122 < y < 240:
            continue
        length = rng.choice((0,0,0,1,3,7))
        d.line((x,y,x+length,y), fill=rng.choice(("#282e47","#24354a","#33354c","#38334c")))
    # A clock track connects the wider TV composition with the rewind symbol.
    for offset, color in ((0,"#344255"),(7,"#293c50"),(21,"#292e47")):
        d.line([(0,299+offset),(106,299+offset),(209,254+offset),(506,254+offset),
                (586,219+offset),(640,219+offset)], fill=color, width=1)
        d.line([(0,82-offset),(116,82-offset),(194,106-offset),(385,106-offset),
                (520,58-offset),(640,58-offset)], fill=color, width=1)
    for x in range(35, 610, 19):
        d.line((x,302,x+2,305), fill="#40515d")
    for x, y, color in ((55,114,"#42746f"),(72,118,"#586775"),(553,103,"#9a6864"),
                         (539,108,"#655567"),(511,281,"#407068"),(88,260,"#5b576e")):
        d.rectangle((x,y,x+7,y+1), fill=color)
    return image


def banner():
    image = background()
    d = ImageDraw.Draw(image)
    # A camera and a terminal on the far edges echo the history subjects.
    d.polygon([(37,170),(49,170),(55,162),(73,162),(79,170),(93,170),(93,200),
               (37,200)], fill="#22263f", outline="#405167")
    d.ellipse((47,170,77,199), fill="#2a3e52", outline="#526475", width=2)
    d.ellipse((54,177,70,192), fill="#1d263e", outline="#3b6070")
    d.rectangle((547,157,608,195), fill="#27314b", outline="#495671", width=2)
    d.rectangle((553,162,602,189), fill="#1c263c")
    d.line((558,170,570,176,558,183), fill="#477a78", width=2)
    d.line((574,183,587,183), fill="#477a78", width=2)
    d.rectangle((568,196,588,201), fill="#374259")
    d.line((558,202,598,202), fill="#516075", width=2)
    d.line((148,132,211,132), fill="#64958c")
    d.line((148,203,377,203), fill="#3d5267")
    word(d, "REVERSE", 147, 141, CREAM)
    word(d, "DECISION", 147, 173, GOLD)
    d.text((147,211), "REAL DECISIONS. ALTERNATE TIMELINES.",
           font=ImageFont.truetype("consolab.ttf", 11), fill="#c2d2dc", anchor="lt")
    icon = mascot()
    mask = Image.new("L", (100,100))
    ImageDraw.Draw(mask).ellipse((4,4,96,96), fill=255)
    for i in range(13):
        y = 147+i*6
        x = 395 - (i*7)%19
        d.line((x,y,430,y), fill=("#2d4a5d","#396e74","#2e4b5a")[i%3])
    mask = mask.resize((94,94), Image.Resampling.NEAREST)
    image.paste(icon.resize((94,94), Image.Resampling.NEAREST), (409,132), mask)
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    avatar, header = mascot(), banner()
    resample = Image.Resampling.NEAREST
    profile_path = out / "reverse-decision-pixel-profile.png"
    banner_path = out / "reverse-decision-pixel-banner.png"
    avatar.resize((800,800), resample).save(profile_path, optimize=True)
    header.resize((2560,1440), resample).save(banner_path, optimize=True)
    for path, dimensions, cap in ((profile_path,(800,800),15_000_000),(banner_path,(2560,1440),6_000_000)):
        with Image.open(path) as png:
            assert png.size == dimensions and path.stat().st_size <= cap
            png.verify()
    proof = Image.new("RGB", (912,237), "#111420")
    with Image.open(banner_path) as png:
        mobile = png.crop((508,509,2052,931)).resize((772,211), Image.Resampling.LANCZOS)
    with Image.open(profile_path) as png:
        icon = png.resize((98,98), Image.Resampling.LANCZOS)
    mask = Image.new("L", icon.size)
    ImageDraw.Draw(mask).ellipse((0,0,97,97),fill=255)
    proof.paste(mobile,(14,13))
    proof.paste(icon,(800,69),mask)
    proof.save(out / "reverse-decision-branding-preview.png")


if __name__ == "__main__":
    main()

