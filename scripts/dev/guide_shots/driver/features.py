"""Which features are on, and with which settings, for the shot being taken (:class:`FeatureState`).

Each shot starts from the same place: the configuration as its list's preparation left it (a
sample installed, its fields handed over), exactly the features its list (and the shot itself)
switches on, every other feature off, and the settings its list and shot write laid over that.
Every component touched is then restarted, so nothing a previous shot left in a feature's memory
(Auto Flip switched on with Ctrl+J, a take kept for the Pronunciation check) shows in this one.

"The same place" is the live configuration files as a whole, not only the sections a list
names: a step that clicks a switch in a settings page (the Assistant's "Use my collection", a
picker in AI settings) saves it, and the next shot must not inherit it. The files are put back
before every shot, and once more when the list is done.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from copy import deepcopy
from typing import Any

#: The live files a shot's steps may write through a settings page (``omnia.toml`` holds the
#: switches, which every shot sets itself).
_FILES = ("features.toml", "providers.toml", "machine.toml")


class FeatureState:
    """Switches features and writes settings sections, through the plugin manager."""

    def __init__(self, manager: Any) -> None:
        self._manager = manager
        #: Each live file as the list's preparation left it.
        self._baseline: dict[str, dict[str, Any]] = {}

    def capture(self) -> None:
        """Remember the configuration as it is now: the start of every shot of the list."""
        loader = self._loader()
        self._baseline = {name: deepcopy(loader.read_file(name)) for name in _FILES}

    def restore(self) -> set[str]:
        """Put the configuration back as :meth:`capture` found it.

        Returns:
            The sections it changed: their components still hold the old settings.
        """
        if not self._baseline:
            return set()
        loader = self._loader()
        changed: set[str] = set()
        for name, data in self._baseline.items():
            current = loader.read_file(name)
            if current != data:
                changed |= {
                    section
                    for section in {*current, *data}
                    if current.get(section) != data.get(section)
                }
                loader.write_file(name, deepcopy(data))
        # The repository has no "the files changed under you"; the harness reloads it.
        self._manager.config._reload()
        return changed

    def reset(self) -> None:
        """Put the configuration back (the list is done) and restart what that changed."""
        self._restart(self.restore())

    def apply(
        self, enable: Iterable[str], config: Mapping[str, Mapping[str, Any]]
    ) -> None:
        """Start from the baseline, switch on exactly ``enable``, write ``config``, restart.

        Raises:
            RuntimeError: A feature in ``enable`` refused to start (its error is in the log).
        """
        restored = self.restore()
        repo = self._manager.config
        wanted = set(enable)
        for section, values in config.items():
            repo.update_section(section, dict(values))
        for plugin in self._manager.plugins():
            self._manager.set_enabled(plugin.id, plugin.id in wanted)
        refused = sorted(pid for pid in wanted if not self._manager.is_active(pid))
        if refused:
            raise RuntimeError(f"these features did not start: {refused}")
        # A component whose section the restore put back (Grading Status moved to a corner by
        # the last shot) restarts too, or it keeps the last shot's settings in memory.
        self._restart(wanted | set(config) | restored)

    def _restart(self, component_ids: Iterable[str]) -> None:
        for component_id in sorted(component_ids):
            if self._manager.is_active(component_id):
                self._manager.reload(component_id)

    def _loader(self) -> Any:
        # The repository reads and writes whole files only through its loader, which it does
        # not expose: the harness reaches in.
        return self._manager.config._loader
