"""Frame-stepped pump station, human operator, and two flood-gate tests."""

from functools import lru_cache
from itertools import pairwise
import math
from typing import NamedTuple

from PIL import ImageDraw

from art import lit_wall
from audio_vnext import speaker_at
from flood_gate_forest_art import bay_plate, construction, control_room_plate, corridor_plate, forest_plate
from layout_constants import FPS, PALETTE
from pixel_cutaway_beats import ease, flow_path

SCENES = {"bury", "stakes", "powered", "blackout", "float", "proof"}
TELEMETRY = "FLOOD GATE"
DRAW_SIZE = (284, 316)
MATTE = "#1D302E"
FRAME_EDGE = "#638074"

INK = "#202F31"
CREAM = "#F0E9CD"
STEEL = "#647F7F"
EDGE = "#B9CCC2"
RED, GREEN, CYAN, AMBER = (PALETTE[key] for key in ("danger", "solved", "motion", "accent"))
WATER = "#347C88"
SURFACE = "#9AD5C8"
SILL, GATE_X = 174, 171
PANEL_HEIGHT = 66
INLET_ROUTE = ((93, 190), (93, 254), (159, 254))
INLET_ARRIVAL, DEPLOY_STOP = .33, .83
TRENCH_FLOOR = 277
FLOAT_HEIGHT, FLOAT_TRAVEL, FLOAT_DRAFT = 83, 54, 12
COMPARE_RESET = 13
ARM_LENGTHS = (21, 20)
LEG_LENGTHS = (22, 21)
GATE_STANCE = ((105, 179), (134, 176))
CONTROL_STANCE = ((91, 181), (112, 178))
MAYA_STANCE = ((42, 186), (65, 183))
OUTAGE_PRESS, OUTAGE_CUT, RETRY_PRESS = .314, .572, .043
BREACH_CUT, CONTROL_RETURN, EVAC_CUT = .29, .50, .68
ROOM_BUTTON = (183, 177)


class Pose(NamedTuple):
    hip: tuple[float, float]
    shoulder: tuple[float, float]
    head: tuple[float, float, float]
    hand: tuple[float, float]


class FloatState(NamedTuple):
    inlet: float
    level: float
    top: float


GATE_REST = Pose((122, 144), (129, 115), (132, 92, .06), (137, 156))
CONTROL_REST = Pose((105, 143), (106, 114), (108, 92, .03), (112, 156))
CONTROL_PRESS = Pose((111, 145), (119, 117), (122, 95, .25), (138, 135))
WATCH_GATE = Pose((106, 143), (110, 114), (116, 92, -.07), (113, 155))
MAYA_REST = Pose((53, 149), (55, 120), (58, 98, .05), (66, 157))
MAYA_REACH = Pose((55, 148), (61, 119), (64, 97, .12), (84, 137))
GATE_POSES = (
    (.12, Pose((119, 144), (130, 117), (133, 95, .18), (166, 133))),
    (.30, Pose((120, 148), (136, 121), (141, 100, .29), (166, 143))),
    (.61, Pose((125, 155), (144, 135), (151, 115, .42), (166, 164))),
    (.78, Pose((125, 156), (145, 137), (152, 117, .47), (166, 169))),
    (.87, Pose((123, 153), (140, 130), (148, 110, .38), (151, 160))),
    (1., GATE_REST),
)
STAKES_POSES = (
    (0., GATE_REST),
    (.15, Pose((123, 143), (131, 115), (136, 94, .00), (142, 137))),
    (.27, Pose((122, 143), (129, 115), (134, 93, .07), (140, 136))),
    (.38, Pose((116, 148), (121, 119), (126, 98, .18), (131, 150))),
    (.47, Pose((104, 146), (109, 118), (113, 97, .15), (120, 153))),
    (.56, CONTROL_REST),
)
POWERED_POSES = (
    (0., CONTROL_REST),
    (.025, Pose((106, 142), (109, 113), (115, 92, .14), (113, 149))),
    (.061, Pose((109, 145), (115, 116), (120, 94, .22), (132, 138))),
    (.082, CONTROL_PRESS),
    (.125, CONTROL_PRESS),
    (.205, Pose((110, 145), (116, 115), (123, 94, .02), (126, 144))),
    (.32, WATCH_GATE),
    (.70, WATCH_GATE),
    (.75, Pose((109, 142), (112, 115), (117, 95, .10), (117, 149))),
    (.84, WATCH_GATE),
)
BLACKOUT_POSES = (
    (0., WATCH_GATE),
    (.28, WATCH_GATE),
    (.34, Pose((106, 143), (109, 113), (112, 91, .13), (113, 150))),
    (.575, Pose((108, 144), (113, 116), (117, 94, .22), (124, 143))),
    (.67, CONTROL_PRESS),
    (.735, CONTROL_PRESS),
    (.77, Pose((106, 145), (111, 117), (120, 97, .29), (126, 145))),
    (.83, Pose((99, 145), (96, 116), (102, 95, .40), (112, 140))),
    (.89, Pose((101, 144), (99, 116), (105, 95, .31), (114, 145))),
    (.96, Pose((102, 145), (102, 117), (107, 95, .26), (111, 151))),
)


def ramp(progress, start, end):
    return ease((progress - start) / (end - start))


