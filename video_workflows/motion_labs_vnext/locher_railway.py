"""Pilatus mountainside and registered top/side views of the Locher rack."""

from functools import lru_cache
from math import atan, cos, pi, radians, sin

from PIL import ImageDraw

from art import lit_wall
from episode_art import (AMBER, CREAM, CYAN, DRAW_SIZE, GREEN, INK, RED, arrow, box,
                         align_action_frames, camera_crop, cue_progress, gear, grain, lead,
                         line, poly, progress_of, ramp, standing)
from flood_gate import blend
from layout_constants import FPS
from pixel_cutaway_beats import flow_path

SCENES = {"climb", "route", "top-mesh", "climb-out", "locher", "summit"}
TELEMETRY = "PILATUS RAILWAY"
MATTE = "#273c4a"
FRAME_EDGE = "#7a9a99"
GRADE = .48
ROUTE = ((28, 217), (63, 199), (85, 179), (114, 175), (151, 148), (186, 116), (232, 84))
RADIUS, TEETH = 38, 14
PITCH = 2 * pi * RADIUS * .9 / TEETH
REGISTERED_FRAMES = 62


def plan_picture_timing(story, words):
    story = align_action_frames(story, words, {'climb': ('rails',), 'climb-out': ('rode',),
                                               'locher': ('sides', 'bite', 'discs')})
    for beat in story['beats']:
        if beat['scene'] == 'locher':
            start = beat['frame']
            cues = {'whoosh': start + round(beat['transition_delay_sec'] * FPS),
                    'switch-light': beat['action_frames'].get('discs', start + round((beat['stop'] - start)*.68))}
            beat['sfx_events'] = [
                {**cue, 'frame': frame, 'time_ms': round(frame*1000/FPS)} if frame is not None else cue
                for cue in beat['sfx_events']
                for frame in [next((value for token,value in cues.items() if token in cue['kit']), None)]
            ]
    return story


@lru_cache(maxsize=4)
def mountain_plate(size, origin):
    w, h = size
    image = lit_wall(size, "#4b91bb", "#d4eadb")
    draw = ImageDraw.Draw(image)

    def area(points, color):
        poly(draw, [(x, y + origin) for x, y in points], color)

    area(((0, 57), (77, 45), (102, 0), (119, 2), (135, 29), (153, 18), (183, 43),
          (219, 29), (w, 60), (w, 190), (0, 190)), "#6296a7")
    area(((73, 51), (102, 0), (119, 2), (135, 29), (145, 22), (159, 28), (147, 31),
          (136, 35), (119, 18), (106, 19), (92, 39)), "#d4e7db")
    area(((0, 99), (33, 74), (79, 87), (142, 52), (171, 67), (200, 58), (w, 76),
          (w, 215), (0, 240)), "#498b84")
    area(((0, 149), (48, 130), (111, 119), (161, 119), (196, 128), (w, 107), (w, 248), (0, 252)),
         "#4e93aa")
    area(((0, 158), (59, 137), (110, 142), (164, 125), (213, 135), (w, 113),
          (w, 133), (213, 150), (172, 148), (110, 163), (70, 153), (0, 179)), "#87b6b3")
    base = ((0, 239), (52, 228), (97, 194), (126, 190), (161, 167),
            (206, 146), (242, 120), (w, 110), (w, h - origin), (0, h - origin))
    area(base, "#5e9055")
    area(((0, 266), (38, 237), (67, 242), (125, 211), (194, 187), (231, 161),
          (w, 154), (w, h - origin), (0, h - origin)), "#7a9c5a")
    area(((0, 291), (81, 257), (147, 250), (213, 214), (w, 209), (w, h - origin), (0, h - origin)), "#557e58")
    for i in range(31):
        x = 7 + (i * 43) % max(1, w - 12)
        y = round(245 - x * .38 + (i * 11) % 42)
        if i % 5 == 0:
            area(((x-9, y+6), (x-4, y-8), (x+3, y-12), (x+11, y+4), (x+7, y+10)), "#92a089")
        else:
            height = 7 + (i * 7) % 17
            area(((x, y-height), (x+5, y), (x-5, y)), "#346c58")
            area(((x, y-height), (x, y-2), (x-4, y-1)), "#4b855e")
    grain(draw, w, origin + 248, h, ("#628762", "#699461", "#719555"), 72)
    return image


