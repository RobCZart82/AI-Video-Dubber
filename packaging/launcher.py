# SPDX-License-Identifier: GPL-3.0-or-later
"""Native entry point shared by Simple Mode and its child processes."""
import multiprocessing
import sys


def main():
    multiprocessing.freeze_support()
    if sys.argv[1:2] == ["-m"]:
        from source import dub, model_setup, pipeline, translate, translation_review, voice_preview
        workers = {m.__name__: m for m in
                   (dub, model_setup, pipeline, translate, translation_review, voice_preview)}
        if len(sys.argv) < 3 or sys.argv[2] not in workers:
            return 2
        sys.argv = sys.argv[2:]
        return workers[sys.argv[0]].main()

    from source.simple import QApplication, SimpleWindow
    app = QApplication(sys.argv)
    window = SimpleWindow(preview=True)
    window.show()
    if sys.argv[1:] == ["--smoke-test"]:
        app.processEvents()
        return 0 if window.isVisible() else 1
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
