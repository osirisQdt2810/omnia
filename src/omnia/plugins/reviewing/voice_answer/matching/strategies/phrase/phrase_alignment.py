"""A phrase or sentence target, aligned over what was said (pure).

:class:`PhraseAlignment` runs a semi-global alignment (Smith–Waterman-style local on the
transcript, global on the target) of the target's words over the transcript's:

* order is kept: the target's words must appear in the transcript in their order;
* a transcript word left out of the alignment inside it (a false start, a repeat) costs
  little (:data:`INSERTION`); words before and after it cost nothing;
* a target word not said costs :data:`DELETION`;
* two words pair when they score the request's ``word_match`` (:data:`~...tokens.ACCEPT` by
  default) or more (spelling and sound), and
  the pair earns its score;
* so do a run of target words and one transcript word, or one target word and a run of
  transcript words, written together (:class:`~...tokens.SpanScorer`: "lobsterpot" for
  "lobster pot", "ice cream" for "icecream"); each target word the pair covers earns its score.

From the best alignment come the **coverage** (target words matched ÷ target words) and the
**extra-token ratio** (transcript words not matched ÷ target words). The phrase is said when
coverage >= ``min_coverage``; then extras above ``extra_token_cap`` make it
:data:`~..strategy.AMBIGUOUS`, a repair makes it :data:`~..strategy.SELF_CORRECTED`, and
otherwise it is :data:`~..strategy.FLUENT`. A repair is one of:

* a **restart** right before the alignment: a run that opens the target again — at least two
  of its words in order, or its words up to its first content word ("shopping" for "shopping
  cart", never a lone "the") — perhaps trailing off in near misses of the words after ("cat
  sa… cat sat"); runs back to back count one each, anything else before them does not;
* a **wrong try inside** it: a skipped word that is a near miss of the target word after it
  ("the cat sap sat", :data:`NEAR_MISS`) or says an earlier target word again; any other word
  put in ("the big cat sat") is a variant, not a correction;
* a **repair cue** between a try and the alignment ("trolley, no, shopping cart"); one after a
  correct answer ("the cat sat, sorry, the cat sat") or with no try before it is not.

Restarts count as tries: more than ``max_attempts`` is :data:`~..strategy.AMBIGUOUS` too.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass

from omnia.plugins.reviewing.voice_answer.matching.coverage import STOPWORDS
from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import (
    AMBIGUOUS,
    FAIL,
    FLUENT,
    REASON_NOT_SAID,
    REASON_SAID,
    REASON_TOO_LONG,
    REASON_TOO_MANY_ATTEMPTS,
    SELF_CORRECTED,
    MatchRequest,
    MatchResult,
    TargetMatcher,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    SpanScorer,
    TokenScorer,
    levenshtein_ratio,
)

#: What a transcript word skipped inside the alignment costs (a pair earns up to 1.0).
INSERTION = 0.1
#: What a target word not said costs.
DELETION = 1.0
#: How alike a word must be to a target word to be a try at it gone wrong ("sap" for "sat",
#: 0.67), never another word ("down" for "on", 0.5).
NEAR_MISS = 0.6
_NONE = float("-inf")
#: How an alignment cell was reached when no pair was made there.
_DELETED = "deleted"
_INSERTED = "inserted"


@dataclass(frozen=True)
class AlignedPair:
    """Target words ``[target, target_end)`` said as transcript words ``[heard, heard_end)``:
    one to one, or a run of either side written as one word."""

    target: int
    target_end: int
    heard: int
    heard_end: int
    score: float

    @property
    def words(self) -> int:
        """The target words it covers."""
        return self.target_end - self.target


@dataclass(frozen=True)
class _Alignment:
    """The best alignment: which transcript words each matched target word paired with."""

    pairs: tuple[AlignedPair, ...]

    @property
    def span(self) -> tuple[int, int]:
        return (self.pairs[0].heard, self.pairs[-1].heard_end)

    @property
    def covered(self) -> int:
        """Target words matched."""
        return sum(pair.words for pair in self.pairs)

    @property
    def earned(self) -> float:
        """Each matched target word's score, summed."""
        return sum(pair.score * pair.words for pair in self.pairs)

    def used(self) -> tuple[int, ...]:
        """The transcript words the pairs took, in order."""
        return tuple(
            i for pair in self.pairs for i in range(pair.heard, pair.heard_end)
        )

    def inserted(self) -> int:
        """Transcript words skipped between the first and the last pair."""
        start, end = self.span
        return (end - start) - len(self.used())


