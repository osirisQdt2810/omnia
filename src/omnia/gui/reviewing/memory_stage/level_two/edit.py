"""A card template's Level 2 as the page reports it, read against what is stored (:class:`LevelTwoEdit`).

Pure (no Qt). The page edits Level 2 in the learner's units (the entry in days and %) and posts
it whole: ``{entry_stability_days, entry_retrievability, move_up_after, move_down_after,
forms, targets: [{id, label, field, items, answer_part, sound_field, no_clip}]}``. Level 2 has its own form ticks; a template stored before it had them
shows Level 1's, and they stay unstored while they still equal Level 1's (so a template the
learner never touched writes nothing); once the two differ, Level 2's are stored. A Python rule is posted by the name its check stored it under, never
as code (:class:`~omnia.gui.shell.settings.form.controls.item_rules.RuleCheck`). Nothing is written while the posted setup reads the same as
the stored one; otherwise the whole table is written, over the stored one's keys, so a key a
newer Omnia added there stays (ADR-010). An entry threshold the learner did not touch is written
back exactly as stored.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import replace
from typing import Any, Optional

from omnia.gui.reviewing.memory_stage.fields import ShownValue, Unit
from omnia.plugins.reviewing.memory_stage.stages.forms import FORMS_KEY, FormTicks
from omnia.plugins.reviewing.memory_stage.stages.levels.level_two import LevelTwoSpec

_ENTRY = (
    ("entry_stability_days", Unit.DAYS),
    ("entry_retrievability", Unit.PERCENT),
)
_MAX_DAYS = 36_500.0
#: Level 1's ticks when the caller names none: every form.
_EVERY_FORM = FormTicks()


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
        level_one: The template's Level 1 ticks as the page posts them.
    """

    def __init__(
        self,
        posted: Mapping[str, Any],
        spec: LevelTwoSpec,
        stored: Mapping[str, Any],
        *,
        level_one: FormTicks = _EVERY_FORM,
    ) -> None:
        self._posted = posted
        self._spec = spec
        self._stored = stored
        self._level_one = level_one

    @staticmethod
    def shown(spec: LevelTwoSpec, level_one: FormTicks) -> dict[str, Any]:
        """``spec`` as the page edits it: the entry in the learner's units, and its ticks
        (Level 1's while it has none of its own)."""
        values = spec.stored()
        for key, unit in _ENTRY:
            values[key] = unit.shown(values[key])
        values[FORMS_KEY] = (spec.forms or level_one).stored()
        return values

    def changed(self) -> Optional[dict[str, Any]]:
        """The table to store, or None when the page's Level 2 reads as stored."""
        table = {**self._spec.stored(), **self._known()}
        ticks = self._ticks()
        table.pop(FORMS_KEY, None)
        if ticks is not None:
            table[FORMS_KEY] = ticks.stored()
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
        if replace(edited, forms=self._spec.forms) == self._spec and ticks is not None:
            # Only its ticks changed (or parted from Level 1's): the rest stays unwritten.
            return {**self._stored, FORMS_KEY: ticks.stored()}
        return {**self._stored, **edited.stored(), **self._exact(edited)}

    def _ticks(self) -> Optional[FormTicks]:
        """Level 2's own ticks to keep: None while it has none and they equal Level 1's."""
        posted = self._posted.get(FORMS_KEY)
        if not isinstance(posted, Mapping):
            return self._spec.forms
        ticks = FormTicks.of(posted)
        if self._spec.forms is None and ticks == self._level_one:
            return None
        return ticks

    def _known(self) -> dict[str, Any]:
        """The posted keys a stored table holds, as posted (numbers converted later)."""
        keys = (
            "targets",
            "move_up_after",
            "move_down_after",
        )
        return {key: self._posted[key] for key in keys if key in self._posted}

    def _exact(self, edited: LevelTwoSpec) -> dict[str, Any]:
        """An untouched entry threshold, written back exactly as stored (not as read)."""
        out = {}
        for key, _unit in _ENTRY:
            if key in self._stored and getattr(edited, key) == getattr(self._spec, key):
                out[key] = self._stored[key]
        return out
