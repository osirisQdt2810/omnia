"""The file backend: every config domain in a live TOML file (pure).

:class:`TomlConfigLoader` (``loader``; alias ``ConfigLoader``) implements
:class:`~omnia.core.components.config.storage.contract.BaseConfigLoader`.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.components.config.storage.files.loader import (
    ConfigLoader,
    TomlConfigLoader,
)

__all__ = ["ConfigLoader", "TomlConfigLoader"]
