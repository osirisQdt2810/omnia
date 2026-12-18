"""A config backend by the name ``OMNIA_CONFIG_STORAGE`` uses (:func:`build_config_loader`).

At runtime the :class:`~.dispatch.PersistenceDispatcher` owns the selection; this maps a name
(``"database"`` | ``"toml"``) to its loader.
"""

from __future__ import annotations

from pathlib import Path

from omnia.core.components.config.storage.collection import CollectionConfigLoader
from omnia.core.components.config.storage.contract import BaseConfigLoader
from omnia.core.components.config.storage.files import TomlConfigLoader


def build_config_loader(
    config_dir: Path, *, backend: str = "database", template_dir: Path | None = None
) -> BaseConfigLoader:
    """Return the config loader for ``backend`` (``"database"`` default, or ``"toml"``).

    ``"database"`` → the collection-backed :class:`CollectionConfigLoader`; ``"toml"`` → the
    file-backed :class:`TomlConfigLoader`. The vocabulary matches the ``OMNIA_CONFIG_STORAGE``
    knob + the dispatch marker, so there is ONE name per backend across the stack.
    ``config_dir`` is the LIVE dir; ``template_dir`` (default ``config_dir``) holds the
    ``*.example.toml`` templates the backend seeds missing live files from.
    """
    if backend == "database":
        return CollectionConfigLoader(config_dir, template_dir=template_dir)
    if backend == "toml":
        return TomlConfigLoader(config_dir, template_dir=template_dir)
    raise ValueError(f"unknown config backend: {backend!r}")
