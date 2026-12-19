# SPDX-License-Identifier: GPL-3.0-or-later
"""Experimental offline MRX separation using a separately acquired pinned model."""
import hashlib
import importlib.util
import wave
from pathlib import Path

from .audio_preserve import read_pcm16

SOURCE_SHA = "c6cd543c73c0cf0f8b55628dd3966aa0474ebb00d39d4ff3784c7f4e51b1aa1c"
WEIGHTS_SHA = "9cecc071c9e58afda34d1a98609a1540f61320e718bafecc4c9c1c5e3ed20a0c"
RATE = 44100


def verify(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Unverified MRX file: {path}")


def load_model(folder):
    source = folder / "mrx.py"
    weights = folder / "checkpoints/default_mrx_pre_trained_weights.pth"
    verify(source, SOURCE_SHA)
    verify(weights, WEIGHTS_SHA)
    import torch

    torch.set_num_threads(min(4, torch.get_num_threads()))
    spec = importlib.util.spec_from_file_location("avd_pinned_mrx", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    model = module.MRX().eval()
    model.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
    return model


def chunk_ranges(frames, block, context):
    if frames < 1 or block < 1 or context < 0:
        raise ValueError("Invalid separation dimensions")
    for start in range(0, frames, block):
        end = min(start + block, frames)
        yield start, end, max(0, start - context), min(frames, end + context)


def separate_wav(source, destination, model, block_seconds=8, context_seconds=1):
    """Stereo/mono 44.1 kHz PCM -> aligned music + effects, bounded windows.

    Context is discarded on each side; no global normalization or residual
    redistribution (the residual could contain original speech).
    """
    import numpy as np
    import torch

    with wave.open(str(source), "rb") as src:
        channels, frames = src.getnchannels(), src.getnframes()
        if src.getframerate() != RATE or src.getsampwidth() != 2 or channels not in (1, 2):
            raise ValueError("MRX requires 44.1 kHz mono/stereo 16-bit PCM")
        with wave.open(str(destination), "wb") as dst:
            dst.setparams(src.getparams())
            with torch.inference_mode():
                for start, end, left, right in chunk_ranges(frames, block_seconds * RATE, context_seconds * RATE):
                    src.setpos(left)
                    data = np.frombuffer(read_pcm16(src, right - left), dtype="<i2")
                    x = torch.from_numpy(data.reshape(-1, channels).T.astype(np.float32) / 32768)
                    # Largest STFT requires more than half its window.
                    if x.shape[-1] < 8192:
                        x = torch.nn.functional.pad(x, (0, 8192-x.shape[-1]))
                    y = model(x)
                    if y.shape != (3, channels, x.shape[-1]) or not torch.isfinite(y).all():
                        raise ValueError("Invalid MRX output")
                    bg = (y[0] + y[2])[:, start-left:end-left].T.numpy()
                    dst.writeframesraw(np.clip(np.rint(bg * 32768), -32768, 32767).astype("<i2").tobytes())
                    print(f"Separated {end / RATE:.1f} / {frames / RATE:.1f} s", flush=True)
