"""
render_jet_video.py
Renders a 60-second Full HD (1920x1080 @ 30 fps) documentary explainer video
of How a High-Bypass Turbofan Jet Engine Works, detailing:
- The Brayton Thermodynamic Cycle (Continuous Compression, Combustion, Expansion)
- Dual-Spool Concentric Architecture (N1 Low-Pressure Spool vs N2 High-Pressure Spool)
- 85% Bypass Ratio (Cold bypass thrust vs Core high-energy thermal extraction)
- Station-by-Station Cutaway: Giant Swept Fan -> HPC -> Combustor -> HPT/LPT -> Exhaust Nozzle
- High-fidelity procedural jet engine sound track (whine + rumble + roar)
"""

import math
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

FPS = 30
DURATION_SEC = 60
TOTAL_FRAMES = FPS * DURATION_SEC  # 1800 frames
WIDTH = 1920
HEIGHT = 1080
AUDIO_RATE = 48000

OUT_DIR = Path("renders")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = OUT_DIR / "plane_jet_engine_works_60s.mp4"

# Color Palette
BG_COLOR = "#050812"
PANEL_BG = "#0b1122"
PANEL_BORDER = "#1b2744"
TEXT_WHITE = "#f8fafc"
TEXT_MUTED = "#94a3b8"
TEXT_DIM = "#475569"

COLOR_CYAN = "#38bdf8"
COLOR_AMBER = "#fbbf24"
COLOR_ORANGE = "#f97316"
COLOR_RED = "#ef4444"
COLOR_GREEN = "#10b981"
COLOR_PINK = "#ec4899"

# Fonts
try:
    FONT_TITLE = ImageFont.truetype("segoeui.ttf", 32)
    FONT_SUBTITLE = ImageFont.truetype("segoeui.ttf", 19)
    FONT_BADGE = ImageFont.truetype("segoeui.ttf", 20)
    FONT_BODY = ImageFont.truetype("segoeui.ttf", 17)
    FONT_SMALL = ImageFont.truetype("segoeui.ttf", 14)
    FONT_MONO_LARGE = ImageFont.truetype("consolab.ttf", 34)
    FONT_MONO_MED = ImageFont.truetype("consolab.ttf", 20)
    FONT_MONO_SMALL = ImageFont.truetype("consolab.ttf", 15)
except Exception:
    FONT_TITLE = ImageFont.load_default()
    FONT_SUBTITLE = ImageFont.load_default()
    FONT_BADGE = ImageFont.load_default()
    FONT_BODY = ImageFont.load_default()
    FONT_SMALL = ImageFont.load_default()
    FONT_MONO_LARGE = ImageFont.load_default()
    FONT_MONO_MED = ImageFont.load_default()
    FONT_MONO_SMALL = ImageFont.load_default()


