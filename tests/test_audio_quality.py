import struct
import tempfile
import unittest
import wave
from pathlib import Path

from source.audio_quality import evaluate


class QualityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def wav(self, name, samples, rate=44100, channels=1):
        p = Path(self.tmp.name) / name
        with wave.open(str(p), "wb") as w:
            w.setparams((channels, 2, rate, 0, "NONE", "not compressed"))
            w.writeframes(struct.pack("<" + "h" * len(samples), *samples))
        return p

    def test_overlap_reference(self):
        ref = self.wav("ref.wav", [1000, -1000] * 20000, channels=2)
        mix = self.wav("mix.wav", [1400, -600] * 20000, channels=2)
        est = self.wav("est.wav", [1100, -900] * 20000, channels=2)
        result = evaluate(ref, mix, est)
        self.assertAlmostEqual(result["error_reduction_db"], 12.0412, places=4)
        self.assertEqual(result["frames"], 20000)
        self.assertFalse(result["exact_reference_match"])
        self.assertEqual([channel["channel"] for channel in result["per_channel"]], [1, 2])
        self.assertAlmostEqual(result["per_channel"][0]["reference_rms"], 1000 / 32768)

    def test_per_channel_metrics_expose_stereo_damage(self):
        ref = self.wav("ref.wav", [1000, -1000] * 100, channels=2)
        mix = self.wav("mix.wav", [1400, -600] * 100, channels=2)
        est = self.wav("est.wav", [1100, -2000] * 100, channels=2)

        result = evaluate(ref, mix, est)

        self.assertGreater(result["per_channel"][0]["error_reduction_db"], 0)
        self.assertLess(result["per_channel"][1]["error_reduction_db"], 0)
        self.assertTrue(result["per_channel"][0]["exact_reference_match"] is False)
        self.assertFalse(result["per_channel"][1]["exact_reference_match"])

    def test_speech_reference_measures_residual_separately(self):
        background = [1000, -1000] * 200
        speech = [100, -200] * 200
        mixture = [bed + voice for bed, voice in zip(background, speech)]
        estimate = [bed + voice // 10 for bed, voice in zip(background, speech)]
        ref = self.wav("ref.wav", background, channels=2)
        mix = self.wav("mix.wav", mixture, channels=2)
        est = self.wav("est.wav", estimate, channels=2)
        speech_ref = self.wav("speech.wav", speech, channels=2)

        result = evaluate(ref, mix, est, speech_ref)

        self.assertAlmostEqual(result["speech_leakage_gain_relative_to_mixture"], 0.1)
        self.assertAlmostEqual(result["speech_leakage_db_relative_to_mixture"], -20, places=5)
        for channel in result["per_channel"]:
            self.assertAlmostEqual(channel["speech_leakage_gain_relative_to_mixture"], 0.1)

        clean = evaluate(ref, mix, ref, speech_ref)
        self.assertEqual(clean["speech_leakage_gain_relative_to_mixture"], 0)
        self.assertIsNone(clean["speech_leakage_db_relative_to_mixture"])

    def test_speech_reference_requires_matching_format(self):
        ref = self.wav("ref.wav", [100, 200])
        speech = self.wav("speech.wav", [10], rate=48000)

        with self.assertRaises(ValueError):
            evaluate(ref, ref, ref, speech)

    def test_exact_and_silence(self):
        ref = self.wav("ref.wav", [0, 0])
        mix = self.wav("mix.wav", [100, 100])
        result = evaluate(ref, mix, ref)
        self.assertTrue(result["exact_reference_match"])
        self.assertIsNone(result["error_reduction_db"])
        self.assertIsNone(result["background_level_change_db"])
        self.assertEqual(len(result["per_channel"]), 1)

    def test_alignment(self):
        ref = self.wav("ref.wav", [100, 200])
        for bad in (self.wav("rate.wav", [100, 200], rate=48000),
                    self.wav("length.wav", [100]),
                    self.wav("channels.wav", [100, 200, 300, 400], channels=2)):
            with self.assertRaises(ValueError):
                evaluate(ref, ref, bad)

    def test_full_scale_and_worse(self):
        ref = self.wav("ref.wav", [100, -100])
        est = self.wav("est.wav", [32767, -32768])
        mix = self.wav("mix.wav", [200, -200])
        result = evaluate(ref, mix, est)
        self.assertEqual(result["estimate_full_scale_samples"], 2)
        self.assertLess(result["error_reduction_db"], 0)
