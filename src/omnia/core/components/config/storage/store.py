"""The storage contract: what every config backend gives :class:`ConfigRepository`.

The config is split across three domains — ``omnia`` (``log_level`` + ``[plugins.*]``),
``features`` (per-feature sections) and ``providers`` (``[llm]``/``[tts]`` + secret refs).
:class:`ConfigRepository` reads/writes them through a filename-keyed contract
(``read_file``/``write_file``/``load``/``load_merged``/``ensure_live_files``), which
:class:`BaseConfigLoader` formalises so the STORAGE can be swapped without touching the
repository or any caller. The backends are :mod:`.files` and :mod:`.collection`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from omnia.core.components.config.models import OmniaConfig


class BaseConfigLoader(ABC):
    """The filename-keyed config contract :class:`ConfigRepository` depends on."""

    @property
    @abstractmethod
    def config_dir(self) -> Path:
        """The directory holding the on-disk config files (and secrets sibling)."""

    @abstractmethod
    def ensure_live_files(self) -> None:
        """Create any missing on-disk live file this backend owns."""

    @abstractmethod
    def load(self) -> OmniaConfig:
        """Read + merge the config and validate into an :class:`OmniaConfig`."""

    @abstractmethod
    def load_merged(self) -> dict[str, Any]:
        """Return the fully merged raw config dict (omnia → features → providers)."""

    @abstractmethod
    def read_file(self, name: str) -> dict[str, Any]:
        """Return the parsed contents of the ``name`` domain (or ``{}``)."""

    @abstractmethod
    def write_file(self, name: str, data: dict[str, Any]) -> bool:
        """Persist ``data`` for the ``name`` domain; return whether it actually persisted.

        Returns ``True`` when the write reached durable storage, ``False`` when it was skipped
        (e.g. the collection backend with no ``col`` loaded yet), so a caller syncing data
        between backends can avoid treating a silent no-op as a successful copy.
        """
