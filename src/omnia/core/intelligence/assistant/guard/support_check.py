"""Does a cited paragraph say what its sources say? A lexical check, after the answer.

A model can cite a real section and still invent the sentence it cites it for. The check is
the cheapest that catches most of that: the paragraph's content words must mostly be words of
the passages it cites. At least :attr:`SupportCheck.MIN_SHARE` of them (30%), or it is dropped.

It compares against every language of a cited section (the caller passes them all), because a
Vietnamese answer citing an English passage shares little with it but its protected terms,
while the section's Vietnamese translation shares the rest. Some pages have no translation
(the server contract, for one): a Vietnamese paragraph citing only English text is then
measured on what the two languages share, the words written the same in both — feature, model
and button names, numbers, shortcuts — and not on every word, which would drop a faithful
answer for being in Vietnamese. Code is such a page: a cited text counts as Vietnamese only
when :attr:`SupportCheck.VI_SHARE` of its words carry accents, not when ONE does — Omnia's
code quotes the odd "tiết kiệm" or "économie", and that one word made every Vietnamese word
of an answer explaining it measured against English code, and dropped.

A paragraph of fewer than :attr:`SupportCheck.MIN_WORDS` content words (of the kind measured)
has too little to measure ("Yes, it does [S1].") and passes on its citation alone.

Pure: stdlib only.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import ClassVar

from omnia.core.intelligence.assistant.answering.prompting.reply_parser import (
    ReplyParser,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import (
    Tokenizer,
    fold,
)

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
    #: The share of a cited text's words with accents that makes it Vietnamese: every
    #: Vietnamese guide section has more (the lowest, mostly commands, 0.10), and a piece of
    #: code quoting the odd accented word far less.
    VI_SHARE: ClassVar[float] = 0.1

    def __init__(self, tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer

    def share(self, paragraph: str, cited: Sequence[str]) -> float:
        """The share of the paragraph's measured words found in ``cited`` (0..1)."""
        words = self._measured(paragraph, cited)
        if not words:
            return 1.0
        source = set()
        for text in cited:
            source.update(self._tokenizer.words(text))
        return len(words & source) / len(words)

    def supported(self, paragraph: str, cited: Sequence[str]) -> bool:
        """True when ``paragraph`` shares enough of its words with ``cited``."""
        if len(self._measured(paragraph, cited)) < self.MIN_WORDS:
            return True
        return self.share(paragraph, cited) >= self.MIN_SHARE

    def words(self, paragraph: str) -> set[str]:
        """The paragraph's distinct content words, markers and link addresses left out."""
        text = ReplyParser.rewrite_markers(paragraph, set())
        text = _URL.sub(" ", _LINK.sub(r"\1", text.replace("[ANKI]", " ")))
        return set(self._tokenizer.words(text))

    def _measured(self, paragraph: str, cited: Sequence[str]) -> set[str]:
        """The words measured: all of them, or only those written alike in both languages.

        Only alike ones when the paragraph is Vietnamese (accented) and no cited text is.
        """
        words = self.words(paragraph)
        if not _accented(paragraph) or any(self._vietnamese(text) for text in cited):
            return words
        return {word for word in words if word == fold(word)}

    def _vietnamese(self, text: str) -> bool:
        """Whether :attr:`VI_SHARE` of ``text``'s words carry accents."""
        words = self._tokenizer.words(text)
        accented = sum(word != fold(word) for word in words)
        return bool(words) and accented >= self.VI_SHARE * len(words)


def _accented(text: str) -> bool:
    """Whether ``text`` carries accents (Vietnamese, in Omnia's two languages)."""
    return fold(text) != text
