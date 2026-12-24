"""Speaking a clip off the main thread, once however many ask for it (:class:`ClipMaking`).

Pure: no ``aqt``/``anki`` imports (the background runner is handed in).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger

logger = get_logger("word_sound")

#: What a caller hears back, on the main thread: the clip, or None.
Then = Callable[[Optional[Path]], None]


class ClipMaking:
    """Makes clips, one making per key: a clip asked for while it is being made waits for
    that one.

    Args:
        bridge: Runs the speaking off the main thread (``run_in_background``).
        waiting: What is being made, with whoever waits for it (main thread only); shared by
            the makers that keep the same clips, else this one's own.
    """

    def __init__(
        self, bridge: Any, waiting: Optional[dict[str, list[Then]]] = None
    ) -> None:
        self._bridge = bridge
        self._waiting = {} if waiting is None else waiting

    def make(
        self,
        key: str,
        speak: Callable[[], tuple[bytes, str]],
        keep: Callable[[bytes, str], Path],
        then: Then,
    ) -> None:
        """Speak off the main thread, keep on it, and answer everyone waiting for ``key``."""
        waiting = self._waiting.get(key)
        if waiting is not None:
            waiting.append(then)
            return
        self._waiting[key] = [then]

        def answer(path: Optional[Path]) -> None:
            for each in self._waiting.pop(key, []):
                # Boundary: they may be of different features; one that fails is its own loss.
                try:
                    each(path)
                except Exception:
                    logger.exception("word sound: a clip's asker failed")

        def made(spoken: tuple[bytes, str]) -> None:
            try:
                path: Optional[Path] = keep(*spoken)
            # Boundary: a clip that cannot be written is skipped, never a crash.
            except Exception:
                logger.exception("word sound: could not keep a spoken clip")
                path = None
            answer(path)

        def failed(exc: Exception) -> None:
            logger.warning("word sound: could not speak a clip: %s", exc)
            answer(None)

        try:
            self._bridge.run_in_background(speak, made, failed)
        # Boundary: a making that never started leaves nobody waiting (Anki may be closing).
        except Exception as exc:
            failed(exc)
