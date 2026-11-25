"""Utility room and a direct-acting water pressure regulator."""

from functools import lru_cache
from math import cos, radians, sin

from PIL import Image, ImageDraw

from art import lit_wall
from episode_art import (AMBER, CREAM, CYAN, DRAW_SIZE, GREEN, INK, RED, arrow, box,
                         grain, lead, line, pipe, poly, progress_of, ramp, spring)
from flood_gate import Pose, blend, character_drawing, step_foot
from layout_constants import FPS
from pixel_cutaway_beats import flow_path

SCENES = {"gauge", "supply", "throttle", "equalize", "regulator", "rematch"}
TELEMETRY = "WATER PRESSURE"
MATTE = "#214447"
FRAME_EDGE = "#80a8a1"
CHARACTER_SCALE = 7
TAP = (193, 174)
HANDLE = (87, 151)
SUPPLY, SETTING = .865, .51
WIDE = (142, 158, 284)
OPENING = (180, 156, 208)
VALVE = (89, 151)
MODEL_SCALE = .29
INSTALL_FRAMES = 17
TRIGGER_WORDS = ('outlet', 'rises', 'pushes', 'diaphragm', 'closes', 'falls', 'opens')


def plan_picture_timing(story, words):
    beats = [dict(beat) for beat in story['beats']]
    equalize, valve = beats[3:5]
    spoken = {word.text.casefold().strip('.,!?'): word.start for word in words
              if valve['frame'] <= word.start < valve['stop']}
    missing = set((*TRIGGER_WORDS, 'pressure-reducing')) - spoken.keys()
    if missing:
        raise ValueError(f"Pressure regulator cue words are missing: {', '.join(sorted(missing))}")
    cut = spoken['pressure-reducing']
    equalize['motion_stop'] = equalize['stop']
    equalize['picture_stop'] = cut
    valve['picture_frame'] = cut
    valve['action_frames'] = {key: spoken[key] for key in TRIGGER_WORDS}
    for beat in (equalize, valve):
        begin = beat.get('picture_frame', beat['frame'])
        length = beat.get('picture_stop', beat['stop']) - begin
        events = []
        for event in beat['sfx_events']:
            frame = begin + round(event['progress'] * length)
            if beat is valve:
                if event['kit'].startswith('whooshes/'):
                    frame = begin + round(valve['transition_delay_sec'] * FPS)
                elif 'lock-light' in event['kit']:
                    frame = spoken['closes'] + 7
                elif 'slider-light' in event['kit']:
                    frame = spoken['opens'] + 7
            events.append({**event, 'frame': frame, 'time_ms': round(frame * 1000 / FPS)})
        beat['sfx_events'] = events
    return {**story, 'beats': beats}


def valve_cues(beat, start=None):
    if not beat.get('action_frames'):
        return {'installed': .05, 'scan': .11, 'outlet': .18, 'rises': .26, 'pushes': .33,
                'diaphragm': .41, 'closes': .56, 'falls': .70, 'opens': .85}
    begin = beat.get('picture_frame', beat['frame']) if start is None else start
    span = beat.get('picture_stop', beat['stop']) - begin - 1
    actions = {key: (value - begin) / span for key, value in beat['action_frames'].items()}
    actions.setdefault('outlet', actions['rises'] - .08)
    return {'installed': INSTALL_FRAMES / span, 'scan': round(beat['transition_delay_sec'] * FPS) / span, **actions}


def utility_progress(beat, offset):
    stop = beat.get('motion_stop', beat['stop'])
    return min(1, offset / max(1, stop - beat['frame'] - 1))


@lru_cache(maxsize=4)
def room(size, origin):
    width, height = size
    image = lit_wall(size, "#5d9996", "#e5dfb5")
    draw = ImageDraw.Draw(image)

    def rect(x0, y0, x1, y1, color):
        box(draw, (x0, y0 + origin, x1, y1 + origin), color)

    def stroke(points, color, width=1):
        line(draw, [(x, y + origin) for x, y in points], color, width)

    rect(0, 84, width, 194, "#adc1a8")
    rect(0, 193, width, 200, "#6d8e82")
    rect(0, 200, width, 243, "#829e90")
    rect(0, 243, width, height - origin, "#a69876")
    for y in (100, 126, 152, 178, 207, 230):
        stroke(((0, y), (width, y)), "#7d9e91")
        for x in range(-18 + (y % 3) * 5, width, 38):
            stroke(((x, y), (x, y + 22)), "#91aa98")
    for x in range(-60, width + 100, 48):
        stroke(((140 + (x - 140) * .48, 244), (x, height - origin)), "#7e775e")
    for y in (253, 269, 291, 320, 357):
        stroke(((0, y), (width, y)), "#8b8167")
    rect(23, -7, 109, 73, "#3c666c")
    rect(29, -2, 103, 66, "#ade0d3")
    rect(34, 1, 98, 60, "#c9e5ca")
    rect(63, 0, 68, 63, "#6d928a")
    rect(28, 34, 103, 38, "#6d928a")
    rect(19, 67, 113, 73, "#709184")
    rect(233, 35, 284, 100, "#59797a")
    for x in (242, 251, 260, 269, 278):
        stroke(((x, 41), (x, 92)), "#79938b", 2)
    grain(draw, width, origin + 90, height, ("#91a99a", "#9aab94", "#879c8d"), 28, 145)
    return image


