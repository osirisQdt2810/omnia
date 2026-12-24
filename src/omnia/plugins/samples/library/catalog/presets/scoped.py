"""A sample's feature presets, per note type and card (:class:`FeaturePresets`, ADR-129).

The manifest's ``settings`` object presets, for any feature that reads settings per note type
or card (ADR-090, ADR-098), values for the sample's note type or its cards, and the scopes the
feature is switched off on (ADR-126)::

    "settings": {
      "<feature section>": {
        "cards": {"<card template>" | "*": {"<key>": <value>, ...}},
        "off": ["" | "<card template>", ...]
      }
    }

``"*"`` in ``cards`` is every card (the note type's own settings) and stands alone; ``""`` in
``off`` is the note type. Only the keys :data:`~.keys.PRESET_KEYS` lists for the section are
read; a value is a single JSON value, or names fields of the note type (:data:`~.keys.FIELD_KEYS`).
Whether a value fits the feature is its model's to say, on install.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from omnia.core.language.notes.items import ItemSource
from omnia.plugins.samples.library.catalog.presets.keys import (
    FIELD_KEYS,
    ITEM_SOURCES,
    NOTE_FIELD,
    NOTE_FIELDS,
    PRESET_KEYS,
    TEMPLATE_BLOCKS,
)
from omnia.plugins.samples.library.catalog.validation import ManifestError

#: ``cards``' key for every card: the note type's own settings.
ALL_CARDS = "*"
#: The note type's scope (a card template's is its name).
NOTE_TYPE = ""
#: The names in a preset that are not card templates.
_NOT_CARDS = frozenset({ALL_CARDS, NOTE_TYPE})
_CARDS = "cards"
_OFF = "off"


@dataclass(frozen=True)
class ScopedPreset:
    """What a sample presets in one feature: values per scope, and the scopes switched off.

    Written by :class:`~omnia.plugins.samples.library.install.ledger.NoteTypeScopeLink`, which
    fills in only what each scope lacks and switches only the scopes it creates: the learner's
    values and switches always win (ADR-098, ADR-126).

    Attributes:
        cards: ``{card template or "*": {key: value}}``, as the manifest names them.
        off: The scopes the feature is switched off on: ``""`` (the note type) or a card
            template.
    """

    cards: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    off: tuple[str, ...] = ()

    @property
    def is_empty(self) -> bool:
        """True when the sample presets nothing for the feature."""
        return not self.cards and not self.off

    def scopes(self) -> dict[str, dict[str, Any]]:
        """``{scope: values}``: ``""`` for the note type (``"*"``), else a card template's name.

        A scope switched off is one too, with nothing preset in it when ``cards`` does not
        name it, so it can be switched (:meth:`switches`). The note type comes first.
        """
        named = {self._scope(name): dict(values) for name, values in self.cards.items()}
        ordered = sorted(dict.fromkeys([*named, *self.off]), key=bool)
        return {scope: named.get(scope, {}) for scope in ordered}

    def switches(self) -> dict[str, bool]:
        """``{scope: on}``: each scope :attr:`off` names is off.

        With the note type off, each card ``cards`` names (and :attr:`off` does not) is on:
        the feature runs on those cards only. Otherwise naming a card presets its values and
        switches nothing.
        """
        switches = {scope: False for scope in self.off}
        if NOTE_TYPE in self.off:
            for name in self.cards:
                if name != ALL_CARDS:
                    switches.setdefault(name, True)
        return switches

    def field_names(self) -> set[str]:
        """Every field of the note type the preset names."""
        names: set[str] = set()
        for values in self.cards.values():
            for key, value in values.items():
                kind = FIELD_KEYS.get(key)
                if kind == NOTE_FIELD and value:
                    names.add(value)
                elif kind == NOTE_FIELDS:
                    names |= {part.strip() for part in value.split(",") if part.strip()}
                elif kind == ITEM_SOURCES:
                    names |= {source["field"] for source in value}
                elif kind == TEMPLATE_BLOCKS:
                    names |= set(value)
        return names

    def template_names(self) -> set[str]:
        """Every card template the preset names ("*" and the note type are none)."""
        return {name for name in (*self.cards, *self.off) if name not in _NOT_CARDS}

    @classmethod
    def from_dict(cls, section: str, data: Any) -> ScopedPreset:
        """Parse one feature's preset (``section``: its section, a key of PRESET_KEYS).

        Raises:
            ManifestError: The preset is not an object, presets nothing, or holds a key,
                card or value it may not.
        """
        where = f"settings {section!r}"
        if not isinstance(data, Mapping):
            raise ManifestError(f"{where} must be an object")
        unknown = sorted(set(data) - {_CARDS, _OFF})
        if unknown:
            raise ManifestError(f"{where} has unknown keys: {unknown}")
        preset = cls(
            _cards(section, data.get(_CARDS, {})), _off(where, data.get(_OFF, []))
        )
        if preset.is_empty:
            raise ManifestError(f"{where} presets nothing")
        return preset

    @staticmethod
    def _scope(name: str) -> str:
        return NOTE_TYPE if name == ALL_CARDS else name


@dataclass(frozen=True)
class FeaturePresets:
    """Every feature a sample presets (the manifest's ``settings``), by section.

    Attributes:
        by_section: ``{feature section: its preset}``, in the manifest's order.
    """

    by_section: Mapping[str, ScopedPreset] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """True when the sample presets no feature."""
        return not self.by_section

    @classmethod
    def from_dict(cls, data: Any) -> FeaturePresets:
        """Parse the manifest's ``settings`` object (absent: nothing to preset).

        Raises:
            ManifestError: It is not an object, names a feature a sample cannot preset, or one
                feature's preset is malformed.
        """
        if data is None:
            return cls()
        if not isinstance(data, Mapping):
            raise ManifestError("'settings' must map a feature to its preset")
        unknown = sorted(set(data) - set(PRESET_KEYS))
        if unknown:
            raise ManifestError(
                f"'settings' names features a sample cannot preset: {unknown}"
            )
        return cls(
            {
                str(section): ScopedPreset.from_dict(section, body)
                for section, body in data.items()
            }
        )


def _cards(section: str, value: Any) -> dict[str, dict[str, Any]]:
    """``cards``: each card template (or "*") with its values, type-checked."""
    where = f"settings {section!r}"
    if not isinstance(value, Mapping):
        raise ManifestError(f"{where}: 'cards' must map card templates to objects")
    cards: dict[str, dict[str, Any]] = {}
    for name, values in value.items():
        if not isinstance(name, str) or not name:
            raise ManifestError(
                f"{where}: 'cards' names a card template, or '*' for every card"
            )
        if not isinstance(values, Mapping):
            raise ManifestError(f"{where} card {name!r} must be an object")
        unknown = sorted(set(values) - PRESET_KEYS[section])
        if unknown:
            raise ManifestError(f"{where} card {name!r} has unknown keys: {unknown}")
        cards[name] = {
            key: _value(f"{where} card {name!r}", key, values[key]) for key in values
        }
    if ALL_CARDS in cards and len(cards) > 1:
        raise ManifestError(f"{where}: '*' (every card) stands alone in 'cards'")
    return cards


def _off(where: str, value: Any) -> tuple[str, ...]:
    """``off``: the note type (``""``) or card templates, each once."""
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ManifestError(f"{where}: 'off' must list card templates, or '' for all")
    if ALL_CARDS in value:
        raise ManifestError(f"{where}: 'off' names the note type as '', not '*'")
    if len(set(value)) != len(value):
        raise ManifestError(f"{where}: 'off' names a scope twice")
    return tuple(value)


def _value(where: str, key: str, value: Any) -> Any:
    """One preset value, type-checked: fields named as text, item sources, the
    blocks of fields, else one value."""
    kind = FIELD_KEYS.get(key)
    if kind == ITEM_SOURCES:
        sources = (
            [ItemSource.of(entry) for entry in value] if isinstance(value, list) else []
        )
        if not isinstance(value, list) or not all(sources):
            raise ManifestError(f"{where}: {key!r} must list objects that name a field")
        return [source.stored() for source in sources if source]
    if kind == TEMPLATE_BLOCKS:
        if not isinstance(value, Mapping) or not all(
            isinstance(keys, list) and all(isinstance(block, str) for block in keys)
            for keys in value.values()
        ):
            raise ManifestError(
                f"{where}: {key!r} must map a field to a list of blocks"
            )
        return {name: list(keys) for name, keys in value.items()}
    if kind in (NOTE_FIELD, NOTE_FIELDS):
        if not isinstance(value, str):
            raise ManifestError(f"{where}: {key!r} must name fields as text")
        return value
    if not isinstance(value, (str, bool, int, float)):
        raise ManifestError(f"{where}: {key!r} must be a single value")
    return value