def float_state(progress):
    inlet = ramp(progress, .22, INLET_ARRIVAL)
    deployed_top = SILL - FLOAT_TRAVEL
    deployed_level = deployed_top + FLOAT_HEIGHT - FLOAT_DRAFT
    level = TRENCH_FLOOR - (TRENCH_FLOOR - deployed_level) * ramp(progress, INLET_ARRIVAL, DEPLOY_STOP)
    level -= 34 * ramp(progress, DEPLOY_STOP, 1)
    # The gate floats at a fixed draft inside its guides until it reaches the stop.
    top = max(deployed_top, min(SILL, level + FLOAT_DRAFT - FLOAT_HEIGHT))
    return FloatState(inlet, level, top)


def blend(start, end, amount):
    return tuple(a + (b - a) * amount for a, b in zip(start, end))


def pose_at(keys, progress):
    for (start, a), (stop, b) in pairwise(keys):
        if progress <= stop:
            amount = ramp(progress, start, stop)
            return Pose(*(blend(first, second, amount) for first, second in zip(a, b)))
    return keys[-1][1]


def step_foot(start, target, progress, lift):
    x, y = blend(start, target, progress)
    return x, y - 4 * lift * progress * (1 - progress)


def poly(draw, points, fill, outline=None, width=1):
    draw.polygon([(round(x), round(y)) for x, y in points], fill=fill, outline=outline, width=width)


def line(draw, points, fill, width=1):
    draw.line([(round(x), round(y)) for x, y in points], fill=fill, width=width, joint="curve")


def box(draw, rect, color, outline=None, width=1):
    draw.rectangle(tuple(round(value) for value in rect), fill=color, outline=outline, width=width)


@lru_cache(maxsize=2)
def station_plate(size, art_top=0):
    width, height = size
    image = lit_wall(size, "#49676A", "#A5AA99")
    draw = ImageDraw.Draw(image)

    def terrain(points, color):
        poly(draw, [(x, y + art_top) for x, y in points], color)

    def detail(points, color, weight=1):
        line(draw, [(x, y + art_top) for x, y in points], color, weight)

    terrain(((0, 77), (34, 59), (52, 66), (87, 46), (113, 61), (146, 59), (183, 79),
                (width, 64), (width, 119), (0, 120)), "#698478")
    terrain(((0, 99), (51, 82), (89, 90), (125, 75), (173, 101), (width, 81),
                (width, 122), (0, 124)), "#4E756C")
    for x, y in ((7, 111), (18, 102), (38, 109), (58, 100), (113, 107), (143, 102)):
        terrain(((x - 11, y + 13), (x - 6, y + 1), (x, y - 13), (x + 10, y + 14)), "#47655A")
    box(draw, (0, 112 + art_top, width, 166 + art_top), "#617D70")
    for x in range(4, 167, 22):
        detail(((x, 118), (x, 150)), "#65746D", 2)
    detail(((0, 125), (165, 126)), "#758A79", 2)
    detail(((0, 135), (157, 136)), "#566C61")
    # Road surface runs up to the station sill. The buried cavity is exposed in the scan.
    terrain(((0, 164), (104, 163), (GATE_X, 150), (width, 145), (width, 225), (0, 238)), "#687876")
    floor = height - art_top
    terrain(((0, 194), (104, 191), (GATE_X, SILL), (width, SILL), (width, floor), (0, floor)), "#576763")
    detail(((0, 194), (104, 191), (GATE_X, SILL), (width, SILL)), "#A8A88F", 2)
    detail(((0, 210), (113, 206), (186, 189), (width, 187)), "#64766D")
    for y in range(200, floor, 7):
        for x in range((y * 13) % 12, width, 13):
            color = "#6C7A70" if (x * 17 + y * 3) % 7 < 3 else "#4F615B"
            detail(((x, y), (x + 3, y - 1)), color)
    return image


def backdrop(size, beat, offset, *, art_top=0):
    if beat.get("setting") == "forest-dam":
        scene = beat["scene"]
        progress = offset / max(1, beat["stop"] - beat["frame"] - 1)
        if scene == "blackout" and progress >= EVAC_CUT:
            return corridor_plate(size, art_top)
        if scene == "proof":
            return bay_plate(size, art_top, wet=False, gate_up=True)
        if scene == "powered" or scene == "blackout" and not BREACH_CUT <= progress < CONTROL_RETURN:
            return control_room_plate(size, art_top, scene == "powered" and progress < OUTAGE_CUT)
        return forest_plate(size, art_top, building=scene == "stakes")
    return station_plate(size, art_top)


def returning_to_opening(beat, offset):
    return beat["scene"] == "proof" and beat["stop"] - beat["frame"] - offset <= COMPARE_RESET


def crew_reaction(beat, frame):
    return beat["scene"] == "proof" and any(
        turn["speaker"] == "cole" and turn["frame"] - 3 <= frame < turn["stop"] + 3
        for turn in beat.get("turns", ())
    )


def camera_box(beat, offset):
    if beat.get("setting") == "forest-dam":
        if beat["scene"] == "stakes":
            return (11, 32, 247, 294)
        return None
    if beat["scene"] == "bury" or returning_to_opening(beat, offset):
        return (53, 34, 284, 290)
    if (beat["scene"] == "stakes" and beat.get("turns")) or crew_reaction(beat, beat["frame"] + offset):
        return (11, 37, 238, 294)
    return None


