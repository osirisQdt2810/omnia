"""Hands-free listening, live: the microphone's levels endpointed off the main thread.

The microphone stream (:class:`~omnia.core.intelligence.speech.audio.live_input.LiveMicInput`) delivers chunks on
the Qt main thread; :class:`TurnListener` only queues them there. A thread of its own cuts them
into frames and runs the detector (:mod:`.turn_detector`), and every event it finds is
posted back to the main thread, where its owner (Voice Answer's hands-free controller, the
Assistant's microphone) acts on it. The main thread never measures
a sample.

Each :meth:`TurnListener.start` is a session with its own queue: a worker still finishing an
earlier session never sees the next one's audio, and an event it posts late carries the
callback of the session it belongs to (which the controller checks against its take).
"""

from __future__ import annotations

import queue
import threading
from collections.abc import Callable
from functools import partial
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.frame_levels import FrameLevels
from omnia.core.intelligence.speech.listening.turn_detector import (
    TurnDetector,
    TurnEvent,
)

logger = get_logger("speech_input")

#: Put on a session's queue to end its worker.
_STOP = object()


def _spawn_daemon(work: Callable[[], None]) -> None:
    """Run ``work`` on a thread of its own that never keeps Anki from closing."""
    threading.Thread(target=work, name="omnia-voice-listen", daemon=True).start()


class _Session:
    """One listen: its queue, its detector and where its events go."""

    def __init__(
        self,
        endpointing: Endpointing,
        on_event: Callable[[TurnEvent], None],
        on_error: Callable[[Exception], None],
    ) -> None:
        self.queue: queue.SimpleQueue[Any] = queue.SimpleQueue()
        self.detector = TurnDetector(endpointing)
        self.levels: Optional[FrameLevels] = None
        self.on_event = on_event
        self.on_error = on_error


class TurnListener:
    """Listens for one turn at a time and reports its events on the main thread.

    Args:
        mic: The live input: ``start(on_chunk) -> PcmFormat`` and ``stop()``, main thread.
        post: Runs a callback on the main thread (from the worker).
        spawn: Starts the worker; a daemon thread by default (tests run it inline).
    """

    def __init__(
        self,
        mic: Any,
        *,
        post: Callable[[Callable[[], None]], None],
        spawn: Callable[[Callable[[], None]], None] = _spawn_daemon,
    ) -> None:
        self._mic = mic
        self._post = post
        self._spawn = spawn
        self._session: Optional[_Session] = None

    @property
    def listening(self) -> bool:
        """Whether a listen is open."""
        return self._session is not None

    @property
    def heard_ms(self) -> int:
        """Milliseconds of audio the open listen has measured (0 when none is open)."""
        return self._session.detector.heard_ms if self._session is not None else 0

    def start(
        self,
        endpointing: Endpointing,
        on_event: Callable[[TurnEvent], None],
        on_error: Callable[[Exception], None],
    ) -> None:
        """Open the microphone and listen for one turn (an open listen is closed first).

        Raises:
            Exception: Whatever opening the microphone raises; nothing is left open then.
        """
        self.stop()
        session = _Session(endpointing, on_event, on_error)
        pcm = self._mic.start(session.queue.put)
        session.levels = FrameLevels(pcm)
        self._session = session
        self._spawn(partial(self._work, session))

    def stop(self) -> None:
        """Close the microphone and end the worker. Safe when nothing is open."""
        session, self._session = self._session, None
        if session is not None:
            self._mic.stop()
            session.queue.put(_STOP)

    def _work(self, session: _Session) -> None:
        """The worker: measure each chunk and post what the detector finds, until done."""
        try:
            while True:
                chunk = session.queue.get()
                if chunk is _STOP or session.levels is None:
                    return
                for level in session.levels.feed(chunk):
                    event = session.detector.feed(level)
                    if event is not None:
                        self._post(partial(session.on_event, event))
                    if session.detector.done:
                        return
        # Boundary: a worker thread has no caller to raise to; the controller says so instead.
        except Exception as exc:
            logger.exception("speech_input: hands-free listening failed")
            self._post(partial(session.on_error, exc))
