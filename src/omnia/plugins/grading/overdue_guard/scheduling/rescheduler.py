"""Applies the cap on a late Hard after the answer is recorded, through Anki's Set Due Date.

The grade goes through the ease pipeline before Anki schedules; the interval Anki gives it is
only known after. So the cap works in two moments: while the answer is graded (the overdue
guard's transformer, real answers only), :meth:`HardRescheduler.expect` notes the card and the
interval it had BEFORE this review; when Anki reports the answer recorded
(``reviewer_did_answer_card``, the card reloaded with its new interval), :meth:`on_answered`
moves it to the cap when the final grade was Hard and Anki scheduled it further out. The review
log keeps the Hard; the reschedule joins the answer's undo step.

Pure: no ``aqt``/``anki`` import (``anki_compat`` reaches Anki lazily).
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.plugins.grading.overdue_guard.scheduling.hard_cap import HardCap

_EASE_HARD = 2
# card.type of a review card: a Hard on a (re)learning card stays in its steps, with no
# interval in days to cap.
_TYPE_REVIEW = 2
_HOOK = "reviewer_did_answer_card"


class HardRescheduler:
    """Shortens a late card's Hard to :class:`HardCap`'s limit once Anki has scheduled it.

    Args:
        cap: The cap's arithmetic.
    """

    def __init__(self, cap: HardCap) -> None:
        self._cap = cap
        # (card id, interval before the review, its note type's cap) of the overdue card
        # being answered now.
        self._expected: Optional[tuple[int, float, HardCap]] = None

    def install(self) -> None:
        """Listen for answers being recorded."""
        anki_compat.subscribe_hook(_HOOK, self.on_answered)

    def uninstall(self) -> None:
        """Stop listening, and forget any answer still expected."""
        anki_compat.unsubscribe_hook(_HOOK, self.on_answered)
        self._expected = None

    def expect(
        self,
        card_id: Optional[int],
        old_ivl_days: Optional[float],
        cap: Optional[HardCap] = None,
    ) -> None:
        """Note the card being answered now; None for either: no overdue card is.

        Called on every real answer, overdue or not, so a note can never outlive the answer
        it was made for (an answer Anki refused, a card answered again on another day).
        ``cap`` is the cap of the card's note type (ADR-089); None: the one this was built with.
        """
        if card_id is None or old_ivl_days is None:
            self._expected = None
        else:
            self._expected = (int(card_id), float(old_ivl_days), cap or self._cap)

    def on_answered(self, _reviewer: Any, card: Any, ease: int) -> None:
        """The hook: cap the card's new interval when it was a late card answered Hard."""
        expected, self._expected = self._expected, None
        if expected is None or card is None:
            return
        card_id, old_ivl_days, cap = expected
        if int(getattr(card, "id", 0) or 0) != card_id or int(ease) != _EASE_HARD:
            return
        if int(getattr(card, "type", _TYPE_REVIEW)) != _TYPE_REVIEW:
            return
        days = cap.shortened(old_ivl_days, float(getattr(card, "ivl", 0) or 0))
        if days is None:
            return
        try:
            anki_compat.reschedule_answered_card(card_id, days)
        # Broad at this boundary: Anki calls this between recording the answer and showing
        # the next card, and a failed reschedule must cost the cap, never the review.
        except Exception:
            get_logger().exception(
                "overdue_guard: could not cap card %s's Hard to %s days", card_id, days
            )
