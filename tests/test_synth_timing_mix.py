# SPDX-License-Identifier: GPL-3.0-or-later
import json
import struct
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock

from source.dub import cues, narrate
from source.interview import interview_bed
from source.pipeline import fallback_mask


class SynthTimingMix(unittest.TestCase):
    def test_short_model_cues_restore_original_and_protect_demo(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target, mask = root / "hu.srt", root / "remaining.srt"
            report, voice = root / "fallback.json", root / "voice.wav"
            source, bed = root / "original.wav", root / "bed.wav"
            subtitles = ("1\n00:00:00,000 --> 00:00:01,000\nDX7-es\n\n"
                         "2\n00:00:01,000 --> 00:00:02,000\nVolca FM2-re\n\n"
                         "3\n00:00:02,000 --> 00:00:03,000\nDX7-et\n")
            target.write_text(subtitles, encoding="utf-8")
            # Equal voice and background amplitudes. Only cue 2 exceeds 1.25x.
            engine = Mock()
            pulse = struct.pack("<h", 8000)
            engine.synthesize.side_effect = [pulse * n for n in (48000, 67200, 48000)]
            narrate(target, root / "model", voice, root, engine=engine,
                    max_tempo=1.25, protect_gaps=True, fallback_report=report,
                    explain_fallbacks=True)
            self.assertEqual([call.args[0] for call in engine.synthesize.call_args_list],
                             ["dé iksz hetes", "Volka ef em kettőre", "dé iksz hetet"])
            self.assertEqual(target.read_text(encoding="utf-8"), subtitles)
            missed = json.loads(report.read_text(encoding="utf-8"))["intervals"]
            self.assertEqual(missed, [[1000, 2000]])
            with wave.open(str(voice)) as track:
                track.setpos(48000)
                self.assertEqual(track.readframes(48000), bytes(96000))

            fallback_mask(target, missed, mask, lambda _: None, dynamic=True)
            windows = [(a, b) for a, b, _ in cues(mask.read_text(encoding="utf-8"))]
            self.assertEqual(windows, [(0, 1000), (1000, 2000), (2000, 3000)])
            stereo = struct.pack("<hh", 8000, -8000)
            with wave.open(str(source), "wb") as track:
                track.setparams((2, 2, 1000, 0, "NONE", ""))
                track.writeframes(stereo * 4000)
            interview_bed(source, bed, voice, windows, None,
                          protected=[(3100, 3900, "demo")])
            with wave.open(str(bed)) as track:
                self.assertEqual(track.getnframes(), 4000)
                for start in (400, 2400):
                    track.setpos(start)
                    self.assertEqual(track.readframes(200), struct.pack("<hh", 1000, -1000) * 200)
                track.setpos(1500)
                self.assertEqual(track.readframes(100), stereo * 100)
                track.setpos(3100)
                self.assertEqual(track.readframes(800), stereo * 800)
