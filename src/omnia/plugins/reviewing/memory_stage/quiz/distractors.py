"""Wrong options picked from the other notes, the most confusable first (:class:`DistractorPool`, :class:`ScopedPool`)."""

from __future__ import annotations

import bisect
import random
from collections.abc import Iterable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from types import MappingProxyType

from omnia.core.language.notes.text import normalize
from omnia.plugins.reviewing.memory_stage.quiz.text import (
    DISTRACTOR_COUNT,
    SENTENCE_WORDS,
    SENTENCE_WORDS_SLACK,
    SPACES,
    AnswerText,
)


@dataclass(frozen=True)
class _Group:
    """The pool's answers sharing a first letter and a word count, sorted by length."""

    first: str
    words: int
    lengths: tuple[int, ...]
    entries: tuple[tuple[str, str], ...]  # (key, shown), in the order of ``lengths``


class DistractorPool:
    """Other notes' answers, ready to pick the most confusable wrong options from.

    A distractor that is obviously wrong teaches nothing; one that LOOKS like the answer makes
    the learner recall it rather than recognise its shape. A candidate scores a point for each
    of: the same first letter, the same number of words (a phrasal verb among phrasal verbs),
    a similar length (within ``length_slack`` characters, or 30 % of the answer). A sentence
    (:data:`SENTENCE_WORDS` words or more) is not recognised by its first letter: its
    candidates score two points for a word count within 30 % of its own instead.

    Built once per note type and review session, so picking costs no pass over the pool: the
    answers are grouped by (first letter, word count) and sorted by length, which makes every
    group's score known from its key plus one ``bisect`` for the length window. Only the best
    tier is then drawn from — a seeded sample of at most ``cap`` of it, walked until enough
    usable options are found — and lower tiers only when it runs short. Never offered: the
    answer itself, any of its accepted spellings or case variants, an excluded option, or the
    same option twice.
    """

    def __init__(
        self, texts: Iterable[str], *, cap: int = 64, length_slack: int = 2
    ) -> None:
        """Index ``texts`` (plain-text answers; empty and duplicate ones are dropped)."""
        self._cap = cap
        self._slack = length_slack
        found: dict[tuple[str, int], list[tuple[int, str, str]]] = {}
        seen: set[str] = set()
        for text in texts:
            shown = SPACES.sub(" ", text).strip()
            key = normalize(shown)
            if not key or key in seen:
                continue
            seen.add(key)
            found.setdefault((key[0], len(key.split())), []).append(
                (len(key), key, shown)
            )
        groups = []
        for (first, words), items in sorted(found.items()):
            items.sort()
            groups.append(
                _Group(
                    first,
                    words,
                    tuple(length for length, _key, _shown in items),
                    tuple((key, shown) for _length, key, shown in items),
                )
            )
        self._groups = tuple(groups)
        self._size = len(seen)

    def __len__(self) -> int:
        return self._size

    def pick(
        self,
        answer: AnswerText,
        seed: str,
        *,
        count: int = DISTRACTOR_COUNT,
        exclude: Iterable[str] = (),
        excluded_keys: AbstractSet[str] = frozenset(),
    ) -> list[str]:
        """Up to ``count`` distractors; fewer when the pool has fewer usable ones.

        Args:
            answer: The answer to keep out and to compare candidates with.
            seed: Varies the pick between reviews; the same seed gives the same pick.
            exclude: Options already chosen (from the choices field), kept out as well.
            excluded_keys: More to keep out, already normalised (:func:`normalize`): a set
                built once and reused for many picks is not normalised again each time.
        """
        taken = set(answer.accepted()) | {normalize(e) for e in exclude} | excluded_keys
        target = normalize(answer.shown)
        if not target or count <= 0:
            return []
        rng = random.Random(seed)
        picked: list[str] = []
        for tier in self._tiers(target):
            for key, shown in self._draw(tier, rng):
                if key not in taken:
                    taken.add(key)
                    picked.append(shown)
                    if len(picked) == count:
                        return picked
        return picked

    def _tiers(self, target: str) -> list[list[tuple[_Group, int, int]]]:
        """Slices ``(group, lo, hi)`` of the pool by score, best first (empty tiers dropped)."""
        slack = max(self._slack, round(len(target) * 0.3))
        low, high = len(target) - slack, len(target) + slack
        first, words = target[0], len(target.split())
        sentence = words >= SENTENCE_WORDS
        word_slack = round(words * SENTENCE_WORDS_SLACK)
        tiers: list[list[tuple[_Group, int, int]]] = [[], [], [], []]
        for group in self._groups:
            if sentence:
                base = 2 * int(abs(group.words - words) <= word_slack)
            else:
                base = int(group.first == first) + int(group.words == words)
            lo = bisect.bisect_left(group.lengths, low)
            hi = bisect.bisect_right(group.lengths, high)
            if hi > lo:
                tiers[3 - base - 1].append((group, lo, hi))
            for start, end in ((0, lo), (hi, len(group.lengths))):
                if end > start:
                    tiers[3 - base].append((group, start, end))
        return [tier for tier in tiers if tier]

    def _draw(
        self, tier: Sequence[tuple[_Group, int, int]], rng: random.Random
    ) -> Iterable[tuple[str, str]]:
        """The tier's entries: a seeded sample of at most ``cap`` first, then the rest."""
        sizes = [hi - lo for _group, lo, hi in tier]
        total = sum(sizes)
        offsets = [0]
        for size in sizes:
            offsets.append(offsets[-1] + size)
        sampled = rng.sample(range(total), min(total, self._cap))
        order = sampled if total <= self._cap else [*sampled, *range(total)]
        for flat in order:
            slot = bisect.bisect_right(offsets, flat) - 1
            group, lo, _hi = tier[slot]
            yield group.entries[lo + flat - offsets[slot]]