@lru_cache(maxsize=3)
def engineering_plate(size, origin):
    w, h = size
    image = lit_wall(size, "#304358", "#566e77")
    draw = ImageDraw.Draw(image)
    for x in range(8, w, 20):
        line(draw, ((x, 0), (x, h)), "#506873")
    for y in range(origin % 20, h, 20):
        line(draw, ((0, y), (w, y)), "#506873")
    return image


@lru_cache(maxsize=3)
def cabin_plate(size, origin):
    w, h = size
    image = lit_wall(size, "#677b76", "#cba77f")
    draw = ImageDraw.Draw(image)
    box(draw, (15, origin + 39, 267, origin + 196), "#32535b", INK, 3)
    box(draw, (23, origin + 48, 259, origin + 184), "#accbd1")
    box(draw, (0, origin + 208, w, origin + 216), "#99775b")
    box(draw, (0, origin + 241, w, h), "#8d7b6f")
    for x in range(-16, w + 30, 35):
        line(draw, ((142 + (x - 142) * .54, origin + 242), (x, h)), "#796e66", 2)
    grain(draw, w, origin + 246, h, ("#9b8a77", "#7b7168", "#8d7c65"), 91, 85)
    return image


def backdrop(size, beat, offset, *, art_top=0):
    scene = beat["scene"]
    p = progress_of(beat, beat["frame"] + offset)
    if scene in ("climb", "summit") or scene == "locher" and offset < REGISTERED_FRAMES:
        return mountain_plate(size, art_top)
    if scene == "route" and p >= .57:
        return cabin_plate(size, art_top)
    return engineering_plate(size, art_top)


def camera_box(beat, offset):
    scene = beat['scene']
    p = progress_of(beat, beat['frame'] + offset)
    wide = (142, 158, 284)
    if scene == 'climb':
        move = ramp(p, .20, cue_progress(beat,'rails',.83))
        view = blend(wide, (156, 166, 237), move)
    elif scene == 'summit':
        view = blend((158, 163, 228), wide, ramp(p, 0, .64))
    elif scene == 'route':
        view = blend(wide, (147, 144, 251), ramp(p, .60, .95))
    elif scene == 'climb-out':
        view = blend(wide, (148, 146, 239), ramp(p, .34, .65))
    elif scene == 'locher' and offset < REGISTERED_FRAMES:
        view = blend(wide, (177, 154, 165), ramp(offset, 0, REGISTERED_FRAMES - 1))
    else:
        return None
    return camera_crop(*view)


def character_poses(beat, frame):
    if beat["scene"] != "route" or progress_of(beat, frame) < .57:
        return []
    p = progress_of(beat, frame)
    return [standing("traveler", 68, 242, 1, frame, target=(92, 187), gesture="open",
                     angle=-.14 * ramp(p, .57, .87), expression="alarm" if p > .8 else "focused")]


