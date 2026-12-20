# SPDX-License-Identifier: GPL-3.0-or-later
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

try:
    import psutil
except ImportError:
    psutil = None

from source.pipeline import Cancelled
from source.pipeline_benchmark import ResourceSampler, benchmark


@unittest.skipIf(psutil is None, "Optional benchmark dependency not installed")
class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.report = self.root / "report.json"
        self.output = self.root / "out.mp4"

    def run_benchmark(self, runner):
        benchmark(self.root / "private-video.mp4", self.root, self.root, self.output,
                  self.report, psutil=psutil, runner=runner, progress=lambda _: None)

    def test_success_records_stages_and_resources_without_paths(self):
        def runner(*args, **kwargs):
            kwargs["progress"]("AVD_STAGE 1/2")
            kwargs["progress"]("AVD_STAGE 2/2")
            self.assertFalse(kwargs["cancelled"]())

        self.run_benchmark(runner)
        text = self.report.read_text()
        result = json.loads(text)
        self.assertNotIn(str(self.root), text)
        self.assertNotIn("private-video", text)
        self.assertEqual(result["status"], "success")
        self.assertEqual([s["stage"] for s in result["stages"]], [1, 2])
        self.assertTrue(all(s["elapsed_seconds"] >= 0 for s in result["stages"]))
        for stage in result["stages"]:
            self.assertGreaterEqual(stage["samples"], 1)
            self.assertGreater(stage["sampled_peak_sum_rss_bytes"], 0)
            self.assertGreaterEqual(stage["sampled_volume_drop_from_run_start_bytes"], 0)
        self.assertGreaterEqual(result["resources"]["samples"], 2)
        self.assertGreater(result["resources"]["sampled_peak_sum_rss_bytes"], 0)
        self.assertIsNotNone(result["resources"]["minimum_sampled_volume_free_bytes"])

    def test_reviewed_subtitles_are_forwarded_without_recording_paths(self):
        source, target = self.root / "private-en.srt", self.root / "private-hu.srt"

        def runner(*args, **kwargs):
            self.assertEqual(kwargs["reviewed_source"], source)
            self.assertEqual(kwargs["reviewed_target"], target)

        benchmark(self.root / "video.mp4", self.root, self.root, self.output, self.report,
                  psutil=psutil, runner=runner, progress=lambda _: None,
                  reviewed_source=source, reviewed_target=target)
        text = self.report.read_text()
        self.assertTrue(json.loads(text)["reviewed_subtitles_requested"])
        self.assertNotIn(str(source), text)
        self.assertNotIn(str(target), text)

    def test_failure_and_cancellation_are_recorded(self):
        for error, status in ((ValueError("private detail"), "failed"), (Cancelled(), "cancelled")):
            with self.subTest(status=status):
                def runner(*args, **kwargs):
                    kwargs["progress"]("AVD_STAGE 1/2")
                    raise error

                with self.assertRaises(type(error)):
                    self.run_benchmark(runner)
                text = self.report.read_text()
                self.assertNotIn("private detail", text)
                self.assertEqual(json.loads(text)["status"], status)
                self.report.unlink()

    def test_existing_report_is_never_overwritten(self):
        self.report.write_text("existing")
        with self.assertRaises(FileExistsError):
            self.run_benchmark(lambda *args, **kwargs: self.fail("must not run"))
        self.assertEqual(self.report.read_text(), "existing")

    def test_real_pipeline_preflight_failure_is_recorded(self):
        with self.assertRaises(ValueError):
            benchmark(self.root / "missing.mp4", self.root, self.root, self.output,
                      self.report, psutil=psutil, progress=lambda _: None)
        result = json.loads(self.report.read_text())
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_type"], "ValueError")
        self.assertFalse(self.output.exists())

    def test_unavailable_process_list_is_reported(self):
        sampler = ResourceSampler(psutil, self.root)
        with patch.object(psutil.Process, "children", side_effect=PermissionError):
            sampler.sample()
        self.assertEqual(sampler.process_read_errors, 1)
        self.assertGreater(sampler.peak_rss, 0)

    def test_sampler_includes_child_process(self):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(10)"])
        try:
            sampler = ResourceSampler(psutil, self.root)
            sampler.sample()
            if sampler.process_read_errors:
                self.skipTest("Process enumeration is unavailable in this environment")
            root_rss = psutil.Process().memory_info().rss
            child_rss = psutil.Process(child.pid).memory_info().rss
            self.assertGreater(sampler.peak_rss, root_rss)
            self.assertGreaterEqual(sampler.peak_rss, child_rss)
        finally:
            child.terminate()
            child.wait()

    def test_disk_read_error_is_reported(self):
        sampler = ResourceSampler(psutil, self.root)
        with patch("source.pipeline_benchmark.shutil.disk_usage", side_effect=OSError):
            sampler.sample()
        self.assertEqual(sampler.disk_read_errors, 1)
        self.assertIsNone(sampler.min_free)

    def test_stage_peaks_use_run_baseline_and_reset_between_stages(self):
        from types import SimpleNamespace
        sampler = ResourceSampler(psutil, self.root)
        first, second = {}, {}
        readings = [1000, 980, 950, 500, 900, 850, 880]
        with patch("source.pipeline_benchmark.shutil.disk_usage",
                   side_effect=[SimpleNamespace(free=n) for n in readings]):
            sampler.sample()
            sampler.begin_stage(first)
            sampler.sample()
            sampler.begin_stage(second)
            sampler.sample()
        self.assertEqual(first["sampled_volume_drop_from_run_start_bytes"], 500)
        self.assertEqual(second["sampled_volume_drop_from_run_start_bytes"], 150)
        self.assertEqual(second["minimum_sampled_volume_free_bytes"], 850)
        self.assertEqual(sampler.min_free, 500)

    def test_failed_initial_read_does_not_invent_baseline(self):
        sampler = ResourceSampler(psutil, self.root)
        with patch("source.pipeline_benchmark.shutil.disk_usage", side_effect=OSError):
            sampler.sample()
        stage = {}
        sampler.begin_stage(stage)
        self.assertIsNone(sampler.initial_free)
        self.assertIsNone(stage["sampled_volume_drop_from_run_start_bytes"])
        self.assertIsNotNone(stage["minimum_sampled_volume_free_bytes"])
