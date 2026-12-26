"""The card on screen as a question about it sends it (:class:`CardReader`, glue)."""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.collection import CardOnScreen
from omnia.core.reviewer.side import CardSteps
from omnia.core.system import anki_compat

logger = get_logger("assistant_panel")


class CardReader:
    """Reads a card's note, its note type, its template and where the learner is in it, afresh at
    each question."""

    def read(self, card: Any) -> Optional[CardOnScreen]:
        """``card`` as it stands, or None with no card or one that cannot be read."""
        if card is None:
            return None
        try:
            return CardOnScreen(
                note_id=int(card.nid),
                card_id=int(card.id),
                note_type_id=str(anki_compat.card_note_type_id(card) or ""),
                note_type=anki_compat.card_note_type_name(card),
                template=anki_compat.card_template_name(card),
                fields=anki_compat.card_note_fields(card),
                progress=CardSteps.progress_of(card),
            )
        # Boundary: a card deleted under the panel is no card to ask about, not a crash.
        except Exception:
            logger.exception("assistant_panel: could not read the card")
            return None
