"""The words of a list typed or said at once (:func:`pieces`), pure."""

from __future__ import annotations

import re

#: What stands between two words of a list, typed or written down from speech.
_BETWEEN = re.compile(r"[,;/\n]+")


def pieces(text: str) -> tuple[str, ...]:
    """The words of a list ("attire, clothing" gives both), each once whatever its case; the
    text itself when it is no list."""
    cut = (piece.strip(" .\t") for piece in _BETWEEN.split(text))
    return tuple({piece.casefold(): piece for piece in cut if piece}.values())
