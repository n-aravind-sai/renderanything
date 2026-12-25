"""Composite Motion LAB captions, mechanical callouts, and mastered audio for Track C."""

import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = Path(__file__).resolve().parent
SIZE = (1080, 1920)
FPS = 30
COUNT = 600

INK = "#14272d"
CREAM = "#fff7e7"
GOLD = "#ffcd84"
MINT = "#b1efdc"
BLUE = "#b6e8e6"
FONT_DIR = Path("C:/Windows/Fonts")


def load_font(name, size):
    return ImageFont.truetype(str(FONT_DIR / f"{name}.ttf"), size)


CAPTION_FONT = load_font("segoeuib", 56)
TAG_FONT = load_font("segoeuib", 32)
MARK_FONT = load_font("segoeuib", 26)
PILL_FONT = load_font("segoeuib", 34)


def build_caption_pages(words):
    """Group Whisper word timestamps into crisp 3-5 word subtitle pages."""
    pages = []
    cur = []
    for w in words:
        cur.append(w)
        text = " ".join(x["word"].strip() for x in cur)
        ends_sentence = w["word"].strip()[-1:] in ".!?"
        if len(cur) >= 4 or len(text) >= 24 or ends_sentence:
            start_f = max(0, round(cur[0]["start"] * FPS))
            end_f = min(COUNT, round(cur[-1]["end"] * FPS) + 6)
            pages.append((start_f, end_f, text.upper()))
            cur = []
    if cur:
        start_f = max(0, round(cur[0]["start"] * FPS))
        end_f = min(COUNT, round(cur[-1]["end"] * FPS) + 6)
        pages.append((start_f, end_f, " ".join(x["word"].strip() for x in cur).upper()))
    return pages


