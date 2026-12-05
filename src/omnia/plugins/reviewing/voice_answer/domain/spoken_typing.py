"""What a spoken answer is typed into a card's ``{{type:}}`` box as (pure).

The box is compared character by character (Anki's own comparison, and Typing Accuracy's), so a
number said in words would never match the card: "zero point two five" is not "0.25". When the
card's answer is a number, :class:`SpokenTyping` writes a spoken number the way the card writes
it: the card's own text when the two are the same value ("one quarter" for a card that says
"1/4"), otherwise the value in digits, with the card's decimal mark. Any other answer is typed as
it was said: a word that happens to be a number ("one" for "one") stays a word.
"""

from __future__ import annotations

import math

from omnia.core.reviewer.voice_input import SpokenNumber


class SpokenTyping:
    """Writes what was said the way the card's typed answer is written.

    Args:
        language: The answer's language (``"vi"`` reads and writes a comma as the decimal mark).
    """

    def __init__(self, language: str = "") -> None:
        self._numbers = SpokenNumber(language)

    def text_for(self, said: str, expected: str) -> str:
        """``said`` as it goes in the box, given the card's answer ``expected``."""
        wanted = self._numbers.parse(expected)
        value = self._numbers.parse(said) if wanted is not None else None
        if wanted is None or value is None:
            return said
        if math.isclose(value, wanted, rel_tol=1e-9, abs_tol=1e-12):
            return expected.strip()
        return _digits(value, comma="," in expected and "." not in expected)


def _digits(value: float, *, comma: bool) -> str:
    """``value`` in plain digits (no exponent, no trailing zeros), with the card's mark."""
    text = f"{value:.10f}".rstrip("0").rstrip(".")
    if text in ("-0", ""):
        text = "0"
    return text.replace(".", ",") if comma else text
