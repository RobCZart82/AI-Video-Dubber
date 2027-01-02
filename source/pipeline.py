# SPDX-License-Identifier: GPL-3.0-or-later
"""Experimental local English-to-Hungarian automatic dubbing pipeline."""

import argparse
from bisect import bisect_right
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
# Provisional Balanced setting; tune against real listening tests.
BALANCED_BED_GAIN_DB = -6.0


class Cancelled(Exception):
    """Cancellation requested at a safe stage boundary."""


def check_translation_runtime(model, run):
    run([sys.executable, "-m", "source.translation_check", str(model)], check=True, cwd=ROOT)


def fallback_mask(target, missed, mask, progress, *, dynamic=False):
    """Leave original audio untouched for whole turns that could not fit."""
    from .dub import cues
    from .speech_mask import stamp
    # Both timelines are ordered. Never advance past a window that may
    # cover several consecutive cues.
    previous_end = 0
    for start, end in missed:
        if start < previous_end or end <= start:
            raise ValueError("Expected ordered, non-overlapping fallback intervals")
        previous_end = end
    kept = []
    cursor = 0
    for a, b, text in cues(target.read_text(encoding="utf-8-sig")):
        while cursor < len(missed) and missed[cursor][1] <= a:
            cursor += 1
        if cursor < len(missed) and missed[cursor][0] <= a and b <= missed[cursor][1]:
            if not dynamic:
                continue
            # A silent window triggers the sidechain's explicit 100 ms recovery.
            text = "[original]"
        kept.append(f"{len(kept)+1}\n{stamp(a)} --> {stamp(b)}\n{text}\n")
    mask.write_text("\n".join(kept), encoding="utf-8")
    for start, end in missed:
        progress(f"AVD_ORIGINAL {stamp(start)} - {stamp(end)}")


def report_translation_checks(review, progress, *, short=False):
    """Report advisory checks with timestamps for the CLI and Simple Mode."""
    from .speech_mask import stamp

    checks = []
    for item in review["numeric_token_warnings"]:
        detail = {key: item[key] for key in ("source_only", "target_only", "order_mismatch")
                  if key in item}
        checks.append((*item["interval_ms"], "numeric", detail))
    for item in review["language_warnings"]:
        checks.append((*item["interval_ms"], "language", item["flags"]))
    for item in review["pronunciation_candidates"]:
        checks.append((*item["interval_ms"], "pronunciation", item["term"]))
    for start, end, kind, detail in sorted(checks, key=lambda x: (x[0], x[1], x[2])):
        if short:
            detail = {"reviewed_short": detail}
        progress(f"AVD_REVIEW {kind} {stamp(start)} - {stamp(end)} "
                 + json.dumps(detail, sort_keys=True))


def save_review_drafts(folder, source, target, transcription_audit, *, fallback_intervals=None,
                       fallback_details=None, adjustments=None, narration_status=None):
    """Save local drafts in a newly created directory for manual review."""
    from .dub import cues
    from .speech_mask import stamp
    from .translate import group_cues
    from .translation_review import review_files

    report = review_files(source, target, narration_fallbacks=fallback_intervals)
    # The saved SRT pair already contains the private cue text.
    report.pop("narration_fallbacks", None)
    if narration_status is not None:
        report["narration_status"] = narration_status
    if adjustments is not None:
        report["narration_adjustments"] = adjustments
    if fallback_details is not None:
        report["narration_fallback_details"] = fallback_details
    english = source.read_text(encoding="utf-8-sig")
    hungarian = target.read_text(encoding="utf-8-sig")
    grouped = group_cues(cues(english))
    target_cues = cues(hungarian) if hungarian.strip() else []
    report["grouped_source_matches_target"] = ([(a, b) for a, b, _ in grouped] ==
                                               [(a, b) for a, b, _ in target_cues])
    grouped_text = "\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n"
                             for i, (a, b, text) in enumerate(grouped, 1))
    files = {
        "source-en.srt": english,
        "source-en-grouped.srt": grouped_text,
        "target-hu.srt": hungarian,
        "translation-review.json": json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        "transcription-audit.json": transcription_audit.read_text(encoding="utf-8-sig"),
    }
    if fallback_intervals is not None:
        files["narration-fallback.json"] = json.dumps(fallback_intervals, indent=2) + "\n"
    folder.mkdir(mode=0o700)
    for name, content in files.items():
        with (folder / name).open("x", encoding="utf-8") as stream:
            stream.write(content)


