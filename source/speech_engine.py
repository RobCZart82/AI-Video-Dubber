# SPDX-License-Identifier: GPL-3.0-or-later
"""Job-scoped speech engines. Timing and fallback policy belong to dub."""
from pathlib import Path
import subprocess
from typing import Protocol
import wave


class SpeechEngine(Protocol):
    def synthesize(self, text: str, model: Path, clip: Path) -> bytes:
        """Return mono 48 kHz signed little-endian 16-bit PCM. Clip is scratch space."""
        ...


class PiperEngine:
    def __init__(self, reuse_voice=False):
        self.reuse_voice = reuse_voice
        self.voice = None
        self.active_model = None

    def synthesize(self, text, model, clip):
        model = model.resolve()
        if self.reuse_voice:
            from piper_tts import PiperVoice
            if self.active_model != model:
                self.voice = self.active_model = None
                self.voice = PiperVoice.load(model)
                self.active_model = model
            with wave.open(str(clip), "wb") as stream:
                self.voice.synthesize_wav(text, stream)
        else:
            subprocess.run(["piper", "-m", str(model), "-f", str(clip)],
                           input=(text + "\n").encode(), check=True)
        return subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-i", str(clip),
            "-ac", "1", "-ar", "48000", "-f", "s16le", "-"
        ])
