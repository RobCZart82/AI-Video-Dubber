# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional offline integration check for the locally prepared OPUS model."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from source.dub import cues


class TranslationRuntimeTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("AVD_OPUS_TEST_MODEL"), "Optional local OPUS model required")
    def test_local_model_translates_a_cue(self):
        model = Path(os.environ["AVD_OPUS_TEST_MODEL"]).resolve()
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "en.srt"
            output = Path(folder) / "hu.srt"
            source.write_text(
                "1\n00:00:01,000 --> 00:00:04,000\nThe guitar has six strings.\n",
                encoding="utf-8",
            )
            env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
            check = subprocess.run(
                [sys.executable, "-m", "source.translation_check", str(model)],
                env=env, capture_output=True, text=True, timeout=180,
            )
            self.assertEqual(check.returncode, 0, check.stderr[-3000:])
            result = subprocess.run(
                [sys.executable, "-m", "source.translate", str(source), str(model), str(output)],
                env=env, capture_output=True, text=True, timeout=180,
            )
            self.assertEqual(result.returncode, 0, result.stderr[-3000:])
            translated = cues(output.read_text(encoding="utf-8"))
            self.assertEqual(len(translated), 1)
            self.assertEqual(translated[0][:2], (1000, 4000))
            self.assertNotEqual(translated[0][2].casefold(), "the guitar has six strings.")
