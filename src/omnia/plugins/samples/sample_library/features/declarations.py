"""What the installed samples declare, joined with what is stored: :class:`FeatureDeclarations`.

The reviewer (through the host) and the library's editor both need, per sample feature, the
same three inputs of :class:`~omnia.plugins.samples.sample_library.features.scope.FeatureScopeResolver`:
which installed note types a sample declares the feature for, the feature's stored section,
and the switch it had as a plugin. Reading them in one place keeps the two from disagreeing.

A sample's note type counts as installed when the install record names a note type the
collection has, or, without a usable record, when the collection has a note type of the
sample's own name (a collection that got the sample before the record existed).

A bundle (ADR-107) declares a feature for its members: once the bundle itself is installed
(recorded), each member's installed note type gets the entry the bundle names for that member.
A member installed on its own, before its bundle, gets nothing from the bundle until the
bundle's first Update adopts it.

Pure: the collection's note type names are handed in.
"""

from __future__ import annotations

import json
from collections.abc import Collection
from typing import Any, Optional, Protocol

from omnia.core.components.config.schema import schema_from_model
from omnia.core.components.logs import get_logger
from omnia.plugins.samples.sample_library.catalog import (
    Sample,
    SampleCatalog,
    SampleFeatureDecl,
)
from omnia.plugins.samples.sample_library.features.base import SampleFeature
from omnia.plugins.samples.sample_library.features.registry import (
    registered_sample_features,
)
from omnia.plugins.samples.sample_library.features.scope import FeatureScopeResolver
from omnia.plugins.samples.sample_library.install.ledger import InstallLedger

logger = get_logger("sample_library")

#: The config field kinds whose value names a field of the note type (ADR-042).
_FIELD_KINDS = ("note_field", "note_fields")


class FeatureConfig(Protocol):
    """The slice of :class:`~omnia.core.components.config.repository.ConfigRepository` read here."""

    def raw_section(self, section: str) -> dict[str, Any]:
        """The stored section, unvalidated."""
        ...

    def update_section(self, section: str, values: dict[str, Any]) -> None:
        """Merge ``values`` into the stored section (the install record's writer needs it)."""
        ...

    def stored_enabled(self, plugin_id: str) -> Optional[bool]:
        """The ``enabled`` flag stored for ``plugin_id``, or None."""
        ...


