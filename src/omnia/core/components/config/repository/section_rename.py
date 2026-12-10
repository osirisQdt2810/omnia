"""A component's config moved from the id it had before to the one it has now (ADR-094).

A component that was renamed lists its earlier ids (``Component.former_ids``). Its settings are
still stored under the old name, in two places: its section in ``features.toml`` (with the
note types' own settings, ADR-090, inside it) and its switch in ``omnia.toml``'s
``[plugins.<id>]``. :class:`SectionRename` moves both under the new id, once, before any
component is built, so the renamed feature starts with the learner's settings.

One way, and safe to run again: a store with nothing under the old name is left alone. A store
holding both (another device moved them first, and synced) keeps the new section's values, adds
the keys only the old one had, and drops the old one.

Pure: no ``aqt``/``anki`` import; it works on the two files' parsed contents.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any


class SectionRename:
    """Moves the stored config of ``old`` ids to ``new``.

    Args:
        new: The component's id now.
        old: Its earlier ids, oldest first.
    """

    def __init__(self, new: str, old: tuple[str, ...]) -> None:
        self._new = new
        self._old = tuple(name for name in old if name and name != new)

    def apply(
        self,
        features: MutableMapping[str, Any],
        plugins: MutableMapping[str, Any],
    ) -> bool:
        """Move the old sections and switches under the new id, in place.

        Args:
            features: ``features.toml`` as parsed: section name -> table.
            plugins: ``omnia.toml``'s ``plugins`` table: plugin id -> ``{enabled, …}``.

        Returns:
            True when either was changed (and so must be written back).
        """
        changed = False
        for old in self._old:
            changed |= self._move(features, old)
            changed |= self._move(plugins, old)
        return changed

    def _move(self, store: MutableMapping[str, Any], old: str) -> bool:
        """Merge ``store[old]`` under ``store[new]`` (the new one's keys win) and drop it."""
        if old not in store:
            return False
        moved = store.pop(old)
        current = store.get(self._new)
        if not isinstance(moved, dict):
            # Not a table: nothing to carry over, and nothing a newer value should lose.
            return True
        if isinstance(current, dict):
            store[self._new] = {**moved, **current}
        else:
            store[self._new] = moved
        return True
