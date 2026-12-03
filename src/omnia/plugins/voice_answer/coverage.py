"""Tier 1 of the spoken-answer check: key-phrase coverage, offline and model-free (pure).

The default check, because it needs nothing — no runtime, no key, no network — and because its
verdict can be explained in one line ("3 of 4 key phrases"). It compares WORDS, not meaning:

1. both texts are normalised — lower-cased, punctuation dropped, contractions joined
   ("don't" -> "dont") — and every word reduced to a crude stem, so "invested" matches
   "investing" and "companies" matches "company";
2. each key phrase is covered when at least ``threshold`` of its content words appear in the
   transcript (in any order: speech reorders, and a phrase said as "the long run, in" is still
   said);
3. separately, the share of the model answer's content words the transcript used.

The score is the key-phrase coverage when the note lists key phrases, else the word overlap —
the number the panel shows and, when grading is switched on, the one graded.

Paraphrase is invisible to this tier by design; Tier 2 (:mod:`.semantic`) is the one that
hears "over time" for "in the long run".
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import Any, Optional

from omnia.plugins.voice_answer.answer import ModelAnswer

_WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")

#: Words that carry no content of their own. A phrase made only of them ("on the other hand")
#: is matched on all its words instead, or it could never be covered.
STOPWORDS = frozenset(
    [
        "a",
        "an",
        "the",
        "and",
        "or",
        "but",
        "if",
        "so",
        "of",
        "to",
        "in",
        "on",
        "at",
        "by",
        "for",
        "with",
        "from",
        "as",
        "into",
        "about",
        "than",
        "then",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "am",
        "do",
        "does",
        "did",
        "have",
        "has",
        "had",
        "i",
        "me",
        "my",
        "we",
        "our",
        "you",
        "your",
        "he",
        "him",
        "his",
        "she",
        "her",
        "it",
        "its",
        "they",
        "them",
        "their",
        "this",
        "that",
        "these",
        "those",
        "there",
        "here",
        "what",
        "which",
        "who",
        "whom",
        "how",
        "when",
        "where",
        "why",
        "not",
        "no",
        "yes",
        "very",
        "just",
        "also",
        "too",
        "can",
        "could",
        "will",
        "would",
        "shall",
        "should",
        "may",
        "might",
        "must",
        "up",
        "out",
        "over",
        "again",
        "more",
        "most",
        "some",
        "any",
        "all",
        "each",
        "other",
        "such",
        "only",
        "own",
        "same",
    ]
)


class Stemmer:
    """A deliberately small English suffix stripper (no dictionary, no dependency).

    Porter's algorithm would be the textbook choice; this keeps only the rules that matter for
    matching spoken answers against written ones — plurals, ``-ed``/``-ing`` with consonant
    doubling, ``-ly`` — and leaves short words alone. Both sides go through the same rules, so
    a stem that is not a real word ("compani") still matches its relatives.
    """

    _MIN_STEM = 3

    def stem(self, word: str) -> str:
        """Return ``word``'s stem (lower-case input expected)."""
        word = word.replace("'", "")
        if len(word) <= self._MIN_STEM:
            return word
        word = self._strip_suffix(word)
        # Last, and after the suffix: "time" and "times" must both end as "tim", and
        # "hope"/"hoping"/"hoped" as "hop".
        if word.endswith("e") and len(word) > self._MIN_STEM:
            word = word[:-1]
        return word

    def _strip_suffix(self, word: str) -> str:
        for suffix, replacement in (("sses", "ss"), ("ies", "y"), ("ied", "y")):
            if word.endswith(suffix):
                return word[: -len(suffix)] + replacement
        for suffix in ("ingly", "edly", "ing", "ed"):
            if word.endswith(suffix) and len(word) - len(suffix) >= self._MIN_STEM:
                return self._undouble(word[: -len(suffix)])
        if word.endswith("ly") and len(word) - 2 > self._MIN_STEM:
            return word[:-2]
        if word.endswith("es") and word[-3:-2] in ("s", "x", "z", "h"):
            return word[:-2]
        if word.endswith("s") and not word.endswith(("ss", "us", "is")):
            return word[:-1]
        return word

    @staticmethod
    def _undouble(stem: str) -> str:
        """``runn`` -> ``run``, ``stopp`` -> ``stop``; ``ll``/``ss``/``zz`` are kept."""
        if (
            len(stem) >= 2
            and stem[-1] == stem[-2]
            and stem[-1] not in "lsz"
            and stem[-1] not in "aeiou"
        ):
            return stem[:-1]
        return stem


class TextNormaliser:
    """Words of a text, normalised and stemmed, with or without stopwords."""

    def __init__(self, stemmer: Optional[Stemmer] = None) -> None:
        self._stemmer = stemmer or Stemmer()

    def words(self, text: str) -> list[str]:
        """Every word of ``text``, lower-cased, apostrophes joined, punctuation dropped."""
        lowered = (text or "").lower().replace("’", "'")
        return [word.replace("'", "") for word in _WORD.findall(lowered)]

    def stems(self, text: str, *, content_only: bool = True) -> list[str]:
        """The stems of ``text``'s words (stopwords dropped unless ``content_only`` is off).

        A text made only of stopwords keeps them all, so it still has something to match.
        """
        words = self.words(text)
        kept = [w for w in words if w not in STOPWORDS] if content_only else words
        return [self._stemmer.stem(word) for word in (kept or words)]


