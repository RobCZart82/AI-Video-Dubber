# SPDX-License-Identifier: GPL-3.0-or-later
"""Reference-based PCM background separation evaluation (offline)."""
import argparse
import json
import math
import wave
from array import array
from contextlib import ExitStack
from pathlib import Path
import sys

from .dub import cues


def db_ratio(numerator, denominator):
    return 10 * math.log10(numerator / denominator) if numerator > 0 and denominator > 0 else None


def speech_leakage(mixture_projection, estimate_projection):
    """Return estimate speech projection relative to the mixture projection."""
    if mixture_projection == 0:
        return None, None
    gain = estimate_projection / mixture_projection
    level_db = 20 * math.log10(abs(gain)) if gain else None
    return gain, level_db


def speech_report(mixture_projection, estimate_projection, speech_energy, samples):
    gain, level_db = speech_leakage(mixture_projection, estimate_projection)
    return {
        "speech_reference_rms": math.sqrt(speech_energy / samples) / 32768,
        "speech_leakage_gain_relative_to_mixture": gain,
        "speech_leakage_db_relative_to_mixture": level_db,
    }


def evaluate(reference, mixture, estimate, speech_reference=None, speech_windows=None):
    """Compare strictly aligned 16-bit PCM files, without fitting gain or delay."""
    if speech_windows is not None and speech_reference is None:
        raise ValueError("Speech windows require an aligned speech reference")
    with ExitStack() as stack:
        paths = [reference, mixture, estimate]
        if speech_reference is not None:
            paths.append(speech_reference)
        streams = [stack.enter_context(wave.open(str(p), "rb")) for p in paths]
        fmt = [(s.getnchannels(), s.getsampwidth(), s.getframerate(), s.getnframes())
               for s in streams]
        channels, width, rate, frames = fmt[0]
        if width != 2 or channels not in (1, 2) or not frames or any(f != fmt[0] for f in fmt):
            raise ValueError("Expected nonempty, aligned mono/stereo 16-bit PCM files")
        ref_energy = mix_error = est_error = est_energy = clipped = 0
        per_channel = [
            {"reference_energy": 0, "mixture_error": 0, "estimate_error": 0,
             "estimate_energy": 0, "clipped": 0, "mixture_speech_projection": 0,
             "estimate_speech_projection": 0, "speech_energy": 0}
            for _ in range(channels)
        ]
        window_frames = []
        previous_end = 0
        for start_ms, end_ms in speech_windows or ():
            if (not isinstance(start_ms, int) or not isinstance(end_ms, int)
                    or start_ms < 0 or end_ms <= start_ms):
                raise ValueError("Speech windows must be positive integer millisecond intervals")
            start = round(start_ms * rate / 1000)
            end = round(end_ms * rate / 1000)
            if start < previous_end or end > frames or end <= start:
                raise ValueError("Speech windows must be ordered, non-overlapping and within audio")
            window_frames.append({
                "start_ms": start_ms, "end_ms": end_ms, "start_frame": start,
                "end_frame": end, "mixture_projection": 0, "estimate_projection": 0,
                "speech_energy": 0,
                "per_channel": [
                    {"mixture_projection": 0, "estimate_projection": 0, "speech_energy": 0}
                    for _ in range(channels)
                ],
            })
            previous_end = end
        current_window = 0
        mixture_speech_projection = estimate_speech_projection = speech_energy = 0
        remaining = frames
        while remaining:
            n = min(remaining, 16384)
            chunk_start = frames - remaining
            samples = []
            for stream in streams:
                raw = stream.readframes(n)
                if len(raw) != n * channels * 2:
                    raise ValueError("Truncated PCM data")
                a = array("h", raw)
                if sys.byteorder != "little":
                    a.byteswap()
                samples.append(a)
            for index, (ref, mix, est) in enumerate(zip(*samples[:3])):
                error_mix = (mix - ref) ** 2
                error_est = (est - ref) ** 2
                energy_est = est * est
                is_clipped = est in (-32768, 32767)
                ref_energy += ref * ref
                mix_error += error_mix
                est_error += error_est
                est_energy += energy_est
                clipped += is_clipped
                metrics = per_channel[index % channels]
                metrics["reference_energy"] += ref * ref
                metrics["mixture_error"] += error_mix
                metrics["estimate_error"] += error_est
                metrics["estimate_energy"] += energy_est
                metrics["clipped"] += is_clipped
                if speech_reference is not None:
                    speech = samples[3][index]
                    speech_energy += speech * speech
                    mixture_speech_projection += (mix - ref) * speech
                    estimate_speech_projection += (est - ref) * speech
                    metrics["speech_energy"] += speech * speech
                    metrics["mixture_speech_projection"] += (mix - ref) * speech
                    metrics["estimate_speech_projection"] += (est - ref) * speech
                    frame = chunk_start + index // channels
                    while (current_window < len(window_frames)
                           and frame >= window_frames[current_window]["end_frame"]):
                        current_window += 1
                    if (current_window < len(window_frames)
                            and window_frames[current_window]["start_frame"] <= frame):
                        window = window_frames[current_window]
                        window["speech_energy"] += speech * speech
                        window["mixture_projection"] += (mix - ref) * speech
                        window["estimate_projection"] += (est - ref) * speech
                        window_channel = window["per_channel"][index % channels]
                        window_channel["speech_energy"] += speech * speech
                        window_channel["mixture_projection"] += (mix - ref) * speech
                        window_channel["estimate_projection"] += (est - ref) * speech
            remaining -= n
        count = frames * channels
        channel_results = []
        for channel, metrics in enumerate(per_channel, start=1):
            channel_results.append({
                "channel": channel,
                "reference_rms": math.sqrt(metrics["reference_energy"] / frames) / 32768,
                "mixture_error_rms": math.sqrt(metrics["mixture_error"] / frames) / 32768,
                "estimate_error_rms": math.sqrt(metrics["estimate_error"] / frames) / 32768,
                "error_reduction_db": db_ratio(
                    metrics["mixture_error"], metrics["estimate_error"]),
                "background_level_change_db": db_ratio(
                    metrics["estimate_energy"], metrics["reference_energy"]),
                "estimate_full_scale_samples": metrics["clipped"],
                "exact_reference_match": metrics["estimate_error"] == 0,
            })
        result = {
            "frames": frames, "channels": channels, "sample_rate": rate,
            "mixture_error_rms": math.sqrt(mix_error / count) / 32768,
            "estimate_error_rms": math.sqrt(est_error / count) / 32768,
            "error_reduction_db": db_ratio(mix_error, est_error),
            "background_level_change_db": db_ratio(est_energy, ref_energy),
            "estimate_full_scale_samples": clipped,
            "exact_reference_match": est_error == 0,
            "per_channel": channel_results,
        }
        if speech_reference is not None:
            result.update(speech_report(
                mixture_speech_projection, estimate_speech_projection, speech_energy, count))
            for metrics, channel in zip(per_channel, channel_results):
                channel.update(speech_report(
                    metrics["mixture_speech_projection"], metrics["estimate_speech_projection"],
                    metrics["speech_energy"], frames))
            if speech_windows is not None:
                reports = []
                for window in window_frames:
                    window_samples = (window["end_frame"] - window["start_frame"]) * channels
                    report = {
                        "start_ms": window["start_ms"], "end_ms": window["end_ms"],
                    }
                    report.update(speech_report(
                        window["mixture_projection"], window["estimate_projection"],
                        window["speech_energy"], window_samples))
                    report["per_channel"] = [
                        {"channel": i, **speech_report(
                            channel["mixture_projection"], channel["estimate_projection"],
                            channel["speech_energy"], window["end_frame"] - window["start_frame"])}
                        for i, channel in enumerate(window["per_channel"], start=1)
                    ]
                    reports.append(report)
                result["speech_windows"] = reports
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "mixture", "estimate"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--speech-reference", type=Path,
        help="Optional aligned clean speech stem for projected residual-speech measurement",
    )
    parser.add_argument(
        "--speech-windows", type=Path,
        help="Optional SRT of reviewed speech intervals; requires --speech-reference",
    )
    args = parser.parse_args()
    try:
        windows = None
        if args.speech_windows is not None:
            items = cues(args.speech_windows.read_text(encoding="utf-8-sig"))
            windows = [(start, end) for start, end, _ in items]
        print(json.dumps(evaluate(
            args.reference, args.mixture, args.estimate, args.speech_reference, windows),
            indent=2, allow_nan=False))
    except (ValueError, OSError, EOFError, wave.Error) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
