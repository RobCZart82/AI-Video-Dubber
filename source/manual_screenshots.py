# SPDX-License-Identifier: GPL-3.0-or-later
"""Capture the clean Simple Mode window for the user manuals."""
import argparse
from pathlib import Path
import tempfile

from .simple import QApplication, QSettings, SimpleWindow

ROOT = Path(__file__).resolve().parents[1]


def capture(output):
    app = QApplication.instance() or QApplication([])
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        for language in ("en", "hu"):
            settings = QSettings(str(Path(folder) / (language + ".ini")), QSettings.Format.IniFormat)
            settings.setValue("language", language)
            window = SimpleWindow(settings)
            window.show()
            app.processEvents()
            image = window.grab()
            if not image.save(str(output / ("simple-" + language + ".png")), "PNG"):
                raise OSError("Could not save the window screenshot")
            window.close()
            app.processEvents()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/user/images")
    args = parser.parse_args()
    capture(args.output)


if __name__ == "__main__":
    main()
