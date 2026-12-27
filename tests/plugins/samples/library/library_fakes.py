"""Fakes for the sample-library tests: a collection, a config repository, a sample folder.

The collection fake mirrors the slice of Anki's API the installer calls — ``models.new`` /
``new_field`` / ``add_field`` / ``remove_field`` / ``rename_field`` / ``new_template`` /
``add_template`` / ``set_sort_index`` / ``add_dict`` / ``update_dict`` / ``nids``, the notes
(``get_note`` / ``update_notes``), the config getters/setters with ``undoable``, and the custom
undo entry pair — and records every call so a test can assert there was ONE undo step.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)


class FakeModels:
    """``col.models``: note types as Anki's legacy dicts, keyed by name."""

    def __init__(self, log: list[str]) -> None:
        self._by_name: dict[str, dict[str, Any]] = {}
        self._log = log
        self._next_id = 1000
        #: ``{note type name: note count}`` — what ``use_count`` answers.
        self.notes: dict[str, int] = {}
        #: Set to make ``update_dict`` raise, as the backend can mid-op.
        self.fail_update = False
        #: ``{note type id: [note id, ...]}`` — what ``nids`` answers.
        self.note_ids: dict[int, list[int]] = {}

    def all(self) -> list[dict[str, Any]]:
        """Every note type, as Anki lists them."""
        return list(self._by_name.values())

    def add_existing(
        self, name: str, fields: list[str], templates: list[str], css: str = ""
    ) -> dict[str, Any]:
        """Test helper: a note type the user already has."""
        model = self.new(name)
        model["flds"] = [{"name": f, "ord": i} for i, f in enumerate(fields)]
        model["tmpls"] = [
            {"name": t, "ord": i, "qfmt": f"old {t} front", "afmt": f"old {t} back"}
            for i, t in enumerate(templates)
        ]
        model["css"] = css
        self._next_id += 1
        model["id"] = self._next_id
        self._by_name[name] = model
        return model

    def by_name(self, name: str) -> dict[str, Any] | None:
        model = self._by_name.get(name)
        return copy.deepcopy(model) if model is not None else None

    def names(self) -> list[str]:
        return list(self._by_name)

    def new(self, name: str) -> dict[str, Any]:
        return {
            "id": 0,
            "name": name,
            "flds": [],
            "tmpls": [],
            "css": ".card { default }",
            "sortf": 0,
            "usn": 0,
            "mod": 0,
        }

    def new_field(self, name: str) -> dict[str, Any]:
        return {"name": name, "ord": None}

    def add_field(self, model: dict[str, Any], field: dict[str, Any]) -> None:
        # As Anki: a new field has no ordinal until the note type is saved.
        model["flds"].append(field)

    def remove_field(self, model: dict[str, Any], field: dict[str, Any]) -> None:
        assert field in model["flds"], "remove_field of a field the note type lacks"
        model["flds"].remove(field)

    def rename_field(
        self, model: dict[str, Any], field: dict[str, Any], new_name: str
    ) -> None:
        assert field in model["flds"], "rename_field of a field the note type lacks"
        taken = [f["name"].casefold() for f in model["flds"] if f is not field]
        assert new_name.casefold() not in taken, "rename_field onto a taken name"
        field["name"] = new_name

    def new_template(self, name: str) -> dict[str, Any]:
        return {"name": name, "ord": None, "qfmt": "", "afmt": ""}

    def add_template(self, model: dict[str, Any], template: dict[str, Any]) -> None:
        template["ord"] = len(model["tmpls"])
        model["tmpls"].append(template)

    def set_sort_index(self, model: dict[str, Any], idx: int) -> None:
        assert 0 <= idx < len(model["flds"])
        model["sortf"] = idx

    def add_dict(self, model: dict[str, Any]) -> str:
        assert model["name"] not in self._by_name, "add_dict over an existing name"
        self._log.append(f"add_dict:{model['name']}")
        stored = copy.deepcopy(model)
        _number(stored)
        self._next_id += 1
        stored["id"] = self._next_id
        self._by_name[stored["name"]] = stored
        return "changes"

    def nids(self, ntid: int) -> list[int]:
        return list(self.note_ids.get(ntid, []))

    def use_count(self, model: dict[str, Any]) -> int:
        return self.notes.get(model["name"], 0)

    def update_dict(self, model: dict[str, Any]) -> str:
        assert model["name"] in self._by_name, "update_dict on an unknown note type"
        if self.fail_update:
            raise RuntimeError("backend refused the note type")
        self._log.append(f"update_dict:{model['name']}")
        before = {f["ord"]: f["name"] for f in self._by_name[model["name"]]["flds"]}
        stored = copy.deepcopy(model)
        after = {f["ord"]: f["name"] for f in stored["flds"] if f["ord"] is not None}
        # As Anki's backend on save: fields are matched to the stored ones by ordinal; every
        # reference to a removed field leaves the templates, and a renamed field's follow it.
        for template in stored["tmpls"]:
            for side in ("qfmt", "afmt"):
                for ord_, old in before.items():
                    if ord_ not in after:
                        template[side] = _field_refs(old).sub("", template[side])
                    elif after[ord_] != old:
                        template[side] = _field_refs(old).sub(
                            lambda m, new=after[ord_]: m.group(1) + new + "}}",
                            template[side],
                        )
        _number(stored)
        self._by_name[model["name"]] = stored
        return "changes"