def railcar(draw, at, travel, *, xray=False):
    # Stadler Bhe 2/2 proportions in a longitudinal / cross-track / height projection.
    def point(s, c, z):
        return at(travel + s, c, z)

    def face(points, color, edge=INK):
        poly(draw, [point(*item) for item in points], color, edge, 1)

    def seam(points, color, width=1):
        line(draw, [point(*item) for item in points], color, width)

    face(((-81, -13, 3), (81, -13, 3), (81, 15, 3), (-81, 15, 3)), '#4f655f', None)
    for axle in (-47, 47):
        x, y = point(axle, 8.5, 5)
        draw.ellipse((x-6, y-6, x+6, y+6), fill='#27313a', outline='#182a31')
        draw.ellipse((x-3, y-3, x+3, y+3), fill='#89969a', outline=INK)
        seam(((axle-10, 11, 12), (axle-7, 12, 7), (axle+8, 12, 7), (axle+11, 11, 12)), '#3c474b', 3)
        seam(((axle-8, 12, 8), (axle+7, 12, 8)), '#7b8584')
    face(((-75, 14, 18), (78, 14, 18), (72, 14, 9), (-68, 14, 9)), '#3a454b')
    for start in (-32, -15, 17):
        face(((start, 14, 10), (start+12, 14, 10), (start+12, 14, 16), (start, 14, 16)), '#5a6566')
        seam(((start+2, 14, 14), (start+10, 14, 14)), '#8d9894')
    red, light, shadow = ('#37646b', '#5b8686', '#214754') if xray else ('#be333f', '#f06758', '#802d39')
    side_profile = ((-83, 14, 17), (-84, 14, 31), (-78, 14, 45), (-70, 14, 52),
                (65, 14, 52), (77, 14, 47), (84, 14, 36), (85, 14, 18), (78, 14, 13), (-76, 14, 13))
    face(side_profile, red)
    face(((-78, 14, 22), (81, 14, 22), (78, 14, 14), (-75, 14, 14)), shadow, None)
    seam(((-74, 14, 24), (80, 14, 24)), light, 2)
    face(((-70, 14, 52), (-73, 10, 56), (-73, -10, 56), (-68, -15, 50),
          (65, -15, 50), (69, -9, 56), (69, 9, 56), (65, 14, 52)), '#a0adb0')
    face(((-69, 10, 55), (-69, -9, 55), (66, -9, 55), (66, 10, 55)), '#647e87')
    seam(((-66, 10, 55), (66, 10, 55), (71, 12, 53)), '#d4ded5', 2)
    for start in (-62, -41, -20, 1, 22, 43):
        face(((start, 15, 47), (start+17, 15, 47), (start+17, 15, 29), (start, 15, 29)), '#304b55')
        face(((start+2, 15, 45), (start+15, 15, 45), (start+15, 15, 32), (start+2, 15, 32)), '#7dabb0', None)
        face(((start+2, 15, 44), (start+13, 15, 44), (start+8, 15, 32), (start+2, 15, 32)), '#a8c9c5', None)
        seam(((start+17, 15, 28), (start+17, 15, 18)), shadow)
        seam(((start+14, 15, 27), (start+16, 15, 27)), '#e9cfad')
    face(((66, 14, 51), (69, -14, 53), (78, -14, 47), (85, -14, 35),
          (85, -14, 17), (85, 14, 17), (84, 14, 36), (77, 14, 47)), shadow)
    face(((77, -11, 45), (77, 11, 45), (82, 11, 35), (82, -11, 35)), '#334e59')
    face(((78, -9, 44), (78, 9, 44), (81, 9, 37), (81, -9, 37)), '#8eb4ba', None)
    seam(((80, -11, 23), (85, -11, 23)), '#ffe9b1', 2)
    seam(((80, 11, 23), (85, 11, 23)), '#ffe9b1', 2)
    seam(((-20, 0, 56), (0, 0, 70), (-6, 0, 86), (8, 0, 87)), '#43555b', 2)
    seam(((-19, 0, 56), (-4, 0, 58), (0, 0, 70)), '#a9b8ac')
    if xray:
        for across, color in ((-9, AMBER), (9, CYAN)):
            x, y = point(37, across, 9)
            gear(draw, x, y, 7, 12, travel * across, color, CREAM, vertical=.50)
        seam(((37, -11, 5), (37, 11, 5)), GREEN, 2)

def trackside(draw, label, travel, time, *, annotate=False, xray=False):
    follow = travel * .81
    def at(s, cross=0, up=0):
        return (143 + .90 * (s - follow) + .54 * cross, 185 - .435 * (s - follow) + .42 * cross - up)

    poly(draw, (at(-192, -29), at(182, -29), at(182, 32), at(-192, 32)), "#a9a893", "#637765", 2)
    for s in range(-175, 180, 15):
        poly(draw, (at(s, -26), at(s+6, -26), at(s+6, 26), at(s, 26)), "#71665c", "#4c5855")
        line(draw, (at(s+1, -24), at(s+1, 24)), "#a89173")
    for cross in (-8.5, 8.5):
        line(draw, (at(-178, cross, 3), at(180, cross, 3)), "#394c50", 5)
        line(draw, (at(-178, cross, 5), at(180, cross, 5)), "#cad4c5", 2)
    line(draw, (at(-182, 0, 4), at(183, 0, 4)), "#655f54", 7)
    for s in range(-176, 181, 9):
        line(draw, (at(s, -3, 9), at(s+2, 6, 9)), "#cbc293", 2)
    for s in (-151, 72, 154):
        line(draw, (at(s, -23, 2), at(s, -23, 95), at(s, 0, 98)), "#566d72", 3)
    line(draw, (at(-200, 0, 98), at(205, 0, 98)), "#79958f")
    for i in range(4):
        x = (22 + i * 79 + time * (2 + i * .25)) % 325 - 24
        y = 27 + i * 28
        line(draw, ((x, y), (x + 22, y - 1), (x + 41, y)), "#c4ddd1", 2)
    railcar(draw, at, travel, xray=xray)
    if annotate:
        lead(draw, label, "CENTER RACK", (184, 241), at(travel - 59, 0, 8), AMBER, 11)
        label(131, 272, "48% GRADE", CREAM, 15)
    if xray:
        lead(draw, label, 'SIDE GEARS', (210, 211), at(travel + 37, 0, 9), GREEN, 11)