def reviewed_subtitles(source_path, target_path, audio_seconds):
    """Check a reviewed pair, including the audio duration when known."""
    from .dub import cues
    from .translation_review import review

    if (source_path is None) != (target_path is None):
        raise ValueError("Provide both reviewed source and target subtitles")
    if source_path is None:
        return None
    source_text = Path(source_path).read_text(encoding="utf-8-sig")
    target_text = Path(target_path).read_text(encoding="utf-8-sig")
    source, target = cues(source_text), cues(target_text)
    if audio_seconds is not None and source[-1][1] > round(audio_seconds * 1000):
        raise ValueError("Reviewed subtitles extend beyond the selected audio or picture. "
                         "Review both tracks with fit-subtitles.")
    timing = review(source, target)
    if timing["uncovered_source_ms"] or timing["target_outside_source_ms"]:
        raise ValueError("Reviewed translation must cover exactly the reviewed speech intervals")
    return source_text, target_text


def short_subtitles(path, reviewed, pair):
    """Snapshot optional alternatives against exact reviewed target boundaries."""
    if path is None:
        return None
    if reviewed is None:
        raise ValueError("Short alternatives require a reviewed subtitle pair")
    from .dub import cues
    path = Path(path)
    if path.suffix.lower() != ".srt" or not path.is_file():
        raise ValueError("Choose an existing short SRT file")
    if any(path.samefile(item) for item in pair):
        raise ValueError("Choose a separate SRT for short alternatives")
    text = path.read_text(encoding="utf-8-sig")
    allowed = {(a, b) for a, b, _ in cues(reviewed[1])}
    if not text.strip() or any((a, b) not in allowed for a, b, _ in cues(text)):
        raise ValueError("Each short alternative must match a Hungarian cue exactly")
    return text


def check_short(source, target, short_text, progress):
    from .dub import cues
    from .translation_review import review

    replacements = {(a, b): text for a, b, text in cues(short_text)}
    from .numeric_text import numbers
    from .speech_mask import stamp
    from .translation_review import numeric_warnings

    combined = []
    for a, b, text in cues(target):
        short = replacements.get((a, b), text)
        combined.append((a, b, short))
        if short != text and (numeric_warnings([(a, b, text)], [(a, b, short)])
                              or list(numbers(text)) != list(numbers(short))):
            progress(f"AVD_REVIEW numeric {stamp(a)} - {stamp(b)} "
                     + json.dumps({"reviewed_short": "check_numbers_against_full_translation"}))
    checks = review(cues(source), combined)
    # cues() guarantees sorted, non-overlapping half-open intervals.
    windows = list(replacements)
    ends = [end for _, end in windows]

    def overlaps(start, end):
        index = bisect_right(ends, start)
        return index < len(windows) and windows[index][0] < end

    for key in ("numeric_token_warnings", "language_warnings", "pronunciation_candidates"):
        checks[key] = [item for item in checks[key] if overlaps(*item["interval_ms"])]
    report_translation_checks(checks, progress, short=True)


def save_script(path, fallback, source, target):
    from .dub import cues

    english, hungarian = cues(source), cues(target)
    rows = []
    positions = {"source": 0, "translation": 0}
    events = [*fallback["script"], *fallback["details"]]
    for row in sorted(events, key=lambda event: event["start_ms"]):
        start, end = row["start_ms"], row["end_ms"]
        entry = {"choice": "original_audio", "spoken": None, **row}
        for key, items in (("source", english), ("translation", hungarian)):
            # Keep spanning cues available to subsequent narration events.
            i = positions[key]
            while i < len(items) and items[i][1] <= start:
                i += 1
            positions[key] = i
            parts = []
            while i < len(items) and items[i][0] < end:
                parts.append(items[i][2])
                i += 1
            entry[key] = " ".join(parts)
        rows.append(entry)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(rows, stream, ensure_ascii=False, indent=2)