def _field_refs(name: str) -> re.Pattern[str]:
    """``{{name}}``, ``{{#name}}``, ``{{^name}}``, ``{{/name}}`` and ``{{filter:name}}``."""
    return re.compile(r"(\{\{[#^/]?(?:[^{}:]*:)*)" + re.escape(name) + r"\}\}")


def _number(model: dict[str, Any]) -> None:
    """Give each new field and template an ordinal, as a save does (kept ones keep theirs)."""
    for key in ("flds", "tmpls"):
        taken = [item["ord"] for item in model[key] if item["ord"] is not None]
        for item in model[key]:
            if item["ord"] is None:
                item["ord"] = max(taken, default=-1) + 1
                taken.append(item["ord"])


class FakeNote(dict):
    """A note: its fields by name (``note[name]``), and its id."""

    def __init__(self, nid: int, fields: dict[str, str]) -> None:
        super().__init__(fields)
        self.id = nid


class FakeCollection:
    """The slice of ``anki.collection.Collection`` the installer and exporter use."""

    def __init__(self) -> None:
        self.log: list[str] = []
        self.models = FakeModels(self.log)
        self.config: dict[str, Any] = {}
        #: The stored notes by id; ``get_note`` hands out copies, ``update_notes`` stores them.
        self.notes: dict[int, FakeNote] = {}

    def add_notes(self, model: dict[str, Any], *fields: dict[str, str]) -> None:
        """Test helper: store notes of ``model`` (its ``id``), one per ``fields`` dict."""
        for values in fields:
            nid = len(self.notes) + 1
            self.notes[nid] = FakeNote(nid, values)
            self.models.note_ids.setdefault(model["id"], []).append(nid)

    def get_note(self, nid: int) -> FakeNote:
        return FakeNote(nid, dict(self.notes[nid]))

    def update_notes(self, notes: list[FakeNote]) -> str:
        self.log.append(f"update_notes:{[n.id for n in notes]}")
        for note in notes:
            self.notes[note.id] = FakeNote(note.id, dict(note))
        return "changes"

    def get_config(self, key: str, default: Any = None) -> Any:
        return copy.deepcopy(self.config.get(key, default))

    def set_config(self, key: str, val: Any, *, undoable: bool = False) -> str:
        self.log.append(f"set_config:{key}:undoable={undoable}")
        self.config[key] = copy.deepcopy(val)
        return "changes"

    def add_custom_undo_entry(self, name: str) -> int:
        self.log.append(f"undo_entry:{name}")
        return 7

    def merge_undo_entries(self, target: int) -> str:
        self.log.append(f"merge_undo:{target}")
        return "merged-changes"

    def undo(self) -> str:
        self.log.append("undo")
        return "undone"


class FakeRepo:
    """The ``ConfigRepository`` methods the library uses, over an in-memory dict.

    ``enabled`` is the stored ``[plugins.<id>] enabled`` map (what ``stored_enabled`` reads).
    """

    def __init__(
        self,
        sections: dict[str, Any] | None = None,
        enabled: dict[str, bool] | None = None,
    ) -> None:
        self.sections: dict[str, Any] = copy.deepcopy(sections or {})
        self.enabled: dict[str, bool] = dict(enabled or {})
        self.writes: list[tuple[str, dict[str, Any]]] = []

    def is_enabled(self, _component_id: str) -> bool:
        return True

    def stored_enabled(self, plugin_id: str) -> bool | None:
        return self.enabled.get(plugin_id)

    def raw_section(self, section: str) -> dict[str, Any]:
        value = self.sections.get(section)
        return copy.deepcopy(value) if isinstance(value, dict) else {}

    def update_section(self, section: str, values: dict[str, Any]) -> None:
        self.writes.append((section, copy.deepcopy(values)))
        self.sections.setdefault(section, {}).update(copy.deepcopy(values))


