"""Answering a card by voice, whatever draws its question: the seam and its pure readers.

* :mod:`.voice_input` — :class:`VoiceInput` (``ctx.voice``): a card's owner declares what
  answers its question; a voice publishes what was said; the page gets an ``omnia-voice`` event.
* :mod:`.expectation` — :class:`Expectation` (choice, order, number, text) and the
  :class:`Resolution` a spoken answer reads as against it.
* :mod:`.spoken_number`, :mod:`.spoken_position`, :mod:`.spoken_choice`, :mod:`.spoken_order`
  — the pure readers, in English and Vietnamese: a number, a position in a list, an option
  picked, an order said.

Modules:

- ``expectation``: What a card on screen asks to be answered with, and a spoken answer read
  against it (pure).
- ``spoken_choice``: Which option was picked, said aloud: its number, its letter, or its own
  words (pure).
- ``spoken_number``: A number said aloud, read back as a number: English and Vietnamese (pure).
- ``spoken_order``: An order said aloud: "three, one, two", "C A B", "ba một hai", "312" (pure).
- ``spoken_position``: Which item of a list was meant, said aloud: "two", "B", "the second",
  "câu ba" (pure).
- ``voice_input``: Spoken answers to the card on screen: :class:`VoiceInput`, the seam between a
  voice and a card.
"""

from __future__ import annotations

from omnia.core.reviewer.voice_input.expectation import (
    CHOICE,
    KINDS,
    NUMBER,
    ORDER,
    TEXT,
    Expectation,
    Resolution,
)
from omnia.core.reviewer.voice_input.spoken_choice import DONT_KNOW, SpokenChoice
from omnia.core.reviewer.voice_input.spoken_number import SpokenNumber
from omnia.core.reviewer.voice_input.spoken_order import SpokenOrder
from omnia.core.reviewer.voice_input.spoken_position import SpokenPosition
from omnia.core.reviewer.voice_input.voice_input import EVENT, NAMESPACE, VoiceInput

__all__ = [
    "CHOICE",
    "DONT_KNOW",
    "EVENT",
    "KINDS",
    "NAMESPACE",
    "NUMBER",
    "ORDER",
    "TEXT",
    "Expectation",
    "Resolution",
    "SpokenChoice",
    "SpokenNumber",
    "SpokenOrder",
    "SpokenPosition",
    "VoiceInput",
]
