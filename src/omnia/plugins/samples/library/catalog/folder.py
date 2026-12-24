"""One sample folder, its files checked against its manifest (:class:`Sample`)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from omnia.plugins.samples.library.catalog.declarations import MemoryStageEntry
from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
    SampleDocumentError,
)
from omnia.plugins.samples.library.catalog.manifest import SampleManifest
from omnia.plugins.samples.library.catalog.presets import (
    FeaturePresets,
    SampleQuickAsks,
)
from omnia.plugins.samples.library.catalog.validation import (
    DEFAULT_LANGUAGE,
    ManifestError,
    inside,
    read_json,
    read_text,
)
from omnia.plugins.samples.library.install.note_type import (
    NoteTypeSpec,
    NoteTypeSpecError,
)
from omnia.plugins.samples.library.install.smart_notes_entry import (
    referenced_user_tools,
)


@dataclass(frozen=True)
class Sample:
    """One validated sample: its manifest and everything it would install, already read."""

    manifest: SampleManifest
    directory: Path
    note_type: Optional[NoteTypeSpec]
    smart_notes_entry: Optional[dict[str, Any]]
    tools: dict[str, str]
    guides: dict[str, str]

    @property
    def guide(self) -> str:
        """The English study guide (the one every sample has)."""
        return self.guide_in(DEFAULT_LANGUAGE)

    @property
    def languages(self) -> tuple[str, ...]:
        """The languages the guide can be read in, English first."""
        return tuple(
            sorted(self.guides, key=lambda lang: (lang != DEFAULT_LANGUAGE, lang))
        )

    def guide_in(self, language: str) -> str:
        """The guide in ``language``; in English when it has no such version ("" for none)."""
        return self.guides.get(language) or self.guides.get(DEFAULT_LANGUAGE, "")

    @property
    def id(self) -> str:
        """The sample's id (its folder name)."""
        return self.manifest.id

    @property
    def title(self) -> str:
        """The title the library lists."""
        return self.manifest.title

    @property
    def is_bundle(self) -> bool:
        """Whether it installs other samples as one (its manifest's ``members``, ADR-107)."""
        return self.manifest.is_bundle

    @property
    def installable(self) -> bool:
        """Whether there is something to install: a note type, or a bundle's members (a
        placeholder sample has neither)."""
        return self.note_type is not None or self.is_bundle

    @classmethod
    def load(cls, directory: Path) -> Sample:
        """Read and validate the sample in ``directory``.

        Raises:
            ManifestError: The folder is not a usable sample.
        """
        try:
            document = SampleDocument.read(directory / DOCUMENT_FILE)
        except SampleDocumentError as exc:
            raise ManifestError(f"{DOCUMENT_FILE}: {exc}") from exc
        manifest = SampleManifest.from_dict(
            document.manifest_data(), folder_name=directory.name
        )
        note_type: Optional[NoteTypeSpec] = None
        entry: Optional[dict[str, Any]] = None
        if manifest.is_bundle and document.note_type is not None:
            raise ManifestError(
                "a bundle installs its members' note types, not one of its own"
            )
        if document.note_type is not None:
            try:
                note_type = NoteTypeSpec.from_dict(document.note_type)
            except NoteTypeSpecError as exc:
                raise ManifestError(f"{DOCUMENT_FILE}: {exc}") from exc
        elif (
            manifest.smart_notes_file
            or manifest.tools
            or not manifest.memory_stage.is_empty
            or not manifest.settings.is_empty
            or manifest.quick_asks
        ):
            raise ManifestError(
                "Smart Notes settings, tools, roles, feature settings and quick asks need a "
                "note type"
            )
        if manifest.smart_notes_file and note_type is not None:
            entry = _smart_notes_entry(
                read_json(inside(directory, manifest.smart_notes_file)), note_type
            )
        tools = dict(document.tools)
        if entry is not None:
            _require_shipped_tools(entry, manifest.tools)
        if note_type is not None:
            _require_known_templates(manifest.memory_stage, note_type)
            _require_preset_names(manifest.settings, note_type)
            _require_quick_ask_names(manifest, note_type)
            _require_retired_fields(manifest, note_type)
        guides = {}
        for language, name in manifest.guide_files.items():
            path = inside(directory, name)
            # A missing translation is simply not offered; the English guide is optional too
            # (a sample with none shows an empty pane rather than being left out).
            if path.is_file():
                guides[language] = read_text(path)
        return cls(
            manifest=manifest,
            directory=directory,
            note_type=note_type,
            smart_notes_entry=entry,
            tools=tools,
            guides=guides,
        )


