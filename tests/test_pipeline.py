# SPDX-License-Identifier: GPL-3.0-or-later
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from source.pipeline import (Cancelled, check_demonstration_overlap,
                             protected_demonstrations, reviewed_subtitles, run_pipeline)


class PipelineTests(unittest.TestCase):
    def test_automatic_recognition_uses_realigned_picture_end(self):
        from source.media_preflight import inspect_media
        initial = dict(inspect_media(self.video, self.root), common_start=0.041, picture_index=0)
        aligned = dict(initial, common_start=0, video_start_seconds=0, duration_seconds=2.9979)
        runner = Mock()
        with patch("source.dub.ff"), patch("source.media_preflight.inspect_media",
                                           side_effect=[initial, aligned]):
            self.invoke(runner)
        command = runner.call_args_list[0].args[0]
        self.assertEqual(command[command.index("--media-end-ms") + 1], "2997")

    def test_reviewed_pair_cannot_run_past_picture(self):
        from source.media_preflight import inspect_media
        media = dict(inspect_media(self.video, self.root), duration_seconds=0.9999,
                     audio_duration_seconds=1.2)
        source, target = self.reviewed_pair()
        runner = Mock()
        with patch("source.media_preflight.inspect_media", return_value=media), \
                self.assertRaisesRegex(ValueError, "fit-subtitles"):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=runner,
                         reviewed_source=source, reviewed_target=target)
        runner.assert_not_called()

    def test_alignment_rechecks_reviewed_and_protected_endpoints(self):
        from source.media_preflight import inspect_media
        initial = dict(inspect_media(self.video, self.root), common_start=0.041, picture_index=0)
        aligned = dict(initial, common_start=0, video_start_seconds=0, audio_duration_seconds=2.999)
        srt = self.root / "end.srt"
        srt.write_text("1\n00:00:02,000 --> 00:00:03,000\nTest\n")
        for label, options in (("Reviewed", dict(reviewed_source=srt, reviewed_target=srt)),
                               ("Protected", dict(protected_srt=srt))):
            runner = Mock()
            with self.subTest(label=label), patch("source.dub.ff"), \
                    patch("source.media_preflight.inspect_media", side_effect=[initial, aligned]), \
                    self.assertRaisesRegex(ValueError, label + ".*aligned audio"):
                run_pipeline(self.video, self.assets, self.mrx, self.output, run=runner,
                             progress=lambda _: None, **options)
            runner.assert_not_called()
            self.assertFalse(self.output.exists())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.video = self.root / "input.mp4"
        self.video.write_bytes(b"original")
        def media_result(video, output_dir, audio_stream_index=None, **kwargs):
            selected = audio_stream_index if audio_stream_index is not None else 1
            return {"duration_seconds": 3, "audio_duration_seconds": 3, "audio_channels": 2,
                    "audio_sample_rate": 48000, "audio_stream_index": selected,
                    "audio_tracks": [{"index": 1, "language": "eng"},
                                     {"index": 2, "language": "fra"}],
                    "estimated_bytes": 1000, "free_bytes": 10000}
        media_check = patch("source.media_preflight.inspect_media", side_effect=media_result)
        media_check.start()
        self.addCleanup(media_check.stop)
        runtime_check = patch("source.checkpoints.runtime_fingerprint", return_value="runtime-a")
        runtime_check.start()
        self.addCleanup(runtime_check.stop)
        self.translation_check = patch("source.pipeline.check_translation_runtime")
        self.preflight = self.translation_check.start()
        self.addCleanup(self.translation_check.stop)
        self.output = self.root / "output.mp4"
        self.assets = self.root / "assets"
        self.mrx = self.root / "mrx"
        (self.assets / "opus").mkdir(parents=True)
        for path in (self.assets / "whisper/ggml-base.en.bin",
                     self.assets / "vad/ggml-silero-v5.1.2.bin",
                     self.assets / "imre/hu_HU-imre-medium.onnx",
                     self.assets / "imre/hu_HU-imre-medium.onnx.json",
                     self.mrx / "mrx.py",
                     self.mrx / "checkpoints/default_mrx_pre_trained_weights.pth"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def invoke(self, run):
        run_pipeline(self.video, self.assets, self.mrx, self.output,
                     progress=lambda _: None, run=run)

    def test_translation_runtime_failure_stops_before_transcription(self):
        self.translation_check.stop()
        runner = Mock(side_effect=subprocess.CalledProcessError(1, "translation check"))
        with self.assertRaises(subprocess.CalledProcessError):
            self.invoke(runner)
        self.assertEqual(runner.call_count, 1)
        self.assertEqual(runner.call_args.args[0][2], "source.translation_check")
        self.assertEqual(runner.call_args.args[0][3], str((self.assets / "opus").resolve()))
        self.assertFalse(self.output.exists())

    def test_prepare_review_saves_drafts_without_voice_or_video_export(self):
        for path in (self.mrx / "mrx.py", self.mrx / "checkpoints/default_mrx_pre_trained_weights.pth",
                     self.assets / "imre/hu_HU-imre-medium.onnx",
                     self.assets / "imre/hu_HU-imre-medium.onnx.json"):
            path.unlink()
        calls = []
        en = "1\n00:00:00,100 --> 00:00:01,000\nPlay 12.\n"
        hu = "1\n00:00:00,100 --> 00:00:01,000\nJátssz.\n"

        def run(command, **kwargs):
            calls.append(command[2])
            if command[2] == "source.dub":
                Path(command[6]).write_text(en, encoding="utf-8")
                Path(command[command.index("--audit-report") + 1]).write_text(json.dumps({
                    "detected_duration_ms": 900, "recognized_duration_ms": 900,
                    "detected_windows": [[100, 1000]], "windows": []}), encoding="utf-8")
            elif command[2] == "source.translate":
                Path(command[5]).write_text(hu, encoding="utf-8")

        folder = self.root / "drafts"
        run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                     prepare_review_dir=folder, progress=lambda _: None)
        self.assertEqual(calls, ["source.dub", "source.translate"])
        self.assertEqual((folder / "source-en.srt").read_text(encoding="utf-8"), en)
        self.assertEqual((folder / "source-en-grouped.srt").read_text(encoding="utf-8"), en)
        self.assertEqual((folder / "target-hu.srt").read_text(encoding="utf-8"), hu)
        report = json.loads((folder / "translation-review.json").read_text(encoding="utf-8"))
        self.assertEqual(report["coverage_percent"], 100)
        self.assertTrue(report["grouped_source_matches_target"])
        self.assertTrue(report["numeric_token_warnings"])
        self.assertTrue((folder / "transcription-audit.json").is_file())
        self.assertFalse(self.output.exists())
        self.assertEqual(self.video.read_bytes(), b"original")

    def test_prepare_review_rejects_existing_directory_and_conflicting_options(self):
        folder = self.root / "drafts"
        folder.mkdir()
        marker = folder / "keep.txt"
        marker.write_text("keep", encoding="utf-8")
        runner = Mock()
        with self.assertRaisesRegex(ValueError, "new review directory"):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=runner,
                         prepare_review_dir=folder)
        with self.assertRaisesRegex(ValueError, "cannot use reviewed"):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=runner,
                         prepare_review_dir=self.root / "new", reviewed_source=marker)
        runner.assert_not_called()
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep")

    def test_automatic_dub_can_save_exact_review_files_and_fallback_intervals(self):
        folder = self.root / "saved-review"
        en = ("1\n00:00:00,100 --> 00:00:01,000\nHello.\n\n"
              "2\n00:00:02,000 --> 00:00:03,000\nAgain.\n")
        hu = en.replace("Hello.", "Szia.").replace("Again.", "Újra.")
        messages = []
        dynamic_masks = []

        def run(command, **kwargs):
            stage = command[3] if command[2] == "source.dub" else command[2]
            if stage == "transcribe":
                Path(command[6]).write_text(en, encoding="utf-8")
                Path(command[command.index("--audit-report") + 1]).write_text(json.dumps({
                    "detected_duration_ms": 1900, "recognized_duration_ms": 1900,
                    "detected_windows": [[100, 1000], [2000, 3000]], "windows": []}))
            elif stage == "source.translate":
                Path(command[5]).write_text(hu, encoding="utf-8")
            elif stage in ("speak", "dynamic-background", "export"):
                Path(command[6]).write_bytes(stage.encode())
                if stage == "dynamic-background":
                    dynamic_masks.append(Path(command[command.index("--speech-mask") + 1]).read_text())
                if stage == "speak":
                    self.assertIn("--explain-fallbacks", command)
                    Path(command[command.index("--fallback-report") + 1]).write_text(json.dumps({
                        "intervals": [[100, 1000]], "details": [{"reason": "tempo_limit"}],
                        "adjustments": [{"tempo": 1.1}]}))

        run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                     save_review_dir=folder, progress=messages.append)
        self.assertEqual((folder / "source-en.srt").read_text(encoding="utf-8"), en)
        self.assertEqual((folder / "target-hu.srt").read_text(encoding="utf-8"), hu)
        self.assertEqual(json.loads((folder / "narration-fallback.json").read_text()),
                         [[100, 1000]])
        saved = json.loads((folder / "translation-review.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["narration_coverage"]["percent"], 52.632)
        self.assertNotIn("narration_fallbacks", saved)
        self.assertEqual(saved["narration_adjustments"], [{"tempo": 1.1}])
        self.assertEqual(saved["narration_fallback_details"], [{"reason": "tempo_limit"}])
        self.assertEqual(len(dynamic_masks), 1)
        self.assertIn("Újra.", dynamic_masks[0])
        self.assertNotIn("Szia.", dynamic_masks[0])
        self.assertIn("00:00:00,100 --> 00:00:01,000\n[original]", dynamic_masks[0])
        from source.translation_review import review_files
        report = review_files(folder / "source-en-grouped.srt", folder / "target-hu.srt",
                              narration_fallbacks=json.loads((folder / "narration-fallback.json").read_text()))
        self.assertEqual(report["narration_fallbacks"][0]["target_cues"][0]["text"], "Szia.")
        self.assertIn("AVD_RETAINED_MS 900/1900", messages)
        self.assertIn("AVD_REVIEW_SAVED", messages)
        self.assertTrue(self.output.is_file())

    def test_failed_narration_saves_diagnostics_without_export(self):
        folder = self.root / "failed-review"
        messages = []
        cue = "1\n00:00:00,000 --> 00:00:01,000\nHello.\n"

        def run(command, **kwargs):
            stage = command[3] if command[2] == "source.dub" else command[2]
            if stage == "transcribe":
                Path(command[6]).write_text(cue)
                Path(command[command.index("--audit-report") + 1]).write_text(json.dumps({
                    "detected_duration_ms": 1000, "recognized_duration_ms": 1000,
                    "detected_windows": [[0, 1000]], "windows": []}))
            elif stage == "source.translate":
                Path(command[5]).write_text(cue.replace("Hello", "Szia"))
            elif stage == "speak":
                Path(command[command.index("--fallback-report") + 1]).write_text(json.dumps({
                    "status": "no_narration_fits", "intervals": [[0, 1000]],
                    "details": [{"required_tempo": 1.5}]}))
                raise subprocess.CalledProcessError(1, command)
            elif stage in ("export", "dynamic-background"):
                self.fail("Continued after failed narration")

        with self.assertRaises(subprocess.CalledProcessError):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                         save_review_dir=folder, progress=messages.append)
        saved = json.loads((folder / "translation-review.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["narration_status"], "no_narration_fits")
        self.assertEqual(saved["narration_fallback_details"], [{"required_tempo": 1.5}])
        self.assertIn("AVD_REVIEW_SAVED", messages)
        self.assertFalse(self.output.exists())

    def test_save_review_rejects_existing_or_reviewed_inputs_before_processing(self):
        folder = self.root / "saved-review"
        folder.mkdir()
        marker = folder / "keep.txt"
        marker.write_text("keep")
        runner = Mock()
        with self.assertRaisesRegex(ValueError, "new review directory"):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=runner, save_review_dir=folder)
        with self.assertRaisesRegex(ValueError, "requires automatic subtitles"):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=runner,
                         save_review_dir=self.root / "new", reviewed_source=marker)
        runner.assert_not_called()
        self.assertEqual(marker.read_text(), "keep")

    def test_resume_replays_partial_narration_without_synthesizing_again(self):
        calls, messages, masks = [], [], []
        timings = "1\n00:00:00,000 --> 00:00:01,000\n{}\n\n2\n00:00:01,000 --> 00:00:02,000\n{}\n"

        def run(cmd, **kwargs):
            stage = cmd[3] if cmd[2] == "source.dub" else cmd[2]
            calls.append(stage)
            if stage == "transcribe":
                Path(cmd[6]).write_text(timings.format("One", "Two"))
                Path(cmd[cmd.index("--audit-report") + 1]).write_text(json.dumps({
                    "detected_duration_ms": 2000, "recognized_duration_ms": 2000, "windows": []}))
            elif stage == "source.translate":
                Path(cmd[5]).write_text(timings.format("Egy", "Ketto"))
            elif stage == "speak":
                Path(cmd[6]).write_bytes(b"partial")
                Path(cmd[cmd.index("--fallback-report") + 1]).write_text(json.dumps({
                    "intervals": [[0, 1000]], "details": [{"reason": "tempo_limit"}], "adjustments": []}))
            elif stage == "separate-background":
                Path(cmd[6]).write_bytes(b"bed")
            elif stage == "export":
                masks.append(Path(cmd[cmd.index("--speech-mask") + 1]).read_text())
                self.assertEqual(Path(cmd[5]).read_bytes(), b"partial")
                if len(masks) == 1:
                    raise OSError("interrupted export")
                Path(cmd[6]).write_bytes(b"done")

        def job(folder=None):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=run, resume=True,
                         progress=messages.append, save_review_dir=folder, separated_background=True)

        with self.assertRaisesRegex(OSError, "interrupted export"):
            job()
        folder = self.root / "review"
        job(folder)
        self.assertEqual(calls.count("speak"), 1)
        self.assertEqual(calls.count("separate-background"), 1)
        self.assertEqual(masks[0], masks[1])
        self.assertNotIn("Egy", masks[1])
        self.assertIn("Ketto", masks[1])
        self.assertEqual(messages.count("AVD_RETAINED_MS 1000/2000"), 2)
        self.assertEqual(json.loads((folder / "narration-fallback.json").read_text()), [[0, 1000]])
        self.assertEqual(json.loads((folder / "translation-review.json").read_text())
                         ["narration_fallback_details"], [{"reason": "tempo_limit"}])

    def test_save_review_from_cached_narration_has_no_fallbacks(self):
        stop = False
        calls = []

        def run(command, **kwargs):
            nonlocal stop
            stage = command[3] if command[2] == "source.dub" else command[2]
            calls.append(stage)
            if stage == "transcribe":
                Path(command[6]).write_text("1\n00:00:00,100 --> 00:00:01,000\nHello.\n")
                Path(command[command.index("--audit-report") + 1]).write_text(json.dumps({
                    "detected_duration_ms": 900, "recognized_duration_ms": 900,
                    "detected_windows": [[100, 1000]], "windows": []}))
            elif stage == "source.translate":
                Path(command[5]).write_text("1\n00:00:00,100 --> 00:00:01,000\nSzia.\n")
            elif stage in ("speak", "dynamic-background", "export"):
                Path(command[6]).write_bytes(stage.encode())
                if stage == "speak":
                    Path(command[command.index("--fallback-report") + 1]).write_text(
                        json.dumps({"intervals": [], "details": [], "adjustments": [{"tempo": 1.18}]}))
                    stop = True

        with self.assertRaises(Cancelled):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=run, resume=True,
                         cancelled=lambda: stop, progress=lambda _: None)
        stop = False
        calls.clear()
        folder = self.root / "saved-review"
        run_pipeline(self.video, self.assets, self.mrx, self.output, run=run, resume=True,
                     save_review_dir=folder, progress=lambda _: None)
        self.assertNotIn("speak", calls)
        saved = json.loads((folder / "translation-review.json").read_text())
        self.assertEqual(saved["narration_adjustments"], [{"tempo": 1.18}])
        self.assertEqual(saved["narration_fallback_details"], [])
        self.assertEqual(json.loads((folder / "narration-fallback.json").read_text()),
                         [])

    def test_prepare_review_failure_does_not_publish_drafts(self):
        folder = self.root / "drafts"
        runner = Mock(side_effect=subprocess.CalledProcessError(1, "transcribe"))
        with self.assertRaises(subprocess.CalledProcessError):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=runner,
                         prepare_review_dir=folder, progress=lambda _: None)
        self.assertFalse(folder.exists())
        self.assertFalse(self.output.exists())

    def test_prepare_review_reports_timing_gaps_and_can_resume_after_save_failure(self):
        calls = []
        folder = self.root / "drafts"

        def run(command, **kwargs):
            calls.append(command[2])
            if command[2] == "source.dub":
                Path(command[6]).write_text("1\n00:00:00,100 --> 00:00:01,000\nHello.\n")
                Path(command[command.index("--audit-report") + 1]).write_text(json.dumps({
                    "detected_duration_ms": 900, "recognized_duration_ms": 900,
                    "detected_windows": [[100, 1000]], "windows": []}))
            elif command[2] == "source.translate":
                Path(command[5]).write_text("1\n00:00:00,100 --> 00:00:00,800\nSzia.\n")

        def prepare():
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=run, resume=True,
                         prepare_review_dir=folder, progress=lambda _: None)

        with patch("source.pipeline.save_review_drafts", side_effect=OSError("save failed")):
            with self.assertRaisesRegex(OSError, "save failed"):
                prepare()
        self.assertEqual(calls, ["source.dub", "source.translate"])
        self.assertFalse(folder.exists())
        calls.clear()
        prepare()
        self.assertEqual(calls, [])
        report = json.loads((folder / "translation-review.json").read_text())
        self.assertEqual(report["uncovered_source_ms"], 200)
        self.assertFalse(report["grouped_source_matches_target"])
        self.assertFalse(list(self.root.glob(".avd-*")))

    def test_review_grouping_preserves_raw_and_matches_translated_cues(self):
        from source.pipeline import save_review_drafts
        from source.dub import cues

        source, target, audit = (self.root / name for name in ("en.srt", "hu.srt", "audit.json"))
        original = ("1\n00:00:00,000 --> 00:00:00,400\nTurn the.\n\n"
                    "2\n00:00:00,400 --> 00:00:01,000\ngain down.\n")
        source.write_text(original, encoding="utf-8")
        target.write_text("1\n00:00:00,000 --> 00:00:01,000\nVedd le az erősítést.\n", encoding="utf-8")
        audit.write_text("{}\n", encoding="utf-8")
        folder = self.root / "drafts"
        save_review_drafts(folder, source, target, audit)
        self.assertEqual((folder / "source-en.srt").read_text(encoding="utf-8"), original)
        grouped = cues((folder / "source-en-grouped.srt").read_text(encoding="utf-8"))
        self.assertEqual(grouped, [(0, 1000, "Turn the gain down.")])
        self.assertTrue(json.loads((folder / "translation-review.json").read_text())
                        ["grouped_source_matches_target"])

    def test_reviewed_subtitles_do_not_need_translation_runtime(self):
        source, target = self.reviewed_pair()
        run_pipeline(self.video, self.assets, self.mrx, self.output, run=Mock(),
                     reviewed_source=source, reviewed_target=target, progress=lambda _: None)
        self.preflight.assert_not_called()

    def reviewed_pair(self):
        source, target = self.root / "reviewed-en.srt", self.root / "reviewed-hu.srt"
        source.write_text("1\n00:00:00,100 --> 00:00:01,000\nHello\n", encoding="utf-8")
        target.write_text("1\n00:00:00,100 --> 00:00:01,000\nSzia\n", encoding="utf-8")
        return source, target

    def test_protected_demonstrations_are_checked_before_narration(self):
        source, target = self.reviewed_pair()
        demo = self.root / "demo.srt"
        demo.write_text("1\n00:00:00,900 --> 00:00:02,000\nGuitar\n", encoding="utf-8")
        calls = []
        with self.assertRaisesRegex(ValueError, "Source overlaps a protected demonstration"):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         reviewed_source=source, reviewed_target=target, protected_srt=demo,
                         run=lambda command, **kwargs: calls.append(command), progress=lambda _: None)
        self.assertEqual([command[2] for command in calls], ["source.translation_review"])
        target.write_text("1\n00:00:01,100 --> 00:00:02,100\nSzia\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Translation overlaps a protected demonstration"):
            check_demonstration_overlap(source, target, [(1000, 2000, "Guitar")])

    def test_protected_demonstrations_are_passed_to_export(self):
        source, target = self.reviewed_pair()
        demo = self.root / "demo.srt"
        demo.write_text("1\n00:00:01,000 --> 00:00:02,000\nGuitar\n", encoding="utf-8")
        calls = []

        def run(command, **kwargs):
            calls.append(command)
            if command[2:4] == ["source.dub", "dynamic-background"]:
                snapshot = Path(command[command.index("--protected-srt") + 1])
                self.assertEqual(snapshot.read_text(encoding="utf-8"), demo.read_text(encoding="utf-8"))
            if command[2:4] == ["source.dub", "speak"]:
                self.assertIn("--protect-gaps", command)

        run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                     reviewed_source=source, reviewed_target=target, protected_srt=demo,
                     progress=lambda _: None)
        self.assertEqual(calls[-1][2:4], ["source.dub", "export"])

    def test_protected_demonstrations_must_fit_audio(self):
        demo = self.root / "demo.srt"
        demo.write_text("1\n00:00:02,000 --> 00:00:04,000\nGuitar\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "beyond"):
            protected_demonstrations(demo, 3)
        demo.write_text("", encoding="utf-8")
        self.assertEqual(protected_demonstrations(demo, 3), ("", []))

    def test_voice_snapshot_survives_edit_and_resume(self):
        from source.dub import speaker_models
        source, target = self.reviewed_pair()
        manifest = self.root / "voices.json"
        for label in "AB":
            (self.root / (label + ".onnx")).write_bytes(b"model")
            (self.root / (label + ".onnx.json")).write_text("{}")

        def assign(label):
            manifest.write_text(json.dumps({"speakers": {"A": "A.onnx", "B": "B.onnx"}, "cues": [label]}))

        renders = []

        def run(cmd, **kwargs):
            if cmd[3] == "speak":
                assign("B")
                frozen = Path(cmd[cmd.index("--speaker-manifest") + 1])
                model = speaker_models([1], None, frozen)[0]
                renders.append(model.name)
                Path(cmd[6]).write_text(model.name)
            elif cmd[3] == "dynamic-background":
                if interrupt:
                    raise Cancelled()
                Path(cmd[6]).write_bytes(b"bed")
            elif cmd[3] == "export":
                self.assertEqual(Path(cmd[5]).read_text(), "A.onnx")

        for interrupt in (True, False):
            assign("A")
            try:
                run_pipeline(self.video, self.assets, self.mrx, self.output, reviewed_source=source,
                             reviewed_target=target, speaker_manifest=manifest, resume=True,
                             run=run, progress=lambda _: None)
            except Cancelled:
                self.assertTrue(interrupt)
        self.assertEqual(renders, ["A.onnx"])

    def test_short_numbers_in_merged_source(self):
        from source.pipeline import check_short
        source = "00:00:00,000 --> 00:00:02,000\nFirst 12 dB, then 2 dB."
        template = "00:00:00,000 --> 00:00:01,000\n{} dB.\n\n00:00:01,000 --> 00:00:02,000\n{} dB."
        for values, expected in [((12, 2), 0), ((2, 12), 2)]:
            messages = []
            check_short(source, template.format(12, 2), template.format(*values), messages.append)
            self.assertEqual(sum(m.startswith("AVD_REVIEW numeric") for m in messages), expected)

    def test_report_collision_after_export(self):
        source, target = self.reviewed_pair()
        path = self.root / "script.json"
        recovery = self.root / "script.recovered.json"

        def run(cmd, **kwargs):
            if cmd[3] == "speak":
                report = Path(cmd[cmd.index("--fallback-report") + 1])
                report.write_text(json.dumps({"intervals": [], "details": [], "script": []}))
            elif cmd[3] == "export":
                self.output.write_bytes(b"video")
                path.write_text("existing")

        for blocked in (False, True):
            messages = []
            run_pipeline(self.video, self.assets, self.mrx, self.output, reviewed_source=source,
                         reviewed_target=target, narration_report=path, run=run, progress=messages.append)
            self.assertIn("AVD_REPORT_FAILED" if blocked else "AVD_REPORT_RECOVERED", messages)
            self.assertEqual(path.read_text(), "existing")
            self.assertEqual(self.output.read_bytes(), b"video")
            self.assertEqual(recovery.read_text(), "keep" if blocked else "[]")
            recovery.write_text("keep")
            path.unlink()
            self.output.unlink()

    def test_reviewed_speaker_manifest_uses_strict_narration(self):
        source, target = self.reviewed_pair()
        model = self.root / "other.onnx"
        model.write_bytes(b"voice")
        model.with_suffix(".onnx.json").write_text("{}")
        manifest = self.root / "speakers.json"
        manifest.write_text(json.dumps({"speakers": {"A": model.name}, "cues": ["A"]}))
        (self.assets / "imre/hu_HU-imre-medium.onnx").unlink()
        (self.assets / "imre/hu_HU-imre-medium.onnx.json").unlink()
        calls = []
        run_pipeline(self.video, self.assets, self.mrx, self.output,
                     reviewed_source=source, reviewed_target=target, speaker_manifest=manifest,
                     run=lambda command, **kwargs: calls.append(command), progress=lambda _: None)
        speak = next(c for c in calls if c[2:4] == ["source.dub", "speak"])
        self.assertIn("--speaker-manifest", speak)
        self.assertNotEqual(speak[speak.index("--speaker-manifest") + 1], str(manifest.resolve()))
        self.assertNotIn("--fallback-report", speak)
        self.assertNotIn("--share-time", speak)

    def test_speaker_manifest_requires_matching_reviewed_cues_and_models(self):
        source, target = self.reviewed_pair()
        manifest = self.root / "speakers.json"
        manifest.write_text(json.dumps({"speakers": {"A": "missing.onnx"}, "cues": ["A"]}))
        with self.assertRaisesRegex(ValueError, "requires reviewed"):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         speaker_manifest=manifest, progress=lambda _: None)
        with self.assertRaisesRegex(ValueError, "Missing voice model"):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         reviewed_source=source, reviewed_target=target,
                         speaker_manifest=manifest, progress=lambda _: None)
        target.write_text("1\n00:00:00,100 --> 00:00:00,500\nSzia\n\n"
                          "2\n00:00:00,500 --> 00:00:01,000\nVilág\n")
        with self.assertRaisesRegex(ValueError, "identical source and target"):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         reviewed_source=source, reviewed_target=target,
                         speaker_manifest=manifest, progress=lambda _: None)

    def test_changed_speaker_voice_invalidates_resume(self):
        source, target = self.reviewed_pair()
        model = self.root / "other.onnx"
        model.write_bytes(b"first")
        model.with_suffix(".onnx.json").write_text("{}")
        manifest = self.root / "speakers.json"
        manifest.write_text(json.dumps({"speakers": {"A": model.name}, "cues": ["A"]}))
        calls = []
        stop = False

        def run(command, **kwargs):
            nonlocal stop
            stage = command[3] if command[2] == "source.dub" else command[2]
            calls.append(stage)
            if stage == "speak":
                Path(command[6]).write_bytes(b"voice")
                stop = True

        def job():
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                         reviewed_source=source, reviewed_target=target, speaker_manifest=manifest,
                         resume=True, cancelled=lambda: stop, progress=lambda _: None)

        with self.assertRaises(Cancelled):
            job()
        model.write_bytes(b"second")
        calls.clear()
        stop = False
        with self.assertRaises(Cancelled):
            job()
        self.assertIn("speak", calls)

    def test_changed_protection_invalidates_resume(self):
        source, target = self.reviewed_pair()
        demo = self.root / "demo.srt"
        demo.write_text("1\n00:00:01,000 --> 00:00:02,000\nGuitar\n", encoding="utf-8")
        calls = []
        stop = False

        def run(command, **kwargs):
            nonlocal stop
            stage = command[3] if command[2] == "source.dub" else command[2]
            calls.append(stage)
            if stage in ("speak", "dynamic-background"):
                Path(command[6]).write_bytes(stage.encode())
            if stage == "speak":
                Path(command[command.index("--fallback-report") + 1]).write_text(
                    json.dumps({"intervals": [], "details": [], "adjustments": [{"tempo": 1.18}]}))
                stop = True

        def job():
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                         reviewed_source=source, reviewed_target=target, protected_srt=demo,
                         resume=True, cancelled=lambda: stop, progress=lambda _: None)

        with self.assertRaises(Cancelled):
            job()
        demo.write_text(demo.read_text().replace("Guitar", "Piano"), encoding="utf-8")
        calls.clear()
        stop = False
        with self.assertRaises(Cancelled):
            job()
        self.assertIn("speak", calls)

    def test_reviewed_subtitles_require_complete_matching_timing(self):
        source, target = self.reviewed_pair()
        with self.assertRaisesRegex(ValueError, "both reviewed"):
            reviewed_subtitles(source, None, 3)
        with self.assertRaisesRegex(ValueError, "beyond"):
            reviewed_subtitles(source, target, 0.5)
        target.write_text("1\n00:00:00,200 --> 00:00:01,100\nSzia\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exactly"):
            reviewed_subtitles(source, target, 3)

    def test_resume_keys_follow_validated_text_during_editor_save(self):
        from source.checkpoints import Checkpoints
        source, target = self.reviewed_pair()
        original = target.read_text(encoding="utf-8")
        folders = []

        def capture(*args, **kwargs):
            folders.append(Checkpoints(*args, **kwargs).folder)
            raise Cancelled("stop after cache selection")

        def edit(message):
            if message == "Checking local checkpoints":
                target.write_text(original.replace("Szia", "Hello"), encoding="utf-8")

        with patch("source.checkpoints.Checkpoints", side_effect=capture):
            for progress in (lambda _: None, edit, lambda _: None):
                with self.assertRaises(Cancelled):
                    run_pipeline(self.video, self.assets, self.mrx, self.output, resume=True,
                                 reviewed_source=source, reviewed_target=target, progress=progress)
        self.assertEqual(folders[0], folders[1])
        self.assertNotEqual(folders[1], folders[2])

    def test_reviewed_pair_skips_automatic_transcription_and_translation(self):
        source, target = self.reviewed_pair()
        (self.assets / "whisper/ggml-base.en.bin").unlink()
        (self.assets / "vad/ggml-silero-v5.1.2.bin").unlink()
        (self.assets / "opus").rmdir()
        calls = []

        def run(command, **kwargs):
            calls.append(command[2:4])
            if command[2] == "source.translation_review":
                self.assertEqual(Path(command[3]).read_text(), source.read_text())
                self.assertEqual(Path(command[4]).read_text(), target.read_text())
                subprocess.run(command, **kwargs)

        run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                     reviewed_source=source, reviewed_target=target, progress=lambda _: None)
        self.assertEqual(calls[0][0], "source.translation_review")
        self.assertEqual(calls[1:], [["source.dub", "speak"], ["source.dub", "dynamic-background"],
                                    ["source.dub", "export"]])

    def test_reviewed_translation_emits_advisory_checks_without_recognition_audit(self):
        source, target = self.reviewed_pair()
        source.write_text(source.read_text().replace("Hello", "Play 12"), encoding="utf-8")
        messages = []
        run_pipeline(self.video, self.assets, self.mrx, self.output,
                     reviewed_source=source, reviewed_target=target,
                     run=lambda *args, **kwargs: None, progress=messages.append)
        self.assertIn("AVD_COVERAGE translated 900/900 ms (100.0%)", messages)
        self.assertTrue(any(line.startswith("AVD_REVIEW numeric 00:00:00,100 - 00:00:01,000 ")
                            for line in messages))

    def test_translation_checks_are_ordered_and_include_details(self):
        from source.pipeline import report_translation_checks
        messages = []
        report_translation_checks({
            "numeric_token_warnings": [{"interval_ms": [2000, 3000],
                                        "source_only": {"12": 1}, "target_only": {}}],
            "language_warnings": [{"interval_ms": [0, 1000], "flags": ["possible_omission"]}],
            "pronunciation_candidates": [{"interval_ms": [1000, 1500], "term": "Example"}],
        }, messages.append)
        self.assertTrue(messages[0].startswith("AVD_REVIEW language 00:00:00,000"))
        self.assertIn("possible_omission", messages[0])
        self.assertTrue(messages[1].startswith("AVD_REVIEW pronunciation 00:00:01,000"))
        self.assertIn("Example", messages[1])
        self.assertIn('"12": 1', messages[2])

    def test_opt_in_script_pipeline(self):
        source, target = self.reviewed_pair()
        path = self.root / "script.json"

        def run(cmd, **kwargs):
            if cmd[3] == "speak":
                self.assertIn("--include-script", cmd)
                report = Path(cmd[cmd.index("--fallback-report") + 1])
                report.write_text(json.dumps({
                    "intervals": [], "details": [], "adjustments": [],
                    "script": [{"start_ms": 100, "end_ms": 1000, "choice": "full", "spoken": "Szia"}],
                }), encoding="utf-8")

        run_pipeline(self.video, self.assets, self.mrx, self.output, reviewed_source=source,
                     reviewed_target=target, narration_report=path, run=run, progress=lambda _: None)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))[0]["source"], "Hello")

    def test_short_subtitle_validation_and_resume(self):
        source, target = self.reviewed_pair()
        short = self.root / "short.srt"
        pair = dict(reviewed_source=source, reviewed_target=target)
        def job(**options):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         reviewed_short=short, run=run, progress=lambda _: None, **options)

        spoken = []
        def run(cmd, **kwargs):
            if cmd[2] == "source.dub" and cmd[3] == "speak":
                self.assertIn("--explain-fallbacks", cmd)
                snapshot = Path(cmd[cmd.index("--reviewed-short") + 1])
                self.assertNotEqual(snapshot, short)
                spoken.append(snapshot.read_text(encoding="utf-8"))
                Path(cmd[6]).write_bytes(b"voice")
                Path(cmd[cmd.index("--fallback-report") + 1]).write_text(
                    json.dumps({"intervals": [], "details": [], "adjustments": []}))
            elif cmd[2] == "source.dub":
                raise Cancelled("stop after voice")

        with self.assertRaisesRegex(ValueError, "reviewed subtitle pair"):
            job()
        with self.assertRaisesRegex(ValueError, "single-voice"):
            job(**pair, speaker_manifest="speakers.json")
        with self.assertRaisesRegex(ValueError, "separate SRT"):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         reviewed_short=source, run=run, progress=lambda _: None, **pair)
        for text in ("", target.read_text().replace("01,000", "00,999")):
            short.write_text(text)
            with self.assertRaisesRegex(ValueError, "match"):
                job(**pair)
        for word in ("Hej", "Hej", "Hahó"):
            short.write_text(target.read_text().replace("Szia", word), encoding="utf-8")
            with self.assertRaises(Cancelled):
                job(**pair, resume=True)
        self.assertEqual([s.splitlines()[-1] for s in spoken], ["Hej", "Hahó"])

    def test_reviewed_translation_change_invalidates_resume(self):
        source, target = self.reviewed_pair()
        calls = []
        stop = False

        def run(command, **kwargs):
            nonlocal stop
            stage = command[3] if command[2] == "source.dub" else command[2]
            calls.append(stage)
            if stage in ("speak", "dynamic-background", "export"):
                Path(command[6]).write_bytes(stage.encode())
            if stage == "speak":
                Path(command[command.index("--fallback-report") + 1]).write_text(
                    json.dumps({"intervals": [], "details": [], "adjustments": [{"tempo": 1.18}]}))
            if stage == "dynamic-background":
                stop = True

        def job():
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=run, resume=True,
                         reviewed_source=source, reviewed_target=target, cancelled=lambda: stop,
                         progress=lambda _: None)

        with self.assertRaises(Cancelled):
            job()
        target.write_text(target.read_text().replace("Szia", "Üdv"), encoding="utf-8")
        calls.clear()
        stop = False
        with self.assertRaises(Cancelled):
            job()
        self.assertEqual(calls, ["source.translation_review", "speak", "dynamic-background"])

    def test_corrupt_narration_report_invalidates_voice(self):
        from source.checkpoints import Checkpoints
        cache = Checkpoints(self.output, [self.video])
        voice, report = self.root / "voice.wav", self.root / "fallback.json"
        self.assertFalse(cache.restore_pair(voice, report))
        voice.write_bytes(b"pcm")
        report.write_bytes(b"details")
        cache.save_pair(voice, report)
        voice.unlink()
        report.unlink()
        next(p for p in cache.folder.iterdir() if p.read_bytes() == b"details").write_bytes(b"bad")
        retry = Checkpoints(self.output, [self.video])
        self.assertFalse(retry.restore_pair(voice, report))
        self.assertFalse(voice.exists())
        self.assertFalse(report.exists())

    def test_resume_after_cancel_and_corruption(self):
        calls = []
        progress_messages = []

        def run(cmd, **kwargs):
            stage = cmd[3] if cmd[2] == "source.dub" else cmd[2]
            calls.append(stage)
            if stage == "transcribe":
                Path(cmd[6]).write_text("1\n00:00:00,000 --> 00:00:00,100\nHello\n")
            elif stage == "source.translate":
                Path(cmd[5]).write_text("1\n00:00:00,000 --> 00:00:00,100\nSzia\n")
            elif stage != "source.translation_review":
                index = 6
                Path(cmd[index]).write_bytes(stage.encode())
                if stage == "speak":
                    Path(cmd[cmd.index("--fallback-report") + 1]).write_text(
                        json.dumps({"intervals": [], "details": [], "adjustments": []}))
            if stage == "transcribe":
                Path(cmd[cmd.index("--audit-report") + 1]).write_text(
                    '{"detected_duration_ms": 200, "recognized_duration_ms": 100, '
                    '"detected_windows": [[0, 100], [200, 300]], "windows": ['
                    '{"index": 1, "start_ms": 0, "end_ms": 100, "status": "recognized", "attempts": 1}, '
                    '{"index": 2, "start_ms": 200, "end_ms": 300, "status": "music", "attempts": 2}]}')

        def job(stop):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         progress=progress_messages.append, run=run, resume=True,
                         cancelled=lambda: len(calls) == stop)

        with self.assertRaises(Cancelled):
            job(5)
        calls.clear()
        progress_messages.clear()
        with self.assertRaises(Cancelled):
            job(1)
        self.assertEqual(calls, ["source.translation_review"])
        self.assertIn("AVD_COVERAGE recognized 100/200 ms (50.0%)", progress_messages)
        self.assertIn("AVD_COVERAGE translated 100/100 ms (100.0%)", progress_messages)
        self.assertIn("AVD_MISSED music 00:00:00,200 - 00:00:00,300 (window 2, 2 attempts)",
                      progress_messages)
        folder = next(self.root.glob(".avd-*"))
        next(p for p in folder.iterdir() if p.read_bytes() == b"speak").write_bytes(b"bad")
        calls.clear()
        job(99)
        self.assertEqual(calls, ["source.translation_review", "speak", "export"])
        self.assertFalse(folder.exists())

    def test_resume_invalidates_changed_input(self):
        def run(cmd, **kwargs):
            Path(cmd[6]).write_bytes(b"source")
            Path(cmd[cmd.index("--audit-report") + 1]).write_text(
                '{"detected_duration_ms": 100, "recognized_duration_ms": 100, '
                '"detected_windows": [[0, 100]], "windows": []}')
        for data in (b"first", b"second"):
            self.video.write_bytes(data)
            runner = Mock(side_effect=run)
            with self.assertRaises(Cancelled):
                run_pipeline(self.video, self.assets, self.mrx, self.output, run=runner,
                             resume=True, cancelled=lambda: runner.called, progress=lambda _: None)
            self.assertEqual(runner.call_args.args[0][3], "transcribe")

    def test_selected_language_survives_export(self):
        run = Mock()
        run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                     audio_stream_index=2, progress=lambda _: None)
        export = run.call_args.args[0]
        self.assertEqual(export[export.index("--source-language") + 1], "fra")

    def test_resume_invalidates_changed_audio_selection(self):
        calls = []

        def run(command, **kwargs):
            calls.append(command[3])
            Path(command[6]).write_bytes(b"source")
            Path(command[command.index("--audit-report") + 1]).write_text(
                '{"detected_duration_ms": 100, "recognized_duration_ms": 100, '
                '"detected_windows": [[0, 100]], "windows": []}')

        def job(index):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                         resume=True, audio_stream_index=index, progress=lambda _: None,
                         cancelled=lambda: len(calls) >= 1)

        with self.assertRaises(Cancelled):
            job(1)
        calls.clear()
        with self.assertRaises(Cancelled):
            job(2)
        self.assertEqual(calls, ["transcribe"])

    def test_resume_invalidates_changed_runtime(self):
        calls = []

        def run(command, **kwargs):
            calls.append(command[3])
            Path(command[6]).write_bytes(b"source")
            Path(command[command.index("--audit-report") + 1]).write_text(
                '{"detected_duration_ms": 100, "recognized_duration_ms": 100, '
                '"detected_windows": [[0, 100]], "windows": []}')

        fingerprint = "runtime-a"

        def job():
            with patch("source.checkpoints.runtime_fingerprint", return_value=fingerprint):
                run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                             resume=True, progress=lambda _: None,
                             cancelled=lambda: len(calls) >= 1)

        with self.assertRaises(Cancelled):
            job()
        calls.clear()
        fingerprint = "runtime-b"
        with self.assertRaises(Cancelled):
            job()
        self.assertEqual(calls, ["transcribe"])

    def test_legacy_separation_remains_selectable(self):
        runner = Mock()
        run_pipeline(self.video, self.assets, self.mrx, self.output, run=runner,
                     separated_background=True, progress=lambda _: None)
        background, export = [c.args[0] for c in runner.call_args_list[-2:]]
        self.assertEqual(background[3], "separate-background")
        self.assertIn("--speech-mask", export)
        self.assertEqual(export[export.index("--bed-gain-db") + 1], "-6.0")

    def test_default_does_not_require_mrx_weights(self):
        (self.mrx / "checkpoints/default_mrx_pre_trained_weights.pth").unlink()
        runner = Mock()
        self.invoke(runner)
        self.assertEqual(runner.call_args_list[-2].args[0][3], "dynamic-background")

    def test_order_and_mask(self):
        run = Mock()
        self.invoke(run)
        commands = [c.args[0] for c in run.call_args_list]
        self.assertTrue(all(c[1] == "-m" for c in commands))
        self.assertTrue(all(call.kwargs["cwd"] == Path(__file__).resolve().parents[1]
                            for call in run.call_args_list))
        self.assertEqual([c[2] for c in commands],
                         ["source.dub", "source.translate", "source.translation_review",
                          "source.dub", "source.dub", "source.dub"])
        self.assertEqual(commands[0][-6:-2], ["--audio-stream-index", "1", "--vad-model",
                                             str((self.assets / "vad/ggml-silero-v5.1.2.bin").resolve())])
        self.assertEqual(commands[0][-2], "--audit-report")
        self.assertEqual(commands[1][-2:], ["--group-cues", "--technical-glossary"])
        self.assertIn("--strict-timing", commands[2])
        self.assertIn("--reuse-voice", commands[3])
        self.assertIn("--share-time", commands[3])
        self.assertIn("--protect-gaps", commands[3])
        self.assertEqual(commands[3][-3:], ["--max-tempo", "1.25", "--compact-hu"])
        self.assertIn("--audio-stream-index", commands[-1])
        self.assertEqual(commands[-1][-2:], ["--audio-stream-index", "1"])
        self.assertEqual(commands[-2][3], "dynamic-background")
        self.assertIn("--speech-mask", commands[-2])
        self.assertIn(commands[0][6], commands[-2])
        self.assertEqual(commands[-2][5], commands[3][6])
        self.assertEqual(commands[-1][commands[-1].index("--bed") + 1], commands[-2][6])
        self.assertNotIn("--speech-mask", commands[-1])
        self.assertNotIn("--bed-gain-db", commands[-1])
        self.assertFalse(Path(commands[0][6]).parent.exists())
        self.assertEqual(self.video.read_bytes(), b"original")

    def test_failure_stops_pipeline(self):
        run = Mock(side_effect=[None, subprocess.CalledProcessError(1, "translate")])
        with self.assertRaises(subprocess.CalledProcessError):
            self.invoke(run)
        self.assertEqual(run.call_count, 2)
        self.assertFalse(self.output.exists())

    def test_preflight(self):
        run = Mock()
        self.output.touch()
        with self.assertRaises(ValueError):
            self.invoke(run)
        self.output.unlink()
        (self.mrx / "mrx.py").unlink()
        with self.assertRaises(ValueError):
            run_pipeline(self.video, self.assets, self.mrx, self.output, run=run,
                         separated_background=True, progress=lambda _: None)
        run.assert_not_called()

    def test_missing_vad_stops_before_processing(self):
        (self.assets / "vad/ggml-silero-v5.1.2.bin").unlink()
        run = Mock()
        with self.assertRaisesRegex(ValueError, "ggml-silero"):
            self.invoke(run)
        run.assert_not_called()

    def test_cancel_at_boundary(self):
        stopped = False

        def run(*args, **kwargs):
            nonlocal stopped
            stopped = True

        with self.assertRaises(Cancelled):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         progress=lambda _: None, run=run,
                         cancelled=lambda: stopped)
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.root.glob("avd-*")))

    def test_cancel_before_first_stage(self):
        run = Mock()
        with self.assertRaises(Cancelled):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         progress=lambda _: None, run=run, cancelled=lambda: True)
        run.assert_not_called()

    def test_real_export_with_fixture_audio(self):
        # Mock AI stages only; exercise the actual FFmpeg export.
        from source.dub import ff, probe
        self.video.unlink()
        ff("-f", "lavfi", "-i", "color=s=128x72:d=3",
           "-f", "lavfi", "-i", "sine=frequency=440:d=3",
           "-c:v", "mpeg4", "-c:a", "aac", self.video)
        fixture = "1\n00:00:00,000 --> 00:00:01,000\nSpeech\n"

        def run(command, **kwargs):
            script = command[2]
            if script == "source.translate":
                Path(command[5]).write_text(fixture)
            elif script == "source.translation_review":
                subprocess.run(command, **kwargs)
            elif command[3] == "transcribe":
                Path(command[6]).write_text(fixture)
            elif command[3] == "speak":
                ff("-f", "lavfi", "-i", "sine=frequency=900:d=0.8",
                   "-c:a", "pcm_s16le", command[6])
            else:
                subprocess.run(command, **kwargs)

        self.invoke(run)
        audio = [t for t in probe(self.output) if t["codec_type"] == "audio"]
        self.assertEqual([t["tags"]["language"] for t in audio], ["eng", "hun"])
        self.assertEqual(audio[1]["disposition"]["default"], 1)
        for track in ("0:v:0", "0:a:0"):
            def digest(path):
                return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i",
                    str(path), "-map", track, "-c", "copy", "-f", "hash", "-"])
            self.assertEqual(digest(self.video), digest(self.output))