class ScopedPool:
    """A :class:`DistractorPool` that knows each answer's group and distinct value.

    Built from rows ``(answer, group, distinct)``, one per note. A pick never offers an
    answer whose note shares the asked note's distinct value (two answers to questions on the
    same topic are often both right), and draws from the notes of the same group first (a
    wrong option from the same interview section is the confusable one), then from the whole
    pool. An empty group or distinct value never forms a group: it scopes nothing.

    Everything is indexed in the constructor, which runs off the main thread when the pool is
    warmed: every group's own pool (the whole pool itself when one group holds every row) and
    every distinct value's normalised answers, so a pick normalises and indexes nothing.
    """

    def __init__(self, rows: Iterable[tuple[str, str, str]], *, cap: int = 64) -> None:
        """Index ``rows`` of plain-text ``(answer, group, distinct)``."""
        by_group: dict[str, list[str]] = {}
        by_distinct: dict[str, set[str]] = {}
        answers: list[str] = []
        for answer, group, distinct in rows:
            answers.append(answer)
            group_key, distinct_key, answer_key = (
                normalize(group),
                normalize(distinct),
                normalize(answer),
            )
            if group_key:
                by_group.setdefault(group_key, []).append(answer)
            if distinct_key and answer_key:
                by_distinct.setdefault(distinct_key, set()).add(answer_key)
        self._whole = DistractorPool(answers, cap=cap)
        self._groups = {
            key: (
                self._whole
                if len(members) == len(answers)
                else DistractorPool(members, cap=cap)
            )
            for key, members in by_group.items()
        }
        self._distinct = {key: frozenset(keys) for key, keys in by_distinct.items()}

    def __len__(self) -> int:
        return len(self._whole)

    @property
    def groups(self) -> Mapping[str, DistractorPool]:
        """Each normalised group value's pool (read-only view, for inspection)."""
        return MappingProxyType(self._groups)

    def pick(
        self,
        answer: AnswerText,
        seed: str,
        *,
        count: int = DISTRACTOR_COUNT,
        exclude: Iterable[str] = (),
        group: str = "",
        distinct: str = "",
    ) -> list[str]:
        """Up to ``count`` distractors: the same group's first, then anyone's.

        Args:
            answer: The answer to keep out and to compare candidates with.
            seed: Varies the pick between reviews; the same seed gives the same pick.
            exclude: Options already chosen, kept out as well.
            group: The asked note's group value (empty: no group).
            distinct: The asked note's distinct value (empty: nothing is kept out for it).
        """
        exclude = list(exclude)
        same_distinct = self._distinct.get(normalize(distinct), frozenset())
        scoped = self._groups.get(normalize(group))
        picked: list[str] = []
        if scoped is not None:
            picked = scoped.pick(
                answer, seed, count=count, exclude=exclude, excluded_keys=same_distinct
            )
            if scoped is self._whole:
                return picked
        if len(picked) < count:
            picked += self._whole.pick(
                answer,
                seed,
                count=count - len(picked),
                exclude=[*exclude, *picked],
                excluded_keys=same_distinct,
            )
        return picked
