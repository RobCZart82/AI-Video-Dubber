# SPDX-License-Identifier: GPL-3.0-or-later
"""Check whether an MP4 fits the current Simple Mode media limits."""
import json
import math
import shutil
import subprocess
from pathlib import Path


def inspect_media(video, output_dir):
    """Return basic media details and reject inputs the pipeline cannot handle."""
    video = Path(video).resolve()
    output_dir = Path(output_dir).resolve()
    if not video.is_file() or video.suffix.lower() != ".mp4":
        raise ValueError("Choose an existing MP4 video")
    if not output_dir.is_dir():
        raise ValueError("Choose an existing output folder")

    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
            check=True, capture_output=True, text=True, timeout=30,
        )
        metadata = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not inspect video with ffprobe: {exc}") from exc

    streams = metadata.get("streams", [])
    picture = next((s for s in streams if s.get("codec_type") == "video"
                    and not (s.get("disposition") or {}).get("attached_pic")), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if picture is None:
        raise ValueError("The MP4 has no video stream")
    if audio is None:
        raise ValueError("The MP4 has no audio stream")
    try:
        channels = int(audio.get("channels", 0))
    except (TypeError, ValueError):
        channels = 0
    if channels not in (1, 2):
        raise ValueError("Simple Mode currently supports mono or stereo source audio; 5.1/7.1 audio is not supported")

    for label, stream in (("Video", picture), ("Audio", audio)):
        try:
            start = float(stream.get("start_time", 0) or 0)
        except (TypeError, ValueError):
            raise ValueError(f"Could not read the {label.lower()} start time")
        if not math.isfinite(start) or abs(start) > 0.001:
            raise ValueError(f"Simple Mode requires zero-start {label.lower()} (found {start:.3f} s)")

    try:
        duration = float(metadata.get("format", {}).get("duration") or picture["duration"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("Could not read the video duration")
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Could not read a valid video duration")

    rate = int(audio.get("sample_rate", 0) or 0)
    if rate <= 0:
        raise ValueError("Could not read the source audio sample rate")

    # Approximate peak scratch space for decoded input, stereo MRX work files,
    # and the output. This is intentionally conservative and is not a promise.
    source_pcm = duration * rate * channels * 2
    separation_pcm = duration * 44100 * 2 * 2 * 3
    output_bytes = video.stat().st_size
    estimated_bytes = int(source_pcm + separation_pcm + output_bytes * 1.1)
    free_bytes = shutil.disk_usage(output_dir).free
    if free_bytes < estimated_bytes:
        raise ValueError(
            "Not enough free space in the output folder. "
            f"Estimated need: about {estimated_bytes / 1_000_000_000:.1f} GB; "
            f"available: {free_bytes / 1_000_000_000:.1f} GB."
        )

    return {
        "duration_seconds": duration,
        "audio_channels": channels,
        "audio_sample_rate": rate,
        "estimated_bytes": estimated_bytes,
        "free_bytes": free_bytes,
    }
