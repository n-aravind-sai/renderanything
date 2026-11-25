"""Fuel-station exterior and the separate fuel and sensing-air paths."""

from functools import lru_cache

from PIL import ImageDraw

from art import lit_wall
from episode_art import (AMBER, CREAM, CYAN, DRAW_SIZE, GREEN, INK, RED, box, grain,
                         align_action_frames, camera_crop, cue_progress, lead, line, pipe,
                         poly, progress_of, ramp, spring, standing)
from flood_gate import blend
from layout_constants import FPS
from pixel_cutaway_beats import flow_path

SCENES = {"click", "venturi", "diaphragm", "shutoff"}
TELEMETRY = "AUTOMATIC FUEL NOZZLE"
MATTE = "#243a4a"
FRAME_EDGE = "#7ca1a4"
CHARACTER_SCALE = 8
CLOSED = .064
RETURN = .66
PORT_Y = 218
NOZZLE_SCALE = .14
OPENING = (187, 157, 128)
WIDE = (142, 158, 284)
FUEL_PATH = ((30, 142), (72, 142), (104, 142), (129, 142), (161, 146),
             (181, 158), (204, 181), (228, 215), (231, 234))
AIR_PATH = ((230, PORT_Y), (219, 207), (187, 166), (163, 147), (136, 132),
            (114, 120), (114, 84))
VENTURI_TAP = ((129, 142), (129, 128), (136, 132))


def plan_picture_timing(story, words):
    story = align_action_frames(story, words, {
        'venturi': ('narrow', 'hole'),
        'diaphragm': ('covers', 'pressure', 'diaphragm', 'releases'),
        'shutoff': ('snaps', 'freezes'),
    })
    for beat in story['beats']:
        if beat['scene'] == 'venturi':
            frame = beat['frame'] + round(beat['transition_delay_sec'] * FPS)
            shift_sound(beat, 'whoosh', frame)
        elif beat['scene'] == 'diaphragm' and 'releases' in beat['action_frames']:
            shift_sound(beat, 'lock-light', beat['action_frames']['releases'] + 4)
        elif beat['scene'] == 'shutoff' and 'snaps' in beat['action_frames']:
            shift_sound(beat, 'latch-heavy', beat['action_frames']['snaps'] + 5)
    return story


def shift_sound(beat, kit, frame):
    beat['sfx_events'] = [{**event, 'frame': frame, 'time_ms': round(frame * 1000 / FPS)}
                          if kit in event['kit'] else event for event in beat['sfx_events']]


def station_point(x, y):
    return (179 + x * NOZZLE_SCALE, 167 + y * NOZZLE_SCALE)


@lru_cache(maxsize=4)
def forecourt(size, origin):
    w, h = size
    image = lit_wall(size, "#5f9fbb", "#e7d2a5")
    draw = ImageDraw.Draw(image)

    def rect(x0, y0, x1, y1, fill):
        box(draw, (x0, y0 + origin, x1, y1 + origin), fill)

    rect(0, 10, w, 34, "#336a72")
    rect(0, 31, w, 43, "#7db6ac")
    rect(0, 43, w, 48, "#3b646d")
    rect(15, 49, 29, 187, "#9dada2")
    rect(25, 49, 31, 187, "#718d8c")
    rect(244, 49, 256, 187, "#a8b6a2")
    rect(249, 49, 256, 187, "#789391")
    rect(0, 127, w, 190, "#7a9b80")
    rect(0, 139, w, 148, "#b4b996")
    for x in range(0, w, 18):
        rect(x, 142, x + 2, 171, "#6a8877")
    rect(0, 189, w, 200, "#c8ba96")
    rect(0, 201, w, h - origin, "#929388")
    for y in (229, 273, 324):
        rect(0, y, w, y + 1, "#818785")
    for x in (-30, 34, 98, 171, 238, 304):
        line(draw, ((127 + .41 * (x - 127), origin + 201), (x, h)), "#a5a496", 2)
    grain(draw, w, origin + 200, h, ("#858787", "#a2a398", "#8a8d88"), 112)
    return image


@lru_cache(maxsize=3)
def section_plate(size, origin):
    w, h = size
    image = lit_wall(size, "#283e53", "#517779")
    draw = ImageDraw.Draw(image)
    for x in range(10, w, 17):
        line(draw, ((x, 0), (x, h)), "#41616b")
    for y in range(origin % 17, h, 17):
        line(draw, ((0, y), (w, y)), "#41616b")
    return image


def backdrop(size, beat, offset, *, art_top=0):
    p = progress_of(beat, beat["frame"] + offset)
    if beat["scene"] == "click" or beat["scene"] == "shutoff" and p >= RETURN:
        return forecourt(size, art_top)
    return section_plate(size, art_top)


