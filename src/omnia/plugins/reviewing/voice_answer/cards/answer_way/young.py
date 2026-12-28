"""Whether a card is still young enough to be typed (:class:`YoungCard`), for "Answer the items by" on
Auto.

Pure: no ``aqt``/``anki`` import (the card on screen and its reviews come through the bridge).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, ClassVar

from omnia.plugins.reviewing.voice_answer.cards.second_round.fields import (
    FIRST,
    SECOND,
)


class YoungCard:
    """Whether Auto types a round on the card on screen: while its review is not past the number the
    card's settings give that round.

    Args:
        bridge: The card on screen, and which review of it this is.
        settings: The settings a card reads.
    """

    #: Each round's number.
    LIMITS: ClassVar[Mapping[int, str]] = {
        FIRST: "done_typed_reviews",
        SECOND: "done2_typed_reviews",
    }

    def __init__(self, bridge: Any, settings: Callable[[Any], Any]) -> None:
        self._bridge = bridge
        self._settings = settings
        # The review last counted, and its number: asked many times while a card shows.
        self._counted: tuple[Any, int] = (None, 0)

    def here(self) -> Any:
        """Which review is on screen (None: no card)."""
        card = self._bridge.current_card()
        if card is None:
            return None
        return int(card.id), int(getattr(card, "reps", 0) or 0)

    def typed(self, asked: int) -> bool:
        """Whether round ``asked`` is typed now (False with no card on screen)."""
        card = self._bridge.current_card()
        if card is None:
            return False
        here = self.here()
        if self._counted[0] != here:
            self._counted = (here, self._bridge.card_reviews(card))
        limit = getattr(self._settings(card), self.LIMITS[asked])
        return self._counted[1] <= int(limit)
