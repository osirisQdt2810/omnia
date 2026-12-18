"""The collection backend: ``omnia``/``features`` in the Anki collection, ``providers`` on disk.

:class:`CollectionConfigLoader` (``loader``) implements
:class:`~omnia.core.components.config.storage.contract.BaseConfigLoader`; ``col`` is resolved
lazily, so importing it needs no Anki.
"""

from __future__ import annotations

from omnia.core.components.config.storage.collection.loader import (
    CollectionConfigLoader,
)

__all__ = ["CollectionConfigLoader"]
