"""Answering a card by voice, whatever draws its question: the seam and its pure readers.

* :mod:`.seam` — :class:`VoiceInput` (``ctx.voice``): a card's owner declares what
  answers its question; a voice publishes what was said; the page gets an ``omnia-voice`` event.
* :mod:`.expectation` — :class:`Expectation` (choice, order, number, text) and the
  :class:`Resolution` a spoken answer reads as against it.
* :mod:`.spoken` — the pure readers, in English and Vietnamese: a number, a position in a list, an option
  picked, an order said.

Modules:

- ``expectation``: What a card on screen asks to be answered with, and a spoken answer read
  against it (pure).
- ``seam``: Spoken answers to the card on screen: :class:`VoiceInput`, the seam between a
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
from omnia.core.reviewer.voice_input.seam import EVENT, NAMESPACE, VoiceInput
from omnia.core.reviewer.voice_input.spoken.choice import DONT_KNOW, SpokenChoice
from omnia.core.reviewer.voice_input.spoken.number import SpokenNumber
from omnia.core.reviewer.voice_input.spoken.order import SpokenOrder
from omnia.core.reviewer.voice_input.spoken.position import SpokenPosition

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
