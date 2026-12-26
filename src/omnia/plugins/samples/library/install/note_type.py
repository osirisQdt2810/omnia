"""A note type as a sample carries it: fields in order, card templates, CSS, the sort field.

A sample's note type (the Note type sections of ``sample.md``) deliberately holds only what
defines the note type's SHAPE, not Anki's own legacy dict. That dict carries ids,
``usn``/``mod`` sync stamps, ordinals and per-field editor settings that belong to the
collection it came from; copying them into another collection is how an install grafts itself
onto an unrelated note type or trips the backend's sync checks (the smart-notes bundle import
had to zero three of those keys for exactly that reason). A sample is rebuilt through Anki's
own constructors instead, which mint everything else fresh.

Pure logic — no ``aqt``/``anki`` — so the format unit-tests headless.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from omnia.plugins.samples.library.install.retired_fields import (
        FieldCarry,
        FieldRename,
        RetiredFields,
    )

#: Anki's note type kinds. A sample carries no kind yet, so it can only describe a STANDARD
#: note type; a cloze one would be rebuilt as standard and lose its cloze cards.
STANDARD_KIND = 0
CLOZE_KIND = 1

_TAG_RE = re.compile(r"\{\{([^{}]+)\}\}")
#: A section with no other section in it.
_SECTION_RE = re.compile(
    r"\{\{(?P<kind>[#^])(?P<name>[^{}]+)\}\}(?P<body>(?:(?!\{\{[#^/]).)*)"
    r"\{\{/(?P=name)\}\}",
    re.DOTALL,
)


class NoteTypeSpecError(ValueError):
    """A sample's note type is not usable (the message names what is wrong)."""


@dataclass(frozen=True)
class TemplateSpec:
    """One card template: its name and the question / answer HTML."""

    name: str
    front: str
    back: str

    def to_dict(self) -> dict[str, str]:
        """The JSON shape (``name``, ``front``, ``back``)."""
        return {"name": self.name, "front": self.front, "back": self.back}

    def may_make_card(self, empty: Collection[str]) -> bool:
        """Whether some note with nothing in the fields ``empty`` may get this card.

        Anki makes a card when its front shows a field that is not empty. What the note holds
        in its other fields is not known here, so each of them may be filled or not.
        """
        front = self.front
        # The innermost sections first: one that holds no other.
        while section := _SECTION_RE.search(front):
            gone = section["kind"] == "#" and section["name"].strip() in empty
            body = "" if gone else section["body"]
            front = front[: section.start()] + body + front[section.end() :]
        return any(name not in empty for name in _shown(front))

    def gap_refs(self) -> set[str]:
        """The fields this template shows where an empty value leaves a gap, on either side.

        A tag is ``{{Field}}``, ``{{#Field}}``/``{{^Field}}``/``{{/Field}}`` (sections) or
        ``{{filter:...:Field}}``; the field is what follows the last colon. A section only
        tests its field, and a field shown only inside its own ``{{#Field}}…{{/Field}}``
        section renders nothing when it is empty: neither leaves a gap. ``FrontSide`` and the
        like come out too, which is harmless: callers intersect with real field names.
        """
        return {
            name
            for side in (self.front, self.back)
            for name in _shown(side)
            if name in _shown(_without_sections_of(name, side))
        }


