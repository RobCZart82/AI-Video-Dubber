# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
from pathlib import Path
import tempfile
import unittest

from source.speaker_diarization import (analyze, build_manifest, normalize_turns,
                                        review_cues, union_duration)


class SpeakerDiarizationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_normalize_labels_in_order_and_limit_to_audio(self):
        turns = normalize_turns([(1.0, 2.02, 4), (0.0, 0.8, 7), (0.8, 1.0, 7)], 2000)
        self.assertEqual(turns, [
            {"start_ms": 0, "end_ms": 800, "speaker": "speaker_00"},
            {"start_ms": 800, "end_ms": 1000, "speaker": "speaker_00"},
            {"start_ms": 1000, "end_ms": 2000, "speaker": "speaker_01"},
        ])
        for raw in ([(-1, 1, 0)], [(1, 1, 0)], [(0, 3, 0)], [(0, 1, -1)]):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                normalize_turns(raw, 2000)

    def test_cue_suggestions_flag_changes_overlaps_and_silence(self):
        turns = normalize_turns([(0, 1, 1), (0.8, 1.5, 2), (1.5, 2, 1),
                                (2.1, 2.4, 1), (3, 4, 2)], 5000)
        rows = review_cues([(0, 500, "a"), (500, 1400, "b"),
                            (1400, 2000, "c"), (2000, 3000, "d"),
                            (3000, 4000, "e"), (4000, 5000, "f")], turns)
        self.assertEqual(rows[0]["suggested_speaker"], "speaker_00")
        self.assertEqual(rows[1]["flags"], ["multiple_speakers", "overlapping_speech"])
        self.assertEqual(rows[2]["flags"], ["multiple_speakers"])
        self.assertEqual(rows[3]["flags"], ["low_coverage"])
        self.assertEqual(rows[4]["suggested_speaker"], "speaker_01")
        self.assertEqual(rows[5]["flags"], ["no_speaker", "low_coverage"])
        self.assertTrue(all(row["speaker"] is None for row in rows))
        self.assertIsNone(rows[1]["suggested_speaker"])
        self.assertEqual(union_duration([(0, 100), (50, 150), (200, 300)]), 250)
        with self.assertRaises(ValueError):
            review_cues([], [], minimum_coverage=0)

    def test_manifest_requires_review_and_matching_cues(self):
        en, hu = self.root / "en.srt", self.root / "hu.srt"
        en.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n", encoding="utf-8")
        hu.write_text("1\n00:00:00,000 --> 00:00:01,000\nSzia\n", encoding="utf-8")
        from source.dub import cues
        rows = review_cues(cues(en.read_text()), normalize_turns([(0, 1, 0)], 1000))
        report, voices = self.root / "review.json", self.root / "voices.json"
        model = self.root / "voice.onnx"
        model.touch()
        voices.write_text(json.dumps({"speaker_00": model.name}), encoding="utf-8")
        def save():
            report.write_text(json.dumps({"schema_version": 1, "cues": rows}), encoding="utf-8")
        save()
        output = self.root / "sub" / "manifest.json"
        with self.assertRaisesRegex(ValueError, "reviewed speaker"):
            build_manifest(en, hu, report, voices, output)
        rows[0]["speaker"] = "speaker_00"
        save()
        manifest = build_manifest(en, hu, report, voices, output)
        self.assertEqual(manifest, {"speakers": {"speaker_00": os.path.join("..", "voice.onnx")},
                                    "cues": ["speaker_00"]})
        en.write_text(en.read_text().replace("Hello", "Goodbye"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "no longer matches"):
            build_manifest(en, hu, report, voices, output)
        hu.write_text(hu.read_text().replace("01,000", "02,000"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "identical timings"):
            build_manifest(en, hu, report, voices, output)

    def test_missing_models_and_invalid_settings_fail_before_loading(self):
        with self.assertRaisesRegex(ValueError, "Speaker count"):
            analyze("missing", "missing", "missing", num_speakers=0)
        with self.assertRaisesRegex(ValueError, "threshold"):
            analyze("missing", "missing", "missing", threshold=0)
        with self.assertRaisesRegex(ValueError, "Missing local model"):
            analyze("missing", "missing", "missing")

    @unittest.skipUnless(os.environ.get("AVD_DIARIZATION_TEST_DIR"), "Optional local models required")
    def test_real_offline_sample(self):
        root = Path(os.environ["AVD_DIARIZATION_TEST_DIR"])
        report = analyze(root / "0-four-speakers-zh.wav",
                         root / "sherpa-onnx-pyannote-segmentation-3-0/model.int8.onnx",
                         root / "3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx",
                         num_speakers=4)
        self.assertGreater(len(report["turns"]), 0)
        self.assertEqual(len({t["speaker"] for t in report["turns"]}), 4)
        self.assertTrue(all(0 <= t["start_ms"] < t["end_ms"] <= report["duration_ms"]
                            for t in report["turns"]))
