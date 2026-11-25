"""Show how adding an idler reverses the output of a pair of spur gears."""

from lab_test import LabTest, MONO, disc, point_at, screw, travel
from pixel_experiments import arc_arrow, box
from ratchet import AMBER, GLINT, MINT, NAVY, PAPER, STEEL


AXIS = 37
DRIVE = (101, 224)
TEETH = 20
IDLER_TEETH = 14
PITCH = 43.5
IDLER_PITCH = PITCH * IDLER_TEETH / TEETH
DIRECT = point_at(DRIVE, 2 * PITCH, AXIS)
MIDDLE = point_at(DRIVE, PITCH + IDLER_PITCH, AXIS)
OUTPUT = point_at(DRIVE, 2 * (PITCH + IDLER_PITCH), AXIS)
CONTACT = point_at(DRIVE, PITCH, AXIS)
SECOND_CONTACT = point_at(MIDDLE, IDLER_PITCH, AXIS)
TOOTH_ANGLE = 360 / TEETH


def gear(draw, center, pitch, teeth, angle, marker, color, *, crank=False):
    step = 360 / teeth
    profile = [(point_at(center, pitch + height, angle + (tooth + part) * step))
               for tooth in range(teeth)
               for part, height in ((-.5, -4.7), (-.31, -4.7), (-.18, 4), (.18, 4), (.31, -4.7))]
    draw.polygon([(x + 2, y + 5) for x, y in profile], fill="#142331")
    draw.polygon(profile, fill="#658197", outline="#9ab4be")
    for tooth in range(teeth):
        at = angle + tooth * step
        edge = "#cee0df" if 170 <= at % 360 <= 317 else "#304e61"
        draw.line((point_at(center, pitch + 3.5, at - .16 * step),
                   point_at(center, pitch + 3.5, at + .16 * step)), fill=edge, width=2)

    disc(draw, center, pitch - 6, "#3d566b", "#b0c5c8")
    disc(draw, center, pitch - 10, "#21384a", "#647d90")
    for spoke in range(5):
        direction = angle + spoke * 72
        lug = point_at(center, pitch - 15, direction)
        draw.line((center, lug), fill="#102233", width=9)
        draw.line((center, lug), fill="#547187", width=6)
        disc(draw, lug, 2, "#8da7b2")
    disc(draw, center, 11, "#92a9b2", "#d0dddd")
    disc(draw, center, 7, "#293d4e", "#5b7688")
    screw(draw, center, 3)
    if marker is not None:
        mark = point_at(center, pitch - 6, marker)
        draw.line((point_at(center, pitch - 18, marker), mark), fill=color, width=4)
        draw.line((point_at(center, pitch - 18, marker + 1), mark), fill=PAPER)
    if crank:
        grip = point_at(center, pitch - 16, marker)
        draw.line((center, grip), fill="#182a37", width=10)
        draw.line((center, grip), fill=STEEL, width=7)
        disc(draw, grip, 8, "#182a37", "#93adb7")
        disc(draw, (grip[0] - 1, grip[1] - 2), 4, AMBER, GLINT)


def gear_bed(draw):
    box(draw, (37, 172, 313, 424), "#0b1725", bevel=13)
    box(draw, (34, 163, 309, 416), "#3c5568", "#72909e", bevel=13)
    box(draw, (46, 175, 297, 403), "#1b2c3b", "#152635", bevel=9)
    draw.line((47, 404, 292, 404), fill="#506b7d")
    for y in range(189, 398, 13):
        for x in range(57, 288, 13):
            draw.point((x, y), fill="#385264")
    for x, y in ((45, 174), (298, 174), (45, 403), (298, 403)):
        screw(draw, (x, y))
    a, b = point_at(DRIVE, -21, AXIS), point_at(OUTPUT, 25, AXIS)
    draw.line((a, b), fill="#0c1a29", width=31)
    draw.line((a, b), fill="#597286", width=24)
    draw.line((a, b), fill="#172e40", width=14)
    draw.line((a, b), fill="#3f5d72", width=4)
    for center in (DRIVE, DIRECT, MIDDLE, OUTPUT):
        disc(draw, center, 9, "#162838", "#7c95a3")
        screw(draw, center, 4)


def mesh_mark(draw, center, radius):
    x, y = center
    disc(draw, center, radius, None, AMBER)
    for angle in (15, 105, 195, 285):
        draw.line((point_at(center, radius + 2, angle), point_at(center, radius + 6, angle)), fill=AMBER)
    draw.point((round(x), round(y)), fill=PAPER)


