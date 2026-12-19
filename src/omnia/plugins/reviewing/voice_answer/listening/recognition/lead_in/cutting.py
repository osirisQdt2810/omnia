"""A sentence cut right before the answer's first occurrence (:class:`LeadInCut`, pure).

"The cat was hiding in the bushes, ready to pounce." with the answer "pounce" is "The cat was
hiding in the bushes, ready to": the words spoken just before the answer, ending where it
starts, with no "…" and nothing of the answer. The answer is found as Light masks it
(:class:`~..light.masking.AnswerMask`): any accepted answer, any of its word forms ("pounced"
cuts at "pounced"), case-insensitive. What is left keeps its end, since Whisper reads the end
of a long prompt, cut at a word inside the prompt's limit.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Optional

from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import one_line
from omnia.plugins.reviewing.voice_answer.listening.recognition.light.masking import (
    AnswerMask,
)

#: What a cut may leave at its end that opens the answer, not ends the lead-in.
_OPENERS = "\"“‘'([{"


class LeadInCut:
    """Cuts a sentence right before the first occurrence of ``answers``.

    Args:
        answers: The accepted answers.
    """

    def __init__(self, answers: Iterable[str]) -> None:
        self._mask = AnswerMask(answers)

    def before(self, text: str) -> Optional[str]:
        """The words of ``text`` before the answer's first occurrence (``""``: it opens the
        text); None: the answer does not occur in it."""
        text = one_line(text)
        start = self._mask.first(text)
        if start is None:
            return None
        return text[:start].rstrip().rstrip(_OPENERS).rstrip()

    @staticmethod
    def tail(text: str, room: int) -> str:
        """The end of ``text`` in at most ``room`` characters, starting at a word (``""``: no
        word fits)."""
        text = one_line(text)
        if len(text) <= room:
            return text
        if room <= 0:
            return ""
        kept = text[-room:]
        if text[-room - 1] != " ":
            _, _, kept = kept.partition(" ")
        return kept.strip()
