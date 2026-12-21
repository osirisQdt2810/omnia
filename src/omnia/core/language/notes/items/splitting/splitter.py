"""What splits a target field into its items: :class:`ItemSplitter`, the interface.

Pure: no ``aqt``/``anki`` imports. A learner's own Python rule is a subclass of this class, so
its import path is part of what a learner's code names: ``omnia.core.language.notes.items.splitting`` is frozen from now
on (like ADR-039's user-tool surface; the path a rule imported before the move to core is refused
with this one named). The exact signature is checked before the rule is saved.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class ItemSplitter(ABC):
    """Splits a field into the items it lists ("recover, bounce back, rally")."""

    @abstractmethod
    def split(self, field: str) -> list[str]:
        """The items ``field`` lists, in order.

        Args:
            field: The field as the note stores it (HTML; ``[sound:…]`` tags included).

        Returns:
            Each item's text; an empty list when the field lists none.
        """
