"""A feature's form as it is edited for one note type or card: its rows, values, what is kept.

The feature's whole form is drawn, as on its default page; each row says whether a note type
may have its own value (``overridable``, ``ConfigField.per_note_type``). Such a row starts from
the scope's own value, else the feature's (its "default" here); a row whose value is not the
default is marked ●, computed when it is drawn. A save keeps a full copy: every value a note
type may have its own of, as on screen (ADR-098). Every other row shows the feature's value, and
the page keeps it read-only (ADR-090).

A model choice a note type may have its own of (ADR-115) is one row that keeps three values: the
model, its provider and where it runs (the control's other halves), stored and reset together.
Such a row stands in for the feature-wide one (``stands_in_for``): it is drawn in that row's
place, and its blank choice says what every note type uses now.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any, Optional

from omnia.core.components.config.fields import ConfigField
from omnia.core.intelligence.providers.presets import AUTO_VOICES
from omnia.core.language.i18n import Text, tr
from omnia.gui.shell.settings.form import panel_payload
from omnia.gui.shell.settings.form.values import as_json

#: A stand-in model row's blank choice: what every note type uses now (``{choice}``).
SAME_AS_EVERY = Text(
    "Same as every note type — {choice}", "Như mọi note type — {choice}"
)
#: The same, when the feature-wide row has nothing chosen.
SAME_AS_EVERY_NONE = Text(
    "Same as every note type (none chosen)", "Như mọi note type (chưa chọn)"
)


class NoteTypePanel:
    """One feature's note-type form: its rows, their values, and the values worth storing.

    Args:
        fields: The feature's fields, in form order (its ``config_schema``).
        defaults: The feature's own values (its form's), what a note type reads unless it has
            its own. A key it does not carry reads the field's default.
        override: The note type's own values as stored; keys a note type may not have its
            own of are ignored.
    """

    def __init__(
        self,
        fields: Sequence[ConfigField],
        defaults: Mapping[str, Any],
        override: Mapping[str, Any],
    ) -> None:
        self._fields = list(fields)
        self._feature = dict(defaults)
        self._by_key = {
            field.key: field for field in self._fields if field.per_note_type
        }
        # A model choice's provider, mode and voice: its other halves, kept with it, never rows.
        self._halves = {
            half: field
            for field in self._by_key.values()
            if field.kind == "model_source"
            for half in field.halves
        }
        # A scoped-only field has no feature value: its default is the field's own.
        self._defaults = {
            key: as_json(
                (
                    field.default
                    if field.scoped_only
                    else defaults.get(key, field.default)
                ),
                field,
            )
            for key, field in self._by_key.items()
        }
        self._defaults.update(
            {
                half: "" if field.scoped_only else str(defaults.get(half) or "")
                for half, field in self._halves.items()
            }
        )
        self._override = {
            key: as_json(value, self._by_key[key])
            for key, value in override.items()
            if key in self._by_key
        }
        self._override.update(
            {
                half: str(value or "")
                for half, value in override.items()
                if half in self._halves
            }
        )

    def owned_keys(self) -> dict[str, list[str]]:
        """Each overridable row's key, and every setting it writes (a track: its cutoffs, bands;
        a switch: the tick box on its row, ``companion``)."""
        owned: dict[str, list[str]] = {}
        claimed: set[str] = set()
        for field in self._by_key.values():
            spec = field.bands
            if spec is None or field.key not in spec.cutoffs:
                continue
            members = [
                key
                for key in (
                    field.key,
                    *(cutoff for cutoff in spec.cutoffs if cutoff != field.key),
                    *(band.key for band in spec.bands if band.key),
                )
                if key in self._by_key and key not in claimed
            ]
            owned[field.key] = members
            claimed |= set(members)
        rows = {
            key: owned.get(key, [key])
            for key in self._by_key
            if key in owned or key not in claimed
        }
        for half, field in self._halves.items():
            if field.key in rows:
                rows[field.key].append(half)
        for field in self._by_key.values():
            tick = self._by_key.get(field.companion) if field.companion else None
            if (
                tick is not None
                and tick.key != field.key
                and field.kind == tick.kind == "bool"
                and field.key in rows
                and tick.key in rows
            ):
                rows[field.key] += rows.pop(tick.key)
        return rows

    def values(self) -> dict[str, Any]:
        """What the form shows: the note type's own values over the feature's."""
        return {**self._feature, **self._defaults, **self._override}

    def flagged(self, rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """``rows`` (field payloads), each saying whether it is a note type's own to set."""
        owned = self.owned_keys()
        return [{**row, "overridable": row.get("key") in owned} for row in rows]

    def payload(
        self,
        *,
        plugin_id: str,
        name: str,
        note_type: dict[str, Any],
        stored: bool,
        **panel_kwargs: Any,
    ) -> dict[str, Any]:
        """The form's payload (``panel_payload``) and what note-type mode needs beside it.

        Every field is drawn, each flagged ``overridable`` (:meth:`flagged`). ``defaults``
        (each setting's feature value, to mark a row that differs), ``owned``
        (:meth:`owned_keys`), ``noteType`` (``{id, card, name, label, parent}``: ``parent``
        says a card's form started from its note type's copy), ``stored`` (whether the scope is
        stored now) and ``changed`` (the rows that differ now).
        """
        values = self.values()
        payload = panel_payload(
            plugin_id=plugin_id,
            name=name,
            fields=self._fields,
            values=values,
            for_scope=True,
            **panel_kwargs,
        )
        payload.update(
            fields=self.flagged(payload["fields"]),
            defaults=self._defaults,
            owned=self.owned_keys(),
            noteType=note_type,
            stored=stored,
            changed=self.changed_rows(values),
        )
        return payload

    def full(self, posted: Mapping[str, Any]) -> dict[str, Any]:
        """The full copy to store: every value a note type may have its own of.

        The posted value where the page sent one, else what the form shows.
        """
        shown = self.values()
        return {
            key: posted[key] if key in posted else shown[key]
            for key in (*self._by_key, *self._halves)
        }

    def stand_in(self, rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """``rows`` with each stand-in row in the place of the feature-wide row it replaces
        (``ConfigField.stands_in_for``), in that row's group, its blank choice saying what
        that row has chosen now. A replaced row the form does not draw leaves the stand-in
        where it was declared."""
        result = [dict(row) for row in rows]
        for field in self._fields:
            if not field.stands_in_for:
                continue
            at = _index(result, field.key)
            if at is None or _index(result, field.stands_in_for) is None:
                continue
            row = result.pop(at)
            target = _index(result, field.stands_in_for)
            assert (
                target is not None
            )  # found above, and only the stand-in was taken out
            replaced = result[target]
            row["section"] = replaced.get("section", row.get("section", ""))
            # In that row's place, it opens that row's group when that row did.
            for key in ("collapsible", "within", "sectionHelp", "sectionInfo"):
                row.pop(key, None)
                if key in replaced:
                    row[key] = replaced[key]
            sources = dict(row.get("sources") or {})
            chosen = _chosen(replaced)
            sources["inherit"] = {
                "label": tr(
                    SAME_AS_EVERY.format(choice=chosen)
                    if chosen
                    else SAME_AS_EVERY_NONE
                )
            }
            row["sources"] = sources
            result[target] = row
        return result

    def changed_rows(self, values: Optional[Mapping[str, Any]] = None) -> list[str]:
        """The rows whose values differ from the feature's default (``values``: as shown)."""
        current = self.values() if values is None else {**self.values(), **values}
        return [
            row
            for row, keys in self.owned_keys().items()
            if any(not _same(current[key], self._defaults[key]) for key in keys)
        ]


def _index(rows: Sequence[Mapping[str, Any]], key: str) -> Optional[int]:
    """Where row ``key`` is among ``rows`` (None: not drawn)."""
    return next((i for i, row in enumerate(rows) if row.get("key") == key), None)


def _chosen(row: Mapping[str, Any]) -> str:
    """What a model row has chosen, in words ("my-mac · whisper-base · CPU"); a blank choice
    as its own "Omnia's default — …" line says it; ``""`` for nothing chosen.

    Provider labels and model ids are names, never translated: joined as they are.
    """
    sources = row.get("sources") or {}
    if row.get("control") == "ai_model":
        value = row.get("value") or {}
        provider, model = str(value.get("provider") or ""), str(
            value.get("model") or ""
        )
        mode, voice = str(value.get("mode") or ""), str(value.get("voice") or "")
    else:
        provider, model = str(row.get("provider") or ""), str(row.get("value") or "")
        mode, voice = str(row.get("mode") or ""), str(row.get("voice") or "")
    if not provider:
        inherit = sources.get("inherit") or {}
        return (
            str(inherit.get("label") or "") if row.get("control") == "ai_model" else ""
        )
    entry = next(
        (e for e in sources.get("providers") or () if e.get("id") == provider), {}
    )
    voice = next(
        (
            str(known.get("label") or voice)
            for known in entry.get("voices") or ()
            if known.get("value") == voice
        ),
        voice,
    )
    said = (
        str(entry.get("label") or provider),
        model,
        mode.upper() if model else "",
        "" if voice == AUTO_VOICES else voice,
    )
    return " · ".join(part for part in said if part)


def _same(left: Any, right: Any) -> bool:
    """Equal, with numbers compared within a rounding error (a slider's 0.1 + 0.2)."""
    numbers = (int, float)
    if (
        isinstance(left, numbers)
        and isinstance(right, numbers)
        and not isinstance(left, bool)
        and not isinstance(right, bool)
    ):
        return math.isclose(left, right, rel_tol=0.0, abs_tol=1e-9)
    return bool(left == right)
