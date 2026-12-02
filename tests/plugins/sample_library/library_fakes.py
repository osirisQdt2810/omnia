"""Fakes for the sample-library tests: a collection, a config repository, a sample folder.

Named ``library_fakes`` rather than ``conftest``/``fakes``: pytest puts every non-package test
directory on ``sys.path``, so a second ``conftest`` would shadow the root one and a second
``fakes`` would collide with ``tests/benchmarks/fakes.py`` (see ``transfer_fakes.py``).

The collection fake mirrors the slice of Anki's API the installer calls — ``models.new`` /
``new_field`` / ``add_field`` / ``new_template`` / ``add_template`` / ``set_sort_index`` /
``add_dict`` / ``update_dict``, the config getters/setters with ``undoable``, and the custom
undo entry pair — and records every call so a test can assert there was ONE undo step.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any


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
        field["ord"] = len(model["flds"])
        model["flds"].append(field)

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
        self._next_id += 1
        stored["id"] = self._next_id
        self._by_name[stored["name"]] = stored
        return "changes"

    def use_count(self, model: dict[str, Any]) -> int:
        return self.notes.get(model["name"], 0)

    def update_dict(self, model: dict[str, Any]) -> str:
        assert model["name"] in self._by_name, "update_dict on an unknown note type"
        if self.fail_update:
            raise RuntimeError("backend refused the note type")
        self._log.append(f"update_dict:{model['name']}")
        self._by_name[model["name"]] = copy.deepcopy(model)
        return "changes"


class FakeCollection:
    """The slice of ``anki.collection.Collection`` the installer and exporter use."""

    def __init__(self) -> None:
        self.log: list[str] = []
        self.models = FakeModels(self.log)
        self.config: dict[str, Any] = {}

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
    """The two ``ConfigRepository`` methods the library uses, over an in-memory dict."""

    def __init__(self, sections: dict[str, Any] | None = None) -> None:
        self.sections: dict[str, Any] = copy.deepcopy(sections or {})
        self.writes: list[tuple[str, dict[str, Any]]] = []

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
    (folder / "tools").mkdir(parents=True, exist_ok=True)
    tools = {"say-it": TOOL_TEXT} if tools is None else tools
    base_manifest: dict[str, Any] = {
        "manifest_version": 1,
        "id": sample_id,
        "title": "Vocab",
        "summary": "A small vocabulary note type.",
        "version": "1.0.0",
        "hidden": False,
        "note_type": "note_type.json",
        "smart_notes": "smart_notes.json",
        "guide": "guide.md",
        "tools": sorted(tools),
        "word_mastery": {
            "core_templates": ["Recognise", "Recall"],
            "truth_templates": ["Recall"],
            "relation_templates": [],
        },
        "recommended": [
            {"card": "Recognise", "feature": "Auto Flip", "setting": "On", "why": "a|b"}
        ],
    }
    base_manifest.update(manifest or {})
    (folder / "manifest.json").write_text(json.dumps(base_manifest), encoding="utf-8")
    (folder / "note_type.json").write_text(
        json.dumps(
            note_type
            or {
                "name": "Vocab",
                "fields": FIELDS,
                "templates": TEMPLATES,
                "css": ".card { color: red; }",
                "sort_field": "Word",
            }
        ),
        encoding="utf-8",
    )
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
    for slug, text in tools.items():
        (folder / "tools" / f"{slug}.py").write_text(text, encoding="utf-8")
    (folder / "guide.md").write_text(guide, encoding="utf-8")
    return folder