def station(draw, label, power=True, wet=False, *, bay=None):
    # Goose-neck light and flashing establish the doorway at the end of the ramp.
    box(draw, (181, 81, 283, SILL), "#a0a9a4" if bay else "#A29F8B", "#435B58", 2)
    poly(draw, ((171, 83), (185, 72), (279, 72), (283, 81), (283, 91), (174, 91)),
         "#567374", INK, 2)
    line(draw, ((181, 76), (279, 76)), "#A8B7A6", 2)
    for y in (94, 109, 124, 139, 154, 169):
        line(draw, ((182, y), (283, y)), "#777F70")
    box(draw, (203, 112, 272, SILL - 1), "#2D4544", INK, 2)
    box(draw, (208, 118, 268, SILL - 1), "#546760" if power else "#435B54")
    box(draw, (209, 123, 269, 132), "#65796E" if power else "#4B635C")
    line(draw, ((205, 165), (269, 165)), "#899587")
    box(draw, (219, 142, 260, 165), "#556F64", INK, 2)
    draw.ellipse((223, 135, 246, 158), fill="#619082", outline="#233A3B", width=2)
    draw.ellipse((230, 142, 238, 150), fill="#B9B695", outline="#2F4946")
    line(draw, ((245, 146), (251, 146), (251, 136), (262, 136)), "#B59861", 4)
    box(draw, (253, 151, 262, 161), "#BB9469", "#594F3F")
    box(draw, (213, 96, 268, 105), "#5F706A", "#415B58")
    label(241, 100, "DAM CONTROL" if bay else "PUMP STATION", CREAM, 9)
    if bay:
        box(draw, (182, 107, 201, 123), "#aa6b43" if bay == "A" else "#40817c", INK)
        label(192, 115, bay, CREAM, 11)
    box(draw, (171, 170, 283, SILL), "#909785", "#4A625D")
    if wet:
        line(draw, ((210, 169), (256, 169)), SURFACE)


def gate(draw, top, powered=False, grip=False):
    bottom = min(SILL, top + PANEL_HEIGHT)
    if top < SILL:
        box(draw, (GATE_X - 7, top, GATE_X + 8, bottom), "#7B938C", "#2F4D49", 2)
        if bottom - top >= 6:
            box(draw, (GATE_X - 5, top + 4, GATE_X + 2, bottom - 1), "#A1B5A6")
            box(draw, (GATE_X + 3, top + 4, GATE_X + 6, bottom - 1), "#748B81")
        if powered and bottom - top >= 9:
            line(draw, ((GATE_X - 4, top + 7), (GATE_X + 4, top + 7)), "#D9AA5C", 2)
        for y in range(round(top) + 16, round(bottom) - 2, 14):
            line(draw, ((GATE_X - 4, y), (GATE_X + 5, y)), "#536F67")
    if grip:
        line(draw, ((GATE_X - 5, top), (GATE_X - 5, top - 4), (GATE_X + 4, top - 4),
                    (GATE_X + 4, top)), "#29433F", 2)


def threshold(draw):
    box(draw, (GATE_X - 13, SILL - 3, GATE_X + 14, SILL + 2), "#2B4544")
    line(draw, ((GATE_X - 12, SILL + 1), (GATE_X + 13, SILL + 1)), "#A3A996")
    box(draw, (82, 188, 105, 191), "#354C48")
    for x in range(85, 106, 4):
        line(draw, ((x, 188), (x, 191)), "#788A7D")


def joint(start, target, lengths, bend):
    """Return the joint and reachable end of a two-segment limb."""
    upper, lower = lengths
    dx, dy = target[0] - start[0], target[1] - start[1]
    distance = math.hypot(dx, dy)
    ux, uy = (dx / distance, dy / distance) if distance else (1, 0)
    reach = max(abs(upper - lower) + .5, min(upper + lower - .5, distance))
    along = (upper ** 2 - lower ** 2 + reach ** 2) / (2 * reach)
    across = bend * math.sqrt(max(0, upper ** 2 - along ** 2))
    return ((start[0] + along * ux - across * uy, start[1] + along * uy + across * ux),
            (start[0] + reach * ux, start[1] + reach * uy))


# Each drawing defines the wrist offset from the contact point and the visible hand contour.
HANDS = {
    "grip": ((-6, 2), ((-7, 0), (-4, -3), (0, -4), (3, -2), (3, 2),
                       (0, 4), (-4, 4), (-7, 3))),
    "press": ((-8, 2), ((-8, 0), (-4, -2), (-1, -2), (0, -1), (0, 1),
                        (-3, 1), (-3, 4), (-6, 5), (-8, 4))),
    "open": ((-6, 2), ((-7, 0), (-4, -3), (0, -4), (2, -3), (0, -1),
                       (3, -1), (3, 1), (0, 2), (-2, 4), (-6, 4))),
    "rest": ((-1, -6), ((-4, -6), (1, -7), (4, -3), (3, 2), (0, 4),
                        (-3, 3), (-4, 0))),
}