def camera_box(beat, offset):
    p = progress_of(beat, beat["frame"] + offset)
    scene = beat['scene']
    start = (137, 147, 232)
    tip = (190, 177, 196)
    chamber = (128, 143, 211)
    if scene == 'click':
        shot = blend(OPENING, WIDE, ramp(p, .24, .82))
    elif scene == 'venturi':
        push = blend(WIDE, start, ramp(p, .08, .36))
        shot = blend(push, tip, ramp(p, cue_progress(beat, 'hole', .63) - .23, cue_progress(beat, 'hole', .63) + .05))
    elif scene == 'diaphragm':
        point = cue_progress(beat,'pressure',.50)
        shot = blend(tip, chamber, ramp(p, point - .11, point + .19))
    elif p >= RETURN:
        shot = blend(WIDE, OPENING, ramp(p, .75, 1))
    else:
        shot = blend(chamber, (105, 141, 175), ramp(p, 0, .21))
        shot = blend(shot, WIDE, ramp(p, .38, RETURN))
    return camera_crop(*shot)


def character_poses(beat, frame):
    p = progress_of(beat, frame)
    scene = beat["scene"]
    if scene != "click" and not (scene == "shutoff" and p >= RETURN):
        return []
    kick = ramp(p, 0, CLOSED) if scene == "click" else 1
    look = ramp(p, .22, .65) if scene == "click" else ramp(p, .70, .94)
    grip = station_point(61, 183 + 4 * kick)
    driver = standing('driver', 162, 250, 1, frame, target=grip, gesture='grip',
                      angle=.20-.40*look, expression='alarm' if .16 < look < .8 else 'focused')
    return [driver]


def shell(draw, at, kick=0, *, tank_cutaway=False):
    def face(points, color, edge=INK, width=2):
        poly(draw, [at(*xy) for xy in points], color, edge, round(width))

    def seam(points, color, width):
        line(draw, [at(*xy) for xy in points], color, width)

    weight = 3 if tank_cutaway else 1
    face(((13,128),(31,116),(61,117),(74,84),(92,64),(145,64),(167,101),(190,127),
          (179,151),(160,161),(109,155),(36,165),(14,159)), '#4c8173', INK, weight)
    face(((174,128),(190,127),(222,161),(249,214),(225,226),(201,183),(165,163)),
         '#869f9f', INK, weight)
    seam(((181,140),(212,173),(238,214)), '#d5dcd0', weight)
    seam(((20,130),(37,121),(62,122),(83,79),(97,68),(142,68),(166,106)), '#a5bfaa', weight)
    seam(((20,151),(25,177),(43,201),(109,194),(151,160)), '#283e49', weight + 1)
    seam(((62,183 + 4*kick),(95,178 + 4*kick),(131,160)), '#a1aa9a', weight)


def station(draw, label, kick, stopped, place_character):
    # Pump and counter sit behind the driver and nozzle.
    poly(draw, ((162, 78), (181, 66), (236, 67), (236, 207), (162, 216)), "#849793", INK, 2)
    draw.rounded_rectangle((135, 68, 218, 219), radius=9, fill="#e6d5aa", outline=INK, width=2)
    draw.rounded_rectangle((143, 77, 210, 140), radius=5, fill="#34545f", outline=INK, width=2)
    box(draw, (149, 96, 203, 126), "#263f49", INK)
    label(176, 87, "LITRES", CREAM, 9)
    label(176, 111, "24.816" if stopped else "24.815", "#e3edbb", 20)
    box(draw, (152, 149, 200, 156), "#b67f58")
    for x in range(154, 191, 10):
        box(draw, (x, 164, x+6, 170), "#758e8a", INK)
    poly(draw, ((281, 135), (245, 137), (218, 151), (189, 188), (179, 219),
                (182, 265), (284, 274)), "#9c374a", INK, 3)
    poly(draw, ((281, 141), (246, 144), (220, 153), (208, 174), (284, 174)),
         "#597d88", "#49374a", 2)
    line(draw, ((216, 171), (235, 150), (281, 147)), "#a8bdba", 2)
    line(draw, ((192, 227), (283, 231)), "#c76862", 2)
    draw.ellipse((234, 231, 295, 292), fill="#323d46", outline=INK, width=3)
    draw.ellipse((246, 243, 283, 279), fill="#6e8588", outline="#a5aaa0", width=2)
    box(draw, (198, 185, 229, 212), "#793749", INK, 2)
    draw.ellipse((201, 190, 224, 207), fill="#403e48", outline="#be7271", width=2)
    inlet = station_point(14, 145)
    line(draw, (inlet, (151, 209), (138, 243), (142, 267), (154, 275), (168, 270),
                (176, 251), (176, 218)), '#354347', 4)
    line(draw, ((151,209),(140,243),(144,266),(154,272)), '#687677')
    shell(draw, station_point, kick)
    if place_character:
        place_character()