@dataclass(frozen=True)
class NoteTypeSpec:
    """The shape of one note type, validated on construction.

    Attributes:
        name: The note type's name as the sample installs it.
        fields: Field names, in the editor's order.
        templates: Card templates, in Anki's card order.
        css: The shared card styling.
        sort_field: The field the Browser sorts by; one of :attr:`fields`.
    """

    name: str
    fields: tuple[str, ...]
    templates: tuple[TemplateSpec, ...]
    css: str
    sort_field: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise NoteTypeSpecError("the note type has no name")
        if not self.fields:
            raise NoteTypeSpecError(f"{self.name!r} has no fields")
        if not self.templates:
            raise NoteTypeSpecError(f"{self.name!r} has no card templates")
        # Anki compares field and template names case-insensitively, so a pair differing only
        # in case would be refused at install — after the user had already said yes.
        _require_unique("field", self.fields)
        _require_unique("template", [t.name for t in self.templates])
        if self.sort_field not in self.fields:
            raise NoteTypeSpecError(
                f"sort field {self.sort_field!r} is not one of {self.name!r}'s fields"
            )

    @property
    def sort_index(self) -> int:
        """The sort field's position in :attr:`fields`."""
        return self.fields.index(self.sort_field)

    def template(self, name: str) -> TemplateSpec | None:
        """The template called ``name``, or None."""
        return next((t for t in self.templates if t.name == name), None)

    def to_dict(self) -> dict[str, Any]:
        """The raw shape a sample document carries (key order kept stable for clean diffs)."""
        return {
            "name": self.name,
            "fields": list(self.fields),
            "templates": [t.to_dict() for t in self.templates],
            "css": self.css,
            "sort_field": self.sort_field,
        }

    @classmethod
    def from_dict(cls, data: Any) -> NoteTypeSpec:
        """Parse the raw shape a sample document carries.

        Raises:
            NoteTypeSpecError: A key is missing or has the wrong type, or the shape is invalid.
        """
        if not isinstance(data, Mapping):
            raise NoteTypeSpecError("the note type must be a JSON object")
        fields = data.get("fields")
        templates = data.get("templates")
        if not isinstance(fields, list) or not all(isinstance(f, str) for f in fields):
            raise NoteTypeSpecError("'fields' must be a list of field names")
        if not isinstance(templates, list) or not all(
            isinstance(t, Mapping) for t in templates
        ):
            raise NoteTypeSpecError("'templates' must be a list of objects")
        # A sample that names no sort field sorts by its first field, as Anki does.
        sort_field = _text(data, "sort_field", required=False)
        if not sort_field and fields:
            sort_field = fields[0]
        return cls(
            name=_text(data, "name"),
            fields=tuple(fields),
            templates=tuple(
                TemplateSpec(
                    name=_text(t, "name"),
                    front=_text(t, "front"),
                    back=_text(t, "back"),
                )
                for t in templates
            ),
            css=_text(data, "css", required=False),
            sort_field=sort_field,
        )

    @classmethod
    def from_anki_model(cls, model: Mapping[str, Any]) -> NoteTypeSpec:
        """Read the shape out of Anki's legacy note type dict (what the exporter starts from).

        Raises:
            NoteTypeSpecError: The dict does not describe a usable note type, or is a cloze
                note type (which a spec cannot describe yet — see :data:`CLOZE_KIND`).
        """
        if int(model.get("type", STANDARD_KIND) or STANDARD_KIND) == CLOZE_KIND:
            raise NoteTypeSpecError(
                f"{model.get('name')!r} is a cloze note type; samples can only carry "
                "standard note types for now"
            )
        fields = [str(f.get("name", "")) for f in model.get("flds", [])]
        sort_index = int(model.get("sortf", 0) or 0)
        return cls(
            name=str(model.get("name", "")),
            fields=tuple(fields),
            templates=tuple(
                TemplateSpec(
                    name=str(t.get("name", "")),
                    front=str(t.get("qfmt", "")),
                    back=str(t.get("afmt", "")),
                )
                for t in model.get("tmpls", [])
            ),
            css=str(model.get("css", "")),
            sort_field=fields[sort_index] if 0 <= sort_index < len(fields) else "",
        )


@dataclass(frozen=True)
class NoteTypeNames:
    """The field and card type names of a note type in the collection.

    All the library needs to recognise a note type that already IS a sample — typically the
    one the sample was exported from, on the computer it was built on.
    """

    fields: tuple[str, ...]
    templates: tuple[str, ...]

    def carries(self, spec: NoteTypeSpec) -> bool:
        """Every field and card type of ``spec`` is here, spelled exactly the same.

        Exact, not Anki's case-insensitive match: Smart Notes rules and Memory Stages roles
        match names exactly, so a case-only difference is not the sample. Extra fields and
        card types of the user's own do not matter.
        """
        return set(spec.fields) <= set(self.fields) and {
            t.name for t in spec.templates
        } <= set(self.templates)


def same_name(a: str, b: str) -> bool:
    """Whether two field / template names are the same name to Anki (case-insensitive)."""
    return a.strip().casefold() == b.strip().casefold()


def _require_unique(kind: str, names: Any) -> None:
    seen: set[str] = set()
    for name in names:
        if not str(name).strip():
            raise NoteTypeSpecError(f"a {kind} has no name")
        key = str(name).strip().casefold()
        if key in seen:
            raise NoteTypeSpecError(f"the {kind} {name!r} appears twice")
        seen.add(key)


def _shown(source: str) -> set[str]:
    """The fields ``source`` puts on the card: every tag but a section's (``#``/``^``/``/``)."""
    return {
        tag.split(":")[-1].strip()
        for tag in (raw.strip() for raw in _TAG_RE.findall(source))
        if tag and tag[0] not in "#^/"
    }


def _without_sections_of(name: str, source: str) -> str:
    """``source`` with every ``{{#name}}…{{/name}}`` section cut out."""
    field = re.escape(name)
    return re.sub(
        r"\{\{#\s*" + field + r"\s*\}\}.*?\{\{/\s*" + field + r"\s*\}\}",
        "",
        source,
        flags=re.DOTALL,
    )