class PhraseAlignment(TargetMatcher):
    """The phrase strategy described in the module docstring."""

    def __init__(self, scorer: TokenScorer, strategy: str = "") -> None:
        self._scorer = scorer
        self._spans = SpanScorer(scorer)
        self._strategy = strategy

    def match(self, request: MatchRequest) -> MatchResult:
        """The verdict on a multi-word ``request.target``."""
        target, heard = request.target, request.transcript_tokens
        limits = request.settings
        accept = limits.word_match
        alignment = self._align(target, heard, accept)
        if alignment is None:
            return self._result(FAIL, REASON_NOT_SAID)
        coverage = alignment.covered / len(target)
        score = alignment.earned / len(target)
        if coverage < limits.min_coverage:
            return self._result(FAIL, REASON_NOT_SAID, score, coverage)
        restarts = self._restarts(target, heard, alignment.span[0], accept)
        attempts = 1 + restarts
        kept = alignment.used()
        extra = (len(heard) - len(kept)) / len(target)
        repaired = (
            restarts
            or self._wrong_try_inside(alignment, target, heard, accept)
            or self._cued(request.cues, heard, alignment.span[0])
        )
        verdict, reason = (SELF_CORRECTED if repaired else FLUENT), REASON_SAID
        if attempts > limits.max_attempts:
            verdict, reason = AMBIGUOUS, REASON_TOO_MANY_ATTEMPTS
        elif extra > limits.extra_token_cap:
            verdict, reason = AMBIGUOUS, REASON_TOO_LONG
        return self._result(
            verdict, reason, score, coverage, attempts, alignment.span, kept
        )

    def pairs(
        self, target: tuple[str, ...], heard: tuple[str, ...], accept: float
    ) -> tuple[AlignedPair, ...]:
        """The best alignment of ``target`` over ``heard`` pairing words that score ``accept``
        or more, its pairs in order (none when no word pairs); the Acoustic check reads its
        aligned stretches from them."""
        alignment = self._align(target, heard, accept)
        return alignment.pairs if alignment is not None else ()

    def _result(
        self,
        verdict: str,
        reason: str,
        score: float = 0.0,
        coverage: float = 0.0,
        attempts: int = 0,
        span: tuple[int, int] | None = None,
        kept: tuple[int, ...] = (),
    ) -> MatchResult:
        return MatchResult(
            verdict, score, coverage, attempts, span, reason, self._strategy, kept
        )

    def _restarts(
        self, target: tuple[str, ...], heard: tuple[str, ...], start: int, accept: float
    ) -> int:
        """Restarts right before the alignment (``heard[:start]``), back to back: each a run
        that opens the target (:meth:`_opens`) and may trail off in near misses of the words
        after ("the cat… the cat sat": one; "cat sa… cat sat": one)."""
        restarts = 0
        end = start
        while end > 0:
            begin = next(
                (
                    k
                    for k in range(end - 1, -1, -1)
                    if self._try_at(target, heard[k:end], accept)
                ),
                None,
            )
            if begin is None:
                break
            restarts += 1
            end = begin
        return restarts

    def _try_at(
        self, target: tuple[str, ...], run: tuple[str, ...], accept: float
    ) -> bool:
        """Whether ``run`` is one try at the target: it opens it, then each word after is
        the next target word or a near miss of it."""
        opened = self._opens(target, run, accept)
        if not opened:
            return False
        rest = run[opened:]
        if len(rest) > len(target) - opened:
            return False
        return all(
            self._near_miss(target[opened + i], word) for i, word in enumerate(rest)
        )

    def _opens(
        self, target: tuple[str, ...], run: tuple[str, ...], accept: float
    ) -> int:
        """How many of ``run``'s first words say the target's first words, when that many
        open it again (at least two, or up to its first content word); else 0."""
        said = 0
        while (
            said < min(len(run), len(target))
            and self._scorer.score(target[said], run[said]) >= accept
        ):
            said += 1
        content = next(
            (i + 1 for i, word in enumerate(target) if word not in STOPWORDS),
            len(target),
        )
        return said if said >= min(2, len(target)) or said >= content else 0

    def _wrong_try_inside(
        self,
        alignment: _Alignment,
        target: tuple[str, ...],
        heard: tuple[str, ...],
        accept: float,
    ) -> bool:
        """Whether a word skipped inside the alignment is a try gone wrong: a near miss of the
        target word after it, or an earlier target word said again."""
        for before, after in zip(alignment.pairs, alignment.pairs[1:], strict=False):
            following = target[after.target]
            earlier = target[: after.target]
            for word in heard[before.heard_end : after.heard]:
                if self._near_miss(following, word) or any(
                    self._scorer.score(said, word) >= accept for said in earlier
                ):
                    return True
        return False

    def _near_miss(self, target: str, word: str) -> bool:
        """Whether ``word`` is a try at ``target`` gone wrong: close by its score, or by its
        spelling alone (a word cut off, "sa" for "sat", has no sound of its own to compare). A
        pair scored 0 is another form of a word whose forms do not count: never a try.
        """
        score = self._scorer.score(target, word)
        return score >= NEAR_MISS or (
            score > 0 and levenshtein_ratio(target, word) >= NEAR_MISS
        )

    @staticmethod
    def _cued(cues: tuple[int, ...], heard: tuple[str, ...], start: int) -> bool:
        """Whether a repair cue stands between a try and the alignment: at or before its
        start, with a word before it that is no stopword."""
        return any(
            0 < cue <= start and any(word not in STOPWORDS for word in heard[:cue])
            for cue in cues
        )

    def _align(
        self, target: tuple[str, ...], heard: tuple[str, ...], accept: float
    ) -> _Alignment | None:
        """The best semi-global alignment, or None when no word pairs at all."""
        n, m = len(target), len(heard)
        if not n or not m:
            return None
        # best[i][j]: the best score aligning target[:i] ending at or before heard[j-1]; how
        # it got there in step[i][j] (a pair, or None for a word skipped). A row 0 of zeros
        # lets the alignment start anywhere in the transcript at no cost.
        best = [[0.0] * (m + 1)] + [[_NONE] * (m + 1) for _ in range(n)]
        step: list[list[AlignedPair | str | None]] = [
            [None] * (m + 1) for _ in range(n + 1)
        ]
        for i in range(1, n + 1):
            best[i][0] = -DELETION * i
            step[i][0] = _DELETED
            for j in range(1, m + 1):
                best[i][j], step[i][j] = best[i - 1][j] - DELETION, _DELETED
                # Ties go to a skipped transcript word, then to a pair (the one to one first).
                if best[i][j - 1] - INSERTION >= best[i][j]:
                    best[i][j], step[i][j] = best[i][j - 1] - INSERTION, _INSERTED
                for words, said in self._spans.shapes:
                    if words > i or said > j:
                        continue
                    pair = self._spans.score(target[i - words : i], heard[j - said : j])
                    earned = best[i - words][j - said] + pair * words
                    paired = isinstance(step[i][j], AlignedPair)
                    if pair >= accept and (
                        earned > best[i][j] or (earned == best[i][j] and not paired)
                    ):
                        best[i][j] = earned
                        step[i][j] = AlignedPair(i - words, i, j - said, j, pair)
        end = max(range(m + 1), key=lambda j: best[n][j])
        pairs = self._trace(step, n, end)
        return _Alignment(tuple(reversed(pairs))) if pairs else None

    @staticmethod
    def _trace(
        step: list[list[AlignedPair | str | None]], i: int, j: int
    ) -> list[AlignedPair]:
        """Walk back from ``step[i][j]``, collecting the pairs (last first)."""
        pairs: list[AlignedPair] = []
        while i > 0 and j > 0:
            move = step[i][j]
            if isinstance(move, AlignedPair):
                pairs.append(move)
                i, j = move.target, move.heard
            elif move == _INSERTED:
                j -= 1
            else:
                i -= 1
        return pairs
