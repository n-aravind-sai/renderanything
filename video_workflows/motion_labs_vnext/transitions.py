"""Frame-based transitions on a native stage. The HUD stays locked to the screen."""

from PIL import Image, ImageDraw

from layout_constants import PALETTE

SHAKE = ((3, -2), (-3, 2), (2, 1), (-2, -1), (1, 0), (0, 0))
FRAMES = {"none": 0, "xray_scan_06s": 18, "split_wipe_5f": 5, "impact_shake_6f": len(SHAKE)}


def xray_scan(exterior, cutaway, index, *, scale=1):
    width, height = exterior.size
    edge = round((index + 1) * height / FRAMES["xray_scan_06s"])
    exterior.paste(cutaway.crop((0, 0, width, edge)), (0, 0))
    if edge < height:
        draw = ImageDraw.Draw(exterior)
        draw.line((0, edge + scale, width, edge + scale), fill="#205978", width=3 * scale)
        draw.line((0, edge, width, edge), fill=PALETTE["motion"], width=2 * scale)
    return exterior


def split_wipe(previous, current, index, *, scale=1):
    width, height = current.size
    edge = round((index + 1) * width / FRAMES["split_wipe_5f"])
    current.paste(previous.crop((edge, 0, width, height)), (edge, 0))
    if edge < width:
        ImageDraw.Draw(current).line((edge, 0, edge, height), fill=PALETTE["motion"], width=2 * scale)
    return current


def impact_shake(stage, index, *, scale=1):
    dx, dy = SHAKE[index]
    out = Image.new("RGB", stage.size, stage.getpixel((0, 0)))
    out.paste(stage, (dx * scale, dy * scale))
    ImageDraw.Draw(out).rectangle((0, 0, out.width - 1, out.height - 1),
                                 outline=PALETTE["danger"], width=max(0, 4 - index) * scale)
    return out
