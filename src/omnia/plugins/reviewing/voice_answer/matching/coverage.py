"""Tier 1 of the spoken-answer check: key-phrase coverage, offline and model-free (pure).

The default check: it needs no runtime, key or network, and its result reads in one line ("3 of
4 key phrases"). It compares WORDS, not meaning:

1. each key phrase (a long answer without key phrases: the whole answer, one unit) is lined up
   with the transcript in order, pairs counting at or above Word match (``line_up``, handed in);
   each key phrase is covered when at least ``threshold`` of it lines up, else it scores 0;
2. shown, never judged, the share of the model answer's content words the transcript used: both
   texts are normalised (NFC, case-folded, punctuation dropped; in English contractions are
   joined, stopwords are dropped and every word is reduced to a crude stem, unless the card's
   "Reduce words to their stem" is off).

The checker adds the strategy's find and the shortcut; ``matching.judging.Judgement`` reads
the report as one verdict and one correctness.

Languages written without spaces between words (Japanese, Chinese, Thai …) cannot be split into
words this way, so for them the report carries no score at all — the transcript is shown, and
nothing is graded.

Paraphrase is invisible to this tier by design; Tier 2 (:mod:`.semantic`) is the one that
hears "over time" for "in the long run".
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import t
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

if TYPE_CHECKING:
    # Only the annotation: the strategies import this module's word rules.
    from omnia.plugins.reviewing.voice_answer.matching.strategies import MatchResult

#: A word in any script; English keeps an inner apostrophe so a contraction stays one word.
_WORD_EN = re.compile(r"[^\W_]+(?:'[^\W_]+)?")
_WORD = re.compile(r"[^\W_]+")


def primary_language(code: str) -> str:
    """``"en-US"`` -> ``"en"``; ``""`` stays ``""`` (no language given)."""
    return code.strip().replace("_", "-").split("-")[0].casefold()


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

#: Languages written without spaces between words: no word split, so no key-phrase score.
UNSPACED_LANGUAGES = frozenset({"ja", "zh", "th", "lo", "km", "my", "bo"})


class Stemmer:
    """A deliberately small English suffix stripper (no dictionary, no dependency).

    Porter's algorithm would be the textbook choice; this keeps only the rules that matter for
    matching spoken answers against written ones — plurals, ``-ed``/``-ing`` with consonant
    doubling, ``-ly``, and the ``-ence``/``-ent`` pairs of a long word ("resilience" /
    "resilient") — and leaves short words alone. Both sides go through the same rules, so a
    stem that is not a real word ("compani") still matches its relatives.
    """

    _MIN_STEM = 3
    #: A noun/adjective pair's endings, taken only off a word that keeps this many letters
    #: ("different" -> "differ", but "student" and "patient" stay whole).
    _PAIRED = ("ence", "ance", "ent", "ant")
    _MIN_PAIRED_STEM = 5

    def stem(self, word: str) -> str:
        """Return ``word``'s stem (lower-case input expected)."""
        word = word.replace("'", "")
        if len(word) <= self._MIN_STEM:
            return word
        word = self._strip_suffix(word)
        for suffix in self._PAIRED:
            if (
                word.endswith(suffix)
                and len(word) - len(suffix) >= self._MIN_PAIRED_STEM
            ):
                word = word[: -len(suffix)]
                break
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
    """Words of a text, normalised; for English also without stopwords, and stemmed.

    Args:
        language: The answer's language code; ``""`` or ``en`` turns the English rules on.
        stemmer: The English stemmer.
        stem: Whether English words are reduced to their stem (off: compared whole).
    """

    def __init__(
        self,
        language: str = "",
        stemmer: Optional[Stemmer] = None,
        *,
        stem: bool = True,
    ) -> None:
        self.english = primary_language(language) in ("", "en")
        self._stemmer = stemmer or Stemmer()
        self._stem = stem

    def words(self, text: str) -> list[str]:
        """Every word of ``text`` (NFC, case-folded, punctuation dropped)."""
        folded = unicodedata.normalize("NFC", text or "").casefold()
        folded = folded.replace("\u2019", "'")
        if not self.english:
            return _WORD.findall(folded)
        return [word.replace("'", "") for word in _WORD_EN.findall(folded)]

    def stems(self, text: str, *, content_only: bool = True) -> list[str]:
        """What ``text`` is compared on: English stems without stopwords, else its words.

        A text made only of stopwords keeps them all, so it still has something to match.
        With stemming off, English words are compared whole (stopwords still dropped).
        """
        words = self.words(text)
        if not self.english:
            return words
        kept = [w for w in words if w not in STOPWORDS] if content_only else words
        if not self._stem:
            return kept or words
        return [self._stemmer.stem(word) for word in (kept or words)]


