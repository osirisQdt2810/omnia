"""One sample feature's settings, as the one page that draws them edits them (pure).

A sample's own feature is drawn on that sample's pane (:meth:`FeatureSettings.payload`): the
form is about the sample's note types alone, with nothing to add. A feature samples share is a
tab of the Features pane (:meth:`FeatureSettings.pane_payload`), where it is given to other
note types: only the installed samples' are offered. Which of the two a feature gets is
:class:`~omnia.gui.samples.library.places.FeaturePlaces`' to say; both read and write
the same stored values. What the form shows comes from the same resolver the reviewer runs on
(:class:`~omnia.plugins.samples.sample.scope.FeatureScopeResolver`), so the form and the
cards cannot disagree about where a feature is on. What a save writes follows the config rules
every settings dialog follows (CONVENTIONS, "Config schema"; ADR-010):

* only what the learner changed is written. A note type's row that was not touched writes
  nothing, so it keeps following its sample's declaration and the feature's old switch; a row
  that was edited writes its changed keys and ``enabled``, which pins its state from then on;
* the ``note_types`` table is merged onto the STORED one
  (:class:`~omnia.gui.shell.settings.form.controls.note_type_map.NoteTypeMap`), so a note type this
  collection does not list, and a key this build does not draw, survive;
* nothing is written when the section would no longer parse.

On the pane of a bundle that declares the feature's defaults itself (ADR-128,
:meth:`~omnia.plugins.samples.sample.FeatureDeclarations.settings_owner`), the form edits that
bundle's own settings: it opens on what the bundle declares under the learner's block
``[<feature>].bundles.<bundle id>``, and a save merges the changed keys into that block. Its
members' switches are note type entries like any other.

No Qt and no ``aqt``: the page draws the form from :meth:`FeatureSettings.payload` and posts it
back as it changes (:meth:`FeatureSettings.save_posted`).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from pydantic import ValidationError

from omnia.core.components.config.fields import ConfigField
from omnia.core.components.config.schema import schema_from_model
from omnia.core.language.i18n import Text, t, tr
from omnia.gui.shell.settings.form import (
    ShortcutDescriber,
    field_payload,
    panel_payload,
)
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.gui.shell.settings.form.controls.note_type_map import (
    CARDS,
    KIND,
    NoteTypeMap,
)
from omnia.plugins.samples.sample import (
    FeatureDeclarations,
    SampleFeature,
)
from omnia.plugins.samples.sample.scope import (
    BUNDLES_KEY,
    ENABLED_KEY,
    NOTE_TYPES_KEY,
    FeatureScopeResolver,
    merged_bundles,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.gui.samples.library.leads import SettingLeads
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
    from omnia.plugins.samples.library.catalog import Sample, SampleFeatureDecl

#: The heading over the note types a feature is on, where there may be several.
NOTE_TYPES = Text("Note types", "Note type")

#: The heading over a bundle's members, each with its switch (:meth:`FeatureSettings.members_payload`).
MEMBERS = Text("Note types in this bundle", "Các note type trong gói này")

#: The heading, on a bundle's page, over the note types drawn with their whole entry: a member
#: whose entry holds more than its switch, and a note type that is not the bundle's.
OWN_ENTRIES = Text(
    "Note types with settings of their own", "Các note type có cài đặt riêng"
)

#: The key a bundle member's switch is posted under: this, then its note type's name. A config
#: key never holds a colon, so it cannot meet a setting's key.
MEMBER_KEY = "note_types:"


@dataclass(frozen=True)
class BundleMember:
    """One member of a bundle as its feature form shows it (ADR-107).

    Attributes:
        note_type: The note type it is installed as.
        role: What it is for ("Learning"), or ``""`` when the bundle names nothing.
        help: The sentence behind the role's ⓘ, with an example; ``""`` with no role.
    """

    note_type: str
    role: str = ""
    help: str = ""


class FeatureSettings:
    """The form of ONE sample feature: what it draws, and what a save writes."""

    def __init__(
        self,
        feature: type[SampleFeature],
        declarations: FeatureDeclarations,
        config: Any,
        sample: Optional[Sample] = None,
        leads: Optional[SettingLeads] = None,
    ) -> None:
        """Read the feature's current state.

        Args:
            feature: The sample feature.
            declarations: What the installed samples declare (and the stored state).
            config: The config repository (``raw_section`` / ``update_section``).
            sample: The sample whose pane draws the form; a bundle declaring the feature's
                defaults has the form edit its own settings (installed or not), any other
                (or none) the shared ones.
            leads: What the feature leans on elsewhere, listed under each note type's entry;
                None: it is not drawn (a save).
        """
        self.feature = feature
        self._config = config
        self._resolver = declarations.resolver(feature)
        self._declarations = declarations.declared(feature)
        self._leads = leads
        #: The bundle whose own settings the form edits; ``""``: the shared ones.
        self.bundle = FeatureDeclarations.settings_owner(feature, sample)
        # Read as the path runs on them: defaults that do not parse are none (ADR-128).
        self._declared = (
            FeatureScopeResolver.readable_defaults(
                feature, self.bundle, FeatureDeclarations.own_defaults(feature, sample)
            )
            if sample is not None and self.bundle
            else {}
        )
        schema = schema_from_model(feature.config_model)
        self._map = next(
            f for f in schema if f.key == NOTE_TYPES_KEY and f.kind == KIND
        )
        legacy = set(feature.note_type_model.__fields__)
        # The flat keys an entry also has are the old global values, read only as the fallback
        # of a note type without an entry: an entry decides its own now, so they are not drawn.
        self.form_fields = [
            f for f in schema if f.key != NOTE_TYPES_KEY and f.key not in legacy
        ]
        self._rows = {
            name: self._shown(entry.dict())
            for name, entry in self._resolver.rows().items()
        }
        self._values = self._current_values()

    @property
    def entry_fields(self) -> tuple[ConfigField, ...]:
        """The schema of one note type's entry."""
        return self._map.entry_fields

    def values(self) -> dict[str, Any]:
        """The feature-wide values the form opens with."""
        return dict(self._values)

    def rows(self) -> dict[str, dict[str, Any]]:
        """Each listed note type's entry as it acts now, ``enabled`` resolved."""
        return {name: dict(row) for name, row in self._rows.items()}

    def new_row(self, note_fields: Sequence[str]) -> dict[str, Any]:
        """The entry a note type added to the form starts with: on, reading what it has.

        The fallback's field names (the old global ones, else the defaults) where the note type
        has them; a field it lacks starts blank, so a new entry never opens on a missing field.
        """
        row = self._shown(self._resolver.fallback().dict())
        for field in self.entry_fields:
            if field.kind == "note_field" and row.get(field.key) not in note_fields:
                row[field.key] = ""
        row[ENABLED_KEY] = True
        return row

    def payload(
        self,
        note_types: Collection[str] = (),
        others: Collection[str] = (),
        *,
        choices: Optional[CollectionChoices] = None,
        describe_shortcut: ShortcutDescriber = str,
        models: Optional[ModelChoices] = None,
    ) -> dict[str, Any]:
        """The feature's form on its sample's own pane, as the page draws it.

        Args:
            note_types: The sample's note types the feature is for, as installed or as they
                would be; one the collection does not have draws no entry.
            others: The note types the learner gave the feature to, listed after them: this is
                the only page that shows those.
            choices: The collection's note types and their fields, for the list and the field
                pickers; without it only the listed note types are drawn.
            describe_shortcut: How a stored shortcut reads on this platform.
            models: This computer's endpoints and Omnia's defaults, for a model field.

        Returns:
            ``{"id", "name", "description", "fields"}``, with nothing to add or remove
            (``fixed``). The sample's one note type alone (``lone``): its entry, then the
            feature's settings, as one list under no heading. Else the settings, then the note
            types under a heading.
        """
        rows, form = self._parts(choices, describe_shortcut, models)
        fixed = self._fixed(rows, [*note_types, *others])
        listed = fixed["noteTypes"]
        if not listed:
            fields = form["fields"]
        elif len(listed) == 1 and listed[0]["name"] in note_types:
            fields = [{**fixed, "lone": True}, *form["fields"]]
        else:
            fields = [*form["fields"], {**fixed, "section": tr(NOTE_TYPES)}]
        return {
            **form,
            "description": tr(self.feature.description),
            "fields": fields,
        }

    def pane_payload(
        self,
        offer: Collection[str],
        *,
        choices: Optional[CollectionChoices] = None,
        describe_shortcut: ShortcutDescriber = str,
        models: Optional[ModelChoices] = None,
    ) -> dict[str, Any]:
        """The form of a feature samples share, as its tab of the Features pane draws it.

        Args:
            offer: The note types it may be added to there: the installed samples'. Only
                those are offered by **Add a note type…**; every note type already listed
                stays listed, whatever it is.
            choices: As :meth:`payload`.
            describe_shortcut: As :meth:`payload`.
            models: As :meth:`payload`.

        Returns:
            As :meth:`payload`, the feature's settings first, then the note types it is on,
            under a heading of their own.
        """
        rows, form = self._parts(choices, describe_shortcut, models)
        listed = [
            row for row in rows["noteTypes"] if row["stored"] or row["name"] in offer
        ]
        rows = {**rows, "noteTypes": listed, "section": tr(NOTE_TYPES)}
        return {
            **form,
            "description": tr(self.feature.description),
            "fields": [*form["fields"], rows],
        }

    def members_payload(
        self,
        members: Sequence[BundleMember],
        others: Sequence[str] = (),
        *,
        choices: Optional[CollectionChoices] = None,
        describe_shortcut: ShortcutDescriber = str,
        models: Optional[ModelChoices] = None,
    ) -> dict[str, Any]:
        """The feature's form on a bundle's pane: its members' switches, then its settings.

        A bundle names its members' note types and the role each plays, so there is no list to
        add a note type to and no role to pick: each installed member gets one switch (is the
        feature on there), named by its role and note type, and the feature's settings follow
        under their own headings. A member not installed here has
        no row. The switches post under :data:`MEMBER_KEY` (:meth:`save_posted`).

        Last, under a heading and with nothing to add or remove, come the note types whose whole
        entry has to stay in reach: a member whose stored entry says more than on or off (it is
        drawn there and not as a switch), then ``others``, the ones the learner gave the feature
        to that are no bundle's.

        Returns:
            As :meth:`payload`.
        """
        installed = [m for m in members if m.note_type in self._rows]
        whole = [m.note_type for m in installed if self._says_more(m.note_type)]
        switches = [
            self._member_switch(member)
            for member in installed
            if member.note_type not in whole
        ]
        form = panel_payload(
            plugin_id=self.feature.id,
            name=self.feature.name,
            fields=[field for field, _value in switches] + self.form_fields,
            values={
                **{field.key: value for field, value in switches},
                **self.values(),
            },
            describe_shortcut=describe_shortcut,
            choices=choices,
            models=models,
        )
        rows, _form = self._parts(choices, describe_shortcut, models)
        entries = self._fixed(rows, [*whole, *others])
        if entries["noteTypes"]:
            form["fields"] = [
                *form["fields"],
                {**entries, "section": tr(OWN_ENTRIES)},
            ]
        return {**form, "description": tr(self.feature.description)}

    @staticmethod
    def _fixed(rows: Mapping[str, Any], names: Sequence[str]) -> dict[str, Any]:
        """The map ``rows`` as exactly the note types ``names``, in that order, with nothing to
        add or remove; one with no row is left out."""
        by_name = {row["name"]: row for row in rows["noteTypes"]}
        listed = [by_name[name] for name in dict.fromkeys(names) if name in by_name]
        return {**rows, "noteTypes": listed, "fixed": True}

    def _says_more(self, note_type: str) -> bool:
        """Whether ``note_type``'s stored entry holds a drawn key beside its switch."""
        raw = self._config.raw_section(self.feature.id)
        entry = NoteTypeMap.entries(raw.get(NOTE_TYPES_KEY)).get(note_type, {})
        return any(f.key in entry for f in self.entry_fields if f.key != ENABLED_KEY)

    def _member_switch(self, member: BundleMember) -> tuple[ConfigField, bool]:
        """A member's switch and its value now: on when the feature is on there."""
        enabled = next(f for f in self.entry_fields if f.key == ENABLED_KEY)
        role_help = member.help or tr(enabled.help)
        field = dataclasses.replace(
            enabled,
            key=MEMBER_KEY + member.note_type,
            label=(
                t(
                    "{role}: {name}",
                    "{role}: {name}",
                    role=member.role,
                    name=member.note_type,
                )
                if member.role
                else member.note_type
            ),
            help=t(
                "{help}\n• Off: {feature} neither counts nor holds {name}'s cards.",
                "{help}\n• Tắt: {feature} không tính cũng không giữ thẻ của {name}.",
                help=role_help,
                feature=self.feature.name,
                name=member.note_type,
            ),
            section=MEMBERS,
        )
        return field, bool(self._rows[member.note_type].get(ENABLED_KEY))

    def _parts(
        self,
        choices: Optional[CollectionChoices],
        describe_shortcut: ShortcutDescriber,
        models: Optional[ModelChoices],
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """The note types' map, and the form of the feature's settings."""
        rows = field_payload(
            self._map,
            self.rows(),
            describe_shortcut=describe_shortcut,
            choices=choices,
            fresh=self.new_row,
            models=models,
        )
        for row in rows["noteTypes"]:
            declared = self._declarations.get(row["name"])
            unused = declared.unused if declared is not None else ()
            hidden = self._idle(declared)
            row["fields"] = [f for f in row["fields"] if f["key"] not in hidden]
            if self._leads is not None and row["stored"]:
                row["leads"] = self._leads.rows(self.feature, row["name"], unused)
        form = panel_payload(
            plugin_id=self.feature.id,
            name=self.feature.name,
            fields=self.form_fields,
            values=self.values(),
            describe_shortcut=describe_shortcut,
            choices=choices,
            models=models,
        )
        return rows, form

    def _idle(self, declared: Optional[SampleFeatureDecl]) -> set[str]:
        """The entry's settings that change nothing on the note type's cards, so its form does
        not draw them: those its sample says so of (``unused``), and those that only some cards
        count by (``where_declared``) where its sample names none."""
        named = declared.note_type if declared is not None else {}
        special = {
            key
            for key, field in self.feature.note_type_model.__fields__.items()
            if field.field_info.extra.get("where_declared") is True and key not in named
        }
        return special | set(declared.unused if declared is not None else ())

    def save_posted(self, values: Mapping[str, Any]) -> str:
        """Write what the page posted; return why nothing was written, or ``""``.

        ``values`` is the form as read: the shared settings by key, and under ``note_types``
        the map's edit, ``{"entries": {note type: entry}, "removed": [note type]}``; a bundle's
        form posts each member's switch under :data:`MEMBER_KEY` instead.
        """
        rows = self._posted_rows(values)
        edit = values.get(NOTE_TYPES_KEY)
        removed = edit.get("removed") if isinstance(edit, Mapping) else None
        form = {
            key: value
            for key, value in values.items()
            if key != NOTE_TYPES_KEY and not key.startswith(MEMBER_KEY)
        }
        gone = [str(name) for name in removed] if isinstance(removed, list) else []
        return self.save(form, rows, gone)

    def refusal(self, values: Mapping[str, Any]) -> str:
        """Why the posted form may not be saved because a note type is being switched on, or
        ``""``: the feature's own :meth:`~SampleFeature.refusal` for each switch turned on.
        """
        for name, row in self._posted_rows(values).items():
            was_on = bool(self._rows.get(name, {}).get(ENABLED_KEY))
            if row.get(ENABLED_KEY) is True and not was_on:
                reason = self.feature.refusal(name)
                if reason:
                    return reason
        return ""

    def save(
        self,
        form: Mapping[str, Any],
        rows: Mapping[str, Mapping[str, Any]],
        removed: Iterable[str],
    ) -> str:
        """Write what changed; return why nothing was written, or ``""``.

        Args:
            form: The feature-wide form's values.
            rows: Every note type the tab lists, with its entry as edited.
            removed: The note types the learner took out of the list.
        """
        changed = {
            key: value
            for key, value in form.items()
            if key in self._values and value != self._values[key]
        }
        entries = {
            name: posted
            for name, row in rows.items()
            if (posted := self._posted(name, row))
        }
        raw = self._config.raw_section(self.feature.id)
        values = self._settings_write(raw, changed)
        # Only a stored entry can be forgotten: the page also names one it added and dropped.
        stored = NoteTypeMap.entries(raw.get(NOTE_TYPES_KEY))
        gone = [name for name in removed if name not in rows and name in stored]
        if entries or gone:
            values[NOTE_TYPES_KEY] = NoteTypeMap(self._map).merged(
                raw.get(NOTE_TYPES_KEY), {"entries": entries, "removed": gone}
            )
        if not values:
            return ""
        try:
            self.feature.config_model.parse_obj({**raw, **values})
            if self.bundle and changed:
                block = values[BUNDLES_KEY][self.bundle]
                self.feature.config_model.parse_obj({**self._declared, **block})
        except ValidationError as exc:
            return t(
                "Not saved — {reason}.", "Chưa lưu — {reason}.", reason=_reason(exc)
            )
        self._config.update_section(self.feature.id, values)
        return ""

    def _settings_write(
        self, raw: Mapping[str, Any], changed: Mapping[str, Any]
    ) -> dict[str, Any]:
        """What the changed settings write: their keys, or the bundle's block merged."""
        if not changed:
            return {}
        if not self.bundle:
            return dict(changed)
        return {BUNDLES_KEY: merged_bundles(raw, self.bundle, changed)}

    # --- internals -------------------------------------------------------------------------
    @staticmethod
    def _posted_rows(values: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
        """Every note type's row the page posted: the map's entries, and a bundle member's
        switch (``members_payload``) as its note type's row, its switch only."""
        edit = values.get(NOTE_TYPES_KEY)
        entries = edit.get("entries") if isinstance(edit, Mapping) else None
        rows = {
            str(name): dict(entry)
            for name, entry in (entries.items() if isinstance(entries, Mapping) else ())
            if isinstance(entry, Mapping)
        }
        rows.update(
            (key[len(MEMBER_KEY) :], {ENABLED_KEY: value})
            for key, value in values.items()
            if key.startswith(MEMBER_KEY) and isinstance(value, bool)
        )
        return rows

    def _posted(self, name: str, row: Mapping[str, Any]) -> dict[str, Any]:
        """What ``name``'s row writes: all of it when new, its changes (and ``enabled``) else."""
        shown = self._rows.get(name)
        if shown is None:
            return dict(row)
        changed = {
            k: v for k, v in row.items() if k in shown and self._moved(k, shown[k], v)
        }
        return {**changed, ENABLED_KEY: row.get(ENABLED_KEY)} if changed else {}

    def _moved(self, key: str, shown: Any, value: Any) -> bool:
        """Whether the posted ``value`` of an entry's ``key`` differs from what is stored."""
        cards = next(
            (f for f in self._map.entry_fields if f.key == key and f.kind == CARDS),
            None,
        )
        if cards is not None:
            return NoteTypeMap(cards).changes(shown, value)
        return bool(value != shown)

    def _shown(self, entry: Mapping[str, Any]) -> dict[str, Any]:
        """``entry``'s drawn keys, a model choice's other halves with them."""
        return NoteTypeMap(self._map).values(entry)

    def _current_values(self) -> dict[str, Any]:
        """The feature-wide values; the stored ones over the defaults when they do not parse.

        A bundle's own: what it declares under its stored block."""
        raw = self._config.raw_section(self.feature.id)
        if self.bundle:
            bundles = raw.get(BUNDLES_KEY)
            block = bundles.get(self.bundle) if isinstance(bundles, Mapping) else None
            raw = {**self._declared, **(block if isinstance(block, Mapping) else {})}
        try:
            current = self.feature.config_model.parse_obj(raw).dict()
        except ValidationError:
            current = {**self.feature.config_model().dict(), **raw}
        values = {f.key: current.get(f.key, f.default) for f in self.form_fields}
        # A model choice's other halves are not fields, but are drawn and saved with it.
        for field in self.form_fields:
            values.update({half: current.get(half, "") for half in field.halves})
        return values


def _reason(exc: ValidationError) -> str:
    """The fields a rejected save names (pydantic's own words, which stay English)."""
    return "; ".join(
        f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
        for error in exc.errors()
    )
