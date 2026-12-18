"""Items read by the learner's own :class:`~..splitter.ItemSplitter` (:class:`PythonSplitter`).

Pure: no ``aqt``/``anki`` imports. Wraps the learner's class, loaded by
:class:`~...user_code.loader.CodeLoader`, and holds it to what it promised: a list of strings.
"""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.extraction.items.splitter import (
    ItemSplitter,
)


class PythonSplitter(ItemSplitter):
    """The learner's splitter, its answer checked.

    Args:
        inner: An instance of the learner's class.
    """

    def __init__(self, inner: ItemSplitter) -> None:
        self._inner = inner

    def split(self, field: str) -> list[str]:
        """The learner's items.

        Raises:
            TypeError: The learner's ``split`` did not return a list of strings.
        """
        items = self._inner.split(field)
        if not isinstance(items, list) or not all(isinstance(i, str) for i in items):
            raise TypeError("split() must return a list of strings")
        return [item.strip() for item in items if item.strip()]