def get_jet_state(frame_idx):
    sec = frame_idx / FPS

    if frame_idx < 300:
        # 0s - 10s: Architecture & High-Bypass Principle
        phase_title = "STATION 1: INLET & HIGH-BYPASS ARCHITECTURE"
        sub = "85% Bypass Airflow creates quiet, fuel-efficient subsonic thrust"
        n1_pct = 24.0 + (frame_idx / 300.0) * 10.0
        n2_pct = 62.0 + (frame_idx / 300.0) * 8.0
        thrust_lbf = 4500 + int((frame_idx / 300.0) * 5000)
        egt = 480
        opr = 16.5
        active_phase = "FAN & BYPASS"
        color = COLOR_CYAN
        desc = [
            "• High-Bypass Ratio (~10:1): 85% of ingested air bypasses the core entirely.",
            "• The giant front fan acts like an ultra-efficient ducted multi-blade propeller.",
            "• Cold bypass air generates the vast majority of aircraft takeoff & cruise thrust.",
            "• Enclosing the hot core in a cold bypass shroud dramatically reduces jet noise.",
            "• Aerodynamic swept titanium/composite blades resist bird strikes and flexure.",
        ]

    elif frame_idx < 660:
        # 10s - 22s: Compression & Booster Stages
        phase_title = "STATION 2 & 3: COMPRESSION (LPC BOOSTER & HPC)"
        sub = "Core airflow is diffused and pressurized up to 45:1 pressure ratio"
        prog = (frame_idx - 300) / 360.0
        n1_pct = 34.0 + prog * 20.0
        n2_pct = 70.0 + prog * 10.0
        thrust_lbf = 9500 + int(prog * 12000)
        egt = 560 + int(prog * 80)
        opr = 22.0 + prog * 12.0
        active_phase = "COMPRESSION"
        color = COLOR_AMBER
        desc = [
            "• 15% of air enters the inner core for thermodynamic compression.",
            "• Low-Pressure Compressor (Booster): 3 stages driven directly by the N1 shaft.",
            "• High-Pressure Compressor (HPC): 8 rotating rotor stages and stationary stators.",
            "• As air travels through tapering stages, pressure climbs to ~45 bar.",
            "• Aerodynamic compression heats core air to over 650°C prior to combustion.",
        ]

    elif frame_idx < 1020:
        # 22s - 34s: Annular Combustion Chamber
        phase_title = "STATION 4: ANNULAR COMBUSTOR (1,700°C FLAME)"
        sub = "Continuous isobaric heat addition via atomized Jet-A1 kerosene spray"
        prog = (frame_idx - 660) / 360.0
        n1_pct = 54.0 + prog * 24.0
        n2_pct = 80.0 + prog * 8.0
        thrust_lbf = 21500 + int(prog * 13000)
        egt = 640 + int(prog * 80)
        opr = 34.0 + prog * 8.0
        active_phase = "COMBUSTION"
        color = COLOR_ORANGE
        desc = [
            "• Annular Combustor: Continuous Brayton cycle heat addition (no spark plugs needed).",
            "• 18–24 Swirl fuel nozzles spray atomized aviation kerosene into the compressed air.",
            "• Combustion flame burns steadily at over 1,700°C (3,100°F).",
            "• Ceramic thermal barrier coatings and compressor bleed film-cooling protect liners.",
            "• Expanding high-enthalpy gas rushes rearward at extreme velocity toward turbines.",
        ]

    elif frame_idx < 1380:
        # 34s - 46s: Dual Concentric Spools & Turbines (HPT & LPT)
        phase_title = "STATION 5: HPT & LPT TURBINE WORK EXTRACTION"
        sub = "Single-crystal superalloy turbines extract thermal energy to drive the shafts"
        prog = (frame_idx - 1020) / 360.0
        n1_pct = 78.0 + prog * 10.0
        n2_pct = 88.0 + prog * 5.0
        thrust_lbf = 34500 + int(prog * 18000)
        egt = 720 + int(prog * 110)
        opr = 42.0 + prog * 4.0
        active_phase = "TURBINES"
        color = COLOR_PINK
        desc = [
            "• High-Pressure Turbine (HPT): 1–2 stages extracting power to spin the N2 HPC drum.",
            "• HPT blades operate above metal melting point, cooled by microscopic internal air holes.",
            "• Low-Pressure Turbine (LPT): 4–5 stages extracting remaining energy to spin the giant fan.",
            "• Dual-Spool Concentric Shafts: Inner N1 shaft passes through hollow outer N2 shaft.",
            "• N1 spins at ~3,500 RPM; N2 spins much faster at ~14,000 RPM.",
        ]

    elif frame_idx < 1650:
        # 46s - 55s: Exhaust Jet & Total Thrust Production
        phase_title = "STATION 6: EXHAUST MIXER & PROPULSIVE JET"
        sub = "Bypass and core streams generate massive forward propulsive momentum"
        prog = (frame_idx - 1380) / 270.0
        n1_pct = 88.0 + prog * 9.0
        n2_pct = 93.0 + prog * 4.0
        thrust_lbf = 52500 + int(prog * 16000)
        egt = 830 + int(prog * 60)
        opr = 46.0 + prog * 2.0
        active_phase = "EXHAUST JET"
        color = COLOR_RED
        desc = [
            "• Core Mixer Nozzle: Accelerates spent turbine exhaust through convergent throat.",
            "• Total Thrust Formula: F = m_bypass * v_bypass + m_core * v_core.",
            "• 85% Cold Fan Thrust + 15% Hot Core Jet Thrust produce unified aircraft forward thrust.",
            "• High mass flow at moderate exhaust velocity yields superior propulsive efficiency.",
            "• Chevron serrated nozzle edges mix shear layers to suppress low-frequency roar.",
        ]

    else:
        # 55s - 60s: Full TOGA Takeoff Thrust (70,000 lbf)
        phase_title = "MAXIMUM TAKEOFF POWER (TOGA 70,000 LBF)"
        sub = "Full throttle execution: 100% N1, 70,000 lbf (311 kN) propelling commercial airliners"
        prog = (frame_idx - 1650) / 150.0
        n1_pct = 97.0 + prog * 3.0
        n2_pct = 97.0 + prog * 1.5
        thrust_lbf = 68500 + int(prog * 3500)
        egt = 890 + int(prog * 30)
        opr = 48.0
        active_phase = "TOGA TAKEOFF"
        color = COLOR_GREEN
        desc = [
            "• Maximum Takeoff Thrust (TOGA): Over 70,000 lbf (311 kN) generated per engine.",
            "• Fan ingests over 1.2 tons of atmospheric air every single second.",
            "• Single engine produces equivalent power of 35 Formula 1 race cars.",
            "• Commercial twins (A350, B777, B787) climb effortlessly to 41,000 ft cruising altitude.",
            "• High-bypass turbofans achieve 99.99% dispatch reliability across global aviation.",
        ]

    return {
        "sec": sec,
        "frame_idx": frame_idx,
        "phase_title": phase_title,
        "sub": sub,
        "n1_pct": n1_pct,
        "n2_pct": n2_pct,
        "thrust_lbf": thrust_lbf,
        "egt": egt,
        "opr": opr,
        "active_phase": active_phase,
        "color": color,
        "desc": desc,
    }


