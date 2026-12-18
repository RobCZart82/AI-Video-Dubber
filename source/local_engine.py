# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate a trusted local Mac setup without starting any process."""
import json
import os
from pathlib import Path

TOOLS = ("whisper-cli", "whisper-vad-speech-segments", "ffmpeg", "ffprobe")


def tool_path(bins, name, *, windows=None):
    """Find a required tool, including the executable suffix on Windows."""
    if windows is None:
        windows = os.name == "nt"
    candidates = (name, name + ".exe") if windows and not name.lower().endswith(".exe") else (name,)
    for folder in bins:
        for candidate in candidates:
            path = Path(folder) / candidate
            if path.is_file() and os.access(path, os.X_OK):
                return path
    return None


def load_engine(path, *, windows=None):
    if path.name != "local-runtime.json" or path.stat().st_size > 65536:
        raise ValueError("local-runtime.json")
    return validate_engine(json.loads(path.read_text(encoding="utf-8")), windows=windows)


def validate_engine(config, *, windows=None):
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
    for tool in TOOLS:
        if tool_path(bins, tool, windows=windows) is None:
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


def create_engine(path, config):
    """Write a new session connection file after checking the selected paths."""
    path = Path(path)
    if path.name != "local-runtime.json":
        raise ValueError("local-runtime.json")
    validate_engine(config)
    with path.open("x", encoding="utf-8") as out:
        json.dump(config, out, ensure_ascii=False, indent=2)
        out.write("\n")
    return path
