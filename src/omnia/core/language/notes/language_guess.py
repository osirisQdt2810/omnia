"""Is a short text English or Vietnamese? Decided by its letters and its words, no model.

The Assistant answers in the language a question is asked in (ADR-070), whatever the interface
language is. Two languages only, so two signals do:

* **Vietnamese letters**: ``ă â đ ê ô ơ ư`` or a tone mark on a vowel (``á ạ ả ã à``…), on a
  real share of the text's words (:data:`_DIACRITIC_SHARE`). A Vietnamese learner who types
  accents types them on most words — but a single accented loanword (café, résumé, piñata,
  Dvořák) must not flip an otherwise-English question to Vietnamese. So only a word that could
  be one Vietnamese syllable counts: no letter Vietnamese never writes (``f j w z``) and one run
  of vowels. That also keeps a lone loanword (a note's item, *café*) English. A word whose only
  sign is an accent other languages write too (an acute or a grave, a tilde on ``a`` or ``o``)
  counts only beside a word with a sign only Vietnamese writes, or when every word of the text
  could be Vietnamese: *à la carte* is French, *bà* or *cá* alone is Vietnamese.
* **The words a Vietnamese question is asked with** ("viable là gì", "viable đọc sao"): their
  few accents are lost among the foreign words asked about, and no English text holds them.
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
#: Of those, the ones only Vietnamese writes (hook above, dot below); a tilde is one too, but
#: on ``a`` or ``o`` (São, não) Portuguese writes it as well.
_ONLY_VI_TONES = frozenset({"̉", "̣"})
_TILDE = "̃"
#: How a Vietnamese question asks, with its accents.
_ASKS_VI = re.compile(
    r"\b(?:là gì|nghĩa gì|nghĩa là|thế nào|là sao|đọc sao|dùng sao|khi nào|khác gì|ví dụ)\b"
)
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
#: Letters Vietnamese never writes: a word with one is a loanword, whatever its marks.
_NOT_VI = frozenset("fjwz")
#: A run of vowels, marks taken off (``y`` is a vowel in Vietnamese).
_VOWEL_RUN = re.compile(r"[aeiouy]+")
#: The share of a text's words that must carry a Vietnamese letter or tone mark before that
#: alone decides the language: below it, one accented loanword (café, piñata) is not enough.
_DIACRITIC_SHARE = 0.3


#: How surely a word's marks say Vietnamese (:func:`_vi_marks`).
_NO_SIGN, _SHARED_SIGN, _VI_SIGN = 0, 1, 2


def _vi_marks(word: str) -> int:
    """How surely ``word`` (already folded) is Vietnamese by its marks: :data:`_VI_SIGN` for a
    letter or tone mark only Vietnamese writes, :data:`_SHARED_SIGN` for an accent other
    languages write too, :data:`_NO_SIGN` for none, or a word that cannot be one Vietnamese
    syllable."""
    if not _vi_syllable(word):
        return _NO_SIGN
    decomposed = unicodedata.normalize("NFD", word)
    # Its letters with the tone marks taken off: "với" holds "ơ" under its acute.
    untoned = "".join(char for char in decomposed if char not in _TONES)
    if _VI_LETTERS.intersection(unicodedata.normalize("NFC", untoned)):
        return _VI_SIGN
    found, base = _NO_SIGN, ""
    for char in decomposed:
        if not unicodedata.combining(char):
            base = char
        elif char in _ONLY_VI_TONES or (char == _TILDE and base not in "ao"):
            return _VI_SIGN
        elif char in _TONES:
            found = _SHARED_SIGN
    return found


def _vi_syllable(word: str) -> bool:
    """Whether ``word`` (already folded) could be one Vietnamese syllable: no letter Vietnamese
    never writes, and one run of vowels once every mark is taken off (``người``: ``uoi``).
    """
    bare = "".join(
        char
        for char in unicodedata.normalize("NFD", word)
        if not unicodedata.combining(char)
    )
    if _NOT_VI.intersection(bare):
        return False
    return len(_VOWEL_RUN.findall(bare)) == 1


class LanguageGuess:
    """Guesses whether a text is English or Vietnamese (see the module docstring)."""

    @staticmethod
    def of(text: str, fallback: str = "en") -> str:
        """``"vi"`` or ``"en"`` for ``text``; ``fallback`` when it has no letters."""
        words = [w.casefold() for w in _WORD.findall(text or "")]
        if not words:
            return fallback
        if _ASKS_VI.search(unicodedata.normalize("NFC", text).casefold()):
            return "vi"
        signs = [_vi_marks(w) for w in words]
        # An accent other languages write too counts beside a sign only Vietnamese writes, or
        # when every word could be Vietnamese ("à la carte" stays English, "bà" does not).
        shared = _VI_SIGN in signs or all(_vi_syllable(w) for w in words)
        marked = [
            sign
            for sign in signs
            if sign == _VI_SIGN or (shared and sign == _SHARED_SIGN)
        ]
        if marked and len(marked) / len(words) >= _DIACRITIC_SHARE:
            return "vi"
        plain = [w for w in words if w in _PLAIN_VI]
        english = [w for w in words if w in _PLAIN_EN]
        if len(set(plain)) >= 2 and len(plain) > len(english):
            return "vi"
        return "en"
