"""What a word or a phrase of a line means: the learner's own card, else a text model (pure).

- ``my_card``: :class:`MyCard`, the word on a card the learner studies already.
- ``meaning``: :class:`MeaningRequest`, what a model is asked, and :class:`Meaning`, its answer.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.player.looking.meaning import (
    BOTH,
    ENGLISH,
    VIETNAMESE,
    Meaning,
    MeaningRequest,
)
from omnia.plugins.samples.sample.movie_listening.player.looking.my_card import MyCard

__all__ = ["BOTH", "ENGLISH", "VIETNAMESE", "Meaning", "MeaningRequest", "MyCard"]