def character_poses(beat, frame):
    scene = beat["scene"]
    offset = frame - beat["frame"]
    remaining = beat["stop"] - frame
    progress = offset / max(1, beat["stop"] - beat["frame"] - 1)
    if beat.get("setting") == "forest-dam":
        return forest_characters(beat, offset, progress)
    blink = False
    reacting = crew_reaction(beat, frame)
    if scene == "bury" or returning_to_opening(beat, offset):
        progress = .12 + .88 * progress if scene == "bury" else .12 - remaining / 150
        pose = pose_at(GATE_POSES, progress)
        release = ramp(progress, .78, .87)
        hand = blend((GATE_X - 5, buried_gate_top(progress) - 4), pose.hand, release)
        pose = pose._replace(hand=hand)
        shape = "grip" if progress <= .78 else "open" if progress <= .91 else "rest"
        feet = GATE_STANCE
    elif scene == "stakes":
        rear_step = ramp(progress, .31, .40)
        front_step = ramp(progress, .42, .51)
        feet = (step_foot(GATE_STANCE[0], CONTROL_STANCE[0], rear_step, 6),
                step_foot(GATE_STANCE[1], CONTROL_STANCE[1], front_step, 7))
        pose = pose_at(STAKES_POSES, progress)
        shape = "open" if .07 < progress < .31 else "rest"
        blink = .275 < progress < .287
    elif scene == "powered":
        pose = pose_at(POWERED_POSES, progress)
        shape = "press" if .045 < progress < .18 else "rest"
        feet = CONTROL_STANCE
    elif scene == "blackout":
        pose = pose_at(BLACKOUT_POSES, progress)
        shape = "press" if .61 < progress < .76 else "open" if .78 < progress < .91 else "rest"
        feet = CONTROL_STANCE
        blink = .32 < progress < .33
    elif reacting:
        pose = GATE_REST._replace(head=(128, 92, .02), hand=(135, 153))
        shape, feet = "rest", GATE_STANCE
    else:
        return []

    turn = speaker_at(beat, frame)
    talking = turn["speaker"] if turn else None
    mouth = turn["mouth"][frame - turn["frame"]] if turn else 0
    facing = 1
    if beat.get("turns"):
        if scene == "stakes" and .045 < progress < .94:
            facing = -1 if .06 < progress < .925 else 0
        if scene == "powered" and progress > .39:
            facing = -1 if progress > .41 else 0
        if scene == "blackout" and progress > .81:
            facing = -1 if progress > .83 else 0
        if reacting:
            facing = -1
    cole = character_drawing(pose, feet, shape, "cole", mouth if talking == "cole" else 0, facing, blink)
    if not ((scene in ("stakes", "powered", "blackout") and beat.get("turns")) or reacting):
        return [cole]

    gesture = 0
    if talking == "maya":
        gesture = ramp(frame, turn["frame"], turn["frame"] + 8)
        gesture *= 1 - ramp(frame, turn["stop"] - 10, turn["stop"])
    maya_pose = Pose(*(blend(a, b, gesture) for a, b in zip(MAYA_REST, MAYA_REACH)))
    if scene == "blackout" and progress > .68:
        weight = ramp(progress, .68, .79)
        maya_pose = maya_pose._replace(head=blend(maya_pose.head, (55, 101, .34), weight))
    maya = character_drawing(maya_pose, MAYA_STANCE, "open" if gesture > .3 else "rest",
                             "maya", mouth if talking == "maya" else 0, 1, False)
    return [maya, cole]


