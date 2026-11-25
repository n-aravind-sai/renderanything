"""Render the vertical educational short 'How Neural Networks Learn' with human studio host and dynamic animation styles."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent

def load_words():
    words_path = ROOT / "words.json"
    if not words_path.exists():
        raise FileNotFoundError("words.json not found. Run generate_audio.py first.")
    with open(words_path, "r", encoding="utf-8") as f:
        return json.load(f)

# Colors
BG_DARK = (11, 14, 20)
BG_STAGE = (18, 24, 38)
CYAN_ACCENT = (56, 225, 255)
PURPLE_ACCENT = (168, 85, 247)
YELLOW_ACCENT = (250, 204, 21)
RED_MARKER = (212, 35, 27)
GREEN_MAT = (45, 104, 76)
WHITE_PAPER = (244, 242, 236)
SKIN_TONE = (235, 190, 165)
SKIN_SHADOW = (205, 155, 130)
SHIRT_COLOR = (28, 42, 65)
SHIRT_LIGHT = (40, 60, 92)
PANTS_COLOR = (20, 25, 35)
HAIR_COLOR = (42, 30, 24)

def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)

def get_active_caption(words_data, t):
    words = words_data["words"]
    active_idx = -1
    for i, w in enumerate(words):
        if w["start"] <= t <= w["end"] + 0.15:
            active_idx = i
            break
        elif t < w["start"]:
            active_idx = max(0, i - 1)
            break
    if active_idx == -1 and t >= words[-1]["end"]:
        active_idx = len(words) - 1

    # Chunk around active_idx: 4-5 words
    chunk_size = 5
    start_chunk = (active_idx // chunk_size) * chunk_size
    end_chunk = min(len(words), start_chunk + chunk_size)
    chunk = words[start_chunk:end_chunk]
    return chunk, active_idx

class ShortRenderer:
    def __init__(self, width=1080, height=1920, fps=30):
        self.width = width
        self.height = height
        self.fps = fps
        self.scale = width / 1080.0
        self.words_data = load_words()
        self.duration = self.words_data["duration"]
        self.total_frames = int(round(self.duration * fps))

        # Fonts
        font_dir = Path("C:/Windows/Fonts")
        try:
            self.font_caption = ImageFont.truetype(str(font_dir / "segoeui.ttf"), int(52 * self.scale))
            self.font_caption_bold = ImageFont.truetype(str(font_dir / "segoeuib.ttf"), int(56 * self.scale))
            self.font_title = ImageFont.truetype(str(font_dir / "segoeuib.ttf"), int(36 * self.scale))
            self.font_mono = ImageFont.truetype(str(font_dir / "consola.ttf"), int(28 * self.scale))
            self.font_tag = ImageFont.truetype(str(font_dir / "segoeuib.ttf"), int(24 * self.scale))
        except Exception:
            self.font_caption = ImageFont.load_default()
            self.font_caption_bold = ImageFont.load_default()
            self.font_title = ImageFont.load_default()
            self.font_mono = ImageFont.load_default()
            self.font_tag = ImageFont.load_default()

    def draw_studio_backdrop(self, draw, t):
        w, h = self.width, self.height
        s = self.scale

        # Base gradient
        for y in range(0, h, 8):
            ratio = y / h
            r = int(10 + ratio * 12)
            g = int(14 + ratio * 16)
            b = int(22 + ratio * 24)
            draw.rectangle([0, y, w, min(h, y + 8)], fill=(r, g, b))

        # Floor contact ellipse
        floor_y = int(1450 * s)
        draw.ellipse([int(60 * s), floor_y - int(120 * s), int(640 * s), floor_y + int(120 * s)], fill=(16, 22, 34))
        draw.ellipse([int(140 * s), floor_y - int(70 * s), int(560 * s), floor_y + int(70 * s)], fill=(22, 30, 48))

        # Studio light accents
        draw.line([0, int(350 * s), int(120 * s), int(350 * s)], fill=(40, 60, 90), width=int(2 * s))

    def draw_human_host(self, draw, t):
        s = self.scale
        # Character placement
        cx = int(320 * s)
        base_y = int(1420 * s)

        # Idle motion
        breath = math.sin(t * 2.8) * 6 * s
        sway = math.cos(t * 1.4) * 4 * s

        # Speaking jaw movement
        chunk, active_idx = get_active_caption(self.words_data, t)
        is_speaking = False
        if 0 <= active_idx < len(self.words_data["words"]):
            w = self.words_data["words"][active_idx]
            if w["start"] <= t <= w["end"] + 0.1:
                is_speaking = True

        jaw_open = (math.sin(t * 22) > 0.1 and is_speaking) * (7 * s)

        # Blinking
        blink_period = 3.6
        blink_phase = (t % blink_period)
        is_blinking = blink_phase < 0.14

        # Gesturing mode
        # 0 - 3.2s: natural intro hands
        # 3.2 - 34.0s: right arm raised pointing to floating stage
        # 34.0 - end: return to center
        gesture_weight = 0.0
        if 3.2 <= t < 34.0:
            gesture_weight = smoothstep(3.2, 4.2, t) if t < 10.0 else (1.0 - smoothstep(33.0, 34.0, t))

        # Head coordinates
        head_x = cx + sway
        head_y = base_y - int(480 * s) + breath

        # 1. Shoes
        draw.rounded_rectangle([cx - int(75 * s), base_y - int(30 * s), cx - int(20 * s), base_y], radius=int(10 * s), fill=(25, 25, 30))
        draw.rounded_rectangle([cx + int(20 * s), base_y - int(30 * s), cx + int(75 * s), base_y], radius=int(10 * s), fill=(25, 25, 30))

        # 2. Pants / Legs
        draw.polygon([
            (cx - int(65 * s), base_y - int(260 * s) + breath * 0.5),
            (cx - int(20 * s), base_y - int(260 * s) + breath * 0.5),
            (cx - int(25 * s), base_y - int(25 * s)),
            (cx - int(70 * s), base_y - int(25 * s))
        ], fill=PANTS_COLOR)
        draw.polygon([
            (cx + int(20 * s), base_y - int(260 * s) + breath * 0.5),
            (cx + int(65 * s), base_y - int(260 * s) + breath * 0.5),
            (cx + int(70 * s), base_y - int(25 * s)),
            (cx + int(25 * s), base_y - int(25 * s))
        ], fill=PANTS_COLOR)

        # 3. Torso / Shirt
        torso_top = head_y + int(75 * s)
        torso_bottom = base_y - int(250 * s) + breath * 0.5
        draw.polygon([
            (head_x - int(85 * s), torso_top),
            (head_x + int(85 * s), torso_top),
            (head_x + int(70 * s), torso_bottom),
            (head_x - int(70 * s), torso_bottom)
        ], fill=SHIRT_COLOR)

        # Shirt collar detail & depth
        draw.line([head_x - int(20 * s), torso_top, head_x, torso_top + int(40 * s)], fill=SHIRT_LIGHT, width=int(3 * s))
        draw.line([head_x + int(20 * s), torso_top, head_x, torso_top + int(40 * s)], fill=SHIRT_LIGHT, width=int(3 * s))

        # 4. Arms
        # Left arm (relaxed by side)
        l_shoulder = (head_x - int(80 * s), torso_top + int(10 * s))
        l_elbow = (head_x - int(105 * s) - sway * 0.5, torso_top + int(120 * s))
        l_hand = (head_x - int(95 * s), torso_top + int(220 * s))
        draw.line([l_shoulder, l_elbow], fill=SHIRT_COLOR, width=int(26 * s))
        draw.line([l_elbow, l_hand], fill=SHIRT_COLOR, width=int(22 * s))
        draw.ellipse([l_hand[0] - int(14 * s), l_hand[1] - int(14 * s), l_hand[0] + int(14 * s), l_hand[1] + int(14 * s)], fill=SKIN_TONE)

        # Right arm (interactive gesture!)
        r_shoulder = (head_x + int(80 * s), torso_top + int(10 * s))
        if gesture_weight > 0.05:
            # Raised pointing arm toward stage
            target_elbow = (head_x + int(140 * s), torso_top + int(50 * s))
            target_hand = (head_x + int(240 * s), torso_top - int(30 * s))
            r_elbow = (
                r_shoulder[0] + (target_elbow[0] - r_shoulder[0]) * gesture_weight,
                r_shoulder[1] + (target_elbow[1] - r_shoulder[1]) * gesture_weight
            )
            r_hand = (
                r_elbow[0] + (target_hand[0] - target_elbow[0]) * gesture_weight,
                r_elbow[1] + (target_hand[1] - target_elbow[1]) * gesture_weight
            )
        else:
            # Relaxed side pose
            r_elbow = (head_x + int(105 * s) + sway * 0.5, torso_top + int(120 * s))
            r_hand = (head_x + int(95 * s), torso_top + int(220 * s))

        draw.line([r_shoulder, r_elbow], fill=SHIRT_COLOR, width=int(26 * s))
        draw.line([r_elbow, r_hand], fill=SHIRT_COLOR, width=int(22 * s))
        draw.ellipse([r_hand[0] - int(14 * s), r_hand[1] - int(14 * s), r_hand[0] + int(14 * s), r_hand[1] + int(14 * s)], fill=SKIN_TONE)
        if gesture_weight > 0.3:
            # Pointing index finger accent
            draw.line([r_hand[0], r_hand[1], r_hand[0] + int(18 * s), r_hand[1] - int(10 * s)], fill=SKIN_TONE, width=int(6 * s))

        # 5. Neck
        draw.rectangle([head_x - int(16 * s), head_y + int(45 * s), head_x + int(16 * s), head_y + int(80 * s)], fill=SKIN_SHADOW)

        # 6. Head & Face
        head_radius = int(58 * s)
        draw.ellipse([head_x - head_radius, head_y - head_radius, head_x + head_radius, head_y + head_radius], fill=SKIN_TONE)

        # Hair
        draw.chord([head_x - head_radius - int(4 * s), head_y - head_radius - int(10 * s),
                    head_x + head_radius + int(4 * s), head_y + int(10 * s)],
                   start=170, end=370, fill=HAIR_COLOR)

        # Eyes & Eyebrows
        eye_y = head_y - int(6 * s)
        # Eyebrows
        draw.line([head_x - int(32 * s), eye_y - int(18 * s), head_x - int(12 * s), eye_y - int(15 * s)], fill=HAIR_COLOR, width=int(4 * s))
        draw.line([head_x + int(12 * s), eye_y - int(15 * s), head_x + int(32 * s), eye_y - int(18 * s)], fill=HAIR_COLOR, width=int(4 * s))

        if is_blinking:
            draw.line([head_x - int(28 * s), eye_y, head_x - int(14 * s), eye_y], fill=(70, 50, 40), width=int(3 * s))
            draw.line([head_x + int(14 * s), eye_y, head_x + int(28 * s), eye_y], fill=(70, 50, 40), width=int(3 * s))
        else:
            # Sclera
            draw.ellipse([head_x - int(30 * s), eye_y - int(7 * s), head_x - int(12 * s), eye_y + int(7 * s)], fill=(255, 255, 255))
            draw.ellipse([head_x + int(12 * s), eye_y - int(7 * s), head_x + int(30 * s), eye_y + int(7 * s)], fill=(255, 255, 255))
            # Iris & Pupil (tracking stage slightly)
            pupil_shift = int(3 * s) if gesture_weight > 0.3 else 0
            draw.ellipse([head_x - int(23 * s) + pupil_shift, eye_y - int(5 * s), head_x - int(17 * s) + pupil_shift, eye_y + int(5 * s)], fill=(40, 65, 95))
            draw.ellipse([head_x + int(19 * s) + pupil_shift, eye_y - int(5 * s), head_x + int(25 * s) + pupil_shift, eye_y + int(5 * s)], fill=(40, 65, 95))

        # Nose
        draw.line([head_x, eye_y, head_x - int(4 * s), eye_y + int(16 * s)], fill=SKIN_SHADOW, width=int(3 * s))
        draw.line([head_x - int(4 * s), eye_y + int(16 * s), head_x + int(4 * s), eye_y + int(16 * s)], fill=SKIN_SHADOW, width=int(3 * s))

        # Mouth (animated speaking)
        mouth_y = eye_y + int(30 * s)
        if jaw_open > 1:
            draw.ellipse([head_x - int(14 * s), mouth_y, head_x + int(14 * s), mouth_y + jaw_open], fill=(90, 30, 35))
        else:
            draw.arc([head_x - int(16 * s), mouth_y - int(6 * s), head_x + int(16 * s), mouth_y + int(8 * s)], start=10, end=170, fill=(120, 60, 50), width=int(3 * s))

    def draw_floating_display(self, draw, t):
        s = self.scale
        # Display Box: Upper Right quadrant
        box_x0 = int(480 * s)
        box_y0 = int(240 * s)
        box_x1 = int(1020 * s)
        box_y1 = int(980 * s)

        # Outer glow border & backdrop card
        draw.rounded_rectangle([box_x0 - int(4 * s), box_y0 - int(4 * s), box_x1 + int(4 * s), box_y1 + int(4 * s)],
                               radius=int(28 * s), fill=(24, 38, 58))
        draw.rounded_rectangle([box_x0, box_y0, box_x1, box_y1], radius=int(24 * s), fill=(10, 14, 22))

        # Subtle cyan header line
        draw.line([box_x0 + int(30 * s), box_y0 + int(70 * s), box_x1 - int(30 * s), box_y0 + int(70 * s)], fill=(28, 45, 70), width=int(2 * s))

        # Determine which Style from the Guide is active:
        # Beat 0: 0 - 3.2s -> Intro overview
        # Beat 1: 3.2 - 10.8s -> Kurzgesagt 'Glow World' (Part 5 #1)
        # Beat 2: 10.8 - 20.5s -> 3Blue1Brown 'Math Space' (Part 7 #3)
        # Beat 3: 20.5 - 28.5s -> Johnny Harris 'Paper Desk' (Part 2 #4)
        # Beat 4: 28.5 - 34.5s -> Apple 'One-Take' (Part 1 #3)
        # Beat 5: 34.5 - end -> Summary

        if t < 3.2:
            self._render_intro_display(draw, box_x0, box_y0, box_x1, box_y1, t)
        elif t < 10.8:
            self._render_kurzgesagt_glow_world(draw, box_x0, box_y0, box_x1, box_y1, t - 3.2)
        elif t < 20.5:
            self._render_3blue1brown_math_space(draw, box_x0, box_y0, box_x1, box_y1, t - 10.8)
        elif t < 28.5:
            self._render_johnny_harris_paper_desk(draw, box_x0, box_y0, box_x1, box_y1, t - 20.5)
        elif t < 34.5:
            self._render_apple_one_take(draw, box_x0, box_y0, box_x1, box_y1, t - 28.5)
        else:
            self._render_outro_display(draw, box_x0, box_y0, box_x1, box_y1, t - 34.5)

    def _render_intro_display(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        draw.text((x0 + int(35 * s), y0 + int(24 * s)), "OVERVIEW · ARCHITECTURE", fill=CYAN_ACCENT, font=self.font_tag)
        draw.text((x0 + int(35 * s), y0 + int(110 * s)), "HOW AI LEARNS", fill=(255, 255, 255), font=self.font_title)

        # Rotating neural brain ring
        center_x = (x0 + x1) // 2
        center_y = y0 + int(450 * s)
        radius = int(140 * s)

        num_points = 12
        for i in range(num_points):
            angle = (i / num_points) * 2 * math.pi + t * 0.8
            px = center_x + math.cos(angle) * radius
            py = center_y + math.sin(angle) * (radius * 0.6)
            draw.ellipse([px - 6*s, py - 6*s, px + 6*s, py + 6*s], fill=CYAN_ACCENT)
            # connect to opposite
            opp_angle = angle + math.pi * 0.5
            ox = center_x + math.cos(opp_angle) * radius
            oy = center_y + math.sin(opp_angle) * (radius * 0.6)
            draw.line([(px, py), (ox, oy)], fill=(30, 60, 90), width=int(1.5 * s))

    def _render_kurzgesagt_glow_world(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        # Header tag
        draw.text((x0 + int(35 * s), y0 + int(24 * s)), "STYLE: KURZGESAGT · GLOW WORLD", fill=CYAN_ACCENT, font=self.font_tag)
        draw.text((x0 + int(35 * s), y0 + int(100 * s)), "SYNAPTIC WEIGHTS", fill=(255, 255, 255), font=self.font_title)

        # 3 Layers of Neurons
        layers = [
            [(x0 + int(90 * s), y0 + int(230 * s + i * 110 * s)) for i in range(4)],
            [(x0 + int(270 * s), y0 + int(200 * s + i * 90 * s)) for i in range(5)],
            [(x0 + int(450 * s), y0 + int(260 * s + i * 120 * s)) for i in range(3)]
        ]

        # Draw synapses (connections)
        for i, l1 in enumerate(layers[:-1]):
            l2 = layers[i + 1]
            for n1 in l1:
                for n2 in l2:
                    draw.line([n1, n2], fill=(22, 38, 58), width=int(2 * s))
                    # Data packet pulse
                    pulse_t = (t * 2.2 + (n1[1] + n2[1]) * 0.005) % 1.0
                    px = n1[0] + (n2[0] - n1[0]) * pulse_t
                    py = n1[1] + (n2[1] - n1[1]) * pulse_t
                    draw.ellipse([px - 3*s, py - 3*s, px + 3*s, py + 3*s], fill=CYAN_ACCENT)

        # Draw glowing vector nodes
        for layer_idx, nodes in enumerate(layers):
            color = CYAN_ACCENT if layer_idx != 1 else PURPLE_ACCENT
            for nx, ny in nodes:
                # Atmosphere glow
                draw.ellipse([nx - 22*s, ny - 22*s, nx + 22*s, ny + 22*s], fill=(30, 45, 75))
                draw.ellipse([nx - 14*s, ny - 14*s, nx + 14*s, ny + 14*s], fill=color)
                draw.ellipse([nx - 6*s, ny - 6*s, nx + 6*s, ny + 6*s], fill=(255, 255, 255))

        # Bottom label
        draw.text((x0 + int(35 * s), y1 - int(60 * s)), "Signals propagate forward through layers", fill=(160, 180, 210), font=self.font_mono)

    def _render_3blue1brown_math_space(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        draw.text((x0 + int(35 * s), y0 + int(24 * s)), "STYLE: 3BLUE1BROWN · MATH SPACE", fill=YELLOW_ACCENT, font=self.font_tag)
        draw.text((x0 + int(35 * s), y0 + int(100 * s)), "LOSS LANDSCAPE  \u2207L(w)", fill=(255, 255, 255), font=self.font_title)

        # 3D Parametric Mesh projection
        # Parabolic bowl: z = (x^2 + y^2) * 0.003
        grid_w = 12
        grid_h = 10
        center_x = (x0 + x1) // 2
        center_y = y0 + int(430 * s)

        points = []
        for j in range(grid_h):
            row = []
            for i in range(grid_w):
                u = (i - grid_w / 2) * 28 * s
                v = (j - grid_h / 2) * 24 * s
                # Elevation: bowl with ripples
                r2 = (u**2 + v**2) / (180 * s)**2
                elev = math.sin(r2 * 2.5 - t * 0.8) * (20 * s) - (r2 * 60 * s)

                # Isometric projection
                px = center_x + (u - v) * 0.86
                py = center_y + (u + v) * 0.45 - elev
                row.append((px, py))
            points.append(row)

        # Draw mesh lines
        for j in range(grid_h):
            for i in range(grid_w):
                if i < grid_w - 1:
                    draw.line([points[j][i], points[j][i + 1]], fill=(35, 120, 150), width=int(1.5 * s))
                if j < grid_h - 1:
                    draw.line([points[j][i], points[j + 1][i]], fill=(25, 90, 120), width=int(1.5 * s))

        # Yellow gradient descent ball
        # Rolls from upper left toward center
        roll_prog = smoothstep(0.0, 5.0, min(5.0, t))
        ball_u = (-110 * s) * (1.0 - roll_prog)
        ball_v = (-90 * s) * (1.0 - roll_prog)
        ball_x = center_x + (ball_u - ball_v) * 0.86
        ball_y = center_y + (ball_u + ball_v) * 0.45 + int(10 * s)

        # Descent path trace
        draw.arc([center_x - int(80*s), center_y - int(40*s), center_x + int(80*s), center_y + int(40*s)],
                 start=180, end=350, fill=YELLOW_ACCENT, width=int(2 * s))

        # Ball with glow
        draw.ellipse([ball_x - 18*s, ball_y - 18*s, ball_x + 18*s, ball_y + 18*s], fill=(120, 100, 20))
        draw.ellipse([ball_x - 10*s, ball_y - 10*s, ball_x + 10*s, ball_y + 10*s], fill=YELLOW_ACCENT)
        draw.ellipse([ball_x - 4*s, ball_y - 4*s, ball_x + 4*s, ball_y + 4*s], fill=(255, 255, 255))

        # Formula callout
        draw.text((x0 + int(35 * s), y1 - int(60 * s)), "w_next = w - \u03b7 \u00b7 \u2207L(w)  [Steepest Descent]", fill=(180, 220, 240), font=self.font_mono)

    def _render_johnny_harris_paper_desk(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        draw.text((x0 + int(35 * s), y0 + int(24 * s)), "STYLE: JOHNNY HARRIS · PAPER DESK", fill=(250, 100, 80), font=self.font_tag)
        draw.text((x0 + int(35 * s), y0 + int(100 * s)), "EMPIRICAL CONVERGENCE", fill=(255, 255, 255), font=self.font_title)

        # Green cutting mat
        mat_x0 = x0 + int(30 * s)
        mat_y0 = y0 + int(160 * s)
        mat_x1 = x1 - int(30 * s)
        mat_y1 = y1 - int(80 * s)
        draw.rounded_rectangle([mat_x0, mat_y0, mat_x1, mat_y1], radius=int(14 * s), fill=GREEN_MAT)

        # Mat grid lines
        for gx in range(mat_x0, mat_x1, int(35 * s)):
            draw.line([gx, mat_y0, gx, mat_y1], fill=(55, 125, 95), width=int(1 * s))
        for gy in range(mat_y0, mat_y1, int(35 * s)):
            draw.line([mat_x0, gy, mat_x1, gy], fill=(55, 125, 95), width=int(1 * s))

        # Paper sheet landing with drop shadow
        drop_t = smoothstep(0.0, 0.8, t)
        paper_x0 = mat_x0 + int(35 * s)
        paper_y0 = mat_y0 + int(30 * s) + int((1.0 - drop_t) * (-150 * s))
        paper_x1 = mat_x1 - int(35 * s)
        paper_y1 = mat_y1 - int(30 * s)

        # Shadow
        draw.rounded_rectangle([paper_x0 + int(8*s), paper_y0 + int(8*s), paper_x1 + int(8*s), paper_y1 + int(8*s)],
                               radius=int(6 * s), fill=(18, 48, 32))
        # Paper
        draw.rounded_rectangle([paper_x0, paper_y0, paper_x1, paper_y1], radius=int(6 * s), fill=WHITE_PAPER)

        # Masking tape corners
        draw.polygon([(paper_x0 - int(10*s), paper_y0 + int(15*s)), (paper_x0 + int(30*s), paper_y0 - int(8*s)),
                      (paper_x0 + int(45*s), paper_y0 + int(5*s)), (paper_x0 + int(5*s), paper_y0 + int(28*s))], fill=(235, 220, 160))
        draw.polygon([(paper_x1 - int(35*s), paper_y1 - int(8*s)), (paper_x1 + int(10*s), paper_y1 + int(15*s)),
                      (paper_x1 - int(5*s), paper_y1 + int(28*s)), (paper_x1 - int(50*s), paper_y1 + int(5*s))], fill=(235, 220, 160))

        # Chart on paper
        draw.text((paper_x0 + int(20 * s), paper_y0 + int(20 * s)), "TRAINING LOSS CURVE (100 EPOCHS)", fill=(40, 40, 40), font=self.font_tag)
        draw.line([paper_x0 + int(30*s), paper_y1 - int(40*s), paper_x1 - int(30*s), paper_y1 - int(40*s)], fill=(120, 120, 120), width=int(2*s))
        draw.line([paper_x0 + int(30*s), paper_y0 + int(60*s), paper_x0 + int(30*s), paper_y1 - int(40*s)], fill=(120, 120, 120), width=int(2*s))

        # Curve: exponential drop
        curve_pts = []
        curve_len = int(paper_x1 - paper_x0 - int(70 * s))
        plot_prog = smoothstep(0.5, 3.5, t)
        max_i = int(curve_len * plot_prog)
        for i in range(max_i):
            px = paper_x0 + int(30 * s) + i
            norm_x = i / curve_len
            loss_val = math.exp(-norm_x * 4.2)
            py = (paper_y1 - int(40 * s)) - int(loss_val * (paper_y1 - paper_y0 - int(120 * s)))
            curve_pts.append((px, py))

        if len(curve_pts) > 1:
            draw.line(curve_pts, fill=(30, 80, 180), width=int(3 * s))

        # Red marker circle around convergence point (lands after 2.8s)
        if t > 2.8:
            marker_prog = smoothstep(2.8, 4.2, t)
            cx_target = paper_x1 - int(50 * s)
            cy_target = paper_y1 - int(55 * s)
            draw.arc([cx_target - int(25*s), cy_target - int(20*s), cx_target + int(25*s), cy_target + int(20*s)],
                     start=0, end=int(360 * marker_prog), fill=RED_MARKER, width=int(4 * s))
            if t > 3.6:
                draw.text((cx_target - int(120 * s), cy_target - int(45 * s)), "LOSS < 0.01", fill=RED_MARKER, font=self.font_tag)

    def _render_apple_one_take(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        draw.text((x0 + int(35 * s), y0 + int(24 * s)), "STYLE: APPLE · ONE-TAKE", fill=(255, 59, 48), font=self.font_tag)
        draw.text((x0 + int(35 * s), y0 + int(100 * s)), "DECISION BOUNDARY", fill=(255, 255, 255), font=self.font_title)

        # Apple minimal ground card
        card_x0 = x0 + int(30 * s)
        card_y0 = y0 + int(170 * s)
        card_x1 = x1 - int(30 * s)
        card_y1 = y1 - int(80 * s)
        draw.rounded_rectangle([card_x0, card_y0, card_x1, card_y1], radius=int(18 * s), fill=(238, 238, 236))

        # Data points scatter
        np.random.seed(42)
        center_x = (card_x0 + card_x1) // 2
        center_y = (card_y0 + card_y1) // 2

        morph_prog = smoothstep(0.5, 2.5, t)

        # Red class (upper right) and Blue class (lower left)
        for i in range(25):
            # start scattered, then separate cleanly
            target_rx = center_x + int(np.random.uniform(20, 160) * s)
            target_ry = center_y - int(np.random.uniform(20, 160) * s)
            cur_rx = center_x + int(np.random.uniform(-140, 140) * s * (1 - morph_prog)) + (target_rx - center_x) * morph_prog
            cur_ry = center_y + int(np.random.uniform(-140, 140) * s * (1 - morph_prog)) + (target_ry - center_y) * morph_prog
            draw.ellipse([cur_rx - 5*s, cur_ry - 5*s, cur_rx + 5*s, cur_ry + 5*s], fill=(255, 59, 48))

            target_bx = center_x - int(np.random.uniform(20, 160) * s)
            target_by = center_y + int(np.random.uniform(20, 160) * s)
            cur_bx = center_x + int(np.random.uniform(-140, 140) * s * (1 - morph_prog)) + (target_bx - center_x) * morph_prog
            cur_by = center_y + int(np.random.uniform(-140, 140) * s * (1 - morph_prog)) + (target_by - center_y) * morph_prog
            draw.ellipse([cur_bx - 5*s, cur_by - 5*s, cur_bx + 5*s, cur_by + 5*s], fill=(30, 120, 255))

        # Decision boundary line forms
        if t > 1.2:
            line_prog = smoothstep(1.2, 2.8, t)
            lx0 = center_x - int(160 * s)
            ly0 = center_y - int(140 * s)
            lx1 = center_x + int(160 * s)
            ly1 = center_y + int(140 * s)
            cur_lx1 = lx0 + (lx1 - lx0) * line_prog
            cur_ly1 = ly0 + (ly1 - ly0) * line_prog
            draw.line([(lx0, ly0), (cur_lx1, cur_ly1)], fill=(17, 17, 19), width=int(4 * s))

        # Result badge morphs in
        if t > 3.0:
            badge_w = int(240 * s)
            badge_h = int(50 * s)
            bx0 = center_x - badge_w // 2
            by0 = card_y1 - int(70 * s)
            draw.rounded_rectangle([bx0, by0, bx0 + badge_w, by0 + badge_h], radius=int(25 * s), fill=(20, 160, 80))
            draw.text((bx0 + int(25 * s), by0 + int(12 * s)), "\u2713  ACCURACY: 99.8%", fill=(255, 255, 255), font=self.font_tag)

    def _render_outro_display(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        draw.text((x0 + int(35 * s), y0 + int(24 * s)), "CORE TAKEAWAY", fill=YELLOW_ACCENT, font=self.font_tag)
        draw.text((x0 + int(35 * s), y0 + int(100 * s)), "BACKPROPAGATION", fill=(255, 255, 255), font=self.font_title)

        draw.rounded_rectangle([x0 + int(35 * s), y0 + int(180 * s), x1 - int(35 * s), y0 + int(260 * s)],
                               radius=int(14 * s), fill=(20, 32, 50))
        draw.text((x0 + int(55 * s), y0 + int(205 * s)), "1. Forward Pass: Predictions", fill=CYAN_ACCENT, font=self.font_mono)

        draw.rounded_rectangle([x0 + int(35 * s), y0 + int(280 * s), x1 - int(35 * s), y0 + int(360 * s)],
                               radius=int(14 * s), fill=(20, 32, 50))
        draw.text((x0 + int(55 * s), y0 + int(305 * s)), "2. Loss Calculation: Error", fill=YELLOW_ACCENT, font=self.font_mono)

        draw.rounded_rectangle([x0 + int(35 * s), y0 + int(380 * s), x1 - int(35 * s), y0 + int(460 * s)],
                               radius=int(14 * s), fill=(20, 32, 50))
        draw.text((x0 + int(55 * s), y0 + int(405 * s)), "3. Gradient Descent: Update", fill=(255, 100, 80), font=self.font_mono)

    def draw_captions(self, draw, t):
        s = self.scale
        chunk, active_idx = get_active_caption(self.words_data, t)
        if not chunk:
            return

        box_y = int(1520 * s)
        center_x = self.width // 2

        # Measure text pieces
        rendered_words = []
        total_width = 0
        spacing = int(14 * s)

        for w in chunk:
            is_active = (w == self.words_data["words"][active_idx]) if (0 <= active_idx < len(self.words_data["words"])) else False
            font = self.font_caption_bold if is_active else self.font_caption
            text = w["word"]
            bbox = font.getbbox(text)
            w_width = bbox[2] - bbox[0]
            rendered_words.append((text, is_active, font, w_width))
            total_width += w_width + spacing

        total_width -= spacing

        # Draw centered
        start_x = center_x - (total_width // 2)

        # Background caption pill
        pill_pad_x = int(24 * s)
        pill_pad_y = int(14 * s)
        draw.rounded_rectangle([
            start_x - pill_pad_x,
            box_y - pill_pad_y,
            start_x + total_width + pill_pad_x,
            box_y + int(60 * s) + pill_pad_y
        ], radius=int(22 * s), fill=(10, 14, 22))

        cur_x = start_x
        for text, is_active, font, w_width in rendered_words:
            if is_active:
                # Active highlight glow pill
                draw.rounded_rectangle([
                    cur_x - int(6 * s),
                    box_y - int(2 * s),
                    cur_x + w_width + int(6 * s),
                    box_y + int(58 * s)
                ], radius=int(8 * s), fill=(60, 48, 10))
                draw.text((cur_x, box_y), text, fill=YELLOW_ACCENT, font=font)
            else:
                draw.text((cur_x, box_y), text, fill=(225, 230, 240), font=font)
            cur_x += w_width + spacing

    def render_frame(self, frame_idx):
        t = frame_idx / self.fps
        img = Image.new("RGB", (self.width, self.height), BG_DARK)
        draw = ImageDraw.Draw(img)

        # 1. Studio Backdrop
        self.draw_studio_backdrop(draw, t)

        # 2. 3D Animated Studio Host
        self.draw_human_host(draw, t)

        # 3. Dynamic Holographic Display (Styles showcase)
        self.draw_floating_display(draw, t)

        # 4. Synchronized Subtitles
        self.draw_captions(draw, t)

        return img

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "neural_network_short.mp4")
    parser.add_argument("--draft", action="store_true", help="render in 540x960 draft resolution")
    parser.add_argument("--stills", type=str, help="comma-separated timestamps to output as stills")
    args = parser.parse_args()

    width = 540 if args.draft else 1080
    height = 960 if args.draft else 1920
    fps = 30

    renderer = ShortRenderer(width=width, height=height, fps=fps)

    if args.stills:
        stills_dir = ROOT / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        times = [float(x.strip()) for x in args.stills.split(",")]
        for t in times:
            f = int(round(t * fps))
            img = renderer.render_frame(f)
            out_file = stills_dir / f"still_{t:.1f}s.png"
            img.save(str(out_file))
            print(f"Saved still at {t:.1f}s to {out_file}")
        return

    # Full render to video via FFmpeg pipe
    audio_path = ROOT / "audio_mix.wav"
    if not audio_path.exists():
        raise FileNotFoundError("audio_mix.wav not found. Run mix_audio.py first.")

    out_mp4 = args.output
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    print(f"Rendering {renderer.total_frames} frames ({renderer.duration:.2f}s) at {width}x{height} @ {fps} fps...")

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{width}x{height}",
        "-pix_fmt", "rgb24",
        "-r", str(fps),
        "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "20",
        "-c:a", "aac",
        "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        str(out_mp4)
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for f in range(renderer.total_frames):
        img = renderer.render_frame(f)
        proc.stdin.write(img.tobytes())
        if f % 90 == 0:
            print(f"Frame {f}/{renderer.total_frames} ({(f/renderer.total_frames)*100:.1f}%)")

    proc.stdin.close()
    proc.wait()

    if proc.returncode != 0:
        print(f"FFmpeg failed with code {proc.returncode}")
        sys.exit(proc.returncode)

    print(f"\nSUCCESS! Rendered final video to: {out_mp4}")

if __name__ == "__main__":
    main()
