# SPDX-License-Identifier: GPL-3.0-or-later
"""Version metadata shared by the desktop application and native builders."""
import json
from pathlib import Path
import re

DEVELOPMENT_VERSION = "0.1.10-dev"
VERSION_PATTERN = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?")


def version_number(version):
    if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
        raise ValueError("Use a version such as 0.1.0-beta.1")
    number = version.split("-", 1)[0]
    if any(int(part) > 65535 for part in number.split(".")):
        raise ValueError("Native version components must be at most 65535")
    return number


def read_version(path):
    if not path.is_file():
        return DEVELOPMENT_VERSION
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"version"}:
        raise ValueError("Invalid build version metadata")
    version_number(data["version"])
    return data["version"]


VERSION = read_version(Path(__file__).with_name("build_version.json"))
