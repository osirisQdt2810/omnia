"""One long answer heard until the page says it is over: :class:`HeldAnswer`.

A talk of two minutes has pauses to think, which would end an ordinary take. Its page says when it
starts and stops, and Voice Answer's spoken practice holds the microphone for it (``hold``), found
by name while Voice Answer is on (ADR-019). While something is read over the card the microphone is
let go, so one answer may be several stretches, joined once all of them are written down.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger

logger = get_logger("sample_library")


class HeldAnswer:
    """The stretches of one answer.

    Args:
        done: Told what was said once the answer is over and written down (``""``: nothing
            was heard, or it could not be).
    """

    #: Voice Answer's spoken practice.
    VOICE = "voice_answer.practice"

    def __init__(self, done: Callable[[str], None]) -> None:
        self._done = done
        self._said: list[str] = []
        self._waiting: set[int] = set()
        self._release: Optional[Callable[[], None]] = None
        self._over = False
        self._dropped = False

    def start(self) -> bool:
        """Hear from now on; False when nothing can hear."""
        practice: Any = services.lookup(self.VOICE)
        if practice is None or self._over or self._release is not None:
            return False
        at = len(self._said)
        self._said.append("")
        self._waiting.add(at)

        def heard(update: dict[str, Any]) -> None:
            if not update.get("done") or at not in self._waiting:
                return
            self._waiting.discard(at)
            self._said[at] = " ".join(str(update.get("text") or "").split())
            if update.get("error"):
                logger.warning("lesson_walk: not heard: %s", update["error"])
            self._tell()

        try:
            release = practice.hold(heard)
        # Broad at this boundary: a microphone that fails must not stop the talk.
        except Exception:
            logger.exception("lesson_walk: could not listen")
            self._waiting.discard(at)
            return False
        if at not in self._waiting:
            return False
        self._release = release
        return True

    def pause(self) -> None:
        """Let the microphone go; what was said is written down meanwhile."""
        release, self._release = self._release, None
        if release is None:
            return
        try:
            release()
        # Broad at this boundary, as in start().
        except Exception:
            logger.exception("lesson_walk: could not stop listening")
            self._waiting.clear()

    def finish(self) -> None:
        """The answer is over: ``done`` is told once it is written down."""
        if self._over:
            return
        self._over = True
        self.pause()
        self._tell()

    def drop(self) -> None:
        """Forget the answer: ``done`` is never told."""
        self._dropped = True
        self.finish()

    def _tell(self) -> None:
        if not self._over or self._waiting or self._dropped:
            return
        self._dropped = True
        self._done(" ".join(text for text in self._said if text))
