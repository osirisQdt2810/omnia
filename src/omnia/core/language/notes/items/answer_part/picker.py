"""What picks the answer part of an item: :class:`AnswerPicker`, the interface.

Pure: no ``aqt``/``anki`` imports. A learner's own Python rule is a subclass of this class, so
its import path is part of what a learner's code names: ``omnia.core.language.notes.items.answer_part`` is frozen from now
on (the path a rule imported before the move to core is refused with this one named). The exact
signature is checked before the rule is saved.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class AnswerPicker(ABC):
    """Picks the part of an item that is the answer ("bounce back (phr. v): …" → "bounce back")."""

    @abstractmethod
    def pick(self, item: str) -> str | None:
        """The answer part of ``item``; None when it has none (the item is then skipped).

        Args:
            item: One item, as its :class:`~..splitting.splitter.ItemSplitter` returned it.
        """
