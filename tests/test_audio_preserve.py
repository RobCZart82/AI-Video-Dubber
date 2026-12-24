import struct
import tempfile
import unittest
import wave
from pathlib import Path

from source.audio_preserve import build_background


class PreservationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.original = self.root / "original.wav"
        self.other = self.root / "other.wav"
        self.out = self.root / "out.wav"
        self.write(self.original, 1000, -2000)
        self.write(self.other, 300, -400)

    def write(self, path, left, right, frames=10000):
        with wave.open(str(path), "wb") as w:
            w.setparams((2, 2, 1000, 0, "NONE", ""))
            w.writeframes(struct.pack("<hh", left, right) * frames)

    def read(self, path):
        with wave.open(str(path), "rb") as w:
            return list(struct.iter_unpack("<hh", w.readframes(w.getnframes())))

    def test_exact_outside_mask_and_crossfade(self):
        build_background(self.original, self.out, [(100, 9900)], self.other, 10)
        data = self.read(self.out)
        self.assertEqual(len(data), 10000)
        self.assertEqual(data[:100], self.read(self.original)[:100])
        self.assertEqual(data[9900:], self.read(self.original)[9900:])
        self.assertEqual(data[100], (1000, -2000))
        self.assertEqual(data[105], (650, -1200))
        self.assertEqual(data[110:9890], [(300, -400)] * 9780)
        self.assertEqual(data[9899], (1000, -2000))

    def test_mute_and_adjacent_windows(self):
        build_background(self.original, self.out, [(100, 200), (200, 300)], fade_ms=0)
        data = self.read(self.out)
        self.assertEqual(data[100:300], [(0, 0)] * 200)
        self.assertEqual(data[300], (1000, -2000))

    def test_full_mask_never_reintroduces_original_at_file_edges(self):
        build_background(self.original, self.out, [(0, 10000)], self.other, bed_gain_db=-20)
        self.assertEqual(self.read(self.out), [(30, -40)] * 10000)

    def test_edge_mutes_fade_only_toward_unmasked_audio(self):
        build_background(self.original, self.out, [(0, 100), (9900, 10000)], fade_ms=10)
        data = self.read(self.out)
        self.assertEqual(data[:90], [(0, 0)] * 90)
        self.assertEqual(data[94], (500, -1000))
        self.assertEqual(data[99:9901], self.read(self.original)[99:9901])
        self.assertEqual(data[9905], (500, -1000))
        self.assertEqual(data[9910:], [(0, 0)] * 90)

    def test_empty(self):
        build_background(self.original, self.out, [])
        self.assertEqual(self.read(self.original), self.read(self.out))

    def test_invalid(self):
        for windows in [[(0, 10001)], [(300, 400), (399, 500)], [(-1, 0)], [(4, 4)]]:
            with self.assertRaises(ValueError):
                build_background(self.original, self.out, windows)
        self.write(self.other, 1, 2, 9999)
        with self.assertRaises(ValueError):
            build_background(self.original, self.out, [(0, 100)], self.other)

    def test_gain_only_inside_windows(self):
        build_background(self.original, self.out, [(100, 9900)], self.other,
                         fade_ms=10, bed_gain_db=-20)
        data = self.read(self.out)
        original = self.read(self.original)
        self.assertEqual(data[:100], original[:100])
        self.assertEqual(data[9900:], original[9900:])
        self.assertEqual(data[110:9890], [(30, -40)] * 9780)
        self.assertEqual(data[105], (515, -1020))

    def test_balanced_gain_with_separate_demo(self):
        from source.pipeline import BALANCED_BED_GAIN_DB
        build_background(self.original, self.out, [(100, 4000), (6000, 9900)],
                         self.other, fade_ms=35, bed_gain_db=BALANCED_BED_GAIN_DB)
        data = self.read(self.out)
        original = self.read(self.original)
        self.assertEqual(data[4000:6000], original[4000:6000])
        self.assertEqual(data[:100], original[:100])
        self.assertEqual(data[9900:], original[9900:])
        self.assertEqual(data[135:3965], [(150, -200)] * 3830)
        self.assertEqual(data[6035:9865], [(150, -200)] * 3830)

    def test_smooth_stereo_edges_across_block_boundary(self):
        # A constant difference isolates the envelope from waveform changes.
        self.write(self.original, 30000, -30000)
        self.write(self.other, 0, 0)
        build_background(self.original, self.out, [(100, 9900)], self.other, 35)
        data = self.read(self.out)
        edge = data[100:136]
        self.assertEqual(edge, data[9864:9900][::-1])
        self.assertEqual(edge[0], (30000, -30000))
        self.assertEqual(edge[-1], (0, 0))
        self.assertTrue(all(left == -right for left, right in edge))
        steps = [a[0] - b[0] for a, b in zip(edge, edge[1:])]
        self.assertGreaterEqual(min(steps), 0)
        self.assertLess(max(steps[0], steps[-1]), 80)  # linear ramp: 857
        self.assertEqual(data[8191:8193], [(0, 0)] * 2)

    def test_identical_background_keeps_transients_and_tiny_gaps(self):
        with wave.open(str(self.original), "wb") as stream:
            stream.setparams((2, 2, 48000, 0, "NONE", ""))
            stream.writeframes(struct.pack("<hhhhhh", -32768, 32767, 1, -1, 0, 0) * 8000)
        build_background(self.original, self.out, [(0, 180), (181, 190), (190, 500)],
                         self.original)
        self.assertEqual(self.read(self.out), self.read(self.original))
        build_background(self.original, self.out, [(0, 180), (181, 190), (190, 500)])
        self.assertEqual(self.read(self.out)[8640:8688], self.read(self.original)[8640:8688])

    def test_invalid_gain(self):
        for gain in (1, -61, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                build_background(self.original, self.out, [], self.other, bed_gain_db=gain)
        with self.assertRaises(ValueError):
            build_background(self.original, self.out, [], bed_gain_db=-12)
