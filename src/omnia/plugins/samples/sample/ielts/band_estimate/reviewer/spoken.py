"""A Speaking test heard while it is taken: :class:`SpokenTest`.

The Exam's page says when an answer starts and ends; each is one held turn of Voice Answer's
spoken practice (``hold``: a pause does not end it), found by name while Voice Answer is on
(ADR-019). Transcripts are kept by question, so one may arrive after the next answer has begun.
Nothing here may disturb the test: a microphone or a model that fails leaves that question not
heard and its first error to be shown on the back.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import text_of
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.answer import (
    SpokenTurn,
)

logger = get_logger("sample_library")


class SpokenTest:
    """The answers of one sitting, by question.

    Args:
        changed: Told when a transcript arrived, or will not.
    """

    #: Voice Answer's spoken practice, asked for by name.
    VOICE = "voice_answer.practice"

    def __init__(self, changed: Callable[[], None] = lambda: None) -> None:
        self._changed = changed
        self._card_id: Optional[int] = None
        self._turns: dict[int, SpokenTurn] = {}
        self._pending: set[int] = set()
        self._release: Optional[Callable[[], None]] = None
        self._error = ""

    @staticmethod
    def available() -> bool:
        """Whether an answer can be heard now (Voice Answer is on)."""
        return callable(getattr(services.lookup(SpokenTest.VOICE), "hold", None))

    def begin(self, card_id: int) -> None:
        """A new sitting of ``card_id``; the last one is dropped."""
        self.cancel()
        self._card_id = card_id

    def is_for(self, card_id: int) -> bool:
        """Whether the sitting is ``card_id``'s."""
        return self._card_id == card_id

    def start(self, index: int, part: int, question: str) -> bool:
        """Hear question ``index``'s answer from now on; False when it cannot be heard."""
        self.stop()
        if not self.available():
            return False
        turns, pending = self._turns, self._pending
        turns[index] = SpokenTurn(index, part, question, "")
        pending.add(index)

        def heard(update: dict[str, Any]) -> None:
            # A late word for a sitting that has gone finds other collections in its place.
            if (
                not update.get("done")
                or index not in pending
                or turns is not self._turns
            ):
                return
            pending.discard(index)
            text = " ".join(str(update.get("text") or "").split())
            turns[index] = replace(turns[index], text=text)
            self._error = self._error or update.get("error") or ""
            self._changed()

        try:
            practice: Any = services.lookup(self.VOICE)
            release = practice.hold(heard)
        # Broad at this boundary: another feature's failure must not stop the test.
        except Exception as exc:
            logger.exception("band_estimate: could not listen")
            heard({"done": True, "error": text_of(exc)})
            return False
        if index not in pending:
            return False
        self._release = release
        return True

    def restore(self, card_id: int, turns: tuple[SpokenTurn, ...]) -> None:
        """Take over a finished sitting of ``card_id``, heard before a restart."""
        self.begin(card_id)
        self._turns = {turn.index: turn for turn in turns}

    def stop(self) -> None:
        """The answer has ended: what was said is transcribed."""
        release, self._release = self._release, None
        if release is None:
            return
        try:
            release()
        # Broad at this boundary, as in start().
        except Exception:
            logger.exception("band_estimate: could not end an answer")
            self._pending.clear()

    def turns(self) -> tuple[SpokenTurn, ...]:
        """Every question listened to, in the test's order (``""``: nothing heard)."""
        return tuple(self._turns[index] for index in sorted(self._turns))

    @property
    def pending(self) -> int:
        """How many answers are still being heard or written down."""
        return len(self._pending)

    @property
    def error(self) -> str:
        """The first thing that went wrong while listening, or ``""``."""
        return self._error

    def cancel(self) -> None:
        """Drop the sitting, with the microphone if it is open for it."""
        busy = bool(self._pending)
        self._card_id = None
        self._turns, self._pending = {}, set()
        self._release = None
        self._error = ""
        practice: Any = services.lookup(self.VOICE) if busy else None
        if practice is None:
            return
        try:
            practice.cancel()
        # Broad at this boundary, as in start().
        except Exception:
            logger.exception("band_estimate: could not stop listening")
