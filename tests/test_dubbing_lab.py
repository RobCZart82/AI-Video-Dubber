# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
import wave

from examples import dubbing_lab as lab


class DubbingLab(unittest.TestCase):
    def test_speech_only_and_longest_match(self):
        rows = [(0, 500, "Player II, PlayerX, Player.wav"), (500, 900, "E|é")]
        visible, spoken = lab.scripts(rows, {"Player": "pléjer", "Player II": "pléjer kettő"})
        self.assertIn("Player II", visible)
        self.assertIn("pléjer kettő, PlayerX, Player.wav", spoken)
        self.assertTrue(spoken.endswith("é\n"))
        with self.assertRaises(ValueError):
            lab.scripts(rows[::-1], {})

    def test_units(self):
        self.assertEqual(lab.millimetres(2, 7, 32), "56,4 mm")
        self.assertEqual(lab.millimetres(2, 1, 16), "52,4 mm")
        with self.assertRaises(ValueError):
            lab.millimetres(2, 1, 0)

    def test_clip(self):
        raw = bytes(9600) + struct.pack("<h", -32768) * 100 + bytes(9600)
        clip = lab.prepare_clip(raw)
        self.assertEqual(len(clip), (1440 + 100 + 3360) * 2)
        self.assertEqual(max(map(abs, lab.samples(clip))), 23900)
        with self.assertRaises(ValueError):
            lab.prepare_clip(bytes(100))

    def test_exact_onsets_and_safe_patch(self):
        clip = struct.pack("<h", 1234) * 48
        data = lab.place_words(bytes(480), [(1, 2, clip), (3, 5, clip)])
        self.assertEqual(data, bytes(96) + clip + bytes(96) + clip + bytes(96))
        for edit in [(1, 2, clip), (4, 6, clip), (2, 3, 2 * clip), (0, 1, bytes(96))]:
            with self.assertRaises(ValueError):
                lab.place_words(data, [edit])
        self.assertLess(len(lab.question_voice(clip)), len(clip))

    def test_source_mask_and_ramps(self):
        self.assertEqual(lab.mask_windows([(350, 380), (30, 100), (800, 900)]),
                         [[0, 460], [730, 980]])
        music = [(200, 500)]
        self.assertEqual(lab.gain_db(145, music, []), -16)
        self.assertEqual(lab.gain_db(300, music, []), -8)
        self.assertEqual(lab.gain_db(300, music, [(290, 330)]), -27)

    def test_bed_stereo_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            src, dst = (Path(folder) / name for name in ("in.wav", "out.wav"))
            with wave.open(str(src), "wb") as w:
                w.setparams((2, 2, 8000, 0, "NONE", ""))
                w.writeframes(struct.pack("<hh", 10000, -10000) * 16000)
            lab.render_bed(src, dst, [(900, 1100)], [])
            with wave.open(str(dst)) as w:
                self.assertEqual(w.getnframes(), 16000)
                w.setpos(8000)
                self.assertEqual(struct.unpack("<hh", w.readframes(1)), (3981, -3981))
            with self.assertRaises(FileExistsError):
                lab.render_bed(src, dst, [], [])

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs FFmpeg")
    def test_review_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            src, sub, dst = (Path(folder) / name for name in ("in.mp4", "hu.srt", "out.mp4"))
            sub.write_text(lab.scripts([(0, 500, "Próba")], {})[0], encoding="utf-8")
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=64x64:d=1",
                            "-f", "lavfi", "-i", "sine=f=440:d=1", "-f", "lavfi", "-i",
                            "sine=f=660:d=1", "-map", "0:v", "-map", "1:a", "-map", "2:a",
                            "-c:v", "mpeg4", "-c:a", "aac", src], check=True)
            lab.package(src, sub, dst)
            self.assertTrue(dst.stat().st_size)

    def test_comparison_includes_exact_limit(self):
        before, after = lab.compare_lengths([4, 4], [bytes(480), bytes(482)], [bytes(384)] * 2)
        self.assertEqual(before, dict(normal=0, accelerated=1, over_limit=1))
        self.assertEqual(after["normal"], 2)
        with self.assertRaises(ValueError):
            lab.compare_lengths([4], [], [])
