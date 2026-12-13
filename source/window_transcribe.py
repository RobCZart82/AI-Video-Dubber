# SPDX-License-Identifier: GPL-3.0-or-later
"""Experimental transcription constrained to detected speech windows."""
import re
import subprocess
import wave
from pathlib import Path

from .speech_mask import detect, stamp


def transcribe_windows(wav, model, vad_model, destination, tmp):
    """Recognize each VAD window separately; never extend its time boundaries."""
    windows = detect(wav, vad_model, tmp / "vad.srt")
    if not windows:
        raise ValueError("No speech detected")
    from .dub import cues
    result = []
    accepted = 0
    with wave.open(str(wav), "rb") as source:
        for i, (start, end) in enumerate(windows, 1):
            clip = tmp / "speech-window.wav"
            prefix = tmp / "speech-window"
            timed = end - start > 12000
            options = ["-osrt", "-ml", "180", "-sow"] if timed else ["-nt", "-otxt"]
            text_path = prefix.with_suffix(".srt" if timed else ".txt")
            if text_path.exists():
                text_path.unlink()
            with wave.open(str(clip), "wb") as audio:
                audio.setparams(source.getparams())
                source.setpos(start * 16)
                audio.writeframes(source.readframes((end - start) * 16))
            subprocess.run(["whisper-cli", "-m", str(Path(model).resolve()),
                            "-l", "en", *options, "-of", str(prefix),
                            "-f", str(clip)], check=True)
            raw = text_path.read_text(encoding="utf-8-sig").strip()
            try:
                parts = cues(raw) if timed and raw else [(0, end - start, raw)]
            except ValueError:
                # A word split can create a zero-duration final Whisper segment.
                # Re-recognize this window without word splitting, keeping the VAD bounds.
                print(f"Invalid timestamps in window {i}, retrying as one unit", flush=True)
                retry = prefix.with_suffix(".txt")
                retry.unlink(missing_ok=True)
                subprocess.run(["whisper-cli", "-m", str(Path(model).resolve()),
                                "-l", "en", "-nt", "-otxt", "-of", str(prefix),
                                "-f", str(clip)], check=True)
                parts = [(0, end - start, retry.read_text(encoding="utf-8-sig").strip())]
            before = len(result)
            for a, b, words in parts:
                text = " ".join(words.split())
                if not text or re.fullmatch(r"(?:\[[^\]]*\]|\([^)]*\)|[♪♫\s]+)[.!?]*", text):
                    continue
                if start + a >= end:
                    raise ValueError(f"Whisper cue outside speech window {i}")
                result.append((start + a, min(end, start + b), text))
            if len(result) > before:
                accepted += 1
            else:
                print(f"Speech window {i}: no transcribed words; omitted", flush=True)
    if not result:
        raise ValueError("No transcribed speech in detected windows")
    content = "\n\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{t}"
                             for i, (a, b, t) in enumerate(result, 1))
    destination.write_text(content + "\n", encoding="utf-8")
    print(f"Transcribed {accepted} of {len(windows)} detected windows", flush=True)
