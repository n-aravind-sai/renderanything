"""Render alternative art treatments of the same One Bad Decision unlock pose."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from one_bad_decision_hybrid import CUES, EXPORT, PAPER, SIZE, frame_at, scene_at


PIXEL = Image.Resampling.NEAREST
SMOOTH = Image.Resampling.LANCZOS


def palette(image, swaps):
    samples = np.array(image)
    source = samples[..., :3].copy()
    for old, new in swaps.items():
        samples[np.all(source == tuple(bytes.fromhex(old)), axis=-1), :3] = tuple(bytes.fromhex(new))
    return Image.fromarray(samples)


def mask(image, colors):
    pixels = np.asarray(image)[..., :3]
    return np.logical_or.reduce([np.all(pixels == tuple(bytes.fromhex(color)), axis=-1) for color in colors])


def tone(image, light):
    samples = np.array(image)
    samples[..., :3] = np.clip(samples[..., :3].astype(np.float32) + light[..., None], 0, 255)
    return Image.fromarray(samples)


def stitch(draw, points, color):
    for (x, y), (end_x, end_y) in zip(points, points[1:]):
        length = max(abs(end_x - x), abs(end_y - y))
        for distance in range(2, length - 1, 4):
            a = distance / length
            b = min(1, (distance + 1.5) / length)
            draw.line((PAPER * (x + (end_x - x) * a), PAPER * (y + (end_y - y) * a),
                       PAPER * (x + (end_x - x) * b), PAPER * (y + (end_y - y) * b)), fill=color, width=2)


def scale2x(image):
    """Replace exposed right angles with diagonals without blurring interiors."""
    center = np.asarray(image)
    height, width = center.shape[:2]
    padded = np.pad(center, ((1, 1), (1, 1), (0, 0)), mode='edge')
    up, down = padded[:-2, 1:-1], padded[2:, 1:-1]
    left, right = padded[1:-1, :-2], padded[1:-1, 2:]
    crossing = np.any(up != down, axis=-1) & np.any(left != right, axis=-1)
    output = np.empty((height * 2, width * 2, 4), dtype=np.uint8)
    for row, col, a, b in ((0, 0, left, up), (0, 1, up, right), (1, 0, left, down), (1, 1, down, right)):
        use_neighbor = crossing & np.all(a == b, axis=-1)
        output[row::2, col::2] = np.where(use_neighbor[..., None], a, center)
    return Image.fromarray(output)


def risograph(stage, sprite, x, y, noise):
    board = palette(stage, {
        'edccac': 'eadcb2', 'd5ad9e': 'e5bc8f', 'f2d8b5': 'f0e3bb', 'c19588': 'd98d61',
        'af817d': 'c77b5f', 'bd877c': 'd49063', 'ac786c': 'b76b55', 'a9756a': 'b76b55',
        '3b7774': '465983', '346765': '35476f', '72938a': '979cb9', '244b50': '393353',
        '2c5759': '2c3253', 'a37769': 'c16848', 'f1d3a6': 'f7dda6', '68908b': '8b6377',
    })
    door = Image.fromarray((mask(stage, ('3b7774', '346765')) * 255).astype(np.uint8))
    misprint = ImageChops.subtract(ImageChops.offset(door, 4, 3), door)
    board.paste('#ca674f', (0, 0, *SIZE), misprint)
    dots = (np.cos(x * 1.16) + np.cos(y * 1.16)) > 1.17
    pigment = mask(stage, ('d5ad9e', 'af817d', 'bd877c', '346765', '3b7774'))
    board = tone(board, noise * 4 - dots * np.where(pigment, 31, 10))
    figure = palette(sprite, {
        'd66654': 'b5444e', 'e98464': 'd87960', 'aa5148': '9d434a', '414653': '4a4c73',
        '343745': '32354e', '262331': '28263f', '342b37': '37304c', 'c89966': 'deb16d',
        'a77757': 'b47b55', 'a7c394': '93b2a6', '64897c': '547c80',
    }).resize(SIZE, PIXEL)
    return board, figure


def felt(stage, sprite, x, y, noise):
    board = palette(stage, {
        'edccac': 'cec697', 'd5ad9e': 'adae83', 'f2d8b5': 'e2d3a1', 'c19588': '9ea27c',
        'af817d': '858c71', 'bd877c': 'b4a47d', 'ac786c': '998b6a', 'a9756a': 'a09271',
        '3b7774': 'a75e50', '346765': '995043', '72938a': 'd18f71', '244b50': '623c37',
        '2c5759': '753d37', '2d5557': '743d33', 'a37769': '786d53', '916a64': '726244',
        'f1d3a6': 'e0c48d', 'd7af7c': '79938b', 'c39769': '6b8782', '68908b': '799383',
    })
    weave = np.sin(x * 1.95) * np.sin(y * 1.65) * 5
    board = tone(board, noise * 5 + weave)
    draw = ImageDraw.Draw(board)
    for top, bottom in ((127, 164), (183, 224)):
        stitch(draw, [(125, top), (160, top), (160, bottom), (125, bottom), (125, top)], '#e1a087')
    stitch(draw, [(121, 250), (161, 249), (169, 256), (118, 258), (121, 250)], '#d3dcc2')
    stitch(draw, [(66, 117), (90, 116), (92, 139), (68, 142), (66, 117)], '#c29264')
    figure = palette(sprite, {
        'd66654': '4d7770', 'e98464': '6b988a', 'aa5148': '416663', 'ec8a68': '89aa96',
        '414653': '3a4550', '343745': '303744', 'a7c394': 'a8bd8f',
    }).resize(SIZE, PIXEL)
    shadow = ImageChops.offset(figure.getchannel('A'), 5, 7).filter(ImageFilter.GaussianBlur(4))
    board.paste('#786552', (0, 0, *SIZE), shadow.point(lambda value: value * .54))
    return board, figure


def cardboard(stage, sprite, x, y, noise):
    board = palette(stage, {
        'edccac': 'd4aa77', 'd5ad9e': 'ba9066', 'f2d8b5': 'e6bd85', 'c19588': 'bd9466',
        'af817d': 'ab7f55', 'bd877c': 'b99267', 'ac786c': '95724e', 'a9756a': 'a18157',
        '3b7774': '557a79', '346765': '466865', '72938a': '8fa18d', '244b50': '284343',
        '2c5759': '365555', 'a37769': '8d6848', 'f1d3a6': 'dbb27b', 'd7af7c': 'a98660',
        'f8e5bc': 'e2c697', '68908b': '6f8b84', 'aa776a': 'a37852',
    })
    edges = mask(stage, ('f1d3a6', 'a37769', '916a64', '926761', 'a87371'))
    flutes = np.sin(x * 1.4) * edges * 20
    striation = np.sin(y * .62 + x * .014) * 2.8
    board = tone(board, noise * 3 + flutes + striation)
    draw = ImageDraw.Draw(board, 'RGBA')
    for points in (((61, 115), (63, 108), (72, 109), (71, 117)), ((87, 143), (95, 139), (99, 145), (90, 150))):
        draw.polygon([(px * PAPER, py * PAPER) for px, py in points], fill=(245, 217, 162, 146))
    for px in (120, 170):
        draw.line((px * PAPER, 330, px * PAPER, 730), fill=(102, 76, 54, 147), width=2)
    figure = palette(sprite, {
        'd66654': 'ae4f3d', 'e98464': 'd77650', 'aa5148': '934137',
        'c89966': 'd6a466', 'a77757': 'a17048', '414653': '384e4e',
    }).resize(SIZE, PIXEL)
    shadow = ImageChops.offset(figure.getchannel('A'), 4, 5).filter(ImageFilter.GaussianBlur(1.3))
    board.paste('#594737', (0, 0, *SIZE), shadow.point(lambda value: value * .72))
    return board, figure


def painted_cel(stage, sprite, x, y, noise):
    board = palette(stage, {
        'edccac': 'dbd4dd', 'd5ad9e': 'beb1cc', 'f2d8b5': 'eee0e0', 'c19588': 'a698b5',
        'af817d': '9d8fa8', 'bd877c': 'ad8d9c', 'ac786c': '927989', 'a9756a': '977889',
        '3b7774': '517b9d', '346765': '446786', '72938a': '94b4cb', '244b50': '344b6b',
        '2c5759': '3b5373', 'a37769': '9a7b91', '916a64': '7d667d', 'f1d3a6': 'e8c8bc',
        'd7af7c': 'bd7890', 'c39769': 'a97586', 'aa776a': '96758f', '68908b': '6393a7',
        'f8e5bc': 'f5e3dc', 'db936b': 'efb161',
    })
    painted_light = 22 * np.exp(-((x - .65 * y + 100) / 150) ** 2) - 13 * x / SIZE[0]
    wash = np.sin(x * .035 + 3 * np.sin(y * .009)) * np.sin(y * .02) * 4
    board = tone(board.filter(ImageFilter.GaussianBlur(.6)), noise * 1.75 + painted_light + wash)
    figure = palette(sprite, {
        'd66654': 'bb4f63', 'e98464': 'df7480', 'aa5148': '974457', 'ec8a68': 'e29394',
        '414653': '414969', '343745': '373d59', 'c89966': 'd5a575', 'a77757': 'ab7453',
        '342b37': '393047', '262331': '312a40', 'a7c394': '9fbdad',
    })
    return board, scale2x(scale2x(figure)).resize(SIZE, SMOOTH)


LOOKS = (
    ('00-pixel-paper', 'Pixel + paper', None),
    ('01-pixel-risograph', 'Pixel + risograph', risograph),
    ('02-pixel-felt', 'Pixel + stitched felt', felt),
    ('03-pixel-cardboard', 'Pixel + corrugated card', cardboard),
    ('04-cel-painted-paper', 'Cel cutout + painted paper', painted_cel),
)


def contact_sheet(stills, destination):
    tile_width, tile_height = 238, 422
    gap = 16
    width = tile_width * len(stills) + gap * (len(stills) + 1)
    sheet = Image.new('RGB', (width, tile_height + 124), '#23222c')
    draw = ImageDraw.Draw(sheet)
    heading = ImageFont.truetype('arialbd.ttf', 31)
    label = ImageFont.truetype('arialbd.ttf', 17)
    draw.text((gap, 19), 'ONE BAD DECISION  /  THE UNLOCK', fill='#f5e7d4', font=heading)
    for i, (title, still) in enumerate(stills):
        x = gap + i * (tile_width + gap)
        sheet.paste(still.resize((tile_width, tile_height), SMOOTH), (x, 69))
        draw.text((x, 506), title, fill='#f5e7d4', font=label)
    sheet.save(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    time = CUES['unlock']
    stage, sprite, crop = scene_at(time)
    crop = tuple(point * PAPER for point in crop)
    y, x = np.ogrid[:SIZE[1], :SIZE[0]]
    noise = np.random.default_rng(413).normal(0, 1, (SIZE[1], SIZE[0]))
    stills = []
    for filename, label, treatment in LOOKS:
        if treatment:
            backdrop, figure = treatment(stage, sprite, x, y, noise)
            backdrop.paste(figure, (0, 0), figure)
            resample = SMOOTH if treatment is painted_cel else PIXEL
            still = backdrop.crop(crop).resize(EXPORT, resample)
        else:
            still = frame_at(time).resize(EXPORT, PIXEL)
        still.save(args.output / f'{filename}.png')
        stills.append((label, still))
    contact_sheet(stills, args.output / 'unlock-style-comparison.png')


if __name__ == '__main__':
    main()
