"""An item's answer part read with the learner's regular expression (:class:`RegexPicker`).

Pure: no ``aqt``/``anki`` imports. The first match in the item's text (HTML removed) is the
answer part: its first group when the pattern has one, else the whole match. No match: the item
has no answer part and is skipped.
"""

from __future__ import annotations

import re

from omnia.core.language.notes.text import strip_markup
from omnia.plugins.reviewing.word_mastery.extraction.answer_part.picker import (
    AnswerPicker,
)


class RegexPicker(AnswerPicker):
    """Picks an item's answer part by a regular expression's first match.

    Raises:
        re.error: From the constructor, when ``pattern`` does not compile.
    """

    def __init__(self, pattern: str) -> None:
        self._pattern = re.compile(pattern)

    def pick(self, item: str) -> str | None:
        """The first match (its first group, if any), stripped; None for no match."""
        match = self._pattern.search(strip_markup(item or "", keep_line_breaks=False))
        if match is None:
            return None
        value = match.group(1) if self._pattern.groups else match.group(0)
        return value.strip() if value and value.strip() else None
