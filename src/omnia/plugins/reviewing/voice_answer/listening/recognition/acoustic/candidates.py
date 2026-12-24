"""What an Acoustic check scores, and what the scores accept (:class:`AcousticCandidates`, pure).

The Scoring model gives each candidate transcript its mean log-probability per token (or, by
sounds, per phoneme) on the take, so ``exp(candidate - heard)`` is how likely a candidate is
next to what was heard. The candidates, each written as the transcript is
(:class:`~omnia.plugins.reviewing.voice_answer.listening.candidate_sources.HeardTake`), come
from :class:`~omnia.plugins.reviewing.voice_answer.listening.candidate_sources.CandidateSource`
objects (:mod:`omnia.plugins.reviewing.voice_answer.listening.candidate_sources`):

1. the transcript as heard (the base);
2. each accepted answer, whole (``WholeAnswerSource``);
3. for a long answer (more than three words, or a heard sentence):

   * with key phrases, each key phrase the transcript missed, put in place of the stretch of
     the transcript most like it (``KeyPhraseSource``);
   * without, each stretch of the answer aligned with the transcript yet heard otherwise, put
     in place, never a word the learner left out (``AlignedStretchSource``),

   so one misheard phrase can be accepted without the whole sentence. At most
   :data:`MAX_CANDIDATES` are sent, the likeliest stretches first.

The best whole answer at least ``ratio`` as likely as what was heard is accepted; else every
phrase candidate that is, the likeliest first, one per stretch. A transcript that already says an
answer is not scored at all.

The Pronunciation check's "Fit to the answer" reads the same candidates
(:meth:`AcousticCandidates.rated`), each a ``Candidate`` naming the answer,
key phrase or stretch it puts in and the words of the transcript it replaces.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

from omnia.plugins.reviewing.voice_answer.listening.candidate_sources import (
    AlignedStretchSource,
    Candidate,
    CandidateSource,
    HeardTake,
    KeyPhraseSource,
    WholeAnswerSource,
    fold,
    put_in,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds import DEFAULT_RULE, SoundRule
from omnia.plugins.reviewing.voice_answer.matching.tokens import FuzzyPhoneticScorer

#: Above this many words an answer (or a transcript) is long: its phrases are scored too.
LONG_WORDS = 3
#: The most candidates one request may carry (omnia-infer's limit).
MAX_CANDIDATES = 16


@dataclass(frozen=True)
class AcousticVerdict:
    """What the scores accepted.

    Attributes:
        text: The transcript graded instead of what was heard.
        ratio: How likely it is next to what was heard (the lowest of the accepted phrases').
        phrases: The key phrases (or aligned stretches) accepted inside it; empty when a whole
            answer was.
    """

    text: str
    ratio: float
    phrases: tuple[str, ...] = ()


class AcousticCandidates:
    """The candidates of one take.

    Args:
        heard: The transcript as the speech model wrote it.
        answers: The accepted answers.
        key_phrases: The card's key phrases.
        language: The answer's language (how alike words sound is weighed in English only).
        sound_rule: How the card compares two words' sounds.
    """

    def __init__(
        self,
        heard: str,
        answers: Sequence[str],
        key_phrases: Sequence[str] = (),
        *,
        language: str = "",
        sound_rule: SoundRule = DEFAULT_RULE,
    ) -> None:
        self._take = HeardTake(heard)
        self.heard = self._take.text
        #: Whether the answer (or what was heard) is long: its phrases are scored too.
        self.long = self._long(answers)
        items = [Candidate(self.heard)]
        for source in self._sources(answers, key_phrases, language, sound_rule):
            items += source.offer(self._take)
        self._items = items[:MAX_CANDIDATES]

    @property
    def needed(self) -> bool:
        """Whether there is anything to score: the transcript does not already say an
        answer, and there is an answer or a phrase to score."""
        heard = fold(self.heard)
        if any(fold(c.text) == heard for c in self._items if c.whole):
            return False
        return len(self._items) > 1

    @property
    def texts(self) -> list[str]:
        """The candidates as the Scoring model is sent them, the transcript first."""
        return [candidate.text for candidate in self._items]

    @property
    def candidates(self) -> tuple[Candidate, ...]:
        """Every candidate after the transcript itself, in :attr:`texts`' order."""
        return tuple(self._items[1:])

    def says(self, phrase: str) -> bool:
        """Whether the transcript already says ``phrase`` (words only, any case)."""
        return self._take.says(phrase)

    def rated(self, scores: Sequence[float]) -> list[tuple[float, Candidate]]:
        """How likely each candidate is next to what was heard (``exp(candidate - heard)``),
        from ``scores``, one per :attr:`texts`; empty when they do not match."""
        if len(scores) != len(self._items):
            return []
        base = float(scores[0])
        return [
            (math.exp(float(score) - base), candidate)
            for score, candidate in zip(scores[1:], self._items[1:], strict=True)
        ]

    def judge(self, scores: Sequence[float], ratio: float) -> Optional[AcousticVerdict]:
        """What ``scores`` (one per :attr:`texts`) accept at ``ratio``, or None."""
        rated = self.rated(scores)
        if not rated:
            return None
        wholes = [(r, c) for r, c in rated if c.whole and r >= ratio]
        if wholes:
            best, candidate = max(wholes, key=lambda pair: pair[0])
            return AcousticVerdict(candidate.text, best)
        return self._phrase_verdict(
            sorted(
                ((r, c) for r, c in rated if not c.whole and r >= ratio),
                key=lambda pair: -pair[0],
            )
        )

    def _sources(
        self,
        answers: Sequence[str],
        key_phrases: Sequence[str],
        language: str,
        sound_rule: SoundRule,
    ) -> list[CandidateSource]:
        """The whole answers; on a long answer its key phrases, or, with none, its aligned
        stretches."""
        sources: list[CandidateSource] = [WholeAnswerSource(answers)]
        if not self.long:
            return sources
        phrases = [phrase for phrase in key_phrases if phrase.strip()]
        if phrases:
            sources.append(KeyPhraseSource(phrases))
        else:
            scorer = FuzzyPhoneticScorer(language, sound=sound_rule)
            sources.append(AlignedStretchSource(answers, scorer))
        return sources

    def _phrase_verdict(
        self, accepted: list[tuple[float, Candidate]]
    ) -> Optional[AcousticVerdict]:
        taken: list[tuple[float, Candidate]] = []
        for rate, candidate in accepted:
            start, end = candidate.span
            if all(end <= s or start >= e for _, c in taken for s, e in (c.span,)):
                taken.append((rate, candidate))
        if not taken:
            return None
        words = list(self._take.words)
        for _rate, candidate in sorted(taken, key=lambda pair: -pair[1].span[0]):
            start, end = candidate.span
            words[start:end] = put_in(candidate.phrase, words[start:end])
        return AcousticVerdict(
            " ".join(words),
            min(rate for rate, _ in taken),
            tuple(candidate.phrase for _, candidate in taken),
        )

    def _long(self, answers: Sequence[str]) -> bool:
        longest = max((len(a.split()) for a in answers), default=0)
        return longest > LONG_WORDS or len(self._take.words) > LONG_WORDS
