"""Where configuration is stored, and how it moves between backends (ADR-006).

* :mod:`.loader` — the storage backends behind one ABC: live ``*.toml`` files
  (:class:`TomlConfigLoader`) or the Anki collection (:class:`CollectionConfigLoader`), and the
  TOML read/write/merge helpers;
* :mod:`.secrets_store` — credential files under ``.secrets/``, referenced from ``providers.toml``;
* :mod:`.dispatch` — the :class:`~.dispatch.PersistenceDispatcher` that picks each concern's
  backend at startup and copies the data over when the choice changes.

:mod:`.dispatch` is NOT re-exported: it imports the provider layer (the usage recorder and the
voice cache), and importing this package must not pull providers in. Import it by its path.
"""

from __future__ import annotations

from omnia.core.components.config.storage.loader import (
    BaseConfigLoader,
    CollectionConfigLoader,
    ConfigLoader,
    TomlConfigLoader,
    build_config_loader,
    deep_merge,
    read_toml,
    write_toml,
)
from omnia.core.components.config.storage.secrets_store import SecretsStore

__all__ = [
    "BaseConfigLoader",
    "CollectionConfigLoader",
    "ConfigLoader",
    "SecretsStore",
    "TomlConfigLoader",
    "build_config_loader",
    "deep_merge",
    "read_toml",
    "write_toml",
]
