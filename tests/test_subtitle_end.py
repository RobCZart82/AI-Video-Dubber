# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from source import dub


class SubtitleEndTests(unittest.TestCase):
    def test_keeps_lines_formatting_and_gaps(self):
        text = ("1\r\n00:00:00,000 --> 00:00:00,200\r\nFirst\r\n\r\n"
                "2\r\n00:00:00,200 --> 00:00:00,500\r\n  \r\n\r\n"
                "3\r\n00:00:00,500 --> 00:00:03,000\r\n<i>Last</i>\r\nline")
        result, skipped, trimmed = dub.fit_subtitles(text, 1200)
        self.assertEqual((skipped, trimmed), (1, 1800))
        self.assertEqual(dub.cues(result), [(0, 200, "First"), (500, 1200, "Last line")])
        self.assertIn("2\n00:00:00,500 --> 00:00:01,200\n<i>Last</i>\nline", result)
        self.assertEqual(dub.fit_subtitles(result, 1200), (result, 0, 0))

    def test_empty_tail_does_not_extend_speech(self):
        text = "1\n00:00:00,000 --> 00:00:01,000\nEnd\n\n2\n00:00:01,000 --> 00:00:02,000\n"
        result, skipped, trimmed = dub.fit_subtitles(text, 1000)
        self.assertEqual((skipped, trimmed), (1, 0))
        self.assertEqual(dub.cues(result), [(0, 1000, "End")])

    def test_never_drops_words_or_hides_invalid_timing(self):
        first = "1\n00:00:00,000 --> 00:00:01,000\nFirst\n\n"
        for text in ("", "1\n00:00:00,000 --> 00:00:01,000",
                     first + "2\n00:00:01,000 --> 00:00:02,000\nLast",
                     first + "2\n00:00:00,900 --> 00:00:03,000\nLast",
                     first + "2\n00:00:02,000 --> 00:00:01,000",
                     first + "2\ninvalid", first + "2\n00:00:00,900 --> 00:00:01,000"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                dub.fit_subtitles(text, 1000)

    def test_cli_writes_only_a_new_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src, dst = root / "input.srt", root / "output.srt"
            original = "1\n00:00:00,000 --> 00:00:03,000\nVége\n"
            src.write_text(original, encoding="utf-8-sig")
            for picture, audio in ((2.0009, 2.4), (2.4, 2.0009)):
                with patch("source.media_preflight.inspect_media", return_value={
                        "duration_seconds": picture, "audio_duration_seconds": audio}) as inspect, \
                        patch("sys.argv", ["dub", "fit-subtitles", "in.mp4", str(src), str(dst),
                                           "--audio-stream-index", "3"]):
                    dub.main()
                    self.assertEqual(inspect.call_args.args[2], 3)
                    self.assertEqual(dub.cues(dst.read_text(encoding="utf-8")), [(0, 2000, "Vége")])
                    with patch("sys.stderr"), self.assertRaises(SystemExit):
                        dub.main()
                    self.assertEqual(src.read_text(encoding="utf-8-sig"), original)
                    dst.unlink()

    def test_transcribe_limits_pcm_and_whisper_timestamps(self):
        import subprocess
        import wave

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            audio, output = root / "input.wav", root / "out.srt"
            with wave.open(str(audio), "wb") as wav:
                wav.setparams((1, 2, 16000, 0, "NONE", ""))
                wav.writeframes(bytes(64000))
            run = subprocess.run

            def intercept(command, *args, **kwargs):
                if command[0] != "whisper-cli":
                    return run(command, *args, **kwargs)
                with wave.open(command[command.index("-f") + 1], "rb") as wav:
                    self.assertEqual(wav.getnframes(), 16016)
                Path(command[command.index("-of") + 1] + ".srt").write_text(
                    "1\n00:00:00,800 --> 00:00:01,300\nLast\n", encoding="utf-8")

            with patch("source.dub.sp.run", side_effect=intercept), \
                    patch("sys.argv", ["dub", "transcribe", str(audio), "unused", str(output),
                                       "--audio-stream-index", "0", "--media-end-ms", "1001"]):
                dub.main()
            self.assertEqual(dub.cues(output.read_text()), [(800, 1001, "Last")])