@dataclass(frozen=True)
class PhraseResult:
    """One unit (a key phrase, or a whole long answer) and whether the spoken answer covered it.

    Attributes:
        phrase: The phrase as the note lists it (a whole answer: its text).
        covered: Whether it counts as said.
        score: Its line-up's score, ``0.0``-``1.0``; 0 below its share; 1.0 accepted by
            meaning.
        how: ``"words"`` (Tier 1 matched it), ``"meaning"`` (Tier 2 accepted a paraphrase),
            or ``""`` when missed.
        meant: Tier 2 found its meaning in the answer, covered by words or not (the spoken
            score then gives it full credit).
    """

    phrase: str
    covered: bool
    score: float
    how: str = ""
    meant: bool = False


@dataclass(frozen=True)
class CoverageReport:
    """Tier 1's verdict on one spoken answer (extended in place by Tiers 2 and 3).

    Attributes:
        phrases: Per key phrase, in the note's order.
        answer_overlap: Share of the model answer's content words used, or None with no
            model answer text.
        similarity: Tier 2's meaning similarity to the model answer, once it ran.
        feedback: Tier 3's verdict, once it ran (see :class:`.llm_feedback.Feedback`).
        unsupported: The language code when the language cannot be split into words (then
            there is no score of any kind), else ``""``.
        attempt: The matching strategy's verdict on a short answer (:mod:`.strategies`:
            fluent, self-corrected, not said, a guess), or None when the answer is no
            single word, phrase or sentence.
        exact: What was heard is the answer word for word (the judge's shortcut).
        found_exactly: The words the strategy found are the answer word for word (its find
            is right).
        whole: :attr:`phrases` is the whole long answer, which has no key phrases.
    """

    phrases: tuple[PhraseResult, ...] = ()
    answer_overlap: Optional[float] = None
    similarity: Optional[float] = None
    feedback: Optional[Any] = field(default=None, compare=False)
    unsupported: str = ""
    attempt: Optional[MatchResult] = None
    exact: bool = False
    found_exactly: bool = False
    whole: bool = False

    @property
    def phrase_coverage(self) -> Optional[float]:
        """Share of key phrases covered, or None when the note lists none."""
        if not self.phrases:
            return None
        return sum(1 for p in self.phrases if p.covered) / len(self.phrases)

    @property
    def summary_score(self) -> Optional[float]:
        """The share :meth:`summary` names: a whole answer's line-up, the key phrases
        covered, else the answer match (None: none of them)."""
        if self.whole:
            return self.phrases[0].score
        if self.phrases:
            return self.phrase_coverage
        return self.answer_match

    @property
    def answer_match(self) -> Optional[float]:
        """How closely a short answer was said: the strategy's score when it accepted the
        answer, else 0; None when the answer is no single target (long, or not checked).
        """
        if self.attempt is None:
            return None
        return self.attempt.score if self.attempt.accepted else 0.0

    @property
    def score(self) -> Optional[float]:
        """The headline number: key-phrase coverage, else word overlap, else None."""
        coverage = self.phrase_coverage
        return coverage if coverage is not None else self.answer_overlap

    def summary(self) -> str:
        """One line for a tooltip or the grading status, e.g. ``3/4 key phrases (75%)``."""
        if self.unsupported:
            return t(
                "The key-phrase check cannot split {language} into words, so "
                "only what you said is shown.",
                "Phần kiểm tra cụm từ khóa không tách được {language} thành từ, nên "
                "chỉ hiện những gì bạn đã nói.",
                language=repr(self.unsupported),
            )
        if self.whole:
            return t(
                "the answer said {percent}%",
                "đã nói {percent}% đáp án",
                percent=round(100 * self.phrases[0].score),
            )
        if self.phrases:
            return t(
                "{covered}/{total} key phrases ({percent}%)",
                "{covered}/{total} cụm từ khóa ({percent}%)",
                covered=sum(1 for p in self.phrases if p.covered),
                total=len(self.phrases),
                percent=round(100 * (self.phrase_coverage or 0)),
            )
        if self.answer_match is not None:
            return t(
                "answer match {percent}%",
                "khớp đáp án {percent}%",
                percent=round(100 * self.answer_match),
            )
        if self.answer_overlap is not None:
            return t(
                "{percent}% of the model answer's words",
                "{percent}% số từ trong đáp án mẫu",
                percent=round(100 * self.answer_overlap),
            )
        return t("nothing to compare with", "không có gì để so sánh")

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
            "unsupported": self.unsupported,
            "attempt": self.attempt.payload() if self.attempt is not None else None,
        }

    def with_paraphrases(self, accepted: dict[str, float]) -> CoverageReport:
        """A copy with the phrases in ``accepted`` marked meant (scoring 1.0), the missed ones
        also covered by meaning."""
        phrases = tuple(
            (
                (
                    replace(p, covered=True, score=1.0, how="meaning", meant=True)
                    if not p.covered
                    else replace(p, score=1.0, meant=True)
                )
                if p.phrase in accepted
                else p
            )
            for p in self.phrases
        )
        return replace(self, phrases=phrases)