def protected_demonstrations(path, audio_seconds):
    """Load manually marked demonstration intervals before starting a job."""
    if path is None:
        return None
    from .dub import cues

    text = Path(path).read_text(encoding="utf-8-sig")
    intervals = cues(text) if text.strip() else []
    if intervals and intervals[-1][1] > round(audio_seconds * 1000):
        raise ValueError("Protected demonstrations extend beyond the selected audio")
    return text, intervals


def check_demonstration_overlap(source, target, protected):
    """Require both subtitle tracks to leave the marked demonstrations free."""
    from .dub import read_intervals, validate_protected

    for label, path in (("Source", source), ("Translation", target)):
        intervals = read_intervals(path)
        try:
            validate_protected(intervals, protected)
        except ValueError as exc:
            raise ValueError(f"{label} overlaps a protected demonstration. "
                             "Review the subtitle timings before continuing. " + str(exc)) from exc


def reviewed_voice_models(manifest, reviewed, default_voice):
    """Resolve the voices for an explicitly reviewed, cue-aligned multi-voice job."""
    if manifest is None:
        return [], None
    if reviewed is None:
        raise ValueError("A speaker manifest requires reviewed source and target subtitles")
    from .dub import cues, speaker_models

    source, target = map(cues, reviewed)
    if [(a, b) for a, b, _ in source] != [(a, b) for a, b, _ in target]:
        raise ValueError("Speaker assignments require identical source and target cue timings")
    models = speaker_models(target, default_voice, Path(manifest))
    files = []
    # Resolve relative model names once, before the manifest can change.
    labels = [str(model) for model in models]
    snapshot = json.dumps({"speakers": {name: name for name in labels}, "cues": labels})
    for model in dict.fromkeys(models):
        config = model.with_suffix(".onnx.json")
        if model.suffix.lower() != ".onnx" or not config.is_file():
            raise ValueError(f"Missing Piper model configuration: {config}")
        files.extend((model, config))
    return files, snapshot


