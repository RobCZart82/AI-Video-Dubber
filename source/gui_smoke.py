# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the installed Simple Mode first-run workflow on disposable files."""

import json
from pathlib import Path
import time

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from .simple import SimpleWindow


def run(bundle, video, output, model_root, report):
    video, output, model_root, report = (Path(p).resolve() for p in (video, output, model_root, report))
    if (not video.is_file() or output.exists() or model_root.exists() or report.exists()
            or not output.parent.is_dir() or not model_root.parent.is_dir() or not report.parent.is_dir()):
        return 2
    model_root.mkdir()
    app = QApplication([])
    settings = QSettings(str(model_root / "settings.ini"), QSettings.Format.IniFormat)
    settings.setValue("language", "en")
    window = SimpleWindow(settings, preview=True, candidate=True, bundle=bundle, model_root=model_root)
    timer = QTimer()
    timer.setInterval(500)
    started = time.monotonic()
    phase = "confirm"
    finished = False

    def finish(code, message):
        nonlocal finished
        if finished:
            return
        finished = True
        timer.stop()
        modal = app.activeModalWidget()
        if modal:
            modal.reject()
        data = {"success": code == 0, "message": message, "phase": phase,
                "state": window.state, "stage": window.stage,
                "original_intervals": len(window.original_times),
                "missed_windows": len(window.missed_windows),
                "review_warnings": len(window.review_warnings),
                "elapsed_seconds": round(time.monotonic() - started, 1)}
        if code:
            data["log_tail"] = window.log.toPlainText()[-12000:]
        try:
            with report.open("x", encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
        except OSError:
            code = 1
        window.hide()
        app.exit(code)

    def confirm():
        nonlocal phase
        dialog = app.activeModalWidget()
        if not isinstance(dialog, QMessageBox):
            finish(1, "The model preparation confirmation did not appear")
            return
        button = next((b for b in dialog.buttons()
                       if dialog.buttonRole(b) == QMessageBox.ButtonRole.AcceptRole), None)
        if button is None:
            finish(1, "The model preparation confirmation has no accept button")
            return
        phase = "setup"
        button.click()

    def guarded(callback):
        def invoke():
            try:
                callback()
            except Exception as exc:
                finish(1, f"{type(exc).__name__}: {exc}")
        return invoke

    def begin():
        if window.runtime or not window.setup_button.isVisible() or window.bundle_error:
            finish(1, "The fresh installation did not offer model preparation")
            return
        QTimer.singleShot(0, guarded(confirm))
        window.setup_button.click()

    def poll():
        nonlocal phase
        if time.monotonic() - started > 3600:
            finish(1, "The workflow exceeded one hour")
        elif app.activeModalWidget() and phase != "confirm":
            finish(1, "Unexpected dialog: " + app.activeModalWidget().windowTitle())
        elif window.state in ("bundle_failed", "setup_failed", "failed", "cancelled"):
            finish(1, "The workflow stopped")
        elif phase == "setup" and window.state == "models_ready":
            if not window.runtime:
                finish(1, "Prepared models did not connect the bundled runtime")
                return
            phase = "processing"
            window.source_edit.setText(str(video))
            window.save_edit.setText(str(output))
            if not window.start.isEnabled():
                finish(1, "The start button is disabled")
                return
            window.start.click()
        elif phase == "processing" and window.state == "done":
            if window.stage != 6 or not output.is_file() or not window.open_button.isEnabled():
                finish(1, "The completed workflow did not expose a finished video")
            else:
                finish(0, "The first-run workflow completed")

    timer.timeout.connect(guarded(poll))
    window.show()
    timer.start()
    QTimer.singleShot(0, guarded(begin))
    return app.exec()
