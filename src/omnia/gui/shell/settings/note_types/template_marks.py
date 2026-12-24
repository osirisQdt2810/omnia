"""What an ``item_sources`` setting's "Hide" can reach in the card templates of its scope.

"Hide" folds the block of each listed field on a card's back
(:class:`~omnia.core.language.notes.template_marks.TemplateMarks`), and the blocks the learner
picked to go with it. This says which of those fields it cannot hide, so the page can warn, and
which blocks there are to pick from. It only reads: the feature writes the marks.

No Qt; the collection is reached through ``anki_compat``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.language.notes.template_marks import MarkState, TemplateMarks
from omnia.core.system import anki_compat

logger = get_logger()


class TemplateMarkOps:
    """Reads what the backs of a note type's card templates show."""

    def missing(
        self, note_type: str, cards: Sequence[str], fields: Sequence[str]
    ) -> dict[str, Any]:
        """The fields that some of ``cards`` show out of Omnia's reach, in the order asked.

        Returns:
            ``{"cards": how many cards were looked at, "fields": [{"field", "cards": [card]}]}``.
        """
        backs = self._backs(note_type, cards)
        found = []
        for field in _each(fields):
            states = {card: marks.state(field) for card, marks in backs.items()}
            hidden = [c for c, s in states.items() if s is MarkState.OUT_OF_REACH]
            if hidden:
                found.append({"field": field, "cards": hidden})
        return {"cards": len(backs), "fields": found}

    def blocks(
        self, note_type: str, cards: Sequence[str], fields: Sequence[str]
    ) -> dict[str, Any]:
        """The blocks each of ``fields`` can take with it on any of ``cards``.

        Returns:
            ``{"fields": [{"field", "blocks": [{"key", "label"}]}]}``, one entry per field asked.
        """
        backs = self._backs(note_type, cards).values()
        found = []
        for field in _each(fields):
            labels: dict[str, str] = {}
            for marks in backs:
                for block in marks.blocks(field):
                    labels.setdefault(block.key, block.label)
            blocks = [{"key": key, "label": label} for key, label in labels.items()]
            found.append({"field": field, "blocks": blocks})
        return {"fields": found}

    @staticmethod
    def _backs(note_type: str, cards: Sequence[str]) -> dict[str, TemplateMarks]:
        """The marks of each of ``cards``'s backs, in the note type's order; none when the
        templates cannot be read."""
        try:
            return {
                name: TemplateMarks(back, front)
                for name, front, back in anki_compat.note_type_template_sources(
                    note_type
                )
                if name in cards
            }
        # Broad at this boundary: a template must never cost the settings page.
        except Exception:
            logger.exception("settings: could not read the templates of %r", note_type)
            return {}


def _each(fields: Sequence[str]) -> list[str]:
    """``fields`` once each, the blank ones left out."""
    return list(dict.fromkeys(name for name in fields if name))
