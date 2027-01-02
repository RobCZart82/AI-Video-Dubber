# SPDX-License-Identifier: GPL-3.0-or-later
"""AI Video Dubber 0.1.10-dev. Local narration and MP4 export."""

import argparse
from collections import deque
import json
import math
import re
import subprocess as sp
import tempfile
import wave
from pathlib import Path

from .audio_preserve import build_background
from .file_transfer import publish_output
from .speech_mask import detect
from .speech_engine import PiperEngine, SpeechEngine
from .sentence_context import marked
from .pronunciation import hungarian_pronunciation

# Leave room for peaks introduced by AAC encoding and decoding.
MIX_PEAK_LIMIT = 0.85
VOICE_PEAK_LIMIT = 0.80


def probe(path):
    return json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-of",
                "json",
                str(path.resolve()),
            ]
        )
    )["streams"]


def audio_track(tracks, stream_index=None):
    audio = [t for t in tracks if t["codec_type"] == "audio"]
    if stream_index is None:
        return audio[0] if audio else None
    return next((t for t in audio if int(t["index"]) == stream_index), None)


def cues(text):
    end = 0
    items = []
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    for block in re.split(r"\n(?:[ \t]*\n)+", text.strip()):
        lines = block.splitlines()
        if lines and lines[0].isdigit():
            lines.pop(0)
        if len(lines) < 2:
            raise ValueError("Missing subtitle timing or text")
        if any(re.match(r"\s*\d+:\d\d:\d\d[,.]\d{3}\s*-->", line) for line in lines[1:]):
            raise ValueError("Missing blank line between subtitle cues")
        times = []
        for stamp in lines[0].split("-->"):
            m = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d)[,.](\d{3})", stamp.strip())
            if not m:
                raise ValueError("Invalid timestamp " + stamp)
            h, minute, s, ms = map(int, m.groups())
            times.append(((h * 60 + minute) * 60 + s) * 1000 + ms)
        start, stop = times
        if start < end or stop <= start:
            raise ValueError("Overlapping or reversed cue " + lines[0])
        words = re.sub(r"</?(?:b|i|u|s|strike|font)(?:\s+[^<>]*)?\s*/?>",
                       "", " ".join(lines[1:]), flags=re.IGNORECASE).strip()
        if not words:
            raise ValueError("Empty subtitle")
        items.append((start, stop, words))
        end = stop
    return items


def fit_subtitles(text, end_ms):
    """Make an explicit repair copy. Never discard a nonempty cue."""
    from .speech_mask import stamp

    blocks = []
    previous = skipped = trimmed = 0
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    for number, block in enumerate(re.split(r"\n(?:[ \t]*\n)+", normalized.strip()), 1):
        lines = block.splitlines()
        if lines and lines[0].isdigit():
            lines.pop(0)
        if not lines:
            raise ValueError(f"Missing timing in subtitle {number}")
        # Validate even empty placeholders against the original timeline.
        empty = len(lines) == 1
        check = "\n".join(lines) + ("\nplaceholder" if empty else "")
        (start, stop, _), = cues(check)
        if start < previous:
            raise ValueError(f"Overlapping subtitle {number}")
        previous = stop
        if empty:
            skipped += 1
            continue
        if start >= end_ms:
            raise ValueError(f"Subtitle {number} starts outside media; review its timing")
        if stop > end_ms:
            trimmed = stop - end_ms
            lines[0] = f"{stamp(start)} --> {stamp(end_ms)}"
        blocks.append("\n".join([str(len(blocks) + 1), *lines]))
    if not blocks:
        raise ValueError("No subtitle text remains")
    return "\n\n".join(blocks) + "\n", skipped, trimmed


def ff(*args):
    sp.run(["ffmpeg", "-nostdin", "-v", "error", "-n", *map(str, args)], check=True)


# Keep the presentation clock across packet gaps. Do not time-stretch adjacent speech.
PCM_TIMELINE = "aresample=async=1:first_pts=0:min_hard_comp=0.005"


