"""``in_background``: an operation of the runtime on a daemon thread of its own."""

from __future__ import annotations

import threading
from collections.abc import Callable


def in_background(action: Callable[[], object], name: str) -> threading.Thread:
    """Run ``action`` on a daemon thread of its own and return the thread.

    Not a ``QueryOp``: an install runs for minutes, and a long ``QueryOp`` puts Anki's modal
    progress window over the row whose Cancel button the learner needs (ADR-045's precedent).
    """
    thread = threading.Thread(target=action, name=name, daemon=True)
    thread.start()
    return thread
