"""Items read with the learner's regular expression (:class:`RegexSplitter`).

Pure: no ``aqt``/``anki`` imports. Every match in the field's text (HTML removed, line breaks
kept) is an item: its first group when the pattern has one, else the whole match.
"""

from __future__ import annotations

import re

from omnia.core.language.notes.text import strip_markup
from omnia.plugins.reviewing.word_mastery.extraction.items.splitter import (
    ItemSplitter,
)


class RegexSplitter(ItemSplitter):
    """Splits a field by a regular expression's matches.

    Raises:
        re.error: From the constructor, when ``pattern`` does not compile.
    """

    def __init__(self, pattern: str) -> None:
        self._pattern = re.compile(pattern)

    def split(self, field: str) -> list[str]:
        """Every match (its first group, if any), stripped; empty ones dropped."""
        text = strip_markup(field or "", keep_line_breaks=True)
        found = []
        for match in self._pattern.finditer(text):
            value = match.group(1) if self._pattern.groups else match.group(0)
            if value and value.strip():
                found.append(value.strip())
        return found
