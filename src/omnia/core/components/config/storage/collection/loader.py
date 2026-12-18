"""The collection backend: ``omnia``/``features`` in the Anki collection (:class:`CollectionConfigLoader`).

Plugin settings and enable flags sync across devices with the collection; ``providers.toml``
(credentials) and ``machine.toml`` stay on disk. It NEVER reads the ``omnia``/``features``
files: the two backends are separate worlds, each created fresh from defaults.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.config.models import OmniaConfig
from omnia.core.components.config.storage.contract import BaseConfigLoader
from omnia.core.components.config.storage.toml_io import (
    deep_merge,
    read_toml,
    write_toml,
)


class CollectionConfigLoader(BaseConfigLoader):
    """Collection backend: ``omnia``/``features`` in ``col`` config, ``providers`` on disk.

    ``omnia``/``features`` are stored as JSON blobs in the Anki collection config
    (``col.get_config``/``set_config``), so plugin settings + enable flags SYNC across devices;
    a fresh device gets them from collection sync alone, with no config files present. Provider
    credentials must never enter a synced collection, so ``providers.toml`` stays on disk (read
    with the shared :func:`read_toml`/:func:`write_toml` helpers).

    This backend is fully independent of :class:`TomlConfigLoader`: it never reads or writes the
    ``omnia``/``features`` files, and never falls back to them. ``col`` is resolved LAZILY
    (``mw.col`` is not ready at add-on init); an optional ``col_provider`` lets tests inject a
    fake collection. Without a collection the DB domains return ``{}`` (defaults) and writes are
    skipped — never a file read/write.
    """

    _DB_FILES = ("omnia.toml", "features.toml")
    #: ``machine.toml`` is on DISK on purpose, like the credentials beside it. It holds what
    #: belongs to ONE computer and must never travel: this machine's sync identity and whether
    #: it is currently offering to be pulled from. Ride those in the collection and two machines
    #: sharing an AnkiWeb account end up with one identity between them, and switching sharing
    #: on here would switch it on there.
    _MERGE_ORDER = ("omnia.toml", "features.toml", "machine.toml", "providers.toml")

    def __init__(
        self,
        config_dir: Path,
        *,
        template_dir: Path | None = None,
        col_provider: Optional[Callable[[], Any]] = None,
    ) -> None:
        """Initialise the loader.

        Args:
            config_dir: The LIVE directory holding ``providers.toml`` and the secrets sibling;
                the ``omnia``/``features`` domains live in the collection, not here.
            template_dir: Directory holding the ``providers.example.toml`` template used to seed
                ``providers.toml``. Defaults to ``config_dir`` (single-dir back-compat).
            col_provider: Optional collection accessor (tests inject a fake); defaults to the
                lazily-resolved ``mw.col``.
        """
        self._config_dir = config_dir
        self._template_dir = template_dir or config_dir
        self._col_provider = col_provider

    @property
    def config_dir(self) -> Path:
        """The LIVE directory holding ``providers.toml`` and the secrets sibling."""
        return self._config_dir

    def ensure_live_files(self) -> None:
        """Seed ONLY ``providers.toml`` from its template; never the DB-backed domains."""
        live = self._config_dir / "providers.toml"
        template = self._template_dir / "providers.example.toml"
        if not live.exists() and template.exists():
            self._config_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(template, live)

    def load(self) -> OmniaConfig:
        """Read + merge the config and validate into an :class:`OmniaConfig`."""
        return OmniaConfig.parse_obj(self.load_merged())

    def load_merged(self) -> dict[str, Any]:
        """Return the merged raw config dict (collection omnia/features → disk providers)."""
        self.ensure_live_files()
        merged: dict[str, Any] = {}
        for name in self._MERGE_ORDER:
            merged = deep_merge(merged, self.read_file(name))
        return merged

    def read_file(self, name: str) -> dict[str, Any]:
        """Return the ``name`` domain: from ``col`` for DB domains, from disk otherwise."""
        if name in self._DB_FILES:
            col = self._col()
            if col is None:
                return {}
            return col.get_config(self._col_key(name)) or {}
        return read_toml(self._config_dir / name)

    def write_file(self, name: str, data: dict[str, Any]) -> bool:
        """Persist the ``name`` domain: to ``col`` for DB domains, to disk otherwise.

        Returns ``False`` (skipped) for a DB domain when no collection is loaded, so a caller
        syncing between backends knows the copy did not persist and must retry.
        """
        if name in self._DB_FILES:
            col = self._col()
            if col is None:
                from omnia.core.components.logs import get_logger

                get_logger("config").warning(
                    "no collection loaded; skipping write of %s", name
                )
                return False
            col.set_config(self._col_key(name), data)
            return True
        write_toml(self._config_dir / name, data)
        return True

    @staticmethod
    def _col_key(name: str) -> str:
        """The collection-config key for a DB domain (``omnia.toml`` → ``omnia:config:omnia``)."""
        return f"omnia:config:{name[:-5]}"

    def _col(self) -> Any:
        if self._col_provider is not None:
            try:
                return self._col_provider()
            except Exception:
                return None
        from omnia.core.system import anki_compat

        try:
            return anki_compat.main_window().col
        except Exception:
            return None
