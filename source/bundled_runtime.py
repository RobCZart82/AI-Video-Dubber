# SPDX-License-Identifier: GPL-3.0-or-later
"""Locate the optional native worker and media tools inside a preview bundle."""

import os
from pathlib import Path
import subprocess

from .local_engine import TOOLS, tool_path


def bundled_engine(folder, model_root, *, windows=None):
    if windows is None:
        windows = os.name == "nt"
    folder, model_root = Path(folder).resolve(), Path(model_root).resolve()
    worker = folder / "worker" / ("avd-worker.exe" if windows else "avd-worker")
    tools = folder / "tools"
    if not worker.is_file() or not os.access(worker, os.X_OK):
        raise ValueError(f"Missing bundled worker: {worker}")
    for name in TOOLS:
        if tool_path([tools], name, windows=windows) is None:
            raise ValueError(f"Missing bundled media tool: {name}")
    return {"python": str(worker), "assets": str(model_root / "assets"),
            "mrx": str(model_root / "mrx"), "bins": [str(tools)]}


def smoke_bundle(folder):
    config = bundled_engine(folder, Path(folder) / "unused-models")
    env = dict(os.environ)
    for key in ("PYTHONPATH", "PYTHONHOME"):
        env.pop(key, None)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    env["PATH"] = os.pathsep.join(config["bins"] + [env.get("PATH", "")])
    commands = [[config["python"], "-m", "source.translation_check", "--help"]]
    for name in TOOLS:
        tool = tool_path(config["bins"], name)
        commands.append([str(tool), "-version" if name in ("ffmpeg", "ffprobe") else "--help"])
    for command in commands:
        subprocess.run(command, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=True, timeout=60)
