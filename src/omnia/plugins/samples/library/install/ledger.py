"""What the library remembers, and what it hands to other features — both through config.

Two small writers over the :class:`~omnia.core.components.config.repository.ConfigRepository` (the config
seam; never ``mw.addonManager``, never another plugin's module):

* :class:`InstallLedger` — this plugin's OWN section: which version of which sample is
  installed, as which note type, and the fingerprint of each tool it wrote. That is what turns
  "a note type with this name exists" into "installed", "update available", "already in your
  collection" or "someone else's note type with the same name";
* :class:`NoteTypeEntryLink` — another feature's ``note_types`` map, filled in for the note
  type a sample installs: Memory Stages' (which card template plays which role, and how its
  answer overlay asks);
* :class:`NoteTypeScopeLink` — another feature's note type and card settings (its
  ``note_type_overrides``, the shared Note types / cards editor's map, ADR-098), filled in for
  the note type a sample installs: what the sample presets there (ADR-129), Voice Answer's
  fields or Answer Grading's marks for one card, say, and the scopes it switches off.

Written by section name only: this plugin never imports those features (ADR-019), so the entry
is in place whether or not that plugin is installed, enabled, or even shipped in this build —
it reads it when it is. Each entry's shape is pinned by a test on this side.

All merge onto the RAW stored section and write back only the sub-map they own, so an entry
this build does not understand survives (CONVENTIONS, "a dialog that rewrites a whole sub-map").
"""

from __future__ import annotations

import enum
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Optional, Protocol

from pydantic import BaseModel, ValidationError

from omnia.core.components.config.note_types import OVERRIDES_KEY, NoteTypeOverrides
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.answering.quick_asks import (
    QuickAsk,
    QuickAskBook,
)
from omnia.core.language.i18n import Text
from omnia.plugins.samples.library.catalog import Sample
from omnia.plugins.samples.library.install.note_type import NoteTypeNames

logger = get_logger("sample_library")

#: This plugin's config namespace (its registry id).
SECTION = "sample_library"
#: Memory Stages' config namespace — a contract with that plugin, not an import.
MEMORY_STAGE_SECTION = "memory_stage"


class ConfigSections(Protocol):
    """The slice of :class:`~omnia.core.components.config.repository.ConfigRepository` used here."""

    def raw_section(self, section: str) -> dict[str, Any]:
        """The stored section, unvalidated."""
        ...

    def update_section(self, section: str, values: dict[str, Any]) -> None:
        """Merge ``values`` into the stored section."""
        ...


class SampleStatus(enum.Enum):
    """Where a sample stands in this collection; the value is the badge's English text."""

    NOT_INSTALLED = "Not installed"
    INSTALLED = "Installed"
    OUTDATED = "Update available"
    #: Installed (the record and the note type arrived by sync) but the tools, which are files
    #: on each computer and never sync, are not on THIS one — its Smart Notes chains fail.
    TOOLS_MISSING = "Tools missing on this computer"
    #: Not installed by the library, but a note type of the sample's name already has every
    #: one of its fields and card types — usually the very note type the sample came from.
    IN_COLLECTION = "In your collection"
    #: A note type of the sample's name that is NOT the sample (fields or card types differ).
    NAME_TAKEN = "Another note type uses this name"
    COMING_SOON = "Coming soon"

    @property
    def label(self) -> str:
        """The badge text (a ``Text``: resolve it with ``tr`` where it is shown)."""
        return _LABELS[self]

    @property
    def explanation(self) -> str:
        """What the status means and what to do about it ("" when the label says it all).

        A ``Text``: resolve it with ``tr`` where it is shown.
        """
        return _EXPLANATIONS.get(self, "")


