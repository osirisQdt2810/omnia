"""The marks an ``item_sources`` setting's "Hide" needs in the card templates, for its scope.

"Hide" folds, on a card's back, the block its template marks for each field listed
(:class:`~omnia.core.language.notes.template_marks.TemplateMarks`). :meth:`TemplateMarkOps.missing`
says which of those fields a card shows with no mark, so the page can warn; :meth:`TemplateMarkOps.mark`
writes the marks into the templates the learner agreed to change, as one step Anki can undo.
What to change is read again as it is written, never taken from the page.

No Qt; the collection is reached through ``anki_compat``.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.language.notes.template_marks import MarkState, TemplateMarks
from omnia.core.system import anki_compat

logger = get_logger()

#: Receives what a write did: ``{"cards": [names]}``, or ``{"error": why}``.
Told = Callable[[dict[str, Any]], None]


class TemplateMarkOps:
    """Reads and writes the field marks of a note type's card templates."""

    def missing(
        self, note_type: str, cards: Sequence[str], fields: Sequence[str]
    ) -> dict[str, Any]:
        """The fields that some of ``cards`` show with no mark, in the order asked.

        Returns:
            ``{"cards": how many cards were looked at, "fields": [{"field", "markable": [card],
            "byHand": [card]}]}``: the cards whose template can be marked here, and those only
            their author can mark. A field that is marked, or not on the card, is left out.
        """
        try:
            backs = self._backs(note_type, cards)
        # Broad at this boundary: a warning must never cost the settings page.
        except Exception:
            logger.exception("settings: could not read the templates of %r", note_type)
            return {"cards": 0, "fields": []}
        found = []
        for field in dict.fromkeys(name for name in fields if name):
            states = {card: marks.state(field) for card, marks in backs.items()}
            markable = [c for c, s in states.items() if s is MarkState.MARKABLE]
            by_hand = [c for c, s in states.items() if s is MarkState.BY_HAND]
            if markable or by_hand:
                found.append({"field": field, "markable": markable, "byHand": by_hand})
        return {"cards": len(backs), "fields": found}

    def mark(
        self, note_type: str, cards: Sequence[str], field: str, told: Told
    ) -> None:
        """Mark ``field`` in the back of each of ``cards`` that shows it with no mark, in the
        background; ``told`` hears on the main thread what was changed."""
        changed: list[str] = []

        def op(col: Any) -> Any:
            backs = {
                card: marks.marking(field)
                for card, marks in self._backs(note_type, cards, col).items()
                if marks.state(field) is MarkState.MARKABLE
            }
            changes = anki_compat.set_template_backs(col, note_type, backs)
            changed.extend(backs)
            return changes

        def failed(error: Exception) -> None:
            logger.error("settings: could not mark %r", note_type, exc_info=error)
            told(
                {
                    "error": t(
                        "The card template could not be changed.",
                        "Không sửa được card template.",
                    )
                }
            )

        anki_compat.run_collection_op(
            op, on_success=lambda _changes: told({"cards": changed}), on_failure=failed
        )

    @staticmethod
    def _backs(
        note_type: str, cards: Sequence[str], col: Any = None
    ) -> dict[str, TemplateMarks]:
        """The marks of each of ``cards``'s backs, in the note type's order."""
        return {
            name: TemplateMarks(back, front)
            for name, front, back in anki_compat.note_type_template_sources(
                note_type, col
            )
            if name in cards
        }