def draw_turbofan_diagram(draw, cx, cy, state):
    """
    Renders the cross-section cutaway profile of a high-bypass turbofan jet engine:
    Horizontal layout:
    - Left (x < cx): Inlet, Spinner, Giant Fan, Fan Case & Nacelle
    - Center (cx - 150 to cx + 80): LPC Booster, HPC Compressor drum, Annular Combustor
    - Right (cx + 80 to cx + 320): HPT, LPT, Concentric Shafts, Exhaust Plug, Core Nozzle
    """
    scale = 1.0
    fan_radius = 160.0
    core_radius_in = 64.0
    core_radius_out = 46.0

    # Engine centerline: Y = cy
    # 1. External Nacelle / Cowling (Cutaway 2D Outline)
    # Upper nacelle contour (Bypass duct ceiling)
    nacelle_top = [
        (cx - 280, cy - fan_radius - 20),
        (cx - 230, cy - fan_radius - 28),
        (cx - 100, cy - fan_radius - 28),
        (cx + 80,  cy - fan_radius - 12),
        (cx + 180, cy - fan_radius + 15), # Bypass exit lip
        (cx + 175, cy - fan_radius + 30),
        (cx + 60,  cy - fan_radius),
        (cx - 100, cy - fan_radius - 8),
        (cx - 240, cy - fan_radius - 8),
        (cx - 280, cy - fan_radius - 20),
    ]
    draw.polygon(nacelle_top, fill="#182338", outline="#3b4f73", width=2)

    # Lower nacelle contour
    nacelle_bot = [
        (cx - 280, cy + fan_radius + 20),
        (cx - 230, cy + fan_radius + 28),
        (cx - 100, cy + fan_radius + 28),
        (cx + 80,  cy + fan_radius + 12),
        (cx + 180, cy + fan_radius - 15),
        (cx + 175, cy + fan_radius - 30),
        (cx + 60,  cy + fan_radius),
        (cx - 100, cy + fan_radius + 8),
        (cx - 240, cy + fan_radius + 8),
        (cx - 280, cy + fan_radius + 20),
    ]
    draw.polygon(nacelle_bot, fill="#182338", outline="#3b4f73", width=2)

    # Bypass Airflow Channels (Between nacelle and core cowl)
    # Tinted with cool cyan airflow streamlines
    draw.rectangle([cx - 210, cy - fan_radius + 10, cx + 170, cy - core_radius_in - 10], fill="#0a1324")
    draw.rectangle([cx - 210, cy + core_radius_in + 10, cx + 170, cy + fan_radius - 10], fill="#0a1324")

    # Bypass airflow stream arrows
    for ay in (cy - 110, cy - 85, cy + 85, cy + 110):
        for ax in range(int(cx - 180), int(cx + 160), 45):
            draw.line([(ax, ay), (ax + 28, ay)], fill="#38bdf8", width=2)
            draw.line([(ax + 28, ay), (ax + 22, ay - 4)], fill="#38bdf8", width=2)
            draw.line([(ax + 28, ay), (ax + 22, ay + 4)], fill="#38bdf8", width=2)

    # 2. Core Cowl / Inner Shroud (Splitting Bypass & Core)
    core_top = [
        (cx - 190, cy - core_radius_in),
        (cx - 80,  cy - core_radius_in + 4),
        (cx + 70,  cy - core_radius_out - 6),
        (cx + 220, cy - core_radius_out + 12),
        (cx + 220, cy - core_radius_out + 20),
        (cx + 60,  cy - core_radius_out),
        (cx - 180, cy - core_radius_in + 12),
    ]
    draw.polygon(core_top, fill="#232f45", outline="#475f8a", width=2)

    core_bot = [
        (cx - 190, cy + core_radius_in),
        (cx - 80,  cy + core_radius_in - 4),
        (cx + 70,  cy + core_radius_out + 6),
        (cx + 220, cy + core_radius_out - 12),
        (cx + 220, cy + core_radius_out - 20),
        (cx + 60,  cy + core_radius_out),
        (cx - 180, cy + core_radius_in - 12),
    ]
    draw.polygon(core_bot, fill="#232f45", outline="#475f8a", width=2)

    # Core interior cavity (Where compression, combustion, expansion happen)
    draw.rectangle([cx - 180, cy - core_radius_in + 12, cx + 215, cy + core_radius_in - 12], fill="#080c14")

    # 3. Dual Concentric Shafts (Centerline Y = cy)
    # Inner N1 Shaft (Drives Fan from LPT)
    draw.rectangle([cx - 240, cy - 6, cx + 230, cy + 6], fill="#cbd5e1", outline="#94a3b8", width=1)
    # Outer N2 Shaft (Hollow concentric sleeve driving HPC from HPT)
    draw.rectangle([cx - 110, cy - 14, cx + 115, cy + 14], fill="#64748b", outline="#cbd5e1", width=1)

    # 4. Station 1: Giant Front Fan & Inlet Spinner
    # Spinner Cone
    spinner_tip = (cx - 310, cy)
    spinner_base_top = (cx - 245, cy - 38)
    spinner_base_bot = (cx - 245, cy + 38)
    draw.polygon([spinner_tip, spinner_base_top, spinner_base_bot], fill="#e2e8f0", outline="#94a3b8")
    # Painted white aerodynamic swirl line on spinner
    draw.arc([cx - 300, cy - 25, cx - 255, cy + 25], start=45, end=240, fill="#0f172a", width=4)

    # Fan Hub Disc
    draw.rectangle([cx - 245, cy - 44, cx - 225, cy + 44], fill="#94a3b8", outline="#f8fafc", width=2)

    # Giant Swept Fan Blades (Top & Bottom halves)
    # Top fan blade (Upper bypass stream)
    draw.polygon([
        (cx - 245, cy - 44),
        (cx - 258, cy - fan_radius + 4),
        (cx - 232, cy - fan_radius + 4),
        (cx - 225, cy - 44),
    ], fill="#f1f5f9", outline="#38bdf8", width=2)
    # Bottom fan blade (Lower bypass stream)
    draw.polygon([
        (cx - 245, cy + 44),
        (cx - 258, cy + fan_radius - 4),
        (cx - 232, cy + fan_radius - 4),
        (cx - 225, cy + 44),
    ], fill="#f1f5f9", outline="#38bdf8", width=2)

    # Outlet Guide Vanes (OGVs) behind fan
    for sy in (-1, 1):
        draw.line([(cx - 200, cy + sy * 48), (cx - 200, cy + sy * (fan_radius - 8))], fill="#64748b", width=3)

    # 5. Station 2: Low-Pressure Booster (LPC) Stages (3 stages)
    for bx in (cx - 165, cx - 145, cx - 125):
        for sy in (-1, 1):
            y_a = cy + sy * 16
            y_b = cy + sy * (core_radius_in - 4)
            draw.rectangle([bx - 4, min(y_a, y_b), bx + 4, max(y_a, y_b)],
                           fill="#94a3b8", outline="#f8fafc", width=1)

    # 6. Station 3: High-Pressure Compressor (HPC) Drum (8 stages tapering)
    hpc_x_coords = [cx - 95, cx - 75, cx - 55, cx - 35, cx - 15, cx + 5]
    for idx, hx in enumerate(hpc_x_coords):
        h_rad = (core_radius_in - 6) - idx * 2.8
        for sy in (-1, 1):
            y_a = cy + sy * 16
            y_b = cy + sy * h_rad
            draw.rectangle([hx - 3, min(y_a, y_b), hx + 3, max(y_a, y_b)],
                           fill="#cbd5e1", outline="#38bdf8", width=1)
            # Stator vanes between rotor discs
            draw.line([(hx + 10, min(y_a, y_b)), (hx + 10, max(y_a, y_b))], fill="#475569", width=2)

    # 7. Station 4: Annular Combustor Chamber (Fiery Jet Flame!)
    comb_x0 = cx + 22
    comb_x1 = cx + 80
    comb_r_in = 20
    comb_r_out = 44

    for sy in (-1, 1):
        y_a = cy + sy * comb_r_out
        y_b = cy + sy * comb_r_in
        # Burning fireball flame inside combustor liner!
        draw.rounded_rectangle([comb_x0, min(y_a, y_b), comb_x1, max(y_a, y_b)],
                               radius=6, fill="#f97316", outline="#fef08a", width=2)
        # Inner superheated core flame
        y_mid = cy + sy * ((comb_r_in + comb_r_out) / 2)
        draw.ellipse([comb_x0 + 8, y_mid - 6, comb_x1 - 8, y_mid + 6], fill="#ffffff")

        # Fuel spray nozzles
        draw.circle([comb_x0 - 2, y_mid], radius=4, fill="#cbd5e1")
        draw.line([(comb_x0 - 8, y_mid), (comb_x0 - 2, y_mid)], fill="#38bdf8", width=2)

    # 8. Station 5: High-Pressure Turbine (HPT) Stages (Red/Orange Glowing Superalloys)
    for hpt_x in (cx + 92, cx + 108):
        for sy in (-1, 1):
            y_a = cy + sy * 16
            y_b = cy + sy * 46
            draw.rectangle([hpt_x - 4, min(y_a, y_b), hpt_x + 4, max(y_a, y_b)],
                           fill="#f97316", outline="#fef08a", width=1)

    # Low-Pressure Turbine (LPT) Stages (4 stages driving N1 Fan shaft)
    lpt_x_coords = [cx + 132, cx + 152, cx + 172, cx + 192]
    for idx, lx in enumerate(lpt_x_coords):
        l_rad = 42 + idx * 2.5
        for sy in (-1, 1):
            y_a = cy + sy * 8
            y_b = cy + sy * l_rad
            draw.rectangle([lx - 3, min(y_a, y_b), lx + 3, max(y_a, y_b)],
                           fill="#cbd5e1", outline="#ec4899", width=1)

    # 9. Station 6: Exhaust Plug & Core Jet Nozzle
    # Core central plug cone
    plug_base_top = (cx + 215, cy - 24)
    plug_base_bot = (cx + 215, cy + 24)
    plug_tip = (cx + 295, cy)
    draw.polygon([plug_base_top, plug_tip, plug_base_bot], fill="#64748b", outline="#cbd5e1")

    # High-velocity core exhaust jet blast!
    jet_poly = [
        (cx + 220, cy - core_radius_out + 12),
        (cx + 340, cy - 28),
        (cx + 340, cy + 28),
        (cx + 220, cy + core_radius_out - 12),
    ]
    draw.polygon(jet_poly, fill="#3b1414", outline="#ef4444", width=2)
    draw.line([(cx + 230, cy - 14), (cx + 330, cy - 14)], fill="#f97316", width=2)
    draw.line([(cx + 230, cy + 14), (cx + 330, cy + 14)], fill="#f97316", width=2)