class FeatureDeclarations:
    """Every sample feature's declarations on this collection's installed note types."""

    def __init__(
        self,
        catalog: SampleCatalog,
        config: FeatureConfig,
        note_types: Collection[str],
    ) -> None:
        """Hold the inputs.

        Args:
            catalog: The shipped samples.
            config: The config repository (install record, feature sections, old switches).
            note_types: The collection's note type names.
        """
        self._catalog = catalog
        self._config = config
        self._ledger = InstallLedger(config)
        self._note_types = set(note_types)

    def resolver(self, feature: type[SampleFeature]) -> FeatureScopeResolver:
        """The resolver of ``feature``'s scope over what is declared and stored now."""
        legacy = feature.legacy_plugin_id
        return FeatureScopeResolver(
            feature,
            self.declared(feature),
            self._config.raw_section(feature.id),
            self._config.stored_enabled(legacy) if legacy else None,
        )

    def declared(self, feature: type[SampleFeature]) -> dict[str, SampleFeatureDecl]:
        """``{installed note type: its sample's declaration}`` for every sample declaring it.

        Two samples declaring the feature give both their note types.
        """
        found: dict[str, SampleFeatureDecl] = {}
        for sample in self._catalog.samples(include_hidden=True):
            decl = _declaration(sample, feature.id)
            if decl is None:
                continue
            if sample.is_bundle:
                found.update(
                    (name, entry)
                    for name, entry in self._bundle_declared(feature, sample, decl)
                    if name not in found
                )
                continue
            name = self._installed_note_type(sample)
            if name:
                found.setdefault(name, _checked(feature, sample, decl))
        return found

    def _bundle_declared(
        self, feature: type[SampleFeature], bundle: Sample, decl: SampleFeatureDecl
    ) -> list[tuple[str, SampleFeatureDecl]]:
        """Each member's installed note type with its entry, once the bundle is installed."""
        if self._ledger.record(bundle.id) is None:
            return []
        found = []
        for member in self._catalog.members(bundle):
            name = self._installed_note_type(member)
            if name:
                found.append(
                    (name, _checked(feature, member, decl.for_member(member.id)))
                )
        return found

    def features_on(self, note_type: str) -> list[type[SampleFeature]]:
        """Every feature added to ``note_type``, in registration order.

        Added means listed for it: a sample declaring the feature is installed as it, or the
        feature's ``note_types`` holds an entry for it (on or off). That table is where the
        library has always kept "this feature on this note type", so a feature added from the
        Features pane and one a sample's pane listed are the same stored entry.
        """
        return [
            feature
            for feature in registered_sample_features().values()
            if note_type in self.resolver(feature).rows()
        ]

    def sample_of(self, note_type: str) -> Optional[Sample]:
        """The sample ``note_type`` was installed from, or None."""
        return next(
            (
                sample
                for sample in self._catalog.samples(include_hidden=True)
                if self._installed_note_type(sample) == note_type
            ),
            None,
        )

    def describe(self, note_type: str) -> str:
        """``note_type``'s sample and sample features, in English, for the Assistant (ADR-058).

        ``""`` for a note type no sample installed and no sample feature was added to.
        """
        parts = []
        sample = self.sample_of(note_type)
        if sample is not None:
            title = json.dumps(sample.title, ensure_ascii=False)
            parts.append(f"installed from the Omnia sample {title} ({sample.id})")
        for feature in self.features_on(note_type):
            on = self.resolver(feature).scope().applies_to(note_type)
            state = "on" if on else "off"
            parts.append(
                f"sample feature {feature.name} ({feature.id}) is {state} for it"
            )
        return "; ".join(parts)

    @staticmethod
    def offered(sample: Sample) -> list[tuple[type[SampleFeature], SampleFeatureDecl]]:
        """The features ``sample`` declares that this build has, in declaration order.

        One it does not have (a newer Omnia's, or a typo) is logged and left out; the sample
        itself is still offered.
        """
        registered = registered_sample_features()
        offered = []
        for decl in sample.manifest.features:
            feature = registered.get(decl.feature_id)
            if feature is None:
                logger.warning(
                    "sample_library: %r declares the unknown feature %r; not offered",
                    sample.id,
                    decl.feature_id,
                )
                continue
            offered.append((feature, decl))
        return offered

    def _installed_note_type(self, sample: Sample) -> str:
        """The note type ``sample`` is installed as here, or ``""``."""
        record = self._ledger.record(sample.id)
        if record is not None and record.note_type in self._note_types:
            return record.note_type
        if sample.note_type is not None and sample.note_type.name in self._note_types:
            return sample.note_type.name
        return ""


def _declaration(sample: Sample, feature_id: str) -> Optional[SampleFeatureDecl]:
    return next(
        (d for d in sample.manifest.features if d.feature_id == feature_id), None
    )


def _checked(
    feature: type[SampleFeature], sample: Sample, decl: SampleFeatureDecl
) -> SampleFeatureDecl:
    """``decl`` without a field name the sample's note type lacks (logged).

    The entry model's default then applies there; the declaration is shipped data, so this is
    a mistake of ours that must cost the learner a default, not the feature.
    """
    fields = set(sample.note_type.fields) if sample.note_type is not None else set()
    kinds = {
        f.key: f.kind
        for f in schema_from_model(feature.note_type_model)
        if f.kind in _FIELD_KINDS
    }
    wrong = sorted(
        key
        for key, value in decl.note_type.items()
        if key in kinds and not set(_field_names(kinds[key], value)) <= fields
    )
    if not wrong:
        return decl
    logger.warning(
        "sample_library: %r names fields its note type lacks for %s: %s",
        sample.id,
        feature.id,
        wrong,
    )
    kept = {k: v for k, v in decl.note_type.items() if k not in wrong}
    return SampleFeatureDecl(decl.feature_id, decl.default_on, kept)


def _field_names(kind: str, value: Any) -> list[str]:
    """The field names ``value`` holds: one, or a comma-joined list for ``note_fields``."""
    if kind == "note_fields":
        return [name.strip() for name in str(value).split(",") if name.strip()]
    return [str(value)] if value else []
