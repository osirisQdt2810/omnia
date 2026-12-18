"""One card template's Level 2, read from its table (:class:`LevelTwoSpec`, :class:`AnswerTarget`).

Pure: no ``aqt``/``anki`` imports. Stored under the template's ``level_two`` key::

    [templates.mean2word.level_two]
    entry_stability_days = 30.0       # a card reaches Level 2 from this stability ...
    entry_retrievability = 0.90       # ... and this chance of recall
    move_up_after = 1                 # right answers in a row that move a target up a form
    move_down_after = 1               # misses in a row that move it down one
    choice_miss_to_level_one = true   # a miss at Level 2's choice sends the target back
    miss_grade = "hard"               # or "again": what a miss at Level 2 is graded
    [[templates.mean2word.level_two.targets]]   # at most five
    id = "a"                          # its ladder's key in the card's custom data
    label = "Synonym"                 # shown on the card
    field = "Synonyms"
    items = {mode = "auto"}           # or {mode = "regex", pattern} / {mode = "python", code}
    answer_part = {mode = "auto"}
    sound_field = "Synonyms (audio)"
    no_clip = "tts"                   # or "none"

Absent, Level 2 is off. Anything unreadable reads as its default (ADR-010, ADR-024); a target
without a field is skipped.
"""

from __future__ import annotations

import dataclasses
import string
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Optional

from omnia.plugins.reviewing.word_mastery.extraction import ExtractionRule
from omnia.plugins.reviewing.word_mastery.extraction.sound import SoundFallback
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two.ladder import Ladder

LEVEL_TWO_KEY = "level_two"
#: How many targets a card template may hold: the card's custom data has room for this many
#: ladders (Anki caps it at 100 bytes for every add-on together).
MAX_TARGETS = 5
MISS_HARD = "hard"
MISS_AGAIN = "again"
MISS_GRADES = (MISS_HARD, MISS_AGAIN)
#: The most right answers (or misses) in a row a move may wait for: one digit in the ladder.
MAX_STREAK = 9
_IDS = string.ascii_lowercase
_MAX_DAYS = 36_500.0


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _number(value: Any, default: float, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(low, min(high, float(value)))


@dataclass(frozen=True)
class AnswerTarget:
    """One labelled answer field a Level-2 round may ask (see the module docstring)."""

    id: str
    label: str
    field: str
    items: ExtractionRule = dataclasses.field(default_factory=ExtractionRule)
    answer_part: ExtractionRule = dataclasses.field(default_factory=ExtractionRule)
    sound_field: str = ""
    no_clip: SoundFallback = dataclasses.field(default_factory=SoundFallback)

    @classmethod
    def of(cls, stored: Any, fallback_id: str) -> Optional[AnswerTarget]:
        """Read one stored target; None for one that names no field."""
        if not isinstance(stored, Mapping):
            return None
        name = _text(stored.get("field"))
        if not name:
            return None
        key = _text(stored.get("id"))
        return cls(
            id=key if len(key) == 1 and key in _IDS else fallback_id,
            label=_text(stored.get("label")) or name,
            field=name,
            items=ExtractionRule.of(stored.get("items")),
            answer_part=ExtractionRule.of(stored.get("answer_part")),
            sound_field=_text(stored.get("sound_field")),
            no_clip=SoundFallback.of(stored.get("no_clip")),
        )

    def stored(self) -> dict[str, Any]:
        """The target as a stored table."""
        return {
            "id": self.id,
            "label": self.label,
            "field": self.field,
            "items": self.items.stored(),
            "answer_part": self.answer_part.stored(),
            "sound_field": self.sound_field,
            "no_clip": self.no_clip.mode,
        }


@dataclass(frozen=True)
class LevelTwoSpec:
    """One card template's Level 2 (see the module docstring)."""

    entry_stability_days: float = 30.0
    entry_retrievability: float = 0.90
    targets: tuple[AnswerTarget, ...] = ()
    move_up_after: int = 1
    move_down_after: int = 1
    choice_miss_to_level_one: bool = True
    miss_grade: str = MISS_HARD

    @classmethod
    def of(cls, stored: Any) -> LevelTwoSpec:
        """Read a stored ``level_two`` table leniently (absent: Level 2 is off)."""
        if not isinstance(stored, Mapping):
            return cls()
        d = cls()
        back = stored.get("choice_miss_to_level_one")
        grade = stored.get("miss_grade")
        return cls(
            entry_stability_days=_number(
                stored.get("entry_stability_days"),
                d.entry_stability_days,
                0.0,
                _MAX_DAYS,
            ),
            entry_retrievability=_number(
                stored.get("entry_retrievability"), d.entry_retrievability, 0.0, 1.0
            ),
            targets=cls.read_targets(stored.get("targets")),
            move_up_after=int(_number(stored.get("move_up_after"), 1, 1, MAX_STREAK)),
            move_down_after=int(
                _number(stored.get("move_down_after"), 1, 1, MAX_STREAK)
            ),
            choice_miss_to_level_one=back if isinstance(back, bool) else True,
            miss_grade=grade if grade in MISS_GRADES else MISS_HARD,
        )

    @staticmethod
    def read_targets(stored: Any) -> tuple[AnswerTarget, ...]:
        """The readable targets of a stored list, at most :data:`MAX_TARGETS`, ids unique.

        A target whose id is missing, malformed or already taken gets the first free letter.
        """
        if not isinstance(stored, Sequence) or isinstance(stored, str):
            return ()
        found: list[AnswerTarget] = []
        for item in stored:
            if len(found) == MAX_TARGETS:
                break
            taken = {target.id for target in found}
            free = next(letter for letter in _IDS if letter not in taken)
            target = AnswerTarget.of(item, free)
            if target is None:
                continue
            if target.id in taken:
                target = replace(target, id=free)
            found.append(target)
        return tuple(found)

    @property
    def active(self) -> bool:
        """Level 2 has at least one target to ask."""
        return bool(self.targets)

    def stored(self) -> dict[str, Any]:
        """The spec as a stored ``level_two`` table."""
        return {
            "entry_stability_days": self.entry_stability_days,
            "entry_retrievability": self.entry_retrievability,
            "targets": [target.stored() for target in self.targets],
            "move_up_after": self.move_up_after,
            "move_down_after": self.move_down_after,
            "choice_miss_to_level_one": self.choice_miss_to_level_one,
            "miss_grade": self.miss_grade,
        }

    def ladder(self) -> Ladder:
        """How a target moves on this template's ladder."""
        return Ladder(
            self.move_up_after, self.move_down_after, self.choice_miss_to_level_one
        )