def fill_state(scene, p, beat=None):
    beat = beat or {}
    if scene == "venturi":
        return 248 - 9 * p, 0, 0
    if scene == "diaphragm":
        cover = cue_progress(beat,'covers',.315)
        level = 239 - 32 * ramp(p, max(.02, cover-.19), cover+.075)
        release = ramp(p, cue_progress(beat,'diaphragm',.51), cue_progress(beat,'releases',.68)+.065)
        return level, release, 0
    snaps = cue_progress(beat,'snaps',.10)
    return 207, 1, ramp(p, max(.02,snaps-.08), snaps+.10)


def section(draw, label, scene, p, offset, revealed, beat):
    level, release, closed = fill_state(scene, p, beat)
    covered = level <= PORT_Y
    t = offset / FPS
    shell(draw, lambda x,y:(x,y), closed, tank_cutaway=True)
    label(142, 39, "AUTOMATIC NOZZLE", CREAM, 16)
    box(draw, (197, 203, 268, 274), "#374e5a", "#a8b5a2", 2)
    box(draw, (201, level, 263, 269), "#ab7650")
    line(draw, ((201, level), (262, level)), AMBER, 2)
    for i in range(4):
        x = 203 + (i * 17 + offset // 2) % 52
        line(draw, ((x, level+6+(i%3)*5), (x+6, level+5+(i%3)*5)), "#d6a05f")
    if not revealed:
        line(draw, ((46, 151), (94, 153), (137, 150), (174, 152)), "#8ca59b", 4)
        return

    line(draw, FUEL_PATH, INK, 15)
    line(draw, FUEL_PATH, "#725848", 10)
    line(draw, ((109, 136), (120, 140), (136, 140), (150, 136)), "#d8a374", 2)
    # The separate sensing tube tees into the low-pressure side of the venturi.
    line(draw, AIR_PATH, INK, 7)
    line(draw, VENTURI_TAP, INK, 6)
    line(draw, AIR_PATH, "#529bb1" if not covered else "#72868c", 3)
    line(draw, VENTURI_TAP, "#529bb1" if not covered else "#72868c", 2)
    if not covered:
        air_reveal = ramp(p, .24, .67) if scene == "venturi" else 1
        flow_path(draw, AIR_PATH, CYAN, t, width=2, marker="#d7f2ea", reveal=air_reveal)
    if closed < .96:
        flow_path(draw, FUEL_PATH, AMBER, t * 1.6, width=4, marker="#fce6a2", reveal=1)
    else:
        flow_path(draw, FUEL_PATH[:2], "#c18858", 0, width=4, reveal=.84)

    draw.rounded_rectangle((90, 74, 141, 112), radius=6, fill="#304b58", outline="#c7c4a5", width=2)
    dy = 101 - 13 * release
    poly(draw, ((93, 91), (104, dy), (127, dy), (139, 92), (139, 110), (93, 110)), "#3b6271")
    line(draw, ((93, 91), (104, dy), (127, dy), (138, 92)), "#abd6bb", 4)
    line(draw, ((115, dy+2), (114, 115-9*release)), "#e6bd8b", 3)
    box(draw, (105, 111-6*release, 122, 117-6*release), "#a6a295", INK)
    lever_y = 163 + 8 * release
    line(draw, ((77, 159), (114, 155), (136, lever_y)), "#d5d3ac", 4)

    seat_y = 131 + 11 * closed
    spring(draw, 72, 100, 124 + 9*closed, 7, "#e4d5b3", coils=5)
    line(draw, ((72, 126), (72, seat_y)), "#e6bd8b", 3)
    box(draw, (64, seat_y-2, 80, seat_y+3), "#dfc69b", INK)
    for x in (62, 79):
        box(draw, (x, 145, x+3, 150), "#d1ae89", INK)

    if scene == "venturi":
        lead(draw, label, "VENTURI", (187, 108), (132, 138), AMBER)
        if p > cue_progress(beat,'hole',.63)-.18:
            lead(draw, label, "SENSING HOLE", (167, 251), (229, PORT_Y), CYAN)
    elif scene == "diaphragm":
        lead(draw, label, "DIAPHRAGM", (189, 79), (123, dy), GREEN)
        lead(draw, label, "LATCH", (75, 200), (116, 159), GREEN)
        if covered and p < cue_progress(beat, 'pressure', .50):
            label(165, 253, "AIR CUT OFF", RED, 11)
    else:
        lead(draw, label, "FUEL VALVE", (58, 64), (70, seat_y), AMBER)
        label(119, 207, "FLOW STOPPED" if closed >= .96 else "VALVE CLOSING",
              GREEN if closed >= .96 else AMBER, 14)


def draw_scene(draw, label, size, beat, offset, progress, revealed, *, place_character=None):
    scene = beat["scene"]
    if scene == "click" or scene == "shutoff" and progress >= RETURN:
        kick = ramp(progress, 0, CLOSED) if scene == "click" else 1
        station(draw, label, kick, scene != "click" or progress >= CLOSED,
                place_character)
    else:
        section(draw, label, scene, progress, offset, revealed, beat)
