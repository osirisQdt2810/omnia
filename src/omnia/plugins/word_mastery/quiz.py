"""Pure text logic of the answer overlay: what the answer is, its hint, its options.

No ``aqt``/``anki`` imports. The overlay (:mod:`.overlay`) asks any note type a question built
from three of its fields, so everything here works on the PLAIN text of a field
(:func:`omnia.core.lang.strip_markup` has already run) and never on markup.

* :class:`AnswerText` — the answer a learner must recall: how a typed attempt is compared with
  it, which other spellings count as "the answer", and its letter hint (``g___ u_``).
* :class:`CueMasker` — hides the answer inside a hint field that happens to contain it, in any
  inflection ("gave up" in a hint for "give up", "l'homme" in a hint for "homme").
* :class:`ChoiceList` — reads a field of wrong options, in the three shapes people write them.
* :class:`DistractorPool` — when no options are written, picks wrong answers from the other
  notes of the same note type, the most confusable first.

Everything random is SEEDED: the same card on the same review shows the same options in the
same order, however often it is redrawn, while the next review changes them.
"""

from __future__ import annotations

import bisect
import hashlib
import json
import random
import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.lang.word_forms import (
    DEFAULT_DEINFLECTOR,
    UNAMBIGUOUS_IRREGULAR,
    Deinflector,
)

#: How many wrong options a multiple choice shows.
DISTRACTOR_COUNT = 3

# Separators between the accepted spellings of one answer: "colour; color", "big / large".
# Never a comma: "Yes, please" and "1,000" are ONE answer, and accepting "yes" or "1" for them
# would grade a wrong answer Good.
_VARIANT_SPLIT = re.compile(r";|\s/\s")
# The separators a written list of options may use: "a || b || c", or one per line.
_PIPE_SPLIT = re.compile(r"\s*\|\|\s*")
# Typographic apostrophes are read as the plain one everywhere.
_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'"})
# A word, apostrophes inside it included: "don't", "l'homme", "rock'n'roll".
_TOKEN = re.compile(r"\w+(?:'\w+)*", re.UNICODE)
_SPACES = re.compile(r"\s+")
# Anything but a letter, a digit or a space (``\w`` minus the underscore): punctuation.
_NOT_A_LETTER = re.compile(r"[^\w\s]|_", re.UNICODE)
# What may stand between two words of a multi-word answer found inside a hint: spaces or a
# hyphen ("give-up" is still "give up"), nothing else (a comma ends the phrase).
_JOINER = re.compile(r"[\s\-]*")
_MASK = "_"


def seeded_order(items: Iterable[str], seed: str) -> list[str]:
    """``items`` in a pseudo-random order that depends only on ``seed`` and the items.

    ``hashlib``, not ``hash()``: Python salts ``hash`` per process, and the order must be the
    same after a restart (the card is redrawn when the learner comes back to it).
    """
    return sorted(
        items, key=lambda item: hashlib.sha1(f"{seed}\x1f{item}".encode()).hexdigest()
    )


def normalize(text: str) -> str:
    """``text`` as compared: case-folded, accents kept, punctuation dropped, spaces collapsed.

    Accents are KEPT (``café`` is not ``cafe``): in Vietnamese or French an accent is a
    different word. Punctuation is dropped so "give up!" and "give up" are the same answer, and
    an apostrophe is removed rather than spaced, so "don't" stays one word ("dont").
    """
    folded = unicodedata.normalize("NFC", text).translate(_APOSTROPHES).casefold()
    letters = _NOT_A_LETTER.sub(" ", folded.replace("'", ""))
    return _SPACES.sub(" ", letters).strip()


def _letters_hint(text: str) -> str:
    """Every word of ``text`` reduced to its first letter, the rest of its letters underscored.

    Apostrophes and hyphens stay where they are: ``don't`` → ``d__'_``.
    """

    def hint(match: re.Match[str]) -> str:
        word = match.group(0)
        return word[0] + "".join(c if c == "'" else _MASK for c in word[1:])

    return _TOKEN.sub(hint, text.translate(_APOSTROPHES))


