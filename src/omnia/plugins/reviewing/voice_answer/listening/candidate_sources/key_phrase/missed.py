"""Each key phrase the transcript missed, put where something like it was heard
(:class:`KeyPhraseSource`, pure).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Sequence
from difflib import SequenceMatcher
from typing import Optional

from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.source import (
    MIN_LIKENESS,
    CandidateSource,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.take import (
    HeardTake,
    contains,
    fold,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.weighed import (
    Candidate,
)


class KeyPhraseSource(CandidateSource):
    """A candidate per key phrase the transcript missed, in place of the stretch of the
    transcript most like it (as long, or one word either way; at least :data:`MIN_LIKENESS`
    alike), in the note's order.

    Args:
        key_phrases: The card's key phrases.
    """

    def __init__(self, key_phrases: Sequence[str]) -> None:
        self._phrases = list(key_phrases)

    def offer(self, take: HeardTake) -> list[Candidate]:
        found: list[Candidate] = []
        for phrase in self._phrases:
            target = fold(phrase).split()
            if not target or contains(take.folded, target):
                continue
            span = self._likeliest_span(take.folded, target)
            if span is not None:
                found.append(take.splice(phrase, span))
        return found

    @staticmethod
    def _likeliest_span(
        words: Sequence[str], target: Sequence[str]
    ) -> Optional[tuple[int, int]]:
        """The stretch of ``words`` most like ``target``, if alike enough."""
        wanted = " ".join(target)
        best: tuple[float, tuple[int, int]] = (0.0, (0, 0))
        for size in {max(1, len(target) - 1), len(target), len(target) + 1}:
            for start in range(len(words) - size + 1):
                alike = SequenceMatcher(
                    None, " ".join(words[start : start + size]), wanted
                ).ratio()
                if alike > best[0]:
                    best = (alike, (start, start + size))
        return best[1] if best[0] >= MIN_LIKENESS else None
