# SPDX-License-Identifier: GPL-3.0-or-later
"""Exclusive local file transfer for exports and checkpoints."""
import os
import shutil


def publish_output(staged, output):
    """Publish a complete file exclusively, avoiding a second MP4 copy when possible."""
    try:
        os.link(staged, output)
        return
    except FileExistsError:
        raise
    except OSError:
        # Some removable media do not support hard links.
        pass
    with staged.open("rb") as src:
        dst = output.open("xb")
        created = os.fstat(dst.fileno())
        try:
            with dst:
                shutil.copyfileobj(src, dst)
        except BaseException:
            if output.exists() and os.path.samestat(created, output.lstat()):
                output.unlink(missing_ok=True)
            raise
