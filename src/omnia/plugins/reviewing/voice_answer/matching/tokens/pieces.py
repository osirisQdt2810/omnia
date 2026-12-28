"""The words of a list typed or said at once (:func:`pieces`), and whether one is typed exactly as
written (:func:`same_spelling`), pure."""

from __future__ import annotations

import re
import unicodedata

#: What stands between two words of a list, typed or written down from speech.
_BETWEEN = re.compile(r"[,;/\n]+")


def pieces(text: str) -> tuple[str, ...]:
    """The words of a list ("attire, clothing" gives both), each once whatever its case; the
    text itself when it is no list."""
    cut = (piece.strip(" .\t") for piece in _BETWEEN.split(text))
    return tuple({piece.casefold(): piece for piece in cut if piece}.values())


def same_spelling(typed: str, written: str) -> bool:
    """Whether ``typed`` is ``written`` letter for letter: only the case, the spaces around and between
    words, a curly apostrophe and the punctuation at the end may differ."""
    return bool(_plain(typed)) and _plain(typed) == _plain(written)


def _plain(text: str) -> str:
    folded = unicodedata.normalize("NFC", text).replace("’", "'").casefold()
    return " ".join(folded.split()).strip(" .,;:!?…")
