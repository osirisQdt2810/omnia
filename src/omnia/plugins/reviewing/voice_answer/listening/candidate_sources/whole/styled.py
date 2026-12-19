"""Each accepted answer, whole (:class:`WholeAnswerSource`, pure).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Sequence

from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.source import (
    CandidateSource,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.take import (
    HeardTake,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.weighed import (
    Candidate,
)


class WholeAnswerSource(CandidateSource):
    """A candidate per accepted answer, written as the transcript is.

    Args:
        answers: The accepted answers.
    """

    def __init__(self, answers: Sequence[str]) -> None:
        self._answers = [answer for answer in answers if answer.strip()]

    def offer(self, take: HeardTake) -> list[Candidate]:
        return [
            Candidate(
                take.style.apply(answer),
                whole=True,
                target=answer.strip(),
                replaced=take.text,
            )
            for answer in self._answers
        ]