def draw_jet_hud(draw, state):
    sec = state["sec"]
    color = state["color"]

    # 1. Top Header Banner
    draw.rectangle([0, 0, WIDTH, 80], fill=PANEL_BG, outline=PANEL_BORDER, width=1)
    draw.text((40, 14), "AIRCRAFT HIGH-BYPASS TURBOFAN", fill=TEXT_MUTED, font=FONT_SUBTITLE)
    draw.text((380, 12), state["phase_title"], fill=color, font=FONT_TITLE)

    time_str = f"{int(sec // 60):02d}:{int(sec % 60):02d}.{int((sec * 10) % 10)} / 01:00.0"
    draw.rounded_rectangle([WIDTH - 290, 16, WIDTH - 40, 62], radius=6, fill="#080c16", outline=PANEL_BORDER, width=1)
    draw.text((WIDTH - 272, 23), time_str, fill=TEXT_WHITE, font=FONT_MONO_MED)

    # 2. Left Column: Educational Station Card (Width 520px)
    c_x0, c_y0 = 40, 100
    c_x1, c_y1 = 560, 640
    draw.rounded_rectangle([c_x0, c_y0, c_x1, c_y1], radius=8, fill=PANEL_BG, outline=PANEL_BORDER, width=1)

    # Station Badge
    draw.rounded_rectangle([c_x0 + 18, c_y0 + 18, c_x1 - 18, c_y0 + 64], radius=6, fill="#070b14", outline=color, width=2)
    draw.text((c_x0 + 30, c_y0 + 26), state["active_phase"], fill=color, font=FONT_BADGE)

    draw.text((c_x0 + 20, c_y0 + 82), state["sub"], fill=TEXT_WHITE, font=FONT_BODY)

    y_pos = c_y0 + 130
    for line in state["desc"]:
        draw.text((c_x0 + 20, y_pos), line, fill=TEXT_MUTED, font=FONT_SMALL)
        y_pos += 34

    # 3. Left Bottom: Brayton Thermodynamic P-v Cycle Diagram
    b_x0, b_y0 = 40, 660
    b_x1, b_y1 = 560, 990
    draw.rounded_rectangle([b_x0, b_y0, b_x1, b_y1], radius=8, fill=PANEL_BG, outline=PANEL_BORDER, width=1)
    draw.text((b_x0 + 20, b_y0 + 14), "BRAYTON THERMODYNAMIC CYCLE (GAS TURBINE)", fill=TEXT_WHITE, font=FONT_SMALL)

    # Brayton Cycle Chart
    ax_x0 = b_x0 + 60
    ax_y0 = b_y1 - 35
    ax_x1 = b_x1 - 30
    ax_y1 = b_y0 + 45
    draw.line([(ax_x0, ax_y0), (ax_x1, ax_y0)], fill=TEXT_DIM, width=2)
    draw.line([(ax_x0, ax_y0), (ax_x0, ax_y1)], fill=TEXT_DIM, width=2)
    draw.text((ax_x1 - 65, ax_y0 + 8), "Volume V →", fill=TEXT_MUTED, font=FONT_SMALL)
    draw.text((ax_x0 - 45, ax_y1 - 5), "P ↑", fill=TEXT_MUTED, font=FONT_SMALL)

    # Brayton Points: 1 (Ambient), 2 (Diffused/Compressed 45:1), 3 (Combustor Heat 1,700°C), 4 (Turbine Exhaust)
    bp1 = (ax_x1 - 40, ax_y0 - 15)
    bp2 = (ax_x0 + 40, ax_y0 - 180)
    bp3 = (ax_x0 + 140, ax_y0 - 180)
    bp4 = (ax_x1 - 40, ax_y0 - 55)

    draw.line([bp1, bp2], fill=COLOR_AMBER, width=3)   # 1-2: Isentropic Compression
    draw.line([bp2, bp3], fill=COLOR_ORANGE, width=3)  # 2-3: Isobaric Heat Addition
    draw.line([bp3, bp4], fill=COLOR_PINK, width=3)    # 3-4: Isentropic Expansion
    draw.line([bp4, bp1], fill=COLOR_CYAN, width=2)    # 4-1: Atmospheric Heat Rejection

    draw.text((bp1[0] + 8, bp1[1] - 8), "1 (Inlet)", fill=COLOR_CYAN, font=FONT_SMALL)
    draw.text((bp2[0] - 30, bp2[1] - 18), "2 (HPC: 45:1)", fill=COLOR_AMBER, font=FONT_SMALL)
    draw.text((bp3[0] + 8, bp3[1] - 18), "3 (1,700°C)", fill=COLOR_ORANGE, font=FONT_SMALL)
    draw.text((bp4[0] + 8, bp4[1] - 8), "4 (Exhaust)", fill=COLOR_RED, font=FONT_SMALL)

    # 4. Right Column: Cockpit Telemetry HUD (Width 440px)
    t_x0 = WIDTH - 470
    t_x1 = WIDTH - 40
    t_y0 = 100
    t_y1 = 990
    draw.rounded_rectangle([t_x0, t_y0, t_x1, t_y1], radius=8, fill=PANEL_BG, outline=PANEL_BORDER, width=1)

    draw.text((t_x0 + 20, t_y0 + 16), "COCKPIT FLIGHT DECK TELEMETRY", fill=TEXT_MUTED, font=FONT_SUBTITLE)
    draw.text((t_x0 + 20, t_y0 + 42), "FADEC Dual-Channel Engine Diagnostics", fill=COLOR_CYAN, font=FONT_SMALL)

    # Dual Spool N1 & N2 RPM% Gauges
    gy = t_y0 + 80
    draw.text((t_x0 + 24, gy), "N1 LOW-PRESSURE SPOOL (FAN/LPT):", fill=TEXT_MUTED, font=FONT_SMALL)
    draw.text((t_x1 - 130, gy - 4), f"{state['n1_pct']:5.1f}%", fill=COLOR_CYAN, font=FONT_MONO_LARGE)
    bar_w = t_x1 - t_x0 - 48
    draw.rounded_rectangle([t_x0 + 24, gy + 32, t_x1 - 24, gy + 52], radius=4, fill="#080c14")
    n1_fill = max(6, int(bar_w * (state["n1_pct"] / 105.0)))
    draw.rounded_rectangle([t_x0 + 24, gy + 32, t_x0 + 24 + n1_fill, gy + 52], radius=3, fill=COLOR_CYAN)

    gy += 75
    draw.text((t_x0 + 24, gy), "N2 HIGH-PRESSURE SPOOL (HPC/HPT):", fill=TEXT_MUTED, font=FONT_SMALL)
    draw.text((t_x1 - 130, gy - 4), f"{state['n2_pct']:5.1f}%", fill=COLOR_AMBER, font=FONT_MONO_LARGE)
    draw.rounded_rectangle([t_x0 + 24, gy + 32, t_x1 - 24, gy + 52], radius=4, fill="#080c14")
    n2_fill = max(6, int(bar_w * (state["n2_pct"] / 105.0)))
    draw.rounded_rectangle([t_x0 + 24, gy + 32, t_x0 + 24 + n2_fill, gy + 52], radius=3, fill=COLOR_AMBER)

    gy += 75
    draw.text((t_x0 + 24, gy), "NET PROPULSIVE THRUST:", fill=TEXT_MUTED, font=FONT_SMALL)
    draw.text((t_x0 + 24, gy + 22), f"{state['thrust_lbf']:,} lbf", fill=TEXT_WHITE, font=FONT_MONO_LARGE)
    thrust_kn = state["thrust_lbf"] * 0.00444822
    draw.text((t_x1 - 130, gy + 26), f"{thrust_kn:4.0f} kN", fill=COLOR_GREEN, font=FONT_MONO_MED)

    gy += 80
    draw.text((t_x0 + 24, gy), "EGT (EXHAUST GAS TEMPERATURE):", fill=TEXT_MUTED, font=FONT_SMALL)
    draw.text((t_x1 - 130, gy - 4), f"{state['egt']:3d} °C", fill=COLOR_ORANGE, font=FONT_MONO_LARGE)
    draw.rounded_rectangle([t_x0 + 24, gy + 32, t_x1 - 24, gy + 52], radius=4, fill="#080c14")
    egt_fill = max(6, int(bar_w * (state["egt"] / 1000.0)))
    draw.rounded_rectangle([t_x0 + 24, gy + 32, t_x0 + 24 + egt_fill, gy + 52], radius=3, fill=COLOR_ORANGE)

    gy += 75
    draw.text((t_x0 + 24, gy), "OVERALL PRESSURE RATIO (OPR):", fill=TEXT_MUTED, font=FONT_SMALL)
    draw.text((t_x0 + 24, gy + 22), f"{state['opr']:4.1f} : 1", fill=TEXT_WHITE, font=FONT_MONO_LARGE)

    gy += 75
    draw.text((t_x0 + 24, gy), "BYPASS AIR RATIO:", fill=TEXT_MUTED, font=FONT_SMALL)
    draw.text((t_x0 + 24, gy + 22), "10.2 : 1 (85% COLD BYPASS)", fill=COLOR_CYAN, font=FONT_BADGE)

    gy += 70
    draw.text((t_x0 + 24, gy), "ENGINE STATUS:", fill=TEXT_MUTED, font=FONT_SMALL)
    status_label = "TAKEOFF / TOGA (MAX THRUST)" if state["n1_pct"] > 95 else ("CONTINUOUS CLIMB" if state["n1_pct"] > 70 else "FLIGHT IDLE")
    status_color = COLOR_GREEN if state["n1_pct"] > 95 else (COLOR_CYAN if state["n1_pct"] > 70 else COLOR_AMBER)
    draw.text((t_x0 + 24, gy + 22), status_label, fill=status_color, font=FONT_BADGE)

    # 5. Bottom 60-Second Timeline Bar
    bar_y0 = HEIGHT - 64
    bar_y1 = HEIGHT - 20
    draw.rectangle([0, bar_y0, WIDTH, HEIGHT], fill="#050812", outline=PANEL_BORDER, width=1)

    prog_total = sec / DURATION_SEC
    timeline_w = WIDTH - 80
    tl_x0 = 40
    draw.rounded_rectangle([tl_x0, bar_y0 + 16, tl_x0 + timeline_w, bar_y1], radius=4, fill="#0b1122")
    fill_len = max(6, int(timeline_w * prog_total))
    draw.rounded_rectangle([tl_x0, bar_y0 + 16, tl_x0 + fill_len, bar_y1], radius=3, fill=color)

    # Markers for the 6 stations
    stations = [(0, "INLET & FAN"), (10, "COMPRESSION (HPC)"), (22, "ANNULAR COMBUSTOR"), (34, "TURBINE EXPANSION"), (46, "EXHAUST JET"), (55, "TOGA 70,000 LBF")]
    for s_mark, label in stations:
        mx = tl_x0 + int((s_mark / 60.0) * timeline_w)
        draw.line([(mx, bar_y0 + 8), (mx, bar_y1)], fill=PANEL_BORDER, width=2)
        draw.text((mx + 6, bar_y0 + 2), f"{s_mark}s · {label}", fill=TEXT_DIM, font=FONT_SMALL)