def decode_pcm(video, track, output, *, rate=None, channels=None, end_ms=None, raw_float=False):
    """Decode a selected stream on its presentation timeline, then verify its length."""
    from .media_preflight import _duration

    if track is None:
        raise ValueError("No matching audio stream")
    rate = rate or int(track["sample_rate"])
    channels = channels or int(track["channels"])
    expected = _duration(track.get("duration"))
    limit = []
    if end_ms is not None:
        if end_ms <= 0:
            raise ValueError("Expected a positive media endpoint")
        expected = min(expected, end_ms / 1000) if expected else end_ms / 1000
        limit = ["-t", f"{end_ms / 1000:.3f}"]
    codec = ["-f", "f32le"] if raw_float else ["-c:a", "pcm_s16le"]
    ff("-i", Path(video).resolve(), "-map", f"0:{track['index']}", "-af", PCM_TIMELINE,
       *limit, "-ar", rate, "-ac", channels, *codec, output)
    if raw_float:
        frames, remainder = divmod(output.stat().st_size, 4 * channels)
        if remainder:
            raise ValueError("Incomplete decoded PCM frame")
    else:
        with wave.open(str(output), "rb") as audio:
            if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (rate, channels, 2):
                raise ValueError("Unexpected decoded PCM format")
            frames = audio.getnframes()
    # Allow encoder padding at the tail, but never hide a missing span with end padding.
    tolerance = max(0.05, 1024 / int(track["sample_rate"]))
    if not frames or (expected and abs(frames / rate - expected) > tolerance):
        raise ValueError(f"Decoded audio duration mismatch: {frames / rate:.3f} s "
                         f"(expected {expected} s)")


def validate_protected(items, protected):
    """Reject narration cues intersecting manually marked, half-open demo windows."""
    j = 0
    for i, (start, end, _) in enumerate(items, 1):
        while j < len(protected) and protected[j][1] <= start:
            j += 1
        if j < len(protected) and protected[j][0] < end:
            a, b, _ = protected[j]
            raise ValueError(f"Narration cue {i} overlaps protected demonstration "
                             f"{a / 1000:.3f}–{b / 1000:.3f} s; revise timing or text")


def speaker_models(items, default, manifest):
    """Resolve explicit cue-to-speaker assignments before any synthesis."""
    if manifest is None:
        return [default] * len(items)
    config = json.loads(manifest.read_text(encoding="utf-8-sig"))
    if not isinstance(config, dict) or set(config) != {"speakers", "cues"}:
        raise ValueError("Expected speakers and cues in speaker manifest")
    speakers, labels = config["speakers"], config["cues"]
    if not isinstance(speakers, dict) or not speakers or not isinstance(labels, list):
        raise ValueError("Invalid speaker manifest")
    if len(labels) != len(items):
        raise ValueError("Speaker manifest must assign every subtitle cue")
    models = {}
    for label, path in speakers.items():
        if not label.strip() or not isinstance(path, str) or not path.strip():
            raise ValueError("Invalid speaker or model path")
        model = (manifest.parent / path).resolve()
        if not model.is_file():
            raise ValueError(f"Missing voice model for {label}: {model}")
        models[label] = model
    if any(not isinstance(label, str) or label not in models for label in labels):
        raise ValueError("Unknown speaker in cue assignments")
    return [models[label] for label in labels]


def narration_text(words, *, compact_usb=False):
    """Normalize ellipses for TTS only; preserve ordinary dots and subtitles."""
    # Hungarian Piper/eSpeak pronounces both spellings of an ellipsis as
    # three spoken "pont" words. A comma or a single dot are normal pauses.
    words = re.sub(r"[ \t]*\.(?:[ \t]+\.){2,}", "…", words)
    text = re.sub(r"(?:\.{3,}|…)+\s*$", ".", words).strip()
    text = re.sub(r"(?:\.{3,}|…)+\s*", ", ", text)
    if not any(ch.isalnum() for ch in text):
        raise ValueError("Narration cue contains no speakable text")
    return hungarian_pronunciation(text, compact_usb=compact_usb)


def pool_short_cues(items):
    """Share time across touching short turns, bounded by 12 s and 240 characters."""
    groups = []
    for start, end, words in items:
        if groups:
            a, b, previous = groups[-1]
            if (start == b and end - a <= 12000 and min(b - a, end - start) < 3500
                    and len(previous) + len(words) < 240
                    and not marked(previous) and not marked(words)):
                groups[-1] = (a, end, previous + " " + words)
                continue
        groups.append((start, end, words))
    return groups


def change_tempo(data, tempo):
    return sp.check_output([
        "ffmpeg", "-v", "error", "-f", "s16le", "-ar", "48000",
        "-ac", "1", "-i", "-", "-af", f"atempo={tempo:.8f}",
        "-f", "s16le", "-"
    ], input=data)


def _fit_tempo(data, limit, cap, *, retry_allowed):
    """Fit eligible PCM without chaining filters or extending the cue."""
    if len(data) <= limit:
        return data, 1.0
    tempo = min(cap, len(data) / limit * 1.03)
    rendered = change_tempo(data, tempo)
    # atempo can overshoot on short clips. Retry once from untouched PCM.
    if retry_allowed and tempo < cap and len(rendered) > limit and any(rendered):
        retry = change_tempo(data, cap)
        if len(retry) <= limit and any(retry):
            return retry, cap
    return rendered, tempo


