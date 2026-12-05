"""How the Word Mastery dialog groups its settings and shows their values.

Pure (no Qt), so the conversions unit-test headless. The STORE is unchanged (ADR-010): a chance
of recall is a 0-1 float, a duration in days is a float, the slow-answer limit is an int of
milliseconds. Only what the learner sees differs — 0.85 is shown as 85 %, 12000 ms as 12 s —
and the conversion back must never move a value the learner did not touch. Rounding to what a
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

from omnia.plugins.reviewing.word_mastery.domain.overlay.spec import OVERLAY_KEYS

#: Digits a stored 0-1 / days value is rounded to after a conversion. Far below anything a spin
#: box can show, so it only removes float noise (``85.5 / 100`` -> ``0.855`` exactly).
_STORE_DIGITS = 6


class Unit(enum.Enum):
    """What a setting's number means, and so how it is shown."""

    #: A duration stored in days and shown in days.
    DAYS = "days"
    #: A chance (0-1) shown as a percentage: 0.85 -> 85.
    PERCENT = "percent"
    #: A DIFFERENCE between two chances, shown in percentage points: 0.03 -> 3.
    POINTS = "points"
    #: A duration stored in milliseconds and shown in seconds: 12000 -> 12.
    SECONDS = "seconds"
    #: A whole number of words.
    WORDS = "words"
    #: On / off.
    SWITCH = "switch"

    @property
    def decimals(self) -> int:
        """Digits after the dot the spin box offers."""
        return 0 if self in (Unit.WORDS, Unit.SWITCH) else 1

    @property
    def is_number(self) -> bool:
        """Edited with a spin box (everything but :attr:`SWITCH`)."""
        return self is not Unit.SWITCH

    def shown(self, stored: float) -> float:
        """The number the learner sees for ``stored``, rounded to what the box can show."""
        if self in (Unit.PERCENT, Unit.POINTS):
            value = stored * 100.0
        elif self is Unit.SECONDS:
            value = stored / 1000.0
        else:
            value = float(stored)
        return round(value, self.decimals)

    def stored(self, shown: float) -> float | int:
        """The value to store for a ``shown`` number (the inverse of :meth:`shown`)."""
        if self in (Unit.PERCENT, Unit.POINTS):
            return round(shown / 100.0, _STORE_DIGITS)
        if self is Unit.SECONDS:
            return round(shown * 1000.0)
        if self is Unit.WORDS:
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
    """One setting the dialog draws: its key in the section and how its value is shown."""

    key: str
    unit: Unit


@dataclass(frozen=True)
class SettingsSection:
    """A titled group of settings (its title and blurb live in the help text, per language)."""

    id: str
    rows: tuple[SettingRow, ...]

    @property
    def keys(self) -> tuple[str, ...]:
        """The setting keys, in display order."""
        return tuple(row.key for row in self.rows)


#: The groups, in the order the dialog draws them.
SECTIONS: tuple[SettingsSection, ...] = (
    SettingsSection(
        "stages",
        (
            SettingRow("usage_stability_days", Unit.DAYS),
            SettingRow("usage_retrievability", Unit.PERCENT),
            SettingRow("transfer_stability_days", Unit.DAYS),
            SettingRow("transfer_retrievability", Unit.PERCENT),
            SettingRow("hysteresis_margin", Unit.POINTS),
            SettingRow("demote_below", Unit.PERCENT),
            SettingRow("reset_below", Unit.PERCENT),
        ),
    ),
    SettingsSection(
        "format",
        (
            SettingRow("cued_from", Unit.PERCENT),
            SettingRow("produce_from", Unit.PERCENT),
        ),
    ),
    SettingsSection(
        "relations",
        (
            SettingRow("unlock_stability_days", Unit.DAYS),
            SettingRow("unlock_retrievability", Unit.PERCENT),
            SettingRow("daily_unlock_cap", Unit.WORDS),
            SettingRow("hold_below", Unit.PERCENT),
            SettingRow("release_to_front", Unit.SWITCH),
        ),
    ),
    SettingsSection("grading", (SettingRow("slow_answer_ms", Unit.SECONDS),)),
    SettingsSection("templates", (SettingRow("expose_to_templates", Unit.SWITCH),)),
)

#: Flat settings the sections deliberately leave out: the legacy language key, now Omnia's
#: ``[ui] language`` (read once as the first guess, never written).
NOT_IN_SECTIONS = frozenset({"help_language"})

#: Per-note-type settings (keys of one ``note_types`` entry) the dialog draws beside a note
#: type's card templates; each has a help page like a flat setting.
NOTE_TYPE_SETTINGS = OVERLAY_KEYS
