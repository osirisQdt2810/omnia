"""One note type's Memory Stages setup, read from its stored entry: per card template, and shared.

Pure: no ``aqt``/``anki`` imports.

A note-type entry of Memory Stages' ``note_types`` map holds the thresholds its card templates share and one table
per card template (ADR-091)::

    enabled = true
    choice_below = 0.70               # FormPolicy's keys, the cue penalties, the daily cap
    [templates.mean2word]
    answer_field = "Word"             # what the card asks to recall; absent: a self-asking card
    answer_mode = "type"              # or "say"
    choices_field = "Word (quiz)"     # wrong options; absent: other notes' answers
    cue_style = "random"              # or a HintStyle value
    cue_phrases_field = ""            # key phrases a spoken cue hides in the answer
    group_field = ""                  # wrong options from the same group first
    distinct_field = ""               # never a wrong option sharing this value
    swap_from = "Definition"          # at the type form, ask from another field ...
    swap_to = "Example 1"
    swap_share = 0.70                 # ... this share of the reviews
    swap_mask = true                  # with the answer hidden in it
    back_audio = ["Definition", "Example 1", "Example 2"]   # weak, middle, strong
    unlocks_after = "word2mean"       # locked until that card of the note is secure

Everything is optional; anything unreadable reads as its default and stays stored as written
(ADR-010, ADR-024). An entry in the shape before ADR-091 is translated on read
(:class:`~.legacy_entry.LegacyEntry`), one way only.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.plugins.reviewing.word_mastery.quiz import RANDOM, CuePenalties
from omnia.plugins.reviewing.word_mastery.stages.forms import FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.legacy_entry import LegacyEntry

TEMPLATES = "templates"
MODE_TYPE = "type"
MODE_SAY = "say"
ANSWER_MODES = (MODE_TYPE, MODE_SAY)
#: Notes a day whose next card may unlock, per note type.
DEFAULT_DAILY_UNLOCK_CAP = 10
_MAX_DAILY_UNLOCK_CAP = 10_000


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _share(value: Any, default: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(0.0, min(1.0, float(value)))


def _back_audio(value: Any) -> tuple[str, str, str]:
    if not isinstance(value, Sequence) or isinstance(value, str):
        return ("", "", "")
    slots = [_text(item) for item in list(value)[:3]]
    slots += [""] * (3 - len(slots))
    return (slots[0], slots[1], slots[2])


@dataclass(frozen=True)
class TemplateSpec:
    """One card template's setup (see the module docstring for each key)."""

    name: str
    answer_field: str = ""
    answer_mode: str = MODE_TYPE
    choices_field: str = ""
    group_field: str = ""
    distinct_field: str = ""
    cue_style: str = RANDOM
    cue_phrases_field: str = ""
    swap_from: str = ""
    swap_to: str = ""
    swap_share: float = 0.70
    swap_mask: bool = True
    back_audio: tuple[str, str, str] = ("", "", "")
    unlocks_after: str = ""

    @classmethod
    def of(cls, name: str, entry: Any) -> TemplateSpec:
        """Read a stored template table leniently; anything unreadable is the default."""
        if not isinstance(entry, Mapping):
            return cls(name)
        mode = _text(entry.get("answer_mode"))
        mask = entry.get("swap_mask")
        return cls(
            name=name,
            answer_field=_text(entry.get("answer_field")),
            answer_mode=mode if mode in ANSWER_MODES else MODE_TYPE,
            choices_field=_text(entry.get("choices_field")),
            group_field=_text(entry.get("group_field")),
            distinct_field=_text(entry.get("distinct_field")),
            cue_style=_text(entry.get("cue_style")) or RANDOM,
            cue_phrases_field=_text(entry.get("cue_phrases_field")),
            swap_from=_text(entry.get("swap_from")),
            swap_to=_text(entry.get("swap_to")),
            swap_share=_share(entry.get("swap_share"), 0.70),
            swap_mask=mask if isinstance(mask, bool) else True,
            back_audio=_back_audio(entry.get("back_audio")),
            unlocks_after=_text(entry.get("unlocks_after")),
        )

    @property
    def asks(self) -> bool:
        """The card asks for an answer (choice, cue, type); False: a self-asking card."""
        return bool(self.answer_field)

    @property
    def spoken(self) -> bool:
        """Answers are said aloud: no typing box; a cue is marked by the learner."""
        return self.answer_mode == MODE_SAY

    @property
    def swaps(self) -> bool:
        """The type form asks from another field some of the time."""
        return bool(self.asks and self.swap_from and self.swap_to)

    @property
    def switches_audio(self) -> bool:
        """A self-asking card whose back plays other audio as the card gets stronger."""
        return not self.asks and any(self.back_audio)

    def fields(self) -> list[str]:
        """The fields the answer panel reads, the answer first (unnamed ones left out)."""
        named = (
            self.answer_field,
            self.choices_field,
            self.cue_phrases_field,
            self.group_field,
            self.distinct_field,
        )
        return list(dict.fromkeys(name for name in named if name))

    def pool_fields(self) -> tuple[str, str, str]:
        """The fields the distractor pool reads per note: answer, group, distinct."""
        return (self.answer_field, self.group_field, self.distinct_field)


@dataclass(frozen=True)
class NoteTypeSetup:
    """One enabled note type's setup: shared thresholds and its card templates' specs."""

    name: str
    policy: FormPolicy = field(default_factory=FormPolicy)
    penalties: CuePenalties = field(default_factory=CuePenalties)
    daily_unlock_cap: int = DEFAULT_DAILY_UNLOCK_CAP
    templates: Mapping[str, TemplateSpec] = field(default_factory=dict)

    @classmethod
    def of(
        cls, name: str, entry: Any, templates: Sequence[str], typed: Sequence[str]
    ) -> NoteTypeSetup:
        """Read a stored entry (translated first when it is in the old shape).

        Args:
            name: The note type.
            entry: Its stored entry.
            templates: Its card templates, in order: each gets a spec (the default when the
                entry names none for it).
            typed: Its card templates that ask to type the answer (the old shape's default
                truth templates).
        """
        values: Mapping[str, Any] = entry if isinstance(entry, Mapping) else {}
        if LegacyEntry.is_legacy(values):
            values = LegacyEntry.translate(values, templates, typed)
        stored = values.get(TEMPLATES)
        tables = stored if isinstance(stored, Mapping) else {}
        cap = values.get("daily_unlock_cap")
        if isinstance(cap, bool) or not isinstance(cap, int):
            cap = DEFAULT_DAILY_UNLOCK_CAP
        return cls(
            name=name,
            policy=FormPolicy.of(values),
            penalties=CuePenalties.of(values.get("cue_penalties")),
            daily_unlock_cap=max(0, min(_MAX_DAILY_UNLOCK_CAP, cap)),
            templates={t: TemplateSpec.of(t, tables.get(t)) for t in templates},
        )

    def spec(self, template: str) -> Optional[TemplateSpec]:
        """``template``'s spec, or None when the note type has no such card template."""
        return self.templates.get(template)
