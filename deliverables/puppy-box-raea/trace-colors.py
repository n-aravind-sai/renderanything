"""Trace solid cel-color areas and leave ink, captions and texture on the detail layer."""

import argparse
from pathlib import Path
import subprocess

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parent
SIZE = (360, 640)
BIN = 16
ERODE_KERNEL = np.ones((3, 3), np.uint8)
PROOF_RANGES = [(0, 72), (4470, 4554), (10030, 10088), (0, 36)]


def trace(frame):
    image = cv2.resize(frame, SIZE, interpolation=cv2.INTER_AREA)
    code = (cv2.medianBlur(image, 3) // BIN).astype(np.uint16)
    labels = (code[:, :, 0] | (code[:, :, 1] << 4) | (code[:, :, 2] << 8))
    counts = np.bincount(labels.ravel(), minlength=4096)

    fill = image.copy()
    coverage = np.zeros(labels.shape, np.uint8)
    for label in np.argsort(counts)[-22:][::-1]:
        if counts[label] < 470:
            break
        mask = ((labels == label).astype(np.uint8) * 255)
        mask = cv2.erode(mask, ERODE_KERNEL, borderType=cv2.BORDER_REPLICATE)
        contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            continue
        polygons = []
        for contour, (_, _, child, parent) in zip(contours, hierarchy[0]):
            if parent != -1 or cv2.contourArea(contour) < 120:
                continue
            polygons.append(cv2.approxPolyDP(contour, .68, True))
            while child != -1:
                hole = contours[child]
                if cv2.contourArea(hole) >= 5:
                    polygons.append(cv2.approxPolyDP(hole, .68, True))
                child = hierarchy[0][child][0]
        if polygons:
            traced = cv2.fillPoly(np.zeros(labels.shape, np.uint8), polygons, 255)
            traced = cv2.bitwise_and(traced, mask)
            color = tuple(round(value) for value in cv2.mean(image, mask=traced)[:3])
            cv2.copyTo(np.full_like(image, color), traced, fill)
            cv2.bitwise_or(coverage, traced, coverage)

    # Smooth coverage after drawing. Inks, subtitles and grain are supplied by the detail plate.
    alpha = cv2.resize(coverage, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_LINEAR)
    traced = cv2.resize(fill, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_LINEAR)
    repainted = cv2.addWeighted(traced, .76, frame, .24, 0)
    cv2.copyTo(repainted, cv2.inRange(alpha, 240, 255), frame)
    return frame, cv2.countNonZero(coverage) / (SIZE[0] * SIZE[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sample', help='Comma-separated frame indexes for a sparse test build')
    parser.add_argument('--proof', action='store_true', help='Render the opening, nursing shot, and loop join')
    parser.add_argument('--ffmpeg', help='Path to FFmpeg with the libx264 encoder')
    args = parser.parse_args()
    requested = [int(part) for part in args.sample.split(',')] if args.sample else None
    cv2.setNumThreads(3)
    cap = cv2.VideoCapture(str(ROOT / 'media' / 'reference.mp4'))
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    assert count == 10088
    frames = requested or ([i for start, stop in PROOF_RANGES for i in range(start, stop)]
                           if args.proof else range(count))
    total_paint = 0
    if not requested and not args.ffmpeg:
        parser.error('--ffmpeg is required for the full plate')

    name = 'reconstructed-proof' if args.proof else 'reconstructed'
    target = ROOT / 'media' / f'{name}-working.mp4'
    command = [args.ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo',
               '-pixel_format', 'bgr24', '-video_size', '1080x1920', '-framerate', '60',
               '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-crf', '10', '-preset', 'ultrafast',
               '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
               '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', str(target)]
    encoder = None if requested else subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        previous = -1
        for index in frames:
            if index != previous + 1:
                cap.set(cv2.CAP_PROP_POS_FRAMES, index)
            previous = index
            ok, frame = cap.read()
            if not ok:
                raise RuntimeError(f'Could not decode source frame {index}')
            rebuilt, paint = trace(frame)
            total_paint += paint
            if requested:
                if not cv2.imwrite(str(ROOT / 'checks' / f'trace-{index:05}.png'), rebuilt):
                    raise RuntimeError(f'Could not write sample frame {index}')
            else:
                encoder.stdin.write(rebuilt.tobytes())
            if requested or (not args.proof and (index + 1) % 600 == 0):
                print(f'Frame {index + 1}/{count} | {paint:.0%} fill coverage', flush=True)
    finally:
        cap.release()
        if encoder is not None:
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('The intermediate encoder failed')
    if not requested:
        target.replace(ROOT / 'media' / f'{name}.mp4')
    print(f'Wrote {len(frames)} frames with mean {total_paint / len(frames):.0%} traced coverage.')


if __name__ == '__main__':
    main()