def trim_quiet_tail(data, limit, cap):
    """Experimental 48 kHz mono PCM retry. Keep 120 ms after the last active sample."""
    import struct

    excess = len(data) // 2 - math.floor(limit // 2 * cap)
    if not 0 < excess <= 150 * 48:
        return data
    required = excess + 120 * 48
    if len(data) <= required * 2:
        return data
    tail = data[-required * 2:]
    if any(abs(value) > 32 for value, in struct.iter_unpack("<h", tail)):
        return data
    if not any(abs(value) > 32 for value, in struct.iter_unpack("<h", data[:-required * 2])):
        return data
    return data[:-excess * 2]


def narrate(srt, model, dest, tmp, *, protected_srt=None, speaker_manifest=None, max_tempo=1.0,
            compact_hu=False, share_time=False, reuse_voice=False, fallback_report=None, protect_gaps=False,
            explain_fallbacks=False, retry_quiet_tail=False, gap_audio=None, gap_labels=None,
            reviewed_short=None, include_script=False, engine: SpeechEngine = None):
    script = []
    if include_script and not (explain_fallbacks and fallback_report):
        raise ValueError("Script requires a detailed fallback report")
    adaptive = fallback_report is not None
    if adaptive and (protected_srt is not None or speaker_manifest is not None):
        raise ValueError("Adaptive timing requires single voice without protected regions")
    if retry_quiet_tail and not (adaptive and protect_gaps and explain_fallbacks):
        raise ValueError("Quiet tail retry requires protected gaps and a detailed fallback report")
    missed = []
    details = []
    adjustments = []
    if not math.isfinite(max_tempo) or not 1 <= max_tempo <= 2:
        raise ValueError("Maximum narration tempo must be between 1 and 2")
    items = cues(srt.read_text(encoding="utf-8-sig"))
    if protected_srt is not None:
        text = protected_srt.read_text(encoding="utf-8-sig")
        validate_protected(items, cues(text) if text.strip() else [])
    capacity = {}
    protected_labels = []
    if gap_audio is not None or gap_labels is not None:
        if not (gap_audio and gap_labels and adaptive and protect_gaps and explain_fallbacks):
            raise ValueError("Approved timing requires audio, labels, protected gaps and detailed report")
        from .silence_audit import approved_capacity
        labels = read_intervals(gap_labels)
        protected_labels = [row for row in labels if row[2] == "protected"]
        validate_protected(items, protected_labels)
        capacity = approved_capacity(gap_audio, [(a, b) for a, b, _ in items], labels)
    alternatives = {}
    if reviewed_short is not None:
        if not (adaptive and protect_gaps and explain_fallbacks) or gap_audio or retry_quiet_tail:
            raise ValueError("Reviewed alternatives require protected gaps and a detailed report without gap/tail trials")
        allowed = {(a, b) for a, b, _ in items}
        for a, b, text in cues(reviewed_short.read_text(encoding="utf-8-sig")):
            if (a, b) not in allowed:
                raise ValueError("Reviewed alternative must match an original cue exactly")
            alternatives[a, b] = narration_text(text)
    original_items = items
    if share_time and speaker_manifest is None:
        items = pool_short_cues(items)
    models = speaker_models(items, model, speaker_manifest)
    pending = deque(zip(items, models))
    by_start = {start: i for i, (start, _, _) in enumerate(original_items)}
    written = False
    if engine is None:
        engine = PiperEngine(reuse_voice)

    def synthesize(text, path):
        clip.unlink(missing_ok=True)
        data = engine.synthesize(text, path, clip)
        if not isinstance(data, bytes) or len(data) % 2:
            raise ValueError("Invalid 16-bit speech PCM")
        return data

    with tempfile.TemporaryDirectory(dir=tmp) as scratch, wave.open(str(dest), "wb") as out:
        clip = Path(scratch) / "cue.wav"
        out.setparams((1, 2, 48000, 0, "NONE", ""))
        while pending:
            (start, end, words), path = pending.popleft()
            i = by_start[start]
            spoken = narration_text(words)
            selected = spoken
            data = synthesize(spoken, path)
            if not any(data):
                raise ValueError(f"Silent cue {i + 1}")
            full_frames = len(data) // 2
            applied_tempo = 1.0
            shortened = False
            original_start = start
            limit = (end - start) * 96
            early = extra = 0
            if len(data) > limit and (start, end) in capacity:
                before, after = capacity[start, end]
                needed = math.ceil((len(data) - limit) / 96)
                if needed <= before + after:
                    extra = min(after, needed)
                    early = needed - extra
                    start -= early
                    limit += needed * 96
            if compact_hu and len(data) > limit:
                from .narration_compact import compact_hungarian
                candidate = narration_text(
                    compact_hungarian(words),
                    compact_usb=adaptive and protect_gaps and len(data) / limit > max_tempo,
                )
                # Prefer the full translation when gentle acceleration actually fits.
                mild_cap = min(max_tempo, 1.10)
                if (candidate != spoken and adaptive and protect_gaps
                        and len(data) / limit <= mild_cap):
                    mild = min(mild_cap, len(data) / limit * 1.03)
                    fitted = change_tempo(data, mild)
                    if len(fitted) <= limit and any(fitted):
                        data = fitted
                        applied_tempo = mild
                        print(f"Cue {i + 1}: full narration tempo {mild:.2f}x")
                if candidate != spoken and len(data) > limit:
                    alternate = synthesize(candidate, path)
                    if any(alternate) and len(alternate) < len(data):
                        selected = candidate
                        data = alternate
                        shortened = True
                        print(f"Cue {i + 1}: used shorter Hungarian phrasing", flush=True)
            if adaptive and not protect_gaps and len(data) > limit:
                # Take at most 300 ms on either side. Never cross another voice.
                spare = pending[0][0][0] - end if pending else 0
                needed = math.ceil(len(data) / 96) - (end - start)
                extra = min(300, spare, needed)
                floor = max(math.ceil(out.tell() / 48), missed[-1][1] if missed else 0)
                early = min(300, start - floor, needed - extra)
                start -= early
                limit += (early + extra) * 96
            reviewed_frames = None
            removed = 0
            if retry_quiet_tail and original_items[i][1] == end and len(data) > limit:
                candidate_pcm = trim_quiet_tail(data, limit, max_tempo)
                if len(candidate_pcm) < len(data) and any(candidate_pcm):
                    removed = (len(data) - len(candidate_pcm)) // 2
                    data = candidate_pcm
            if len(data) > limit:
                ratio = len(data) / limit
                if ratio > max_tempo and not adaptive:
                    raise ValueError(f"Shorten cue {i + 1} or extend its time window "
                                     f"(required tempo {ratio:.2f}x exceeds {max_tempo:.2f}x)")
                if ratio <= max_tempo:
                    data, tempo = _fit_tempo(data, limit, max_tempo, retry_allowed=adaptive and protect_gaps)
                if not any(data):
                    raise ValueError(f"Silent cue {i + 1}")
                # Try only explicitly reviewed, time-matched text after the normal
                # render failed. Never move a cue or increase the requested cap.
                alternative = alternatives.get((original_start, end))
                if len(data) > limit and alternative and alternative != spoken:
                    retry = synthesize(alternative, path)
                    retry_ratio = len(retry) / limit
                    if any(retry) and retry_ratio <= max_tempo:
                        retry_frames = len(retry) // 2
                        retry, retry_tempo = _fit_tempo(retry, limit, max_tempo, retry_allowed=True)
                        if len(retry) <= limit and any(retry):
                            selected = alternative
                            reviewed_frames = retry_frames
                            data, tempo = retry, retry_tempo
                            shortened = True
                            print(f"Cue {i + 1}: used reviewed alternative", flush=True)
                if len(data) > limit:
                    if not adaptive:
                        raise ValueError(f"Shorten cue {i + 1} or extend its time window")
                    if protect_gaps and original_items[i][1] < end:
                        # Retry only the original touching cues, never another pooled group.
                        stop = i + 1
                        while original_items[stop - 1][1] < end:
                            stop += 1
                        print(f"Retrying cues {i + 1}-{stop} individually", flush=True)
                        pending.extendleft((cue, path) for cue in reversed(original_items[i:stop]))
                        continue
                    if removed:
                        ratio = (len(candidate_pcm) + removed * 2) / limit
                    missed.append((original_start, end))
                    if explain_fallbacks:
                        details.append({
                            "start_ms": original_start, "end_ms": end,
                            "required_tempo": ratio, "max_tempo": max_tempo,
                            "full_frames_48k": full_frames,
                            "reason": "tempo_limit" if ratio > max_tempo else "still_too_long",
                        })
                    print(f"Cue {i+1}: original audio {original_start}-{end} ms ({ratio:.3f}x)", flush=True)
                    continue
                applied_tempo = tempo
                print(f"Cue {i + 1}: narration tempo {tempo:.2f}x")
            gap = start * 48 - out.tell()
            if gap < 0:
                raise ValueError("Narration overlaps the preceding cue")
            while gap:
                count = min(gap, 48000)
                out.writeframesraw(bytes(count * 2))
                gap -= count
            out.writeframesraw(data)
            if include_script:
                script.append({
                    "start_ms": original_start, "end_ms": end, "spoken": selected,
                    "choice": ("reviewed" if reviewed_frames is not None else
                               "compact" if shortened else "full"),
                    "full_frames_48k": full_frames, "output_frames_48k": len(data) // 2,
                    "output_start_ms": start, "tempo": applied_tempo,
                })
            if explain_fallbacks and (shortened or applied_tempo > 1 or removed or (capacity and (early or extra))):
                adjustments.append({
                    "start_ms": original_start, "end_ms": end,
                    "output_start_ms": start, "output_frames_48k": len(data) // 2,
                    "full_frames_48k": full_frames, "tempo": round(applied_tempo, 8),
                    "shortened": shortened,
                })
                if reviewed_frames is not None:
                    adjustments[-1]["reviewed_alternative_frames_48k"] = reviewed_frames
                if capacity and (early or extra):
                    adjustments[-1].update(approved_before_ms=early, approved_after_ms=extra)
                if removed:
                    adjustments[-1]["quiet_tail_frames_removed"] = removed
            written = True
    if protected_labels and written:
        validate_export_protection(srt, dest, protected_labels)
    if adaptive:
        with fallback_report.open("x", encoding="utf-8") as report:
            summary = {"intervals": missed, "details": details, "adjustments": adjustments}
            if include_script:
                summary["script"] = script
            if not written:
                summary["status"] = "no_narration_fits"
            json.dump(summary if explain_fallbacks else missed, report)
        if not written:
            raise ValueError("No narration fits the available time")


