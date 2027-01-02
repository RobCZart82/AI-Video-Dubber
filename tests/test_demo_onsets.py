# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic PCM only. No private recordings or speech models."""
from array import array
import math
from pathlib import Path
import random
import sys
import tempfile
import unittest
import wave

from source.interview import interview_bed


def write(path, rate, channels, values):
    data = array("h", values)
    if sys.byteorder != "little":
        data.byteswap()
    with wave.open(str(path), "wb") as stream:
        stream.setparams((channels, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(data.tobytes())


class DemoOnsets(unittest.TestCase):
    def render(self, signal, *, rate=16000, gap=900, masked=False, voice=False, level=None, tail=0):
        with tempfile.TemporaryDirectory() as folder:
            original, narration, output = [Path(folder) / name for name in ("in.wav", "voice.wav", "out.wav")]
            stop = 500 + gap
            n = rate * 2
            # Opposite phases must not cancel in the detector.
            def samples():
                for j in range(n):
                    t = j / rate - .5
                    value = round(signal(t)) if 0 <= t < gap / 1000 else 3000
                    yield value
                    yield -value
            write(original, rate, 2, samples())
            write(narration, 1000, 1, (1000 if j < 500 or j >= stop or voice else 0
                                       for j in range(2000)))
            windows = [(0, 2000)] if masked else [(0, 500 + tail), (stop, 2000)]
            interview_bed(original, output, narration, windows, level)
            with wave.open(str(original), "rb") as a, wave.open(str(output), "rb") as b:
                self.assertEqual(a.getparams(), b.getparams())
                def section(stream, start, end):
                    stream.setpos(round(start * rate / 1000))
                    return stream.readframes(round(end * rate / 1000) - stream.tell())
                self.assertNotEqual(section(a, 300, 490), section(b, 300, 490))
                self.assertNotEqual(section(a, stop, stop+50), section(b, stop, stop+50))
                return (section(a, 580, stop-90), section(b, 580, stop-90))

    def test_tonal_attack_inside_overrunning_speech_mask(self):
        for rate in (16000, 48000):
            with self.subTest(rate=rate):
                a, b = self.render(lambda t: 6000 * math.exp(-3*t) * math.cos(math.tau*110*t),
                                   rate=rate, tail=100)
                self.assertTrue(a == b)

    def test_noise_before_tone_stays_ducked(self):
        rng = random.Random(257)
        a, b = self.render(lambda t: rng.randrange(-4000, 4000) if t < .1 else
                           5000 * math.cos(math.tau*110*t), tail=100)
        self.assertNotEqual(a[:320], b[:320])

    def test_quiet_hum_keeps_relative_levels(self):
        for peak in (1300, 206, 82):
            with self.subTest(peak=peak):
                a, b = self.render(lambda t: peak * math.sin(math.tau * 50 * t), rate=44100)
                self.assertEqual(a, b)

    def test_decaying_pluck_preserves_first_attack_after_silence(self):
        def pluck(t):
            t -= .12
            return 0 if t < 0 else 8000 * math.exp(-3*t) * (
                math.cos(math.tau * 110*t) + .4 * math.cos(math.tau * 330*t))
        a, b = self.render(pluck, rate=48000)
        self.assertEqual(a, b)

    def test_voice_or_source_speech_blocks_recovery(self):
        for mode in ({"voice": True}, {"masked": True}, {"gap": 240}, {"level": .25}):
            with self.subTest(mode=mode):
                a, b = self.render(lambda t: 2000 * math.cos(math.tau * 220*t), **mode)
                self.assertNotEqual(a, b)

    def test_noise_and_single_click_do_not_trigger(self):
        rng = random.Random(241)
        for signal in (lambda t: rng.randrange(-4000, 4000),
                       lambda t: 30000 if .13 <= t < .13005 else 120):
            a, b = self.render(signal)
            self.assertNotEqual(a, b)

    def test_partial_last_block_and_no_declared_gap(self):
        with tempfile.TemporaryDirectory() as folder:
            original, narration, output = [Path(folder) / name for name in ("in.wav", "voice.wav", "out.wav")]
            write(original, 8000, 1, (round(700 * math.cos(math.tau * 60 * i / 8000))
                                      for i in range(6399)))
            write(narration, 8000, 1, [4000] * 4000)
            for mask in ([], [(0, 500)]):
                interview_bed(original, output, narration, mask, None)
                with wave.open(str(original), "rb") as a, wave.open(str(output), "rb") as b:
                    a.setpos(4800)
                    b.setpos(4800)
                    self.assertEqual(a.readframes(1600) == b.readframes(1600), bool(mask))

    def test_single_tonal_burst_is_insufficient(self):
        a, b = self.render(lambda t: 120 + (4000 * math.sin(math.tau * 220*t) if t < .09 else 0))
        self.assertNotEqual(a, b)