#: The note type the small test sample installs.
FIELDS = ["Word", "Meaning", "Example", "Word (audio)"]
TEMPLATES = [
    {"name": "Recognise", "front": "{{Word}}", "back": "{{Meaning}}"},
    {"name": "Recall", "front": "{{Meaning}}", "back": "{{Word}}"},
]
TOOL_TEXT = '# omnia-user-tool: {"prompt": "x"}\nVALUE = 1\n'


def sample_rows() -> list[dict[str, Any]]:
    """The test sample's Smart Notes rows."""
    return [
        {
            "field": "Meaning",
            "type": "text",
            "prompt": "Define {{Word}}",
            "provider": "",
        },
        {
            "field": "Word (audio)",
            "type": "tts",
            "provider": "edge_tts",
            "voice": "en-US-AriaNeural",
            "model": "",
            "tools": [{"tool": "user:say-it", "params": {}}],
        },
    ]


def write_sample(
    root: Path,
    sample_id: str = "vocab",
    *,
    manifest: dict[str, Any] | None = None,
    note_type: dict[str, Any] | None = None,
    entry: dict[str, Any] | None = None,
    tools: dict[str, str] | None = None,
    guide: str = "# Guide\n\nStudy it.\n",
) -> Path:
    """Write a small, valid sample folder (any part overridable) and return it."""
    folder = root / sample_id
    folder.mkdir(parents=True, exist_ok=True)
    tools = {"say-it": TOOL_TEXT} if tools is None else tools
    base_manifest: dict[str, Any] = {
        "manifest_version": 1,
        "id": sample_id,
        "title": "Vocab",
        "summary": "A small vocabulary note type.",
        "version": "1.0.0",
        "hidden": False,
        "smart_notes": "smart_notes.json",
        "guide": "guide.md",
        "memory_stage": {
            "templates": {"Recall": {"unlocks_after": "Recognise"}},
        },
        "recommended": [
            {"card": "Recognise", "feature": "Auto Flip", "setting": "On", "why": "a|b"}
        ],
    }
    base_manifest.update(manifest or {})
    SampleDocument(
        manifest=base_manifest,
        note_type=note_type
        or {
            "name": "Vocab",
            "fields": FIELDS,
            "templates": TEMPLATES,
            "css": ".card { color: red; }",
            "sort_field": "Word",
        },
        tools=tools,
    ).write(folder / DOCUMENT_FILE)
    (folder / "smart_notes.json").write_text(
        json.dumps(
            entry
            or {
                "note_type": "Vocab",
                "base_field": "Word",
                "decks": [],
                "fields": sample_rows(),
                "node_positions": {"Meaning": [1.0, 2.0]},
            }
        ),
        encoding="utf-8",
    )
    (folder / "guide.md").write_text(guide, encoding="utf-8")
    return folder


def write_bundle(
    root: Path,
    bundle_id: str = "prep",
    members: tuple[str, ...] = ("vocab", "speak"),
    *,
    manifest: dict[str, Any] | None = None,
    guide: str = "# Guide\n\nStudy them together.\n",
) -> Path:
    """Write a bundle sample (ADR-107): a manifest naming ``members``, and a guide."""
    folder = root / bundle_id
    folder.mkdir(parents=True, exist_ok=True)
    base_manifest: dict[str, Any] = {
        "manifest_version": 1,
        "id": bundle_id,
        "title": "Prep",
        "summary": "Two note types, studied together.",
        "version": "1.0.0",
        "members": list(members),
        "guide": "guide.md",
    }
    base_manifest.update(manifest or {})
    SampleDocument(manifest=base_manifest).write(folder / DOCUMENT_FILE)
    (folder / "guide.md").write_text(guide, encoding="utf-8")
    return folder


def write_member(root: Path, sample_id: str, note_type: str, *features: str) -> Path:
    """Write a plain sample whose note type is ``note_type`` (a bundle member, say),
    declaring the sample ``features``."""
    return write_sample(
        root,
        sample_id,
        manifest={"title": note_type, "features": {f: {} for f in features}},
        note_type={
            "name": note_type,
            "fields": FIELDS,
            "templates": TEMPLATES,
            "css": ".card { color: red; }",
            "sort_field": "Word",
        },
        entry={
            "note_type": note_type,
            "base_field": "Word",
            "decks": [],
            "fields": sample_rows(),
        },
    )
