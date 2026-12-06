"""Is a short text English or Vietnamese? Decided by its letters and its words, no model.

The Assistant answers in the language a question is asked in (ADR-070), whatever the interface
language is. Two languages only, so two signals do:

* **Vietnamese letters**: ``ă â đ ê ô ơ ư`` or a tone mark on a vowel (``á ạ ả ã à``…). One is
  enough: English never writes them, and a Vietnamese learner who types accents types them on
  most words.
* **Vietnamese words typed without accents** ("lam sao de", "the nao", "cam on"): at least two of
  the common ones in :data:`_PLAIN_VI` (one alone may be English: "the", "con", "do").

Anything else is English, except a text with no letters at all (a note id, "?"), which keeps the
fallback.

Pure: stdlib only.
"""

from __future__ import annotations

import re
import unicodedata

#: Letters only Vietnamese writes among the two (after the tone marks are taken off).
_VI_LETTERS = frozenset("ăâđêôơư")
#: The tone marks Vietnamese puts on a vowel (combining: acute, grave, hook, tilde, dot below).
_TONES = frozenset({"́", "̀", "̉", "̃", "̣"})
#: Common Vietnamese words as they are typed without accents (folded, lowercase).
_PLAIN_VI = frozenset(
    {
        "la",
        "gi",
        "sao",
        "nao",
        "khong",
        "cua",
        "toi",
        "minh",
        "duoc",
        "nhu",
        "the",
        "nhung",
        "cho",
        "voi",
        "khi",
        "lam",
        "co",
        "bat",
        "tat",
        "cam",
        "on",
        "xin",
        "chao",
        "bao",
        "nhieu",
        "tai",
        "vay",
        "hay",
        "dung",
        "giup",
        "vi",
        "du",
        "nay",
        "thi",
        "hoi",
        "chu",
        "ban",
    }
)
#: Words English writes too often to count alone (and common English words that are also on the
#: list above): a text needs two Vietnamese words, and more of them than of these.
_PLAIN_EN = frozenset(
    {
        "the",
        "on",
        "do",
        "can",
        "is",
        "a",
        "an",
        "to",
        "of",
        "in",
        "and",
        "it",
        "my",
        "how",
    }
)
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


class LanguageGuess:
    """Guesses whether a text is English or Vietnamese (see the module docstring)."""

    @staticmethod
    def of(text: str, fallback: str = "en") -> str:
        """``"vi"`` or ``"en"`` for ``text``; ``fallback`` when it has no letters."""
        words = [w.casefold() for w in _WORD.findall(text or "")]
        if not words:
            return fallback
        for char in unicodedata.normalize("NFD", text.casefold()):
            if char in _TONES:
                return "vi"
        if _VI_LETTERS.intersection(unicodedata.normalize("NFC", text.casefold())):
            return "vi"
        plain = [w for w in words if w in _PLAIN_VI]
        english = [w for w in words if w in _PLAIN_EN]
        if len(set(plain)) >= 2 and len(plain) > len(english):
            return "vi"
        return "en"
