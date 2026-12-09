"""The way back from the last save of a settings window: what each key it changed held before.

Settings apply as they are changed, so a slip is saved at once; the window's toast offers Undo
for the last save (UI_DESIGN §6.4). Undo restores what was STORED, not what the form last
showed: a per-note-type map is posted as an edit (the entries drawn, the ones removed) and merged
onto the stored table, so only the table as it was before can take that edit back.

A key the section did not store yet held its default, so the default is what Undo writes back:
``update_section`` merges and cannot delete, and the stored default reads exactly as the missing
key did.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from typing import TYPE_CHECKING, Any

from omnia.gui.shell.settings.form import stored_values

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config import ConfigRepository


class SettingsUndo:
    """One step back: the sections the last save wrote, as they were before it."""

    def __init__(self) -> None:
        self._before: dict[str, dict[str, Any]] = {}

    def remember(
        self, repo: ConfigRepository, sections: Mapping[str, Mapping[str, Any]]
    ) -> None:
        """Note what ``sections`` (plugin id -> the values about to be written) replace.

        Called before the write; it replaces whatever an earlier save left, so Undo always
        takes back the latest save and only that one.
        """
        self._before = {
            plugin_id: self._held(repo, plugin_id, values)
            for plugin_id, values in sections.items()
        }

    def remember_before(self, sections: Mapping[str, Mapping[str, Any]]) -> None:
        """Note what the next save replaces, as the caller read it (plugin id -> values).

        For a save of a key the section may not hold yet, whose before is no default either:
        a note type's override map (``{}`` before the first one). Kept verbatim, deep-copied.
        """
        self._before = {
            plugin_id: deepcopy(dict(values)) for plugin_id, values in sections.items()
        }

    def take(self) -> dict[str, dict[str, Any]]:
        """What to write to undo the last save (plugin id -> values), once; then nothing."""
        before, self._before = self._before, {}
        return before

    @staticmethod
    def _held(
        repo: ConfigRepository, plugin_id: str, values: Mapping[str, Any]
    ) -> dict[str, Any]:
        stored = repo.raw_section(plugin_id)
        # The defaults a missing key stood for. Read the way the form reads them, so a section
        # that will not parse still yields what is stored.
        effective = stored_values(repo, plugin_id)
        return {
            key: deepcopy(stored[key] if key in stored else effective[key])
            for key in values
            if key in stored or key in effective
        }
