"""Asking the model for an estimate: :class:`EstimateRequests`.

Each estimate is a paid request, so one is never sent twice for the same card and answer: a
running one is waited for, a finished one is reused (a back redrawn by an edit or an undo). An
error is kept too, and only the learner's next press asks again. Everything is in memory, and
:meth:`EstimateRequests.forget` drops it with whatever still runs.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Optional, Protocol, Union

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import text_of
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.answer import (
    ExamAnswer,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.criteria import (
    CriteriaSet,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.prompt import (
    BandPrompt,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.reply import (
    BandEstimate,
)

logger = get_logger("sample_library")

#: Room for a model that thinks inside the same allowance; the reply itself is far shorter.
MAX_TOKENS = 4000


class TextGenerator(Protocol):
    """What a request needs of a text provider."""

    def generate_text(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """The model's reply to ``prompt``."""


_Key = tuple[int, ExamAnswer]


class EstimateRequests:
    """The requests of the card on screen, by its answer.

    Args:
        llm: Builds the text provider the settings name; may raise.
        show: Told the card id once its request has ended, either way.
    """

    def __init__(
        self, llm: Callable[[], TextGenerator], show: Callable[[int], None]
    ) -> None:
        self._llm = llm
        self._show = show
        self._running: set[_Key] = set()
        self._ended: dict[_Key, Union[BandEstimate, str]] = {}

    def start(self, card_id: int, criteria: CriteriaSet, answer: ExamAnswer) -> None:
        """Ask for ``answer``'s estimate, unless it is being asked for or already there."""
        key = (card_id, answer)
        if key in self._running or isinstance(self._ended.get(key), BandEstimate):
            return
        self._ended.pop(key, None)
        prompt = BandPrompt(criteria, answer)
        # Whose request this is: forget() swaps the set, and a late result finds itself gone.
        running = self._running
        running.add(key)

        def ended(result: Union[BandEstimate, str]) -> None:
            if self._running is not running:
                return
            running.discard(key)
            self._ended[key] = result
            self._show(card_id)

        def failed(exc: Exception) -> None:
            logger.warning("band_estimate: no estimate: %s", exc)
            ended(text_of(exc) or type(exc).__name__)

        try:
            model = self._llm()
        # Broad at this boundary: whatever a provider cannot be built for (no key, a deleted
        # endpoint) is said on the card, never raised into the review.
        except Exception as exc:
            failed(exc)
            return

        def ask() -> BandEstimate:
            reply = model.generate_text(
                prompt.text(),
                system=prompt.system(),
                temperature=0,
                max_tokens=MAX_TOKENS,
            )
            return BandEstimate.parse(reply, criteria, answer)

        # No label: the block says it is estimating, and a progress window would cover the card.
        anki_compat.run_in_background(
            ask,
            on_success=ended,
            on_failure=failed,
            uses_collection=False,
        )

    def running(self, card_id: int, answer: ExamAnswer) -> bool:
        """Whether ``answer`` is with the model now."""
        return (card_id, answer) in self._running

    def finished(self, card_id: int, answer: ExamAnswer) -> Optional[BandEstimate]:
        """``answer``'s estimate, once there is one."""
        ended = self._ended.get((card_id, answer))
        return ended if isinstance(ended, BandEstimate) else None

    def error(self, card_id: int, answer: ExamAnswer) -> str:
        """Why the last request for ``answer`` failed (a ``Text`` when it is one), or ``""``."""
        ended = self._ended.get((card_id, answer))
        return ended if isinstance(ended, str) else ""

    def forget(self) -> None:
        """Drop every result, and the result of whatever still runs."""
        self._running = set()
        self._ended = {}
