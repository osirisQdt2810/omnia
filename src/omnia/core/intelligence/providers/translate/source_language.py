"""Which language a text is in, by its letters and a few words (:class:`SourceLanguage`).

Cheap and local: never a second model call. It names a language only when the text says so: a
script one of Omnia's languages writes, Vietnamese by its marks
(:class:`~omnia.core.language.notes.LanguageGuess`), English by its most common words. Anything
else, a French sentence or a lone word, is ``""``: a wrong name on screen is worse than none.

Pure: stdlib only.
"""

from __future__ import annotations

import re

from omnia.core.language.notes import LanguageGuess

#: The scripts, each with the language it stands for. Kana comes before Han: Japanese writes both.
_SCRIPTS = (
    ("Japanese", re.compile(r"[\u3040-\u30ff]")),
    ("Korean", re.compile(r"[\u1100-\u11ff\uac00-\ud7af]")),
    ("Chinese", re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")),
    ("Thai", re.compile(r"[\u0e01-\u0e4e]")),
    ("Russian", re.compile(r"[\u0400-\u04ff]")),
)
_HAN = "Chinese"
_KANA = "Japanese"
#: Cyrillic letters Russian does not write (Ukrainian, Belarusian, Serbian, Macedonian).
_NOT_RUSSIAN = re.compile(r"[іїєґўјљњћђџѓќѕ]", re.IGNORECASE)
_LETTER = re.compile(r"[^\W\d_]")
_WORD = re.compile(r"[^\W\d_]+")
#: Words nearly every English sentence holds, and no other language Omnia offers writes.
_ENGLISH = frozenset(
    [
        "the",
        "and",
        "of",
        "is",
        "are",
        "to",
        "with",
        "that",
        "this",
        "it",
        "you",
        "they",
        "what",
        "which",
        "not",
        "have",
        "from",
        "by",
        "be",
        "we",
    ]
)
#: The least share of a text's words that must be such a word.
_ENGLISH_SHARE = 0.1


class SourceLanguage:
    """Names the language a text is in (see the module docstring)."""

    @classmethod
    def of(cls, text: str) -> str:
        """The English name of ``text``'s language, ``""`` when it cannot be told."""
        letters = len(_LETTER.findall(text))
        if not letters:
            return ""
        counts = {name: len(script.findall(text)) for name, script in _SCRIPTS}
        if counts[_KANA]:
            counts[_KANA] += counts.pop(_HAN)
        name = max(counts, key=lambda key: counts[key])
        if counts[name] * 2 > letters:
            return "" if name == "Russian" and _NOT_RUSSIAN.search(text) else name
        return cls._latin(text)

    @staticmethod
    def _latin(text: str) -> str:
        if LanguageGuess.of(text) == "vi":
            return "Vietnamese"
        words = [word.casefold() for word in _WORD.findall(text)]
        common = sum(word in _ENGLISH for word in words)
        return "English" if common and common >= len(words) * _ENGLISH_SHARE else ""