def forest_characters(beat, offset, progress):
    scene = beat["scene"]
    blink = offset % 127 in (65, 66, 67)
    if scene == "bury":
        recoil = ramp(progress, .46, .61)
        back = ramp(progress, .57, .75)
        front = ramp(progress, .77, .97)
        feet = (step_foot((62, 185), (46, 185), back, 9),
                step_foot((85, 183), (66, 183), front, 7))
        x = (feet[0][0] + feet[1][0]) / 2
        lean = 6 - 11 * recoil + 4 * (1 - back) * front
        pose = Pose((x, 149 + 2 * recoil), (x + lean, 119), (x + lean + 5, 96, .20 + .2 * recoil),
                    (x + 10 + 9 * recoil, 156 - 10 * recoil))
        return [character_drawing(pose, feet, "open" if .5 < progress < .79 else "rest",
                                  "cole", 0, 1, blink, expression="alarm" if recoil > .5 else "focused")]
    if scene == "stakes":
        maya_reach = ramp(progress, .16, .28) * (1 - ramp(progress, .38, .50))
        cole_reach = ramp(progress, .41, .56) * (1 - ramp(progress, .74, .87))
        shake = .16 * math.sin(progress * 116) * ramp(progress, .34, .38) * (1 - ramp(progress, .43, .48))
        look = ramp(progress, .76, .84) * (1 - ramp(progress, .90, .96))
        maya_pose = Pose((66, 148), (72 + 9 * maya_reach, 117 + 3 * maya_reach),
                         (76 + 9 * maya_reach, 96 + 3 * maya_reach, .15 + .23 * maya_reach - .22 * look),
                         blend((82, 154), (109, 147), maya_reach))
        trace = blend((150, 146), (134, 149), ramp(progress, .57, .74))
        cole_pose = Pose((171, 144), (170 - 10 * cole_reach, 114 + 6 * cole_reach),
                         (167 - 9 * cole_reach, 92 + 6 * cole_reach, .12 + .24 * cole_reach + shake - .2 * look),
                         blend((157, 151), trace, cole_reach))
        maya = character_drawing(maya_pose, ((53, 187), (76, 183)), "press" if maya_reach > .45 else "rest",
                                 "maya", 0, 1, blink, expression="firm")
        cole = character_drawing(cole_pose, ((189, 176), (157, 179)), "press" if cole_reach > .45 else "rest",
                                 "cole", 0, -1, False, reach_left=True, foot_direction=-1, expression="focused")
        return [maya, cole]
    if scene == "proof":
        settle = ramp(progress, .28, .68)
        cole_pose = Pose((155, 197), (153 - 2 * settle, 166 + 2 * settle),
                         (149, 143 + 2 * settle + .7 * math.sin(offset * .1), .12),
                         (143, 205 + settle))
        maya_pose = Pose((228, 199), (224 - 3 * (1 - settle), 170 + 2 * settle),
                         (219, 147 + 2 * settle, .32 - .17 * settle),
                         blend((197, 184), (218, 211), settle))
        cole = character_drawing(cole_pose, ((169, 235), (145, 235)), "rest", "cole", 0, -1, blink,
                                 reach_left=True, foot_direction=-1,
                                 expression="relief" if settle > .5 else "concern")
        maya = character_drawing(maya_pose, ((242, 236), (217, 237)), "grip" if settle < .48 else "rest",
                                 "maya", 0, -1, False, reach_left=True, foot_direction=-1,
                                 expression="relief" if settle > .55 else "focused")
        return [cole, maya]
    if scene == "blackout" and progress >= EVAC_CUT:
        walk = (progress - EVAC_CUT) / (1 - EVAC_CUT)
        return [passage_engineer("cole", ramp(walk, .10, 1), 14),
                passage_engineer("maya", ramp(walk, 0, .96), 55)]
    if scene == "blackout" and BREACH_CUT <= progress < CONTROL_RETURN or scene == "float":
        return []
    if scene in ("powered", "blackout"):
        contact = OUTAGE_PRESS if scene == "powered" else RETRY_PRESS
        press = ramp(progress, contact - .17, contact) * (1 - ramp(progress, contact + .04, contact + .20))
        outage = scene == "blackout" or progress >= OUTAGE_CUT
        signal = ramp(progress, CONTROL_RETURN, .60) if scene == "blackout" else 0
        watch = ramp(progress, OUTAGE_CUT, .75) if scene == "powered" else 1
        maya_pose = Pose((149 + 7 * press, 187), (151 + 13 * press, 158 + 2 * press),
                         (154 + 14 * press, 135 + 2 * press, .08 + .17 * press - .24 * signal),
                         blend((158, 196 - 15 * watch), ROOM_BUTTON, press))
        cole_pose = Pose((76, 186), (80 + 4 * signal, 157),
                         (85 + 4 * signal, 134, -.14 + .26 * signal),
                         blend((88, 193), (119, 160), signal))
        maya = character_drawing(maya_pose, ((136, 224), (159, 224)), "press" if press > .45 else "rest",
                                 "maya", 0, 1, blink, expression="concern" if outage else "focused")
        cole = character_drawing(cole_pose, ((64, 223), (87, 223)), "press" if signal > .4 else "rest",
                                 "cole", 0, 1, False, expression="alarm" if signal > .5 else
                                 "concern" if outage else "focused")
        return [maya, cole]
    return []