_LABELS = {
    SampleStatus.NOT_INSTALLED: Text("Not installed", "Chưa cài"),
    SampleStatus.INSTALLED: Text("Installed", "Đã cài"),
    SampleStatus.OUTDATED: Text("Update available", "Có bản cập nhật"),
    # "Tools" opens the sentence here: the sample's tools, not Anki's Tools menu.
    SampleStatus.TOOLS_MISSING: Text(  # i18n: keep
        "Tools missing on this computer", "Máy tính này thiếu công cụ của mẫu"
    ),
    SampleStatus.IN_COLLECTION: Text(
        "In your collection", "Có trong bộ sưu tập của bạn"
    ),
    SampleStatus.NAME_TAKEN: Text(
        "Another note type uses this name", "Một note type khác đang dùng tên này"
    ),
    SampleStatus.COMING_SOON: Text("Coming soon", "Sắp có"),
}

_EXPLANATIONS = {
    SampleStatus.IN_COLLECTION: Text(
        "A note type with this name already has every field and card type of the sample. "
        "Press Update to bring its card templates, styling and Smart Notes rules to this "
        "version (your fields and notes are kept), or Mark as installed to just record it, "
        "changing nothing.",
        "Một note type trùng tên đã có đủ mọi field và loại thẻ của mẫu. Bấm Cập nhật để "
        "đưa card template, giao diện và quy tắc Smart Notes của nó lên phiên bản này (field "
        "và note của bạn được giữ), hoặc Đánh dấu đã cài để chỉ ghi nhận, không đổi gì.",
    ),
    SampleStatus.NAME_TAKEN: Text(
        "You have a note type with this name, but its fields or card types differ from the "
        "sample's. Press Install to choose: update it (its fields are kept and the missing "
        "ones added), or install the sample as a copy beside it, leaving yours untouched.",
        "Bạn có một note type trùng tên, nhưng field hoặc loại thẻ của nó khác với mẫu. "
        "Bấm Cài để chọn: cập nhật nó (field được giữ và field còn thiếu được thêm), hoặc "
        "cài mẫu thành một bản sao bên cạnh, để nguyên note type của bạn.",
    ),
}


#: The statuses of a sample the library installed (its record names a note type here).
_LIBRARY_INSTALLED = frozenset(
    {SampleStatus.INSTALLED, SampleStatus.OUTDATED, SampleStatus.TOOLS_MISSING}
)


@dataclass(frozen=True)
class InstalledRecord:
    """One sample's install record.

    Attributes:
        version: The sample version installed.
        note_type: The note type it was installed as (a copy's own name for a copy); ``""``
            for a bundle, whose members keep records of their own.
        tools: ``{slug: fingerprint}`` of the tool text the library wrote.
    """

    version: str
    note_type: str
    tools: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """The stored shape."""
        return {
            "version": self.version,
            "note_type": self.note_type,
            "tools": dict(self.tools),
        }

    @classmethod
    def from_dict(cls, data: Any) -> Optional[InstalledRecord]:
        """Parse a stored record; None when it is absent or unreadable."""
        if not isinstance(data, Mapping):
            return None
        version, note_type = data.get("version"), data.get("note_type")
        if not isinstance(version, str) or not isinstance(note_type, str):
            return None
        tools = data.get("tools")
        return cls(
            version=version,
            note_type=note_type,
            tools=(
                {str(k): str(v) for k, v in tools.items()}
                if isinstance(tools, Mapping)
                else {}
            ),
        )


