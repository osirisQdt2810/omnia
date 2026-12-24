"""Which note types a sample feature runs on, and with which settings (pure; ADR-040).

:class:`FeatureScopeResolver` reads the feature's stored section, what the installed samples
declare, and the switch the feature had when it was a plugin, and decides per note type:

1. a stored entry that says ``enabled`` decides;
2. else, on a note type a sample declaring the feature installed, the declaration's
   ``default_on`` does, unless the old plugin switch was stored as off;
3. else the feature is off there.

An entry's values come, lowest first, from the entry model's defaults, the section's own flat
keys of the same names (what the feature read before it had entries: only when they are
stored), the declaration's ``note_type`` defaults (on the sample's own note type) and the stored
entry. Nothing is written: the stored keys are read as they are, whoever wrote them (ADR-010).

A bundle may run the feature on its members with settings of its own (ADR-128): its declared
``defaults`` under the learner's block ``[<feature>].bundles.<bundle id>``. Its note types read
those (:attr:`FeatureScope.bundles`, by :attr:`FeatureScope.bundle_of`); every other note type
reads the section's own. A key the learner never set follows what the bundle declares, so a
sample Update that changes a default moves it too.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from pydantic import ValidationError

from omnia.core.components.logs import get_logger

if TYPE_CHECKING:
    from omnia.core.components.config.base import PersistedModel
    from omnia.plugins.samples.library.catalog import SampleFeatureDecl
    from omnia.plugins.samples.sample.feature import SampleFeature

logger = get_logger("sample_library")

#: The key of a feature section that holds its per-note-type entries.
NOTE_TYPES_KEY = "note_types"
#: The key of an entry that switches the feature on that note type.
ENABLED_KEY = "enabled"
#: The key of a feature section that holds each bundle's own settings, by bundle id.
BUNDLES_KEY = "bundles"


def merged_bundles(
    section: Mapping[str, Any], bundle: str, values: Mapping[str, Any]
) -> dict[str, Any]:
    """The section's ``bundles`` map with ``values`` merged into ``bundle``'s block.

    Every other block, and every key of that one ``values`` does not name, stays as stored
    (ADR-010: a write merges only one level deep). A map or a block that is not a table holds
    nothing this build can read, and gives way.
    """
    stored = section.get(BUNDLES_KEY)
    bundles = dict(stored) if isinstance(stored, Mapping) else {}
    block = bundles.get(bundle)
    bundles[bundle] = {**(dict(block) if isinstance(block, Mapping) else {}), **values}
    return bundles


@dataclass(frozen=True)
class FeatureScope:
    """What one feature runs with: its settings, and its entry for each note type it is on.

    Attributes:
        settings: The feature-wide settings (the feature's ``config_model``).
        entries: The effective entry of every note type the feature is ON for.
        fallback: The entry read for a note type with none: the entry model's defaults under
            the section's stored flat keys (a thread can hold notes of other note types).
        bundles: Each installed bundle's own settings (the same model), by bundle id.
        bundle_of: Which bundle's settings a note type reads, by note type; a note type not
            here reads :attr:`settings`.
        home: The bundle that shares :attr:`settings` instead of having its own: the sample
            whose pane shows them (``""``: no sample does).
    """

    settings: PersistedModel
    entries: Mapping[str, PersistedModel] = field(default_factory=dict)
    fallback: Optional[PersistedModel] = None
    bundles: Mapping[str, PersistedModel] = field(default_factory=dict)
    bundle_of: Mapping[str, str] = field(default_factory=dict)
    home: str = ""

    def applies_to(self, note_type: str) -> bool:
        """Whether the feature runs on cards of ``note_type``."""
        return note_type in self.entries

    def entry_for(self, note_type: str) -> Optional[PersistedModel]:
        """``note_type``'s entry, or the fallback for a note type the feature is off on."""
        return self.entries.get(note_type, self.fallback)

    @property
    def is_empty(self) -> bool:
        """True when the feature is on for no note type (it then needs no attaching)."""
        return not self.entries


class FeatureScopeResolver:
    """Decides, from stored and declared data alone, where a feature runs (see the module)."""

    def __init__(
        self,
        feature: type[SampleFeature],
        declared: Mapping[str, SampleFeatureDecl],
        stored: Mapping[str, Any],
        legacy_enabled: Optional[bool] = None,
        *,
        bundles: Optional[Mapping[str, Mapping[str, Any]]] = None,
        bundle_of: Optional[Mapping[str, str]] = None,
        home: str = "",
    ) -> None:
        """Hold what the decision is made from.

        Args:
            feature: The feature class (its two models are read).
            declared: Each installed note type of a sample declaring the feature, with the
                sample's declaration.
            stored: The feature's raw config section, as stored (unvalidated).
            legacy_enabled: The ``enabled`` flag stored for the plugin the feature used to be,
                or None when none is stored.
            bundles: Each installed bundle with settings of its own: its declared defaults,
                by bundle id.
            bundle_of: Which of those bundles each note type belongs to.
            home: The bundle that shares the feature's settings (:attr:`FeatureScope.home`).
        """
        self._home = home
        self._feature = feature
        self._declared = dict(declared)
        self._stored = dict(stored)
        self._legacy_enabled = legacy_enabled
        self._bundles = dict(bundles or {})
        self._bundle_of = {
            name: bundle
            for name, bundle in (bundle_of or {}).items()
            if bundle in self._bundles
        }

    def scope(self) -> FeatureScope:
        """The feature's settings and the entries of the note types it is on.

        A bundle whose own settings do not parse costs that bundle alone (:meth:`bundle_settings`).

        Raises:
            pydantic.ValidationError: The feature-wide settings do not parse (the host logs it
                and leaves that one feature off).
        """
        settings = self._feature.config_model.parse_obj(self._flat())
        entries = {
            name: entry
            for name, entry in self.rows().items()
            if getattr(entry, ENABLED_KEY, False)
        }
        bundles = {bundle: self.bundle_settings(bundle) for bundle in self._bundles}
        return FeatureScope(
            settings,
            entries,
            self.fallback(),
            bundles,
            dict(self._bundle_of),
            self._home,
        )

    def bundle_settings(self, bundle: str) -> PersistedModel:
        """Bundle ``bundle``'s own settings: its declared defaults under its stored block.

        Never raises, so one bundle cannot take the feature off every other note type: a
        stored block that does not parse is read as none (logged) and kept as it is, like an
        entry, and the bundle then runs on what it declares; declared defaults that do not
        parse are read as none (:meth:`readable_defaults`), and the bundle then runs on the
        feature's defaults under its stored block.
        """
        declared = self.readable_defaults(
            self._feature, bundle, self._bundles.get(bundle, {})
        )
        stored = self._stored_bundles().get(bundle)
        model = self._feature.config_model
        settings: PersistedModel
        if stored is not None:
            try:
                settings = model.parse_obj({**declared, **stored})
                return settings
            except ValidationError:
                logger.warning(
                    "sample_library: %s's settings for the bundle %r do not parse; "
                    "read as its declared ones",
                    self._feature.id,
                    bundle,
                )
        settings = model.parse_obj(declared)
        return settings

    @staticmethod
    def readable_defaults(
        feature: type[SampleFeature], bundle: str, declared: Mapping[str, Any]
    ) -> dict[str, Any]:
        """``declared``, bundle ``bundle``'s own defaults for ``feature``; none when they do
        not parse with its model (logged): shipped data gone wrong must cost that one bundle
        its defaults, never the feature on every other note type (ADR-128)."""
        try:
            feature.config_model.parse_obj(dict(declared))
        except ValidationError:
            logger.warning(
                "sample_library: %r declares %s defaults that do not parse; its note "
                "types run on the feature's defaults",
                bundle,
                feature.id,
            )
            return {}
        return dict(declared)

    def rows(self) -> dict[str, PersistedModel]:
        """The effective entry, ``enabled`` resolved, of every declared or stored note type.

        Declared note types first (in declaration order), then the stored ones. What the
        library's editor lists, so the editor and the reviewer cannot disagree.
        """
        stored = self._stored_entries()
        names = list(dict.fromkeys([*self._declared, *stored]))
        return {name: self._entry(name, stored.get(name)) for name in names}

    def fallback(self) -> PersistedModel:
        """The entry of a note type with none: model defaults under the stored flat keys."""
        return self._parse_entry(self._legacy_keys())

    # --- internals -------------------------------------------------------------------------
    def _entry(self, name: str, stored: Optional[Mapping[str, Any]]) -> PersistedModel:
        if stored is not None:
            # ``enabled`` is the resolved one: a stored value that is not a bool decides nothing.
            own = {k: v for k, v in stored.items() if k != ENABLED_KEY}
            try:
                return self._parse_entry({**self._defaults(name, stored), **own})
            # A stored entry this build cannot read is read as no entry, and kept as it is:
            # it is the learner's, or a newer Omnia's.
            except ValidationError:
                logger.warning(
                    "sample_library: %s's entry for %r does not parse; read as none",
                    self._feature.id,
                    name,
                )
        return self._parse_entry(self._defaults(name, None))

    def _defaults(
        self, name: str, stored: Optional[Mapping[str, Any]]
    ) -> dict[str, Any]:
        """What an entry holds below its own stored keys, ``enabled`` resolved."""
        decl = self._declared.get(name)
        values = {**self._legacy_keys(), **(dict(decl.note_type) if decl else {})}
        values[ENABLED_KEY] = self._enabled(decl, stored)
        return values

    def _enabled(
        self, decl: Optional[SampleFeatureDecl], stored: Optional[Mapping[str, Any]]
    ) -> bool:
        if stored is not None and isinstance(stored.get(ENABLED_KEY), bool):
            return bool(stored[ENABLED_KEY])
        if decl is not None:
            return decl.default_on and self._legacy_enabled is not False
        return False

    def _parse_entry(self, values: Mapping[str, Any]) -> PersistedModel:
        return self._feature.note_type_model.parse_obj(dict(values))

    def _stored_entries(self) -> dict[str, Mapping[str, Any]]:
        """The stored entries that are tables; anything else reads as no entry."""
        stored = self._stored.get(NOTE_TYPES_KEY)
        if not isinstance(stored, Mapping):
            return {}
        return {
            str(name): entry
            for name, entry in stored.items()
            if isinstance(entry, Mapping)
        }

    def _legacy_keys(self) -> dict[str, Any]:
        """The section's flat keys an entry also has (``enabled`` aside), where stored.

        When the entry model cannot read them, none is used (logged): an old global value gone
        bad must cost the defaults, not the feature.
        """
        names = set(self._feature.note_type_model.__fields__) - {ENABLED_KEY}
        keys = {key: value for key, value in self._stored.items() if key in names}
        try:
            self._parse_entry(keys)
        except ValidationError:
            logger.warning(
                "sample_library: %s's old flat field keys do not parse; read as defaults",
                self._feature.id,
            )
            return {}
        return keys

    def _stored_bundles(self) -> dict[str, Mapping[str, Any]]:
        """The stored bundle blocks that are tables; anything else reads as no block."""
        stored = self._stored.get(BUNDLES_KEY)
        if not isinstance(stored, Mapping):
            return {}
        return {
            str(bundle): block
            for bundle, block in stored.items()
            if isinstance(block, Mapping)
        }

    def _flat(self) -> dict[str, Any]:
        """The section for the feature-wide model; a ``note_types`` or ``bundles`` that is not
        a map aside."""
        flat = dict(self._stored)
        for key in (NOTE_TYPES_KEY, BUNDLES_KEY):
            if not isinstance(flat.get(key, {}), Mapping):
                flat.pop(key)
        return flat
