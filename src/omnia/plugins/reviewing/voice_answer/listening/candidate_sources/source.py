"""Where candidates come from (:class:`CandidateSource`, pure).

Each source offers the candidates of one kind for a take: the whole answers
(:class:`~.whole.WholeAnswerSource`), the key phrases the transcript missed
(:class:`~.key_phrase.KeyPhraseSource`), or the stretches of the answer aligned with the
transcript yet heard otherwise (:class:`~.aligned_stretch.AlignedStretchSource`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.take import (
    HeardTake,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.weighed import (
    Candidate,
)

#: How alike a stretch of the transcript must be to what is put in its place to be scored as it.
MIN_LIKENESS = 0.5


class CandidateSource(ABC):
    """Offers candidates of one kind for a take."""

    @abstractmethod
    def offer(self, take: HeardTake) -> list[Candidate]:
        """The candidates for ``take``, the likeliest first."""
