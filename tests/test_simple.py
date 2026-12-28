# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path

try:
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication
    from source.simple import SimpleWindow
except ImportError:
    SimpleWindow = None


@unittest.skipIf(SimpleWindow is None, "Qt unavailable")
class SimpleTests(unittest.TestCase):
    def test_single_voice_limit_is_visible_in_both_languages(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            for preview, runtime in ((False, None), (True, {"python": "local"})):
                settings = QSettings(str(Path(folder) / "settings.ini"), QSettings.Format.IniFormat)
                window = SimpleWindow(settings, preview=preview, runtime=runtime)
                window.lang = "en"
                window.refresh()
                self.assertIn("All speakers use the same voice", window.notice.text())
                window.lang = "hu"
                window.refresh()
                self.assertIn("Minden beszélő ugyanazt a hangot kapja", window.notice.text())
                window.close()

    def test_language_and_state(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            settings = QSettings(str(Path(folder) / "settings.ini"), QSettings.Format.IniFormat)
            settings.setValue("language", "hu")
            window = SimpleWindow(settings)
            self.assertEqual(Path(window.process.workingDirectory()), Path(__file__).resolve().parents[1])
            self.assertEqual(window.start.text(), "Videó szinkronizálása…")
            self.assertFalse(window.start.isEnabled())
            window.source_edit.setText("example.mp4")
            window.lang = "en"
            window.refresh()
            self.assertEqual(window.choose.text(), "Browse…")
            self.assertEqual(window.save_edit.text(), "example-HU.mp4")
            self.assertTrue(window.start.isEnabled())
            window.state = "running"
            window.refresh()
            self.assertFalse(window.start.isEnabled())
            self.assertFalse(window.gear.isEnabled())
            window.consume_output("AVD_STA")
            window.consume_output("GE 1/6\r\nnoise\nAVD_STAGE 3/6\n")
            self.assertEqual(window.stage, 1)
            self.assertEqual(window.progress.value(), 0)
            window.consume_output("AVD_STAGE 2/6\n")
            self.assertEqual(window.progress.value(), 1)
            self.assertIn("Translating", window.status.text())
            window.consume_output("AVD_COVERAGE recognized 1800/2700 ms (66.7%)\n")
            self.assertIn("1800/2700 ms", window.status.text())
            window.lang = "hu"
            window.refresh()
            self.assertIn("Fordítás", window.status.text())
            window.state = "preparing"
            window.refresh()
            self.assertFalse(window.start.isEnabled())
            self.assertFalse(window.setup_button.isEnabled())
            self.assertEqual(window.progress.maximum(), 0)
            from PySide6.QtCore import QProcess
            window.finished(0, QProcess.ExitStatus.NormalExit)
            self.assertEqual(window.state, "models_ready")
            self.assertTrue(window.setup_button.isEnabled())
            window.state = "failed"
            window.refresh()
            self.assertTrue(window.start.isEnabled())
            self.assertFalse(window.open_button.isEnabled())
            window.close()

    def test_browse_and_edit_paths(self):
        from unittest.mock import patch
        app = QApplication.instance() or QApplication([])
        w = SimpleWindow()
        w.lang = "hu"
        w.refresh()
        self.assertEqual(w.choose.text(), "Tallózás…")
        self.assertEqual(w.browse_save.text(), w.choose.text())
        with patch("source.simple.QFileDialog.getOpenFileName", return_value=("Zene próba.MP4", "")):
            w.choose.click()
        self.assertEqual(w.save_edit.text(), "Zene próba-HU.mp4")
        w.source_edit.setText("two.mp4")
        self.assertEqual(w.save_edit.text(), "two-HU.mp4")
        with patch("source.simple.QFileDialog.getSaveFileName", return_value=("custom", "")):
            w.browse_save.click()
        w.source_edit.setText("three.mp4")
        w.lang = "en"
        w.refresh()
        with patch("source.simple.QFileDialog.getSaveFileName", return_value=("", "")):
            w.browse_save.click()
        self.assertEqual(w.save_edit.text(), "custom.mp4")
        w.save_edit.clear()
        self.assertFalse(w.start.isEnabled())
        w.close()

    def test_launch_uses_visible_paths(self):
        from unittest.mock import patch
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            w = SimpleWindow()
            src = Path(folder) / "gitár próba.mp4"
            src.touch()
            w.source_edit.setText(str(src))
            tracks = [{"index": 1, "ordinal": 1, "language": "eng", "title": "",
                       "codec": "aac", "channels": 2, "sample_rate": 48000}]
            with patch.object(w.process, "start") as launch, \
                    patch("source.simple.QMessageBox.warning") as warn, \
                    patch("source.media_preflight.probe_audio_tracks", return_value=tracks):
                for target in (src, src.with_suffix(".wav"), src / "missing.mp4"):
                    w.save_edit.setText(str(target))
                    w.start.click()
                self.assertEqual(warn.call_count, 3)
                launch.assert_not_called()
                output = Path(folder) / "új videó.mp4"
                w.save_edit.setText(str(output))
                with patch("source.simple.QFileDialog.getSaveFileName") as dialog:
                    w.start.click()
                    dialog.assert_not_called()
                args = launch.call_args.args[1]
                self.assertIn(str(src), args)
                self.assertIn(str(output), args)
                self.assertEqual(args[-2:], ["--audio-stream-index", "1"])
                for widget in (w.source_edit, w.save_edit, w.choose, w.browse_save):
                    self.assertFalse(widget.isEnabled())
                w.cleanup_cancel()
                w.state = "done"
                w.save_edit.setText("new.mp4")
                self.assertIsNone(w.output)
                self.assertFalse(w.open_button.isEnabled())
            w.close()

    def test_selects_english_track_in_either_stream_order(self):
        from unittest.mock import patch
        app = QApplication.instance() or QApplication([])
        english = {"language": "eng", "title": "English"}
        hungarian = {"language": "hun", "title": "Magyar"}
        for tracks, selected_index in (
            ([dict(english, index=2, ordinal=1, codec="aac", channels=2, sample_rate=48000),
             dict(hungarian, index=3, ordinal=2, codec="aac", channels=2, sample_rate=48000)], 2),
            ([dict(hungarian, index=2, ordinal=1, codec="aac", channels=2, sample_rate=48000),
             dict(english, index=3, ordinal=2, codec="aac", channels=2, sample_rate=48000)], 3),
        ):
            with self.subTest(selected_index=selected_index), tempfile.TemporaryDirectory() as folder:
                w = SimpleWindow()
                source = Path(folder) / "input.mp4"
                source.touch()
                w.source_edit.setText(str(source))
                with patch.object(w.process, "start") as launch, \
                     patch("source.media_preflight.probe_audio_tracks", return_value=tracks), \
                     patch("source.simple.QInputDialog") as choose_dialog, \
                     patch("source.simple.QMessageBox.warning") as warn:
                    w.start.click()
                    warn.assert_not_called()
                    self.assertEqual(launch.call_args.args[1][-2:],
                                     ["--audio-stream-index", str(selected_index)])
                    choose_dialog.getItem.assert_not_called()
                w.cleanup_cancel()
                w.state = "done"
                w.close()

    def test_never_silently_substitute_non_english_for_surround(self):
        from unittest.mock import patch
        app = QApplication.instance() or QApplication([])
        w = SimpleWindow()
        self.addCleanup(w.close)
        for language in ("hun", "und"):
            tracks = [dict(index=1, ordinal=1, language="eng", channels=6),
                      dict(index=2, ordinal=2, language=language, channels=2, codec="aac", title="")]
            with patch("source.media_preflight.probe_audio_tracks", return_value=tracks), patch(
                    "source.simple.QInputDialog.getItem", return_value=("", False)) as dialog:
                self.assertIsNone(w.select_audio_stream(Path("input.mp4")))
                dialog.assert_called_once()

    def test_asks_when_audio_language_tags_are_missing(self):
        from unittest.mock import patch
        app = QApplication.instance() or QApplication([])
        tracks = [
            {"index": 1, "ordinal": 1, "language": "und", "title": "", "codec": "aac",
             "channels": 2, "sample_rate": 48000},
            {"index": 2, "ordinal": 2, "language": "und", "title": "", "codec": "aac",
             "channels": 2, "sample_rate": 48000},
        ]
        with tempfile.TemporaryDirectory() as folder:
            w = SimpleWindow()
            source = Path(folder) / "input.mp4"
            source.touch()
            w.source_edit.setText(str(source))
            selected_label = "Track 2 · und · aac · 2 ch"
            with patch.object(w.process, "start") as launch, \
                 patch("source.media_preflight.probe_audio_tracks", return_value=tracks), \
                 patch("source.simple.QInputDialog") as choose_dialog, \
                 patch("source.simple.QMessageBox.warning") as warn:
                choose_dialog.getItem.return_value = (selected_label, True)
                w.start.click()
                warn.assert_not_called()
                choose_dialog.getItem.assert_called_once()
                self.assertEqual(launch.call_args.args[1][-2:], ["--audio-stream-index", "2"])
            w.cleanup_cancel()
            w.state = "done"
            w.close()

    def test_reviewed_subtitles_are_validated_and_passed_to_pipeline(self):
        from unittest.mock import patch
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video, en, hu = (root / name for name in ("input.mp4", "en.srt", "hu.srt"))
            video.touch()
            en.write_text("1\n00:00:00,100 --> 00:00:01,000\nHello.\n", encoding="utf-8")
            hu.write_text("1\n00:00:00,100 --> 00:00:01,000\nSzia.\n", encoding="utf-8")
            w = SimpleWindow(QSettings(str(root / "settings.ini"), QSettings.Format.IniFormat))
            w.lang = "hu"
            w.refresh()
            self.assertFalse(w.review_action.isEnabled())
            w.source_edit.setText(str(video))
            self.assertTrue(w.review_action.isEnabled())
            with patch("source.simple.QFileDialog.getOpenFileName",
                       side_effect=[(str(en), ""), (str(hu), "")]):
                w.review_action.trigger()
            self.assertEqual(w.reviewed_pair, (en.resolve(), hu.resolve()))
            self.assertIn("Lektorált feliratok", w.status.text())
            self.assertTrue(w.short_action.isEnabled())
            short = root / "short.srt"
            short.write_text(hu.read_text(encoding="utf-8").replace("Szia.", "Hej."), encoding="utf-8")
            with patch("source.simple.QFileDialog.getOpenFileName", return_value=(str(short), "")):
                w.short_action.trigger()
                self.assertIn(short.name, w.status.text())
                w.clear_short_action.trigger()
                self.assertIsNone(w.reviewed_short)
                w.short_action.trigger()
            valid = hu.read_text(encoding="utf-8")
            hu.write_text(valid.replace("00:00:01,000", "00:00:00,500"), encoding="utf-8")
            with patch.object(w.process, "start") as launch, \
                 patch("source.simple.QMessageBox.warning") as warning:
                w.start_job()
                warning.assert_called_once()
                launch.assert_not_called()
            hu.write_text(valid, encoding="utf-8")
            tracks = [{"index": 1, "ordinal": 1, "language": "eng", "title": "",
                       "codec": "aac", "channels": 2, "sample_rate": 48000}]
            with patch.object(w.process, "start") as launch, \
                 patch("source.media_preflight.probe_audio_tracks", return_value=tracks):
                w.start_job()
                args = launch.call_args.args[1]
                self.assertEqual(args[args.index("--reviewed-source") + 1], str(en.resolve()))
                self.assertEqual(args[args.index("--reviewed-target") + 1], str(hu.resolve()))
                self.assertEqual(args[args.index("--reviewed-short") + 1], str(short.resolve()))
            w.cleanup_cancel()
            w.state = "ready"
            w.refresh()
            w.auto_action.trigger()
            self.assertIsNone(w.reviewed_short)
            self.assertFalse(w.short_action.isEnabled())
            self.assertIsNone(w.reviewed_pair)
            self.assertFalse(w.auto_action.isEnabled())
            w.close()

    def test_reviewed_selection_cancel_invalid_and_source_change(self):
        from unittest.mock import patch
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            en, hu = root / "en.srt", root / "hu.srt"
            en.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello.\n")
            hu.write_text("1\n00:00:00,000 --> 00:00:00,500\nSzia.\n")
            w = SimpleWindow(QSettings(str(root / "settings.ini"), QSettings.Format.IniFormat))
            w.source_edit.setText(str(root / "first.mp4"))
            w.reviewed_pair = (en, hu)
            with patch("source.simple.QFileDialog.getOpenFileName",
                       side_effect=[(str(en), ""), ("", "")]):
                w.choose_reviewed_subtitles()
            self.assertEqual(w.reviewed_pair, (en, hu))
            with patch("source.simple.QFileDialog.getOpenFileName",
                       side_effect=[(str(en), ""), (str(hu), "")]), \
                 patch("source.simple.QMessageBox.warning") as warning:
                w.choose_reviewed_subtitles()
                warning.assert_called_once()
            self.assertEqual(w.reviewed_pair, (en, hu))
            w.source_edit.setText(str(root / "second.mp4"))
            self.assertIsNone(w.reviewed_pair)
            w.close()

    def test_prepare_drafts_runs_local_two_stage_job(self):
        from unittest.mock import patch
        from PySide6.QtCore import QProcess
        from source.simple import DRAFT_FILES
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "gitár.mp4"
            video.touch()
            w = SimpleWindow(QSettings(str(root / "settings.ini"), QSettings.Format.IniFormat))
            w.lang = "hu"
            w.refresh()
            self.assertFalse(w.draft_action.isEnabled())
            w.source_edit.setText(str(video))
            self.assertTrue(w.draft_action.isEnabled())
            tracks = [{"index": 2, "ordinal": 1, "language": "eng", "title": "",
                       "codec": "aac", "channels": 2, "sample_rate": 48000}]
            with patch("source.media_preflight.probe_audio_tracks", return_value=tracks), \
                 patch("source.simple.QFileDialog.getExistingDirectory", return_value=str(root)), \
                 patch("source.simple.QInputDialog.getText", return_value=("vázlat", True)), \
                 patch.object(w.process, "start") as launch:
                w.draft_action.trigger()
                args = launch.call_args.args[1]
                self.assertEqual(args[args.index("--prepare-review-dir") + 1], str(root / "vázlat"))
                self.assertEqual(args[-2:], ["--audio-stream-index", "2"])
                self.assertNotIn("--reviewed-source", args)
                self.assertNotIn("--resume", args)
                self.assertFalse(Path(args[5]).exists())
            self.assertEqual(w.state, "drafting")
            self.assertFalse(w.start.isEnabled())
            self.assertFalse(w.gear.isEnabled())
            self.assertEqual(w.progress.maximum(), 2)
            w.consume_output("AVD_STAGE 1/2\n")
            self.assertIn("Beszéd felismerése", w.status.text())
            w.consume_output("AVD_STAGE 2/2\n")
            self.assertFalse(w.cancel_button.isEnabled())
            (root / "vázlat").mkdir()
            for name in DRAFT_FILES:
                (root / "vázlat" / name).touch()
            w.finished(0, QProcess.ExitStatus.NormalExit)
            self.assertEqual(w.state, "drafts_ready")
            self.assertTrue(w.open_button.isEnabled())
            self.assertIn(str(root / "vázlat"), w.status.text())
            self.assertIsNone(w.cancel_dir)
            with patch("source.simple.QDesktopServices.openUrl", return_value=True) as open_url:
                w.open_button.click()
                self.assertEqual(Path(open_url.call_args.args[0].toLocalFile()), root / "vázlat")
            with patch("source.simple.QFileDialog.getOpenFileName", return_value=("", "")) as choose:
                w.choose_reviewed_subtitles()
                self.assertEqual(choose.call_args.args[2], str(root / "vázlat/source-en-grouped.srt"))
            w.close()

    def test_narration_report_destination(self):
        from unittest.mock import patch
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "lesson.mp4"
            video.touch()
            w = SimpleWindow(QSettings(str(root / "settings.ini"), QSettings.Format.IniFormat))
            self.assertFalse(w.report_action.isEnabled())
            w.source_edit.setText(str(video))
            path = root / "report.json"
            with patch("source.simple.QFileDialog.getSaveFileName", return_value=(str(root / "report"), "")):
                w.report_action.trigger()
                self.assertEqual(w.report_path, path)
                self.assertIn(str(path), w.status.text())
                w.report_clear.trigger()
                self.assertIsNone(w.report_path)
                w.report_action.trigger()
                w.source_edit.setText(str(root / "other.mp4"))
                self.assertIsNone(w.report_path)
                w.source_edit.setText(str(video))
                w.report_action.trigger()
            with patch("source.simple.QFileDialog.getSaveFileName", return_value=("", "")):
                w.report_action.trigger()
                self.assertEqual(w.report_path, path)
            with patch.object(w, "select_audio_stream", return_value=1), patch.object(w.process, "start") as launch:
                path.write_text("existing")
                with patch("source.simple.QMessageBox.warning") as warning:
                    w.start_job()
                    warning.assert_called_once()
                    launch.assert_not_called()
                    self.assertEqual(path.read_text(), "existing")
                path.unlink()
                w.start_job()
                args = launch.call_args.args[1]
                self.assertEqual(args[args.index("--narration-report") + 1], str(path))
                self.assertFalse(w.report_clear.isEnabled())
                self.assertFalse(w.report_action.isEnabled())
                from PySide6.QtCore import QProcess
                w.consume_output("AVD_REPORT_REC")
                w.consume_output("OVERED\n")
                w.output.touch()
                w.finished(0, QProcess.ExitStatus.NormalExit)
                self.assertEqual(w.state, "done")
                self.assertIn("report.recovered.json", w.status.text())
                self.assertIn(w.tr_key("report_recovered"), w.status.text())
                w.state = "running"
                w.consume_output("AVD_REPORT_FAILED\n")
                w.finished(0, QProcess.ExitStatus.NormalExit)
                self.assertIn(w.tr_key("report_failed"), w.status.text())
            w.deleteLater()

    def test_save_review_files_during_automatic_dub(self):
        from unittest.mock import patch
        from PySide6.QtCore import QProcess
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "lesson.mp4"
            video.touch()
            w = SimpleWindow(QSettings(str(root / "settings.ini"), QSettings.Format.IniFormat))
            self.assertFalse(w.save_review_action.isEnabled())
            w.source_edit.setText(str(video))
            self.assertTrue(w.save_review_action.isEnabled())
            with patch("source.simple.QFileDialog.getExistingDirectory", return_value=str(root)), \
                 patch("source.simple.QInputDialog.getText", return_value=("review", True)):
                w.save_review_action.trigger()
            destination = root / "review"
            self.assertEqual(w.save_review_folder, destination)
            self.assertIn(str(destination), w.status.text())
            self.assertFalse(w.open_saved_review_action.isEnabled())
            with patch.object(w, "select_audio_stream", return_value=1), \
                 patch.object(w.process, "start") as launch:
                w.start_job()
                args = launch.call_args.args[1]
                self.assertEqual(args[args.index("--save-review-dir") + 1], str(destination))
            destination.mkdir()
            w.consume_output("AVD_REVIEW_SA")
            w.consume_output("VED\n")
            w.output.touch()
            w.finished(0, QProcess.ExitStatus.NormalExit)
            self.assertTrue(w.open_saved_review_action.isEnabled())
            with patch("source.simple.QDesktopServices.openUrl", return_value=True) as open_url:
                w.open_saved_review_action.trigger()
                self.assertEqual(Path(open_url.call_args.args[0].toLocalFile()), destination)
            w.clear_save_review_action.trigger()
            self.assertIsNone(w.save_review_folder)
            self.assertFalse(w.open_saved_review_action.isEnabled())
            w.close()

    def test_prepare_drafts_rejects_existing_or_invalid_names_and_cancel(self):
        from unittest.mock import patch
        from PySide6.QtCore import QProcess
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "input.mp4"
            video.touch()
            (root / "existing").mkdir()
            w = SimpleWindow()
            w.source_edit.setText(str(video))
            with patch.object(w, "select_audio_stream", return_value=1), \
                 patch("source.simple.QFileDialog.getExistingDirectory", return_value=str(root)), \
                 patch.object(w.process, "start") as launch, \
                 patch("source.simple.QMessageBox.warning") as warning:
                for name in ("existing", "../escape", "a\\b", "..", ""):
                    with patch("source.simple.QInputDialog.getText", return_value=(name, True)):
                        w.prepare_review_drafts()
                self.assertEqual(warning.call_count, 5)
                with patch("source.simple.QInputDialog.getText", return_value=("", False)):
                    w.prepare_review_drafts()
                launch.assert_not_called()
            w.state = "drafting"
            w.stage = 1
            w.cancel_dir = tempfile.TemporaryDirectory()
            w.request_stop()
            self.assertTrue((Path(w.cancel_dir.name) / "stop").exists())
            w.finished(3, QProcess.ExitStatus.NormalExit)
            self.assertEqual(w.state, "cancelled")
            w.state = "drafting"
            w.draft_folder = root / "missing"
            w.finished(0, QProcess.ExitStatus.NormalExit)
            self.assertEqual(w.state, "draft_failed")
            w.close()

    def test_protected_intervals_validate_and_reach_pipeline(self):
        from unittest.mock import patch
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video, en, hu, protected = (root / n for n in ("video.mp4", "en.srt", "hu.srt", "demo.srt"))
            video.touch()
            en.write_text("1\n00:00:00,100 --> 00:00:01,000\nHello.\n", encoding="utf-8")
            hu.write_text("1\n00:00:00,100 --> 00:00:01,000\nSzia.\n", encoding="utf-8")
            protected.write_text("1\n00:00:01,000 --> 00:00:02,000\nGuitar\n", encoding="utf-8")
            w = SimpleWindow(QSettings(str(root / "settings.ini"), QSettings.Format.IniFormat))
            w.lang = "hu"
            w.refresh()
            self.assertFalse(w.protect_action.isEnabled())
            w.source_edit.setText(str(video))
            w.reviewed_pair = (en, hu)
            self.assertTrue(w.set_protected_intervals(protected))
            self.assertIn("Védett időszakok", w.status.text())
            tracks = [{"index": 1, "ordinal": 1, "language": "eng", "title": "",
                       "codec": "aac", "channels": 2, "sample_rate": 48000}]
            with patch.object(w.process, "start") as launch, \
                 patch("source.media_preflight.probe_audio_tracks", return_value=tracks):
                w.start_job()
                args = launch.call_args.args[1]
                self.assertEqual(args[args.index("--protected-srt") + 1], str(protected.resolve()))
            w.cleanup_cancel()
            w.state = "ready"
            w.refresh()
            protected.write_text("1\n00:00:00,900 --> 00:00:02,000\nGuitar\n", encoding="utf-8")
            with patch.object(w.process, "start") as launch, patch("source.simple.QMessageBox.warning") as warn:
                w.start_job()
                warn.assert_called_once()
                launch.assert_not_called()
                self.assertFalse(w.set_protected_intervals(protected))
            self.assertEqual(w.protected_file, protected.resolve())
            w.clear_protect_action.trigger()
            self.assertIsNone(w.protected_file)
            self.assertFalse(w.clear_protect_action.isEnabled())
            protected.write_text("1\n00:00:01,000 --> 00:00:02,000\nGuitar\n", encoding="utf-8")
            self.assertTrue(w.set_protected_intervals(protected))
            w.source_edit.setText(str(root / "other.mp4"))
            self.assertIsNone(w.protected_file)
            w.close()

    def test_review_selection_cannot_overlap_protected_intervals(self):
        from unittest.mock import patch
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            en, hu, protected = (root / n for n in ("en.srt", "hu.srt", "demo.srt"))
            en.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello.\n", encoding="utf-8")
            hu.write_text("1\n00:00:00,000 --> 00:00:01,000\nSzia.\n", encoding="utf-8")
            protected.write_text("1\n00:00:00,500 --> 00:00:02,000\nGuitar\n", encoding="utf-8")
            w = SimpleWindow()
            w.source_edit.setText(str(root / "video.mp4"))
            self.assertTrue(w.set_protected_intervals(protected))
            with patch("source.simple.QFileDialog.getOpenFileName", side_effect=[(str(en), ""), (str(hu), "")]), \
                 patch("source.simple.QMessageBox.warning") as warn:
                w.choose_reviewed_subtitles()
                warn.assert_called_once()
            self.assertIsNone(w.reviewed_pair)
            protected.write_text("", encoding="utf-8")
            with patch("source.simple.QMessageBox.warning") as warn:
                self.assertFalse(w.set_protected_intervals(protected))
                warn.assert_called_once()
            w.close()


@unittest.skipIf(SimpleWindow is None, "Qt unavailable")
class OutputTests(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.window = SimpleWindow(QSettings(str(self.root / "settings.ini"), QSettings.Format.IniFormat))
        self.addCleanup(self.window.close)

    def test_open_video_errors_and_success(self):
        from unittest.mock import patch
        w = self.window
        w.output = self.root / "árvíz.mp4"
        w.state = "done"
        with patch("source.simple.QDesktopServices") as desktop, patch("source.simple.QMessageBox") as box:
            w.open_video()
            desktop.openUrl.assert_not_called()
            self.assertIn(str(w.output), box.warning.call_args.args[-1])
            w.output.touch()
            desktop.openUrl.side_effect = [False, True]
            w.open_video()
            self.assertEqual(box.warning.call_count, 2)
            w.open_video()
            self.assertEqual(box.warning.call_count, 2)
            self.assertEqual(desktop.openUrl.call_count, 2)

    def test_failed_sample_then_retry(self):
        from unittest.mock import patch
        from source.simple import QProcess, VoiceDialog
        d = VoiceDialog(self.window)
        d.sample = self.root / "old.wav"
        d.sample.touch()
        target = self.root / "new.wav"
        with patch("source.simple.QFileDialog") as files, patch.object(QProcess, "start"):
            files.getOpenFileName.return_value = (str(self.root / "model.onnx"), "")
            files.getSaveFileName.return_value = (str(target), "")
            d.generate()
            d.finished_sample(1, QProcess.ExitStatus.NormalExit)
            self.assertFalse(d.listen.isEnabled())
            self.assertIsNone(d.sample)
            d.generate()
            target.touch()
            d.finished_sample(0, QProcess.ExitStatus.NormalExit)
            self.assertTrue(d.listen.isEnabled())
            self.assertEqual(d.sample, target)