def section_view(p, cues):
    push = ramp(p, cues['installed'], cues['scan'])
    drain = ramp(p, cues['falls'] - .075, cues['opens'] + .04)
    detail = ramp(p, .20, cues['diaphragm']) * (1 - drain)
    pan = ramp(p, cues['closes'] - .12, cues['closes'] + .03)
    restore = ramp(p, .962, 1)
    close = (89 + 8 * drain, 150 - 13 * detail + 12 * detail * pan, 78 - 15 * detail)
    return blend(blend(WIDE, close, push), WIDE, restore)


def backdrop(size, beat, offset, *, art_top=0):
    plate = room(size, art_top)
    if beat["scene"] != "regulator" or not offset:
        return plate
    x, y, view = section_view(progress_of(beat, beat['frame'] + offset), valve_cues(beat))
    width, height = size
    half_w, half_h = view / 2, height * view / (2 * width)
    center = y + height / 2 - 158
    left = max(0, min(width - view, x - half_w))
    top = max(0, min(height - 2 * half_h, center - half_h))
    return plate.resize(size, Image.Resampling.NEAREST, box=(left, top, left + view, top + 2 * half_h))


def camera_box(beat, offset):
    scene = beat["scene"]
    p = utility_progress(beat, offset)
    if scene == "gauge":
        move = blend(OPENING, (193, 153, 181), ramp(p, .35, .90))
    elif scene == 'supply':
        move = blend((193, 153, 181), WIDE, ramp(p, 0, .23))
    elif scene == 'throttle':
        hold = ramp(p, .09, .33) * (1 - ramp(p, .58, .92))
        move = blend(WIDE, (97, 163, 184), hold)
    elif scene == 'equalize':
        move = blend(OPENING, WIDE, ramp(p, .43, .90))
    elif scene == 'rematch':
        move = blend(WIDE, OPENING, ramp(p, .75, 1))
    else:
        return None
    x, y, width = move
    left = max(0, min(284 - width, x - width/2))
    return (round(left), round(y - 128), round(left + width), round(y + 128))


def state(scene, p):
    if scene == "gauge":
        return 1 - ramp(p, .04, .31), .61, .52 + (SUPPLY - .52) * ramp(p, .31, .83), False
    if scene == "supply":
        return 0, 0, SUPPLY, False
    if scene == "throttle":
        turn = .61 * ramp(p, .28, .63)
        opened = ramp(p, .04, .18)
        return opened, turn, SUPPLY - (SUPPLY - SETTING) * (turn / .61) * opened, False
    if scene == "equalize":
        shut = ramp(p, .06, .28)
        rise = ramp(p, .24, .61)
        return 1 - shut, .61, SETTING + (SUPPLY - SETTING) * rise, False
    opened = 1 - ramp(p, .33, .57)
    return opened, 0, SETTING - .04 * opened, True


def character_poses(beat, frame):
    scene = beat["scene"]
    if scene == "regulator":
        return utility_characters('equalize', 1, frame) if frame - beat['frame'] < INSTALL_FRAMES else []
    return utility_characters(scene, utility_progress(beat, frame - beat['frame']), frame)