def passage_engineer(actor, progress, entry):
    steps = progress * 10
    step = min(9, int(steps))
    feet = []
    for index, separation in enumerate((0, 17)):
        x = entry + separation + 34 * ((step + 1 - index) // 2)
        foot = (x, 231)
        if step % 2 == index:
            foot = step_foot(foot, (x + 34, 231), ease(steps - step), 7)
        feet.append(foot)
    center = (feet[0][0] + feet[1][0]) / 2
    arm_swing = math.cos(steps * math.pi)
    lift = math.sin((steps - step) * math.pi)
    pose = Pose((center, 194 + 2 * lift), (center + 6, 165 + 2 * lift),
                (center + 11, 142 + 2 * lift, .15),
                (center + 10 + 13 * arm_swing, 200 - 7 * abs(arm_swing)))
    return character_drawing(pose, feet, "rest", actor, 0, 1, False, expression="focused")

def character_drawing(pose, feet, shape, actor, mouth, facing, blink, *, reach_left=False,
                      foot_direction=1, expression="focused"):
    legs = []
    for shift, ankle in zip((-4, 3), feet):
        root = (pose.hip[0] + shift * foot_direction, pose.hip[1])
        knee, end = joint(root, ankle, LEG_LENGTHS, -foot_direction)
        legs.append((root, knee, end, ankle))
    (wrist_x, wrist_y), outline = HANDS[shape]
    if reach_left:
        wrist_x = -wrist_x
        outline = tuple((-x, y) for x, y in outline)
    target = (pose.hand[0] + wrist_x, pose.hand[1] + wrist_y)
    elbow, wrist = joint(pose.shoulder, target, ARM_LENGTHS, -1 if reach_left else 1)
    hand = (wrist[0] - wrist_x, wrist[1] - wrist_y)
    return {"hip": pose.hip, "shoulder": pose.shoulder, "head": pose.head, "legs": legs,
            "arm": (pose.shoulder, elbow, wrist), "hand": hand, "outline": outline, "blink": blink,
            "actor": actor, "mouth": mouth, "facing": facing, "foot_direction": foot_direction,
            "expression": expression}


def rain(draw, time, strength):
    count = round(34 * strength)
    for i in range(count):
        x = (i * 47 + int(time * 32)) % 284
        y = (i * 33 + int(time * 104)) % 158
        if x < 165 or y < 70:
            line(draw, ((x, y), (x - 2, y + 7)), "#A7BBB0" if i % 7 == 0 else "#829D92")


def water(draw, surface, time, blocked=True, *, front=None):
    # The dry-side sill stands above the low inlet on the approach.
    stop = min(GATE_X - 6, 104 + (191 - surface) * 3) if blocked else 284
    if front is not None:
        stop = min(stop, front)
    stop = max(25, stop)
    top = [(x, surface + 2 * math.sin(x * .062 + time * 5))
           for x in range(0, round(stop), 6)]
    end = (stop, surface + 2 * math.sin(stop * .062 + time * 5))
    poly(draw, (*top, end, (stop, SILL + 14 if not blocked else 193), (0, 208)), WATER)
    line(draw, (*top, end), SURFACE, 2)
    for i in range(19):
        x = (i * 37 + int(time * 24)) % max(26, round(stop))
        y = surface + 4 + (i * 11) % 14
        if x < stop - 9 and (blocked or x < GATE_X or y < SILL + 13):
            line(draw, ((x, y), (x + 3 + i % 5, y - 1)), "#77AEAA")


def control(draw, powered, pressed):
    box(draw, (143, 124, 145, 171), "#4D6260", "#3C4E4D")
    box(draw, (128, 113, 151, 144), "#687E74", INK, 2)
    box(draw, (133, 118, 146, 129), "#2B4441")
    draw.ellipse((137, 120, 143, 126), fill=GREEN if powered else "#505D56")
    draw.ellipse((134, 132, 141, 139), fill="#B67051" if pressed else "#D6AC63", outline=INK)
    line(draw, ((150, 140), (156, 147), (156, 167), (GATE_X - 8, 170)), "#59635A", 2)


def buried_gate_top(progress):
    return 137 + 36 * ramp(progress, -.02, .765)


def bury(draw, label, progress, time, place_character):
    top = buried_gate_top(progress)
    station(draw, label)
    threshold(draw)
    gate(draw, top, grip=True)
    water(draw, 190 - progress * 2, time)
    if place_character:
        place_character()
    rain(draw, time, .45)


def chamber(draw, state, time):
    poly(draw, ((4, 195), (104, 192), (GATE_X, SILL + 2), (282, SILL + 2),
                (282, 302), (4, 302)), "#74695B", "#344A47", 2)
    for y in range(204, 299, 10):
        for x in range(10 + y % 9, 274, 15):
            line(draw, ((x, y), (x + 4, y - 1)), "#655D52")
    box(draw, (149, SILL + 1, 194, 282), "#3A5250", "#B1AD91", 2)
    box(draw, (154, SILL + 3, 189, TRENCH_FLOOR), "#274442")
    level = max(SILL + 3, round(state.level))
    if level < TRENCH_FLOOR:
        box(draw, (155, level, 188, TRENCH_FLOOR), WATER)
        line(draw, ((155, level), (188, level)), SURFACE, 2)
    line(draw, ((153, SILL + 2), (153, TRENCH_FLOOR)), "#8FA49A", 2)
    line(draw, ((191, SILL + 2), (191, TRENCH_FLOOR)), "#8FA49A", 2)
    line(draw, INLET_ROUTE, "#3C5550", 15)
    line(draw, INLET_ROUTE, "#203B3A", 9)
    flow_path(draw, INLET_ROUTE, WATER, time * .8, width=3, marker=SURFACE, reveal=state.inlet)
    if state.inlet == 1 and level > INLET_ROUTE[-1][1]:
        x, y = INLET_ROUTE[-1]
        line(draw, ((x, y), (x, level)), WATER, 4)
        ripple = y + round((time * 4 % 1) * (level - y))
        line(draw, ((x, ripple), (x, min(ripple + 3, level))), SURFACE)
    panel_bottom = state.top + FLOAT_HEIGHT
    box(draw, (GATE_X - 7, SILL + 2, GATE_X + 8, panel_bottom), "#A0B3A4", INK, 2)
    box(draw, (GATE_X - 3, SILL + 4, GATE_X + 4, panel_bottom - 6), "#617D76")


def comparison(draw, label, time, progress):
    label(142, 12, "SAME WATER LEVEL  /  SAME BLACKOUT", CREAM, 12)
    flood = ramp(progress, .03, .42)
    front = round(15 + 252 * flood)
    lift = ramp(flood, .22, .58)
    for row, floats in enumerate((False, True)):
        y = 28 + 133 * row
        draw.rounded_rectangle((10, y, 273, y + 119), radius=9, fill="#344E47", outline="#71867A", width=2)
        box(draw, (14, y + 30, 269, y + 101), "#738279")
        box(draw, (15, y + 89, 268, y + 104), "#998E73")
        box(draw, (184, y + 31, 248, y + 89), "#435952", "#455E54", 2)
        box(draw, (193, y + 44, 239, y + 88), "#687D70", "#3A554B", 2)
        box(draw, (208, y + 71, 231, y + 88), "#866B4C", "#4B5144")
        line(draw, ((212, y + 74), (228, y + 74)), "#C3A66D", 2)
        label(85, y + 14, "FLOATING" if floats else "POWERED", CREAM, 12)
        surface = y + round(93 - 23 * flood)
        stop = min(front, 151) if floats else front
        if stop > 15 and surface <= y + 91:
            box(draw, (15, surface, stop, y + 91), WATER)
            line(draw, ((15, surface), (stop, surface)), "#98A493")
            for x in range(17, stop - 7, 14):
                ripple = round(2 * math.sin(x * .08 + time * 5))
                line(draw, ((x, surface + ripple), (x + 7, surface + ripple)), SURFACE)
        if floats:
            top = y + round(93 - 44 * lift)
            box(draw, (149, top, 160, y + 93), "#A2B5A8", "#334C45", 2)
            if top < y + 85:
                line(draw, ((152, top + 3), (152, y + 88)), "#D3CDB0", 2)
        else:
            line(draw, ((147, y + 89), (162, y + 89)), "#B6C1AB", 2)
        if front >= 220:
            label(222, y + 14, "DRY" if floats else "FLOODED", GREEN if floats else RED, 13)


def draw_control_room(draw, label, time, progress, powered, pressed, exiting):
    label(141, 35, "DAM CONTROL ROOM", CREAM, 11)
    level = 145 - 17 * progress
    front = 91 + 171 * progress
    wave = [(x, level + math.sin(x * .12 + time * 5)) for x in range(18, round(front), 5)]
    poly(draw, (*wave, (front, level + 1), (front, 147), (18, 147)), "#358fa3")
    line(draw, (*wave, (front, level + 1)), "#85c9c9")
    for i in range(11):
        x = 20 + (i * 41 + int(time * 24)) % max(22, round(front) - 27)
        y = min(145, level + (i % 3) * 3 + 2)
        line(draw, ((x, y), (x + 6, y)), "#78b8be")
    box(draw, (212, 103, 251, 137), "#839295", "#385263")
    box(draw, (215, 113, 248, 140), "#596f75", "#314c57")
    line(draw, ((215, 141), (249, 141)), "#c0c4ad", 2)
    label(231, 108, "BAY A", CREAM, 7)
    if front > 215:
        line(draw, ((214, 142), (min(249, front), 142)), "#7bbbba", 2)
    for i in range(13):
        x = 21 + (i * 39 + int(time * 28)) % 235
        y = 75 + (i * 19 + int(time * 57)) % 61
        line(draw, ((x, y), (x - 1, y + 5)), "#aec9c5")
    for x in (99, 177):
        box(draw, (x, 68, x + 4, 150), "#334f59")
        line(draw, ((x, 71), (x, 149)), "#6d8990")
    box(draw, (198, 158, 237, 176), "#1d3240", "#799090")
    for x, y in ((204, 165), (212, 165), (220, 165), (228, 165)):
        box(draw, (x, y, x + 4, y + 4), GREEN if powered else "#3d535d")
    x, y = ROOM_BUTTON
    draw.ellipse((x - 4, y - 3, x + 4, y + 3), fill="#a36d4a" if pressed else "#e3ad65", outline=INK)
    if not powered:
        label(218, 194, "POWER OFF", "#f78269", 9)
    if exiting:
        label(238, 52, "EXIT  >", "#c9e1ac", 9)


def forest_scene(draw, label, beat, offset, progress, revealed, place_character):
    scene = beat["scene"]
    time = offset / FPS
    if scene == "bury":
        station(draw, label, bay="B")
        runoff = ramp(progress, .06, .64)
        water(draw, 192 - 3 * runoff, time, front=43 + 56 * runoff)
        threshold(draw)
        if runoff > .78:
            x = 89 + int(time * 7) % 9
            line(draw, ((x, 186), (x + 5, 184)), "#b1dcd1")
        if place_character:
            place_character()
        rain(draw, time, .49)
        return

    if scene == "stakes":
        construction(draw, label)
        for i in range(6):
            x = (19 + i * 39 + round(time * 7)) % 282
            y = 36 + i * 12 + 2 * math.sin(time + i)
            line(draw, ((x, y), (x + 2, y - 1)), "#b3b97a")
        if place_character:
            place_character()
        return

    if scene == "float":
        station(draw, label, power=False, bay="B")
        state = float_state(progress)
        if revealed:
            chamber(draw, state, time)
        water(draw, 192 - 17 * ramp(progress, .14, .52) - 29 * ramp(progress, .51, .91), time)
        threshold(draw)
        gate(draw, state.top)
        if revealed:
            if progress < INLET_ARRIVAL:
                line(draw, ((52, 215), (77, 215), (86, 198)), SURFACE)
                label(38, 213, "INLET", CREAM, 12)
            elif state.top == SILL:
                line(draw, ((208, 246), (196, 246), (186, 252)), SURFACE)
                label(232, 241, "TRENCH FILLS", CREAM, 11)
            elif progress < DEPLOY_STOP:
                line(draw, ((215, 237), (211, 237), (182, 225)), CYAN)
                label(237, 235, "GATE FLOATS", CREAM, 11)
            else:
                label(236, 201, "DRY SIDE", GREEN, 12)
        rain(draw, time, .57)
        return

    if scene == "blackout" and progress >= EVAC_CUT:
        label(129, 66, "RAISED PASSAGE", CREAM, 12)
        label(248, 96, "BAY B", CREAM, 9)
        for left in (22, 93, 164):
            for i in range(3):
                x = left + (i * 18 + int(time * 26)) % 42
                y = 172 + i * 5
                line(draw, ((x, y), (x + 7, y - 1)), "#7dc4c5")
        if place_character:
            place_character()
        return

    if scene == "blackout" and BREACH_CUT <= progress < CONTROL_RETURN:
        station(draw, label, power=False, bay="A")
        label(226, 52, "MAYA'S BAY", CREAM, 13)
        breach = ramp(progress, BREACH_CUT, CONTROL_RETURN - .04)
        water(draw, 178 - breach * 5, time, blocked=False, front=170 + 94 * breach)
        threshold(draw)
        spill = 169 + 85 * breach
        if spill > 204:
            poly(draw, ((173, 181), (203, 173), (spill - 16, 169), (spill, 168),
                        (spill + 4, 174), (228, 183), (179, 190)), "#438ea0")
            line(draw, ((202, 174), (spill - 14, 169), (spill, 168)), "#a2d5cf", 2)
        for i in range(12):
            x = 162 + (i * 23 + int(time * 33)) % round(16 + 89 * breach)
            y = 178 + (i * 13) % 13
            line(draw, ((x, y), (x + 5, y - 1)), "#7dc4c5")
        rain(draw, time, .65)
        return

    if scene in ("powered", "blackout"):
        powered = scene == "powered" and progress < OUTAGE_CUT
        press_at = OUTAGE_PRESS if scene == "powered" else RETRY_PRESS
        flood = .43 + .57 * ramp(progress, 0, OUTAGE_CUT) if scene == "powered" else 1
        draw_control_room(draw, label, time, flood, powered, press_at <= progress <= press_at + .04,
                          scene == "blackout" and progress >= CONTROL_RETURN)
        if place_character:
            place_character()
        return

    label(142, 32, "COLE'S BAY", CREAM, 13)
    for i in range(7):
        x = 29 + (i * 17 + int(time * 29)) % 88
        y = 143 + (i * 3) % 10
        line(draw, ((x, y), (x + 7, y - 1)), "#9ad3d1")
    line(draw, ((177, 211), (177, 184), (207, 184), (207, 218)), "#546e70", 4)
    line(draw, ((177, 182), (207, 182)), "#aec5ae", 2)
    if place_character:
        place_character()


def draw_scene(draw, label, size, beat, offset, progress, revealed, *, place_character=None):
    if beat.get("setting") == "forest-dam":
        forest_scene(draw, label, beat, offset, progress, revealed, place_character)
        return
    scene = beat["scene"]
    time = offset / FPS
    remaining = beat["stop"] - beat["frame"] - offset
    if scene == "bury":
        bury(draw, label, .12 + .88 * progress, time, place_character)
        return
    if returning_to_opening(beat, offset):
        bury(draw, label, .12 - remaining / 150, -remaining / FPS, place_character)
        return
    if scene == "proof":
        if crew_reaction(beat, beat["frame"] + offset):
            station(draw, label, power=False)
            threshold(draw)
            water(draw, 146, time)
            gate(draw, float_state(1).top)
            if place_character:
                place_character()
            rain(draw, time, .52)
            return
        comparison(draw, label, time, progress)
        rain(draw, time, .15)
        return

    threshold(draw)
    if scene == "stakes":
        station(draw, label)
        top = 169
        gate(draw, top)
        water(draw, 190 - progress * 1.5, time)
        if place_character:
            place_character()
        label(139, 235, "KEEP THE EQUIPMENT DRY", CREAM, 13)
        rain(draw, time, .45)
    elif scene in ("powered", "blackout"):
        alive = scene == "powered" or progress < .28
        station(draw, label, power=alive, wet=scene == "blackout" and progress >= .69)
        pressed = .082 <= progress <= .125 if scene == "powered" else .67 <= progress <= .735
        control(draw, scene == "powered" and progress >= .105 or scene == "blackout" and alive, pressed)
        top = SILL - 50 * ramp(progress, .105, .36) if scene == "powered" else SILL
        gate(draw, top, powered=True)
        if scene == "blackout":
            surface = 190 - 28 * ramp(progress, .08, .91)
            water(draw, surface, time, blocked=progress < .69)
        if place_character:
            place_character()
        caption = "GATE READY" if scene == "powered" and progress >= .36 else ("POWER OFF" if not alive else "POWERED GATE")
        label(142, 235, caption, GREEN if caption == "GATE READY" else RED if not alive else CREAM, 14)
        rain(draw, time, .68 if scene == "blackout" else .52)
    elif scene == "float":
        station(draw, label, power=False)
        state = float_state(progress)
        if revealed:
            chamber(draw, state, time)
        threshold(draw)
        water(draw, 192 - 46 * ramp(progress, .18, .91), time)
        gate(draw, state.top)
        rain(draw, time, .52)
        if revealed:
            if progress < INLET_ARRIVAL:
                line(draw, ((51, 215), (76, 215), (86, 198)), SURFACE)
                label(38, 214, "INLET", CREAM, 12)
            elif state.top == SILL:
                line(draw, ((208, 246), (196, 246), (186, 252)), SURFACE)
                label(232, 241, "FILLING", CREAM, 12)
            elif progress < DEPLOY_STOP:
                line(draw, ((215, 237), (211, 237), (182, 225)), CYAN)
                label(239, 236, "FLOATS", CREAM, 12)
            else:
                label(236, 202, "DRY SIDE", GREEN, 12)
