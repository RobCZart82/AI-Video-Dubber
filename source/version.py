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


def candidate_version(version):
    number = version_number(version)
    if "-" in version and version.split("-", 1)[1].split(".", 1)[0].lower() == "dev":
        raise ValueError("A candidate needs a non-development version")
    return number


def read_build_info(path):
    if not path.is_file():
        return {"version": DEVELOPMENT_VERSION, "candidate": False}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) not in ({"version"}, {"version", "candidate"}):
        raise ValueError("Invalid build version metadata")
    version_number(data["version"])
    if not isinstance(data.get("candidate", False), bool):
        raise ValueError("Invalid build variant")
    if data.get("candidate", False):
        candidate_version(data["version"])
    return {"version": data["version"], "candidate": data.get("candidate", False)}


def read_version(path):
    return read_build_info(path)["version"]


BUILD_INFO = read_build_info(Path(__file__).with_name("build_version.json"))
VERSION = BUILD_INFO["version"]
CANDIDATE = BUILD_INFO["candidate"]
