# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate a trusted local Mac setup without starting any process."""
import json
import os
from pathlib import Path


def load_engine(path):
    if path.name != "local-runtime.json" or path.stat().st_size > 65536:
        raise ValueError("local-runtime.json")
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or set(config) != {"python", "assets", "mrx", "bins"}:
        raise ValueError("python, assets, mrx, bins")
    bins = config["bins"]
    if not isinstance(bins, list) or not bins:
        raise ValueError("bins")
    for value in [config["python"], config["assets"], config["mrx"], *bins]:
        if not isinstance(value, str) or not Path(value).is_absolute() or "\0" in value:
            raise ValueError("absolute paths")
    python = Path(config["python"])
    if not python.is_file() or not os.access(python, os.X_OK):
        raise ValueError(str(python))
    for folder in bins:
        if os.pathsep in folder or not Path(folder).is_dir():
            raise ValueError(folder)
    for tool in ("whisper-cli", "whisper-vad-speech-segments", "ffmpeg", "ffprobe"):
        if not any((Path(b) / tool).is_file() and os.access(Path(b) / tool, os.X_OK) for b in bins):
            raise ValueError(tool)
    assets = Path(config["assets"])
    for base, names in (
        (assets, ("whisper/ggml-base.en.bin", "vad/ggml-silero-v5.1.2.bin",
                  "imre/hu_HU-imre-medium.onnx", "imre/hu_HU-imre-medium.onnx.json",
                  "opus/config.json", "opus/pytorch_model.bin", "opus/source.spm",
                  "opus/target.spm", "opus/vocab.json")),
        (Path(config["mrx"]), ("mrx.py", "checkpoints/default_mrx_pre_trained_weights.pth")),
    ):
        for name in names:
            if not (base / name).is_file() or not (base / name).stat().st_size:
                raise ValueError(name)
    return config
