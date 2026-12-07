"""A category's settings tabs (Grading's): saved together or not at all, and undone (:class:`SectionsOps`)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.gui.shell.settings.category_tabs import CategorySettings
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.gui.shell.settings.form.controls.shortcut_capture import (
    describe_shortcut,
)

if TYPE_CHECKING:
    from omnia.core.plugin import Component
    from omnia.gui.shell.settings.dialog import SettingsDialog

logger = get_logger()


class SectionsOps:
    """The ops of a category's settings tabs, which save as one.

    A part of the settings window, holding no state of its own: everything it reads and pushes
    goes through the window it serves.
    """

    def __init__(self, window: SettingsDialog) -> None:
        self._window = window

    def tab_payload(self, plugin: Component) -> dict[str, Any]:
        """One settings tab as the pane draws it, on the values stored now."""
        repo = self._window._manager.config
        return CategorySettings.tab_payload(
            plugin,
            self._window._config_ops.form_values(plugin),
            repo=repo,
            has_guide=self._window._has_guide(plugin),
            describe_shortcut=describe_shortcut,
            models=ModelChoices.read(repo),
        )

    def on_save_sections(self, data: dict[str, Any]) -> dict[str, Any]:
        """Keep every settings tab the page sends, or none of them when one would be refused.

        Every section is checked against its model BEFORE any is written: ``update_section``
        does not validate, and a refused value, once written, switches the section's plugin
        off and stops its tab opening. Then what they replace is remembered for the toast's
        Undo (``undo-sections``), and each is written and re-applied. The page sends a tab as
        the learner changes it.

        Returns:
            ``{}``, or ``{"errors": {plugin id: message}}`` — each message names its tab.
        """
        posted = data.get("sections")
        tabs = self._section_plugins()
        sections = {
            plugin_id: values
            for plugin_id, values in (
                posted.items() if isinstance(posted, dict) else ()
            )
            if plugin_id in tabs and isinstance(values, dict)
        }
        repo = self._window._manager.config
        errors: dict[str, str] = {}
        for plugin_id, values in sections.items():
            rejected = repo.section_rejects(plugin_id, values)
            if rejected:
                # The reason is pydantic's own text, which stays English (CONVENTIONS, "i18n").
                errors[plugin_id] = t(
                    "{name}: not saved — {reason}.",
                    "{name}: chưa lưu — {reason}.",
                    name=tabs[plugin_id].name,
                    reason=rejected,
                )
        if errors:
            return {"errors": errors}
        self._window._undo.remember(repo, sections)
        for plugin_id, values in sections.items():
            problem = self._window._config_ops.write(tabs[plugin_id], values).get(
                "error"
            )
            if problem:
                errors[plugin_id] = t(
                    "{name}: {problem}",
                    "{name}: {problem}",
                    name=tabs[plugin_id].name,
                    problem=problem,
                )
        return {"errors": errors} if errors else {}

    def on_undo_sections(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Take the last save back: write what its tabs held before it, and re-apply.

        Returns:
            ``{"tabs": [...]}`` — each undone tab as stored now, so the page redraws it — or
            ``{"errors": {plugin id: message}}`` naming what could not be written back.
        """
        tabs = self._section_plugins()
        before = {
            plugin_id: values
            for plugin_id, values in self._window._undo.take().items()
            if plugin_id in tabs
        }
        errors = {
            plugin_id: problem
            for plugin_id, values in before.items()
            if (
                problem := self._window._config_ops.write(tabs[plugin_id], values).get(
                    "error"
                )
            )
        }
        if errors:
            return {"errors": errors}
        return {"tabs": [self.tab_payload(tabs[plugin_id]) for plugin_id in before]}

    def _section_plugins(self) -> dict[str, Component]:
        """Every section setting that is a tab, by id: the only sections a tab may write."""
        return {
            plugin.id: plugin
            for plugins in self._window._sections().sections.values()
            for plugin in plugins
        }
