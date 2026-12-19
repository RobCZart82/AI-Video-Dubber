# SPDX-License-Identifier: GPL-3.0-or-later
import unittest
from pathlib import Path
from importlib.util import find_spec


@unittest.skipUnless(find_spec("PySide6"), "Qt unavailable")
class DetailsTests(unittest.TestCase):
    def test_restore_geometry(self):
        from source.simple import QApplication, SimpleWindow
        app = QApplication.instance() or QApplication([])
        for lang in ("hu", "en"):
            window = SimpleWindow(preview=True)
            window.lang = lang
            window.refresh()
            window.show()
            app.processEvents()
            window.resize(window.width() + 40, window.height() + 16)
            app.processEvents()
            before = window.size()
            positions = [b.y() for b in (window.choose, window.start, window.details_button)]
            for _ in range(3):
                window.details_button.click()
                app.processEvents()
                self.assertTrue(window.log.isVisible())
                self.assertGreater(window.height(), before.height())
                window.details_button.click()
                app.processEvents()
                self.assertFalse(window.log.isVisible())
                self.assertEqual(window.size(), before)
                self.assertEqual([b.y() for b in (window.choose, window.start, window.details_button)], positions)
            window.close()

    def test_long_job_intervals(self):
        from source.simple import QApplication, SimpleWindow, QProcess
        app = QApplication.instance() or QApplication([])
        window = SimpleWindow()
        window.state = "running"
        rows = [f"AVD_ORIGINAL {i:02}:00:00,100 - {i:02}:00:01,200" for i in range(510)]
        window.consume_output("AVD_RETAINED_MS 561000/")
        window.consume_output("1122000\r\n")
        window.consume_output("AVD_ORI")
        window.consume_output("\r\n".join(rows)[7:] + "\r\n" + "Separated\n" * 501)
        window.output = Path(__file__)
        window.finished(0, QProcess.ExitStatus.NormalExit)
        self.assertEqual(window.log.toPlainText().splitlines()[-510:], rows)
        self.assertIn("(510)", window.status.text())
        for lang, expected in (("hu", "561 mp · feliratozott időből 50,00%"),
                               ("en", "561 s · 50.00% of subtitled time")):
            window.lang = lang
            window.refresh()
            self.assertIn(expected, window.status.text())
        window.reset_log()
        self.assertIsNone(window.retained_summary)
        self.assertFalse(window.original_times)
        self.assertEqual(window.log.maximumBlockCount(), 500)
        window.close()

    def test_recognition_warnings_survive_rolling_log(self):
        from source.simple import QApplication, SimpleWindow, QProcess
        app = QApplication.instance() or QApplication([])
        window = SimpleWindow()
        window.state = "running"
        missed = [f"AVD_MISSED uncertain {i:02}:00:00,100 - {i:02}:00:01,200 (window {i + 1}, 2 attempts)"
                  for i in range(510)]
        original = "AVD_ORIGINAL 00:01:00,000 - 00:01:01,000"
        window.consume_output(missed[0][:12])
        window.consume_output(missed[0][12:] + "\r\n" + "\r\n".join(missed[1:]) + "\r\n" + original + "\r\n")
        window.consume_output("Separated\n" * 501)
        window.output = Path(__file__)
        window.finished(0, QProcess.ExitStatus.NormalExit)
        lines = window.log.toPlainText().splitlines()
        self.assertEqual(lines[-511:], missed + [original])
        self.assertIn("(510)", window.status.text())
        self.assertIn("(1)", window.status.text())
        window.lang = "hu"
        window.refresh()
        self.assertIn("Ellenőrizendő felismerési szakaszok", window.status.text())
        window.reset_log()
        self.assertFalse(window.missed_windows)
        self.assertFalse(window.original_times)
        self.assertEqual(window.log.maximumBlockCount(), 500)
        window.close()

    def test_translation_checks_survive_rolling_log_and_reset(self):
        from source.simple import QApplication, SimpleWindow, QProcess
        app = QApplication.instance() or QApplication([])
        window = SimpleWindow()
        window.lang = "en"
        window.state = "running"
        checks = [f'AVD_REVIEW numeric {i:02}:00:00,100 - {i:02}:00:01,200 {{}}'
                  for i in range(510)]
        window.consume_output(checks[0][:14])
        window.consume_output(checks[0][14:] + "\r\n" + "\r\n".join(checks[1:]) + "\r\n")
        window.consume_output("Separated\n" * 501)
        window.output = Path(__file__)
        window.finished(0, QProcess.ExitStatus.NormalExit)
        self.assertEqual(window.log.toPlainText().splitlines()[-510:], checks)
        self.assertIn("Translation checks to review (510)", window.status.text())
        window.lang = "hu"
        window.refresh()
        self.assertIn("Ellenőrizendő fordítási jelzések", window.status.text())
        window.reset_log()
        self.assertFalse(window.review_warnings)
        window.close()

    def test_recognition_warning_on_failed_job(self):
        from source.simple import QApplication, SimpleWindow, QProcess
        app = QApplication.instance() or QApplication([])
        window = SimpleWindow()
        window.state = "running"
        window.consume_output("AVD_MISSED music 00:00:01,000 - 00:00:02,000 (window 1, 2 attempts)\n")
        window.finished(1, QProcess.ExitStatus.NormalExit)
        self.assertEqual(window.state, "failed")
        self.assertIn("(1)", window.status.text())
        self.assertIn("AVD_MISSED music", window.log.toPlainText())
        window.close()

    def test_about_logo_tracks_palette(self):
        from PySide6.QtGui import QColor, QPalette
        from PySide6.QtWidgets import QLabel
        from source.simple import AboutDialog, QApplication, SimpleWindow
        app = QApplication.instance() or QApplication([])
        window = SimpleWindow()
        dialog = AboutDialog(window)
        about_labels = [label.text() for label in dialog.findChildren(QLabel)]
        self.assertTrue(any("0.1.10-dev · RobCZart" in label for label in about_labels))
        for background, ink in (("black", "#f0f5fc"), ("white", "#18243a")):
            palette = dialog.palette()
            palette.setColor(QPalette.ColorRole.Window, QColor(background))
            dialog.setPalette(palette)
            self.assertTrue(dialog.logo.renderer().isValid())
            image = dialog.logo.grab().toImage()
            self.assertTrue(any(image.pixelColor(x, y).name() == ink
                                for y in range(image.height()) for x in range(image.width())))
        dialog.close()