@dataclass(frozen=True)
class PhraseResult:
    """One key phrase and whether the spoken answer covered it.

    Attributes:
        phrase: The phrase as the note lists it.
        covered: Whether it counts as said.
        score: Share of its content words heard, ``0.0``-``1.0``.
        how: ``"words"`` (Tier 1 matched it), ``"meaning"`` (Tier 2 accepted a paraphrase),
            or ``""`` when missed.
    """

    phrase: str
    covered: bool
    score: float
    how: str = ""


@dataclass(frozen=True)
class CoverageReport:
    """Tier 1's verdict on one spoken answer (extended in place by Tiers 2 and 3).

    Attributes:
        phrases: Per key phrase, in the note's order.
        answer_overlap: Share of the model answer's content words used, or None with no
            model answer text.
        similarity: Tier 2's meaning similarity to the model answer, once it ran.
        feedback: Tier 3's verdict, once it ran (see :class:`.feedback.Feedback`).
    """

    phrases: tuple[PhraseResult, ...] = ()
    answer_overlap: Optional[float] = None
    similarity: Optional[float] = None
    feedback: Optional[Any] = field(default=None, compare=False)

    @property
    def phrase_coverage(self) -> Optional[float]:
        """Share of key phrases covered, or None when the note lists none."""
        if not self.phrases:
            return None
        return sum(1 for p in self.phrases if p.covered) / len(self.phrases)

    @property
    def score(self) -> Optional[float]:
        """The headline number: key-phrase coverage, else word overlap, else None."""
        coverage = self.phrase_coverage
        return coverage if coverage is not None else self.answer_overlap

    def summary(self) -> str:
        """One line for a tooltip or the grading status, e.g. ``3/4 key phrases (75%)``."""
        if self.phrases:
            covered = sum(1 for p in self.phrases if p.covered)
            return (
                f"{covered}/{len(self.phrases)} key phrases "
                f"({round(100 * (self.phrase_coverage or 0))}%)"
            )
        if self.answer_overlap is not None:
            return f"{round(100 * self.answer_overlap)}% of the model answer's words"
        return "nothing to compare with"

    def payload(self) -> dict[str, Any]:
        """The JSON-ready shape the answer-side panel (and a template) reads."""
        feedback = self.feedback.payload() if self.feedback is not None else None
        return {
            "phrases": [
                {
                    "phrase": p.phrase,
                    "covered": p.covered,
                    "score": round(p.score, 2),
                    "how": p.how,
                }
                for p in self.phrases
            ],
            "phrase_coverage": _rounded(self.phrase_coverage),
            "answer_overlap": _rounded(self.answer_overlap),
            "score": _rounded(self.score),
            "similarity": _rounded(self.similarity),
            "feedback": feedback,
            "summary": self.summary(),
        }

    def with_paraphrases(self, accepted: dict[str, float]) -> CoverageReport:
        """A copy with the missed phrases in ``accepted`` marked covered by meaning."""
        phrases = tuple(
            (
                replace(p, covered=True, how="meaning")
                if not p.covered and p.phrase in accepted
                else p
            )
            for p in self.phrases
        )
        return replace(self, phrases=phrases)


def _rounded(value: Optional[float]) -> Optional[float]:
    return None if value is None else round(value, 3)


class KeyPhraseCoverage:
    """Tier 1: which key phrases a transcript covered, by word overlap.

    Args:
        threshold: Share of a phrase's content words that must be heard for it to count
            (``0.6``: two of three words, three of four).
        normaliser: How texts become comparable stems.
    """

    def __init__(
        self, threshold: float = 0.6, normaliser: Optional[TextNormaliser] = None
    ) -> None:
        self._threshold = min(1.0, max(0.0, threshold))
        self._normaliser = normaliser or TextNormaliser()

    def check(self, transcript: str, answer: ModelAnswer) -> CoverageReport:
        """Compare ``transcript`` with ``answer`` and return the report."""
        heard = set(self._normaliser.stems(transcript, content_only=False))
        phrases = tuple(self._phrase(phrase, heard) for phrase in answer.key_phrases)
        overlap = None
        if answer.text:
            expected = set(self._normaliser.stems(answer.text))
            overlap = len(expected & heard) / len(expected) if expected else None
        return CoverageReport(phrases=phrases, answer_overlap=overlap)

    def _phrase(self, phrase: str, heard: set[str]) -> PhraseResult:
        wanted = self._normaliser.stems(phrase)
        if not wanted:
            return PhraseResult(phrase, False, 0.0)
        score = sum(1 for stem in wanted if stem in heard) / len(wanted)
        covered = score >= self._threshold
        return PhraseResult(phrase, covered, score, "words" if covered else "")
