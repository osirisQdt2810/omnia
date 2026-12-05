"""The answer overlay: Memory Stages asks the question itself, for any note type (pure).

* :mod:`.spec` — one note type's overlay settings: the stored keys and how they are read;
* :mod:`.builder` — what the overlay asks, per format, and the payload the panel draws;
* :mod:`.quiz` — the text logic: the answer, its hint, its written options and distractors.

The reviewer half (what is drawn on the card on screen, the typed check) is
:mod:`omnia.plugins.reviewing.word_mastery.integration.answer_overlay`.
"""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.domain.overlay.builder import (
    OverlayBuilder,
    OverlayQuestion,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.quiz import (
    AnswerText,
    ChoiceList,
    CueMasker,
    DistractorPool,
    PhraseCue,
    ScopedPool,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.spec import (
    OVERLAY_KEYS,
    OverlaySpec,
)

__all__ = [
    "OVERLAY_KEYS",
    "AnswerText",
    "ChoiceList",
    "CueMasker",
    "DistractorPool",
    "OverlayBuilder",
    "OverlayQuestion",
    "OverlaySpec",
    "PhraseCue",
    "ScopedPool",
]
