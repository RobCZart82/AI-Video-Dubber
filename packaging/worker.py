# SPDX-License-Identifier: GPL-3.0-or-later
"""Console entry point for the locally bundled dubbing worker."""

import multiprocessing
import sys


def main():
    multiprocessing.freeze_support()
    if len(sys.argv) < 3 or sys.argv[1] != "-m":
        return 2
    from source import (dub, model_setup, pipeline, translate, translation_check,
                        translation_review, voice_preview)

    workers = {module.__name__: module for module in (
        dub, model_setup, pipeline, translate, translation_check, translation_review, voice_preview)}
    if sys.argv[2] not in workers:
        return 2
    sys.argv = sys.argv[2:]
    return workers[sys.argv[0]].main()


if __name__ == "__main__":
    sys.exit(main())
