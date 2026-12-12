# SPDX-License-Identifier: GPL-3.0-or-later
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from source.dub import narrate


class ReuseTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.srt = self.root / "text.srt"
        self.model = self.root / "first.onnx"
        self.model.touch()
        self.piper = Mock()
        self.spoken = []

        def load(path):
            def speak(text, stream):
                self.spoken.append((path.name, text))
                stream.setparams((1, 2, 22050, 0, "NONE", ""))
                stream.writeframes(b"\x01\x00")
            return Mock(synthesize_wav=speak)
        self.piper.PiperVoice.load.side_effect = load

    def render(self, lines, audio, **options):
        self.srt.write_text("\n\n".join(
            f"00:00:0{i},000 --> 00:00:0{i+1},000\n{line}" for i, line in enumerate(lines)
        ), encoding="utf-8")
        with patch.dict(sys.modules, piper_tts=self.piper), \
                patch("source.dub.sp.check_output", side_effect=audio) as ff:
            narrate(self.srt, self.model, self.root / "out.wav", self.root,
                    reuse_voice=True, **options)
        clips = {call.args[0][5] for call in ff.call_args_list}
        self.assertEqual(len(clips), 1)
        self.assertFalse(Path(clips.pop()).exists())

    def test_retry_reuses_voice_and_scratch(self):
        self.render(["Abban az esetben, ha jó.", "Második."],
                    [b"1" * 96002, b"12", b"34"], compact_hu=True)
        self.piper.PiperVoice.load.assert_called_once_with(self.model.resolve())
        self.assertEqual([text for _, text in self.spoken],
                         ["Abban az esetben, ha jó.", "Ha jó.", "Második."])

    def test_switch_voice_only_when_needed(self):
        (self.root / "second.onnx").touch()
        manifest = self.root / "speakers.json"
        manifest.write_text(json.dumps({"speakers": {"a": "first.onnx", "b": "second.onnx"},
                                        "cues": ["a", "a", "b", "a"]}))
        self.render(["A", "B", "C", "D"], [b"12"] * 4, speaker_manifest=manifest)
        self.assertEqual(self.piper.PiperVoice.load.call_count, 3)
        self.assertEqual([name for name, _ in self.spoken],
                         ["first.onnx", "first.onnx", "second.onnx", "first.onnx"])