def route(draw, label, p, offset, place_character):
    if p < .57:
        poly(draw, ((9, 235), (49, 215), (74, 188), (111, 181), (167, 129), (206, 94),
                   (232, 64), (257, 104), (273, 238)), "#70976c", "#334e55", 2)
        poly(draw, ((177, 122), (206, 94), (232, 64), (257, 104), (237, 94), (228, 108), (216, 96)), "#d2d9bf")
        box(draw, (10, 218, 57, 237), "#609ba8", INK)
        line(draw, ROUTE, "#426d62", 4)
        flow_path(draw, ROUTE, AMBER, offset / FPS, marker=CREAM, width=3, reveal=ramp(p, .04, .52))
        label(142, 49, "MOUNT PILATUS", CREAM, 15)
        label(48, 259, "LAKESIDE", CYAN, 10)
        label(229, 128, "SUMMIT", CREAM, 10)
        return
    # Parallax through the window shows the approach to the steeper track.
    poly(draw, ((24, 130), (64, 97), (95, 121), (153, 74), (176, 103), (214, 91),
               (259, 117), (259, 184), (24, 184)), "#629b89")
    poly(draw, ((24, 167), (90, 143), (134, 151), (181, 117), (225, 144),
               (259, 126), (259, 185), (24, 185)), "#547f6c")
    horizon = 113 - 19 * ramp(p, .57, .93)
    poly(draw, ((141, horizon), (154, horizon), (224, 184), (51, 184)), "#9d9f94")
    for x in (72, 142, 208):
        line(draw, ((147, horizon), (x, 186)), "#e1cdb6" if x != 142 else "#677275", 2)
    for i in range(9):
        y = horizon + ((i * 9 + offset) % round(184 - horizon))
        xspan = (y - horizon) * .84
        line(draw, ((149-xspan, y), (149+xspan, y)), "#667777")
    box(draw, (13, 183, 268, 193), "#83958b", INK, 2)
    box(draw, (131, 48, 139, 184), "#4e686c", INK, 2)
    if place_character:
        place_character()
    pipe_y = 202
    line(draw, ((8, pipe_y), (276, pipe_y)), "#576e71", 6)
    line(draw, ((8, pipe_y-2), (276, pipe_y-2)), "#b2b8a0", 2)


def top_mesh(draw, label, p, offset, losing, beat):
    center = (142, 190)
    grade = GRADE if losing else .19
    angle = atan(grade)
    c, s = cos(angle), sin(angle)
    lose = cue_progress(beat,'rode',.48)
    risk = ramp(p, max(.12, lose - .17), lose + .15) if losing else 0

    def at(along, lift=0):
        return (center[0]+c*along-s*lift, center[1]-s*along-c*lift)

    poly(draw, (at(-180, 0), at(180, 0), at(180, -27), at(-180, -27)), "#78877a", INK, 2)
    slide = (min(p, .58) * 96 if losing else offset * .36)
    for index in range(-13, 14):
        x = index * PITCH - slide % PITCH
        poly(draw, (at(x, 0), at(x+3, 7), at(x+8, 7), at(x+11, 0)), "#d2bc8d", INK)
    x, y = at(0, RADIUS*.9 + 5 + 29*risk)
    poly(draw, (at(-112, 82+17*risk), at(93, 82+17*risk), at(113, 97+17*risk),
                at(-105, 97+17*risk)), "#839498", INK, 2)
    line(draw, (at(0, 91+17*risk), (x, y)), "#566e78", 11)
    phase = slide / PITCH * 360 / TEETH
    gear(draw, x, y, RADIUS, TEETH, phase, "#be945f", "#e8c895")
    marked = radians(phase + 100)
    line(draw, ((x + 27 * cos(marked), y + 27 * sin(marked)),
                (x + 35 * cos(marked), y + 35 * sin(marked))), "#ffe7b4", 3)
    label(142, 52, "TOP-MESH RACK", CREAM, 15)
    if losing:
        for i in range(3):
            start = (30 + (offset + i * 7) % 9, 95+i*15)
            arrow(draw, start, (start[0]+34, start[1]-6), "#aac2bb")
        if risk > .36:
            arrow(draw, (x+45, y+12), (x+49, y-29), RED)
            label(174, 240, "TEETH LOSE CONTACT", RED, 13)
    else:
        arrow(draw, at(39, 20), at(99, 20), GREEN, 3)
        label(156, 252, "CONTACT DRIVES THE CAR", GREEN, 12)


