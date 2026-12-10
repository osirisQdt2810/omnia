"""Settings a note type has of its own (ADR-090): the stored map, and the settings per card.

- ``card_setups``: :class:`CardSetups`, one note type's entry of a per-card map, by card
  template (``cards``; :data:`ALL_CARDS` serves every card; an entry without ``cards`` reads as
  All cards).
- ``overrides``: :class:`NoteTypeOverrides`, the ``note_type_overrides`` map of a feature's
  section (:data:`OVERRIDES_KEY`), read leniently and written by merging.
- ``resolver``: :class:`NoteTypeSettings`, a feature's settings as they read on a note type or
  a card: its section with that note type's own values on top.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.components.config.note_types.card_setups import (
    ALL_CARDS,
    CARDS_KEY,
    CardSetups,
)
from omnia.core.components.config.note_types.overrides import (
    OVERRIDES_KEY,
    NoteTypeOverrides,
    OverrideEntry,
)
from omnia.core.components.config.note_types.resolver import NoteTypeSettings

__all__ = [
    "ALL_CARDS",
    "CARDS_KEY",
    "OVERRIDES_KEY",
    "CardSetups",
    "NoteTypeOverrides",
    "NoteTypeSettings",
    "OverrideEntry",
]
