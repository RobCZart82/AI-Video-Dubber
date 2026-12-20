# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the local dubbing pipeline and record sampled resource use."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import threading
import time

from .pipeline import Cancelled, run_pipeline


class ResourceSampler:
    """Sample this process and its descendants; disk space is volume-wide."""

    def __init__(self, psutil, output_dir, interval=0.5):
        self.psutil = psutil
        self.root = psutil.Process()
        self.output_dir = output_dir
        self.interval = interval
        self.stop = threading.Event()
        self.thread = None
        self.samples = 0
        self.process_read_errors = 0
        self.disk_read_errors = 0
        self.peak_rss = None
        self.initial_free = None
        self.min_free = None
        self.lock = threading.Lock()
        self.stage = None

    def begin_stage(self, stage):
        """Attribute boundary measurements to both adjoining stages."""
        with self.lock:
            self._sample()
            self.stage = stage
            self.stage.update(samples=0, sampled_peak_sum_rss_bytes=None,
                              minimum_sampled_volume_free_bytes=None,
                              sampled_volume_drop_from_run_start_bytes=None)
            self._sample()

    def sample(self):
        with self.lock:
            self._sample()

    def _sample(self):
        try:
            processes = [self.root, *self.root.children(recursive=True)]
        except (self.psutil.Error, OSError):
            self.process_read_errors += 1
            processes = [self.root]
        rss = 0
        readable = False
        for process in processes:
            try:
                rss += process.memory_info().rss
                readable = True
            except (self.psutil.Error, OSError):
                self.process_read_errors += 1
        self.samples += 1
        if self.stage is not None:
            self.stage["samples"] += 1
            if readable:
                key = "sampled_peak_sum_rss_bytes"
                self.stage[key] = max(self.stage[key] or 0, rss)
        if readable:
            self.peak_rss = max(self.peak_rss or 0, rss)
        try:
            free = shutil.disk_usage(self.output_dir).free
            if self.samples == 1:
                self.initial_free = free
            self.min_free = min(self.min_free if self.min_free is not None else free, free)
            if self.stage is not None:
                key = "minimum_sampled_volume_free_bytes"
                previous = self.stage[key]
                self.stage[key] = free if previous is None else min(previous, free)
                if self.initial_free is not None:
                    self.stage["sampled_volume_drop_from_run_start_bytes"] = max(
                        0, self.initial_free - self.stage[key])
        except OSError:
            self.disk_read_errors += 1

    def _loop(self):
        while not self.stop.wait(self.interval):
            self.sample()

    def __enter__(self):
        self.sample()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.thread.join()
        self.sample()

    def result(self):
        return {
            "interval_seconds": self.interval,
            "samples": self.samples,
            "process_read_errors": self.process_read_errors,
            "disk_read_errors": self.disk_read_errors,
            "sampled_peak_sum_rss_bytes": self.peak_rss,
            "initial_volume_free_bytes": self.initial_free,
            "minimum_sampled_volume_free_bytes": self.min_free,
        }


def benchmark(video, assets, mrx, output, report, *, psutil, resume=False,
              audio_stream_index=None, cancel_file=None, reviewed_source=None,
              reviewed_target=None, runner=run_pipeline, progress=print):
    """Write a new report even when the pipeline fails or is cancelled."""
    output, report = Path(output).resolve(), Path(report).resolve()
    if report.suffix.lower() != ".json" or report == output:
        raise ValueError("Choose a separate new JSON report filename")
    sampler = ResourceSampler(psutil, output.parent)
    stages = []
    active = None
    started = time.monotonic()
    result = {
        "schema_version": 1,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.system(), "platform_release": platform.release(),
        "machine": platform.machine(), "python": platform.python_version(),
        "resume_requested": resume, "audio_stream_index_requested": audio_stream_index,
        "reviewed_subtitles_requested": reviewed_source is not None or reviewed_target is not None,
        "status": "running",
    }

    def on_progress(message):
        nonlocal active
        match = re.fullmatch(r"AVD_STAGE (\d+)/(\d+)", message)
        if match:
            now = time.monotonic()
            if active is not None:
                active["elapsed_seconds"] = round(now - active.pop("_start"), 3)
            active = {"stage": int(match[1]), "total_stages": int(match[2]), "_start": now}
            stages.append(active)
            sampler.begin_stage(active)
        progress(message)

    # Reserve the report before processing; never replace an existing file.
    with report.open("x", encoding="utf-8") as out:
        json.dump(result, out)
        out.flush()
        try:
            with sampler:
                runner(video, assets, mrx, output, progress=on_progress, resume=resume,
                       audio_stream_index=audio_stream_index,
                       reviewed_source=reviewed_source, reviewed_target=reviewed_target,
                       cancelled=lambda: cancel_file is not None and Path(cancel_file).exists())
            result["status"] = "success"
        except Cancelled:
            result["status"] = "cancelled"
            raise
        except KeyboardInterrupt:
            result["status"] = "interrupted"
            raise
        except Exception as exc:
            result["status"] = "failed"
            result["error_type"] = type(exc).__name__
            raise
        finally:
            ended = time.monotonic()
            if active is not None:
                active["elapsed_seconds"] = round(ended - active.pop("_start"), 3)
            result.update(elapsed_seconds=round(ended - started, 3), stages=stages,
                          resources=sampler.result())
            out.seek(0)
            out.truncate()
            json.dump(result, out, indent=2, allow_nan=False)
            out.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("video", "assets", "mrx", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--report", required=True, type=Path, help="New JSON report file")
    parser.add_argument("--cancel-file", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--audio-stream-index", type=int)
    parser.add_argument("--reviewed-source", type=Path)
    parser.add_argument("--reviewed-target", type=Path)
    args = parser.parse_args()
    try:
        import psutil
    except ImportError:
        parser.exit(2, "Install requirements-benchmark.txt to run the benchmark.\n")
    try:
        benchmark(args.video, args.assets, args.mrx, args.output, args.report, psutil=psutil,
                  resume=args.resume, audio_stream_index=args.audio_stream_index,
                  reviewed_source=args.reviewed_source, reviewed_target=args.reviewed_target,
                  cancel_file=args.cancel_file, progress=lambda s: print(s, flush=True))
    except Cancelled:
        parser.exit(3, "Benchmark cancelled.\n")
    except KeyboardInterrupt:
        parser.exit(130, "Benchmark interrupted.\n")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Benchmark stopped: {exc}\n")


if __name__ == "__main__":
    main()
