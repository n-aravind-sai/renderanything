"""Render the 30-second cinematic vertical Short 'The Veteran Soldier' in an enemy camp."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent

def load_words():
    words_path = ROOT / "words.json"
    with open(words_path, "r", encoding="utf-8") as f:
        return json.load(f)

# Tactical Military Palette
BG_VOID = (6, 9, 14)
NIGHT_BLUE = (12, 18, 28)
MUD_BROWN = (28, 22, 16)
WOOD_CRATE = (42, 34, 25)
CAMO_GREEN = (38, 54, 34)
CAMO_DARK = (24, 32, 22)
CAMO_BROWN = (48, 36, 26)
SKIN_CAMO = (180, 145, 120)
MUD_SPLATTER = (32, 24, 18)
HUD_CYAN = (70, 255, 140)     # Night-vision green
HUD_AMBER = (255, 60, 48)     # Warning alert red
HUD_DIM = (40, 80, 60)
LIGHTNING_FLASH = (230, 240, 255)

def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)

def get_active_caption(words_data, t):
    words = words_data["words"]
    active_idx = -1
    for i, w in enumerate(words):
        if w["start"] <= t <= w["end"] + 0.18:
            active_idx = i
            break
        elif t < w["start"]:
            active_idx = max(0, i - 1)
            break
    if active_idx == -1 and t >= words[-1]["end"]:
        active_idx = len(words) - 1

    chunk_size = 4
    start_chunk = (active_idx // chunk_size) * chunk_size
    end_chunk = min(len(words), start_chunk + chunk_size)
    chunk = words[start_chunk:end_chunk]
    return chunk, active_idx

class SoldierShortRenderer:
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
            self.font_caption = ImageFont.truetype(str(font_dir / "segoeui.ttf"), int(50 * self.scale))
            self.font_caption_bold = ImageFont.truetype(str(font_dir / "segoeuib.ttf"), int(54 * self.scale))
            self.font_hud = ImageFont.truetype(str(font_dir / "consola.ttf"), int(24 * self.scale))
            self.font_hud_bold = ImageFont.truetype(str(font_dir / "consolab.ttf"), int(28 * self.scale))
            self.font_title = ImageFont.truetype(str(font_dir / "segoeuib.ttf"), int(40 * self.scale))
        except Exception:
            self.font_caption = ImageFont.load_default()
            self.font_caption_bold = ImageFont.load_default()
            self.font_hud = ImageFont.load_default()
            self.font_hud_bold = ImageFont.load_default()
            self.font_title = ImageFont.load_default()

        # Seeded rain particles
        np.random.seed(101)
        self.num_rain = 160
        self.rain_x = np.random.uniform(0, 1080, self.num_rain)
        self.rain_y = np.random.uniform(0, 1920, self.num_rain)
        self.rain_speed = np.random.uniform(900, 1400, self.num_rain)
        self.rain_len = np.random.uniform(25, 45, self.num_rain)

    def draw_background_camp(self, draw, t):
        w, h = self.width, self.height
        s = self.scale

        # Dark cloudy night gradient
        for y in range(0, h, 12):
            ratio = y / h
            r = int(6 + ratio * 8)
            g = int(9 + ratio * 12)
            b = int(14 + ratio * 16)
            draw.rectangle([0, y, w, min(h, y + 12)], fill=(r, g, b))

        # Distant guard tower silhouette (top right)
        tower_x = int(920 * s)
        tower_top = int(180 * s)
        draw.rectangle([tower_x - int(25*s), tower_top, tower_x + int(25*s), tower_top + int(350*s)], fill=(15, 20, 30))
        draw.line([tower_x - int(45*s), tower_top + int(350*s), tower_x + int(45*s), tower_top + int(350*s)], fill=(20, 26, 40), width=int(4*s))

        # Wire fence silhouettes
        fence_y = int(650 * s)
        draw.line([0, fence_y, w, fence_y - int(40*s)], fill=(25, 32, 45), width=int(2*s))
        draw.line([0, fence_y + int(35*s), w, fence_y - int(5*s)], fill=(25, 32, 45), width=int(2*s))
        for fx in range(0, w, int(70 * s)):
            draw.line([fx, fence_y - int(60*s), fx, fence_y + int(120*s)], fill=(20, 28, 40), width=int(3*s))
            # Barbed wire coils
            draw.arc([fx - int(20*s), fence_y - int(10*s), fx + int(20*s), fence_y + int(30*s)], 0, 360, fill=(35, 44, 60), width=int(1.5*s))

        # Muddy ground & puddles (lower half)
        ground_top = int(1200 * s)
        draw.rectangle([0, ground_top, w, h], fill=MUD_BROWN)
        # Wet reflective puddles
        draw.ellipse([int(180*s), ground_top + int(150*s), int(550*s), ground_top + int(250*s)], fill=(18, 24, 32))
        draw.ellipse([int(650*s), ground_top + int(220*s), int(980*s), ground_top + int(310*s)], fill=(16, 22, 30))

        # Supply Crates & Camo Netting (Left foreground hiding spot)
        crate_x0 = int(80 * s)
        crate_y0 = int(1120 * s)
        draw.rounded_rectangle([crate_x0, crate_y0, crate_x0 + int(320*s), crate_y0 + int(260*s)], radius=int(10*s), fill=WOOD_CRATE)
        draw.line([crate_x0, crate_y0, crate_x0 + int(320*s), crate_y0 + int(260*s)], fill=(28, 22, 16), width=int(3*s))
        draw.line([crate_x0, crate_y0 + int(260*s), crate_x0 + int(320*s), crate_y0], fill=(28, 22, 16), width=int(3*s))

        # Camo netting draping over crates
        for i in range(12):
            nx = crate_x0 + int(i * 26 * s)
            ny = crate_y0 + int(math.sin(i * 0.8) * 16 * s)
            draw.chord([nx - int(25*s), ny - int(15*s), nx + int(25*s), ny + int(35*s)], 0, 180, fill=CAMO_GREEN)

    def draw_searchlight(self, draw, t):
        s = self.scale
        w, h = self.width, self.height

        # Searchlight sweep timing:
        # Sweeps across from 6.0s to 13.5s
        # Peak pass over the soldier at t = 9.5s
        if 5.5 <= t <= 14.5:
            sweep_prog = smoothstep(5.5, 14.5, t)
            # Angle sweeping from right to left
            sweep_angle = math.radians(110 + sweep_prog * 45) # degrees

            # Light origin at guard tower
            origin = (int(920 * s), int(220 * s))
            beam_length = 2200 * s
            spread = math.radians(14)

            # 3 polygon points for beam cone
            p1 = origin
            p2 = (origin[0] - math.cos(sweep_angle - spread) * beam_length, origin[1] + math.sin(sweep_angle - spread) * beam_length)
            p3 = (origin[0] - math.cos(sweep_angle + spread) * beam_length, origin[1] + math.sin(sweep_angle + spread) * beam_length)

            # Draw translucent beam cone
            beam_color = (70, 85, 110)
            draw.polygon([p1, p2, p3], fill=beam_color)
            # Inner bright beam core
            p2_inner = (origin[0] - math.cos(sweep_angle - spread*0.4) * beam_length, origin[1] + math.sin(sweep_angle - spread*0.4) * beam_length)
            p3_inner = (origin[0] - math.cos(sweep_angle + spread*0.4) * beam_length, origin[1] + math.sin(sweep_angle + spread*0.4) * beam_length)
            draw.polygon([p1, p2_inner, p3_inner], fill=(110, 130, 160))

    def draw_soldier(self, draw, t):
        s = self.scale
        # Veteran soldier positioned behind crates in lower left quadrant
        # Camouflaged, crouched, motionless
        cx = int(360 * s)
        cy = int(1220 * s)

        # Subtle breath condensation heave
        breath = math.sin(t * 1.8) * 3 * s

        # Check searchlight illumination on soldier:
        # Peak at t in [8.5, 11.0]
        light_intensity = 0.0
        if 7.0 <= t <= 13.0:
            light_intensity = math.exp(-((t - 9.8) ** 2) / 2.2)

        rim_light = int(light_intensity * 140)

        # 1. Camouflage Body / Shoulders
        shoulders_y = cy + int(120 * s) + breath
        draw.polygon([
            (cx - int(140*s), shoulders_y + int(160*s)),
            (cx + int(130*s), shoulders_y + int(160*s)),
            (cx + int(110*s), shoulders_y),
            (cx - int(110*s), shoulders_y)
        ], fill=(min(255, CAMO_GREEN[0] + rim_light), min(255, CAMO_GREEN[1] + rim_light), min(255, CAMO_GREEN[2] + rim_light)))

        # Camo blotches on jacket
        draw.ellipse([cx - int(70*s), shoulders_y + int(40*s), cx - int(20*s), shoulders_y + int(90*s)], fill=CAMO_DARK)
        draw.ellipse([cx + int(20*s), shoulders_y + int(30*s), cx + int(80*s), shoulders_y + int(80*s)], fill=CAMO_BROWN)

        # Tactical harness straps
        draw.line([cx - int(60*s), shoulders_y, cx - int(60*s), shoulders_y + int(160*s)], fill=(18, 22, 20), width=int(14*s))
        draw.line([cx + int(60*s), shoulders_y, cx + int(60*s), shoulders_y + int(160*s)], fill=(18, 22, 20), width=int(14*s))

        # 2. Neck
        neck_color = (min(255, SKIN_CAMO[0] + rim_light), min(255, SKIN_CAMO[1] + rim_light), min(255, SKIN_CAMO[2] + rim_light))
        draw.rectangle([cx - int(32*s), cy + int(65*s), cx + int(32*s), cy + int(125*s)], fill=neck_color)

        # 3. Head & Face
        head_radius_x = int(68 * s)
        head_radius_y = int(78 * s)
        draw.ellipse([cx - head_radius_x, cy - head_radius_y, cx + head_radius_x, cy + head_radius_y], fill=neck_color)

        # Mud / Charcoal Camouflage paint streaks across face
        draw.polygon([(cx - int(45*s), cy - int(15*s)), (cx + int(10*s), cy - int(5*s)), (cx + int(5*s), cy + int(15*s)), (cx - int(50*s), cy + int(5*s))], fill=MUD_SPLATTER)
        draw.polygon([(cx - int(10*s), cy + int(15*s)), (cx + int(50*s), cy + int(5*s)), (cx + int(45*s), cy + int(25*s)), (cx - int(15*s), cy + int(35*s))], fill=MUD_SPLATTER)

        # 4. Camouflage Tactical Helmet
        helmet_color = (min(255, CAMO_GREEN[0] + rim_light), min(255, CAMO_GREEN[1] + rim_light), min(255, CAMO_GREEN[2] + rim_light))
        draw.chord([cx - int(78*s), cy - int(115*s), cx + int(78*s), cy + int(15*s)], start=160, end=380, fill=helmet_color)
        # Helmet rim & NVG mount
        draw.line([cx - int(80*s), cy - int(10*s), cx + int(80*s), cy - int(10*s)], fill=(20, 26, 22), width=int(8*s))
        draw.rounded_rectangle([cx - int(14*s), cy - int(45*s), cx + int(14*s), cy - int(12*s)], radius=int(3*s), fill=(30, 36, 40))

        # 5. Intense Eyes
        eye_y = cy - int(5 * s)
        # Strong furrowed military brow
        draw.line([cx - int(42*s), eye_y - int(14*s), cx - int(8*s), eye_y - int(8*s)], fill=(40, 30, 22), width=int(5*s))
        draw.line([cx + int(8*s), eye_y - int(8*s), cx + int(42*s), eye_y - int(14*s)], fill=(40, 30, 22), width=int(5*s))

        # Sclera & Dark Pupils
        draw.ellipse([cx - int(38*s), eye_y - int(6*s), cx - int(14*s), eye_y + int(6*s)], fill=(220, 220, 220))
        draw.ellipse([cx + int(14*s), eye_y - int(6*s), cx + int(38*s), eye_y + int(6*s)], fill=(220, 220, 220))
        # Eye tracking the searchlight
        pupil_offset_x = int(3 * s * (1.0 if light_intensity > 0.2 else -0.5))
        draw.ellipse([cx - int(28*s) + pupil_offset_x, eye_y - int(4*s), cx - int(20*s) + pupil_offset_x, eye_y + int(4*s)], fill=(20, 25, 30))
        draw.ellipse([cx + int(20*s) + pupil_offset_x, eye_y - int(4*s), cx + int(28*s) + pupil_offset_x, eye_y + int(4*s)], fill=(20, 25, 30))

        # Nose & Tight Jawline
        draw.line([cx, eye_y, cx - int(4*s), eye_y + int(22*s)], fill=(140, 105, 80), width=int(3*s))
        draw.line([cx - int(18*s), cy + int(42*s), cx + int(18*s), cy + int(42*s)], fill=(120, 80, 60), width=int(4*s))

        # Cold Breath Condensation Puff (every 3.2s)
        puff_phase = (t % 3.2)
        if 0.2 <= puff_phase <= 1.4:
            prog = (puff_phase - 0.2) / 1.2
            puff_x = cx + int(prog * 45 * s)
            puff_y = cy + int(40 * s) - int(prog * 35 * s)
            puff_r = int((10 + prog * 24) * s)
            alpha_color = (180, 200, 220)
            draw.ellipse([puff_x - puff_r, puff_y - puff_r, puff_x + puff_r, puff_y + puff_r], fill=(30, 42, 55))

        # 6. Tactical Blade drawn in Scene 5 (t >= 26.5s)
        if t >= 26.5:
            knife_x = cx + int(130 * s)
            knife_y = cy + int(80 * s)
            # Blade
            draw.polygon([
                (knife_x, knife_y),
                (knife_x + int(140*s), knife_y - int(90*s)),
                (knife_x + int(150*s), knife_y - int(75*s)),
                (knife_x + int(25*s), knife_y + int(15*s))
            ], fill=(210, 225, 240))
            # Handle
            draw.line([knife_x - int(45*s), knife_y + int(35*s), knife_x, knife_y], fill=(20, 22, 25), width=int(14*s))

    def draw_tactical_cutaway_stage(self, draw, t):
        s = self.scale
        # Upper Right / Center Tactical Display Card
        box_x0 = int(480 * s)
        box_y0 = int(220 * s)
        box_x1 = int(1020 * s)
        box_y1 = int(960 * s)

        # Border & card backdrop
        draw.rounded_rectangle([box_x0 - int(3*s), box_y0 - int(3*s), box_x1 + int(3*s), box_y1 + int(3*s)],
                               radius=int(18*s), fill=(25, 45, 35))
        draw.rounded_rectangle([box_x0, box_y0, box_x1, box_y1], radius=int(16*s), fill=(8, 14, 18))

        # Header tag
        draw.line([box_x0 + int(20*s), box_y0 + int(65*s), box_x1 - int(20*s), box_y0 + int(65*s)], fill=(20, 40, 30), width=int(2*s))

        # Content switches between tactical views:
        # Scene 1 (0.0 - 6.5s): Camp Perimeter & Surveillance HUD
        # Scene 2 (6.5 - 13.5s): Searchlight Sensor & Thermal Detection
        # Scene 3 (13.5 - 21.0s): Tactical Infiltration Map (Part 2 #1 / Part 5 #3)
        # Scene 4 (21.0 - 27.5s): Target Lock: Command Radio Tent
        # Scene 5 (27.5 - end): Strike Protocol & Extraction

        if t < 6.5:
            self._render_stage_perimeter(draw, box_x0, box_y0, box_x1, box_y1, t)
        elif t < 13.5:
            self._render_stage_thermal(draw, box_x0, box_y0, box_x1, box_y1, t - 6.5)
        elif t < 21.0:
            self._render_stage_tactical_map(draw, box_x0, box_y0, box_x1, box_y1, t - 13.5)
        elif t < 27.5:
            self._render_stage_target_lock(draw, box_x0, box_y0, box_x1, box_y1, t - 21.0)
        else:
            self._render_stage_strike(draw, box_x0, box_y0, box_x1, box_y1, t - 27.5)

    def _render_stage_perimeter(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        draw.text((x0 + int(30*s), y0 + int(22*s)), "RECON · SECTOR PERIMETER", fill=HUD_CYAN, font=self.font_hud_bold)
        draw.text((x0 + int(30*s), y0 + int(95*s)), "ENEMY BASE WIRE", fill=(240, 245, 250), font=self.font_title)

        # Wire grid schematic
        center_x = (x0 + x1) // 2
        center_y = y0 + int(420 * s)
        for r in range(int(60*s), int(220*s), int(45*s)):
            draw.circle([center_x, center_y], r, outline=(25, 55, 38), width=int(1.5*s))

        # Radar sweep
        radar_angle = t * 2.2
        rx = center_x + math.cos(radar_angle) * int(210*s)
        ry = center_y + math.sin(radar_angle) * int(210*s)
        draw.line([(center_x, center_y), (rx, ry)], fill=HUD_CYAN, width=int(2*s))

        draw.text((x0 + int(30*s), y1 - int(55*s)), "300 METERS BEHIND LINES", fill=(160, 200, 180), font=self.font_hud)

    def _render_stage_thermal(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        draw.text((x0 + int(30*s), y0 + int(22*s)), "OPTICAL · PATROL SWEEP", fill=HUD_AMBER, font=self.font_hud_bold)
        draw.text((x0 + int(30*s), y0 + int(95*s)), "SWEEP INTERVAL: 04:00", fill=(240, 245, 250), font=self.font_title)

        # Sweeping searchlight gauge bar
        gauge_x0 = x0 + int(40*s)
        gauge_y0 = y0 + int(220*s)
        gauge_w = int(460*s)
        gauge_h = int(35*s)
        draw.rounded_rectangle([gauge_x0, gauge_y0, gauge_x0 + gauge_w, gauge_y0 + gauge_h], radius=int(6*s), fill=(18, 30, 25))

        # Progress bar
        sweep_p = (t / 7.0) % 1.0
        fill_w = int(gauge_w * sweep_p)
        draw.rounded_rectangle([gauge_x0, gauge_y0, gauge_x0 + fill_w, gauge_y0 + gauge_h], radius=int(6*s), fill=HUD_AMBER)

        draw.text((gauge_x0, gauge_y0 + int(60*s)), "BEAM TRANSIT TIME: 00:08.4", fill=(200, 220, 210), font=self.font_hud)
        draw.text((gauge_x0, gauge_y0 + int(120*s)), "PROXIMITY ALERT: 12 METERS", fill=HUD_AMBER, font=self.font_hud_bold)

        # Soldier heart rate read: 48 BPM
        draw.rounded_rectangle([gauge_x0, gauge_y0 + int(200*s), gauge_x0 + gauge_w, gauge_y0 + int(320*s)], radius=int(10*s), fill=(12, 22, 18))
        draw.text((gauge_x0 + int(20*s), gauge_y0 + int(220*s)), "PULSE RATE: 48 BPM", fill=HUD_CYAN, font=self.font_hud_bold)
        draw.text((gauge_x0 + int(20*s), gauge_y0 + int(260*s)), "CONDITION: IMMOBILE · COLD CALM", fill=(150, 180, 165), font=self.font_hud)

    def _render_stage_tactical_map(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        draw.text((x0 + int(30*s), y0 + int(22*s)), "TACTICAL MAP · INFILTRATION", fill=HUD_CYAN, font=self.font_hud_bold)
        draw.text((x0 + int(30*s), y0 + int(95*s)), "6-SECOND BLIND SPOT", fill=(240, 245, 250), font=self.font_title)

        # Base layout blueprint (satellite view)
        map_x0 = x0 + int(35 * s)
        map_y0 = y0 + int(170 * s)
        map_x1 = x1 - int(35 * s)
        map_y1 = y1 - int(70 * s)
        draw.rectangle([map_x0, map_y0, map_x1, map_y1], fill=(12, 20, 24), outline=(30, 50, 45), width=int(1.5*s))

        # Camp buildings & tents
        draw.rectangle([map_x0 + int(40*s), map_y0 + int(50*s), map_x0 + int(140*s), map_y0 + int(130*s)], fill=(25, 40, 45))
        draw.rectangle([map_x1 - int(150*s), map_y0 + int(70*s), map_x1 - int(50*s), map_y0 + int(150*s)], fill=(25, 40, 45))
        # Target Command Tent (highlighted)
        tent_x = (map_x0 + map_x1) // 2
        tent_y = map_y0 + int(100*s)
        draw.rectangle([tent_x - int(50*s), tent_y - int(40*s), tent_x + int(50*s), tent_y + int(40*s)], fill=(40, 65, 55), outline=HUD_CYAN, width=int(2*s))
        draw.text((tent_x - int(40*s), tent_y - int(12*s)), "COMM", fill=HUD_CYAN, font=self.font_hud)

        # Patrol Route (Dashed red line)
        for px in range(map_x0 + int(30*s), map_x1 - int(30*s), int(28*s)):
            draw.line([px, map_y0 + int(220*s), px + int(16*s), map_y0 + int(220*s)], fill=HUD_AMBER, width=int(2.5*s))

        # Infiltration Vector (Green dashed arrow during blind spot)
        start_pt = (map_x0 + int(70*s), map_y1 - int(50*s))
        draw.line([start_pt, (tent_x, tent_y + int(45*s))], fill=HUD_CYAN, width=int(3*s))
        draw.circle([start_pt[0], start_pt[1]], int(8*s), fill=HUD_CYAN)
        draw.circle([tent_x, tent_y + int(45*s)], int(6*s), fill=HUD_AMBER)

        # Countdown readout
        countdown = max(0.0, 6.0 - (t % 6.0))
        draw.text((map_x0 + int(20*s), map_y1 - int(45*s)), f"BLIND SPOT WINDOW: 00:0{countdown:.1f}", fill=HUD_CYAN, font=self.font_hud_bold)

    def _render_stage_target_lock(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        draw.text((x0 + int(30*s), y0 + int(22*s)), "OPTICAL · TARGET LOCK", fill=HUD_AMBER, font=self.font_hud_bold)
        draw.text((x0 + int(30*s), y0 + int(95*s)), "COMMAND RADIO TENT", fill=(240, 245, 250), font=self.font_title)

        center_x = (x0 + x1) // 2
        center_y = y0 + int(420 * s)

        # Crosshairs
        draw.circle([center_x, center_y], int(130*s), outline=HUD_AMBER, width=int(2*s))
        draw.circle([center_x, center_y], int(40*s), outline=HUD_AMBER, width=int(1.5*s))
        draw.line([center_x - int(160*s), center_y, center_x + int(160*s), center_y], fill=HUD_AMBER, width=int(2*s))
        draw.line([center_x, center_y - int(160*s), center_x, center_y + int(160*s)], fill=HUD_AMBER, width=int(2*s))

        # Radio Tent entrance silhouette
        draw.polygon([(center_x - int(50*s), center_y + int(70*s)), (center_x + int(50*s), center_y + int(70*s)), (center_x, center_y - int(50*s))], fill=(30, 45, 40))
        # Warm tent lantern light glowing through entrance
        draw.polygon([(center_x - int(18*s), center_y + int(70*s)), (center_x + int(18*s), center_y + int(70*s)), (center_x, center_y + int(10*s))], fill=(240, 200, 110))

        # Commander silhouette inside
        draw.ellipse([center_x - int(8*s), center_y + int(22*s), center_x + int(8*s), center_y + int(42*s)], fill=(15, 20, 22))

        draw.text((x0 + int(30*s), y1 - int(55*s)), "OFFICER UNLOCKING RADIO TENT", fill=HUD_CYAN, font=self.font_hud)

    def _render_stage_strike(self, draw, x0, y0, x1, y1, t):
        s = self.scale
        draw.text((x0 + int(30*s), y0 + int(22*s)), "ENGAGEMENT PROTOCOL", fill=HUD_CYAN, font=self.font_hud_bold)
        draw.text((x0 + int(30*s), y0 + int(95*s)), "STRIKE INITIATED", fill=HUD_CYAN, font=self.font_title)

        draw.rounded_rectangle([x0 + int(35*s), y0 + int(180*s), x1 - int(35*s), y0 + int(270*s)], radius=int(12*s), fill=(15, 35, 25))
        draw.text((x0 + int(55*s), y0 + int(215*s)), "PATIENCE IS NOT SURVIVAL.", fill=(255, 255, 255), font=self.font_hud_bold)

        draw.rounded_rectangle([x0 + int(35*s), y0 + int(290*s), x1 - int(35*s), y0 + int(380*s)], radius=int(12*s), fill=(25, 45, 30))
        draw.text((x0 + int(55*s), y0 + int(325*s)), "IT IS THE WEAPON.", fill=HUD_CYAN, font=self.font_hud_bold)

    def draw_rain(self, draw, t):
        s = self.scale
        # Update and draw rain streaks
        for i in range(self.num_rain):
            cur_y = (self.rain_y[i] + t * self.rain_speed[i]) % self.height
            cur_x = (self.rain_x[i] * s + t * 60 * s) % self.width
            length = self.rain_len[i] * s
            draw.line([(cur_x, cur_y), (cur_x + int(5*s), cur_y + length)], fill=(100, 120, 150), width=int(1.5*s))

    def draw_hud_header(self, draw, t):
        s = self.scale
        # Top HUD Bar
        draw.line([int(50*s), int(70*s), self.width - int(50*s), int(70*s)], fill=(30, 60, 45), width=int(2*s))
        draw.text((int(50*s), int(80*s)), "GRID: 48°14'N 17°08'E · SECTOR 4", fill=HUD_CYAN, font=self.font_hud)

        # Flashing REC dot
        is_rec_on = (t % 1.0) < 0.6
        if is_rec_on:
            draw.circle([int(470*s), int(92*s)], int(6*s), fill=HUD_AMBER)
            draw.text((int(485*s), int(80*s)), "REC", fill=HUD_AMBER, font=self.font_hud_bold)

        draw.text((self.width - int(240*s), int(80*s)), "AZIMUTH 312° NW", fill=HUD_CYAN, font=self.font_hud)

    def draw_captions(self, draw, t):
        s = self.scale
        chunk, active_idx = get_active_caption(self.words_data, t)
        if not chunk:
            return

        box_y = int(1530 * s)
        center_x = self.width // 2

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
        start_x = center_x - (total_width // 2)

        # Caption Pill Backdrop
        pill_pad_x = int(24 * s)
        pill_pad_y = int(12 * s)
        draw.rounded_rectangle([
            start_x - pill_pad_x,
            box_y - pill_pad_y,
            start_x + total_width + pill_pad_x,
            box_y + int(60 * s) + pill_pad_y
        ], radius=int(20 * s), fill=(8, 14, 18))

        cur_x = start_x
        for text, is_active, font, w_width in rendered_words:
            if is_active:
                draw.rounded_rectangle([
                    cur_x - int(6 * s),
                    box_y - int(2 * s),
                    cur_x + w_width + int(6 * s),
                    box_y + int(56 * s)
                ], radius=int(6 * s), fill=(40, 20, 15))
                draw.text((cur_x, box_y), text, fill=HUD_AMBER, font=font)
            else:
                draw.text((cur_x, box_y), text, fill=(215, 230, 220), font=font)
            cur_x += w_width + spacing

    def render_frame(self, frame_idx):
        t = frame_idx / self.fps

        # Base Canvas
        img = Image.new("RGB", (self.width, self.height), BG_VOID)
        draw = ImageDraw.Draw(img)

        # 1. Background Camp & Environment
        self.draw_background_camp(draw, t)

        # 2. Searchlight Beam
        self.draw_searchlight(draw, t)

        # 3. The Veteran Soldier
        self.draw_soldier(draw, t)

        # 4. Tactical Cutaway Stage
        self.draw_tactical_cutaway_stage(draw, t)

        # 5. Falling Rain Streaks
        self.draw_rain(draw, t)

        # 6. Top Military HUD
        self.draw_hud_header(draw, t)

        # 7. Dynamic Tactical Captions
        self.draw_captions(draw, t)

        # Lightning Flash at t in [26.8, 27.2]
        if 26.8 <= t <= 27.15:
            flash_intensity = math.sin((t - 26.8) / 0.35 * math.pi)
            flash_overlay = Image.new("RGB", (self.width, self.height), LIGHTNING_FLASH)
            img = Image.blend(img, flash_overlay, flash_intensity * 0.45)

        return img

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "veteran_soldier_short.mp4")
    parser.add_argument("--draft", action="store_true", help="render in 540x960 draft resolution")
    parser.add_argument("--stills", type=str, help="comma-separated timestamps to output as stills")
    args = parser.parse_args()

    width = 540 if args.draft else 1080
    height = 960 if args.draft else 1920
    fps = 30

    renderer = SoldierShortRenderer(width=width, height=height, fps=fps)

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
        "-crf", "19",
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

    print(f"\nSUCCESS! Rendered master video to: {out_mp4}")

if __name__ == "__main__":
    main()