class InstallLedger:
    """The ``sample_library`` section's ``installed`` map: ``{sample id: record}``.

    The record lives in config that SYNCS, so it says what the COLLECTION holds. What a single
    computer holds — the tool files — is checked against the disk by the caller and passed in.
    """

    def __init__(self, repo: ConfigSections) -> None:
        self._repo = repo

    def record(self, sample_id: str) -> Optional[InstalledRecord]:
        """The stored record for ``sample_id``, or None."""
        return InstalledRecord.from_dict(self._installed().get(sample_id))

    def save(self, sample_id: str, record: InstalledRecord) -> None:
        """Store ``record``, leaving every other sample's entry exactly as stored."""
        installed = self._installed()
        installed[sample_id] = record.to_dict()
        self._repo.update_section(SECTION, {"installed": installed})

    def save_tools(self, sample_id: str, fingerprints: Mapping[str, str]) -> None:
        """Replace the record's tool fingerprints, leaving its version and note type alone."""
        record = self.record(sample_id)
        if record is not None:
            self.save(sample_id, replace(record, tools=dict(fingerprints)))

    def status(
        self,
        sample: Sample,
        note_type_names: Collection[str],
        missing_tools: Collection[str] = (),
        same_name: Optional[NoteTypeNames] = None,
    ) -> SampleStatus:
        """Where ``sample`` stands.

        Args:
            sample: The sample.
            note_type_names: The collection's note types.
            missing_tools: The sample's tools that have no file on this computer.
            same_name: The names inside the collection's note type called like the sample,
                when there is one — what tells "already the sample" from "someone else's".
        """
        if sample.note_type is None:  # a placeholder: nothing to install yet
            return SampleStatus.COMING_SOON
        record = self.record(sample.id)
        if record is not None and record.note_type in note_type_names:
            if sample.manifest.is_newer_than(record.version):
                return SampleStatus.OUTDATED  # Update writes the tools too
            if missing_tools:
                return SampleStatus.TOOLS_MISSING
            return SampleStatus.INSTALLED
        if sample.note_type.name in note_type_names:
            if same_name is not None and same_name.carries(sample.note_type):
                return SampleStatus.IN_COLLECTION
            return SampleStatus.NAME_TAKEN
        return SampleStatus.NOT_INSTALLED

    def bundle_status(
        self, bundle: Sample, members: Mapping[str, SampleStatus]
    ) -> SampleStatus:
        """Where a bundle stands, from its own record and each member's status (ADR-107).

        Recorded (the bundle was installed or updated here): up to date only when every member
        is installed by the library and current; a newer bundle, an outdated member or a member
        gone missing is an Update. Not recorded: nothing of it here is Not installed; a member
        the library installed before the bundle existed is an Update too, which adopts it
        (updates it in place, keeping its notes) and records the bundle; otherwise the members'
        own state (a name clash, or note types already in the collection) decides.

        Args:
            bundle: The bundle.
            members: Each member's own status, by sample id.
        """
        states = set(members.values())
        record = self.record(bundle.id)
        if record is not None:
            if bundle.manifest.is_newer_than(record.version):
                return SampleStatus.OUTDATED
            if states - _LIBRARY_INSTALLED or SampleStatus.OUTDATED in states:
                return SampleStatus.OUTDATED
            if SampleStatus.TOOLS_MISSING in states:
                return SampleStatus.TOOLS_MISSING
            return SampleStatus.INSTALLED
        if states <= {SampleStatus.NOT_INSTALLED}:
            return SampleStatus.NOT_INSTALLED
        if states & _LIBRARY_INSTALLED:
            return SampleStatus.OUTDATED
        if SampleStatus.NAME_TAKEN in states:
            return SampleStatus.NAME_TAKEN
        return SampleStatus.IN_COLLECTION

    def _installed(self) -> dict[str, Any]:
        stored = self._repo.raw_section(SECTION).get("installed")
        return dict(stored) if isinstance(stored, Mapping) else {}


class EntrySeed(Protocol):
    """What a sample presets in one note type's entry of another feature's ``note_types``."""

    @property
    def is_empty(self) -> bool:
        """True when there is nothing to preset."""
        ...

    def merged_into(self, stored: Any) -> dict[str, Any]:
        """The stored entry with only what it lacks filled in."""
        ...


