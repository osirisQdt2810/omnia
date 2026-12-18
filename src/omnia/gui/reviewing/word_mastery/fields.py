"""How the Memory Stages page groups its settings and shows their values.

Pure (no Qt), so the conversions unit-test headless. The STORE is unchanged (ADR-010): a chance
of recall is a 0-1 float, a duration in days is a float. Only what the learner sees differs —
0.85 is shown as 85 % — and the conversion back must never move a value the learner did not
touch. Rounding to what a
spin box can show would otherwise rewrite a hand-edited 0.855 as 0.86 on every Save, so
:class:`ShownValue` hands back the stored value untouched unless the shown one was changed.

Every number is formatted the same way, with a dot and without trailing zeros (``85 %``,
``4 days``, ``85.5 %``), whatever the system locale: the old form mixed ``4,00`` with ``0,85``.
"""

from __future__ import annotations

import enum
import math
from dataclasses import dataclass
from typing import Any

from omnia.plugins.reviewing.word_mastery.stages.forms import FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    DEFAULT_DAILY_UNLOCK_CAP,
)

#: Digits a stored 0-1 / days value is rounded to after a conversion. Far below anything a spin
#: box can show, so it only removes float noise (``85.5 / 100`` -> ``0.855`` exactly).
_STORE_DIGITS = 6


class Unit(enum.Enum):
    """What a setting's number means, and so how it is shown."""

    #: A duration stored in days and shown in days.
    DAYS = "days"
    #: A chance or a share (0-1) shown as a percentage: 0.85 -> 85.
    PERCENT = "percent"
    #: A whole number of notes.
    NOTES = "notes"
    #: On / off.
    SWITCH = "switch"

    @property
    def decimals(self) -> int:
        """Digits after the dot the spin box offers."""
        return 0 if self in (Unit.NOTES, Unit.SWITCH) else 1

    @property
    def is_number(self) -> bool:
        """Edited with a spin box (everything but :attr:`SWITCH`)."""
        return self is not Unit.SWITCH

    def shown(self, stored: float) -> float:
        """The number the learner sees for ``stored``, rounded to what the box can show."""
        value = stored * 100.0 if self is Unit.PERCENT else float(stored)
        return round(value, self.decimals)

    def stored(self, shown: float) -> float | int:
        """The value to store for a ``shown`` number (the inverse of :meth:`shown`)."""
        if self is Unit.PERCENT:
            return round(shown / 100.0, _STORE_DIGITS)
        if self is Unit.NOTES:
            return round(shown)
        return round(float(shown), _STORE_DIGITS)

    def text(self, shown: float, suffix: str = "") -> str:
        """``shown`` as the dialog writes it: a dot, no trailing zeros, then ``suffix``."""
        number = f"{shown:.{self.decimals}f}"
        if "." in number:
            number = number.rstrip("0").rstrip(".")
        if number == "-0":
            number = "0"
        return number + suffix


@dataclass(frozen=True)
class ShownValue:
    """One setting's stored value, and the number shown for it.

    Attributes:
        unit: How the value is shown.
        original: The value as stored (or the default, when what is stored is not a number).
    """

    unit: Unit
    original: Any

    @classmethod
    def of(cls, unit: Unit, stored: Any, default: Any) -> ShownValue:
        """Read ``stored``; ``default`` stands in for anything that is not a number."""
        if unit is Unit.SWITCH:
            return cls(unit, stored if isinstance(stored, bool) else bool(default))
        if isinstance(stored, bool) or not isinstance(stored, (int, float)):
            return cls(unit, default)
        if not math.isfinite(float(stored)):
            return cls(unit, default)
        return cls(unit, stored)

    @property
    def shown(self) -> float:
        """The number to put in the spin box."""
        return self.unit.shown(self.original)

    def to_store(self, shown: float) -> Any:
        """The value to save for the box now showing ``shown``.

        The stored value itself when the box was not changed, so a value with more precision
        than the box shows survives a Save untouched.
        """
        if shown == self.shown:
            return self.original
        return self.unit.stored(shown)


