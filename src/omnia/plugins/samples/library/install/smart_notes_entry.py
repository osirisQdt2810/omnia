"""Merging a sample's Smart Notes entry into the collection's ``omnia:smart_notes`` blob.

The blob belongs to the Smart Notes plugin, which this one may not import (ADR-019). So the
merge works on the RAW JSON, as stored, and that is also the safest way to do it: a dict
merge carries every key it does not understand — a row option, a whole note type, a global
flag a newer Omnia added — through untouched, where a round trip through a model this build
knows could drop them (ADR-010, CONVENTIONS "a dialog that rewrites a whole sub-map").

The rules, which are the whole contract:

* **no entry for the note type** → the sample's entry is added (with its deck restriction
  cleared: deck ids are per-collection, and ``[]`` means "all decks");
* **an entry exists** → rows for the sample's fields are REPLACED by the sample's, in place,
  except for the user's own model choices on them (:data:`KEPT_ON_REPLACE`); missing rows are
  added; rows for fields the sample does not know are kept, except the rows of fields the
  sample RENAMED (``retired``): those fields are gone after the update, and the row under the
  new name is the sample's. That holds for an update, and also
  for a fresh install or a copy that finds a STALE entry under its name (its note type was
  deleted, the entry stayed): the note type is the sample's, so its rules must be too;
* in every case the entry's base field, deck restriction and graph layout stay the user's when
  they have one, and nothing outside the one entry changes.

Pure logic — no ``aqt``/``anki``.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any

# --- what this plugin knows of Smart Notes ------------------------------------------------
# Plugins may not import each other (ADR-019), so the few Smart Notes contracts an install
# relies on are restated here, each pinned to Smart Notes' own definition by a test in
# ``tests/plugins/samples/library``.

#: The collection-config key Smart Notes keeps its settings under
#: (``smart_notes.generation.records.store.SmartNotesStore.KEY``).
SMART_NOTES_CONFIG_KEY = "omnia:smart_notes"
#: The service Smart Notes publishes to work a note type's derived fields out again on every
#: existing note (``smart_notes.generation.derived.DERIVED_REFRESH_SERVICE``).
DERIVED_REFRESH_SERVICE = "smart_notes.derived_refresh"
#: The namespace a user tool's registry name lives in
#: (``smart_notes.toolbox.user.naming.USER_TOOL_PREFIX``).
USER_TOOL_PREFIX = "user:"
#: A legal tool slug (``smart_notes.toolbox.user.naming.SLUG_RE``) — also what keeps
#: ``<slug>.py`` from escaping the tools folder.
TOOL_SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$")

#: What an update keeps from the user's existing row: which provider, model and voice runs it.
#: Those are choices about the user's account and taste, not about the sample's design — the
#: sample ships ``edge_tts`` because it is free, and a user who moved a row to a paid voice did
#: so on purpose. Voice travels with provider because a voice id only means something to the
#: provider that offers it.
KEPT_ON_REPLACE = ("provider", "model", "voice")

#: The same choices where a sample's own audio tool takes them as options: who speaks each role.
KEPT_OPTIONS = (*KEPT_ON_REPLACE, "he", "she", "speaker", "examiner", "teacher")


#: The row keys that name WHO runs a row. A provider that is not public — the user's own
#: endpoint (``custom:<label>``), the retired self-hosted slot, anything unregistered — says
#: something about one person's setup and must not ship; its model and voice go with it.
_PROVIDER_KEYS = ("provider", "model", "voice")
CUSTOM_PROVIDER_PREFIX = "custom:"


def is_public_provider(name: str, public: Collection[str]) -> bool:
    """Whether a row's ``provider`` may ship in a sample ("" = the user's default: yes)."""
    return name == "" or (
        not name.startswith(CUSTOM_PROVIDER_PREFIX) and name in public
    )


def portable_entry(entry: Mapping[str, Any], public: Collection[str]) -> dict[str, Any]:
    """``entry`` made safe to ship to strangers.

    Deck ids and the graph layout are cleared (per-collection, and per-person); a row run by a
    provider outside ``public`` gets provider, model and voice blanked, so it falls back to
    whatever the installing user has set up.

    Args:
        entry: One stored ``note_types[]`` entry.
        public: The provider names that are public services (see the exporter).
    """
    portable = copy.deepcopy(dict(entry))
    portable["decks"] = []
    portable["node_positions"] = {}
    rows = portable.get("fields")
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and not is_public_provider(
            str(row.get("provider", "")), public
        ):
            row.update({key: "" for key in _PROVIDER_KEYS})
    return portable


class SmartNotesBlobError(ValueError):
    """The stored blob has a shape the merge cannot write into without losing data."""


@dataclass(frozen=True)
class EntryMergeResult:
    """What a merge produced and did.

    Attributes:
        blob: The whole ``omnia:smart_notes`` value to store.
        created_entry: The note type had no entry, and now has the sample's.
        added_rows: Fields that gained a row.
        replaced_rows: Fields whose existing row the sample replaced.
        removed_rows: Retired fields (renamed by the sample) whose row was dropped.
    """

    blob: dict[str, Any]
    created_entry: bool
    added_rows: tuple[str, ...]
    replaced_rows: tuple[str, ...]
    removed_rows: tuple[str, ...] = ()


class SmartNotesEntryMerge:
    """Merges ONE sample entry into the stored Smart Notes blob (see the module rules)."""

    def __init__(self, sample_entry: Mapping[str, Any]) -> None:
        self._entry = copy.deepcopy(dict(sample_entry))

    def merge(
        self, stored: Any, note_type: str, retired: Collection[str] = ()
    ) -> EntryMergeResult:
        """Return the blob with the sample's entry merged in for ``note_type``.

        Args:
            stored: The blob as ``col.get_config`` returned it (``None`` when absent).
            note_type: The note type the entry is for (a copy's NEW name, for a copy).
            retired: Field names the sample renamed away; their stored rows are dropped.

        Raises:
            SmartNotesBlobError: The blob or its ``note_types`` is not the expected kind of
                value — writing into it would replace whatever is there.
        """
        if stored is not None and not isinstance(stored, Mapping):
            raise SmartNotesBlobError(
                "the stored Smart Notes settings are not an object"
            )
        blob = copy.deepcopy(dict(stored or {}))
        entries = blob.get("note_types", [])
        if not isinstance(entries, list):
            raise SmartNotesBlobError(
                "the stored Smart Notes note types are not a list"
            )
        blob["note_types"] = entries

        index = next(
            (
                i
                for i, e in enumerate(entries)
                if isinstance(e, Mapping) and e.get("note_type") == note_type
            ),
            None,
        )
        if index is None:
            entries.append(self._fresh_entry(note_type))
            return EntryMergeResult(
                blob=blob,
                created_entry=True,
                added_rows=tuple(r["field"] for r in self._rows()),
                replaced_rows=(),
            )
        entry, removed = _without_rows(dict(entries[index]), retired)
        entry, added, replaced = self._merge_entry(entry)
        entries[index] = entry
        return EntryMergeResult(
            blob=blob,
            created_entry=False,
            added_rows=added,
            replaced_rows=replaced,
            removed_rows=removed,
        )

    def _rows(self) -> list[dict[str, Any]]:
        return [dict(r) for r in self._entry.get("fields", [])]

    def _fresh_entry(self, note_type: str) -> dict[str, Any]:
        entry = copy.deepcopy(self._entry)
        entry["note_type"] = note_type
        entry["decks"] = []
        return entry

    def _merge_entry(
        self, entry: dict[str, Any]
    ) -> tuple[dict[str, Any], tuple[str, ...], tuple[str, ...]]:
        stored_rows = entry.get("fields", [])
        if not isinstance(stored_rows, list):
            raise SmartNotesBlobError(
                f"the stored Smart Notes rules of {entry.get('note_type')!r} are not a list"
            )
        rows = list(stored_rows)
        position = {
            row.get("field"): i
            for i, row in enumerate(rows)
            if isinstance(row, Mapping)
        }
        added: list[str] = []
        replaced: list[str] = []
        for sample_row in self._rows():
            name = sample_row["field"]
            if name not in position:
                rows.append(copy.deepcopy(sample_row))
                added.append(name)
            else:
                old = dict(rows[position[name]])
                kept = {k: old[k] for k in KEPT_ON_REPLACE if k in old}
                # The old row underneath, so a key only a newer Omnia writes survives.
                row = {**old, **copy.deepcopy(sample_row), **kept}
                _keep_voices(row, old)
                rows[position[name]] = row
                replaced.append(name)
        entry["fields"] = rows
        if not entry.get("base_field") and self._entry.get("base_field"):
            entry["base_field"] = self._entry["base_field"]
        sample_layout = self._entry.get("node_positions")
        if isinstance(sample_layout, Mapping):
            mine = entry.get("node_positions")
            entry["node_positions"] = {
                **copy.deepcopy(dict(sample_layout)),
                **(dict(mine) if isinstance(mine, Mapping) else {}),
            }
        return entry, tuple(added), tuple(replaced)


def _keep_voices(row: dict[str, Any], old: Mapping[str, Any]) -> None:
    """Give ``row``'s tools the voices the user chose for the same tools in ``old``."""
    chosen = {}
    for spec in old.get("tools") or ():
        if isinstance(spec, Mapping) and isinstance(spec.get("params"), Mapping):
            options = spec["params"]
            chosen[spec.get("tool")] = {
                key: options[key] for key in KEPT_OPTIONS if key in options
            }
    for spec in row.get("tools") or ():
        if isinstance(spec, dict) and chosen.get(spec.get("tool")):
            spec["params"] = {**(spec.get("params") or {}), **chosen[spec["tool"]]}


def _without_rows(
    entry: dict[str, Any], retired: Collection[str]
) -> tuple[dict[str, Any], tuple[str, ...]]:
    """``entry`` without the rows (and graph positions) of the ``retired`` fields."""
    rows = entry.get("fields")
    if not retired or not isinstance(rows, list):
        return entry, ()
    gone = set(retired)
    removed = tuple(
        str(row.get("field"))
        for row in rows
        if isinstance(row, Mapping) and row.get("field") in gone
    )
    entry["fields"] = [
        row
        for row in rows
        if not (isinstance(row, Mapping) and row.get("field") in gone)
    ]
    layout = entry.get("node_positions")
    if isinstance(layout, Mapping):
        entry["node_positions"] = {k: v for k, v in layout.items() if k not in gone}
    return entry, removed


def referenced_user_tools(entry: Mapping[str, Any]) -> list[str]:
    """The ``user:`` tool slugs an entry's chains use, sorted; malformed rows are skipped."""
    slugs: set[str] = set()
    for row in entry.get("fields", []):
        specs = row.get("tools") if isinstance(row, Mapping) else None
        for spec in specs if isinstance(specs, list) else []:
            tool = str(spec.get("tool", "")) if isinstance(spec, Mapping) else ""
            if tool.startswith(USER_TOOL_PREFIX):
                slugs.add(tool[len(USER_TOOL_PREFIX) :])
    return sorted(slugs)
