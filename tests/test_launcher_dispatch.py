# SPDX-License-Identifier: GPL-3.0-or-later
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LauncherDispatchTests(unittest.TestCase):
    def run_worker(self, *args):
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        return subprocess.run([sys.executable, str(ROOT / "packaging/launcher.py"), "-m", *args],
                              cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)

    def test_translation_check_is_dispatched(self):
        result = self.run_worker("source.translation_check", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("model", result.stdout)

    def test_unknown_worker_is_rejected(self):
        self.assertEqual(self.run_worker("source.unknown").returncode, 2)
