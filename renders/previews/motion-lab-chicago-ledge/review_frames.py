"""Create annotated contact sheets from the encoded Chicago previews or master."""

import argparse
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont


GROUPS = {
    'opening': [0, 9, 11, 13, 15, 17, 20, 28, 43, 59],
    'shoe': [183, 199, 200, 206, 223, 240, 264, 281, 322, 362],
    'rails': [400, 438, 452, 466, 477, 507, 508, 528, 560, 583, 609, 660],
    'loop': [661, 675, 701, 719, 740, 751, 754, 0, 10, 19],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    wanted = {index for group in GROUPS.values() for index in group}
    frames = {}
    with av.open(str(args.video)) as source:
        stream = source.streams.video[0]
        fps = float(stream.average_rate)
        for index, frame in enumerate(source.decode(stream)):
            if index in wanted:
                frames[index] = frame.to_image()
    assert index == 754 and len(frames) == len(wanted), (index, len(frames), len(wanted))
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 14)
    width, height, label_height = 180, 320, 28
    for name, group in GROUPS.items():
        columns = 6 if name == 'rails' else 5
        sheet = Image.new('RGB', (width * columns, (height + label_height) * 2), '#172538')
        draw = ImageDraw.Draw(sheet)
        for cell, frame_id in enumerate(group):
            x = (cell % columns) * width
            y = (cell // columns) * (height + label_height)
            draw.text((x + 5, y + 5), f'{frame_id / fps:.3f}s · f{frame_id}', font=font, fill='white')
            frame = frames[frame_id].resize((width, height), Image.Resampling.LANCZOS)
            sheet.paste(frame, (x, y + label_height))
        sheet.save(args.out / f'{name}.jpg', quality=92, subsampling=0)
    a = np.asarray(frames[0].resize((180, 320)), dtype=np.int16)
    b = np.asarray(frames[754].resize((180, 320)), dtype=np.int16)
    change = np.abs(a - b)
    print(f'755 frames at {fps:g} fps. First/last RGB mean delta {change.mean():.3f}/255.')


if __name__ == '__main__':
    main()