def utility_characters(scene, p, frame):
    tap_move = {"gauge": (0, .35), "throttle": (.06, .23),
                "equalize": (.05, .34), "rematch": (.29, .61)}.get(scene)
    reach = 0
    if tap_move is not None:
        start, stop = tap_move
        reach = (1 if scene == "gauge" else ramp(p, start - .08, start)) * (1 - ramp(p, stop, stop + .13))
    indication = ramp(p, .14, .34) * (1 - ramp(p, .57, .72)) if scene == "supply" else 0
    tap_target = blend(blend((213, 212), (197, 145), indication), TAP, reach)
    contact = reach > .87
    alarm = scene == "supply" or scene in ("gauge", "equalize") and p > .45
    react = ramp(p, .39, .68) if alarm else 0
    right = technician('plumber', 223, -1, frame, tap_target,
                       'grip' if contact else 'press' if indication > .65 else 'rest',
                       max(reach, indication * .7), react,
                       'concern' if alarm else 'relief' if scene == 'rematch' and p > .67 else 'focused')
    if scene == "gauge":
        return [right]
    turn = (ramp(p, .13, .28) * (1 - ramp(p, .66, .80)) if scene == "throttle" else
            ramp(p, .73, 1) if scene == "supply" else 0)
    point = ramp(p, .62, .79) if scene == "equalize" else 0
    target = blend(blend((58, 212), (82, 157), point), HANDLE, turn)
    turning = turn > .79
    pointing = point > .69
    left = technician('mechanic', 48, 1, frame, target,
                      'grip' if turning else 'press' if pointing else 'rest',
                      max(turn, point * .6), react,
                      'relief' if scene == 'throttle' and p > .64 else 'concern' if alarm else 'focused')
    return [left, right]


def technician(actor, x, face, frame, target, gesture, lean, reaction, expression):
    # The wrist resolves from the prop while the shoulder and hip shift over planted boots.
    breath = .8 * sin(frame * .075)
    hip = (x + face * (4 * lean - 1.5 * reaction), 201 + 2 * lean + .4 * breath)
    shoulder = (x + face * (4 + 8 * lean - 2 * reaction), 172 + 4 * lean - 2 * reaction + breath)
    head = (x + face * (7 + 10 * lean), 149 + 4 * lean - 3 * reaction + 1.4 * breath,
            .06 + .22 * lean - .28 * reaction)
    rear = step_foot((x - 11 * face, 241), (x - 15 * face, 241), reaction, 3)
    feet = (rear, (x + 12 * face, 242))
    pose = character_drawing(Pose(hip, shoulder, head, target), feet, gesture, actor, 0, face,
                             frame % (139 if face > 0 else 107) in (70, 71, 72),
                             reach_left=face < 0, foot_direction=face, expression=expression)
    pose['inked_face'] = .34 + .4 * reaction - .22 * lean
    return pose


def gauge(draw, label, x, y, pressure, text, *, outlet=False, radius=24):
    draw.ellipse((x - radius - 2, y - radius - 2, x + radius + 2, y + radius + 2),
                 fill="#41636a", outline=INK, width=2)
    draw.ellipse((x - radius + 2, y - radius + 2, x + radius - 2, y + radius - 2),
                 fill="#eee6c4", outline="#b3a27b", width=2)
    for tick in range(11):
        a = radians(144 + tick * 25)
        inner = radius - (10 if tick % 5 == 0 else 7)
        line(draw, ((x + inner * cos(a), y + inner * sin(a)),
                    (x + (radius - 4) * cos(a), y + (radius - 4) * sin(a))), "#566263", 1)
    if outlet:
        bounds = (x-radius+6, y-radius+6, x+radius-6, y+radius-6)
        draw.arc(bounds, start=244, end=303, fill="#689979", width=3)
        draw.arc(bounds, start=329, end=391, fill="#ca6555", width=3)
    a = radians(144 + 250 * pressure)
    line(draw, ((x - 4 * cos(a), y - 4 * sin(a)),
                (x + (radius - 6) * cos(a), y + (radius - 6) * sin(a))),
         "#bd493d" if pressure > .74 else "#2e836c", 2)
    draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill="#3d5153")
    label(x, y - radius - 11, text, CREAM, 10)


