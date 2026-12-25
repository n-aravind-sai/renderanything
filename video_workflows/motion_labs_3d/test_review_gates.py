"""Approval integrity tests using temporary fixtures only."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import look_gate as look
import picture_review as picture


SCENE = 'a' * 64
PAIR = ('motion-proof-muted.mp4', 'motion-proof-with-sound.mp4')
NOTES = {key: f'Test evidence for {key}' for key in picture.CHECKS}


class ReviewGateTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.still = self.work / look.STILLS_DIR / 'frame.png'
        self.still.parent.mkdir()
        self.still.write_bytes(b'frame')
        for name in PAIR:
            (self.work / name).write_bytes(name.encode())

    def approve_stills(self):
        return look.record_look_approval(self.work, 'pass', 'Test confirmation')

    def review(self, pair=PAIR, verdict='pass'):
        return picture.record_review(self.work, verdict, *pair, NOTES)

    def test_swapped_or_extra_still_cannot_be_approved(self):
        look.record_stills_inputs(self.work, SCENE)
        self.still.write_bytes(b'replaced before sign-off')
        with self.assertRaises(ValueError):
            self.approve_stills()
        self.still.write_bytes(b'frame')
        detail = self.still.parent / 'detail' / 'sample.png'
        detail.parent.mkdir()
        detail.write_bytes(b'additional image')
        with self.assertRaises(ValueError):
            self.approve_stills()

    def test_still_approval_requires_user_and_unchanged_scene_and_images(self):
        look.record_stills_inputs(self.work, SCENE)
        with self.assertRaises(ValueError):
            look.record_look_approval(self.work, 'pass', '')
        gate = self.approve_stills()
        self.assertEqual(look.require_look_gate(self.work, SCENE), gate)
        with self.assertRaises(ValueError):
            look.require_look_gate(self.work, 'b' * 64)
        self.still.write_bytes(b'replaced after sign-off')
        with self.assertRaises(ValueError):
            look.require_look_gate(self.work, SCENE)

    def test_failed_stills_rerun_cannot_reuse_previous_inputs(self):
        look.record_stills_inputs(self.work, SCENE)
        self.approve_stills()
        self.still.unlink()
        with self.assertRaises(ValueError):
            look.record_stills_inputs(self.work, SCENE)
        self.still.write_bytes(b'frame')
        with self.assertRaises(ValueError):
            self.approve_stills()
        with self.assertRaises(ValueError):
            look.require_look_gate(self.work, SCENE)

    def test_unchanged_pre_manifest_approvals_remain_valid(self):
        review = self.review()
        (self.work / picture.PREVIEW_INPUTS).write_text(SCENE)
        look.record_stills_inputs(self.work, SCENE)
        gate = self.approve_stills()
        (self.work / look.STILLS_DIGESTS).unlink()
        self.assertEqual(look.require_look_gate(self.work, SCENE), gate)
        self.assertEqual(picture.require_picture_review(self.work, expected_files=PAIR), review)
        with self.assertRaises(ValueError):
            self.approve_stills()
        with self.assertRaises(ValueError):
            self.review()

    def test_missing_evidence_or_failed_verdict_blocks_review(self):
        with self.assertRaises(ValueError):
            picture.record_review(self.work, 'pass', *PAIR, {**NOTES, 'sound': None})
        self.review(verdict='fail')
        with self.assertRaises(ValueError):
            picture.require_picture_review(self.work)

    def test_generic_review_preserves_custom_filenames_and_rejects_aliases(self):
        # Other renderers also write a scene hash without a Motion LAB digest manifest.
        (self.work / picture.PREVIEW_INPUTS).write_text(SCENE)
        archive = self.work / 'earlier.mp4'
        archive.write_bytes(b'old clip')
        review = self.review((archive.name, PAIR[1]))
        self.assertEqual(picture.require_picture_review(self.work), review)
        with self.assertRaises(ValueError):
            picture.require_picture_review(self.work, expected_files=PAIR)
        with self.assertRaises(ValueError):
            self.review((PAIR[0], './' + PAIR[0]))

    def test_only_rendered_pair_can_receive_new_verdict(self):
        picture.record_preview_inputs(self.work, SCENE, *PAIR)
        archive = self.work / 'old.mp4'
        archive.write_bytes((self.work / PAIR[0]).read_bytes())
        for pair in (PAIR[::-1], (archive.name, PAIR[1])):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                self.review(pair)
        (self.work / PAIR[1]).write_bytes(b'replaced before review')
        with self.assertRaises(ValueError):
            self.review()

    def test_replaced_clip_and_different_input_hash_block_master(self):
        picture.record_preview_inputs(self.work, SCENE, *PAIR)
        review = self.review()
        self.assertEqual(picture.require_picture_review(self.work, expected_files=PAIR), review)
        (self.work / picture.PREVIEW_INPUTS).write_text('b' * 64)
        with self.assertRaises(ValueError):
            picture.require_picture_review(self.work, expected_files=PAIR)
        (self.work / picture.PREVIEW_INPUTS).write_text(SCENE)
        (self.work / PAIR[0]).write_bytes(b'replaced after review')
        with self.assertRaises(ValueError):
            picture.require_picture_review(self.work, expected_files=PAIR)

    def test_rerender_needs_fresh_review_even_when_bytes_match(self):
        picture.record_preview_inputs(self.work, SCENE, *PAIR)
        review = self.review()
        evidence = review.read_bytes()
        picture.clear_preview_inputs(self.work)
        self.assertEqual(review.read_bytes(), evidence)
        with self.assertRaises(ValueError):
            picture.require_picture_review(self.work, expected_files=PAIR)
        picture.record_preview_inputs(self.work, SCENE, *PAIR)
        with self.assertRaises(ValueError):
            picture.require_picture_review(self.work, expected_files=PAIR)
        self.review()
        self.assertEqual(picture.require_picture_review(self.work, expected_files=PAIR), review)


if __name__ == '__main__':
    unittest.main()