class NoteTypeEntryLink:
    """Fills in one note type's entry of the ``note_types`` map in another feature's section."""

    def __init__(self, repo: ConfigSections, section: str) -> None:
        """Write through ``repo`` into ``[section].note_types``."""
        self._repo = repo
        self._section = section

    def has_entry(self, note_type: str) -> bool:
        """Whether ``note_type`` already has an entry in that ``note_types`` map."""
        stored = self._repo.raw_section(self._section).get("note_types")
        return isinstance(stored, Mapping) and isinstance(
            stored.get(note_type), Mapping
        )

    def write(self, note_type: str, seed: EntrySeed) -> bool:
        """Fill in what ``note_type``'s stored entry lacks; return whether it wrote.

        What the learner already set is kept, and so is every key this build does not know
        (see each seed's ``merged_into``). A ``note_types`` value that is not a map is left
        alone and logged — replacing it would destroy whatever a newer Omnia keeps there.
        """
        if seed.is_empty:
            return False
        stored = self._repo.raw_section(self._section).get("note_types")
        if stored is not None and not isinstance(stored, Mapping):
            logger.warning(
                "sample_library: %s.note_types is not a map; nothing written",
                self._section,
            )
            return False
        note_types = dict(stored or {})
        entry = seed.merged_into(note_types.get(note_type))
        if note_types.get(note_type) == entry:
            return False
        note_types[note_type] = entry
        self._repo.update_section(self._section, {"note_types": note_types})
        return True


class ScopeSeed(Protocol):
    """What a sample presets in a feature's note type and card settings."""

    @property
    def is_empty(self) -> bool:
        """True when there is nothing to preset."""
        ...

    def scopes(self) -> dict[str, dict[str, Any]]:
        """``{scope: values}``: ``""`` for the note type, else a card template's name."""
        ...

    def switches(self) -> dict[str, bool]:
        """``{scope: on}``: the scopes of :meth:`scopes` switched on or off (none: on)."""
        ...


class NoteTypeLookup:
    """The note types of one collection, as the links look them up.

    Args:
        col: The collection (None: the one open in Anki when it is asked).
    """

    def __init__(self, col: Any = None) -> None:
        self._col = col

    def id_of(self, name: str) -> Optional[int]:
        """The id of the note type ``name`` (None when there is none, or no collection open)."""
        from omnia.core.system import anki_compat

        try:
            return anki_compat.note_type_id(name, self._col)
        # Boundary: no collection open (a profile closing), or one that cannot be read.
        except Exception:
            logger.exception("sample_library: could not read note type %r", name)
            return None

    def has(self, note_type_id: str) -> bool:
        """Whether it has the note type (True when it cannot be read: nothing is then taken
        for gone)."""
        from omnia.core.system import anki_compat

        try:
            ids = {str(i) for i, _name in anki_compat.note_type_id_names(self._col)}
        # Boundary: no collection open (a profile closing), or one that cannot be read.
        except Exception:
            logger.exception("sample_library: could not read the note types")
            return True
        return note_type_id in ids


#: The note types of the collection open in Anki.
_OPEN_COLLECTION = NoteTypeLookup()


def _registered_model(section: str) -> Optional[type[BaseModel]]:
    """The settings model of the component registered as ``section`` (None: this build has no
    such component, or it has no settings model). Asked through the core registry, so the
    library imports no feature (ADR-019)."""
    from omnia.core.registry import get_registered

    model = getattr(get_registered().get(section), "config_model", None)
    return model if isinstance(model, type) and issubclass(model, BaseModel) else None