def _text(data: Mapping[str, Any], key: str, *, required: bool = True) -> str:
    value = data.get(key, None if required else "")
    if not isinstance(value, str):
        raise NoteTypeSpecError(f"{key!r} must be a string")
    return value


@dataclass(frozen=True)
class NoteTypeDiff:
    """How an existing note type differs from a sample's (what an update would change).

    Attributes:
        fields_to_add: Sample fields the note type lacks, in the sample's order.
        templates_to_add: Sample card types it lacks.
        templates_waiting: Those of them that no existing note can have a card of yet: their
            fronts need a field the update adds.
        templates_to_update: Card types both have (their front/back would be rewritten).
        templates_kept: The user's own card types, which an update leaves alone.
        css_changes: The styling differs, so an update would replace the user's.
        case_mismatches: ``(theirs, the sample's)`` names that differ only in case. Anki
            treats them as one name, but Smart Notes rules and Memory Stages roles match
            names exactly, so an update over them would configure fields that do not exist.
        blank_fields: Added fields that the rewritten/added templates render outside their
            own ``{{#Field}}`` section — existing notes have them empty, so those cards show
            a gap until they are generated.
        fields_to_rename: The sample's renames that apply, with ``old`` as the note type
            spells it.
        fields_to_remove: Fields removed: the sample dropped them, or a renamed field
            replaces them (see :mod:`~.retired_fields`).
        fields_to_carry: Before the removal, which field takes which removed field's content
            on the notes that need it.
    """

    fields_to_add: tuple[str, ...] = ()
    templates_to_add: tuple[str, ...] = ()
    templates_waiting: tuple[str, ...] = ()
    templates_to_update: tuple[str, ...] = ()
    templates_kept: tuple[str, ...] = ()
    css_changes: bool = False
    case_mismatches: tuple[tuple[str, str], ...] = ()
    blank_fields: tuple[str, ...] = ()
    fields_to_rename: tuple[FieldRename, ...] = ()
    fields_to_remove: tuple[str, ...] = ()
    fields_to_carry: tuple[FieldCarry, ...] = ()

    @classmethod
    def between(
        cls,
        model: Mapping[str, Any],
        spec: NoteTypeSpec,
        retired: RetiredFields | None = None,
    ) -> NoteTypeDiff:
        """Compare Anki's note type dict ``model`` with ``spec``, after ``retired``."""
        fields = [str(f.get("name", "")) for f in model.get("flds", [])]
        changes = retired.resolve(fields) if retired is not None else None
        if changes is not None:
            fields = [f for f in fields if f not in changes.removed]
            for rename in changes.renames:
                fields[fields.index(rename.old)] = rename.new
        templates = [str(t.get("name", "")) for t in model.get("tmpls", [])]
        sample_templates = [t.name for t in spec.templates]
        fields_to_add = tuple(f for f in spec.fields if _match(f, fields) is None)
        waiting = tuple(
            t.name
            for t in spec.templates
            if _match(t.name, templates) is None and not t.may_make_card(fields_to_add)
        )
        # A card no existing note has shows nobody a gap.
        rendered = set().union(
            *(t.gap_refs() for t in spec.templates if t.name not in waiting)
        )
        return cls(
            fields_to_add=fields_to_add,
            templates_to_add=tuple(
                t for t in sample_templates if _match(t, templates) is None
            ),
            templates_waiting=waiting,
            templates_to_update=tuple(
                t for t in sample_templates if _match(t, templates) is not None
            ),
            templates_kept=tuple(
                t for t in templates if _match(t, sample_templates) is None
            ),
            css_changes=str(model.get("css", "")) != spec.css,
            case_mismatches=(
                *_case_only(spec.fields, fields),
                *_case_only(sample_templates, templates),
            ),
            blank_fields=tuple(f for f in fields_to_add if f in rendered),
            fields_to_rename=changes.renames if changes else (),
            fields_to_remove=changes.removed if changes else (),
            fields_to_carry=changes.carries if changes else (),
        )

    @property
    def changes_schema(self) -> bool:
        """Adding, renaming or removing a field, or adding a card type, is a schema change.

        AnkiWeb then needs a full sync.
        """
        return bool(
            self.fields_to_add
            or self.templates_to_add
            or self.fields_to_rename
            or self.fields_to_remove
        )


def _match(name: str, names: list[str]) -> str | None:
    """The entry of ``names`` that is ``name`` to Anki (case-insensitively), or None."""
    return next((n for n in names if same_name(n, name)), None)


def _case_only(
    ours: list[str] | tuple[str, ...], theirs: list[str]
) -> list[tuple[str, str]]:
    """``(their name, our name)`` for every name both have, spelled with different case."""
    pairs = []
    for name in ours:
        match = _match(name, theirs)
        if match is not None and match != name:
            pairs.append((match, name))
    return pairs
