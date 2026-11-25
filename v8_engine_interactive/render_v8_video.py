"""
render_v8_video.py
Renders a 60-second Full HD (1920x1080 @ 30 fps) documentary explainer video
of How a 90-degree Crossplane V8 Car Engine Works, featuring:
- 90-degree V-Block geometry (Left Bank -45 deg, Right Bank +45 deg)
- 4-throw Crossplane Crankshaft (0 deg, 90 deg, 270 deg, 180 deg)
- Legendary 1-8-4-3-6-5-7-2 firing order (one power stroke every 90 deg!)
- 8-cylinder live telemetry matrix and thermodynamic curves
- Deep procedural crossplane V8 rumble audio track (48 kHz stereo)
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
OUT_MP4 = OUT_DIR / "v8_engine_works_60s.mp4"

# Color Palette
BG_COLOR = "#070a12"
PANEL_BG = "#0f1626"
PANEL_BORDER = "#1e2a42"
TEXT_WHITE = "#f8fafc"
TEXT_MUTED = "#94a3b8"
TEXT_DIM = "#475569"

COLOR_CYAN = "#38bdf8"
COLOR_AMBER = "#fbbf24"
COLOR_ORANGE = "#f97316"
COLOR_RED = "#ef4444"
COLOR_GREEN = "#10b981"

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

# V8 Engine Specs:
# 90-degree V-angle (Bank 1 Left at -45 deg, Bank 2 Right at +45 deg)
# Crossplane crank throws at 0 deg, 90 deg, 270 deg, 180 deg
# Firing order: 1 - 8 - 4 - 3 - 6 - 5 - 7 - 2
CYLINDERS = [
    {"id": 1, "name": "Cyl 1", "bank": "L", "bank_dir": -1, "throw": 0, "fire_deg": 0},
    {"id": 2, "name": "Cyl 2", "bank": "R", "bank_dir": 1,  "throw": 0, "fire_deg": 630},
    {"id": 3, "name": "Cyl 3", "bank": "L", "bank_dir": -1, "throw": 1, "fire_deg": 270},
    {"id": 4, "name": "Cyl 4", "bank": "R", "bank_dir": 1,  "throw": 1, "fire_deg": 180},
    {"id": 5, "name": "Cyl 5", "bank": "L", "bank_dir": -1, "throw": 2, "fire_deg": 450},
    {"id": 6, "name": "Cyl 6", "bank": "R", "bank_dir": 1,  "throw": 2, "fire_deg": 360},
    {"id": 7, "name": "Cyl 7", "bank": "L", "bank_dir": -1, "throw": 3, "fire_deg": 540},
    {"id": 8, "name": "Cyl 8", "bank": "R", "bank_dir": 1,  "throw": 3, "fire_deg": 90},
]

THROWS_OFFSET = [0.0, 90.0, 270.0, 180.0]


def get_v8_state(frame_idx):
    sec = frame_idx / FPS

    # 60-Second Narrative Architecture
    if frame_idx < 240:
        # 0s - 8s: Architecture & V8 Principle
        phase_title = "V8 ARCHITECTURE: 90° V-BLOCK & CROSSPLANE CRANK"
        sub = "Two banks of four cylinders inclined at 90 degrees with a crossplane crankshaft"
        theta = (frame_idx / 240.0) * 45.0
        rpm = 800
        desc = [
            "• 90° V-Configuration: Optimal balance for secondary rotating couples.",
            "• Crossplane Crankshaft: 4 throws positioned at 90° intervals in two planes.",
            "• Two Connecting Rods share each crankpin journal (side-by-side split caps).",
            "• Firing Interval: Exactly 90° between power strokes (720° / 8 = 90°).",
            "• Result: Zero torque dead-bands, delivering effortless, continuous thrust.",
        ]
        active_phase = "ARCH"

    elif frame_idx < 600:
        # 8s - 20s: Firing Order Demonstration (1-8-4-3-6-5-7-2)
        phase_title = "THE CROSSPLANE FIRING ORDER: 1 - 8 - 4 - 3 - 6 - 5 - 7 - 2"
        sub = "One cylinder reaches power stroke every 90° of crankshaft rotation"
        prog = (frame_idx - 240) / 360.0
        theta = prog * 720.0
        rpm = 1200
        desc = [
            "• Every 90° rotation triggers the next cylinder's spark ignition:",
            "  1(L) → 8(R) → 4(R) → 3(L) → 6(R) → 5(L) → 7(L) → 2(R).",
            "• The Left-Right bank alternation (L-R-R-L-R-L-L-R) produces the iconic",
            "  syncopated 'V8 burble' exhaust note celebrated in American and European muscle.",
            "• Overlap: As one cylinder completes its expansion, the next is already firing.",
        ]
        active_phase = "FIRING"

    elif frame_idx < 960:
        # 20s - 32s: Left Bank Intake & Compression Sync
        phase_title = "CYLINDER INTERLOCK: SIMULTANEOUS 4-STROKE HARMONY"
        sub = "At any given instant, all four thermodynamic strokes are active across the banks"
        prog = (frame_idx - 600) / 360.0
        theta = 720.0 + prog * 720.0
        rpm = 1800
        desc = [
            "• While Cylinder 1 is firing on its Power stroke (0°–180°),",
            "• Cylinder 8 is compressing its fuel-air charge to 16 bar,",
            "• Cylinder 4 is drawing in fresh atomized charge on Intake,",
            "• and Cylinder 3 is sweeping out burned gases on Exhaust.",
            "• The engine is a perpetual symphony of mechanical counter-balance.",
        ]
        active_phase = "HARMONY"

    elif frame_idx < 1380:
        # 32s - 46s: High Performance & Thermal Expansion (Combustion Force)
        phase_title = "POWER STROKE OVERLAP: 58 BAR PEAK EXPANSION"
        sub = "Isochoric spark combustion generating massive crankshaft driving torque"
        prog = (frame_idx - 960) / 420.0
        theta = 1440.0 + prog * 720.0 * 2.0
        rpm = 2800 + int(prog * 1200)
        desc = [
            "• 25 kV electric spark discharges at 5° before Top Dead Center.",
            "• Turbulent deflagration wave flashes across the pent-roof combustion chamber.",
            "• Peak chamber pressure reaches 58.0 bar, exerting ~4,500 kg of thrust on the piston.",
            "• Staggered power strokes ensure uninterrupted torque delivery to the flywheel.",
            "• Crossplane counterweights neutralize all primary and secondary shaking forces.",
        ]
        active_phase = "POWER"

    else:
        # 46s - 60s: Full RPM Redline & Continuous Operation
        phase_title = "CONTINUOUS HIGH-OUTPUT V8 OPERATION"
        sub = "Cruising to redline performance: 6,500 RPM full throttle execution"
        prog = (frame_idx - 1380) / 420.0
        theta = 2880.0 + prog * 720.0 * 6.0
        rpm = 4000 + int(prog * 2500)
        desc = [
            "• At 6,000 RPM, the crankshaft turns 100 times per second.",
            "• 400 combustion explosions occur every second across the 8 cylinders.",
            "• Each piston changes direction 200 times per second, experiencing 3,000G acceleration.",
            "• Tubular tuned exhaust headers merge exhaust pulses to scavenge cylinder exhaust.",
            "• The V8 architecture represents the pinnacle of internal combustion balance and power.",
        ]
        active_phase = "REDLINE"

    return {
        "sec": sec,
        "frame_idx": frame_idx,
        "phase_title": phase_title,
        "sub": sub,
        "theta": theta % 720.0,
        "rpm": rpm,
        "desc": desc,
        "active_phase": active_phase,
    }


def calculate_cyl_state(cyl, theta):
    """
    Computes kinematics and stroke for a specific cylinder.
    """
    # Throw crank angle
    t_angle = (theta + THROWS_OFFSET[cyl["throw"]]) % 360.0
    t_rad = math.radians(t_angle)

    R = 36.0  # Crank radius
    L = 110.0 # Rod length

    # Crankpin position in 2D engine transverse plane
    pin_x = R * math.sin(t_rad)
    pin_y = R * math.cos(t_rad)

    # Bank direction unit vector (at +/- 45 deg)
    bank_rad = cyl["bank_dir"] * (math.pi / 4.0)
    bank_ux = math.sin(bank_rad)
    bank_uy = math.cos(bank_rad)

    # Slider-crank along bank axis
    proj = pin_x * bank_ux + pin_y * bank_uy
    perp_sq = (pin_x * pin_x + pin_y * pin_y) - proj * proj
    rod_sq = L * L - perp_sq
    rod_proj = math.sqrt(max(0.0, rod_sq))
    piston_dist = proj + rod_proj  # distance from crank center along bank axis

    # 4-stroke cycle angle (0..720)
    cycle_ang = (((theta - cyl["fire_deg"]) % 720.0) + 720.0) % 720.0

    if cycle_ang < 180:
        stroke = "POWER"
        color = COLOR_ORANGE
        if cycle_ang < 90:
            flame = max(0.0, 1.0 - (cycle_ang / 90.0))
            pressure = 58.0 * (1.0 - 0.7 * (cycle_ang / 90.0))
        else:
            flame = 0.0
            pressure = 17.0 * (1.0 - (cycle_ang - 90.0) / 90.0)
    elif cycle_ang < 360:
        stroke = "EXHAUST"
        color = COLOR_RED
        flame = 0.0
        pressure = 1.2
    elif cycle_ang < 540:
        stroke = "INTAKE"
        color = COLOR_CYAN
        flame = 0.0
        pressure = 0.95
    else:
        stroke = "COMPRESS"
        color = COLOR_AMBER
        flame = 0.0
        prog = (cycle_ang - 540.0) / 180.0
        pressure = 1.0 + 15.5 * math.pow(prog, 2.5)

    return {
        "id": cyl["id"],
        "name": cyl["name"],
        "bank": cyl["bank"],
        "piston_dist": piston_dist,
        "stroke": stroke,
        "color": color,
        "flame": flame,
        "pressure": pressure,
        "cycle_ang": cycle_ang,
        "is_firing": (stroke == "POWER" and cycle_ang < 90),
    }


def draw_v8_cross_section(draw, cx, cy, state):
    """
    Renders the front cutaway view of the 90-degree V8 engine:
    - 90° V-Block (Left Bank at -45°, Right Bank at +45°)
    - Crossplane crankshaft and counterweights
    - Connecting rods and pistons reciprocating in both banks
    - Firing flame bursts and valves
    """
    R = 48.0
    L = 145.0
    bore_r = 38.0
    piston_h = 36.0

    theta = state["theta"]
    theta_rad = math.radians(theta)

    # 1. Engine Block Cast Outer Housing (V-Shape)
    v_angle = math.pi / 4.0  # 45 deg

    # Draw outer V-engine block casting
    block_poly = [
        (cx - 260, cy - 140),  # Left Bank Top Deck
        (cx - 160, cy - 240),
        (cx - 30,  cy - 110),  # V-Valley
        (cx + 30,  cy - 110),
        (cx + 160, cy - 240),  # Right Bank Top Deck
        (cx + 260, cy - 140),
        (cx + 130, cy + 90),   # Skirt
        (cx + 70,  cy + 170),  # Oil Sump
        (cx - 70,  cy + 170),
        (cx - 130, cy + 90),
    ]
    draw.polygon(block_poly, fill="#131a29", outline="#253552", width=3)

    # Valley cover & camshaft tunnel
    draw.ellipse([cx - 22, cy - 80, cx + 22, cy - 36], fill="#1c253b", outline="#3b4d75", width=2)
    # Camshaft sprocket
    draw.circle([cx, cy - 58], radius=16, fill="#475569", outline="#94a3b8", width=1)

    # 2. Both Cylinder Banks (Left Bank: -45°, Right Bank: +45°)
    for bank_dir in (-1, 1):
        angle = bank_dir * v_angle
        ux = math.sin(angle)
        uy = -math.cos(angle)
        px = -uy
        py = ux

        # Cylinder bore tube
        b_len = 170
        b_start = 60
        b_end = b_start + b_len

        b1 = (cx + ux * b_start - px * bore_r, cy + uy * b_start - py * bore_r)
        b2 = (cx + ux * b_end   - px * bore_r, cy + uy * b_end   - py * bore_r)
        b3 = (cx + ux * b_end   + px * bore_r, cy + uy * b_end   + py * bore_r)
        b4 = (cx + ux * b_start + px * bore_r, cy + uy * b_start + py * bore_r)

        draw.polygon([b1, b2, b3, b4], fill="#080c14", outline="#334155", width=2)

        # Cross-hatch hone lines in bore
        for s in range(b_start + 15, b_end - 15, 24):
            p_mid = (cx + ux * s, cy + uy * s)
            draw.line([(p_mid[0] - px * (bore_r - 4), p_mid[1] - py * (bore_r - 4)),
                       (p_mid[0] + px * (bore_r - 4), p_mid[1] + py * (bore_r - 4))], fill="#151e2e", width=1)

        # Cylinder Head Deck & Dual Poppet Valves on Deck
        deck_pos = (cx + ux * (b_end + 18), cy + uy * (b_end + 18))
        draw.line([(deck_pos[0] - px * 46, deck_pos[1] - py * 46),
                   (deck_pos[0] + px * 46, deck_pos[1] + py * 46)], fill="#64748b", width=8)

        # Spark Plug on top
        sp_tip = (cx + ux * (b_end + 2), cy + uy * (b_end + 2))
        sp_top = (cx + ux * (b_end + 45), cy + uy * (b_end + 45))
        draw.line([sp_tip, sp_top], fill="#f8fafc", width=6)
        draw.line([sp_top, (sp_top[0] + bank_dir * 30, sp_top[1] - 25)], fill="#ef4444", width=3)

    # 3. Central Crankshaft & Main Journal
    draw.circle([cx, cy], radius=38, fill="#1e293b", outline="#64748b", width=3)
    draw.circle([cx, cy], radius=16, fill="#0b0f19", outline="#94a3b8", width=1)

    # Crossplane Counterweights (Rotating)
    cw_angle = theta_rad + math.pi
    cw_x = cx + 64 * math.sin(cw_angle)
    cw_y = cy - 64 * math.cos(cw_angle)
    c_perp_x = -math.cos(cw_angle) * 48
    c_perp_y = -math.sin(cw_angle) * 48
    cw_poly = [
        (cx + c_perp_x * 0.4, cy + c_perp_y * 0.4),
        (cw_x + c_perp_x, cw_y + c_perp_y),
        (cw_x - c_perp_x, cw_y - c_perp_y),
        (cx - c_perp_x * 0.4, cy - c_perp_y * 0.4),
    ]
    draw.polygon(cw_poly, fill="#475569", outline="#94a3b8")
    draw.circle([cw_x, cw_y], radius=10, fill="#1e293b", outline="#64748b")

    # 4. Connecting Rods & Pistons for Front Pair (Cyl 1 Left, Cyl 2 Right)
    # Throw 0 Crankpin
    pin_x = cx + R * math.sin(theta_rad)
    pin_y = cy - R * math.cos(theta_rad)
    draw.circle([pin_x, pin_y], radius=16, fill="#cbd5e1", outline="#f8fafc", width=2)
    draw.circle([pin_x, pin_y], radius=4, fill="#0f172a")

    # Draw both bank pistons connected to this crankpin
    for cyl_data in (CYLINDERS[0], CYLINDERS[1]):
        res = calculate_cyl_state(cyl_data, theta)
        bank_dir = cyl_data["bank_dir"]
        angle = bank_dir * v_angle
        ux = math.sin(angle)
        uy = -math.cos(angle)
        px = -uy
        py = ux

        # Wristpin position
        dist = res["piston_dist"] * 1.05
        wp_x = cx + ux * dist
        wp_y = cy + uy * dist

        # Connecting Rod
        r_dx = wp_x - pin_x
        r_dy = wp_y - pin_y
        r_len = math.hypot(r_dx, r_dy) or 1
        r_nx = -r_dy / r_len
        r_ny = r_dx / r_len

        rod_poly = [
            (pin_x - r_nx * 14, pin_y - r_ny * 14),
            (pin_x + r_nx * 14, pin_y + r_ny * 14),
            (wp_x + r_nx * 9,   wp_y + r_ny * 9),
            (wp_x - r_nx * 9,   wp_y - r_ny * 9),
        ]
        draw.polygon(rod_poly, fill="#64748b", outline="#cbd5e1", width=2)
        draw.circle([pin_x, pin_y], radius=11, fill="#94a3b8")

        # Piston Body
        pw = bore_r - 2.5
        ph = piston_h
        crown_center = (wp_x + ux * 18, wp_y + uy * 18)
        skirt_center = (wp_x - ux * 18, wp_y - uy * 18)

        p_poly = [
            (crown_center[0] - px * pw, crown_center[1] - py * pw),
            (crown_center[0] + px * pw, crown_center[1] + py * pw),
            (skirt_center[0] + px * pw, skirt_center[1] + py * pw),
            (skirt_center[0] - px * pw, skirt_center[1] - py * pw),
        ]
        draw.polygon(p_poly, fill="#94a3b8", outline="#f8fafc", width=2)

        # Three Piston Rings
        for r_off in (4, 9, 14):
            rp = (crown_center[0] - ux * r_off, crown_center[1] - uy * r_off)
            draw.line([(rp[0] - px * pw, rp[1] - py * pw),
                       (rp[0] + px * pw, rp[1] + py * pw)], fill="#38bdf8" if r_off == 4 else "#f8fafc", width=2)

        # Wristpin
        draw.circle([wp_x, wp_y], radius=8, fill="#cbd5e1", outline="#f8fafc", width=1)

        # Combustion Chamber Flame burst / Gas tint
        if res["is_firing"]:
            # Fireball explosion!
            fi = res["flame"]
            f_center = (cx + ux * (dist + 35), cy + uy * (dist + 35))
            draw.circle([f_center[0], f_center[1]], radius=int(28 * fi + 10), fill="#f97316")
            draw.circle([f_center[0], f_center[1]], radius=int(16 * fi + 6), fill="#fef08a")
            # Spark discharge
            sp_pos = (cx + ux * 230, cy + uy * 230)
            draw.line([sp_pos, f_center], fill="#ffffff", width=3)
            draw.circle([sp_pos[0], sp_pos[1]], radius=12, outline="#38bdf8", width=2)
        elif res["stroke"] == "INTAKE":
            # Cyan intake vapor
            f_center = (cx + ux * (dist + 30), cy + uy * (dist + 30))
            draw.circle([f_center[0], f_center[1]], radius=20, fill="#132a42")
        elif res["stroke"] == "EXHAUST":
            # Amber exhaust smoke
            f_center = (cx + ux * (dist + 30), cy + uy * (dist + 30))
            draw.circle([f_center[0], f_center[1]], radius=20, fill="#2f1717")


def draw_v8_hud(draw, state):
    sec = state["sec"]
    theta = state["theta"]
    color = COLOR_ORANGE if state["active_phase"] == "POWER" else (COLOR_CYAN if state["active_phase"] == "FIRING" else COLOR_GREEN)

    # 1. Top Header Bar
    draw.rectangle([0, 0, WIDTH, 80], fill=PANEL_BG, outline=PANEL_BORDER, width=1)
    draw.text((40, 14), "V8 90° CROSSPLANE ENGINE", fill=TEXT_MUTED, font=FONT_SUBTITLE)
    draw.text((360, 12), state["phase_title"], fill=color, font=FONT_TITLE)

    time_str = f"{int(sec // 60):02d}:{int(sec % 60):02d}.{int((sec * 10) % 10)} / 01:00.0"
    draw.rounded_rectangle([WIDTH - 290, 16, WIDTH - 40, 62], radius=6, fill="#0a0e1a", outline=PANEL_BORDER, width=1)
    draw.text((WIDTH - 272, 23), time_str, fill=TEXT_WHITE, font=FONT_MONO_MED)

    # 2. Left Column: Educational Cards & Descriptions (Width 520px)
    c_x0, c_y0 = 40, 100
    c_x1, c_y1 = 560, 640
    draw.rounded_rectangle([c_x0, c_y0, c_x1, c_y1], radius=8, fill=PANEL_BG, outline=PANEL_BORDER, width=1)

    # Badge
    draw.rounded_rectangle([c_x0 + 18, c_y0 + 18, c_x1 - 18, c_y0 + 64], radius=6, fill="#090d17", outline=color, width=2)
    draw.text((c_x0 + 30, c_y0 + 26), state["active_phase"] + " STAGE", fill=color, font=FONT_BADGE)

    draw.text((c_x0 + 20, c_y0 + 82), state["sub"], fill=TEXT_WHITE, font=FONT_BODY)

    y_pos = c_y0 + 130
    for line in state["desc"]:
        draw.text((c_x0 + 20, y_pos), line, fill=TEXT_MUTED, font=FONT_SMALL)
        y_pos += 34

    # 3. Left Bottom: 8-Cylinder Activity Grid
    m_x0, m_y0 = 40, 660
    m_x1, m_y1 = 560, 990
    draw.rounded_rectangle([m_x0, m_y0, m_x1, m_y1], radius=8, fill=PANEL_BG, outline=PANEL_BORDER, width=1)
    draw.text((m_x0 + 20, m_y0 + 14), "8-CYLINDER SIMULTANEOUS STROKE MATRIX", fill=TEXT_WHITE, font=FONT_SMALL)

    # Draw 8 cylinder cards
    for idx, cyl in enumerate(CYLINDERS):
        res = calculate_cyl_state(cyl, theta)
        row = idx // 2
        col = idx % 2
        card_w = (m_x1 - m_x0 - 48) // 2
        card_h = 60
        k_x = m_x0 + 18 + col * (card_w + 12)
        k_y = m_y0 + 44 + row * (card_h + 8)

        card_bg = "#251206" if res["is_firing"] else "#080c14"
        card_border = res["color"] if res["is_firing"] else PANEL_BORDER
        draw.rounded_rectangle([k_x, k_y, k_x + card_w, k_y + card_h], radius=6, fill=card_bg, outline=card_border, width=2 if res["is_firing"] else 1)

        draw.text((k_x + 10, k_y + 8), f"{cyl['name']} ({cyl['bank']})", fill=TEXT_WHITE, font=FONT_BODY)
        draw.text((k_x + 10, k_y + 32), res["stroke"], fill=res["color"], font=FONT_BADGE)
        draw.text((k_x + card_w - 65, k_y + 12), f"{res['pressure']:4.1f}b", fill=TEXT_MUTED, font=FONT_MONO_MED)

    # 4. Right Column: Telemetry & Firing Sequence (Width 440px)
    t_x0 = WIDTH - 470
    t_x1 = WIDTH - 40
    t_y0 = 100
    t_y1 = 990
    draw.rounded_rectangle([t_x0, t_y0, t_x1, t_y1], radius=8, fill=PANEL_BG, outline=PANEL_BORDER, width=1)

    draw.text((t_x0 + 20, t_y0 + 16), "V8 FIRING ORDER TRACKER", fill=TEXT_MUTED, font=FONT_SUBTITLE)
    draw.text((t_x0 + 20, t_y0 + 42), "Every 90° Crank Rotation: 1-8-4-3-6-5-7-2", fill=COLOR_CYAN, font=FONT_SMALL)

    # Firing Order Sequence Nodes (8 nodes in a circle or row)
    order_seq = [1, 8, 4, 3, 6, 5, 7, 2]
    # Active firing cylinder
    active_firing_cyl = 1
    for c in CYLINDERS:
        if calculate_cyl_state(c, theta)["is_firing"]:
            active_firing_cyl = c["id"]
            break

    node_w = (t_x1 - t_x0 - 40) // 8
    for n_idx, c_id in enumerate(order_seq):
        nx = t_x0 + 20 + n_idx * node_w
        ny = t_y0 + 80
        is_node_active = (c_id == active_firing_cyl)
        n_bg = COLOR_ORANGE if is_node_active else "#090d17"
        draw.rounded_rectangle([nx, ny, nx + node_w - 4, ny + 46], radius=4,
                               fill=n_bg, outline=COLOR_ORANGE if is_node_active else PANEL_BORDER, width=2 if is_node_active else 1)
        draw.text((nx + 10, ny + 10), str(c_id), fill="#070a12" if is_node_active else TEXT_WHITE, font=FONT_MONO_MED)

    # Telemetry Numbers & Gauges
    # Crank Angle Dial
    dial_cx = t_x0 + 215
    dial_cy = t_y0 + 250
    dial_r = 75
    draw.circle([dial_cx, dial_cy], radius=dial_r, fill="#080c14", outline=PANEL_BORDER, width=2)
    for deg in range(0, 720, 90):
        a = math.radians(deg / 2.0 - 90)
        x1 = dial_cx + (dial_r - 12) * math.cos(a)
        y1 = dial_cy + (dial_r - 12) * math.sin(a)
        x2 = dial_cx + dial_r * math.cos(a)
        y2 = dial_cy + dial_r * math.sin(a)
        draw.line([(x1, y1), (x2, y2)], fill=COLOR_CYAN if deg % 180 == 0 else TEXT_DIM, width=2)

    needle_a = math.radians(theta / 2.0 - 90)
    nx = dial_cx + (dial_r - 8) * math.cos(needle_a)
    ny = dial_cy + (dial_r - 8) * math.sin(needle_a)
    draw.line([(dial_cx, dial_cy), (nx, ny)], fill=COLOR_ORANGE, width=3)
    draw.circle([dial_cx, dial_cy], radius=6, fill="#ffffff")

    draw.text((dial_cx - 65, dial_cy + 90), f"CRANK: {theta:5.1f}°", fill=TEXT_WHITE, font=FONT_MONO_MED)

    # Engine Speed & Power Output
    gy = t_y0 + 400
    draw.text((t_x0 + 24, gy), "ENGINE SPEED (RPM):", fill=TEXT_MUTED, font=FONT_SMALL)
    draw.text((t_x0 + 24, gy + 24), f"{state['rpm']:4d} RPM", fill=TEXT_WHITE, font=FONT_MONO_LARGE)

    # Torque bar (Continuous delivery)
    gy += 85
    draw.text((t_x0 + 24, gy), "TORQUE OUTPUT (NM) - ZERO DEAD-BANDS:", fill=TEXT_MUTED, font=FONT_SMALL)
    est_torque = 520.0 + 80.0 * math.sin(math.radians(theta * 4))  # 4 pulses per rev = 8 per cycle!
    draw.text((t_x1 - 140, gy - 4), f"{est_torque:4.0f} Nm", fill=COLOR_ORANGE, font=FONT_MONO_MED)
    bar_w = t_x1 - t_x0 - 48
    draw.rounded_rectangle([t_x0 + 24, gy + 28, t_x1 - 24, gy + 48], radius=4, fill="#080c14")
    t_fill = max(6, int(bar_w * (est_torque / 700.0)))
    draw.rounded_rectangle([t_x0 + 24, gy + 28, t_x0 + 24 + t_fill, gy + 48], radius=3, fill=COLOR_ORANGE)

    # Horsepower
    gy += 75
    est_hp = (est_torque * state["rpm"]) / 7127.0
    draw.text((t_x0 + 24, gy), "BRAKE HORSEPOWER (BHP):", fill=TEXT_MUTED, font=FONT_SMALL)
    draw.text((t_x0 + 24, gy + 24), f"{est_hp:4.0f} BHP", fill=COLOR_GREEN, font=FONT_MONO_LARGE)

    # Bank Balance
    gy += 80
    draw.text((t_x0 + 24, gy), "CROSSPLANE BALANCE STATUS:", fill=TEXT_MUTED, font=FONT_SMALL)
    draw.text((t_x0 + 24, gy + 24), "100% PRIMARY/SECONDARY HARMONIC DAMPED", fill=COLOR_CYAN, font=FONT_BADGE)

    # 5. Bottom 60-Second Timeline Bar
    bar_y0 = HEIGHT - 64
    bar_y1 = HEIGHT - 20
    draw.rectangle([0, bar_y0, WIDTH, HEIGHT], fill="#050810", outline=PANEL_BORDER, width=1)

    prog_total = sec / DURATION_SEC
    timeline_w = WIDTH - 80
    tl_x0 = 40
    draw.rounded_rectangle([tl_x0, bar_y0 + 16, tl_x0 + timeline_w, bar_y1], radius=4, fill="#0c1220")
    fill_len = max(6, int(timeline_w * prog_total))
    draw.rounded_rectangle([tl_x0, bar_y0 + 16, tl_x0 + fill_len, bar_y1], radius=3, fill=color)

    # Markers for the 5 acts
    acts = [(0, "ARCH"), (8, "1-8-4-3-6-5-7-2 ORDER"), (20, "SIMULTANEOUS 4-STROKE"), (32, "58 BAR EXPANSION"), (46, "6500 RPM REDLINE")]
    for s_mark, label in acts:
        mx = tl_x0 + int((s_mark / 60.0) * timeline_w)
        draw.line([(mx, bar_y0 + 8), (mx, bar_y1)], fill=PANEL_BORDER, width=2)
        draw.text((mx + 6, bar_y0 + 2), f"{s_mark}s · {label}", fill=TEXT_DIM, font=FONT_SMALL)


def generate_v8_audio(wav_path):
    """
    Synthesizes the authentic deep syncopated crossplane V8 rumble across 60 seconds:
    - 8 firing pulses per 720° cycle in crossplane firing sequence: L-R-R-L-R-L-L-R
    - Accelerating cadence matching the video RPM (800 -> 1200 -> 2800 -> 6500 RPM)
    - Stereo panning matching the left and right cylinder banks!
    """
    num_samples = AUDIO_RATE * DURATION_SEC
    stereo = np.zeros((num_samples, 2), dtype=np.float32)

    # Helper to add localized sound pulse
    def add_pulse(cue_s, pulse_data, pan=0.0):
        start_idx = int(cue_s * AUDIO_RATE)
        if start_idx >= num_samples:
            return
        end_idx = min(num_samples, start_idx + len(pulse_data))
        length = end_idx - start_idx
        stereo[start_idx:end_idx, 0] += pulse_data[:length] * math.sqrt((1.0 - pan) / 2.0)
        stereo[start_idx:end_idx, 1] += pulse_data[:length] * math.sqrt((1.0 + pan) / 2.0)

    # Generate pulses across 60 seconds
    curr_time = 0.0
    while curr_time < DURATION_SEC:
        frame_idx = int(curr_time * FPS)
        state = get_v8_state(min(TOTAL_FRAMES - 1, frame_idx))
        rpm = state["rpm"]

        # Revolutions per second: RPM / 60
        # Firing events per second: (RPM / 60) * 4
        # Time interval between firing events: 60 / (RPM * 4)
        dt_fire = 60.0 / (rpm * 4.0)

        # Crossplane V8 bank firing sequence: L, R, R, L, R, L, L, R
        # Pan alternating between left bank (-0.35) and right bank (+0.35)
        pulse_idx = int((curr_time / dt_fire)) % 8
        pans = [-0.35, 0.35, 0.35, -0.35, 0.35, -0.35, -0.35, 0.35]
        pan = pans[pulse_idx]

        dur = min(0.18, dt_fire * 1.5)
        p_len = int(dur * AUDIO_RATE)
        p_t = np.arange(p_len) / AUDIO_RATE

        # Deep low resonant combustion thud (52 Hz base)
        freq = 48.0 + (rpm / 6500.0) * 45.0
        # Thud waveform with harmonics
        thud = (np.sin(2 * np.pi * freq * p_t) + 0.35 * np.sin(2 * np.pi * freq * 2.04 * p_t)) * np.exp(-18.0 * p_t)
        # Add high-frequency exhaust puff
        thud += 0.15 * np.sin(2 * np.pi * 190.0 * p_t) * np.exp(-32.0 * p_t)

        add_pulse(curr_time, 0.32 * thud, pan=pan)
        curr_time += dt_fire

    # Master limiter
    peak = np.max(np.abs(stereo))
    if peak > 0.95:
        stereo = stereo * (0.95 / peak)

    # Save WAV
    stereo_int16 = (stereo * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(AUDIO_RATE)
        wf.writeframes(stereo_int16.tobytes())
    print(f"Generated procedural V8 audio: {wav_path}")


def main():
    print(f"===========================================================")
    print(f" Rendering 60-Second V8 Engine Explainer Video ({TOTAL_FRAMES} frames @ {FPS} fps)")
    print(f" Target resolution: {WIDTH}x{HEIGHT}")
    print(f" Output MP4: {OUT_MP4}")
    print(f"===========================================================")

    # 1. Generate audio track
    temp_wav = Path(tempfile.gettempdir()) / "v8_60s_audio.wav"
    generate_v8_audio(temp_wav)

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
    ffmpeg_log = open(tempfile.gettempdir() + "/ffmpeg_v8.log", "w")
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ffmpeg_log)

    engine_cx = 1040
    engine_cy = 510

    print("Streaming rendered frames to ffmpeg...", flush=True)
    for frame_idx in range(TOTAL_FRAMES):
        state = get_v8_state(frame_idx)

        img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
        draw = ImageDraw.Draw(img)

        # Draw 90° V8 cutaway engine
        draw_v8_cross_section(draw, engine_cx, engine_cy, state)

        # Draw HUD, 8-cylinder activity matrix, and telemetry
        draw_v8_hud(draw, state)

        # Pipe raw RGB bytes into ffmpeg
        proc.stdin.write(img.tobytes())

        if frame_idx % 150 == 0 or frame_idx == TOTAL_FRAMES - 1:
            pct = (frame_idx / TOTAL_FRAMES) * 100.0
            print(f"  Frame {frame_idx:4d}/{TOTAL_FRAMES} ({pct:5.1f}%) | Time: {state['sec']:4.1f}s | {state['active_phase']:10s} | θ: {state['theta']:5.1f}° | RPM: {state['rpm']:4d}", flush=True)

    proc.stdin.close()
    proc.wait()
    ffmpeg_log.close()

    if temp_wav.exists():
        temp_wav.unlink()

    file_size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"\nSUCCESS! 60-second V8 engine video rendered successfully!")
    print(f"File: {OUT_MP4} ({file_size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
