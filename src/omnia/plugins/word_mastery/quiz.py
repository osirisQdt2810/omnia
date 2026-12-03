"""Pure text logic of the answer overlay: what the answer is, its hint, its options.

No ``aqt``/``anki`` imports. The overlay (:mod:`.overlay`) asks any note type a question built
from three of its fields, so everything here works on the PLAIN text of a field
(:func:`omnia.core.lang.strip_markup` has already run) and never on markup.

* :class:`AnswerText` — the answer a learner must recall: how a typed attempt is compared with
  it, which other strings count as "the answer", and its letter hint (``g___ u_``).
* :class:`CueMasker` — hides the answer inside a hint field that happens to contain it, in any
  inflection ("gave up" in a hint for "give up").
* :class:`ChoiceList` — reads a field of wrong options, in the three shapes people write them.
* :class:`DistractorPicker` — when no options are written, picks wrong answers from the other
  notes of the same note type, the most confusable first.

Everything random is SEEDED (:func:`seeded_order`): the same card on the same review shows the
same options in the same order, however often it is redrawn, while the next review changes them.
"""

from __future__ import annotations

import hashlib
import json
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

# Separators between the accepted spellings of one answer: "big; large", "colour, color".
_VARIANT_SPLIT = re.compile(r"[;,]")
# The separators a written list of options may use: "a || b || c", or one per line.
_PIPE_SPLIT = re.compile(r"\s*\|\|\s*")
_WORD = re.compile(r"\w+", re.UNICODE)
_SPACES = re.compile(r"\s+")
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
    an apostrophe does not split "don't" into two words.
    """
    folded = unicodedata.normalize("NFC", text).casefold().replace("'", "")
    letters = "".join(c if c.isalnum() or c.isspace() else " " for c in folded)
    return _SPACES.sub(" ", letters).strip()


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

        The whole answer, and each part of it separated by ``;`` or ``,``: a field holding
        "colour; color" accepts either spelling, and the whole string too.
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


def _letters_hint(text: str) -> str:
    """Every word of ``text`` reduced to its first letter plus one underscore per letter left."""
    return _WORD.sub(lambda m: m.group(0)[0] + _MASK * (len(m.group(0)) - 1), text)


@dataclass(frozen=True)
class CueMasker:
    """Hides the answer inside a hint that contains it — in any inflection.

    A cue field is often a definition or an example that names the answer itself ("to give up:
    she gave up smoking"). Shown as is, the hint is the answer. Every run of the hint's words
    that is the answer, word for word up to inflection, is replaced by its letter hint
    (``gave up`` → ``g___ u_``): the surface the author wrote is what gets masked, so the
    number of letters still matches.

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
        masked = hint
        for spelling in sorted(answer.accepted(), key=len, reverse=True):
            masked = self._mask_one(masked, spelling)
        return masked

    def contains(self, hint: str, answer: AnswerText) -> bool:
        """``hint`` names ``answer`` somewhere (so showing it unmasked would give it away)."""
        return self.mask(hint, answer) != hint

    def _mask_one(self, hint: str, spelling: str) -> str:
        targets = [set(self.answer_forms.variants(w)) for w in spelling.split()]
        if not targets:
            return hint
        words = list(_WORD.finditer(hint))
        out: list[str] = []
        cursor = index = 0
        while index <= len(words) - len(targets):
            run = words[index : index + len(targets)]
            if self._is_answer(hint, run, targets):
                start, end = run[0].start(), run[-1].end()
                out += [hint[cursor:start], _letters_hint(hint[start:end])]
                cursor = end
                index += len(targets)
            else:
                index += 1
        return "".join([*out, hint[cursor:]])

    def _is_answer(
        self, hint: str, run: Sequence[re.Match[str]], targets: Sequence[set[str]]
    ) -> bool:
        for position, (word, target) in enumerate(zip(run, targets, strict=True)):
            if not target & set(self.hint_forms.variants(word.group(0))):
                return False
            if position and not _JOINER.fullmatch(
                hint[run[position - 1].end() : word.start()]
            ):
                return False
        return True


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
class DistractorPicker:
    """Picks wrong options from other notes' answers, the most confusable first.

    A distractor that is obviously wrong teaches nothing; one that LOOKS like the answer makes
    the learner recall it rather than recognise its shape. Each candidate scores a point for:

    * the same first letter;
    * the same number of words (a phrasal verb among phrasal verbs);
    * a similar length (within :attr:`length_slack` characters, or 30 % of the answer).

    The best-scoring candidates win; among equals the order is :func:`seeded_order`'s, so the
    same card on the same review gets the same options and the next review may get others.
    Never offered: the answer itself, any of its accepted spellings or case variants, an empty
    string, or the same option twice.

    Attributes:
        count: How many to pick.
        length_slack: The length difference (characters) still counted as similar.
    """

    count: int = DISTRACTOR_COUNT
    length_slack: int = 2

    def pick(
        self,
        answer: AnswerText,
        pool: Iterable[str],
        seed: str,
        *,
        exclude: Iterable[str] = (),
    ) -> list[str]:
        """Up to :attr:`count` distractors from ``pool``; fewer when the pool has fewer.

        Args:
            answer: The answer to keep out and to compare candidates with.
            pool: Candidate answers (other notes' answer fields, plain text).
            seed: Varies the pick between reviews; the same seed gives the same pick.
            exclude: Options already chosen (from the choices field), kept out as well.
        """
        taken = set(answer.accepted()) | {normalize(e) for e in exclude}
        candidates: dict[str, str] = {}
        for text in pool:
            shown = _SPACES.sub(" ", text).strip()
            key = normalize(shown)
            if key and key not in taken and key not in candidates:
                candidates[key] = shown
        target = normalize(answer.shown)
        ranked = seeded_order(candidates, seed)
        ranked.sort(key=lambda key: -self._score(target, key))
        return [candidates[key] for key in ranked[: self.count]]

    def _score(self, target: str, candidate: str) -> int:
        slack = max(self.length_slack, round(len(target) * 0.3))
        return (
            int(candidate[:1] == target[:1])
            + int(len(candidate.split()) == len(target.split()))
            + int(abs(len(candidate) - len(target)) <= slack)
        )