class QuickAskLink:
    """Adds the quick asks a sample ships to the learner's, each once (ADR-146).

    Args:
        repo: The config seam.
        note_type_id: The id of a note type by name (the open collection's, by default).
        exists: Whether the collection has a note type with an id (as text).
    """

    def __init__(
        self,
        repo: ConfigSections,
        note_type_id: Callable[[str], Optional[int]] = _OPEN_COLLECTION.id_of,
        exists: Callable[[str], bool] = _OPEN_COLLECTION.has,
    ) -> None:
        self._book = QuickAskBook(repo)
        self._note_type_id = note_type_id
        self._exists = exists

    def write(self, sample: str, note_type: str, asks: Sequence[QuickAsk]) -> int:
        """Add ``sample``'s asks on ``note_type``; return how many were new.

        Those on a note type that is gone move to this one: deleted and installed again, it
        has a new id. One the learner deleted is not brought back.
        """
        found = self._note_type_id(note_type) if asks else None
        if found is None:
            return 0
        self._book.rebind(sample, str(found), note_type, self._exists)
        return self._book.add_shipped(sample, asks, str(found), note_type)


class NoteTypeScopeLink:
    """Fills in one note type's (and its cards') own settings in another feature's section.

    Args:
        repo: The config seam.
        section: The feature's section name.
        note_type_id: The id of a note type by name (the open collection's, by default): the map is
            keyed by id, so a rename keeps its settings.
        model: The feature's settings model by section (the registered component's, by
            default): what each scope's preset must parse with before anything is written.
    """

    def __init__(
        self,
        repo: ConfigSections,
        section: str,
        note_type_id: Callable[[str], Optional[int]] = _OPEN_COLLECTION.id_of,
        model: Callable[[str], Optional[type[BaseModel]]] = _registered_model,
    ) -> None:
        self._repo = repo
        self._section = section
        self._note_type_id = note_type_id
        self._model = model

    def write(self, note_type: str, seed: ScopeSeed) -> bool:
        """Fill in what each of ``note_type``'s scopes lacks; return whether it wrote.

        A value a scope already has is the learner's decision, and so is every key this build
        does not know: only the keys a scope lacks are filled in. A scope's switch is set only
        on a scope this write creates: a stored scope's switch is the learner's too. A note
        type the collection does not have (yet) is logged and left alone, and so is a preset
        the feature's model cannot read (:meth:`_readable`).
        """
        scopes = seed.scopes() if not seed.is_empty else {}
        if not scopes or not self._readable(scopes):
            return False
        note_type_id = self._note_type_id(note_type)
        if note_type_id is None:
            logger.warning(
                "sample_library: no note type %r to preset %s for",
                note_type,
                self._section,
            )
            return False
        stored = NoteTypeOverrides.of_section(self._repo.raw_section(self._section))
        merged = stored
        switches = seed.switches()
        created = [card for card in scopes if not stored.has(note_type_id, card)]
        for card, preset in scopes.items():
            own = merged.values_for(note_type_id, card)
            values = {**preset, **own}
            if merged.has(note_type_id, card) and values == own:
                continue
            merged = NoteTypeOverrides(
                merged.with_entry(
                    note_type_id, note_type, values, known=frozenset(values), card=card
                )
            )
        # The note type's switch before its cards': a card stores only how it differs.
        for card in sorted(created, key=bool):
            if card in switches:
                merged = NoteTypeOverrides(
                    merged.with_enabled(note_type_id, switches[card], card=card)
                )
        if merged is stored:
            return False
        self._repo.update_section(self._section, {OVERRIDES_KEY: merged.raw()})
        return True

    def _readable(self, scopes: Mapping[str, Mapping[str, Any]]) -> bool:
        """Whether every scope's preset parses with the feature's own model.

        Shipped data gone wrong costs the sample that one feature's preset, logged: written, a
        value the model refuses would make its scope read the feature's settings instead of
        any of its own, with nothing on the learner's screen saying why. A feature this build
        does not have is written as declared (ADR-019): it reads the entry once it is there.
        """
        model = self._model(self._section)
        if model is None:
            return True
        for card, values in scopes.items():
            try:
                model.parse_obj(dict(values))
            except ValidationError:
                logger.warning(
                    "sample_library: the %s preset for %s does not parse; nothing written",
                    self._section,
                    repr(card) if card else "the note type",
                )
                return False
        return True
