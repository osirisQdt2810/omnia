"""Word Lookup's Anki glue: the collection reads, and the features it reaches by name.

- ``collection_reader``: :class:`CollectionReader`, the only part that touches the collection.
- ``regeneration_gateway``: :class:`RegenerationGateway`, smart_notes' regeneration through the
  core service seam (ADR-019).
- ``phrase_check_bridge``: :class:`PhraseCheckBridge`, Phrase Check through the same seam.
"""

from omnia.plugins.general.word_lookup.integration.collection_reader import (
    CollectionReader,
)
from omnia.plugins.general.word_lookup.integration.phrase_check_bridge import (
    PhraseCheckBridge,
)
from omnia.plugins.general.word_lookup.integration.regeneration_gateway import (
    REASON_OFF,
    REASON_UNAVAILABLE,
    REGENERATION_SERVICE,
    RegenerationGateway,
)

__all__ = [
    "REASON_OFF",
    "REASON_UNAVAILABLE",
    "REGENERATION_SERVICE",
    "CollectionReader",
    "PhraseCheckBridge",
    "RegenerationGateway",
]
