"""The move itself: re-planned inside the op and checked against what was confirmed.

The learner looked at a dry run (:class:`~.organiser.MovePlan`) and pressed Move. Between the
two, a sync or the Browser may have moved cards; so the move reads the collection again on the
collection thread, plans again, and goes ahead only when the plan is the one confirmed (same
fingerprint). Otherwise nothing changes and the page asks the learner to look again. The moves
are Anki's own Change Deck, merged into one undo step.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from omnia.core.language.i18n import Text
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.shared_features.study_path.decks.organiser import (
    DeckOrganiser,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import PathSnapshot


class StalePlanError(RuntimeError):
    """The decks changed since the dry run; nothing was moved (the message is shown)."""


class DeckMover:
    """Moves the cards Organise decks planned, once the plan is confirmed unchanged.

    Args:
        read: Reads the collection into a snapshot (on the collection thread).
        organiser: Plans the moves.
    """

    #: The one undo step a move is.
    UNDO_LABEL = "Omnia: Study Path - organise decks"

    def __init__(
        self, read: Callable[[Any], PathSnapshot], organiser: DeckOrganiser
    ) -> None:
        self._read = read
        self._organiser = organiser

    def apply(self, col: Any, expected: str) -> Any:
        """Move the cards when the plan's fingerprint is still ``expected``.

        Raises:
            StalePlanError: The plan differs now; nothing was moved.
        """
        plan = self._organiser.plan(self._read(col))
        if plan.fingerprint != expected:
            raise StalePlanError(
                Text(
                    "Your decks changed since the preview; review the new list.",
                    "Các deck của bạn đã đổi từ lúc xem trước; hãy xem lại danh sách mới.",
                )
            )
        return anki_compat.move_cards_to_decks(
            col, plan.by_target(), undo_label=self.UNDO_LABEL
        )