@dataclass(frozen=True)
class AnswerText:
    """The answer a learner must recall, as plain text.

    Attributes:
        text: The answer field's plain text (``"give up"``, ``"colour; color"``).
    """

    text: str

    @property
    def shown(self) -> str:
        """The answer as displayed: the text with its spacing tidied."""
        return _SPACES.sub(" ", self.text).strip()

    @property
    def is_empty(self) -> bool:
        """Nothing to recall: the field is empty (or held only markup)."""
        return not normalize(self.text)

    def accepted(self) -> frozenset[str]:
        """Every normalised string that counts as this answer.

        The whole answer, and each part of it separated by ``;`` or a spaced slash: a field
        holding "colour; color" accepts either spelling, and the whole string too. A comma
        does NOT separate spellings (see :data:`_VARIANT_SPLIT`).
        """
        parts = [self.text, *_VARIANT_SPLIT.split(self.text)]
        return frozenset(p for p in (normalize(part) for part in parts) if p)

    def matches(self, typed: str) -> bool:
        """``typed`` is this answer, ignoring case, spacing and punctuation."""
        attempt = normalize(typed)
        return bool(attempt) and attempt in self.accepted()

    def letter_cue(self) -> str:
        """The automatic hint: each word's first letter, the rest as underscores.

        ``give up`` → ``g___ u_``. Only the first accepted spelling is hinted: a hint for
        "colour; color" spelling out both would give the answer away.
        """
        first = _VARIANT_SPLIT.split(self.shown, maxsplit=1)[0]
        return _SPACES.sub(" ", _letters_hint(first)).strip()


@dataclass(frozen=True)
class CueMasker:
    """Hides the answer inside a hint that contains it — in any inflection.

    A cue field is often a definition or an example that names the answer itself ("to give up:
    she gave up smoking"). Shown as is, the hint is the answer. Every run of the hint's words
    that is the answer, word for word up to inflection, is replaced by its letter hint
    (``gave up`` → ``g___ u_``): the surface the author wrote is what gets masked, so the
    number of letters still matches.

    Words are read with their apostrophes (``don't`` is one word, as in :func:`normalize`). A
    word with an elided article or pronoun in front (``l'homme``, ``d'accord``) also matches
    by what follows the apostrophe, and only that part is masked: ``l'h____``.

    Inflection is the shared de-inflector's (``core.lang.word_forms``), used in both directions
    as smart-notes' cloze tool does: the answer's words through the table WITHOUT the
    ambiguous irregulars (an answer "left" must not hide every "leave"), the hint's words
    through the full one (a "leave" answer still hides "left").
    """

    answer_forms: Deinflector = field(
        default_factory=lambda: Deinflector(irregular=UNAMBIGUOUS_IRREGULAR)
    )
    hint_forms: Deinflector = DEFAULT_DEINFLECTOR

    def mask(self, hint: str, answer: AnswerText) -> str:
        """``hint`` with every occurrence of ``answer`` masked."""
        masked = hint.translate(_APOSTROPHES)
        for spelling in sorted(answer.accepted(), key=len, reverse=True):
            masked = self._mask_one(masked, spelling)
        return masked if masked != hint.translate(_APOSTROPHES) else hint

    def contains(self, hint: str, answer: AnswerText) -> bool:
        """``hint`` names ``answer`` somewhere (so showing it unmasked would give it away)."""
        return self.mask(hint, answer) != hint

    def _mask_one(self, hint: str, spelling: str) -> str:
        targets = [set(self.answer_forms.variants(w)) for w in spelling.split()]
        if not targets:
            return hint
        words = list(_TOKEN.finditer(hint))
        out: list[str] = []
        cursor = index = 0
        while index <= len(words) - len(targets):
            start = self._run_start(hint, words[index : index + len(targets)], targets)
            if start is None:
                index += 1
                continue
            end = words[index + len(targets) - 1].end()
            out += [hint[cursor:start], _letters_hint(hint[start:end])]
            cursor = end
            index += len(targets)
        return "".join([*out, hint[cursor:]])

    def _run_start(
        self, hint: str, run: Sequence[re.Match[str]], targets: Sequence[set[str]]
    ) -> Optional[int]:
        """Where the answer starts if ``run`` is it, else None."""
        start = None
        for position, (word, target) in enumerate(zip(run, targets, strict=True)):
            if position and not _JOINER.fullmatch(
                hint[run[position - 1].end() : word.start()]
            ):
                return None
            offset = self._match_offset(word.group(0), target, elided=position == 0)
            if offset is None:
                return None
            if position == 0:
                start = word.start() + offset
        return start

    def _match_offset(
        self, word: str, target: set[str], *, elided: bool
    ) -> Optional[int]:
        """0 when ``word`` is a form of the target, the elision's length when only its tail is."""
        if target & set(self.hint_forms.variants(normalize(word))):
            return 0
        head, apostrophe, tail = word.partition("'")
        if (
            elided
            and apostrophe
            and tail
            and target & set(self.hint_forms.variants(normalize(tail)))
        ):
            return len(head) + 1
        return None


