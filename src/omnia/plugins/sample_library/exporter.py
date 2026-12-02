"""Writing an existing note type out as a sample folder — a developer aid, not a UI feature.

Used to REFRESH a shipped sample after its note type was improved in a real collection: the
templates, the CSS, the Smart Notes rules and the user tools they call are written into
``samples/<id>/`` exactly as an install would read them back, and the manifest's ``tools`` list
is brought in line. Everything else in the manifest — title, summary, version, roles,
recommendations — is a human's and is left alone; bump ``version`` by hand so installed copies
show "Update available".

What would identify one person's setup never ships: deck ids and the graph layout are cleared,
and a rule run by a non-public provider (a ``custom:`` endpoint, the self-hosted slot) loses its
provider, model and voice. A cloze note type is refused — a sample cannot describe one yet.

Run it from Anki's debug console (*Tools → Debug Console*) against the open collection, e.g.
``SampleExporter(mw.col, UserToolFolder(<user_files>/tools)).export("AnkiVocabulary",
Path("<repo>/samples/ankivocabulary"))``.

The output is deterministic (stable key order, one-space JSON indent, as the shipped samples
use), so re-exporting an unchanged note type leaves ``git diff`` empty — checked against a real
Anki collection as well as the test fake.
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from omnia.plugins.sample_library.catalog import MANIFEST_FILE, MANIFEST_VERSION
from omnia.plugins.sample_library.note_type import NoteTypeSpec, NoteTypeSpecError
from omnia.plugins.sample_library.smart_notes_entry import (
    SMART_NOTES_CONFIG_KEY,
    portable_entry,
    referenced_user_tools,
)
from omnia.plugins.sample_library.tools import UserToolFolder

NOTE_TYPE_FILE = "note_type.json"
SMART_NOTES_FILE = "smart_notes.json"


class ExportError(RuntimeError):
    """The note type cannot be exported (the message says why)."""


@dataclass(frozen=True)
class ExportResult:
    """What an export wrote."""

    directory: Path
    note_type: str
    tools: tuple[str, ...]
    has_smart_notes: bool


class SampleExporter:
    """Exports one note type, its Smart Notes entry and its user tools into a sample folder."""

    def __init__(
        self,
        col: Any,
        tools: UserToolFolder,
        public_providers: Optional[Collection[str]] = None,
    ) -> None:
        """Bind the exporter.

        Args:
            col: The open collection.
            tools: The user tools folder to read referenced tools from.
            public_providers: Provider names that may ship; defaults to every registered
                provider except the self-hosted slot (:func:`public_provider_names`).
        """
        self._col = col
        self._tools = tools
        self._public = (
            frozenset(public_providers)
            if public_providers is not None
            else public_provider_names()
        )

    def export(self, note_type: str, destination: Path) -> ExportResult:
        """Write ``note_type`` into ``destination`` (created if absent).

        Raises:
            ExportError: No such note type, or a tool its rules use is not on this machine.
        """
        model = self._col.models.by_name(note_type)
        if model is None:
            raise ExportError(f"There is no note type called {note_type!r}.")
        try:
            spec = NoteTypeSpec.from_anki_model(model)
        except NoteTypeSpecError as exc:
            raise ExportError(str(exc)) from exc
        entry = self._entry(note_type)
        slugs = referenced_user_tools(entry) if entry is not None else []
        sources = {slug: self._tools.read(slug) for slug in slugs}
        missing = [slug for slug, text in sources.items() if text is None]
        if missing:
            raise ExportError(f"These user tools are not on this machine: {missing}")

        destination.mkdir(parents=True, exist_ok=True)
        _write_json(destination / NOTE_TYPE_FILE, spec.to_dict())
        if entry is not None:
            # Sorted: Anki's config store hands a blob back with its keys sorted, while a
            # fake (or a fresh install) keeps insertion order. Sorting makes the file the same
            # whichever way the entry was read.
            _write_json(destination / SMART_NOTES_FILE, entry, sort_keys=True)
        self._write_tools(destination / "tools", sources)
        self._write_manifest(destination, note_type, entry is not None, slugs)
        return ExportResult(
            directory=destination,
            note_type=note_type,
            tools=tuple(slugs),
            has_smart_notes=entry is not None,
        )

    def _entry(self, note_type: str) -> Optional[dict[str, Any]]:
        """The note type's Smart Notes entry, made safe to ship (see ``portable_entry``)."""
        blob = self._col.get_config(SMART_NOTES_CONFIG_KEY, None)
        entries = blob.get("note_types", []) if isinstance(blob, Mapping) else []
        for entry in entries:
            if isinstance(entry, Mapping) and entry.get("note_type") == note_type:
                return portable_entry(entry, self._public)
        return None

    @staticmethod
    def _write_tools(folder: Path, sources: Mapping[str, Optional[str]]) -> None:
        """Make ``folder`` hold exactly ``sources`` — a stale tool would ship otherwise."""
        folder.mkdir(parents=True, exist_ok=True)
        for stale in folder.glob("*.py"):
            if stale.stem not in sources:
                stale.unlink()
        for slug, text in sources.items():
            (folder / f"{slug}.py").write_text(text or "", encoding="utf-8")

    @staticmethod
    def _write_manifest(
        destination: Path, note_type: str, has_entry: bool, slugs: list[str]
    ) -> None:
        """Bring the manifest's file names and tool list in line; keep everything else.

        A folder with no manifest yet gets a HIDDEN skeleton, so a half-authored sample is
        never offered to users before someone has written its title, summary and guide.
        """
        path = destination / MANIFEST_FILE
        current: dict[str, Any] = (
            json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        )
        manifest = dict(current) or {
            "manifest_version": MANIFEST_VERSION,
            "id": destination.name,
            "title": note_type,
            "summary": "",
            "version": "1.0.0",
            "hidden": True,
            "guide": "guide.md",
        }
        manifest.update(
            note_type=NOTE_TYPE_FILE,
            smart_notes=SMART_NOTES_FILE if has_entry else "",
            tools=list(slugs),
        )
        if manifest != current:
            path.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )


def public_provider_names() -> frozenset[str]:
    """Every registered LLM/TTS provider except the retired self-hosted slot.

    Read from the core registries (plugins may import ``core``). The self-hosted slot is a
    real registered name, but what it points at is one person's server.
    """
    from omnia.core.config.models import LEGACY_ENDPOINT_PROVIDER
    from omnia.core.providers.llm.registry import available_llm_providers
    from omnia.core.providers.tts.registry import available_tts_providers

    names = {*available_llm_providers(), *available_tts_providers()}
    return frozenset(names - {LEGACY_ENDPOINT_PROVIDER})


def _write_json(path: Path, data: Any, *, sort_keys: bool = False) -> None:
    """The shipped samples' JSON style: one-space indent, real Unicode, a final newline."""
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=sort_keys)
    path.write_text(text + "\n", encoding="utf-8")