def _rounded(value: Optional[float]) -> Optional[float]:
    return None if value is None else round(value, 3)


class KeyPhraseCoverage:
    """Tier 1: which units a transcript covered, each lined up in order.

    Args:
        threshold: The share of a unit's line-up that covers it (below: it scores 0).
        language: The answer's language code (``""``: English rules).
        stem: Whether English words are reduced to their stem for the word overlap.
        line_up: Scores a unit against the transcript, ``(unit, transcript) -> 0..1``
            (``matching.judging.PhraseLineUp.score``); by default nothing of it is heard.
    """

    def __init__(
        self,
        threshold: float = 0.6,
        language: str = "",
        *,
        stem: bool = True,
        line_up: Callable[[str, str], float] = lambda _unit, _transcript: 0.0,
    ) -> None:
        self._threshold = min(1.0, max(0.0, threshold))
        self._language = primary_language(language)
        self._normaliser = TextNormaliser(language, stem=stem)
        self._line_up = line_up

    def check(
        self, transcript: str, answer: ModelAnswer, units: Sequence[str] = ()
    ) -> CoverageReport:
        """Compare ``transcript`` with ``answer``'s ``units`` and return the report."""
        if self._language in UNSPACED_LANGUAGES:
            return CoverageReport(unsupported=self._language)
        phrases = tuple(self._unit(unit, transcript) for unit in units)
        overlap = None
        if answer.text:
            heard = set(self._normaliser.stems(transcript, content_only=False))
            expected = set(self._normaliser.stems(answer.text))
            overlap = len(expected & heard) / len(expected) if expected else None
        return CoverageReport(phrases=phrases, answer_overlap=overlap)

    def _unit(self, unit: str, transcript: str) -> PhraseResult:
        score = self._line_up(unit, transcript)
        # A rounding error never keeps a unit said at its share from being covered.
        if score + 1e-9 < self._threshold or score <= 0:
            return PhraseResult(unit, False, 0.0)
        return PhraseResult(unit, True, score, "words")
