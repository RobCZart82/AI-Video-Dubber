# SPDX-License-Identifier: GPL-3.0-or-later
"""Check whether an MP4 fits the current Simple Mode media limits."""
import json
import math
import os
import tempfile
import shutil
import subprocess
from pathlib import Path


def _probe(video, ffprobe="ffprobe"):
    try:
        result = subprocess.run(
            [str(ffprobe), "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
            check=True, capture_output=True, timeout=30,
        )
        metadata = json.loads(result.stdout)
        if not isinstance(metadata, dict) or not isinstance(metadata.get("streams", []), list):
            raise ValueError("Invalid ffprobe metadata")
        return metadata
    except (OSError, subprocess.SubprocessError, ValueError, TypeError) as exc:
        raise ValueError(f"Could not inspect video with ffprobe: {exc}") from exc


def _duration(value):
    try:
        duration = float(value)
    except (TypeError, ValueError):
        return None
    return duration if math.isfinite(duration) and duration > 0 else None


def subtitle_end_ms(media):
    """Last whole millisecond shared by the picture and selected audio."""
    from decimal import Decimal
    seconds = min(media["duration_seconds"], media["audio_duration_seconds"])
    return int(Decimal(str(seconds)) * 1000)


def stream_durations(metadata, picture, audio, *, shift=0.0):
    """Resolve the picture endpoint and selected audio length on the working timeline."""
    start = float(picture.get("start_time", 0) or 0) - shift
    format_duration = _duration((metadata.get("format") or {}).get("duration"))
    if format_duration and shift:
        format_duration = _duration(format_duration - shift)
    picture_duration = _duration(picture.get("duration"))
    video_duration = (max(0.0, start) + picture_duration
                      if picture_duration is not None else format_duration)
    audio_duration = _duration(audio.get("duration")) or format_duration or video_duration
    if video_duration is None:
        raise ValueError("Could not read the video duration")
    if audio_duration is None:
        raise ValueError("Could not read the selected audio duration")
    return video_duration, audio_duration


def source_language(tag):
    """Preserve valid MP4 language codes, including und for untagged audio."""
    tag = str(tag).strip().lower()
    if tag in {"en", "eng", "en-us", "en-gb"}:
        return "eng"
    return tag if len(tag) == 3 and tag.isascii() and tag.isalpha() else "und"


def english_track(tracks):
    """Only a uniquely tagged, usable English track is safe to auto-select."""
    matches = [t for t in tracks if t["channels"] in (1, 2)
               and source_language(t["language"]) == "eng"]
    return matches[0] if len(matches) == 1 else None


def probe_audio_tracks(video, ffprobe="ffprobe"):
    """Return audio stream descriptors for a pre-processing selection dialog."""
    video = Path(video).resolve()
    if not video.is_file() or video.suffix.lower() != ".mp4":
        raise ValueError("Choose an existing MP4 video")
    metadata = _probe(video, ffprobe)
    tracks = []
    for ordinal, stream in enumerate((s for s in metadata.get("streams", [])
                                      if s.get("codec_type") == "audio"), 1):
        tags = stream.get("tags") or {}
        tracks.append({
            "index": int(stream["index"]),
            "ordinal": ordinal,
            "language": str(tags.get("language", "und")),
            "title": str(tags.get("title", "")),
            "codec": str(stream.get("codec_name", "unknown")),
            "channels": int(stream.get("channels", 0) or 0),
            "sample_rate": int(stream.get("sample_rate", 0) or 0),
        })
    return tracks


def _supports_links(folder):
    """Probe the actual output volume using only disposable files."""
    try:
        with tempfile.TemporaryDirectory(dir=folder) as scratch:
            sample = Path(scratch) / "sample"
            sample.touch()
            os.link(sample, Path(scratch) / "linked")
    except OSError:
        return False
    return True


def _full_peak(duration, rate, channels, video_bytes, links):
    source = duration * rate * channels * 2
    voice = duration * 48000 * 2
    model = duration * 44100 * channels * 2 if rate != 44100 else 0
    # Separation retains the original, resampled input/output and final bed.
    separation = 2 * source + 2 * model + voice
    # Export retains bed, decoded original, decoded bed and preserved mix.
    # Allow for the added 192 kb/s AAC track even on low-bitrate video.
    movie = (video_bytes + duration * 24000) * 1.1
    export = 4 * source + voice + movie
    if not links:
        # Budget for copied voice/bed checkpoints and exclusive MP4 publication.
        export += source + voice + movie
        separation += source + voice
    # Leave headroom for container overhead and concurrent volume activity.
    return math.ceil(max(separation, export) * 1.05)


def inspect_media(video, output_dir, audio_stream_index=None, ffprobe="ffprobe", *, drafts_only=False):
    """Return media details and reject inputs unsupported by the pipeline."""
    video = Path(video).resolve()
    output_dir = Path(output_dir).resolve()
    if not video.is_file() or video.suffix.lower() != ".mp4":
        raise ValueError("Choose an existing MP4 video")
    if not output_dir.is_dir():
        raise ValueError("Choose an existing output folder")

    metadata = _probe(video, ffprobe)

    streams = metadata.get("streams", [])
    picture = next((s for s in streams if s.get("codec_type") == "video"
                    and not (s.get("disposition") or {}).get("attached_pic")), None)
    audio_tracks = [s for s in streams if s.get("codec_type") == "audio"]
    if picture is None:
        raise ValueError("The MP4 has no video stream")
    if not audio_tracks:
        raise ValueError("The MP4 has no audio stream")
    if audio_stream_index is None:
        candidates = [{"index": int(t["index"]), "channels": int(t.get("channels") or 0),
                       "language": (t.get("tags") or {}).get("language", "und")}
                      for t in audio_tracks]
        selected = english_track(candidates)
        if selected is None:
            raise ValueError("Choose a mono or stereo English track with --audio-stream-index INDEX")
        audio = next(t for t in audio_tracks if int(t["index"]) == selected["index"])
    else:
        audio = next((s for s in audio_tracks if int(s.get("index", -1)) == audio_stream_index), None)
        if audio is None:
            raise ValueError(f"Selected audio stream {audio_stream_index} does not exist")
    try:
        channels = int(audio.get("channels", 0))
    except (TypeError, ValueError):
        channels = 0
    if channels not in (1, 2):
        raise ValueError("Simple Mode currently supports mono or stereo source audio; 5.1/7.1 audio is not supported")

    starts = {}
    for label, stream in (("Video", picture), ("Audio", audio)):
        try:
            start = float(stream.get("start_time", 0) or 0)
        except (TypeError, ValueError):
            raise ValueError(f"Could not read the {label.lower()} start time")
        if not math.isfinite(start):
            raise ValueError(f"Could not read the {label.lower()} start time")
        starts[label] = start
    shift = 0.0
    if 0.001 < starts["Audio"] <= 1 and abs(starts["Video"] - starts["Audio"]) <= 0.001:
        shift = starts["Audio"]
        starts["Video"] -= shift
    elif abs(starts["Audio"]) > 0.001:
        raise ValueError(f"Simple Mode requires zero-start audio (found {starts['Audio']:.3f} s)")
    # Some MP4s begin the first picture frame one frame after audio time zero.
    # Copying the picture preserves that offset while audio remains on its timeline.
    if starts["Video"] < -0.001 or starts["Video"] > 1.0:
        raise ValueError("Simple Mode requires video to start within the first second "
                         f"(found {starts['Video']:.3f} s)")

    video_duration, audio_duration = stream_durations(metadata, picture, audio, shift=shift)
    duration_difference = abs(video_duration - audio_duration)
    if duration_difference > 1.0:
        raise ValueError(
            "The selected audio track duration differs from the video by more than "
            f"1 second ({audio_duration:.3f} s audio, {video_duration:.3f} s video). "
            "Choose a matching track or prepare a synchronized MP4."
        )
    # Account for the longest selected stream when estimating temporary files.
    duration = max(video_duration, audio_duration)

    rate = int(audio.get("sample_rate", 0) or 0)
    if rate <= 0:
        raise ValueError("Could not read the source audio sample rate")

    # Each intermediate must fit a classic 32-bit RIFF chunk, even on large disks.
    formats = [(16000, 1)] if drafts_only else [(rate, channels), (44100, channels), (48000, 1)]
    for hz, count in formats:
        if duration > (2**32 - 1 - 36) // (2 * count) / hz:
            raise ValueError("Intermediate WAV exceeds the RIFF size limit. Split the video into shorter clips.")

    # Approximate peak scratch space. Drafts only need decoded mono audio and
    # a speech-window copy. Full processing also needs MRX and video output.
    output_bytes = video.stat().st_size
    estimated_bytes = (int(duration * 16000 * 2 * 2 + 4 * 1024 * 1024) if drafts_only else
                       _full_peak(duration, rate, channels, output_bytes, _supports_links(output_dir)))
    if shift:
        estimated_bytes += output_bytes
    free_bytes = shutil.disk_usage(output_dir).free
    if free_bytes < estimated_bytes:
        raise ValueError(
            "Not enough free space in the output folder. "
            f"Estimated need: about {estimated_bytes / 1_000_000_000:.1f} GB; "
            f"available: {free_bytes / 1_000_000_000:.1f} GB."
        )

    return {
        "common_start": shift,
        "picture_index": picture.get("index", 0),
        "duration_seconds": video_duration,
        "video_start_seconds": max(0.0, starts["Video"]),
        "audio_duration_seconds": audio_duration,
        "audio_channels": channels,
        "audio_sample_rate": rate,
        "audio_stream_index": int(audio["index"]),
        "audio_tracks": [
            {"index": int(s["index"]), "ordinal": i,
             "language": str((s.get("tags") or {}).get("language", "und")),
             "title": str((s.get("tags") or {}).get("title", "")),
             "codec": str(s.get("codec_name", "unknown")),
             "channels": int(s.get("channels", 0) or 0)}
            for i, s in enumerate(audio_tracks, 1)
        ],
        "estimated_bytes": estimated_bytes,
        "free_bytes": free_bytes,
    }
