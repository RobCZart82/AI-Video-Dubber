import os
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@unittest.skipUnless(find_spec("PySide6"), "Install desktop dependencies")
class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from source import desktop

        cls.ui = desktop
        cls.app = desktop.QApplication.instance() or desktop.QApplication([])

    def test_steps(self):
        w = self.ui.Window()
        w.show()
        for i, keys in enumerate(self.ui.VISIBLE):
            w.step.setCurrentIndex(i)
            self.assertEqual(
                {k for k, f in w.fields.items() if f.isVisible()}, set(keys)
            )
        w.close()

    def test_export(self):
        from PySide6.QtTest import QSignalSpy

        from source.dub import ff, probe

        with tempfile.TemporaryDirectory() as folder:
            video, wav, out = [
                Path(folder) / n for n in ("clip.mp4", "hang.wav", "új film.mp4")
            ]
            ff(
                "-f",
                "lavfi",
                "-i",
                "color=s=128x72:d=2",
                "-f",
                "lavfi",
                "-i",
                "sine=d=2",
                "-c:v",
                "mpeg4",
                "-c:a",
                "aac",
                video,
            )
            ff("-f", "lavfi", "-i", "sine=d=1", wav)
            w = self.ui.Window()
            w.step.setCurrentIndex(3)
            w.fields["video"].setText(str(video))
            w.fields["voice"].setText(str(wav))
            spy = QSignalSpy(w.process.finished)
            with patch.object(
                self.ui.QFileDialog, "getSaveFileName", return_value=(str(out), "")
            ):
                w.start()
                self.assertTrue(spy.wait(30000), w.process.errorString() + " " + w.log.toPlainText())
                self.assertTrue(w.panel.isEnabled())
                self.assertTrue(out.exists(), w.log.toPlainText())
                self.assertEqual(probe(out)[-1]["tags"]["language"], "hun")
                w.start()
                self.assertIn("unused", w.status.text())
            w.close()


    def test_detect_command(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            video = root / "in.mp4"
            video.touch()
            values = {"video": str(video), "assets": str(root)}
            args = self.ui.command(4, values, root / "mask.srt")
            self.assertEqual(args[:2], ["-m", "source.dub"])
            self.assertEqual(args[2], "detect-speech")
            self.assertTrue(args[4].endswith("ggml-silero-v5.1.2.bin"))


    def test_separation_command(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            video = root / "in.mp4"
            video.touch()
            args = self.ui.command(5, {"video": str(video), "mrx": str(root)}, root / "bed.wav")
            self.assertEqual(args[2], "separate-background")
            self.assertEqual(args[4], str(root.resolve()))

    def test_gain_control_and_command(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            paths = {k: root / k for k in ("video", "voice", "bed", "speech_mask")}
            for path in paths.values():
                path.touch()
            w = self.ui.Window()
            w.show()
            w.step.setCurrentIndex(3)
            self.assertTrue(w.bed_gain.isVisible())
            self.assertFalse(w.bed_gain.isEnabled())
            for k, path in paths.items():
                w.fields[k].setText(str(path))
            self.assertTrue(w.bed_gain.isEnabled())
            self.assertEqual(w.bed_gain.value(), 0)
            w.bed_gain.setValue(-12)
            values = {k: str(v) for k, v in paths.items()}
            values["bed_gain_db"] = w.bed_gain.value()
            self.assertIn("--bed-gain-db=-12", self.ui.command(3, values, root / "out.mp4"))
            w.fields["bed"].clear()
            self.assertFalse(w.bed_gain.isEnabled())
            self.assertEqual(w.bed_gain.value(), 0)
            values["bed"] = ""
            with self.assertRaises(ValueError):
                self.ui.command(3, values, root / "out.mp4")
            w.step.setCurrentIndex(0)
            self.assertFalse(w.bed_gain.isVisible())
            w.close()

    def test_translation_review(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source, target = root / "en.srt", root / "hu.srt"
            source.write_text("1\n00:00:00,000 --> 00:00:02,000\n500 ohms Fender\n", encoding="utf-8")
            target.write_text("1\n00:00:00,000 --> 00:00:01,000\n250 ohm Fender\n", encoding="utf-8")
            w = self.ui.Window()
            w.show()
            w.step.setCurrentIndex(2)
            self.assertTrue(w.check_translation.isVisible())
            w.check_translation.click()
            self.assertIn("Select both", w.status.text())
            w.fields["english"].setText(str(source))
            w.fields["hungarian"].setText(str(target))
            w.check_translation.click()
            self.assertIn("50.0%", w.log.toPlainText())
            self.assertIn("500", w.log.toPlainText())
            self.assertIn("250", w.log.toPlainText())
            self.assertIn("Missing timing", w.log.toPlainText())
            self.assertIn("Fender → Fender", w.log.toPlainText())
            timing = "1\n00:00:00,000 --> 00:00:01,000\n"
            source.write_text(timing + "From 20 Hz to 40 Hz", encoding="utf-8")
            target.write_text(timing + "40 Hz-től 20 Hz-ig", encoding="utf-8")
            w.check_translation.click()
            self.assertIn("reversed range endpoints", w.log.toPlainText())
            self.assertNotIn("source only {}", w.log.toPlainText())
            self.assertEqual(w.step.currentIndex(), 2)
            self.assertTrue(w.run.isEnabled())
            w.step.setCurrentIndex(3)
            self.assertFalse(w.check_translation.isVisible())
            w.close()

    def test_protected_demonstrations(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            values = {k: "" for k in self.ui.FIELDS}
            for k in ("video", "voice", "hungarian", "protected", "speech_mask"):
                path = root / k
                path.touch()
                values[k] = str(path)
            values["assets"] = str(root)
            w = self.ui.Window()
            w.show()
            w.step.setCurrentIndex(2)
            self.assertTrue(w.fields["protected"].isVisible())
            w.fields["protected"].setText(values["protected"])
            args = self.ui.command(2, values, root / "out.wav")
            self.assertEqual(args[-2:], ["--protected-srt", str(Path(values["protected"]).resolve())])
            w.step.setCurrentIndex(3)
            self.assertTrue(w.fields["protected"].isVisible())
            self.assertEqual(w.fields["protected"].text(), values["protected"])
            args = self.ui.command(3, values, root / "out.mp4")
            self.assertEqual(args[-2:], ["--protected-srt", str(Path(values["protected"]).resolve())])
            values["speech_mask"] = ""
            with self.assertRaisesRegex(ValueError, "speech mask"):
                self.ui.command(3, values, root / "out.mp4")
            values["protected"] = ""
            self.assertNotIn("--protected-srt", self.ui.command(3, values, root / "out.mp4"))
            w.step.setCurrentIndex(0)
            self.assertFalse(w.fields["protected"].isVisible())
            w.close()

    def test_protection_editor(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "demo.srt"
            dialog = self.ui.ProtectionEditor(None, "invalid")
            with patch.object(self.ui.QFileDialog, "getSaveFileName", return_value=(str(path), "")) as chooser:
                dialog.save()
                chooser.assert_not_called()
                self.assertFalse(path.exists())
                dialog.editor.setPlainText("1\n00:00:01,000 --> 00:00:02,000\nDemo")
                dialog.save()
                self.assertEqual(dialog.saved_path, path.resolve())
                self.assertIn("Demo", path.read_text())
                original = path.read_bytes()
                other = self.ui.ProtectionEditor(None, "")
                other.save()
                self.assertIsNone(other.saved_path)
                self.assertEqual(path.read_bytes(), original)
            dialog.close()
            other.close()

    def test_hungarian_protection_editor_requires_an_interval(self):
        dialog = self.ui.ProtectionEditor(None, language="hu", require_intervals=True)
        with patch.object(self.ui.QFileDialog, "getSaveFileName") as chooser:
            dialog.save()
            chooser.assert_not_called()
        self.assertIn("legalább egy", dialog.message.text())
        self.assertEqual(dialog.windowTitle(), "Védett bemutatók")
        dialog.close()
