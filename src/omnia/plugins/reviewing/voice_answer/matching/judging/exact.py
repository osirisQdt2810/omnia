"""Whether a transcript IS the answer, word for word (:class:`ExactWords`, pure).

The judge's shortcut, and the test the Answer match's find must pass to be right: the heard words
(fillers dropped, case and punctuation dropped; each reduced to its stem when the card's "Reduce
words to their stem" is on, in English) are the answer's, or one of its lines'. A compound
written joined or apart is the same answer ("nail brush" for "nailbrush", "icecream" for
"ice-cream": a speech model writes compounds either way), but only joined or split: every word
break of one is a break of the other, so "then ail" is not "the nail".

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence

from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    Stemmer,
    primary_language,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import DisfluencyCleaner

#: A word in any script; an inner apostrophe keeps a contraction one word.
_WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)?")


class ExactWords:
    """Says whether what was heard is the answer itself (see the module docstring).

    Args:
        language: The answer's language.
        stem: Whether each word is reduced to its stem first (English only).
    """

    _STEMMER = Stemmer()

    def __init__(self, language: str = "", *, stem: bool = True) -> None:
        self._cleaner = DisfluencyCleaner(language)
        self._stem = stem and primary_language(language) in ("", "en")

    def said(self, transcript: str, answer: str) -> bool:
        """Whether ``transcript`` is ``answer``, or one of its lines, word for word."""
        heard = self._words(self._cleaner.clean(transcript).tokens)
        if not heard:
            return False
        return any(
            self.same_words(heard, self._words(self._target(line)))
            for line in (answer, *answer.splitlines())
            if line.strip()
        )

    def found(self, said: str, answer: str) -> bool:
        """Whether the words the Answer match found (``said``) are ``answer``, or one of its
        lines, word for word, case and punctuation aside (never stemmed: another form of the
        word is not the word)."""
        heard = self.words(said)
        return bool(heard) and any(
            self.same_words(heard, self.words(line))
            for line in (answer, *answer.splitlines())
        )

    def _target(self, line: str) -> tuple[str, ...]:
        """``line``'s words, cleaned as the transcript is, its own fillers kept."""
        return self._cleaner.clean(line, protect=self._cleaner.words(line)).tokens

    def _words(self, tokens: Sequence[str]) -> list[str]:
        if not self._stem:
            return list(tokens)
        return [self._STEMMER.stem(token) for token in tokens]

    @classmethod
    def same_words(cls, heard: Sequence[str], answer: Sequence[str]) -> bool:
        """The same words, or a compound written as one word or as several (see the module
        docstring)."""
        heard, answer = list(heard), list(answer)
        if heard == answer:
            return True
        if not answer or "".join(heard) != "".join(answer):
            return False
        said, written = cls._breaks(heard), cls._breaks(answer)
        return said <= written or written <= said

    @staticmethod
    def _breaks(words: Sequence[str]) -> set[int]:
        """Where ``words`` break, as offsets into their letters run together."""
        breaks: set[int] = set()
        at = 0
        for word in words[:-1]:
            at += len(word)
            breaks.add(at)
        return breaks

    @staticmethod
    def words(text: str) -> list[str]:
        """``text``'s words, case-folded, punctuation dropped (no stemming)."""
        return _WORD.findall(unicodedata.normalize("NFC", text).casefold())