class NarrationAuditTests(unittest.TestCase):
    def test_short_checks(self):
        from source.pipeline import check_short
        stamp = "1\n00:00:00,000 --> 00:00:01,000\n"
        for text, expected in [("2 dB.", "numeric"), ("12 Hz.", "numeric"),
                               ("Nem kell 12 dB.", "language")]:
            messages = []
            check_short(stamp + "Set it to 12 dB.", stamp + "Legyen 12 dB.",
                        stamp + text, messages.append)
            self.assertTrue(any(expected in m and "reviewed_short" in m for m in messages), messages)

    def test_reversed_instructions(self):
        from source.translation_review import language_warnings
        for en, wrong, correct, flag in [
            ("You must not unplug it.", "Nem tilos kihúzni.", "Nem szabad kihúzni.", "check_obligation"),
            ("Turn up the volume.", "Halkítsd le a hangerőt.", "Hangosítsd fel a hangerőt.",
             "possible_reversed_audio_level"),
            ("Reduce the gain.", "Hangosítsd az erősítést.", "Csökkentsd az erősítést.",
             "possible_reversed_audio_level"),
        ]:
            for hu in (wrong, correct):
                warnings = language_warnings([(0, 1000, en)], [(0, 1000, hu)])
                self.assertEqual(any(flag in w["flags"] for w in warnings), hu == wrong, hu)

    def test_script_file(self):
        from source.pipeline import save_script
        srt = "1\n00:00:00,000 --> 00:00:01,000\n"
        report = {"script": [{"start_ms": 0, "end_ms": 1000, "spoken": "Jó.", "choice": "reviewed"}],
                  "details": [{"start_ms": 1000, "end_ms": 2000, "reason": "tempo_limit"}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "review.json"
            save_script(path, report, srt + "Okay", srt + "Rendben")
            first, second = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual((first["source"], first["translation"], first["spoken"]), ("Okay", "Rendben", "Jó."))
            self.assertIsNone(second["spoken"])
            with self.assertRaises(FileExistsError):
                save_script(path, report, srt + "Okay", srt + "Rendben")


    def test_script_spanning_source_and_adjacent_translations(self):
        from source.pipeline import save_script
        source = "00:00:00,000 --> 00:00:02,000\nBoth"
        target = "00:00:00,000 --> 00:00:01,000\nA\n\n00:00:01,000 --> 00:00:02,000\nB"
        report = {"script": [{"start_ms": 1000, "end_ms": 2000}],
                  "details": [{"start_ms": 0, "end_ms": 1000}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "script.json"
            save_script(path, report, source, target)
            rows = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual([(r["source"], r["translation"]) for r in rows],
                             [("Both", "A"), ("Both", "B")])