class TrackCEditor:
    def __init__(self, frames_dir):
        self.frames_dir = Path(frames_dir)
        self.anchors = json.loads((self.frames_dir / "anchors.json").read_text(encoding="utf-8"))
        words_data = json.loads((ROOT / "taipei101_track_a/audio/words.json").read_text(encoding="utf-8"))
        self.pages = build_caption_pages(words_data["words"])
        self.starts = [p[0] for p in self.pages]

    @staticmethod
    def pill(d, text, x, y, fg=CREAM, font=PILL_FONT):
        a, b, c, n = d.textbbox((x, y), text, font=font, anchor="mm")
        d.rounded_rectangle((a - 18, b - 10, c + 18, n + 10), radius=10, fill="#162930", outline=fg, width=2)
        d.text((x, y), text, font=font, anchor="mm", fill=fg)

    @staticmethod
    def leader(d, text, label_xy, target_xy, color=GOLD):
        if not target_xy or target_xy[2] <= 0:
            return
        tx = min(980, max(100, target_xy[0]))
        ty = min(1450, max(180, target_xy[1]))
        lx, ly = label_xy
        d.line(((lx, ly), (tx, ty)), fill=color, width=4)
        d.ellipse((tx - 8, ty - 8, tx + 8, ty + 8), fill=color, outline=INK, width=2)
        a, b, c, n = d.textbbox((lx, ly), text, font=TAG_FONT, anchor="mm")
        d.rounded_rectangle((a - 14, b - 8, c + 14, n + 8), radius=8, fill=INK, outline=color, width=2)
        d.text((lx, ly), text, font=TAG_FONT, anchor="mm", fill=color)

    def render_frame(self, frame_idx, preview_scale=False):
        img = Image.open(self.frames_dir / f"{frame_idx:04d}.jpg").convert("RGB")
        if img.size != SIZE:
            img = img.resize(SIZE, Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(img)

        # Subtle top brand tag matching Motion LAB convention
        d.text((54, 62), "THE MOTION LAB", font=MARK_FONT, fill=CREAM, stroke_width=3, stroke_fill=INK)

        info = self.anchors.get(str(frame_idx), {})
        # Beat-specific clear mechanical indicators (no clutter!)
        if 8 <= frame_idx < 126:
            self.pill(d, "TAIPEI 101 · FLOOR 88", 540, 215, GOLD)
            self.leader(d, "728-TON GOLD SPHERE", (745, 430), info.get("sphere"), GOLD)
        elif 160 <= frame_idx < 305:
            self.pill(d, "2015 TYPHOON · 100+ MPH GUSTS", 540, 215, BLUE)
        elif 315 <= frame_idx < 438:
            self.pill(d, "ROOF SWAYS LEFT · BALL SWINGS RIGHT", 540, 215, MINT)
            self.leader(d, "SUSPENSION CABLES", (745, 445), info.get("cable"), BLUE)
            self.leader(d, "HYDRAULIC DAMPERS", (745, 1415), info.get("damper"), GOLD)
        elif 455 <= frame_idx < 588:
            self.pill(d, "3.3 FT SWING · 40% LESS SWAY", 540, 215, GOLD)

        # Synced phrase captions in clean bottom-center phone safe zone (clear of 88F deck)
        idx = bisect_right(self.starts, frame_idx) - 1
        if idx >= 0:
            a, b, text = self.pages[idx]
            nxt = self.starts[idx + 1] if idx + 1 < len(self.starts) else b + 2
            if a <= frame_idx < min(nxt, b):
                d.text((540, 1605), text, anchor="mm", font=CAPTION_FONT,
                       fill=CREAM, stroke_width=6, stroke_fill=INK)

        if preview_scale:
            img = img.resize((432, 768), Image.Resampling.LANCZOS)
        return img


def master_audio(out_m4a):
    """Master Track A stereo mix cleanly to -14 LUFS / <= -1.0 dBTP (48 kHz 2ch AAC)."""
    src_mix = ROOT / "taipei101_track_a/audio/mix.wav"
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-i", str(src_mix),
        "-af", "loudnorm=I=-14.0:TP=-1.0:LRA=7.0:print_format=json",
        "-t", "20.000",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
        str(out_m4a),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return out_m4a


def make_contact_sheet(editor, indices, out_jpg):
    w, h = 216, 384
    rows = math.ceil(len(indices) / 5)
    sheet = Image.new("RGB", (w * 5, (h + 26) * rows), INK)
    d = ImageDraw.Draw(sheet)
    for k, i in enumerate(indices):
        x = (k % 5) * w
        y = (k // 5) * (h + 26)
        d.text((x + 8, y + 4), f"{i / FPS:05.2f}s / {i:04d}", fill=CREAM)
        tile = editor.render_frame(i).resize((w, h), Image.Resampling.LANCZOS)
        sheet.paste(tile, (x, y + 24))
    sheet.save(out_jpg, quality=94)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames-dir", default="frames")
    parser.add_argument("--motion-proof-only", action="store_true")
    args = parser.parse_args()

    frames_dir = WORK_DIR / args.frames_dir
    out_dir = WORK_DIR / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    gpu_info = json.loads((frames_dir / "gpu.json").read_text(encoding="utf-8"))
    if gpu_info.get("backend") != "VULKAN" or "RTX 4050" not in gpu_info.get("renderer", ""):
        raise RuntimeError(f"Unverified GPU device: {gpu_info}")

    editor = TrackCEditor(frames_dir)

    if args.motion_proof_only:
        indices = sorted(int(k) for k in editor.anchors)
        mp4 = out_dir / "motion-proof.mp4"
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "432x768", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(mp4),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
            for f in indices:
                p.stdin.write(editor.render_frame(f, preview_scale=True).tobytes())
            p.stdin.close()
            if p.wait() != 0:
                raise RuntimeError("Failed encoding motion proof.")
        sheet_picks = indices[::max(1, len(indices) // 10)][:10]
        make_contact_sheet(editor, sheet_picks, out_dir / "motion-proof-sheet.jpg")
        print(f"Motion proof saved: {mp4}", flush=True)
        return

    audio_m4a = out_dir / "delivery-audio.m4a"
    master_audio(audio_m4a)

    pending = out_dir / "encoding.mp4"
    final_mp4 = out_dir / "taipei101_track_c_20s.mp4"
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
        "-i", str(audio_m4a),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "h264_nvenc", "-gpu", "0", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "17", "-b:v", "0",
        "-c:a", "copy", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart", str(pending),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for f in range(COUNT):
            p.stdin.write(editor.render_frame(f).tobytes())
            if f % 120 == 0:
                print(f"Composited frame {f}/{COUNT}", flush=True)
        p.stdin.close()
        if p.wait() != 0:
            raise RuntimeError("Failed encoding final Track C MP4.")

    pending.replace(final_mp4)
    editor.render_frame(20).save(out_dir / "cover.png")
    make_contact_sheet(editor, [0, 30, 80, 130, 175, 225, 280, 325, 365, 410, 460, 500, 540, 580, 599],
                       out_dir / "encoded-review.jpg")

    qa_info = {
        "video": str(final_mp4),
        "frames": COUNT,
        "fps": FPS,
        "resolution": list(SIZE),
        "duration_sec": COUNT / FPS,
        "blender_gpu": gpu_info,
    }
    (out_dir / "qa.json").write_text(json.dumps(qa_info, indent=2), encoding="utf-8")
    print(f"Done: {final_mp4}", flush=True)


if __name__ == "__main__":
    main()
