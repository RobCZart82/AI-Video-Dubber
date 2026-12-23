import json
import tempfile
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from source.media_preflight import inspect_media


class MediaPreflightTests(unittest.TestCase):
    def test_long_stereo_only_allows_drafts(self):
        for stream in self.metadata["streams"]:
            stream["duration"] = "25200"
        with self.assertRaisesRegex(ValueError, "RIFF"):
            inspect_media(self.video, self.root)
        self.assertEqual(inspect_media(self.video, self.root, drafts_only=True)["duration_seconds"], 25200)

    def test_probe_uses_utf8_bytes(self):
        from source.media_preflight import _probe
        raw = json.dumps({"title": "Árvíz 🎸"}, ensure_ascii=False).encode()
        with patch("source.media_preflight.subprocess.run", return_value=SimpleNamespace(stdout=raw)) as run:
            self.assertEqual(_probe(self.video)["title"], "Árvíz 🎸")
            self.assertFalse(run.call_args.kwargs.get("text"))
            run.return_value.stdout = bytes([255])
            with self.assertRaisesRegex(ValueError, "ffprobe"):
                _probe(self.video)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.video = self.root / "input.mp4"
        self.video.write_bytes(b"video")
        self.metadata = {
            "streams": [
                {"codec_type": "video", "index": 0, "start_time": "0", "duration": "10",
                 "disposition": {"attached_pic": 0}},
                {"codec_type": "audio", "index": 1, "start_time": "0", "duration": "10",
                 "channels": 2, "sample_rate": "48000", "tags": {"language": "eng"}},
                {"codec_type": "audio", "index": 2, "start_time": "0", "duration": "10",
                 "channels": 1, "sample_rate": "48000", "tags": {"language": "fra"}},
            ],
            "format": {"duration": "10"},
        }
        self.probe = patch("source.media_preflight.subprocess.run",
                           side_effect=lambda *args, **kwargs: SimpleNamespace(
                               stdout=json.dumps(self.metadata)))
        self.probe.start()
        self.addCleanup(self.probe.stop)
        self.space = patch("source.media_preflight.shutil.disk_usage", return_value=SimpleNamespace(
            free=10_000_000_000
        ))
        self.space.start()
        self.addCleanup(self.space.stop)

    def test_accepts_supported_media_and_returns_estimate(self):
        result = inspect_media(self.video, self.root)
        self.assertEqual(result["duration_seconds"], 10)
        self.assertEqual(result["audio_channels"], 2)
        self.assertEqual(result["audio_stream_index"], 1)
        self.assertEqual(len(result["audio_tracks"]), 2)
        self.assertGreater(result["estimated_bytes"], self.video.stat().st_size)

    def test_draft_estimate_excludes_separation_and_video_export(self):
        full = inspect_media(self.video, self.root)
        draft = inspect_media(self.video, self.root, drafts_only=True)
        self.assertLess(draft["estimated_bytes"], full["estimated_bytes"])
        self.assertEqual(draft["audio_stream_index"], full["audio_stream_index"])
        with patch("source.media_preflight.shutil.disk_usage", return_value=SimpleNamespace(
                free=draft["estimated_bytes"])):
            inspect_media(self.video, self.root, drafts_only=True)
            with self.assertRaisesRegex(ValueError, "Not enough free space"):
                inspect_media(self.video, self.root)

    @patch("source.media_preflight._supports_links", return_value=True)
    def test_estimate_uses_longer_selected_audio_within_sync_tolerance(self, _links):
        self.metadata["streams"][1]["duration"] = "10.5"
        result = inspect_media(self.video, self.root)
        self.assertEqual(result["duration_seconds"], 10)
        self.assertEqual(result["audio_duration_seconds"], 10.5)
        expected = math.ceil((10.5 * (4 * 48000 * 4 + 96000)
                              + (self.video.stat().st_size + 10.5 * 24000) * 1.1) * 1.05)
        self.assertEqual(result["estimated_bytes"], expected)

    def test_long_stereo_copy_volume_and_low_space(self):
        for rate in (48000, 96000):
            for stream in self.metadata["streams"]:
                stream["duration"] = "3600"
            self.metadata["streams"][1]["sample_rate"] = str(rate)
            with patch("source.media_preflight.os.link", side_effect=OSError("unsupported")):
                estimate = inspect_media(self.video, self.root)["estimated_bytes"]
                self.assertGreaterEqual(estimate, 3600 * (5 * rate * 4 + 2 * 96000 + 2 * 24000))
                with patch("source.media_preflight.shutil.disk_usage",
                           return_value=SimpleNamespace(free=estimate - 1)):
                    with self.assertRaisesRegex(ValueError, "Not enough free space"):
                        inspect_media(self.video, self.root)
            self.assertEqual(list(self.root.iterdir()), [self.video])

    def test_rejects_audio_duration_far_from_video(self):
        self.metadata["streams"][1]["duration"] = "12"
        with self.assertRaisesRegex(ValueError, "differs from the video by more than 1 second"):
            inspect_media(self.video, self.root)

    def test_uses_format_duration_when_stream_durations_are_missing(self):
        for stream in self.metadata["streams"]:
            stream.pop("duration", None)
        result = inspect_media(self.video, self.root)
        self.assertEqual(result["duration_seconds"], 10)
        self.assertEqual(result["audio_duration_seconds"], 10)

    def test_uses_picture_duration_when_format_duration_is_missing(self):
        self.metadata["format"] = {}
        self.metadata["streams"][1].pop("duration")
        result = inspect_media(self.video, self.root)
        self.assertEqual(result["duration_seconds"], 10)
        self.assertEqual(result["audio_duration_seconds"], 10)

    def test_rejects_missing_video_and_container_duration(self):
        self.metadata["format"] = {}
        self.metadata["streams"][0].pop("duration")
        with self.assertRaisesRegex(ValueError, "Could not read the video duration"):
            inspect_media(self.video, self.root)

    def test_ambiguous_or_unknown_requires_explicit_index(self):
        for language in ("eng", "und", "hun"):
            self.metadata["streams"][1]["tags"]["language"] = language
            self.metadata["streams"][2]["tags"]["language"] = language
            with self.assertRaisesRegex(ValueError, "audio-stream-index"):
                inspect_media(self.video, self.root)
            self.assertEqual(inspect_media(self.video, self.root, 2)["audio_stream_index"], 2)

    def test_prefer_supported_english_over_surround(self):
        self.metadata["streams"][1]["channels"] = 6
        self.metadata["streams"][2]["tags"]["language"] = "eng"
        self.assertEqual(inspect_media(self.video, self.root)["audio_stream_index"], 2)

    def test_selects_requested_audio_stream(self):
        result = inspect_media(self.video, self.root, audio_stream_index=2)
        self.assertEqual(result["audio_stream_index"], 2)
        self.assertEqual(result["audio_channels"], 1)

    def test_rejects_missing_selected_audio_stream(self):
        with self.assertRaisesRegex(ValueError, "Selected audio stream 99 does not exist"):
            inspect_media(self.video, self.root, audio_stream_index=99)

    def test_rejects_missing_audio(self):
        self.metadata["streams"] = self.metadata["streams"][:1]
        with self.assertRaisesRegex(ValueError, "no audio"):
            inspect_media(self.video, self.root)

    def test_rejects_multichannel_audio(self):
        self.metadata["streams"][1]["channels"] = 6
        with self.assertRaisesRegex(ValueError, "mono or stereo"):
            inspect_media(self.video, self.root)

    def test_common_mp4_start_rounds_to_same_millisecond(self):
        before = inspect_media(self.video, self.root, drafts_only=True)
        self.metadata["streams"][0]["start_time"] = "0.041000"
        self.metadata["streams"][1]["start_time"] = "0.040998"
        after = inspect_media(self.video, self.root, drafts_only=True)
        self.assertAlmostEqual(after["common_start"], 0.040998)
        self.assertAlmostEqual(after["duration_seconds"], 10, places=4)
        self.assertEqual(after["estimated_bytes"], before["estimated_bytes"] + self.video.stat().st_size)

    def test_rejects_nonzero_start(self):
        self.metadata["streams"][1]["start_time"] = "0.01"
        with self.assertRaisesRegex(ValueError, "zero-start audio"):
            inspect_media(self.video, self.root)

    def test_accepts_delayed_first_video_frame_on_zero_start_audio(self):
        self.metadata["streams"][0]["start_time"] = "0.04"
        result = inspect_media(self.video, self.root)
        self.assertAlmostEqual(result["video_start_seconds"], 0.04)
        self.assertAlmostEqual(result["duration_seconds"], 10.04)
        self.assertEqual(result["audio_duration_seconds"], 10)

    def test_does_not_add_offset_to_container_duration_fallback(self):
        self.metadata["streams"][0].update(start_time="0.04")
        self.metadata["streams"][0].pop("duration")
        self.metadata["format"]["duration"] = "10.04"
        self.assertAlmostEqual(inspect_media(self.video, self.root)["duration_seconds"], 10.04)

    def test_rejects_invalid_or_late_video_start(self):
        for start in ("-0.04", "1.01", "nan", "invalid"):
            with self.subTest(start=start):
                self.metadata["streams"][0]["start_time"] = start
                with self.assertRaisesRegex(ValueError, "video.*start|video to start"):
                    inspect_media(self.video, self.root)

    def test_rejects_insufficient_space(self):
        with patch("source.media_preflight.shutil.disk_usage",
                   return_value=SimpleNamespace(free=1)):
            with self.assertRaisesRegex(ValueError, "Not enough free space"):
                inspect_media(self.video, self.root)


if __name__ == "__main__":
    unittest.main()
