"""A stored setting in the words its own form uses: :class:`ValueWords` (pure)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from omnia.core.components.config.fields import ConfigField
from omnia.core.language.i18n import t, tr


class ValueWords:
    """Reads one component's settings as its form shows them.

    Args:
        fields: The component's schema.
    """

    def __init__(self, fields: list[ConfigField]) -> None:
        self._fields = {field.key: field for field in fields}

    def field(self, key: str) -> Optional[ConfigField]:
        """The setting ``key``, or None: the component has none of that name."""
        return self._fields.get(key)

    def row_of(self, key: str) -> str:
        """The key of the row that draws ``key``: a cutoff is drawn on its track, a number may
        stand on another setting's row."""
        for field in self._fields.values():
            on_track = field.bands is not None and key in field.bands.cutoffs
            if on_track or key in (field.inline_with, field.companion):
                return field.key
        return key

    def text(self, key: str, value: Any) -> str:
        """``value`` of the setting ``key``: ``"15 s"``, ``"90%"``, ``"On"``, a choice's label."""
        field = self._fields[key]
        if field.kind == "bool":
            return t("On", "Bật") if value else t("Off", "Tắt")
        if field.kind in ("int", "float"):
            return self._number(field, float(value or 0))
        labels = field.choice_labels or {}
        return tr(labels.get(value, value)) if value in labels else str(value or "")

    def _number(self, field: ConfigField, value: float) -> str:
        if not value and field.off_label:
            return tr(field.off_label)
        if field.format == "percent" or self._on_a_track(field):
            return f"{round(value * 100)}%"
        if field.format == "multiplier":
            return f"{value:g}×"
        unit = tr(field.unit)
        return f"{value:g} {unit}" if unit else f"{value:g}"

    def _on_a_track(self, field: ConfigField) -> bool:
        """A track of cutoffs is drawn as percentages."""
        lead = self._fields[self.row_of(field.key)]
        return lead.bands is not None and field.key in lead.bands.cutoffs

    def acts(self, key: str, values: Mapping[str, Any]) -> bool:
        """Whether the setting does anything with ``values``: the switch, or the choice, it is a
        child of frees it (``ConfigField.requires``), at every level."""
        seen: set[str] = set()
        while key in self._fields and key not in seen:
            seen.add(key)
            wanted = self._fields[key].requires
            if not wanted:
                return True
            unlike = "!=" in wanted
            parent, _, choices = wanted.replace("!=", "=", 1).partition("=")
            if parent not in self._fields:
                return True
            now = values.get(parent)
            free = str(now) in choices.split("|") if choices else bool(now)
            if free == unlike:
                return False
            key = parent
        return True
