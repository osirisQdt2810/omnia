"""The file backend: every domain in a live TOML file under ``config/`` (:class:`TomlConfigLoader`).

The files are seeded from the tracked ``*.example.toml`` templates. Independent of the
collection backend: the two share only the stateless helpers of :mod:`..toml_io`.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from omnia.core.components.config.models import OmniaConfig
from omnia.core.components.config.storage.contract import BaseConfigLoader
from omnia.core.components.config.storage.toml_io import (
    deep_merge,
    read_toml,
    write_toml,
)


class TomlConfigLoader(BaseConfigLoader):
    """File backend: every domain lives in a live TOML file under ``config_dir``."""

    #: ``machine.toml`` is here as well as in the collection backend's merge order. Listing it
    #: in only one of the two is a silent bug rather than a missing feature: the section would
    #: be WRITTEN and never read back, so the machine key would be minted fresh on every read
    #: and every ID handed out would stop working the moment the panel was reopened.
    LIVE_FILES = ("omnia.toml", "features.toml", "machine.toml", "providers.toml")

    def __init__(self, config_dir: Path, *, template_dir: Path | None = None) -> None:
        """Initialise the loader.

        Args:
            config_dir: The LIVE directory holding the domain config files (all reads and
                writes happen here).
            template_dir: Directory holding the tracked ``*.example.toml`` templates used to
                seed any missing live file. Defaults to ``config_dir`` (single-dir back-compat).
        """
        self._config_dir = config_dir
        self._template_dir = template_dir or config_dir

    @property
    def config_dir(self) -> Path:
        """The LIVE directory holding the domain config files."""
        return self._config_dir

    def ensure_live_files(self) -> None:
        """Seed any missing live file by copying its template from ``template_dir``."""
        for name in self.LIVE_FILES:
            live = self._config_dir / name
            template = self._template_dir / name.replace(".toml", ".example.toml")
            if not live.exists() and template.exists():
                self._config_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy(template, live)

    def load(self) -> OmniaConfig:
        """Read + merge the live files and validate into an :class:`OmniaConfig`."""
        return OmniaConfig.parse_obj(self.load_merged())

    def load_merged(self) -> dict[str, Any]:
        """Return the fully merged raw config dict (omnia → features → providers).

        The repository keeps this so per-plugin sections (``[auto_flip]``, …) — which
        :class:`OmniaConfig` ignores — can be validated by each plugin's own ``config_model``.
        """
        self.ensure_live_files()
        merged: dict[str, Any] = {}
        for name in self.LIVE_FILES:
            merged = deep_merge(merged, read_toml(self._config_dir / name))
        return merged

    def read_file(self, name: str) -> dict[str, Any]:
        """Return the parsed contents of one live file, or ``{}`` if it is absent."""
        return read_toml(self._config_dir / name)

    def write_file(self, name: str, data: dict[str, Any]) -> bool:
        """Persist ``data`` to the live file ``name`` (the owning domain file); always ``True``."""
        write_toml(self._config_dir / name, data)
        return True


# Back-compat alias: tests + the repository construct ``ConfigLoader(dir)`` (the file backend).
ConfigLoader = TomlConfigLoader
