"""Where configuration is stored, and how it moves between backends (ADR-006).

One contract, :class:`BaseConfigLoader`, and one subpackage per backend: live ``*.toml`` files
(:class:`TomlConfigLoader`, :mod:`.files`) or the Anki collection (:class:`CollectionConfigLoader`,
:mod:`.collection`).

* :mod:`.contract` — :class:`BaseConfigLoader`, the filename-keyed contract the repository uses;
* :mod:`.toml_io` — the TOML read/write/merge helpers both backends share;
* :mod:`.backends` — :func:`build_config_loader`, a backend by its name;
* :mod:`.secrets_store` — credential files under ``.secrets/``, referenced from ``providers.toml``;
* :mod:`.dispatch` — the :class:`~.dispatch.PersistenceDispatcher` that picks each concern's
  backend at startup and copies the data over when the choice changes.

Modules:

- ``backends``: A config backend by the name ``OMNIA_CONFIG_STORAGE`` uses.
- ``contract``: The storage contract every config backend implements.
- ``dispatch``: Which backend each concern uses, and the copy when that changes.
- ``secrets_store``: Credential files under ``.secrets/``.
- ``toml_io``: TOML read, atomic write and merge, shared by both backends.

:mod:`.dispatch` is NOT re-exported: it imports the provider layer (the usage recorder and the
voice cache), and importing this package must not pull providers in. Import it by its path.
"""

from __future__ import annotations

from omnia.core.components.config.storage.backends import build_config_loader
from omnia.core.components.config.storage.collection import CollectionConfigLoader
from omnia.core.components.config.storage.contract import BaseConfigLoader
from omnia.core.components.config.storage.files import ConfigLoader, TomlConfigLoader
from omnia.core.components.config.storage.secrets_store import SecretsStore
from omnia.core.components.config.storage.toml_io import (
    deep_merge,
    read_toml,
    write_toml,
)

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
