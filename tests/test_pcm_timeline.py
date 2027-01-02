# SPDX-License-Identifier: GPL-3.0-or-later
import json
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from source import dub
from source.media_preflight import inspect_media


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg needed")
class TimelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.video = self.root / "gap.mp4"
        # Drop encoded packets, so encoder timestamp handling cannot fill the gap.
        dub.ff("-f", "lavfi", "-i", "color=s=128x72:d=5",
               "-f", "lavfi", "-i", "sine=sample_rate=48000:duration=5",
               "-bsf:a", "noise=drop='between(pts*tb,1,2)'", "-c:v", "mpeg4", "-c:a", "aac",
               "-metadata:s:a:0", "language=eng", self.video)

        packets = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
            "packet=pts_time", "-of", "json", str(self.video)]))["packets"]
        times = [float(packet["pts_time"]) for packet in packets]
        gaps = [(a, b) for a, b in zip(times, times[1:]) if b - a > .5]
        self.assertEqual(len(gaps), 1, "Fixture must have exactly one timestamp gap")
        self.assertAlmostEqual(gaps[0][0], 1, delta=.04)
        self.assertAlmostEqual(gaps[0][1], 2, delta=.04)

    def check_gap(self, path, rate, duration=5):
        with wave.open(str(path)) as audio:
            self.assertEqual(audio.getframerate(), rate)
            self.assertAlmostEqual(audio.getnframes() / rate, duration, delta=.04)
            for time, audible in ((.5, True), (1.4, False), (2.3, True), (duration - .3, True)):
                audio.setpos(round(time * rate))
                self.assertEqual(any(audio.readframes(rate // 10)), audible, time)

    def test_preservation_keeps_interior_gap(self):
        self.assertAlmostEqual(inspect_media(self.video, self.root)["audio_duration_seconds"], 5, delta=.04)
        mask = self.root / "empty.srt"
        mask.touch()
        bed = self.root / "bed.wav"
        dub.preserved_bed(self.video, mask, bed, self.root)
        self.check_gap(bed, 48000)

    def test_recognition_keeps_gap_before_applying_picture_limit(self):
        real_run = subprocess.run

        def run(command, *args, **kwargs):
            if command[0] != "whisper-cli":
                return real_run(command, *args, **kwargs)
            self.check_gap(command[command.index("-f") + 1], 16000, 4.8)
            Path(command[command.index("-of") + 1] + ".srt").write_text(
                "1\n00:00:04,300 --> 00:00:04,800\nTest\n")

        with patch("source.dub.sp.run", side_effect=run), patch(
                "sys.argv", ["dub", "transcribe", str(self.video), "model",
                             str(self.root / "out.srt"), "--media-end-ms", "4800"]):
            dub.main()

    def test_dynamic_mix_accepts_late_narration(self):
        voice, mask, bed = (self.root / name for name in ("voice.wav", "mask.srt", "mix.wav"))
        dub.ff("-f", "lavfi", "-i", "sine=duration=0.3", "-af", "adelay=4400", voice)
        mask.write_text("1\n00:00:04,400 --> 00:00:04,700\nSpeech\n")
        with patch("sys.argv", ["dub", "dynamic-background", str(self.video), str(voice),
                                str(bed), "--speech-mask", str(mask)]):
            dub.main()
        self.check_gap(bed, 48000)

    def test_short_decode_rejected_before_mixing(self):
        with self.assertRaisesRegex(ValueError, "duration"):
            dub.decode_pcm(self.video, dict(dub.probe(self.video)[1], duration="6.0"),
                           self.root / "out.wav")

    def test_blind_excerpt_starting_in_gap(self):
        from source.audio_blind_review import extract
        path = self.root / "excerpt.wav"
        extract(self.video, 1, 1400, 2900, path)
        with wave.open(str(path)) as clip:
            self.assertFalse(any(clip.readframes(12000)))
            clip.setpos(48000)
            self.assertTrue(any(clip.readframes(12000)))