def utility(draw, label, scene, p, offset, place_character, *, draw_housing=True):
    tap, turn, outlet, regulator = state(scene, p)
    pipe(draw, ((0, 151), (176, 151), (176, 181), (192, 181)), "#9a7960", "#dcb585", 15)
    for x in (30, 106, 159):
        box(draw, (x-4, 140, x+4, 160), "#647473", INK)
        line(draw, ((x-2, 142), (x-2, 158)), "#a7b49b", 2)
    for x in (53, 194):
        pipe(draw, ((x, 142 if x < 100 else 177), (x, 124)), "#8a8070", "#d2bf9b", 6)
    gauge(draw, label, 53, 103, SUPPLY, "SUPPLY", radius=20)
    gauge(draw, label, 194, 103, outlet, "OUTLET", outlet=True, radius=27)
    if regulator and draw_housing:
        draw.rounded_rectangle((69, 137, 109, 163), radius=8, fill="#c09152", outline=INK, width=2)
        box(draw, (77, 130, 101, 145), "#766f5f", INK)
        line(draw, ((76, 140), (99, 140)), "#f7d785", 2)
        label(89, 188, "REGULATOR", GREEN, 10)
    elif not regulator:
        draw.ellipse((74, 139, 99, 163), fill="#a74634", outline=INK, width=2)
        draw.ellipse((78, 143, 95, 159), outline="#e48560", width=2)
        for i in range(4):
            a = radians(90 * i + turn * 180)
            line(draw, ((87, 151), (87 + 9 * cos(a), 151 + 9 * sin(a))), "#e48560", 2)
    # Enamel basin. The flowing stream remains below the handle and arm.
    poly(draw, ((138, 209), (203, 209), (211, 218), (197, 238), (150, 238), (132, 218)),
         "#bccfc8", "#455e5d", 2)
    draw.ellipse((138, 208, 207, 225), fill="#47676c", outline="#eeddb8", width=3)
    line(draw, ((152, 237), (153, 249)), "#69776d", 4)
    line(draw, ((195, 237), (193, 249)), "#69776d", 4)
    pipe(draw, ((175, 195), (175, 184), (180, 178), (189, 178), (190, 188)), "#7c9392", "#d2dacf", 7)
    box(draw, (188, 170, 198, 174), "#9eb5ac", INK)
    if tap > .07:
        width = round(2 + (4 if turn > .3 else 7) * tap)
        line(draw, ((190, 191), (188, 218)), CYAN, width)
        for i in range(4):
            y = 195 + (i * 6 + offset) % 24
            line(draw, ((190, y), (189, y + 3)), "#d7f6dc")
        draw.arc((178, 213, 198, 222), start=10, end=175, fill="#8ed3d1")
    elif scene in ("gauge", "equalize", "rematch") and .28 < p < .53:
        y = 192 + (offset * 3 % 24)
        draw.ellipse((188, y, 190, y + 3), fill="#a9ebe2")
    if place_character:
        place_character()


def regulator(draw, p, offset, revealed, cues):
    t = offset / FPS
    closure = ramp(p, cues['pushes'], cues['closes'] + .022) * (1 - ramp(p, cues['opens'], cues['opens'] + .068))
    # The metal body and fittings stay registered across the X-ray sweep.
    pipe(draw, ((9, 190), (74, 190), (102, 201), (184, 201), (214, 190), (275, 190)),
         "#ba824b", "#ebc790", 26)
    draw.rounded_rectangle((75, 137, 209, 224), radius=25, fill="#b18151", outline=INK, width=3)
    draw.rounded_rectangle((96, 72, 184, 166), radius=15, fill="#a77b50", outline=INK, width=3)
    box(draw, (130, 60, 151, 77), "#a19579", INK, 2)
    for x in (19, 45, 235, 260):
        box(draw, (x, 174, x + 7, 205), "#8e8067", INK)
        line(draw, ((x + 2, 176), (x + 2, 201)), "#e0b480", 2)
    if not revealed:
        for y in (92, 104, 116, 128):
            line(draw, ((107, y), (173, y)), "#bd9969", 2)
        return
    draw.rounded_rectangle((93, 154, 191, 210), radius=12, fill="#31505a", outline=INK, width=2)
    draw.rounded_rectangle((104, 80, 176, 160), radius=11, fill="#374e53", outline=INK, width=2)
    line(draw, ((24, 190), (102, 190), (113, 198), (138, 198)), "#5eafb7", 10)
    line(draw, ((143, 164), (172, 162), (188, 178), (218, 190), (257, 190)), "#3d8798", 9)
    line(draw, ((184, 175), (173, 153), (169, 145)), "#82d5d6", 4)
    dy = 132 - 17 * closure
    poly(draw, ((109, 139), (118, dy), (164, dy), (172, 139), (171, 153), (109, 153)),
         "#477e87")
    line(draw, ((107, 139), (122, dy + 2), (160, dy + 2), (174, 139)), "#a8ddbf", 4)
    spring(draw, 141, 85, dy - 2, 11, "#e7d6a6")
    disc_y = 190 - 15 * closure
    line(draw, ((141, dy + 3), (141, disc_y + 2)), "#e4b469", 4)
    box(draw, (94, 169, 129, 175), "#d6a464", INK)
    box(draw, (151, 169, 191, 175), "#d6a464", INK)
    draw.rounded_rectangle((123, disc_y, 157, disc_y + 8), radius=3, fill="#d7cba4", outline=INK)
    if closure < .97:
        path = ((26, 190), (96, 190), (112, 191), (119, (175 + disc_y) / 2),
                (140, (175 + disc_y) / 2), (140, 164), (173, 162), (186, 176), (218, 190), (256, 190))
        flow_path(draw, path, CYAN, t, width=2, marker="#e4fae2", reveal=1)
    if cues['rises'] <= p < cues['closes']:
        arrow(draw, (170, 154), (163, 129), CYAN)
    if cues['scan'] < p < cues['pushes']:
        feedback = ((189, 179), (181, 165), (174, 154), (169, 145), (164, 140))
        flow_path(draw, feedback, '#9ce9e7', t, width=2, marker=CREAM,
                  reveal=ramp(p, cues['outlet'] - .06, cues['outlet'] + .06))
    if p > cues['falls'] - .06:
        opened = ramp(p, cues['falls'] - .045, cues['falls'] + .026)
        pipe(draw, ((256, 197), (256, 222), (263, 222), (263, 232)), "#839a94", "#c5d4b9", 6)
        line(draw, ((257, 217), (268, 218 - 5 * opened)), "#e9cb8d", 3)
        if opened > .25:
            line(draw, ((263, 233), (263, 243 + (offset % 4))), CYAN, 2)
    return closure