class ChoiceList:
    """Reads the wrong options a choices field holds.

    Three shapes are read, the first that applies:

    * JSON: a list, an object with an ``options`` list, or AnkiVocabulary's quiz field
      ``{"usage": {"options": [...]}}``;
    * ``give in || give out || take up``;
    * one option per line.
    """

    @classmethod
    def parse(cls, text: str) -> Optional[list[str]]:
        """The options, deduplicated in order; ``[]`` for an empty field; None: unreadable.

        Unreadable means the field was written but yields nothing usable: JSON that does not
        parse, or parses without an options list. The setup check counts those.
        """
        stripped = text.strip()
        if not stripped:
            return []
        if stripped[0] in "[{":
            return cls._from_json(stripped)
        if "||" in stripped:
            parts = _PIPE_SPLIT.split(stripped)
        else:
            parts = stripped.splitlines()
        options = cls._clean(parts)
        return options or None

    @classmethod
    def _from_json(cls, text: str) -> Optional[list[str]]:
        try:
            data: Any = json.loads(text)
        except ValueError:
            return None
        if isinstance(data, dict):
            usage = data.get("usage")
            data = data.get(
                "options", usage.get("options") if isinstance(usage, dict) else None
            )
        if not isinstance(data, list):
            return None
        options = cls._clean(item for item in data if isinstance(item, str))
        return options or None

    @staticmethod
    def _clean(parts: Iterable[str]) -> list[str]:
        seen: set[str] = set()
        options = []
        for part in parts:
            option = _SPACES.sub(" ", part).strip()
            key = normalize(option)
            if key and key not in seen:
                seen.add(key)
                options.append(option)
        return options

    @staticmethod
    def without_answer(options: Iterable[str], answer: AnswerText) -> list[str]:
        """``options`` minus every one that IS the answer (any accepted spelling, any case)."""
        accepted = answer.accepted()
        return [option for option in options if normalize(option) not in accepted]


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
    a similar length (within ``length_slack`` characters, or 30 % of the answer).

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
            shown = _SPACES.sub(" ", text).strip()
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
    ) -> list[str]:
        """Up to ``count`` distractors; fewer when the pool has fewer usable ones.

        Args:
            answer: The answer to keep out and to compare candidates with.
            seed: Varies the pick between reviews; the same seed gives the same pick.
            exclude: Options already chosen (from the choices field), kept out as well.
        """
        taken = set(answer.accepted()) | {normalize(e) for e in exclude}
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
        tiers: list[list[tuple[_Group, int, int]]] = [[], [], [], []]
        for group in self._groups:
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
