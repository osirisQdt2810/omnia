"""Settings a note type, or a card of it, has of its own (ADR-090, ADR-098).

- ``card_switch``: :class:`CardSwitch`, a feature's on/off switch for one card template, offered
  to a card that draws it.
- ``copying``: :class:`ScopeCopy`, one scope's own settings copied onto another scope.
- ``completion``: :class:`OverrideCompletion`, which fills every stored scope with the settings
  it lacks, at what it reads today (the full-copy migration run at startup).
- ``named``: :class:`NamedSettingsList`, the several settings a scope keeps under names of its
  own, one of them in use (ADR-173).
- ``overrides``: :class:`NoteTypeOverrides`, the ``note_type_overrides`` map of a feature's
  section (:data:`OVERRIDES_KEY`): full copies per note type and per card template, read
  leniently and written by merging; and whether the feature runs where nothing is stored
  (:data:`RUN_UNLISTED_KEY`).
- ``resolver``: :class:`NoteTypeSettings`, a feature's settings as they read on a note type or
  a card: its section, the note type's own values on top, the card's on top of those; and
  whether the feature runs there at all (a scope's switch, :data:`ENABLED_KEY`).
- ``switches``: :class:`ScopeSwitchAdoption`, which moves a retired per-scope bool setting
  into the scopes' own switches, and its feature-wide ``false`` into ``run_unlisted`` (run once
  at startup for ``Component.former_scope_switch``).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.components.config.note_types.card_switch import CardSwitch
from omnia.core.components.config.note_types.completion import OverrideCompletion
from omnia.core.components.config.note_types.copying import Scope, ScopeCopy
from omnia.core.components.config.note_types.named import (
    NamedSettings,
    NamedSettingsList,
    NameTakenError,
)
from omnia.core.components.config.note_types.overrides import (
    ENABLED_KEY,
    OVERRIDES_KEY,
    RUN_UNLISTED_KEY,
    NoteTypeOverrides,
    OverrideEntry,
)
from omnia.core.components.config.note_types.resolver import NoteTypeSettings
from omnia.core.components.config.note_types.switches import ScopeSwitchAdoption

__all__ = [
    "ENABLED_KEY",
    "OVERRIDES_KEY",
    "RUN_UNLISTED_KEY",
    "CardSwitch",
    "NameTakenError",
    "NamedSettings",
    "NamedSettingsList",
    "NoteTypeOverrides",
    "NoteTypeSettings",
    "OverrideCompletion",
    "OverrideEntry",
    "Scope",
    "ScopeCopy",
    "ScopeSwitchAdoption",
]
