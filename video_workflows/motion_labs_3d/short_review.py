"""Muted beat sheets, automated frame-health QA, and competitor look comparison for Motion LAB Shorts."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int = 17):
    for name in ("bahnschrift.ttf", "arial.ttf", "segoeuib.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _w_text(item: dict) -> str:
    return str(item.get("text", item.get("word", item.get("w", "")))).strip()


def _w_start(item: dict) -> float:
    return float(item["start"] if "start" in item else item["s"])


def _w_end(item: dict) -> float:
    return float(item["end"] if "end" in item else item["e"])


def cmd_beats(args: argparse.Namespace) -> int:
    args.out.mkdir(parents=True, exist_ok=True)
    words = json.loads(args.words.read_text(encoding="utf-8"))
    phrases: list[list[dict]] = []
    cur: list[dict] = []
    for w in words:
        cur.append(w)
        txt = _w_text(w)
        if txt and txt[-1] in ",.:?!":
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)

    rows = []
    for i, ph in enumerate(phrases):
        s, e = _w_start(ph[0]), _w_end(ph[-1])
        f = max(0, round((s + (e - s) * args.at) * args.fps))
        png = args.out / f"b_{i:03d}.png"
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-i", str(args.video), "-vf", f"select=eq(n\\,{f})", "-frames:v", "1", str(png)],
            check=True,
        )
        rows.append((i, f, s, " ".join(_w_text(x) for x in ph), png))

    w_px, h_px, txt_h = 300, 533, 64
    font = _load_font(17)
    per = args.cols * 4
    for k in range(0, len(rows), per):
        chunk = rows[k:k + per]
        n_rows = (len(chunk) + args.cols - 1) // args.cols
        sheet = Image.new("RGB", (w_px * args.cols, (h_px + txt_h) * n_rows), (16, 16, 18))
        d = ImageDraw.Draw(sheet)
        for j, (idx, frame, start_s, label, png) in enumerate(chunk):
            x, y = (j % args.cols) * w_px, (j // args.cols) * (h_px + txt_h)
            sheet.paste(Image.open(png).convert("RGB").resize((w_px, h_px)), (x, y + txt_h))
            d.text((x + 6, y + 4), f"{idx + 1}. f{frame} {start_s:.2f}s", fill=(255, 220, 80), font=font)
            for li, line in enumerate(textwrap.wrap(label, 30)[:2]):
                d.text((x + 6, y + 22 + li * 19), line, fill=(235, 235, 235), font=font)
        sheet.save(args.out / f"beats_{k // per + 1}.jpg", quality=88)

    lines = ["| # | frame | time | phrase |", "|---|---|---|---|"]
    lines.extend(f"| {i + 1} | {f} | {s:.2f} | {text} |" for i, f, s, text, _ in rows)
    (args.out / "beats.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"beats: {len(rows)} phrases -> {args.out}")
    return 0


def cmd_qa(args: argparse.Namespace) -> int:
    args.out.mkdir(parents=True, exist_ok=True)
    run = lambda *c: subprocess.run(c, capture_output=True, text=True, encoding="utf-8", errors="replace")
    rep: list[str] = []

    pr = json.loads(
        run("ffprobe", "-v", "error", "-show_entries",
            "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels:format=duration",
            "-of", "json", str(args.video)).stdout
    )
    v = next(s for s in pr["streams"] if s["codec_type"] == "video")
    au = [s for s in pr["streams"] if s["codec_type"] == "audio"]
    rep.append(
        f"SPECS {v['width']}x{v['height']} {v['r_frame_rate']} fps, {v.get('nb_frames')}f, "
        f"{float(pr['format']['duration']):.3f}s; audio: "
        + (", ".join(f"{s['codec_name']} {s['sample_rate']}Hz {s['channels']}ch" for s in au) if au else "NONE")
    )
    if au:
        eb = run("ffmpeg", "-i", str(args.video), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-").stderr
        tail = eb[eb.rfind("Summary:"):]
        rep.append("LOUDNESS " + " | ".join(l.strip() for l in tail.splitlines() if l.strip().startswith(("I:", "LRA:", "Peak:"))))
        sil = run("ffmpeg", "-i", str(args.video), "-map", "0:a:0", "-af", "silencedetect=n=-45dB:d=0.3", "-f", "null", "-").stderr
        rep.append("SILENCES " + ("; ".join(l.split("] ")[-1] for l in sil.splitlines() if "silence_" in l) or "none"))

    w_px, h_px = 180, 320
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(args.video), "-vf", f"scale={w_px}:{h_px}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
    ).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, h_px, w_px, 3)
    n = len(frames)
    f32 = frames.astype(np.float32) / 255.0
    luma = (f32 @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).reshape(n, -1)
    mx, mn = f32.max(-1), f32.min(-1)
    sat = np.where(mx > 0.06, (mx - mn) / np.maximum(mx, 1e-6), 0).reshape(n, -1)
    diff = np.abs(np.diff(frames.astype(np.int16), axis=0)).mean(axis=(1, 2, 3)) if n > 1 else np.zeros(0)
    med = np.array([np.median(diff[max(0, i - 8):i + 9]) for i in range(len(diff))]) if len(diff) else np.zeros(0)
    pops = [i + 1 for i in range(len(diff)) if diff[i] > 3 * med[i] + 1.0]
    blacks = [i for i in range(n) if luma[i].mean() < 0.04]
    whites = [i for i in range(n) if luma[i].mean() > 0.93]

    frozen, start_f = [], None
    for i, dv in enumerate(diff):
        if dv < 0.02:
            start_f = i if start_f is None else start_f
        elif start_f is not None:
            if i - start_f >= 12:
                frozen.append((start_f, i))
            start_f = None
    if start_f is not None and len(diff) - start_f >= 12:
        frozen.append((start_f, len(diff)))

    held_pct = float((diff < 0.3).mean() * 100) if len(diff) else 0.0
    mean_luma = float(luma.mean())
    mean_sat = float(sat.mean())
    rep.append(f"FRAMES {n}; black {blacks[:20]}; white {whites[:20]}; frozen>=12f {frozen[:20]}")
    rep.append(f"POPS (>3x local med): {pops[:30]}")
    if len(diff):
        rep.append(f"MOTION mean_diff={diff.mean():.2f}; held(<0.3)={int((diff < 0.3).sum())} ({held_pct:.0f}%)")
    rep.append(f"PICTURE_STATS luma={mean_luma:.3f} contrast={luma.std():.3f} sat={mean_sat:.3f}")

    gate_fails: list[str] = []
    long_frozen = [rng for rng in frozen if rng[1] - rng[0] >= 60]
    if blacks or whites or long_frozen:
        gate_fails.append(f"corrupt-frames(black={len(blacks)},white={len(whites)},frozen>=60f={len(long_frozen)})")
    if mean_luma < args.min_luma:
        gate_fails.append(f"low-luma({mean_luma:.3f}<{args.min_luma:.2f})")
    if mean_sat < args.min_sat:
        gate_fails.append(f"low-saturation({mean_sat:.3f}<{args.min_sat:.2f})")
    if held_pct > args.max_held_pct:
        gate_fails.append(f"excess-held-frames({held_pct:.1f}%>{args.max_held_pct:.1f}%)")
    rep.append("QA_GATE " + ("PASS" if not gate_fails else "FAIL: " + ", ".join(gate_fails)))

    cw, ch = 108, 192
    for k in range(0, n, 60):
        sheet = Image.new("RGB", (cw * 10, ch * 6), "black")
        d = ImageDraw.Draw(sheet)
        for j in range(min(60, n - k)):
            x, y = (j % 10) * cw, (j // 10) * ch
            sheet.paste(Image.fromarray(frames[k + j]).resize((cw, ch)), (x, y))
            d.rectangle([x, y, x + 34, y + 12], fill="black")
            d.text((x + 2, y + 1), str(k + j), fill="yellow")
        sheet.save(args.out / f"sheet_{k:04d}.jpg", quality=85)

    (args.out / "report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("\n".join(rep))
    return 1 if (args.strict and gate_fails) else 0


def _frame_metrics(im: Image.Image) -> dict[str, float]:
    arr = np.asarray(im.convert("RGB").resize((270, 480))).astype(np.float32) / 255.0
    luma = arr @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    mx, mn = arr.max(2), arr.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    gy, gx = np.gradient(luma)
    edges = float((np.hypot(gx, gy) > 0.08).mean())
    return {
        "luma": round(float(luma.mean()), 3),
        "sat": round(float(sat.mean()), 3),
        "contrast": round(float(luma.std()), 3),
        "edges": round(edges, 3),
    }


def _grab_sec_frame(video: Path, sec: float) -> Image.Image:
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{sec:.3f}", "-i", str(video), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
        check=True, capture_output=True,
    )
    from io import BytesIO
    return Image.open(BytesIO(proc.stdout)).convert("RGB")


def _probe_duration(video: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video)],
        text=True,
    ).strip()
    return max(0.2, float(out))


def cmd_compare(args: argparse.Namespace) -> int:
    max_sec = min(_probe_duration(args.ours), _probe_duration(args.ref)) - 0.15
    times = [min(float(x), max(0.05, max_sec)) for x in args.times.split(",")]
    w_px, h_px = 432, 768
    sheet = Image.new("RGB", (len(times) * (2 * w_px + 16), h_px + 34), "white")
    draw = ImageDraw.Draw(sheet)
    font = _load_font(16)
    results = []
    for i, sec in enumerate(times):
        ours = _grab_sec_frame(args.ours, sec)
        ref = _grab_sec_frame(args.ref, sec)
        mo, mr = _frame_metrics(ours), _frame_metrics(ref)
        results.append({"sec": sec, "ours": mo, "ref": mr})
        print(f"@{sec:.2f}s | OURS {mo} | REF {mr}")
        x = i * (2 * w_px + 16)
        sheet.paste(ours.resize((w_px, h_px)), (x, 34))
        sheet.paste(ref.resize((w_px, h_px)), (x + w_px + 4, 34))
        draw.text((x + 6, 8), f"OURS @{sec:.1f}s (c={mo['contrast']} e={mo['edges']})", fill="black", font=font)
        draw.text((x + w_px + 10, 8), f"REF @{sec:.1f}s (c={mr['contrast']} e={mr['edges']})", fill="black", font=font)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out, quality=90)
    print(f"Saved comparison strip: {args.out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_b = sub.add_parser("beats", help="Extract sound-off per-phrase beat sheet")
    p_b.add_argument("video", type=Path)
    p_b.add_argument("words", type=Path)
    p_b.add_argument("out", type=Path)
    p_b.add_argument("--at", type=float, default=0.6)
    p_b.add_argument("--cols", type=int, default=6)
    p_b.add_argument("--fps", type=int, default=30)

    p_q = sub.add_parser("qa", help="Run frame/audio telemetry & 2s contact sheets")
    p_q.add_argument("video", type=Path)
    p_q.add_argument("out", type=Path)
    p_q.add_argument("--min-luma", type=float, default=0.34)
    p_q.add_argument("--min-sat", type=float, default=0.30)
    p_q.add_argument("--max-held-pct", type=float, default=60.0)
    p_q.add_argument("--strict", action="store_true")

    p_c = sub.add_parser("compare", help="Compare our Short side-by-side against a reference Short")
    p_c.add_argument("ours", type=Path)
    p_c.add_argument("ref", type=Path)
    p_c.add_argument("out", type=Path)
    p_c.add_argument("--times", default="0.0,1.0,2.0,10.0,20.0")

    args = parser.parse_args(argv)
    if args.cmd == "beats":
        return cmd_beats(args)
    if args.cmd == "qa":
        return cmd_qa(args)
    return cmd_compare(args)


if __name__ == "__main__":
    from workstation import configure_environment
    configure_environment()
    raise SystemExit(main())
