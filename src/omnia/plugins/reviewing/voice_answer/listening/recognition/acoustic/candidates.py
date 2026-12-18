"""What an Acoustic check scores, and what the scores accept (:class:`AcousticCandidates`, pure).

The Scoring model gives each candidate transcript its mean log-probability per token on the take,
so ``exp(candidate - heard)`` is how likely a candidate is next to what was heard. Candidates are
written as the transcript is (its first capital, its end mark: "Pounds." is scored beside
"Pounce.", never "pounce"), since a model's own style shifts a score as much as a sound does:

1. the transcript as heard (the base);
2. each accepted answer, whole;
3. for a long answer (more than three words, or a heard sentence) with key phrases, each key
   phrase the transcript missed, put in place of the stretch of the transcript most like it
   (at least half alike), so one misheard phrase can be accepted without the whole sentence.

The best whole answer at least ``ratio`` as likely as what was heard is accepted; else every
key-phrase candidate that is, the likeliest first, one per stretch. A transcript that already
says an answer is not scored at all.

The Pronunciation check's "Fit to the answer" reads the same candidates
(:meth:`AcousticCandidates.rated`), each a :class:`Candidate` naming the answer or key phrase it
puts in and the words of the transcript it replaces.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Optional

#: Above this many words an answer (or a transcript) is long: its key phrases are scored too.
LONG_WORDS = 3
#: The most candidates one request may carry (omnia-infer's limit).
MAX_CANDIDATES = 16
#: How alike a stretch of the transcript must be to a key phrase to be scored as it.
MIN_LIKENESS = 0.5

_WORD = re.compile(r"\w+(?:['’]\w+)*")
_END_MARKS = ".!?…,;:"


@dataclass(frozen=True)
class AcousticVerdict:
    """What the scores accepted.

    Attributes:
        text: The transcript graded instead of what was heard.
        ratio: How likely it is next to what was heard (the lowest of the accepted phrases').
        phrases: The key phrases accepted inside it; empty when a whole answer was.
    """

    text: str
    ratio: float
    phrases: tuple[str, ...] = ()


@dataclass(frozen=True)
class Candidate:
    """One transcript the Scoring model weighs against what was heard.

    Attributes:
        text: The transcript as sent.
        whole: A whole answer (else a key phrase put in at ``span``).
        phrase: The key phrase put in (``""`` for a whole answer).
        span: The transcript's words it replaces, ``[start, end)``.
        target: The answer or the key phrase it puts in, as written.
        replaced: The transcript's words it replaces, as heard (the whole transcript for an
            answer).
    """

    text: str
    whole: bool = False
    phrase: str = ""
    span: tuple[int, int] = (0, 0)
    target: str = ""
    replaced: str = ""


class AcousticCandidates:
    """The candidates of one take.

    Args:
        heard: The transcript as the speech model wrote it.
        answers: The accepted answers.
        key_phrases: The card's key phrases.
    """

    def __init__(
        self, heard: str, answers: Sequence[str], key_phrases: Sequence[str] = ()
    ) -> None:
        self.heard = heard.strip()
        self._words = self.heard.split()
        style = _Style.of(self.heard)
        items = [Candidate(self.heard)]
        items += [
            Candidate(style.apply(a), whole=True, target=a.strip(), replaced=self.heard)
            for a in answers
            if a.strip()
        ]
        #: Whether the answer (or what was heard) is long: its key phrases are scored too.
        self.long = self._long(answers)
        if key_phrases and self.long:
            items += self._phrases(key_phrases)
        self._items = items[:MAX_CANDIDATES]

    @property
    def needed(self) -> bool:
        """Whether there is anything to score: the transcript does not already say an
        answer, and there is an answer or a missed key phrase to score."""
        heard = _fold(self.heard)
        if any(_fold(c.text) == heard for c in self._items if c.whole):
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
        target = _fold(phrase).split()
        return bool(target) and _contains(_fold(self.heard).split(), target)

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
        words = list(self._words)
        for _rate, candidate in sorted(taken, key=lambda pair: -pair[1].span[0]):
            start, end = candidate.span
            words[start:end] = _put_in(candidate.phrase, words[start:end])
        return AcousticVerdict(
            " ".join(words),
            min(rate for rate, _ in taken),
            tuple(candidate.phrase for _, candidate in taken),
        )

    def _long(self, answers: Sequence[str]) -> bool:
        longest = max((len(a.split()) for a in answers), default=0)
        return longest > LONG_WORDS or len(self._words) > LONG_WORDS

    def _phrases(self, key_phrases: Sequence[str]) -> list[Candidate]:
        """A candidate per key phrase the transcript missed, where something like it is."""
        heard = [_fold(word) for word in self._words]
        found: list[Candidate] = []
        for phrase in key_phrases:
            target = _fold(phrase).split()
            if not target or _contains(heard, target):
                continue
            span = _likeliest_span(heard, target)
            if span is None:
                continue
            start, end = span
            words = list(self._words)
            words[start:end] = _put_in(phrase, words[start:end])
            found.append(
                Candidate(
                    " ".join(words),
                    phrase=phrase,
                    span=span,
                    target=phrase,
                    replaced=" ".join(self._words[start:end]),
                )
            )
        return found


@dataclass(frozen=True)
class _Style:
    """How a transcript is written: a capital first letter, and its end mark."""

    capital: bool
    end: str

    @classmethod
    def of(cls, text: str) -> _Style:
        first = next((ch for ch in text if ch.isalpha()), "")
        stripped = text.rstrip()
        end = stripped[len(stripped.rstrip(_END_MARKS)) :]
        return cls(first.isupper(), end)

    def apply(self, answer: str) -> str:
        """``answer`` written as the transcript is."""
        text = " ".join(answer.split()).rstrip(_END_MARKS)
        if self.capital and text:
            text = text[0].upper() + text[1:]
        return text + self.end


def _fold(text: str) -> str:
    """``text`` as words only, lowercase."""
    return " ".join(_WORD.findall(text.lower().replace("’", "'")))


def _contains(words: Sequence[str], target: Sequence[str]) -> bool:
    n = len(target)
    return any(
        list(words[i : i + n]) == list(target) for i in range(len(words) - n + 1)
    )


def _likeliest_span(
    words: Sequence[str], target: Sequence[str]
) -> Optional[tuple[int, int]]:
    """The stretch of ``words`` most like ``target`` (as long, or one word either way), if at
    least :data:`MIN_LIKENESS` alike."""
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


def _put_in(phrase: str, replaced: Sequence[str]) -> list[str]:
    """``phrase``'s words in place of ``replaced``, keeping the end mark of its last word."""
    words = phrase.split()
    last = replaced[-1] if replaced else ""
    end = last[len(last.rstrip(_END_MARKS)) :]
    if words and end:
        words[-1] = words[-1].rstrip(_END_MARKS) + end
    return words