def drive_detail(draw, label, offset, progress, discs_at):
    # Both gears, the rack and the discs stay on one projection during the move.
    tilt = ramp(progress, discs_at - .21, discs_at + .03)
    along_scale = 1 - .68 * tilt
    height_scale = .16 + .87 * tilt
    shear = .13 + .17 * tilt

    def at(cross, along, height=0):
        return (142 + cross + along * shear, 157 + along * along_scale - height * height_scale)

    def face(points, color, edge=INK):
        poly(draw, [at(*item) for item in points], color, edge, 1)

    phase = offset * .455
    for cross in (-84, 84):
        face(((cross-4,-105,0),(cross+4,-105,0),(cross+4,100,0),(cross-4,100,0)), '#617981')
        line(draw, (at(cross,-104,2), at(cross,100,2)), '#a8b7b3', 2)
    face(((-8,-109,-14),(8,-109,-14),(8,109,-14),(-8,109,-14)), '#566575')
    face(((-13,-106,3),(13,-106,3),(13,106,3),(-13,106,3)), '#ac915f')
    for i in range(-8,9):
        y = i * PITCH + phase % PITCH
        for x, direction in ((-12,-1),(12,1)):
            face(((x,y-3,4),(x+5*direction,y-2,4),(x+5*direction,y+3,4),(x,y+4,4)), '#e0bd81')
    rotate = phase/PITCH * 360 / TEETH
    for side, color, light in ((-1, '#bc864f', '#f1ca90'),(1,'#4b8e92','#bce4d9')):
        x,y=at(48*side, 0, -5)
        width=42
        visual_y=max(4, width * along_scale)
        if tilt > .16:
            draw.ellipse((x-width,y-visual_y,x+width,y+visual_y), fill='#446770', outline=INK, width=2)
            draw.arc((x-width+3,y-visual_y+2,x+width-3,y+visual_y-2), start=0, end=180, fill='#a2d2c7', width=2)
        gx,gy=at(48*side,0,7)
        gear(draw,gx,gy,38,TEETH,-side*rotate,color,light,vertical=along_scale)
        if tilt > .20:
            line(draw, ((gx,gy-2),at(48*side,0,23)), '#c0c4ab', 4)
    label(142, 58 if tilt > .50 else 33, 'LOCHER SIDE MESH', CREAM, 15)
    if tilt > .57:
        lead(draw, label, 'GUIDE DISCS', (69, 239), at(-55,0,-6), GREEN, 13)
        lead(draw, label, 'CENTER RACK', (216, 219), at(3,64,5), AMBER, 12)
    else:
        lead(draw, label, 'CENTER RACK', (194, 66), at(3,-61,5), AMBER, 11)
        label(142, 278, 'GEARS GRIP BOTH SIDES', GREEN, 13)


def draw_scene(draw, label, size, beat, offset, progress, revealed, *, place_character=None):
    scene = beat["scene"]
    time = offset / FPS
    if scene in ("climb", "summit"):
        if scene == "summit":
            time -= (beat["stop"] - beat["frame"]) / FPS
        trackside(draw, label, -14 + 4.8*time, time, annotate=True)
    elif scene == "route":
        route(draw, label, progress, offset, place_character)
    elif scene in ("top-mesh", "climb-out"):
        top_mesh(draw, label, progress, offset, scene == "climb-out", beat)
    elif offset < REGISTERED_FRAMES:
        trackside(draw, label, 2 + 6 * time, time, xray=revealed)
    else:
        drive_detail(draw, label, offset, progress, cue_progress(beat,'discs',.66))