@dataclass(frozen=True)
class SettingRow:
    """One number or switch the page draws: its key, how it is shown, its default and range.

    ``group`` places a setting every note type shares: ``unlocking`` beside the open note
    type's Secure and notes-per-day lines, ``everywhere`` in the card below the note types.
    """

    key: str
    unit: Unit
    default: Any = None
    maximum: float = 1.0
    group: str = "everywhere"


@dataclass(frozen=True)
class ThresholdLine:
    """One line of a note type's thresholds: a name, then one or two numbers.

    Attributes:
        label: The ui key of its name; its help is its first number's.
        group: ``forms`` (when a card is a choice or typed) or ``unlocking``.
        parts: ``(ui key of the words before the number, or "", the number's row key)``.
        hint: The ui key of a short note under it ("" for none).
    """

    label: str
    group: str
    parts: tuple[tuple[str, str], ...]
    hint: str = ""


_POLICY = FormPolicy()
_MAX_DAYS = 36_500.0

#: The thresholds each note type has of its own. The keys are those of a ``note_types`` entry;
#: ``unlock_*`` is the "secure" mark.
NOTE_TYPE_ROWS: tuple[SettingRow, ...] = (
    SettingRow("choice_below", Unit.PERCENT, _POLICY.choice_below),
    SettingRow(
        "type_stability_days", Unit.DAYS, _POLICY.type_stability_days, _MAX_DAYS
    ),
    SettingRow("type_retrievability", Unit.PERCENT, _POLICY.type_retrievability),
    SettingRow(
        "unlock_stability_days", Unit.DAYS, _POLICY.secure_stability_days, _MAX_DAYS
    ),
    SettingRow("unlock_retrievability", Unit.PERCENT, _POLICY.secure_retrievability),
    SettingRow("daily_unlock_cap", Unit.NOTES, DEFAULT_DAILY_UNLOCK_CAP, 10_000.0),
)

#: How the page lays :data:`NOTE_TYPE_ROWS` out: one line per kind, S and R on one line.
THRESHOLD_LINES: tuple[ThresholdLine, ...] = (
    ThresholdLine("line_choice", "forms", (("when_r_below", "choice_below"),)),
    ThresholdLine(
        "line_type",
        "forms",
        (("from_s", "type_stability_days"), ("and_r", "type_retrievability")),
    ),
    ThresholdLine(
        "line_secure",
        "unlocking",
        (("from_s", "unlock_stability_days"), ("and_r", "unlock_retrievability")),
        hint="line_secure_hint",
    ),
    ThresholdLine("line_daily_cap", "unlocking", (("", "daily_unlock_cap"),)),
)

#: The settings that apply to every note type (flat keys of the section; their defaults and
#: ranges are the settings model's).
GLOBAL_ROWS: tuple[SettingRow, ...] = (
    SettingRow("hold_below", Unit.PERCENT, group="unlocking"),
    SettingRow("release_to_front", Unit.SWITCH, group="unlocking"),
    SettingRow("choice_spoken_penalty", Unit.PERCENT),
    SettingRow("level_two_reward", Unit.PERCENT),
)

#: Flat settings the page deliberately leaves out: the legacy language key, now Omnia's
#: ``[ui] language`` (read once as the first guess, never written).
NOT_IN_SECTIONS = frozenset({"help_language"})

#: The cue penalties' help page (one page for the four styles).
PENALTIES_KEY = "cue_penalties"

#: Per-template settings, each with a help page: Level 1's (keys of a template's table, and its
#: form ticks), the unlock chain's card order, and Level 2's (keys of its ``level_two`` table and
#: of each of its targets).
TEMPLATE_SETTINGS = (
    "answer_field",
    "forms_choice",
    "forms_cue",
    "forms_type",
    "choices_field",
    "cue_style",
    "group_field",
    "distinct_field",
    "front_swaps",
    "back_audio_swaps",
    "swap_share",
    "swap_when",
    "unlocks_after",
    "answer_levels",
    "entry_stability_days",
    "entry_retrievability",
    "level_two_targets",
    "target_label",
    "target_field",
    "target_items",
    "target_answer_part",
    "target_sound_field",
    "target_no_clip",
    "move_up_after",
    "move_down_after",
    "level_two_preview",
)
