"""Does a cited paragraph say what its sources say? A lexical check, after the answer.

A model can cite a real section and still invent the sentence it cites it for. The check is
the cheapest that catches most of that: the paragraph's content words must mostly be words of
the passages it cites. At least :attr:`SupportCheck.MIN_SHARE` of them (30%), or it is dropped.

It compares against every language of a cited section (the caller passes them all), because a
Vietnamese answer citing an English passage shares little with it but its protected terms,
while the section's Vietnamese translation shares the rest.

A paragraph of fewer than :attr:`SupportCheck.MIN_WORDS` content words has too little to
measure ("Yes, it does [S1].") and passes on its citation alone.

Pure: stdlib only.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import ClassVar

from omnia.core.assistant.retrieval.tokenizer import Tokenizer

_MARKER = re.compile(r"\[(?:S\d+|F|ANKI)(?:\s*[,;]\s*(?:S\d+|F))*\]")
#: A link's address says nothing about the claim; its words do.
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_URL = re.compile(r"https?://\S+")


class SupportCheck:
    """Whether a paragraph's words come from the passages it cites (module docstring).

    Args:
        tokenizer: Cuts the paragraph and the passages the same way.
    """

    MIN_SHARE: ClassVar[float] = 0.30
    MIN_WORDS: ClassVar[int] = 4

    def __init__(self, tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer

    def share(self, paragraph: str, cited: Sequence[str]) -> float:
        """The share of the paragraph's distinct content words found in ``cited`` (0..1)."""
        words = self._words(paragraph)
        if not words:
            return 1.0
        source = set()
        for text in cited:
            source.update(self._tokenizer.words(text))
        return len(words & source) / len(words)

    def supported(self, paragraph: str, cited: Sequence[str]) -> bool:
        """True when ``paragraph`` shares enough of its words with ``cited``."""
        if len(self._words(paragraph)) < self.MIN_WORDS:
            return True
        return self.share(paragraph, cited) >= self.MIN_SHARE

    def words(self, paragraph: str) -> set[str]:
        """The paragraph's distinct content words, markers and link addresses left out."""
        return self._words(paragraph)

    def _words(self, paragraph: str) -> set[str]:
        text = _URL.sub(" ", _LINK.sub(r"\1", _MARKER.sub(" ", paragraph)))
        return set(self._tokenizer.words(text))
