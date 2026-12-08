import hashlib
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

from assets import check
from dub import cues, export, ff, probe
from translate import key, stamp


class Tests(unittest.TestCase):
    def test_times(self):
        self.assertEqual(stamp(3600005), "01:00:00,005")
        self.assertEqual(
            cues("1\n00:00:01,100 --> 00:00:02,000\n<b>Húr</b>\npróba"),
            [(1100, 2000, "Húr próba")],
        )

    def test_bad(self):
        for text in [
            "",
            "1\n00:00:00,900 --> 00:00:00,100\nx",
            "00:00:00,000 --> 00:00:02,000\na\n\n00:00:01,000 --> 00:00:03,000\nb",
        ]:
            with self.assertRaises(ValueError):
                cues(text)

    def test_phrases(self):
        self.assertEqual(key("Fret, HEIGHT!"), key("fret height"))
        self.assertNotEqual(key("fret 12"), key("fret 13"))

    def test_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "data"
            e = {"size": 1, "sha256": hashlib.sha256(b"a").hexdigest()}
            p.write_bytes(b"a")
            check(p, e)
            p.write_bytes(b"b")
            with self.assertRaises(ValueError):
                check(p, e)

    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            v, w, o = [Path(d) / n for n in ("in.mp4", "húr 1.wav", "out.mp4")]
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
                v,
            )
            ff("-f", "lavfi", "-i", "sine=frequency=800:d=1", w)
            export(v, w, o, w)
            a, b = [t for t in probe(o) if t["codec_type"] == "audio"]
            self.assertEqual(
                [a["tags"]["language"], b["tags"]["language"]], ["eng", "hun"]
            )
            self.assertEqual(b["disposition"]["default"], 1)
            self.assertAlmostEqual(float(b["duration"]), 2, places=2)

            def digest(p, track):
                return sp.check_output(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-i",
                        p,
                        "-map",
                        track,
                        "-c",
                        "copy",
                        "-f",
                        "hash",
                        "-",
                    ]
                )

            for track in ["0:v:0", "0:a:0"]:
                self.assertEqual(digest(v, track), digest(o, track))
            old = o.read_bytes()
            self.assertNotEqual(
                sp.run(
                    [sys.executable, "dub.py", "export", v, w, o],
                    check=False,
                    capture_output=True,
                ).returncode,
                0,
            )
            self.assertEqual(o.read_bytes(), old)
