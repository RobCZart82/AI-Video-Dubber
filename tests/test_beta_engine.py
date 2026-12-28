# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
import wave

from source.dub import narrate
from source.pipeline import check_short
from source.subtitle_benchmark import measure


class EngineTests(unittest.TestCase):
    def test_injected_engine_and_reviewed_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            timing = "00:00:00,000 --> 00:00:01,000\n"
            full, short = root / "full.srt", root / "short.srt"
            full.write_text(timing + "Full")
            short.write_text(timing + "Short")
            engine = Mock()
            pcm = b"\x01\x00" * 48000
            engine.synthesize.side_effect = [pcm * 2, pcm]
            narrate(full, root / "voice", root / "out.wav", root, engine=engine,
                    reviewed_short=short, max_tempo=1.25, protect_gaps=True,
                    explain_fallbacks=True, fallback_report=root / "report")
            self.assertEqual([c.args[0] for c in engine.synthesize.call_args_list], ["Full", "Short"])
            with wave.open(str(root / "out.wav")) as audio:
                self.assertEqual(audio.readframes(48000), pcm)
            engine.synthesize.side_effect = None
            engine.synthesize.return_value = b"x"
            with self.assertRaisesRegex(ValueError, "16-bit"):
                narrate(full, root / "voice", root / "bad.wav", root, engine=engine)

    def test_adjacent_warnings_excluded(self):
        lines = [f"00:00:0{i},000 --> 00:00:0{i+1},000\n" for i in range(3)]
        source = "\n\n".join(line + "12 dB." for line in lines)
        messages = []
        check_short(source, source.replace("12", "2"), lines[1] + "3 dB.", messages.append)
        self.assertTrue(messages)
        self.assertTrue(all("00:00:01,000 - 00:00:02,000" in m for m in messages))

    def test_hour_boundary(self):
        result = measure(1801)
        self.assertEqual(result["rows"], 1801)
        self.assertEqual(result["warnings"], 3602)
