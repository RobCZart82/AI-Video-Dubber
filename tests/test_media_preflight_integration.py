# SPDX-License-Identifier: GPL-3.0-or-later
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from source.media_preflight import inspect_media


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "FFmpeg tools unavailable")
class MediaPreflightIntegrationTests(unittest.TestCase):
    def test_reads_real_multitrack_mp4_and_estimates_from_selected_stream(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "multitrack.mp4"
            subprocess.run([
                "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "color=s=128x72:d=2",
                "-f", "lavfi", "-i", "sine=frequency=440:d=2",
                "-f", "lavfi", "-i", "sine=frequency=880:d=2",
                "-map", "0:v:0", "-map", "1:a:0", "-map", "2:a:0",
                "-metadata:s:a:0", "language=fra", "-metadata:s:a:1", "language=eng",
                "-c:v", "mpeg4", "-c:a", "aac", str(video),
            ], check=True, capture_output=True)
            with patch("source.media_preflight.shutil.disk_usage",
                       return_value=SimpleNamespace(free=20_000_000_000)):
                result = inspect_media(video, root, audio_stream_index=2)
            video_size = video.stat().st_size

        self.assertEqual(result["audio_stream_index"], 2)
        self.assertEqual(result["audio_channels"], 1)
        self.assertEqual([track["language"] for track in result["audio_tracks"]], ["fra", "eng"])
        self.assertAlmostEqual(result["duration_seconds"], 2, delta=0.1)
        self.assertLessEqual(abs(result["duration_seconds"] - result["audio_duration_seconds"]), 1)
        duration = max(result["duration_seconds"], result["audio_duration_seconds"])
        expected = int(duration * result["audio_sample_rate"] * result["audio_channels"] * 2
                       + duration * 44100 * 2 * 2 * 3 + video_size * 1.1)
        self.assertEqual(result["estimated_bytes"], expected)


if __name__ == "__main__":
    unittest.main()
