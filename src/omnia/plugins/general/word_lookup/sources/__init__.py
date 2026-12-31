"""Word Lookup's sources: the collection reads, and the features it reaches by name.

- ``collection``: :class:`CollectionReader`, the only part that touches the collection.
- ``regeneration``: :class:`RegenerationGateway`, smart_notes' regeneration through the
  core service seam (ADR-019).
- ``phrase_check``: :class:`PhraseCheckBridge`, Phrase Check through the same seam.
- ``translate``: :class:`TranslateBridge`, Translate through it too.
"""

from omnia.plugins.general.word_lookup.sources.collection import (
    CollectionReader,
)
from omnia.plugins.general.word_lookup.sources.phrase_check import (
    PhraseCheckBridge,
)
from omnia.plugins.general.word_lookup.sources.regeneration import (
    REASON_OFF,
    REASON_UNAVAILABLE,
    REGENERATION_SERVICE,
    RegenerationGateway,
)
from omnia.plugins.general.word_lookup.sources.translate import TranslateBridge

__all__ = [
    "REASON_OFF",
    "REASON_UNAVAILABLE",
    "REGENERATION_SERVICE",
    "CollectionReader",
    "PhraseCheckBridge",
    "RegenerationGateway",
    "TranslateBridge",
]
