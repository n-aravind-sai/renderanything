"""Native Pixel Cutaway plates with ordered dithering and material detail."""

from functools import lru_cache

import numpy as np
from PIL import Image, ImageColor, ImageDraw

from seat_belt_art import pixel_tree

BAYER = np.array(((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5)))


def lit_wall(size, shadow, light):
    width, height = size
    first, last = (np.array(ImageColor.getrgb(color), dtype=float) for color in (shadow, light))
    y, x = np.ogrid[:height, :width]
    # Grade the wall before drawing the silhouette and retain the hard native pixels.
    level = np.clip(.22 + .66 * x / width - .24 * y / height, 0, 1)
    steps = level * 10
    weight = (np.floor(steps) + (steps % 1 > BAYER[y % 4, x % 4] / 16)) / 10
    return Image.fromarray(np.rint(first + (last - first) * weight[..., None]).astype(np.uint8))


@lru_cache(maxsize=4)
def workshop(size, surface=None):
    width, height = size
    image = lit_wall(size, "#514535", "#AA8961")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 12, width - 1, 94), fill="#74674D", outline="#4C493A", width=2)
    for y in range(20, 91, 8):
        for x in range(5 + y % 3, width, 9):
            draw.point((x, y), fill="#555341")
    # Pegboard tools stay small behind the axle and the hand.
    for x, y in ((22, 46), (47, 37)):
        draw.line((x, y - 6, x, y + 25), fill="#2E3B39", width=5)
        draw.ellipse((x - 5, y - 11, x + 5, y - 1), fill="#A1A493", outline="#3C4B48")
        draw.line((x, y + 9, x, y + 25), fill="#485A54", width=3)
    draw.rectangle((width - 54, 34, width - 5, 63), fill="#5E7669", outline="#4C493A", width=2)
    draw.line((width - 48, 40, width - 11, 40), fill="#B7A874", width=2)
    if surface is None:
        surface = height - 114
    draw.polygon(((0, surface + 2), (width, surface - 12), (width, height), (0, height)),
                 fill="#936946")
    draw.line((0, surface + 2, width, surface - 12), fill="#C4915C", width=3)
    for y in range(surface + 16, height, 13):
        draw.line((0, y, width, y - 12), fill="#805F43")
        for x in range(14 + y % 17, width - 12, 39):
            draw.line((x, y + 2, x + 10, y + 1), fill="#A97B53")
    return image


@lru_cache(maxsize=4)
def road_verge(size):
    width, height = size
    image = lit_wall(size, "#284A37", "#689059")
    draw = ImageDraw.Draw(image)
    for y in range(4, height, 7):
        for x in range(y % 12, width, 11):
            if (x * 19 + y * 13) % 31 < 12:
                draw.line((x, y, x + 2, y - 1), fill="#789560")
    draw.line((0, height - 24, width, height - 24), fill="#416543", width=2)
    for x, y in ((23, 143), (25, 195), (44, height - 22), (width - 23, height - 34)):
        pixel_tree(draw, x, y, 1, ("#294D38", "#4B784D", "#77925B"))
    return image


@lru_cache(maxsize=4)
def lab_bench(size, bench=None):
    width, height = size
    image = lit_wall(size, "#294A48", "#638578")
    draw = ImageDraw.Draw(image)
    for y in range(10, height - 43, 29):
        draw.line((0, y, width, y), fill="#3B6058")
        for x in range(18 + (y % 2) * 22, width, 45):
            draw.line((x, y, x, min(y + 29, height - 41)), fill="#3B6058")
    draw.rectangle((width - 52, 52, width - 7, 90), fill="#84A99C", outline="#3B6058", width=2)
    draw.line((width - 46, 61, width - 14, 61), fill="#C7D2AA", width=3)
    draw.line((width - 30, 54, width - 30, 88), fill="#557D70", width=2)
    if bench is None:
        bench = height - 59
    draw.rectangle((0, bench, width, height), fill="#926B4B")
    draw.rectangle((0, bench - 3, width, bench + 4), fill="#BD9265")
    for y in range(bench + 9, height, 8):
        for x in range(y % 14, width, 22):
            draw.line((x, y, x + 9, y), fill="#A47C58")
    return image