def read_intervals(path):
    text = path.read_text(encoding="utf-8-sig")
    return cues(text) if text.strip() else []


def validate_export_protection(speech, voice, protected):
    """Require a compatible mask and silent PCM narration in protected windows."""
    validate_protected(read_intervals(speech), protected)
    with wave.open(str(voice), "rb") as src:
        if src.getsampwidth() != 2 or src.getnchannels() not in (1, 2):
            raise ValueError("Protected export requires 16-bit mono/stereo PCM narration")
        rate = src.getframerate()
        frames = src.getnframes()
        for start, end, _ in protected:
            a = min(frames, start * rate // 1000)
            b = min(frames, (end * rate + 999) // 1000)
            src.setpos(a)
            while a < b:
                count = min(8192, b - a)
                data = src.readframes(count)
                if len(data) != count * src.getnchannels() * 2 or any(data):
                    raise ValueError(f"Narration audio is not silent in protected demonstration "
                                     f"{start / 1000:.3f}–{end / 1000:.3f} s")
                a += count


def preserved_bed(video, speech, destination, tmp, separated=None, *, bed_gain_db=0.0,
                  protected=(), audio_stream_index=None, interview_level=None, narration=None):
    """Decode the original and build a speech-window-aware background."""
    if interview_level is not None and (separated or protected or bed_gain_db or narration is None):
        raise ValueError("Interview mode requires narration and an unseparated, unprotected source")
    track = audio_track(probe(video), audio_stream_index)
    if not track or int(track["channels"]) not in (1, 2):
        raise ValueError("Preservation requires mono or stereo source audio")
    if abs(float(track.get("start_time", 0))) > 0.001:
        raise ValueError("Preservation requires zero-start source audio")
    rate, channels = int(track["sample_rate"]), int(track["channels"])
    original = tmp / "original.wav"
    decode_pcm(video, track, original)
    replacement = None
    if separated:
        replacement = tmp / "separated.wav"
        ff("-i", separated.resolve(), "-map", "0:a:0", "-ar", rate, "-ac", channels,
           "-c:a", "pcm_s16le", replacement)
    speech_items = read_intervals(speech)
    validate_protected(speech_items, protected)
    with wave.open(str(original), "rb") as src:
        if any(b * src.getframerate() > src.getnframes() * 1000 for _, b, _ in protected):
            raise ValueError("Protected demonstration outside original audio duration")
    windows = [(a, b) for a, b, _ in speech_items]
    if interview_level is not None:
        from .interview import interview_bed
        interview_bed(original, destination, narration, windows, interview_level)
    else:
        build_background(original, destination, windows, replacement, bed_gain_db=bed_gain_db)


def language_code(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z]{3}", value):
        raise ValueError("Use a three-letter lowercase ISO 639-2 language code")
    return value


def export(video, voice, dest, bed=None, *, source_language="eng", target_language="hun",
           audio_stream_index=None):
    source_language = language_code(source_language)
    target_language = language_code(target_language)
    from .media_preflight import _probe, stream_durations
    metadata = _probe(video.resolve())
    tracks = metadata["streams"]
    picture = next(
        (
            t
            for t in tracks
            if t["codec_type"] == "video" and not t["disposition"]["attached_pic"]
        ),
        None,
    )
    original = audio_track(tracks, audio_stream_index)
    if not picture or not original:
        raise ValueError("Expected video with original audio")
    # The original audio is copied in full. Its final samples may outlast
    # the last video frame. Use the same timeline for zero-based audio.
    duration, original_duration = stream_durations(metadata, picture, original)
    if abs(float(original.get("start_time", 0))) <= 0.001:
        duration = max(duration, original_duration)
    audio = next((t for t in probe(voice) if t["codec_type"] == "audio"), None)
    if not audio or not 0 < float(audio["duration"]) <= duration + 0.001:
        raise ValueError("Narration must have audio and fit the video")
    extra = ["-i", bed.resolve()] if bed else []
    mix = "[1:a:0]"
    if bed:
        background = next((t for t in probe(bed) if t["codec_type"] == "audio"), None)
        if not background:
            raise ValueError("Background must have audio")
        voice_channels = int(audio["channels"])
        bed_channels = int(background["channels"])
        if voice_channels == 1 and bed_channels == 2:
            # Keep both background channels and center the mono narration.
            mix = "[1:a:0]pan=stereo|c0=c0|c1=c0[voice];[voice][2:a:0]"
        else:
            # amix negotiates its layout from its first input. Prefer the wider
            # input rather than accidentally reducing stereo to mono.
            mix = "[2:a:0][1:a:0]" if bed_channels > voice_channels else "[1:a:0][2:a:0]"
        mix += "amix=inputs=2:duration=longest:normalize=0,"
    # Allow extra headroom for AAC overshoot on near-full-scale solo voice.
    peak_limit = MIX_PEAK_LIMIT if bed else VOICE_PEAK_LIMIT
    mix += f"alimiter=limit={peak_limit}:level=0:latency=1,"
    ff(
        "-i",
        video.resolve(),
        "-i",
        voice.resolve(),
        *extra,
        "-filter_complex",
        mix + f"apad=whole_dur={duration},atrim=duration={duration}[hu]",
        "-map",
        f"0:{picture['index']}",
        "-map",
        f"0:{original['index']}",
        "-map",
        "[hu]",
        "-c",
        "copy",
        "-c:a:1",
        "aac",
        "-b:a:1",
        "192k",
        "-metadata:s:a:0",
        f"language={source_language}",
        "-metadata:s:a:1",
        f"language={target_language}",
        "-disposition:a:0",
        "0",
        "-disposition:a:1",
        "default",
        "-movflags",
        "+faststart",
        dest,
    )
    streams = probe(dest)
    pictures = [t for t in streams if t["codec_type"] == "video"
                and not t.get("disposition", {}).get("attached_pic")]
    audio = [t for t in streams if t["codec_type"] == "audio"]
    if len(pictures) != 1 or [t.get("disposition", {}).get("default") for t in audio] != [0, 1]:
        raise ValueError("Expected one picture and the dubbed track as the only default audio")
    if [t["tags"]["language"] for t in audio] != [source_language, target_language]:
        raise ValueError("Unexpected output tracks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name, args in [
        ("export", ["video", "voice"]),
        ("speak", ["srt", "model"]),
        ("fit-subtitles", ["video", "srt"]),
        ("transcribe", ["video", "model"]),
        ("detect-speech", ["video", "model"]),
        ("separate-background", ["video", "model"]),
        ("dynamic-background", ["video", "voice"]),
    ]:
        p = sub.add_parser(name)
        for arg in args + ["output"]:
            p.add_argument(arg, type=Path)
        if name == "transcribe":
            p.add_argument("--media-end-ms", type=int,
                           help="Bound the recognition audio to this media endpoint")
            p.add_argument("--vad-model", type=Path,
                           help="Experimental: transcribe detected speech windows separately")
            p.add_argument("--audit-report", type=Path,
                           help="Write VAD and recognition coverage as JSON")
        if name in ("export", "fit-subtitles", "transcribe", "detect-speech", "separate-background", "dynamic-background"):
            p.add_argument("--audio-stream-index", type=int,
                           help="Absolute ffprobe stream index for the selected source audio")
        if name == "dynamic-background":
            p.add_argument("--speech-mask", required=True, type=Path)
            p.add_argument("--protected-srt", type=Path)
        if name == "speak":
            p.add_argument("--fallback-report", type=Path,
                           help="Allow bounded timing shifts and list intervals requiring original audio")
            p.add_argument("--include-script", action="store_true")
            p.add_argument("--explain-fallbacks", action="store_true",
                           help="Include reasons and tempo ratios in the fallback report object")
            p.add_argument("--reuse-voice", action="store_true",
                           help="Keep the current Piper voice loaded between cues")
            p.add_argument("--gap-audio", type=Path, help="Aligned original 16-bit PCM WAV")
            p.add_argument("--gap-labels", type=Path, help="Experimental safe/protected SRT for silent gaps")
            p.add_argument("--reviewed-short", type=Path,
                           help="Try approved Hungarian SRT alternatives only for otherwise missed cues")
            p.add_argument("--retry-quiet-tail", action="store_true",
                           help="Experimental: trim up to 150 ms of quiet synthesized tail on overrun")
            p.add_argument("--protect-gaps", action="store_true",
                           help="Keep adaptive narration inside speech windows")
            p.add_argument("--share-time", action="store_true", help="Pool touching short single-voice cues")
            p.add_argument("--compact-hu", action="store_true",
                           help="Try conservative Hungarian phrasing if narration is too long")
            p.add_argument("--max-tempo", type=float, default=1.0,
                           help="Maximum pitch-preserving narration speed (1 to 2; default strict)")
            p.add_argument("--speaker-manifest", type=Path,
                           help="JSON mapping subtitle cues to local Piper voice models")
            p.add_argument("--protected-srt", type=Path,
                           help="Manual demonstration intervals; reject overlapping narration cues")
        if name == "export":
            p.add_argument("--protected-srt", type=Path,
                           help="Require original background and silent narration during demonstrations")
            p.add_argument("--source-language", default="eng", type=str,
                           help="Original audio ISO 639-2 code (default eng)")
            p.add_argument("--target-language", default="hun", type=language_code,
                           help="Dubbed audio ISO 639-2 code (default hun)")
            p.add_argument(
                "--bed", type=Path, help="Optional aligned dialogue-free background"
            )
            p.add_argument("--interview-level", type=float, metavar="GAIN",
                           help="Experimental voice-over with --speech-mask (0.20 to 0.30)")
            p.add_argument("--bed-gain-db", type=float, default=0.0,
                           help="Attenuate separated background inside speech windows (-60 to 0 dB)")
            p.add_argument("--speech-mask", type=Path,
                           help="Reviewed source speech SRT; preserve original outside these intervals")
    a = parser.parse_args()
    suffix = {"fit-subtitles": ".srt", "export": ".mp4", "speak": ".wav", "transcribe": ".srt", "detect-speech": ".srt", "separate-background": ".wav", "dynamic-background": ".wav"}[a.action]
    if a.output.exists() or a.output.suffix.lower() != suffix:
        parser.error("Choose an unused " + suffix + " filename")
    try:
        with tempfile.TemporaryDirectory(dir=a.output.resolve().parent) as folder:
            tmp = Path(folder)
            out = tmp / ("result" + suffix)
            if a.action == "fit-subtitles":
                from .media_preflight import inspect_media, subtitle_end_ms
                media = inspect_media(a.video.resolve(), tmp, a.audio_stream_index, drafts_only=True)
                text, skipped, trimmed = fit_subtitles(
                    a.srt.read_text(encoding="utf-8-sig"), subtitle_end_ms(media))
                out.write_text(text, encoding="utf-8")
                print(f"Empty cues removed: {skipped}; last cue shortened by {trimmed} ms")
            elif a.action == "export":
                if not math.isfinite(a.bed_gain_db) or not -60 <= a.bed_gain_db <= 0:
                    raise ValueError("Background gain must be between -60 and 0 dB")
                if a.bed_gain_db != 0 and (a.bed is None or a.speech_mask is None):
                    raise ValueError("Background gain requires --bed and --speech-mask")
                if a.interview_level is not None:
                    if a.speech_mask is None or a.bed is not None or a.protected_srt is not None:
                        raise ValueError("--interview-level requires --speech-mask without --bed or --protected-srt")
                    if not .20 <= a.interview_level <= .30:
                        raise ValueError("Interview level must be between 0.20 and 0.30")
                protected = []
                if a.protected_srt is not None:
                    if a.speech_mask is None:
                        raise ValueError("Protected export requires --speech-mask")
                    protected = read_intervals(a.protected_srt)
                    validate_export_protection(a.speech_mask, a.voice, protected)
                bed = a.bed
                if a.speech_mask is not None:
                    bed = tmp / "preserved.wav"
                    preserved_bed(a.video, a.speech_mask, bed, tmp, a.bed,
                                  bed_gain_db=a.bed_gain_db, protected=protected,
                                  interview_level=a.interview_level, narration=a.voice,
                                  audio_stream_index=a.audio_stream_index)
                export(a.video, a.voice, out, bed, source_language=a.source_language,
                       target_language=a.target_language,
                       audio_stream_index=a.audio_stream_index)
            elif a.action == "dynamic-background":
                from .interview import interview_bed
                protected = read_intervals(a.protected_srt) if a.protected_srt else []
                if protected:
                    validate_export_protection(a.speech_mask, a.voice, protected)
                track = audio_track(probe(a.video), a.audio_stream_index)
                if not track or int(track["channels"]) not in (1, 2):
                    raise ValueError("Dynamic mixing requires mono or stereo audio")
                if abs(float(track.get("start_time", 0))) > 0.001:
                    raise ValueError("Dynamic mixing requires zero-start source audio")
                original = tmp / "original.wav"
                decode_pcm(a.video, track, original)
                windows = [(a, b) for a, b, _ in read_intervals(a.speech_mask)]
                interview_bed(original, out, a.voice, windows, None, protected=protected)
            elif a.action == "separate-background":
                from .separate_background import load_model, separate_wav
                track = audio_track(probe(a.video), a.audio_stream_index)
                if not track or int(track["channels"]) not in (1, 2):
                    raise ValueError("Separation requires mono or stereo source audio")
                if abs(float(track.get("start_time", 0))) > 0.001:
                    raise ValueError("Separation requires zero-start source audio")
                rate, channels = int(track["sample_rate"]), int(track["channels"])
                original = tmp / "original.wav"
                decode_pcm(a.video, track, original)
                with wave.open(str(original), "rb") as source:
                    frames = source.getnframes()
                model_input = original
                if rate != 44100:
                    model_input = tmp / "model-input.wav"
                    ff("-i", original, "-ar", 44100, "-c:a", "pcm_s16le", model_input)
                model_output = out if rate == 44100 else tmp / "model-output.wav"
                separate_wav(model_input, model_output, load_model(a.model.resolve()))
                if rate != 44100:
                    ff("-i", model_output, "-af", f"aresample={rate},apad=whole_len={frames},atrim=end_sample={frames}",
                       "-c:a", "pcm_s16le", out)
            elif a.action == "speak":
                narrate(a.srt, a.model, out, tmp, protected_srt=a.protected_srt, speaker_manifest=a.speaker_manifest, max_tempo=a.max_tempo, compact_hu=a.compact_hu, share_time=a.share_time, reuse_voice=a.reuse_voice, fallback_report=a.fallback_report, protect_gaps=a.protect_gaps, explain_fallbacks=a.explain_fallbacks, retry_quiet_tail=a.retry_quiet_tail, gap_audio=a.gap_audio, gap_labels=a.gap_labels, reviewed_short=a.reviewed_short, include_script=a.include_script)
            else:
                track = audio_track(probe(a.video), a.audio_stream_index)
                if a.action == "detect-speech" or (a.action == "transcribe" and a.vad_model):
                    if not track or abs(float(track.get("start_time", 0))) > 0.001:
                        raise ValueError("Detection requires zero-start source audio")
                decode_pcm(a.video, track, tmp / "input.wav", rate=16000, channels=1,
                           end_ms=getattr(a, "media_end_ms", None))
                if a.action == "detect-speech":
                    detect(tmp / "input.wav", a.model, out)
                elif a.vad_model:
                    from .window_transcribe import transcribe_windows
                    transcribe_windows(tmp / "input.wav", a.model, a.vad_model, out, tmp,
                                       audit_report=a.audit_report)
                    cues(out.read_text(encoding="utf-8-sig"))
                else:
                    sp.run(
                        [
                            "whisper-cli",
                            "-m",
                            str(a.model.resolve()),
                            "-l",
                            "en",
                            "-osrt",
                            "-of",
                            str(tmp / "result"),
                            "-f",
                            str(tmp / "input.wav"),
                        ],
                        check=True,
                    )
                    text = out.read_text(encoding="utf-8-sig")
                    with wave.open(str(tmp / "input.wav"), "rb") as wav:
                        end_ms = wav.getnframes() * 1000 // wav.getframerate()
                    fitted, _, _ = fit_subtitles(text, end_ms)
                    out.write_text(fitted, encoding="utf-8")
            publish_output(out, a.output)
    except (OSError, ValueError, KeyError, ImportError, RuntimeError, wave.Error, EOFError, sp.CalledProcessError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
