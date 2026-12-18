# SPDX-License-Identifier: GPL-3.0-or-later
"""Stand-in used only to test native preview bundle layout in CI."""
import sys

if __name__ == "__main__":
    sys.exit(0 if sys.argv[1:] in (["--help"], ["-version"]) else 2)
