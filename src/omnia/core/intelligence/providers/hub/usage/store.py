"""Where the usage aggregate is kept: the synced collection, or a device-local JSON file."""

from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional


class UsageStore(ABC):
    """Persists the aggregated usage rows (``{key: row}``) — the store behind a recorder."""

    @abstractmethod
    def load(self) -> dict[str, dict]:
        """Return the persisted rows (``{}`` when absent/unreadable)."""

    @abstractmethod
    def save(self, data: dict[str, dict]) -> bool:
        """Persist the full rows dict.

        Returns:
            ``True`` if the data was actually persisted; ``False`` when the store silently
            skipped the write (e.g. the collection backend with no ``col`` loaded). The
            dispatcher relies on this to know whether a backend-switch copy succeeded.
        """


class JsonUsageStore(UsageStore):
    """A :class:`UsageStore` backed by an atomically-written JSON file.

    The SINGLE json-usage I/O implementation: a tolerant read (missing/corrupt → ``{}``) and an
    atomic write (temp file + ``os.replace``) so a mid-write failure can't truncate the store.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> dict[str, dict]:
        try:
            with self._path.open("r", encoding="utf-8") as handle:
                parsed = json.load(handle)
        except (OSError, ValueError):
            return {}
        return parsed if isinstance(parsed, dict) else {}

    def save(self, data: dict[str, dict]) -> bool:
        # Write to a sibling temp file then atomically replace, so a mid-write failure (crash,
        # disk full) leaves the previous file intact instead of truncating it to nothing.
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_name(self._path.name + ".tmp")
        with tmp.open("w", encoding="utf-8") as handle:
            json.dump(data, handle)
        os.replace(tmp, self._path)
        return True


_USAGE_ROW_FIELDS = (
    "kind",
    "provider",
    "model",
    "voice",  # a sound row's only
    "calls",
    "in_chars",
    "out_chars",
    "in_tokens",
    "out_tokens",
    "last_used_ts",
)


def _rows_from_raw(parsed: object) -> dict[str, dict]:
    """Rebuild the ``{key: row}`` aggregate from parsed config (tolerant of junk)."""
    if not isinstance(parsed, dict):
        return {}
    out: dict[str, dict] = {}
    for key, row in parsed.items():
        if isinstance(key, str) and isinstance(row, dict):
            out[key] = row
    return out


class CollectionUsageStore(UsageStore):
    """A :class:`UsageStore` in the synced collection config (``col.set_config``).

    The bounded ``{key: row}`` aggregate is stored under ``omnia:usage`` as plain JSON-able data,
    so it syncs across a user's devices via AnkiWeb (mirroring :class:`CollectionVoiceCache`).
    ``col`` is resolved LAZILY (``mw.col`` isn't ready at add-on init); an optional
    ``col_provider`` lets tests inject a fake collection. Without a collection it degrades to
    ``{}`` on load and reports a non-persisted (``False``) save (headless-safe). Because a write
    touches the collection, saves must happen on the Qt main thread — hence the
    :class:`BufferedUsageRecorder` wrapper (see the module docstring).
    """

    KEY = "omnia:usage"

    def __init__(self, col_provider: Optional[Callable[[], Any]] = None) -> None:
        """Initialise the store.

        Args:
            col_provider: Returns the collection (``get_config``/``set_config``); defaults to the
                lazily-resolved ``mw.col``. Tests inject a fake collection.
        """
        self._col_provider = col_provider

    def load(self) -> dict[str, dict]:
        """Return the persisted rows as ``{key: row}`` (``{}`` when no collection is loaded)."""
        col = self._col()
        raw = col.get_config(self.KEY, None) if col is not None else None
        return _rows_from_raw(raw or {})

    def save(self, data: dict[str, dict]) -> bool:
        """Persist the full rows dict (no-op → ``False`` when no collection is loaded)."""
        col = self._col()
        if col is None:
            return False
        col.set_config(self.KEY, data)
        return True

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