def _smart_notes_entry(data: Any, note_type: NoteTypeSpec) -> dict[str, Any]:
    """Validate one Smart Notes ``note_types[]`` entry against the sample's note type.

    Only what an install relies on is checked — the rows are a list of objects, each naming a
    real field once, and the base field is real. Everything else in a row is Smart Notes' to
    interpret and is carried through verbatim.
    """
    if not isinstance(data, Mapping):
        raise ManifestError("the Smart Notes file must hold one note type entry")
    rows = data.get("fields", [])
    if not isinstance(rows, list) or not all(isinstance(r, Mapping) for r in rows):
        raise ManifestError(
            "the Smart Notes entry's 'fields' must be a list of objects"
        )
    known = set(note_type.fields)
    seen: set[str] = set()
    for row in rows:
        name = row.get("field")
        if not isinstance(name, str) or name not in known:
            raise ManifestError(f"a Smart Notes row names an unknown field: {name!r}")
        if name in seen:
            raise ManifestError(f"two Smart Notes rows for the field {name!r}")
        seen.add(name)
    base = data.get("base_field", "")
    if base and base not in known:
        raise ManifestError(f"the Smart Notes base field {base!r} is not a field")
    return dict(data)


def _require_shipped_tools(entry: Mapping[str, Any], shipped: Sequence[str]) -> None:
    missing = sorted(set(referenced_user_tools(entry)) - set(shipped))
    if missing:
        raise ManifestError(
            f"Smart Notes chains use user tools the sample does not ship: {missing}"
        )


def _require_known_templates(entry: MemoryStageEntry, note_type: NoteTypeSpec) -> None:
    unknown = sorted(entry.template_names() - {t.name for t in note_type.templates})
    if unknown:
        raise ManifestError(
            f"memory_stage names templates that do not exist: {unknown}"
        )
    missing = sorted(entry.field_names() - set(note_type.fields))
    if missing:
        raise ManifestError(f"memory_stage names fields that do not exist: {missing}")


def _require_retired_fields(manifest: SampleManifest, note_type: NoteTypeSpec) -> None:
    """Every rename and carry ends on one of the note type's fields; what goes is gone."""
    retired = manifest.retired_fields
    for rename in retired.renames:
        if rename.new not in note_type.fields:
            raise ManifestError(
                f"field_renames renames to a missing field: {rename.new!r}"
            )
    for removal in retired.removals:
        if removal.into and removal.into not in note_type.fields:
            raise ManifestError(
                f"field_removals hands content to a missing field: {removal.into!r}"
            )
    for name in retired.names():
        if name in note_type.fields:
            raise ManifestError(f"a renamed or removed field is still there: {name!r}")


def _require_quick_ask_names(manifest: SampleManifest, note_type: NoteTypeSpec) -> None:
    """Every field and card template a quick ask names is the note type's."""
    templates = [template.name for template in note_type.templates]
    strays = list(
        SampleQuickAsks.strays(manifest.quick_asks, note_type.fields, templates)
    )
    if strays:
        raise ManifestError(f"quick_asks names what does not exist: {strays}")


def _require_preset_names(presets: FeaturePresets, note_type: NoteTypeSpec) -> None:
    """Every field and card template a feature's preset names is the note type's."""
    for section, preset in presets.by_section.items():
        missing = sorted(preset.field_names() - set(note_type.fields))
        if missing:
            raise ManifestError(
                f"settings {section!r} names fields that do not exist: {missing}"
            )
        unknown = sorted(
            preset.template_names() - {t.name for t in note_type.templates}
        )
        if unknown:
            raise ManifestError(
                f"settings {section!r} names templates that do not exist: {unknown}"
            )