def run_pipeline(video, assets, mrx, output, *, progress=print, run=subprocess.run,
                 cancelled=lambda: False, resume=False, audio_stream_index=None, separated_background=False,
                 reviewed_source=None, reviewed_target=None, protected_srt=None,
                 reviewed_short=None, narration_report=None, speaker_manifest=None, prepare_review_dir=None, save_review_dir=None):
    video, assets, mrx, output = (Path(p).resolve() for p in (video, assets, mrx, output))
    if output.suffix.lower() != ".mp4" or output.exists():
        raise ValueError("Choose a new MP4 output filename")
    if narration_report is not None:
        narration_report = Path(narration_report)
        if (speaker_manifest or prepare_review_dir or narration_report.suffix.lower() != ".json"
                or narration_report.exists() or narration_report.is_symlink() or not narration_report.parent.is_dir()):
            raise ValueError("Choose a new JSON report for single-voice dubbing")
    if reviewed_short is not None and speaker_manifest is not None:
        raise ValueError("Short alternatives require single-voice narration")
    review_dir = Path(prepare_review_dir).absolute() if prepare_review_dir is not None else None
    if review_dir is not None:
        if any(value is not None for value in (reviewed_source, reviewed_target, protected_srt, speaker_manifest)):
            raise ValueError("Draft preparation cannot use reviewed subtitles or protection settings")
        if (review_dir.exists() or review_dir.is_symlink() or not review_dir.parent.is_dir()
                or review_dir.resolve() == output):
            raise ValueError("Choose a new review directory in an existing folder")
    saved_review = Path(save_review_dir).absolute() if save_review_dir is not None else None
    if saved_review is not None:
        if any(value is not None for value in (review_dir, reviewed_source, reviewed_target, speaker_manifest)):
            raise ValueError("Saving generated review files requires automatic subtitles")
        if (saved_review.exists() or saved_review.is_symlink() or not saved_review.parent.is_dir()
                or saved_review.resolve() == output):
            raise ValueError("Choose a new review directory in an existing folder")
    from .media_preflight import inspect_media, source_language, subtitle_end_ms
    media = (inspect_media(video, output.parent, audio_stream_index, drafts_only=True)
             if review_dir is not None else inspect_media(video, output.parent, audio_stream_index))
    reviewed = reviewed_subtitles(reviewed_source, reviewed_target, subtitle_end_ms(media) / 1000)
    short_text = short_subtitles(reviewed_short, reviewed, (reviewed_source, reviewed_target))
    protection = protected_demonstrations(protected_srt, media["audio_duration_seconds"])
    audio_stream_index = media["audio_stream_index"]
    tracks = media["audio_tracks"]
    selected = next(track for track in tracks if track["index"] == audio_stream_index)
    language = source_language(selected["language"])
    if language != "eng":
        progress("Warning: selected source audio is not tagged as English")
    progress(f"Input checked: {media['duration_seconds'] / 60:.1f} min, "
             f"{media['audio_channels']} audio channel(s); "
             f"estimated free-space need about {media['estimated_bytes'] / 1_000_000_000:.1f} GB")
    whisper = assets / "whisper/ggml-base.en.bin"
    vad = assets / "vad/ggml-silero-v5.1.2.bin"
    opus = assets / "opus"
    voice = assets / "imre/hu_HU-imre-medium.onnx"
    voice_files, assignment = reviewed_voice_models(speaker_manifest, reviewed, voice)
    model_files = []
    if review_dir is None:
        if separated_background:
            model_files.extend((mrx / "mrx.py", mrx / "checkpoints/default_mrx_pre_trained_weights.pth"))
        model_files.extend(voice_files if speaker_manifest is not None
                           else (voice, voice.with_suffix(".onnx.json")))
    if reviewed is None:
        model_files.extend((whisper, vad))
    for path in model_files:
        if not path.is_file():
            raise ValueError(f"Missing local model or configuration: {path}")
    if reviewed is None and not opus.is_dir():
        raise ValueError(f"Missing local translation model: {opus}")
    if reviewed is None:
        if cancelled():
            raise Cancelled("Cancelled before translation check")
        progress("Checking local translation runtime")
        check_translation_runtime(opus, run)
    cache = None
    if resume:
        from .checkpoints import Checkpoints, runtime_fingerprint
        progress("Checking local checkpoints")
        subtitle_inputs = [] if reviewed else sorted(p for p in opus.rglob("*") if p.is_file())
        # Hash the validated snapshots, even if an editor saves new files during preflight.
        snapshots = (reviewed, short_text, assignment, protection[0] if protection else None)
        subtitle_key = hashlib.sha256(json.dumps(snapshots).encode("utf-8")).hexdigest()
        cache = Checkpoints(output, [
            video, *model_files, *subtitle_inputs,
            *sorted(Path(__file__).parent.glob("*.py")),
        ], namespace=(f"separate-{int(separated_background)}-audio-stream-{audio_stream_index}-"
                      f"runtime-{runtime_fingerprint()}-subtitles-{subtitle_key}-script-{int(narration_report is not None)}"))
    with tempfile.TemporaryDirectory(prefix="avd-", dir=output.parent) as folder:
        tmp = Path(folder)
        if media.get("common_start"):
            from .dub import ff
            progress("Aligning common MP4 start without re-encoding")
            aligned = tmp / "aligned.mp4"
            ff("-copyts", "-itsoffset", -media["common_start"], "-i", video,
               "-map", f"0:{media['picture_index']}", "-map", f"0:{audio_stream_index}",
               "-c", "copy", aligned)
            checked = inspect_media(aligned, output.parent, 1, drafts_only=review_dir is not None)
            if checked["common_start"] or checked["video_start_seconds"] > 0.001:
                raise ValueError("Could not align the common MP4 start")
            # Reuse the validated in-memory inputs, even if the files have changed.
            if reviewed or protection:
                from .dub import cues
                end_ms = round(checked["audio_duration_seconds"] * 1000)
                if reviewed and cues(reviewed[0])[-1][1] > subtitle_end_ms(checked):
                    raise ValueError("Reviewed subtitles extend beyond the aligned audio or picture")
                if protection and protection[1] and protection[1][-1][1] > end_ms:
                    raise ValueError("Protected demonstrations extend beyond the aligned audio")
            media = checked
            video = aligned
            audio_stream_index = checked["audio_stream_index"]
        source, target = tmp / "source.srt", tmp / "target.srt"
        narration, bed = tmp / "voice.wav", tmp / "bed.wav"
        report = tmp / "fallback.json"
        transcription_audit = tmp / "transcription-audit.json"
        transcription_cache = tmp / "transcription-cache.json"
        protected = tmp / "protected.srt"
        if protection is not None:
            protected.write_text(protection[0], encoding="utf-8")

        def emit_coverage(stage, *, restored=False):
            if stage == 1:
                if not transcription_audit.is_file():
                    return
                audit = json.loads(transcription_audit.read_text(encoding="utf-8"))
                detected = audit["detected_duration_ms"]
                recognized = audit["recognized_duration_ms"]
                percent = round(100 * recognized / detected, 1) if detected else 0.0
                progress(f"AVD_COVERAGE recognized {recognized}/{detected} ms ({percent}%)")
                if restored:
                    from .window_transcribe import missed_messages
                    for window in audit["windows"]:
                        for message in missed_messages(window):
                            progress(message)
            elif stage == 2:
                from .translation_review import review_files
                try:
                    timing = review_files(source, target)
                except (OSError, ValueError):
                    return
                translated = timing["source_ms"] - timing["uncovered_source_ms"]
                source_duration = timing["source_ms"]
                percent = round(100 * translated / source_duration, 1) if source_duration else 0.0
                progress(f"AVD_COVERAGE translated {translated}/{source_duration} ms ({percent}%)")
                report_translation_checks(timing, progress)
                if short_text is not None:
                    check_short(*reviewed, short_text, progress)

        narration_options = ("--fallback-report", report, "--reuse-voice", "--share-time",
                             "--protect-gaps", "--max-tempo", "1.25", "--compact-hu")
        if short_text is not None:
            short_path = tmp / "reviewed-short.srt"
            short_path.write_text(short_text, encoding="utf-8")
            narration_options += ("--reviewed-short", short_path)
        if narration_report is not None:
            narration_options += ("--include-script",)
        if saved_review is not None or resume or short_text is not None or narration_report is not None:
            narration_options += ("--explain-fallbacks",)
        if speaker_manifest is not None:
            frozen_manifest = tmp / "speakers.json"
            frozen_manifest.write_text(assignment, encoding="utf-8")
            narration_options = ("--speaker-manifest", frozen_manifest,
                                 "--reuse-voice", "--max-tempo", "1.25", "--compact-hu")
        steps = [
            ("Transcribing speech", "source.dub", "transcribe", video, whisper, source,
             "--media-end-ms", str(subtitle_end_ms(media)),
             "--audio-stream-index", str(audio_stream_index), "--vad-model", vad,
             "--audit-report", transcription_audit),
            ("Translating speech", "source.translate", source, opus, target, "--group-cues", "--technical-glossary"),
            ("Checking translation timing", "source.translation_review", source, target, "--strict-timing"),
            ("Generating narration", "source.dub", "speak", target, voice, narration,
             *narration_options),
        ]
        selection = ("--audio-stream-index", str(audio_stream_index))
        if separated_background:
            background = ("Separating background", "source.dub", "separate-background",
                          video, mrx, bed, *selection)
            options = ("--speech-mask", source, "--bed", bed,
                       "--bed-gain-db", str(BALANCED_BED_GAIN_DB))
        else:
            background = ("Mixing original audio", "source.dub", "dynamic-background",
                          video, narration, bed, "--speech-mask", source, *selection)
            options = ("--bed", bed)
        steps.extend([background, ("Exporting video", "source.dub", "export", video,
                                   narration, output, "--source-language", language,
                                   *options, *selection)])
        mask_step = -1 if separated_background else -2
        if protection is not None:
            steps[mask_step] += ("--protected-srt", protected)
        if review_dir is not None:
            steps = steps[:2]
        def apply_narration_report():
            """Replay the same mask, diagnostics and review files for fresh and cached audio."""
            if report.exists():
                fallback = json.loads(report.read_text(encoding="utf-8"))
                if cache and not isinstance(fallback, dict):
                    raise ValueError("Missing detailed narration report")
                missed = fallback["intervals"] if isinstance(fallback, dict) else fallback
                details = fallback["details"] if isinstance(fallback, dict) else None
                if missed:
                    mask = tmp / "remaining.srt"
                    fallback_mask(target, missed, mask, progress, dynamic=not separated_background)
                    from .dub import cues
                    retained_ms = sum(b - a for a, b in missed)
                    subtitle_ms = sum(b - a for a, b, _ in cues(target.read_text(encoding="utf-8-sig")))
                    progress(f"AVD_RETAINED_MS {retained_ms}/{subtitle_ms}")
                    # Dynamic mixing needs silent turns. Separated export
                    # needs only the turns with replacement narration.
                    for step_index in (-2, -1):
                        steps[step_index] = tuple(mask if arg == source else arg
                                                  for arg in steps[step_index])
                if saved_review is not None:
                    save_review_drafts(saved_review, source, target, transcription_audit,
                                       fallback_intervals=missed, fallback_details=details,
                                       adjustments=fallback.get("adjustments") if isinstance(fallback, dict) else None)
                    progress("AVD_REVIEW_SAVED")
                    progress(f"Review files saved: {saved_review}")
            elif cache or saved_review is not None or narration_report is not None:
                raise ValueError("Narration did not provide a fallback report")

        for i, (label, script, *args) in enumerate(steps, 1):
            if cancelled():
                raise Cancelled("Cancelled before next stage")
            progress(f"AVD_STAGE {i}/{len(steps)}")
            if i == 4 and protection is not None:
                check_demonstration_overlap(source, target, protection[1])
            if reviewed is not None and i in (1, 2):
                label = "Using reviewed source" if i == 1 else "Using reviewed translation"
                progress(f"{i}/{len(steps)} {label}")
                (source if i == 1 else target).write_text(reviewed[i - 1], encoding="utf-8")
                if i == 2:
                    emit_coverage(i)
                continue
            progress(f"{i}/{len(steps)} {label}")
            artifact = {1: transcription_cache, 2: target, 4: narration, 5: bed}.get(i)
            paired = i == 4 and speaker_manifest is None
            if cache and paired:
                restored = cache.restore_pair(narration, report)
            else:
                restored = bool(cache and artifact and cache.restore(artifact))
            if restored:
                if i == 1:
                    saved = json.loads(transcription_cache.read_text(encoding="utf-8"))
                    source.write_text(saved["transcript"], encoding="utf-8")
                    transcription_audit.write_text(json.dumps(saved["audit"]), encoding="utf-8")
                if i in (1, 2):
                    emit_coverage(i, restored=(i == 1))
                if paired:
                    apply_narration_report()
                progress(f"Reused {artifact.name}")
                continue
            try:
                run([sys.executable, "-m", script, *map(str, args)], check=True, cwd=ROOT)
            except subprocess.CalledProcessError:
                if i == 4 and saved_review is not None and report.is_file():
                    try:
                        failed = json.loads(report.read_text(encoding="utf-8"))
                        if isinstance(failed, dict) and failed.get("status") == "no_narration_fits":
                            save_review_drafts(saved_review, source, target, transcription_audit,
                                               fallback_intervals=failed["intervals"],
                                               fallback_details=failed["details"], adjustments=[],
                                               narration_status=failed["status"])
                            progress("AVD_REVIEW_SAVED")
                            progress(f"No narration fits. Review files saved: {saved_review}")
                    except (OSError, ValueError, KeyError) as exc:
                        progress(f"Could not save narration diagnostics: {exc}")
                raise
            if i == 1 and transcription_audit.is_file():
                audit = json.loads(transcription_audit.read_text(encoding="utf-8"))
                transcription_cache.write_text(json.dumps({
                    "transcript": source.read_text(encoding="utf-8"), "audit": audit,
                }, ensure_ascii=False), encoding="utf-8")
            if i in (1, 2):
                emit_coverage(i)
            if paired:
                apply_narration_report()
            if cache and artifact:
                if paired:
                    cache.save_pair(narration, report)
                else:
                    cache.save(artifact)
        if narration_report is not None:
            # The MP4 has already been published. Keep private text in the chosen folder.
            try:
                payload = json.loads(report.read_text(encoding="utf-8"))
                texts = source.read_text(encoding="utf-8"), target.read_text(encoding="utf-8")
                try:
                    save_script(narration_report, payload, *texts)
                except FileExistsError:
                    recovered = narration_report.with_suffix(".recovered.json")
                    save_script(recovered, payload, *texts)
                    progress("AVD_REPORT_RECOVERED")
                    progress(f"Narration report saved as {recovered}")
            except OSError as exc:
                progress("AVD_REPORT_FAILED")
                progress(f"Video exported. Could not save narration report: {exc}")
        if review_dir is not None:
            save_review_drafts(review_dir, source, target, transcription_audit)
            progress(f"Review drafts prepared: {review_dir}")
    if cache:
        try:
            cache.cleanup()
        except OSError as exc:
            progress(f"Checkpoint cleanup failed: {exc}")
    progress("Finished")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("video", "assets", "mrx", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--separated-background", action="store_true",
                        help="Use legacy MRX separation instead of dynamic mixing (10–15%% original level, 12.5%% at equal RMS)")
    parser.add_argument("--cancel-file", type=Path, help="Stop before next stage if this file exists")
    parser.add_argument("--resume", action="store_true", help="Keep and reuse verified stage outputs")
    parser.add_argument("--audio-stream-index", type=int,
                        help="Absolute ffprobe stream index selected for source audio")
    parser.add_argument("--reviewed-source", type=Path,
                        help="Reviewed English speech intervals and text in SRT format")
    parser.add_argument("--reviewed-target", type=Path,
                        help="Reviewed Hungarian translation matching the source intervals")
    parser.add_argument("--reviewed-short", type=Path,
                        help="Optional shorter Hungarian SRT matching reviewed target cues")
    parser.add_argument("--protected-srt", type=Path,
                        help="Manually marked demonstration intervals to keep free of narration")
    parser.add_argument("--speaker-manifest", type=Path,
                        help="Reviewed cue-to-voice assignments for aligned reviewed subtitles")
    parser.add_argument("--prepare-review-dir", type=Path,
                        help="Save local subtitle drafts and reports in a new directory, then stop")
    parser.add_argument("--narration-report", type=Path, help="New local JSON containing spoken text")
    parser.add_argument("--save-review-dir", type=Path,
                        help="Save generated subtitles and fallback intervals during automatic dubbing")
    args = parser.parse_args()
    try:
        run_pipeline(args.video, args.assets, args.mrx, args.output,
                     resume=args.resume, separated_background=args.separated_background, progress=lambda message: print(message, flush=True),
                     cancelled=lambda: args.cancel_file is not None and args.cancel_file.exists(),
                     audio_stream_index=args.audio_stream_index,
                     reviewed_source=args.reviewed_source, reviewed_target=args.reviewed_target,
                     reviewed_short=args.reviewed_short, narration_report=args.narration_report, protected_srt=args.protected_srt, speaker_manifest=args.speaker_manifest,
                     prepare_review_dir=args.prepare_review_dir, save_review_dir=args.save_review_dir)
    except Cancelled:
        parser.exit(3, "Cancelled before next stage\n")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Automatic dubbing stopped: {exc}\n")


if __name__ == "__main__":
    main()
