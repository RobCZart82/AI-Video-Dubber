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
        import desktop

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

        from dub import ff, probe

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
                self.assertTrue(spy.wait(30000))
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
            self.assertEqual(args[1], "detect-speech")
            self.assertTrue(args[3].endswith("ggml-silero-v5.1.2.bin"))


    def test_separation_command(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            video = root / "in.mp4"
            video.touch()
            args = self.ui.command(5, {"video": str(video), "mrx": str(root)}, root / "bed.wav")
            self.assertEqual(args[1], "separate-background")
            self.assertEqual(args[3], str(root.resolve()))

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