def valve_layer(art, view, progress, offset, revealed, cues=None):
    x, y, width = view
    scale = DRAW_SIZE[0] / width
    size = MODEL_SCALE * scale
    layer = Image.new('RGBA', DRAW_SIZE)
    closure = regulator(ImageDraw.Draw(layer), progress, offset, revealed, cues or valve_cues({}))
    projected = layer.resize(tuple(round(n * size) for n in DRAW_SIZE), Image.Resampling.NEAREST)
    dest = (round(142 + (VALVE[0] - x) * scale - 142 * size),
            round(158 + (VALVE[1] - y) * scale - 190 * size))
    art.alpha_composite(projected, dest)
    return closure, dest, size


def section_shot(art, draw, label, p, offset, revealed, cues):
    view = section_view(p, cues)
    x, y, width = view
    scale = 284 / width
    pipe_y = 158 + (VALVE[1] - y) * scale
    pipe(draw, ((0, pipe_y), (284, pipe_y)), '#9a7960', '#dcb585', round(15 * scale))
    showing = revealed and p < .995
    closure, (lx, ly), model_size = valve_layer(art, view, p, offset, showing, cues)
    if .10 < p < .23:
        label(142, 39, 'PRESSURE-REDUCING VALVE', CREAM, 13)
    if showing and .17 < p < .93:
        def part(px, py):
            return (lx + model_size * px, ly + model_size * py)
        if p < cues['pushes']:
            lead(draw, label, 'OUTLET PRESSURE', (197, 77), part(171, 150), CYAN)
        elif p < cues['closes'] - .06:
            lead(draw, label, 'DIAPHRAGM', (69, 67), part(120, 132 - 17 * closure), GREEN)
            lead(draw, label, 'SPRING', (224, 75), part(150, 101), AMBER)
        else:
            lead(draw, label, 'VALVE SEAT', (216, 117), part(151, 175), AMBER)
    if showing and .23 < p < .962:
        label(142, 262, 'VALVE CLOSED' if closure > .97 else 'VALVE OPEN',
              GREEN if closure > .97 else CYAN, 13)


def paint_scene(art, draw, label, size, beat, offset, progress, revealed, *, place_character=None):
    if beat['scene'] == 'regulator':
        if offset < INSTALL_FRAMES:
            utility(draw, label, 'rematch', 0, offset, None, draw_housing=False)
            valve_layer(art, WIDE, 0, offset, False)
            label(89, 122, 'REGULATOR ADDED', CREAM, 14)
            if place_character:
                place_character()
        else:
            section_shot(art, draw, label, progress, offset, revealed, valve_cues(beat))
    elif beat['scene'] == 'rematch':
        utility(draw, label, 'rematch', progress, offset, None, draw_housing=False)
        valve_layer(art, WIDE, progress, offset, False)
        if place_character:
            place_character()
    else:
        utility(draw, label, beat['scene'], utility_progress(beat, offset), offset, place_character)
