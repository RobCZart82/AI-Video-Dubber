# SPDX-License-Identifier: GPL-3.0-or-later
"""Native entry point shared by Simple Mode and its child processes."""
import multiprocessing
import os
import sys
import json
import subprocess
from pathlib import Path


def main():
    multiprocessing.freeze_support()
    if sys.argv[1:2] == ["-m"]:
        # A Windows GUI bootloader may provide no standard file objects.
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
        from source import (dub, model_setup, pipeline, translate, translation_check,
                            translation_review, voice_preview)
        workers = {m.__name__: m for m in
                   (dub, model_setup, pipeline, translate, translation_check,
                    translation_review, voice_preview)}
        if len(sys.argv) < 3 or sys.argv[2] not in workers:
            return 2
        sys.argv = sys.argv[2:]
        return workers[sys.argv[0]].main()

    resources = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else None
    if sys.argv[1:2] == ["--workflow-smoke-test"]:
        if resources is None or len(sys.argv) != 6:
            return 2
        from source.gui_smoke import run
        return run(resources / "avd-runtime", *sys.argv[2:])
    if sys.argv[1:] == ["--bundle-smoke-test"]:
        if resources is None:
            return 1
        from source.bundled_runtime import smoke_bundle
        try:
            smoke_bundle(resources / "avd-runtime")
        except (OSError, ValueError, subprocess.SubprocessError):
            return 1
        return 0

    from source.simple import QApplication, SimpleWindow
    from source.version import CANDIDATE, VERSION
    app = QApplication(sys.argv)
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        from PySide6.QtGui import QIcon
        icon = QIcon(str(Path(sys._MEIPASS) / "icon.ico"))
        if sys.argv[1:] == ["--smoke-test"] and icon.pixmap(16, 16).isNull():
            return 1
        app.setWindowIcon(icon)
    config = resources / "local-runtime.json" if resources else None
    runtime = json.loads(config.read_text(encoding="utf-8")) if config and config.is_file() else None
    bundle = resources / "avd-runtime" if resources else None
    window = SimpleWindow(preview=True, runtime=runtime, candidate=CANDIDATE,
                          bundle=bundle if CANDIDATE or (bundle and bundle.exists()) else None)
    window.show()
    if sys.argv[1:] == ["--smoke-test"]:
        if os.environ.get("AVD_EXPECTED_BUILD_VERSION", VERSION) != VERSION:
            return 1
        if os.environ.get("AVD_EXPECTED_BUILD_CANDIDATE", "1" if CANDIDATE else "0") != ("1" if CANDIDATE else "0"):
            return 1
        app.processEvents()
        if (CANDIDATE or (bundle and bundle.exists())) and (window.bundle_error or not window.bundled_config):
            return 1
        if not window.isVisible() or not window.source_edit.isVisible() or not window.save_edit.isVisible():
            return 1
        window.source_edit.setText("Árvíz test.mp4")
        if window.save_edit.text() != "Árvíz test-HU.mp4":
            return 1
        from PySide6.QtGui import QColor, QPalette
        from source.simple import AboutDialog
        about = AboutDialog(window)
        for background in ("black", "white"):
            palette = about.palette()
            palette.setColor(QPalette.ColorRole.Window, QColor(background))
            about.setPalette(palette)
            if not about.logo.renderer().isValid():
                return 1
        window.voice_action.trigger()
        app.processEvents()
        if not window.voice_dialog or not window.voice_dialog.isVisible():
            return 1
        window.voice_dialog.reject()
        window.details_button.click()
        app.processEvents()
        if not window.log.isVisible():
            return 1
        window.details_button.click()
        app.processEvents()
        return int(window.log.isVisible() or window.voice_dialog.isVisible()
                   or window.save_edit.text() != "Árvíz test-HU.mp4")
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