def generate_jet_audio(wav_path):
    """
    Synthesizes authentic procedural aviation jet engine sound across 60 seconds:
    - Low-frequency bypass airflow rumble
    - Distinct dual-tone turbine whines:
      * N1 Fan whine (280 Hz to 650 Hz)
      * N2 High-Pressure Compressor whine (950 Hz to 2400 Hz)
    - High-velocity exhaust shear blast roar
    - Seamlessly ramping up as throttle increases to TOGA takeoff!
    """
    num_samples = AUDIO_RATE * DURATION_SEC
    stereo = np.zeros((num_samples, 2), dtype=np.float32)
    t = np.arange(num_samples) / AUDIO_RATE

    # Helper to calculate throttle percentage across time
    # 0s - 10s: 25% -> 40%
    # 10s - 22s: 40% -> 60%
    # 22s - 34s: 60% -> 75%
    # 34s - 46s: 75% -> 85%
    # 46s - 55s: 85% -> 95%
    # 55s - 60s: 95% -> 100%
    t_curve = np.interp(t, [0, 10, 22, 34, 46, 55, 60], [0.25, 0.40, 0.60, 0.75, 0.85, 0.95, 1.0])

    # 1. N1 Fan Whine (sine wave modulated with harmonics)
    n1_freq = 260.0 + t_curve * 420.0
    phase_n1 = np.cumsum(2 * np.pi * n1_freq / AUDIO_RATE)
    n1_sound = 0.09 * np.sin(phase_n1) + 0.03 * np.sin(phase_n1 * 2.01)

    # 2. N2 Compressor High Turbine Whine
    n2_freq = 900.0 + t_curve * 1400.0
    phase_n2 = np.cumsum(2 * np.pi * n2_freq / AUDIO_RATE)
    n2_sound = 0.05 * np.sin(phase_n2) + 0.02 * np.sin(phase_n2 * 3.0)

    # 3. Jet Blast Roar (Filtered White Noise)
    rng = np.random.default_rng(42)
    raw_noise = rng.uniform(-1.0, 1.0, num_samples)
    # Fast running average filter to simulate low-pass acoustic cavity
    window_size = 32
    filtered_noise = np.convolve(raw_noise, np.ones(window_size) / window_size, mode="same")
    roar_sound = (0.08 + t_curve * 0.28) * filtered_noise

    # Combine into stereo mix
    stereo[:, 0] = n1_sound * 0.9 + n2_sound * 0.8 + roar_sound * 1.0
    stereo[:, 1] = n1_sound * 0.8 + n2_sound * 0.9 + roar_sound * 1.0

    # Master limiter
    peak = np.max(np.abs(stereo))
    if peak > 0.95:
        stereo = stereo * (0.95 / peak)

    # Save 16-bit WAV
    stereo_int16 = (stereo * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(AUDIO_RATE)
        wf.writeframes(stereo_int16.tobytes())
    print(f"Generated procedural jet audio: {wav_path}")


def main():
    print(f"===========================================================")
    print(f" Rendering 60-Second Jet Engine Explainer Video ({TOTAL_FRAMES} frames @ {FPS} fps)")
    print(f" Target resolution: {WIDTH}x{HEIGHT}")
    print(f" Output MP4: {OUT_MP4}")
    print(f"===========================================================")

    # 1. Generate audio track
    temp_wav = Path(tempfile.gettempdir()) / "jet_60s_audio.wav"
    generate_jet_audio(temp_wav)

    # 2. Launch ffmpeg pipe
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",               # video from stdin
        "-i", str(temp_wav),     # audio from wav
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(OUT_MP4)
    ]

    print("Starting ffmpeg subprocess...", flush=True)
    ffmpeg_log = open(tempfile.gettempdir() + "/ffmpeg_jet.log", "w")
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ffmpeg_log)

    engine_cx = 1040
    engine_cy = 500

    print("Streaming rendered frames to ffmpeg...", flush=True)
    for frame_idx in range(TOTAL_FRAMES):
        state = get_jet_state(frame_idx)

        img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
        draw = ImageDraw.Draw(img)

        # Draw cutaway turbofan engine
        draw_turbofan_diagram(draw, engine_cx, engine_cy, state)

        # Draw HUD, Brayton cycle diagram, and cockpit telemetry
        draw_jet_hud(draw, state)

        # Pipe raw RGB bytes into ffmpeg
        proc.stdin.write(img.tobytes())

        if frame_idx % 150 == 0 or frame_idx == TOTAL_FRAMES - 1:
            pct = (frame_idx / TOTAL_FRAMES) * 100.0
            print(f"  Frame {frame_idx:4d}/{TOTAL_FRAMES} ({pct:5.1f}%) | Time: {state['sec']:4.1f}s | {state['active_phase']:15s} | N1: {state['n1_pct']:4.1f}% | Thrust: {state['thrust_lbf']:,} lbf", flush=True)

    proc.stdin.close()
    proc.wait()
    ffmpeg_log.close()

    if temp_wav.exists():
        temp_wav.unlink()

    file_size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"\nSUCCESS! 60-second jet engine video rendered successfully!")
    print(f"File: {OUT_MP4} ({file_size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