class IdlerShort(LabTest):
    def __init__(self, story, narration):
        super().__init__(story, narration)
        self.highlight = self.on("one contact")
        self.first_mesh = self.on("flips twice")
        self.second_mesh = self.on("twice")
        self.seat = self.first_mesh - .12
        self.replay = self.on("same speed")
        self.result = self.on("turns clockwise too")

    def spin(self, time):
        trial_duration = 3.75
        if time < self.starts[3]:
            main = 288 * travel(time, -.26, -.26 + trial_duration)
            slow = 72 * travel(time, self.starts[1] - .44, self.starts[2] - .28)
            return main + slow
        return 288 * travel(time, self.replay, self.replay + trial_duration)

    def camera(self, time):
        push = travel(time, self.starts[1], self.starts[1] + .69)
        release = travel(time, self.starts[2] - .69, self.starts[2])
        return CONTACT, push * (1 - release), 1.87

    def draw_rig(self, draw, time, shot):
        gear_bed(draw)
        advance = travel(time, self.starts[2] + .07, self.starts[2] + 1.03)
        follower = tuple(a + (b - a) * advance for a, b in zip(DIRECT, OUTPUT))
        idler_in = travel(time, self.starts[2] + .45, self.seat)
        idler = point_at(MIDDLE, (1 - idler_in) * 152, AXIS - 90)
        angle = self.spin(time)
        follower_angle = angle if shot == 3 else -angle
        phase = AXIS + (1 - advance) * TOOTH_ANGLE / 2

        gear(draw, DRIVE, PITCH, TEETH, AXIS + angle, angle - 90, AMBER, crank=True)
        gear(draw, follower, PITCH, TEETH, phase + follower_angle, follower_angle - 90, MINT)
        if shot >= 2:
            gear(draw, idler, IDLER_PITCH, IDLER_TEETH,
                 AXIS + 180 / IDLER_TEETH - angle * TEETH / IDLER_TEETH, None, None)

        guard = travel(time, self.starts[1] + .13, self.starts[1] + .83)
        if guard < 1:
            self.draw_guard(draw, guard)
        if self.highlight <= time < self.starts[2] - .37:
            mesh_mark(draw, CONTACT, 9 + (2 if time < self.highlight + .20 else 0))
        if self.first_mesh <= time < self.starts[3]:
            mesh_mark(draw, CONTACT, 9)
        if self.second_mesh <= time < self.starts[3]:
            mesh_mark(draw, SECOND_CONTACT, 9)

        if shot != 1:
            self.area.text(draw, (53, 310), "CRANK", 16, AMBER, face=MONO)
            self.area.text(draw, (follower[0], follower[1] + 68), "WHEEL", 16, MINT, "mt", MONO)
            arc_arrow(draw, DRIVE, PITCH + 11, 138, 90, AMBER, 2)
            if shot == 3 and time >= self.result:
                arc_arrow(draw, follower, PITCH + 11, -43, 121, MINT, 3)
            elif shot == 0 and time >= 1.55:
                arc_arrow(draw, follower, PITCH + 11, 78, -121, MINT, 3)

    def draw_guard(self, draw, progress):
        x, y = point_at(CONTACT, progress * 136, AXIS + 90)
        housing = (x - 24, y - 16, x + 24, y + 17)
        box(draw, (x - 23, y - 12, x + 26, y + 21), "#152737", bevel=7)
        box(draw, housing, "#58798c", "#9db9c7", bevel=7)
        draw.line((x - 14, y - 11, x + 12, y - 11), fill=GLINT)
        for offset in (-12, 0, 12):
            draw.line((x + offset - 3, y + 6, x + offset + 3, y - 4), fill="#253c50", width=3)

    def readout(self, time, shot):
        if shot == 0:
            right = "WHICH WAY?" if time < 1.55 else "OPPOSITE SPIN"
            return ("CRANK TURNS", AMBER), (right, MINT)
        if shot == 1:
            return ("ONE MESH", AMBER), ("ONE REVERSAL", MINT)
        if shot == 2:
            right = "IDLER IN PLACE" if time >= self.seat else "ADD AN IDLER"
            return ("SAME END GEARS", PAPER), (right, AMBER)
        right = "SAME DIRECTION" if time >= self.result else "WATCH THE WHEEL"
        return ("SAME SPEED", AMBER), (right, MINT)

    def cues(self):
        yield self.starts[1], "rise", 310, .10, 0
        yield self.highlight, "metal", 660, .16, -.2
        yield self.seat, "thud", 315, .31, 0
        yield self.seat, "metal", 740, .19, 0
        yield self.first_mesh, "metal", 520, .12, -.18
        yield self.second_mesh, "metal", 620, .12, .18
        yield self.result, "bell", 590, .17, .32
        last_tooth = 0
        fps = self.narration.fps
        for frame in range(self.narration.count):
            at = frame / fps
            tooth = int(self.spin(at) / TOOTH_ANGLE)
            if tooth > last_tooth:
                yield at, "metal", 380 + 23 * (tooth % 3), .072, .18 if at >= self.replay else -.16
            last_tooth = tooth
