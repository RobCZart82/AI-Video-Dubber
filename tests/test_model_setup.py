# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from source.model_setup import prepare_mrx, selected


class SetupTests(unittest.TestCase):
    def test_selection(self):
        self.assertTrue(selected("opus/config.json"))
        self.assertTrue(selected("sources/cocktail-fork-separation.zip"))
        self.assertFalse(selected("sources/whisper.cpp.zip"))
        self.assertTrue(selected("vad/ggml-silero-v5.1.2.bin"))

    def test_extract_and_verify(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            archive = root / "model.zip"
            destination = root / "mrx"
            payload = b"fixture"
            digest = hashlib.sha256(payload).hexdigest()
            with zipfile.ZipFile(archive, "w") as out:
                out.writestr("repo/mrx.py", payload)
                out.writestr("repo/../../outside", b"ignored")
            with patch("source.model_setup.MRX_FILES", {"mrx.py": digest}):
                prepare_mrx(archive, destination)
                self.assertEqual((destination / "mrx.py").read_bytes(), payload)
                prepare_mrx(archive, destination)
                (destination / "mrx.py").write_bytes(b"bad")
                with self.assertRaises(ValueError):
                    prepare_mrx(archive, destination)
            self.assertFalse((root / "outside").exists())

    def test_invalid_archive_member(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            archive = root / "model.zip"
            with zipfile.ZipFile(archive, "w") as out:
                out.writestr("repo/mrx.py", b"bad")
            with patch("source.model_setup.MRX_FILES", {"mrx.py": "0"*64}):
                with self.assertRaises(ValueError):
                    prepare_mrx(archive, root / "mrx")
            self.assertFalse((root / "mrx").exists())
