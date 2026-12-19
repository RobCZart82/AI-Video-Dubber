import hashlib
import tempfile
import unittest
import wave
from unittest.mock import Mock, patch
from pathlib import Path

from source.separate_background import chunk_ranges, separate_wav, verify


class SeparationTests(unittest.TestCase):
    def test_truncated_stereo_block_is_rejected_before_inference(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "input.wav"
            with wave.open(str(source), "wb") as stream:
                stream.setparams((2, 2, 44100, 0, "NONE", ""))
                stream.writeframes(bytes(44100 * 4))
            source.write_bytes(source.read_bytes()[:-4])
            model = Mock()
            with patch.dict("sys.modules", {"torch": unittest.mock.MagicMock(), "numpy": Mock()}), \
                    self.assertRaisesRegex(ValueError, "Truncated PCM"):
                separate_wav(source, Path(folder) / "out.wav", model)
            model.assert_not_called()

    def test_ranges(self):
        self.assertEqual(list(chunk_ranges(25, 10, 2)), [
            (0, 10, 0, 12), (10, 20, 8, 22), (20, 25, 18, 25)])
        self.assertEqual(list(chunk_ranges(1, 10, 2)), [(0, 1, 0, 1)])
        with self.assertRaises(ValueError):
            list(chunk_ranges(0, 10, 2))

    def test_verify(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "model"
            p.write_bytes(b"test")
            verify(p, hashlib.sha256(b"test").hexdigest())
            with self.assertRaises(ValueError):
                verify(p, "0" * 64)
