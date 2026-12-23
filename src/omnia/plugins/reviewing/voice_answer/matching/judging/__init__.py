"""Judging a spoken answer: one verdict and one correctness, for every reader (pure).

Modules:

- ``exact``: whether a transcript is the answer word for word (:class:`~.exact.ExactWords`).
- ``judgement``: the verdict and the correctness of one report (:class:`~.judgement.Judgement`).
- ``line_up``: how much of one phrase a transcript said, in order
  (:class:`~.line_up.PhraseLineUp`).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.reviewing.voice_answer.matching.judging.exact import ExactWords
from omnia.plugins.reviewing.voice_answer.matching.judging.judgement import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    Judgement,
)
from omnia.plugins.reviewing.voice_answer.matching.judging.line_up import PhraseLineUp

__all__ = [
    "CORRECT",
    "INCORRECT",
    "NO_ANSWER",
    "ExactWords",
    "Judgement",
    "PhraseLineUp",
]
