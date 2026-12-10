"""One opened note type, as the Memory Stages page reports it (:class:`NoteTypeEdit`)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from omnia.gui.reviewing.word_mastery.fields import NOTE_TYPE_ROWS, ShownValue, Unit
from omnia.plugins.reviewing.word_mastery.quiz import CuePenalties, HintStyle
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    ANSWER_MODES,
    SwapPair,
    TemplateSpec,
)

#: A template's text settings: each stores the string the page shows (a field, a mode, a style,
#: a template), ``""`` for none.
TEXT_KEYS = (
    "answer_field",
    "answer_mode",
    "choices_field",
    "cue_style",
    "cue_phrases_field",
    "group_field",
    "distinct_field",
    "unlocks_after",
)
#: A template's swap lists: each stores its complete pairs as ``[{from, to}]``.
SWAP_KEYS = ("front_swaps", "back_audio_swaps")


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(float(value)) else None


class NoteTypeEdit:
    """What the page reports of one opened note type, read against what is stored.

    The page's state: ``{"thresholds": {key: shown number}, "penalties": {style: shown %},
    "templates": {template: {key: value}}}``. Anything missing or unreadable reads as
    unchanged, and only what differs from what is stored is written (ADR-010): a threshold the
    learner did not touch is written back exactly as stored, or not at all.

    Args:
        state: The page's state of the note type.
        entry: Its stored entry (empty when it has none).
        specs: Its templates' specs as stored (an old-shape entry translated), by name.
        legacy: The stored entry is in the shape before ADR-091: a save writes every
            template's translated table, so nothing the translation read is lost.
    """

    def __init__(
        self,
        state: Mapping[str, Any],
        *,
        entry: Mapping[str, Any],
        specs: Mapping[str, TemplateSpec],
        legacy: bool = False,
    ) -> None:
        self._state = state
        self._entry = entry
        self._specs = dict(specs)
        self._legacy = legacy

    # --- the shared thresholds ----------------------------------------------------------
    def thresholds(self) -> dict[str, Any]:
        """The thresholds the learner changed, as values to store."""
        posted = self._state.get("thresholds")
        shown = posted if isinstance(posted, Mapping) else {}
        out: dict[str, Any] = {}
        for row in NOTE_TYPE_ROWS:
            number = _number(shown.get(row.key))
            if number is None:
                continue
            value = ShownValue.of(row.unit, self._entry.get(row.key), row.default)
            if number != value.shown:
                out[row.key] = value.to_store(min(number, row.unit.shown(row.maximum)))
        return out

    def penalties(self) -> dict[str, float] | None:
        """The cue penalties to store (merged onto the stored ones), or None: unchanged."""
        posted = self._state.get("penalties")
        shown = posted if isinstance(posted, Mapping) else {}
        stored = self._entry.get("cue_penalties")
        base = dict(stored) if isinstance(stored, Mapping) else {}
        current = CuePenalties.of(stored)
        changed = False
        for style in HintStyle:
            number = _number(shown.get(style.value))
            if number is None:
                continue
            value = ShownValue.of(Unit.PERCENT, current.for_style(style), 0.0)
            if number != value.shown:
                base[style.value] = value.to_store(max(0.0, min(100.0, number)))
                changed = True
        return base if changed else None

    # --- the templates ------------------------------------------------------------------
    def templates(self) -> dict[str, dict[str, Any]]:
        """Per template, the keys to write: those changed (every translated one when legacy)."""
        changes = self.changes()
        if not self._legacy:
            return changes
        out = {}
        for name, spec in self._specs.items():
            table = {**_table_of(spec), **changes.get(name, {})}
            if table:
                out[name] = table
        return out

    def changes(self) -> dict[str, dict[str, Any]]:
        """Per template, only the keys the learner changed."""
        posted = self._state.get("templates")
        tables = posted if isinstance(posted, Mapping) else {}
        out: dict[str, dict[str, Any]] = {}
        for name, spec in self._specs.items():
            values = tables.get(name)
            changed = self._changed(spec, values) if isinstance(values, Mapping) else {}
            if changed:
                out[name] = changed
        return out

    def _changed(self, spec: TemplateSpec, values: Mapping[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key in TEXT_KEYS:
            value = values.get(key)
            if not isinstance(value, str) or value == getattr(spec, key):
                continue
            if key == "answer_mode" and value not in ANSWER_MODES:
                continue
            out[key] = value
        share = _number(values.get("swap_share"))
        if share is not None:
            shown = ShownValue.of(Unit.PERCENT, spec.swap_share, 0.70)
            if share != shown.shown:
                out["swap_share"] = shown.to_store(max(0.0, min(100.0, share)))
        mask = values.get("swap_mask")
        if isinstance(mask, bool) and mask != spec.swap_mask:
            out["swap_mask"] = mask
        for key in SWAP_KEYS:
            posted = values.get(key)
            if not isinstance(posted, Sequence) or isinstance(posted, str):
                continue
            pairs = SwapPair.read_list(posted)
            if pairs != getattr(spec, key):
                out[key] = [pair.stored() for pair in pairs]
        return out

    # --- the whole edit -------------------------------------------------------------------
    def values(self) -> dict[str, Any]:
        """The top-level keys to write: changed thresholds and penalties."""
        values = self.thresholds()
        penalties = self.penalties()
        if penalties is not None:
            values["cue_penalties"] = penalties
        return values

    @property
    def is_untouched(self) -> bool:
        """Nothing about the note type was changed."""
        return not self.values() and not self.changes()


def _table_of(spec: TemplateSpec) -> dict[str, Any]:
    """A spec as a stored table: only its keys that differ from the defaults."""
    default = TemplateSpec(spec.name)
    out: dict[str, Any] = {}
    for key in (*TEXT_KEYS, "swap_share", "swap_mask"):
        if getattr(spec, key) != getattr(default, key):
            out[key] = getattr(spec, key)
    for key in SWAP_KEYS:
        if getattr(spec, key):
            out[key] = [pair.stored() for pair in getattr(spec, key)]
    return out
