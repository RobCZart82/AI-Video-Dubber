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
    result = []
    with wave.open(str(wav), "rb") as source:
        for i, (start, end) in enumerate(windows, 1):
            clip = tmp / "speech-window.wav"
            prefix = tmp / "speech-window"
            text_path = prefix.with_suffix(".txt")
            if text_path.exists():
                text_path.unlink()
            with wave.open(str(clip), "wb") as audio:
                audio.setparams(source.getparams())
                source.setpos(start * 16)
                audio.writeframes(source.readframes((end - start) * 16))
            subprocess.run(["whisper-cli", "-m", str(Path(model).resolve()),
                            "-l", "en", "-nt", "-otxt", "-of", str(prefix),
                            "-f", str(clip)], check=True)
            text = " ".join(text_path.read_text(encoding="utf-8-sig").split())
            # Explicit non-speech markers only. Do not remove mixed speech/music.
            if not text or re.fullmatch(r"(?:\[[^\]]*\]|\([^)]*\)|[♪♫\s]+)[.!?]*", text):
                print(f"Speech window {i}: no transcribed words; omitted", flush=True)
                continue
            result.append((start, end, text))
    if not result:
        raise ValueError("No transcribed speech in detected windows")
    content = "\n\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{t}"
                             for i, (a, b, t) in enumerate(result, 1))
    destination.write_text(content + "\n", encoding="utf-8")
    print(f"Transcribed {len(result)} of {len(windows)} detected windows", flush=True)
