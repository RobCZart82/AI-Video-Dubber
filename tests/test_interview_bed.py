# SPDX-License-Identifier: GPL-3.0-or-later
import cmath
import contextlib
import io
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

from source.dub import ff, main, probe
from source.interview import interview_bed


def write(path, rate, channels, raw):
    with wave.open(str(path), "wb") as stream:
        stream.setparams((channels, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(raw)


class Interview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "source.wav"
        self.voice = self.root / "voice.wav"
        self.out = self.root / "out.wav"
        write(self.src, 1000, 2, struct.pack("<hh", 10000, -20000) * 7003)
        write(self.voice, 2000, 1, bytes(4000) + struct.pack("<h", -1000) * 2000)

    def render(self, windows=(), level=.25):
        interview_bed(self.src, self.out, self.voice, windows, level)
        with wave.open(str(self.out), "rb") as stream:
            return list(struct.iter_unpack("<hh", stream.readframes(stream.getnframes())))

    def test_voice_and_original_tail(self):
        data = self.render([(500, 4500)])
        self.assertEqual(len(data), 7003)
        self.assertEqual(data[0], (10000, -20000))
        self.assertEqual(data[600], (3700, -7400))
        self.assertEqual(data[1000:2000], [(2500, -5000)] * 1000)
        self.assertEqual(data[2200], (2500, -5000))
        self.assertEqual(data[4100], (3700, -7400))
        self.assertEqual(data[5100:], [(10000, -20000)] * 1903)
        self.assertLess(max(abs(a[0]-b[0]) for a, b in zip(data, data[1:])), 45)

    def test_right_only_voice_and_interrupted_release(self):
        pulse = struct.pack("<hh", 0, -32768) * 100
        write(self.voice, 1000, 2, pulse + bytes(2000) + pulse)
        data = self.render([(4000, 5000)], .30)
        self.assertEqual(data[0], (3000, -6000))
        self.assertEqual(data[600], data[0])
        self.assertLess(max(x for x, _ in data[:700]), 3500)
        self.assertEqual(data[4300], (10000, -20000))

    def test_partial_final_block_and_silent_channel(self):
        write(self.src, 44100, 2, struct.pack("<hh", 0, 5000) * 44101)
        write(self.voice, 22050, 1, bytes(42776) + struct.pack("<h", 300) * 663)
        self.assertEqual(self.render(level=.20)[-1], (0, 1000))

    def test_isolated_impulse_is_not_narration(self):
        for peak in (91, -32768):
            write(self.voice, 48000, 1, bytes(96000) + struct.pack("<h", peak) + bytes(48000))
            with self.assertRaisesRegex(ValueError, "No active"):
                self.render([(0, 5000)])

    def test_click_before_real_voice_and_quiet_tail(self):
        raw = struct.pack("<h", 32767) + bytes(5998)
        raw += struct.pack("<h", 1000) * 100 + struct.pack("<h", 60) * 500
        write(self.voice, 1000, 1, raw)
        data = self.render([(0, 2000), (3000, 3100)])
        self.assertEqual(data[1000], (10000, -20000))
        self.assertEqual(data[3599], (2500, -5000))

    def test_disjoint_cues_in_same_tick(self):
        for start in (5009, 5010):
            write(self.voice, 1000, 1, bytes(start * 2) + struct.pack("<h", 500) * 800)
            data = self.render([(0, 5001)])
            self.assertEqual(data[1500], (10000, -20000))
            self.assertEqual(data[start], (2500, -5000))

    def test_untranslated_speech_between_two_clips(self):
        pulse = struct.pack("<h", 1000) * 1000
        write(self.voice, 1000, 1, bytes(2000) + pulse + bytes(2200) + pulse)
        data = self.render([(1000, 2000), (2000, 3100), (3100, 4100)])
        self.assertEqual(data[1999], (2500, -5000))
        self.assertEqual(data[3100], (2500, -5000))
        self.assertEqual(data[2100:3000], [(10000, -20000)] * 900)
        self.assertLess(max(abs(a[0]-b[0]) for a, b in zip(data, data[1:])), 150)

    def test_original_does_not_dip_again_after_untranslated_line(self):
        data = self.render([(1000, 2000), (2000, 3100)])
        self.assertEqual(data[2100:], [(10000, -20000)] * (len(data) - 2100))

    def test_earlier_untranslated_cue_preserves_next_attack(self):
        baseline = self.render()
        data = self.render([(0, 500)])
        self.assertEqual(data[700:1000], baseline[700:1000])

    def test_short_voice_does_not_lower_entire_long_cue(self):
        write(self.voice, 1000, 1, bytes(6000) + struct.pack("<h", 700) * 800)
        data = self.render([(0, 7000)])
        self.assertEqual(data[1000], (10000, -20000))
        self.assertEqual(data[3500], (2500, -5000))
        self.assertEqual(data[6950], (10000, -20000))

    def test_sidechain_relative_levels_and_stereo(self):
        for source, key, expected in [(16000, 4000, .10), (8000, 8000, .125),
                                      (4000, 16000, .15)]:
            with self.subTest(source=source, key=key):
                write(self.src, 1000, 2, struct.pack("<hh", source, -source) * 5000)
                write(self.voice, 2000, 2, bytes(8000) + struct.pack("<hh", 0, key) * 2000)
                data = self.render(level=None)
                self.assertEqual(data[500], (source, -source))
                self.assertEqual(data[1600], (round(source * expected), -round(source * expected)))
                self.assertTrue(all(.10 <= x / source <= .15 and x == -y
                                    for x, y in data[1000:2000]))
                self.assertEqual(data[4900], data[500])

    def test_dynamic_leading_speech_with_delayed_voice(self):
        for rate in (16000, 48000):
            with self.subTest(rate=rate):
                ms = rate // 1000
                write(self.src, rate, 2, struct.pack("<hh", 8000, -8000) * rate)
                write(self.voice, rate, 1, bytes(2 * 660 * ms)
                      + struct.pack("<h", 8000) * (340 * ms))
                data = self.render([(500, 1000)], None)
                self.assertEqual(data[410 * ms], (8000, -8000))
                self.assertTrue(all(800 <= x <= 1200 and x == -y
                                    for x, y in data[500 * ms:660 * ms]))
                self.assertEqual(data[900 * ms], (1000, -1000))

    def test_dynamic_lead_requires_nearby_voice_in_same_window(self):
        for windows in ([], [(500, 1500)], [(800, 990), (1000, 1500)]):
            with self.subTest(windows=windows):
                self.assertEqual(self.render(windows, None)[850], (10000, -20000))

    def test_sidechain_lookahead_hold_recovery(self):
        data = self.render(level=None)
        self.assertEqual(data[900][0], 10000)
        self.assertLess(data[970][0], 10000)
        self.assertEqual(data[2100], data[1900])
        self.assertLess(data[2100][0], data[2400][0])
        self.assertLess(data[2400][0], data[3000][0])
        self.assertEqual(data[4200][0], 10000)

    def test_sidechain_preserves_protected_demo_and_untranslated_turn(self):
        interview_bed(self.src, self.out, self.voice, [], None, protected=[(2071, 2323, "demo")])
        with wave.open(str(self.out), "rb") as stream:
            stream.setpos(2071)
            self.assertEqual(stream.readframes(252), struct.pack("<hh", 10000, -20000) * 252)
        self.assertEqual(self.render([(2000, 3400)], None)[2210], (10000, -20000))

    def pause(self, windows, gap=1000, protected=()):
        phrase = struct.pack("<h", 8000) * 500
        write(self.voice, 1000, 1, phrase + bytes(2 * gap) + phrase)
        interview_bed(self.src, self.out, self.voice, windows, None, protected=protected)
        with wave.open(str(self.out), "rb") as stream:
            return list(struct.iter_unpack("<hh", stream.readframes(stream.getnframes())))

    def test_short_pause_inside_source_speech(self):
        for gap in (1000, 2000):
            with self.subTest(gap=gap):
                data = self.pause([(0, 800), (800, 1000 + gap)], gap)
                self.assertLessEqual(max(x for x, _ in data[500:500+gap]), 2800)
                self.assertEqual(data[1200], (2800, -5600))
                self.assertLessEqual(data[600+gap][0], 2000)
                self.assertEqual(data[-1], (10000, -20000))

    def test_pause_needs_continuous_translated_speech(self):
        for windows in ([], [(0, 500), (1500, 2000)],
                        [(0, 500), (500, 1500), (1500, 2000)]):
            with self.subTest(windows=windows):
                self.assertGreater(self.pause(windows)[1200][0], 6000)
        self.assertGreater(self.pause([(0, 3500)], 2500)[2000][0], 9000)

    def test_protection_overrides_pause_ceiling(self):
        data = self.pause([(0, 2000)], protected=[(900, 1100, "demo")])
        self.assertEqual(data[1000], (10000, -20000))
        self.assertLessEqual(data[1250][0], 2800)

    def test_dynamic_silence_rejected(self):
        write(self.voice, 1000, 1, bytes(4000))
        with self.assertRaisesRegex(ValueError, "No active"):
            self.render(level=None)

    def test_bad_inputs(self):
        for level in (.19, .31, float("nan")):
            with self.assertRaises(ValueError):
                self.render(level=level)
        for mask in [[(3, 2)], [(0, 100), (90, 200)], [(0, 9000)]]:
            with self.assertRaises(ValueError):
                self.render(mask)
        write(self.voice, 1000, 1, bytes(800))
        with self.assertRaisesRegex(ValueError, "No active"):
            self.render()
        self.assertFalse(self.out.exists())

    def cli(self, *args):
        argv = ["dub", "export", "input.mp4", "voice.wav", self.root / "output.mp4", *args]
        with patch.object(sys, "argv", [str(x) for x in argv]):
            main()

    def test_incompatible_modes(self):
        for args in [[], ["--speech-mask", "a", "--bed", "b"],
                     ["--speech-mask", "a", "--protected-srt", "b"]]:
            with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
                self.cli("--interview-level", "0.25", *args)
            self.assertIn("--interview-level requires", err.getvalue())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg needed")
    def test_cli_export_preserves_original(self):
        src, out, mask = [self.root / name for name in ("in.mp4", "out.mp4", "en.srt")]
        ff("-f", "lavfi", "-i", "color=s=128x72:d=3", "-f", "lavfi", "-i", "sine=d=3",
           "-c:v", "mpeg4", "-c:a", "aac", src)
        ff("-f", "lavfi", "-i", "sine=frequency=880:d=2", self.root / "hu.wav")
        mask.write_text("1\n00:00:00,000 --> 00:00:02,500\nSpeech\n")
        argv = ["dub", "export", src, self.root / "hu.wav", out, "--speech-mask", mask,
                "--interview-level", "0.25"]
        with patch.object(sys, "argv", list(map(str, argv))):
            main()
        tracks = [t for t in probe(out) if t["codec_type"] == "audio"]
        self.assertEqual([t["tags"]["language"] for t in tracks], ["eng", "hun"])

        def digest(path):
            return subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                            "-map", "0:a:0", "-c", "copy", "-f", "hash", "-"])
        self.assertEqual(digest(src), digest(out))

        # Test both tones in the decoded mix, independent of encoder phase.
        pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(out),
                                       "-map", "0:a:1", "-ss", "0.5", "-t", "1",
                                       "-ar", "8000", "-ac", "1", "-f", "s16le", "-"])
        signal = struct.unpack("<8000h", pcm)

        def amplitude(hz):
            return abs(sum(x * cmath.exp(-2j * cmath.pi * hz * i / 8000)
                           for i, x in enumerate(signal))) / 4000

        self.assertGreater(amplitude(880), 2000)
        self.assertAlmostEqual(amplitude(440) / amplitude(880), .25, delta=.04)

        # Same tones with the automatic sidechain. No legacy gain is applied again.
        bed = self.root / "dynamic.wav"
        argv = ["dub", "dynamic-background", src, self.root / "hu.wav", bed,
                "--speech-mask", mask]
        with patch.object(sys, "argv", list(map(str, argv))):
            main()
        dynamic = self.root / "dynamic.mp4"
        argv = ["dub", "export", src, self.root / "hu.wav", dynamic, "--bed", bed]
        with patch.object(sys, "argv", list(map(str, argv))):
            main()
        self.assertEqual(digest(src), digest(dynamic))
        pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(dynamic),
                                       "-map", "0:a:1", "-ss", "0.5", "-t", "1",
                                       "-ar", "8000", "-ac", "1", "-f", "s16le", "-"])
        signal = struct.unpack("<8000h", pcm)
        self.assertGreater(amplitude(880), 2000)
        self.assertAlmostEqual(amplitude(440) / amplitude(880), .125, delta=.025)
