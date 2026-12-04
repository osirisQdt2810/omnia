"""A category's settings window: one tab per setting that is not a feature (ADR-041).

A thin :class:`~omnia.gui.web_dialog.WebDialog` shell, opened by the category's "Settings"
button on the settings page, modal like the AI "Settings" window. The page (``html``) draws each
tab with the settings page's own form; this answers its ops. Only loaded inside Anki.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from aqt.theme import theme_manager

from omnia.core.i18n import t, tr
from omnia.core.logging import get_logger
from omnia.gui.guides.windows import GuideWindows
from omnia.gui.settings.categories import category_style
from omnia.gui.settings.category_window.html import (
    build_category_settings_html,
    window_heading,
)
from omnia.gui.settings.category_window.sections import CategorySettings
from omnia.gui.settings.config_panel import stored_values
from omnia.gui.settings.html import SAVE_BEFORE_CLOSE
from omnia.gui.settings.previews import Previews
from omnia.gui.settings.undo import SettingsUndo
from omnia.gui.web_dialog import WebDialog

if TYPE_CHECKING:
    from omnia.core.manager import PluginManager
    from omnia.core.plugin import FeaturePlugin

logger = get_logger()

#: Every ``pycmd`` op the page can send, and the method that answers it.
HANDLERS = {
    "save-sections": "_on_save_sections",
    "undo-sections": "_on_undo_sections",
    "guide": "_on_guide",
    "preview": "_on_preview",
    "close": "_on_close",
}


class CategorySettingsDialog(WebDialog):
    """The settings window of one category: its settings sections, one tab each."""

    def __init__(
        self, manager: PluginManager, category: str, parent: Any = None
    ) -> None:
        self._manager = manager
        self._category = category
        # Before `super().__init__`: that renders the page, and each tab asks whether its
        # guide ships.
        self._guides = GuideWindows(manager.config, on_language=self.relanguage)
        #: What the last save replaced, for the toast's Undo.
        self._undo = SettingsUndo()
        super().__init__(
            parent,
            title=self._window_title(),
            html=self._render(),
            handlers={op: getattr(self, name) for op, name in HANDLERS.items()},
            width=720,
            height=620,
            save_before_close=SAVE_BEFORE_CLOSE,
        )

    def _tabs(self) -> tuple[FeaturePlugin, ...]:
        return CategorySettings.of(self._manager.plugins()).tabs(self._category)

    def _shown_name(self) -> str:
        return tr(category_style(self._category).title or self._category)

    def _window_title(self) -> str:
        return t(
            "Omnia — {heading}",
            "Omnia — {heading}",
            heading=window_heading(self._shown_name()),
        )

    def _render(self) -> str:
        """The page in the current language, each tab on the values stored now."""
        return build_category_settings_html(
            category=self._shown_name(),
            tabs=[self._tab_payload(plugin) for plugin in self._tabs()],
            dark=theme_manager.night_mode,
        )

    def _tab_payload(self, plugin: FeaturePlugin) -> dict[str, Any]:
        """One tab as the page draws it, on the values stored now."""
        repo = self._manager.config
        return CategorySettings.tab_payload(
            plugin,
            stored_values(repo, plugin.id),
            repo=repo,
            has_guide=bool(plugin.guide) and self._guides.catalog.has(plugin.guide),
        )

    def relanguage(self) -> None:
        """Redraw the window in Omnia's current language (unsaved edits are dropped)."""
        self.setWindowTitle(self._window_title())
        self.set_html(self._render())

    # --- pycmd handlers -------------------------------------------------------------
    def _on_save_sections(self, data: dict[str, Any]) -> dict[str, Any]:
        """Keep every tab the page sends, or none of them when one would be refused.

        Every section is checked against its model BEFORE any is written: ``update_section``
        does not validate, and a refused value, once written, switches the section's plugin
        off and stops this window opening on it. Then what they replace is remembered for the
        toast's Undo (``undo-sections``), and each is written and re-applied. The page sends
        a tab as the learner changes it.

        Returns:
            ``{}``, or ``{"errors": {plugin id: message}}`` — each message names its tab.
        """
        posted = data.get("sections")
        tabs = {plugin.id: plugin for plugin in self._tabs()}
        sections = {
            plugin_id: values
            for plugin_id, values in (
                posted.items() if isinstance(posted, dict) else ()
            )
            if plugin_id in tabs and isinstance(values, dict)
        }
        repo = self._manager.config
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
        self._undo.remember(repo, sections)
        for plugin_id, values in sections.items():
            problem = self._write(tabs[plugin_id], values)
            if problem:
                errors[plugin_id] = problem
        return {"errors": errors} if errors else {}

    def _on_undo_sections(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Take the last save back: write what its tabs held before it, and re-apply.

        Returns:
            ``{"tabs": [...]}`` — each undone tab as stored now, so the page redraws it — or
            ``{"errors": {plugin id: message}}`` naming what could not be written back.
        """
        tabs = {plugin.id: plugin for plugin in self._tabs()}
        before = {
            plugin_id: values
            for plugin_id, values in self._undo.take().items()
            if plugin_id in tabs
        }
        errors = {
            plugin_id: problem
            for plugin_id, values in before.items()
            if (problem := self._write(tabs[plugin_id], values))
        }
        if errors:
            return {"errors": errors}
        return {"tabs": [self._tab_payload(tabs[plugin_id]) for plugin_id in before]}

    def _write(self, plugin: FeaturePlugin, values: dict[str, Any]) -> str:
        """Write one section and re-apply its plugin; ``""``, or what went wrong."""
        try:
            self._manager.config.update_section(plugin.id, values)
        except Exception:
            logger.exception("settings: saving %s failed", plugin.id)
            return t(
                "{name}: could not be saved — see the Omnia log.",
                "{name}: không lưu được — xem log của Omnia.",
                name=plugin.name,
            )
        try:
            self._manager.reload(plugin.id)
        except Exception:
            logger.exception("settings: re-applying %s failed", plugin.id)
            return t(
                "{name}: saved, but could not be re-applied. See the log.",
                "{name}: đã lưu, nhưng không áp dụng lại được. Xem log.",
                name=plugin.name,
            )
        return ""

    def _on_guide(self, data: dict[str, Any]) -> None:
        """Open a tab's guide (its Details button), deferred off the bridge like every window."""
        plugin = next(
            (p for p in self._tabs() if p.id == str(data.get("id", ""))), None
        )
        if plugin is None:
            return
        from aqt.qt import QTimer

        QTimer.singleShot(0, lambda: self._guides.show(plugin, self))

    def _on_preview(self, data: dict[str, Any]) -> dict[str, Any]:
        """What a tab's rules say about the values on it, for its live preview."""
        plugin = next(
            (p for p in self._tabs() if p.id == str(data.get("id", ""))), None
        )
        return Previews.answer(plugin, data) if plugin is not None else {}

    def _on_close(self, _data: dict[str, Any]) -> None:
        """Close the window; the page has saved what was still waiting before it asks.

        Deferred off this bridge callback, like every window opened or closed from the page.
        """
        from aqt.qt import QTimer

        QTimer.singleShot(0, self.close_now)


def open_category_settings(
    manager: PluginManager, category: str, parent: Any = None
) -> None:
    """Open ``category``'s settings window modally; returns once it is closed.

    A caller inside a webview bridge callback must defer this call with a 0ms timer: a webview
    dialog opened synchronously from there loads but never composites.
    """
    CategorySettingsDialog(manager, category, parent).exec()
