"""Which features are on, and with which settings, for the shot being taken (:class:`FeatureState`).

Each shot starts from the same place: exactly the features its list (and the shot itself)
switches on, every other feature off, and the settings its list and shot write laid over what
the fresh profile had. Every component touched is then restarted, so nothing a previous shot
left in a feature's memory (Auto Flip switched on with Ctrl+J, a take kept for the
Pronunciation check) shows in this one.

A section a previous shot wrote and this one does not is put back: its stored keys go back to
the model's defaults, which reads exactly as the fresh profile did.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


class FeatureState:
    """Switches features and writes settings sections, through the plugin manager."""

    def __init__(self, manager: Any) -> None:
        self._manager = manager
        #: Each section as the fresh profile had it, saved before the first write to it.
        self._pristine: dict[str, dict[str, Any]] = {}
        self._touched: set[str] = set()

    def apply(
        self, enable: Iterable[str], config: Mapping[str, Mapping[str, Any]]
    ) -> None:
        """Switch on exactly ``enable``, write ``config`` over the fresh profile's, restart.

        Raises:
            RuntimeError: A feature in ``enable`` refused to start (its error is in the log).
        """
        repo = self._manager.config
        wanted = set(enable)
        for section in sorted(self._touched - set(config)):
            repo.update_section(section, self._fresh(section))
        for section, values in config.items():
            repo.update_section(section, {**self._fresh(section), **dict(values)})
        self._touched = set(config)
        for plugin in self._manager.plugins():
            self._manager.set_enabled(plugin.id, plugin.id in wanted)
        refused = sorted(pid for pid in wanted if not self._manager.is_active(pid))
        if refused:
            raise RuntimeError(f"these features did not start: {refused}")
        for component_id in sorted(wanted | set(config)):
            if self._manager.is_active(component_id):
                self._manager.reload(component_id)

    def _fresh(self, section: str) -> dict[str, Any]:
        """``section`` as the fresh profile read it: the model's defaults, then what it stored."""
        if section not in self._pristine:
            repo = self._manager.config
            current = repo.feature_settings(section)
            defaults = type(current)().dict() if current is not None else {}
            self._pristine[section] = {**defaults, **repo.raw_section(section)}
        return dict(self._pristine[section])
