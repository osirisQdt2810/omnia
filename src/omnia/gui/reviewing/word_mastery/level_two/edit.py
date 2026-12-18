"""A card template's Level 2 as the page reports it, read against what is stored (:class:`LevelTwoEdit`).

Pure (no Qt). The page edits Level 2 in the learner's units (the entry in days and %) and posts
it whole: ``{entry_stability_days, entry_retrievability, move_up_after, move_down_after,
choice_miss_to_level_one, miss_grade, targets: [{id, label, field, items, answer_part,
sound_field, no_clip}]}``. A Python rule is posted by the name its check stored it under, never
as code (:class:`~.rules.RuleCheck`). Nothing is written while the posted setup reads the same as
the stored one; otherwise the whole table is written, over the stored one's keys, so a key a
newer Omnia added there stays (ADR-010). An entry threshold the learner did not touch is written
back exactly as stored.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, Optional

from omnia.gui.reviewing.word_mastery.fields import ShownValue, Unit
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import LevelTwoSpec

_ENTRY = (
    ("entry_stability_days", Unit.DAYS),
    ("entry_retrievability", Unit.PERCENT),
)
_MAX_DAYS = 36_500.0


def _number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(float(value)) else None


class LevelTwoEdit:
    """What a save writes of one card template's Level 2.

    Args:
        posted: The page's Level 2 of the template.
        spec: Its Level 2 as stored, read.
        stored: Its stored ``level_two`` table (empty when it has none).
    """

    def __init__(
        self, posted: Mapping[str, Any], spec: LevelTwoSpec, stored: Mapping[str, Any]
    ) -> None:
        self._posted = posted
        self._spec = spec
        self._stored = stored

    @staticmethod
    def shown(spec: LevelTwoSpec) -> dict[str, Any]:
        """``spec`` as the page edits it (the entry in the learner's units)."""
        values = spec.stored()
        for key, unit in _ENTRY:
            values[key] = unit.shown(values[key])
        return values

    def changed(self) -> Optional[dict[str, Any]]:
        """The table to store, or None when the page's Level 2 reads as stored."""
        table = {**self._spec.stored(), **self._known()}
        for key, unit in _ENTRY:
            number = _number(self._posted.get(key))
            if number is None:
                continue
            value = ShownValue.of(
                unit, getattr(self._spec, key), getattr(self._spec, key)
            )
            top = unit.shown(_MAX_DAYS if unit is Unit.DAYS else 1.0)
            table[key] = value.to_store(max(0.0, min(top, number)))
        edited = LevelTwoSpec.of(table)
        if edited == self._spec:
            return None
        return {**self._stored, **edited.stored(), **self._exact(edited)}

    def _known(self) -> dict[str, Any]:
        """The posted keys a stored table holds, as posted (numbers converted later)."""
        keys = (
            "targets",
            "move_up_after",
            "move_down_after",
            "choice_miss_to_level_one",
            "miss_grade",
        )
        return {key: self._posted[key] for key in keys if key in self._posted}

    def _exact(self, edited: LevelTwoSpec) -> dict[str, Any]:
        """An untouched entry threshold, written back exactly as stored (not as read)."""
        out = {}
        for key, _unit in _ENTRY:
            if key in self._stored and getattr(edited, key) == getattr(self._spec, key):
                out[key] = self._stored[key]
        return out
