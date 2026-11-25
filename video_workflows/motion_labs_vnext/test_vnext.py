"""Regression checks for timing, story validation, captions and transition endpoints."""

from copy import deepcopy
from io import BytesIO
import json
from math import dist
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageChops, ImageColor, ImageDraw

from render_vnext import HERE, check_picture, read_story
from audio_vnext import Captions, VOICE_RATE, check_silence, make_take, speaker_at
from canvas_characters import SCALE as CANVAS_SCALE, CanvasLayer
from layout_constants import LAYOUTS
from narration import Word
from picture_vnext import Picture
from pixel_cutaway_beats import flow_path
from transitions import impact_shake, split_wipe, xray_scan
import flood_gate
import fuel_nozzle
import pressure_regulator

FIXTURE = HERE / "stories" / "magnet-brake.json"
MODE_A = HERE / "stories" / "differential-mode-a.json"
FLOOD_GATE = HERE / "stories" / "flood-gate-under-the-road.json"


class FakeVoice:
    def __init__(self):
        self.calls = []

    def get_voice_style(self, name):
        return np.array([{"first": 1, "second": 3}[name]], dtype=np.float32)

    def create(self, text, *, voice, speed, lang, trim):
        self.calls.append((text, float(voice[0]), speed))
        signal = np.pad(np.full(VOICE_RATE // 2, .2, dtype=np.float32), (720, 480))
        return signal, VOICE_RATE


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.story = read_story(FIXTURE)

    def validate(self, story):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "story.json"
            path.write_text(json.dumps(story), encoding="utf-8")
            return read_story(path)

    def test_formats_and_score_gate(self):
        self.assertEqual(self.story["story_arc"], "fast_direct_cutaway")
        wrapper = read_story(MODE_A)
        wrapper["beats"].pop(2)
        with self.assertRaisesRegex(ValueError, "six beats"):
            self.validate(wrapper)
        landscape = deepcopy(self.story)
        landscape.update(format="long_16x9", story_arc="long_form")
        landscape.pop("loop_check")
        self.assertEqual(LAYOUTS[self.validate(landscape)["format"]].output_size, (1920, 1080))
        landscape["trend_bridge"].update(scores=[2, 2, 0, 2], rubric_score=6)
        with self.assertRaisesRegex(ValueError, "at least 7/10"):
            self.validate(landscape)

    def test_timeline_voice_overrides_and_sfx(self):
        prototype = {"audio": {"voice": "first:3,second:1"}, "beats": [
            {"id": "first", "narration": "First", "min_visual_sec": .8,
             "sfx_events": [{"kit": "demo.wav", "progress": .25}]},
            {"id": "second", "narration": "Now", "min_visual_sec": .1,
             "voice_override": "second", "speed_override": 1.15},
        ]}
        voice = FakeVoice()
        locked, signal = make_take(prototype, voice)
        first, second = locked["beats"]
        self.assertEqual(voice.calls, [("First", 1.5, 1.12), ("Now", 3.0, 1.15)])
        self.assertEqual((first["frame"], first["voice_end"], first["stop"]), (0, 15, 24))
        self.assertEqual(first["sfx_events"][0]["time_ms"], 200)
        self.assertEqual(first["sfx_events"][0]["frame"], 6)
        self.assertEqual((second["frame"], second["voice_end"], second["stop"]), (24, 39, 41))
        self.assertEqual(len(signal), 41 * 800)
        self.assertLessEqual(check_silence(locked, signal), .12)
        with self.assertRaisesRegex(ValueError, "tail"):
            check_silence(locked, np.pad(signal, (0, VOICE_RATE // 4)))

    def test_captions_respect_beat_boundaries(self):
        story = {"count": 90, "beats": [{"frame": 0}, {"frame": 30}]}
        words = [Word("One", 10, 13), Word("two", 14, 20), Word("three", 23, 30),
                 Word("four", 30, 40), Word("five", 40, 45)]
        captions = Captions(words, story)
        self.assertEqual([len(page) for page in captions.pages], [2, 1, 2])
        self.assertEqual(captions.caption(16), (("One", "two"), 1))

    def test_dialogue_tracks_speaker_and_mouth_on_the_voice_clock(self):
        story = {"audio": {}, "cast": {"maya": "first", "cole": "second"}, "beats": [{
            "id": "stakes", "min_visual_sec": 0, "dialogue": [
                {"speaker": "maya", "text": "What if the power goes out?"},
                {"speaker": "cole", "text": "Let's test it."},
            ],
        }]}
        voice = FakeVoice()
        locked, signal = make_take(story, voice)
        beat = locked["beats"][0]
        maya, cole = beat["turns"]
        self.assertEqual([call[1] for call in voice.calls], [1, 3])
        self.assertEqual(speaker_at(beat, maya["frame"])["speaker"], "maya")
        self.assertIsNone(speaker_at(beat, maya["stop"]))
        self.assertEqual(speaker_at(beat, cole["frame"])["speaker"], "cole")
        self.assertEqual(len(cole["mouth"]), cole["stop"] - cole["frame"])
        self.assertEqual(len(signal), locked["count"] * (VOICE_RATE // 30))

    def test_mode_a_keeps_picture_moving_and_returns_to_opening(self):
        story = read_story(MODE_A)
        boundaries = (0, 120, 360, 680, 1010, 1470, 1710)
        for index, beat in enumerate(story["beats"]):
            beat.update(frame=boundaries[index], stop=boundaries[index + 1])
        story["count"] = boundaries[-1]
        picture = Picture(story, Captions([], story))
        hold, seam = check_picture(picture)
        self.assertLessEqual(hold, 2)
        self.assertLess(seam, 1)

    def test_pixel_art_settings_stay_registered_in_both_layouts(self):
        mattes = set()
        for fixture in (FIXTURE, MODE_A, FLOOD_GATE):
            story = read_story(fixture)
            for index, beat in enumerate(story["beats"]):
                beat.update(frame=index * 150, stop=(index + 1) * 150)
            story["count"] = len(story["beats"]) * 150
            reveal = next(beat for beat in story["beats"] if beat.get("transition_in") == "xray_scan_06s")
            for layout in LAYOUTS:
                with self.subTest(mechanism=story["mechanism"], layout=layout):
                    story["format"] = layout
                    picture = Picture(story, Captions([], story))
                    exterior = picture.stage(reveal, reveal["frame"], revealed=False)
                    cutaway = picture.stage(reveal, reveal["frame"], revealed=True)
                    edge = (0, 0, 5, exterior.height)
                    self.assertEqual(exterior.size, picture.layout.stage_size)
                    self.assertIsNone(ImageChops.difference(exterior.crop(edge), cutaway.crop(edge)).getbbox())
                    self.assertIsNotNone(ImageChops.difference(exterior, cutaway).getbbox())
                    mattes.add(picture.matte)
        self.assertEqual(len(mattes), 3)

    def test_short_art_reaches_all_corners_and_preserves_the_title_timing(self):
        for fixture in (FIXTURE, MODE_A, FLOOD_GATE):
            with self.subTest(fixture=fixture.name):
                story = read_story(fixture)
                for index, beat in enumerate(story["beats"]):
                    beat.update(frame=index * 150, stop=(index + 1) * 150)
                story["count"] = len(story["beats"]) * 150
                picture = Picture(story, Captions([], story))
                width, height = picture.layout.size
                opening = picture.frame(0, overlays=False)
                corners = ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1))
                for corner in corners:
                    self.assertNotEqual(opening.getpixel(corner), ImageColor.getrgb(picture.matte))
                before = ImageChops.difference(picture.frame(0), opening).getbbox()
                after = ImageChops.difference(picture.frame(90), picture.frame(90, overlays=False)).getbbox()
                self.assertGreater(before[3], after[3])
                self.assertLessEqual(picture.safe.left, before[0])
                self.assertLessEqual(before[2], picture.safe.right)

    def test_flood_engineer_keeps_arm_length_and_button_contact(self):
        pose = flood_gate.CONTROL_PRESS
        offset, _ = flood_gate.HANDS["press"]
        contact_wrist = tuple(position + delta for position, delta in zip(pose.hand, offset))
        upper, lower = flood_gate.ARM_LENGTHS
        for target in (contact_wrist, (185, 170)):
            elbow, wrist = flood_gate.joint(pose.shoulder, target, flood_gate.ARM_LENGTHS, 1)
            self.assertAlmostEqual(dist(pose.shoulder, elbow), upper)
            self.assertAlmostEqual(dist(elbow, wrist), lower)
            if target == contact_wrist:
                self.assertAlmostEqual(dist(wrist, contact_wrist), 0)

    def test_forest_dam_crew_uses_the_control_room_and_dry_passage(self):
        story = read_story(FLOOD_GATE)
        beats = {beat["scene"]: {**beat, "frame": 0, "stop": 101} for beat in story["beats"]}
        for scene, frame, expected in (
            ("bury", 0, ["cole"]), ("stakes", 43, ["maya", "cole"]),
            ("powered", 32, ["maya", "cole"]), ("blackout", 5, ["maya", "cole"]),
            ("blackout", 37, []), ("blackout", 61, ["maya", "cole"]),
            ("blackout", 84, ["cole", "maya"]), ("float", 62, []),
            ("proof", 12, ["cole", "maya"]), ("proof", 100, ["cole", "maya"]),
        ):
            poses = flood_gate.character_poses(beats[scene], frame)
            self.assertEqual([pose["actor"] for pose in poses], expected)
            self.assertTrue(all(pose["mouth"] == 0 for pose in poses))
            if (scene, frame) in (("powered", 32), ("blackout", 5)):
                self.assertAlmostEqual(dist(poses[0]["hand"], flood_gate.ROOM_BUTTON), 0)
            if scene == "stakes":
                self.assertEqual(poses[1]["facing"], poses[1]["foot_direction"])
            if scene == "blackout" and frame == 84:
                self.assertGreater(poses[1]["hip"][0], poses[0]["hip"][0])
                self.assertTrue(all(leg[-1][1] <= 231 for pose in poses for leg in pose["legs"]))

    def test_flood_character_composites_only_the_opaque_sprite_pixels(self):
        story = read_story(FLOOD_GATE)
        for index, beat in enumerate(story["beats"]):
            beat.update(frame=index * 150, stop=(index + 1) * 150)
        story["count"] = len(story["beats"]) * 150
        captions = Captions([], story)
        sprite = Image.new("RGBA", (16 * CANVAS_SCALE, 16 * CANVAS_SCALE))
        ImageDraw.Draw(sprite).ellipse((31, 32, 54, 56), fill="magenta")
        png = BytesIO()
        sprite.save(png, format="PNG")
        base = Picture(story, captions)
        composite = Picture(story, captions, {0: CanvasLayer(100 * CANVAS_SCALE, 100 * CANVAS_SCALE,
                                                           png.getvalue())})
        delivery = composite.frame(0, scale=3)
        self.assertEqual(delivery.size, (1080, 1920))
        left, top, right, bottom = ImageChops.difference(base.frame(0, scale=3), delivery).getbbox()
        self.assertLessEqual(right - left, 27)
        self.assertLessEqual(bottom - top, 27)
        self.assertIsNotNone(ImageChops.difference(delivery, composite.frame(0).resize(
            delivery.size, Image.Resampling.NEAREST)).crop((left, top, right, bottom)).getbbox())
        self.assertIsNone(ImageChops.difference(base.frame(150), composite.frame(150)).getbbox())

    def test_throttle_equalizes_at_rest_and_regulator_holds_its_outlet(self):
        tap, _, outlet, _ = pressure_regulator.state("throttle", 1)
        self.assertEqual(tap, 1)
        self.assertLess(outlet, pressure_regulator.SUPPLY)
        self.assertEqual(pressure_regulator.state("equalize", 1), (0, .61, pressure_regulator.SUPPLY, False))
        self.assertEqual(pressure_regulator.state("rematch", 1), (0, 0, pressure_regulator.SETTING, True))

    def test_delayed_pressure_reveal_shows_the_housing_until_the_scan(self):
        story = read_story(HERE / 'stories' / 'pressure-regulator.json')
        for i, beat in enumerate(story['beats']):
            beat.update(frame=i * 300, stop=(i + 1) * 300)
        story['count'] = len(story['beats']) * 300
        picture = Picture(story, Captions([], story))
        reveal = story['beats'][4]
        scan = reveal['frame'] + round(reveal['transition_delay_sec'] * 30)
        before = scan - 1
        self.assertEqual(picture.frame(before, overlays=False).tobytes(),
                         picture.stage(reveal, before, revealed=False).tobytes())
        after = scan + 18
        self.assertEqual(picture.frame(after, overlays=False).tobytes(),
                         picture.stage(reveal, after).tobytes())
        self.assertNotEqual(picture.stage(reveal, after, revealed=False).tobytes(),
                            picture.stage(reveal, after).tobytes())

    def test_pressure_picture_cut_and_actions_follow_voice_without_moving_it(self):
        story = read_story(HERE / 'stories' / 'pressure-regulator.json')
        for i, beat in enumerate(story['beats']):
            beat.update(frame=i * 300, stop=(i + 1) * 300, voice_end=(i + 1) * 300 - 3)
        spoken = ('pressure-reducing', 'outlet', 'rises,', 'pushes', 'diaphragm', 'closes', 'falls,', 'opens')
        words = [Word(text, 1207 + i * 40, 1210 + i * 40) for i, text in enumerate(spoken)]
        timed = pressure_regulator.plan_picture_timing(story, words)
        self.assertEqual(timed['beats'][3]['picture_stop'], 1207)
        self.assertEqual(timed['beats'][4]['frame'], 1200)
        self.assertEqual(timed['beats'][4]['picture_frame'], 1207)
        self.assertEqual(timed['beats'][4]['action_frames']['closes'], 1407)

    def test_nozzle_air_port_covers_before_latch_releases_and_fuel_stops(self):
        level, release, closed = fuel_nozzle.fill_state("diaphragm", .39)
        self.assertLess(level, fuel_nozzle.PORT_Y)
        self.assertEqual((release, closed), (0, 0))
        self.assertEqual(fuel_nozzle.fill_state("diaphragm", 1), (level, 1, 0))
        self.assertEqual(fuel_nozzle.fill_state("shutoff", .20), (level, 1, 1))

    def test_inlet_trace_stops_at_the_visible_distance(self):
        image = Image.new("RGB", (32, 20), "black")
        flow_path(ImageDraw.Draw(image), ((2, 2), (2, 12), (22, 12)), "cyan", .8,
                  count=1, width=1, reveal=.5)
        self.assertEqual(image.getpixel((7, 12)), ImageColor.getrgb("cyan"))
        self.assertEqual(image.getpixel((8, 12)), (0, 0, 0))
        self.assertEqual(image.getpixel((16, 12)), (0, 0, 0))

    def test_flood_gate_waits_for_inflow_and_stops_at_the_guides(self):
        arrive, stop = flood_gate.INLET_ARRIVAL, flood_gate.DEPLOY_STOP
        reveal = next(beat for beat in read_story(FLOOD_GATE)["beats"] if beat["scene"] == "float")
        self.assertEqual([cue["progress"] for cue in reveal["sfx_events"]], [0, arrive, stop])
        before, filling, rising, deployed, final = map(flood_gate.float_state, (.27, .45, .64, stop, 1))
        self.assertLess(before.inlet, 1)
        self.assertEqual(before.level, flood_gate.TRENCH_FLOOR)
        self.assertLess(filling.level, before.level)
        self.assertEqual(filling.top, flood_gate.SILL)
        self.assertLess(rising.top, filling.top)
        self.assertEqual(deployed.top, flood_gate.SILL - flood_gate.FLOAT_TRAVEL)
        self.assertEqual(final.top, deployed.top)
        self.assertLess(final.level, deployed.level)

    def test_flood_comparison_runs_both_tests_from_the_same_dry_start(self):
        image = Image.new("RGB", flood_gate.DRAW_SIZE)
        draw = ImageDraw.Draw(image)
        powered_pump, floating_pump = (220, 110), (220, 243)
        water = ImageColor.getrgb(flood_gate.WATER)
        flood_gate.comparison(draw, lambda *args: None, 0, 0)
        self.assertEqual(image.getpixel(powered_pump), image.getpixel(floating_pump))
        self.assertNotEqual(image.getpixel(powered_pump), water)
        flood_gate.comparison(draw, lambda *args: None, 1, .5)
        self.assertEqual(image.getpixel(powered_pump), water)
        self.assertNotEqual(image.getpixel(floating_pump), water)

    def test_transitions_resolve_to_destination(self):
        before = Image.new("RGB", (40, 40), "#121212")
        after = Image.new("RGB", (40, 40), "#384152")
        for image in (xray_scan(before.copy(), after, 17), split_wipe(before, after.copy(), 4),
                      impact_shake(after, 5)):
            self.assertIsNone(ImageChops.difference(image, after).getbbox())
        first_scan = xray_scan(before.copy(), after, 0)
        self.assertEqual(first_scan.getpixel((20, 0)), after.getpixel((20, 0)))
        self.assertEqual(first_scan.getpixel((20, 39)), before.getpixel((20, 39)))


if __name__ == "__main__":
    unittest.main()
