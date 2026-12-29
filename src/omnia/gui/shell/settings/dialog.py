"""The Omnia settings window: a sidebar of every feature beside its overview or its pane.

Built on the reusable :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` seam: the whole UI is HTML/CSS/
JS rendered inside an ``AnkiWebView``. The page is built by the pure ``document`` module; this class
is the thin Qt glue that supplies the view-models, answers the ``pycmd`` ops in
:data:`HANDLERS`, titles the window after the pane on screen and reopens it on the pane it was
last on. A category's settings are a pane too: Grading's settings sections, one tab each
(ADR-041), and the AI settings, a page of their own drawn in the pane's frame and answered
through ``embed`` (``gui/shell/kit/embedded``). Each sample is a pane as well (``sample:<id>``), drawn
and answered by :class:`~omnia.gui.samples.library.pane.SamplePanes`; its buttons ask their
questions in Qt dialogs (:class:`~omnia.gui.samples.library.actions.SampleActions`). So are the
Samples category's own two: the list of samples, and the Features pane, the features samples share,
one tab each (:class:`~omnia.gui.samples.library.features_pane.FeaturesPane`). Only loaded
inside Anki.
"""

from __future__ import annotations

import json
from functools import cached_property
from typing import TYPE_CHECKING, Any, Optional

from aqt.theme import theme_manager

from omnia.core.components.logs import get_logger
from omnia.core.components.sections import registered_sections
from omnia.core.language import i18n
from omnia.core.language.guides import GuideCatalog
from omnia.core.language.i18n import UiLanguage, t
from omnia.core.manager import grouped_plugins
from omnia.gui.samples.library.pane import SamplePanes
from omnia.gui.shell.kit.deck_creator import DeckCreator
from omnia.gui.shell.kit.embedded import EmbeddedFrames
from omnia.gui.shell.kit.web_dialog import WebDialog
from omnia.gui.shell.settings.categories import (
    category_order,
    category_style,
    feature_style,
)
from omnia.gui.shell.settings.category_tabs import CategorySettings
from omnia.gui.shell.settings.document import SAVE_BEFORE_CLOSE, build_settings_html
from omnia.gui.shell.settings.faces import Faces
from omnia.gui.shell.settings.form import stored_values
from omnia.gui.shell.settings.form.controls.shortcut_capture import (
    describe_shortcut,
)
from omnia.gui.shell.settings.form.undo import SettingsUndo
from omnia.gui.shell.settings.note_types import NoteTypeListing, NoteTypeOps
from omnia.gui.shell.settings.ops import (
    ConfigOps,
    GuideOps,
    JobProgress,
    PaneOps,
    PanePages,
    SampleOps,
    SectionsOps,
)
from omnia.gui.shell.settings.ops.panes import LastPane
from omnia.gui.shell.settings.page import (
    EMBEDDED_SETTINGS,
    SAMPLE_PANE_PREFIX,
    SECTIONS,
    SETTINGS_PANE_PREFIX,
    FeatureModel,
    SettingsPane,
    StatusLines,
    status_text,
)

if TYPE_CHECKING:
    from omnia.core.manager import PluginManager
    from omnia.core.plugin import Component, FeaturePlugin

logger = get_logger()

#: Every ``pycmd`` op the page can send, and the method that answers it. Declared rather than
#: written inline so the page and the router can be checked against each other: the sidebar and
#: the overview render one entry per window (:mod:`omnia.gui.shell.settings.page.entries`), and an
#: entry whose op has no handler here is an advertised control that silently does nothing —
#: :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` drops an unrouted message without a word. The Sync
#: tile shipped exactly that way, which is why this is a map a test can read.
HANDLERS = {
    "open-pane": "_on_open_pane",
    "toggle": "_on_toggle",
    "configure": "_on_configure",
    "save-config": "_on_save_config",
    "save-ai-choice": "_on_save_ai_choice",
    "endpoint-models": "_on_endpoint_models",
    "undo-config": "_on_undo_config",
    "save-sections": "_on_save_sections",
    "undo-sections": "_on_undo_sections",
    "embed": "_on_embed",
    "capture-shortcut": "_on_capture_shortcut",
    "field-action": "_on_field_action",
    "sample-action": "_on_sample_action",
    "save-sample-feature": "_on_save_sample_feature",
    "undo-sample-feature": "_on_undo_sample_feature",
    "stop-job": "_on_stop_job",
    "guide": "_on_guide",
    "guide-link": "_on_guide_link",
    "guide-page": "_on_guide_page",
    "set-language": "_on_set_language",
    "preview": "_on_preview",
    "close": "_on_close",
    "note-type": "_on_note_type",
    "create-deck": "_on_create_deck",
}


class SettingsDialog(WebDialog):
    """Every feature in a sidebar, its overview with live switches, and one pane per feature."""

    #: The window's size, and the smallest it may be made (UI_DESIGN §3).
    SIZE = (920, 680)
    MINIMUM = (760, 560)

    def __init__(
        self,
        manager: PluginManager,
        parent: Any = None,
        *,
        pane: str = "",
        script: str = "",
    ) -> None:
        """Open on ``pane`` (else the pane it was last on), running ``script`` in the page that
        pane draws (another view's link into it: a topic of the Study path map)."""
        self._manager = manager
        #: The feature whose pane is on screen ("" for the overview); titles the window.
        self._pane = pane or LastPane.remembered()
        self._sync_timer: Any = None
        #: What the button currently shows, so an unchanged state is not repainted 120 times a
        #: minute into a webview that is also rendering a settings grid.
        self._sync_shown: Any = (None, "")
        #: Same, per feature row. Keyed by plugin id because the rows update independently and
        #: a single "last state" would repaint all of them whenever any one changed.
        self._jobs_shown: dict[str, Any] = {}
        # Before `super().__init__`: that renders the page, and every pane asks whether its
        # guide ships.
        self._guide_catalog = GuideCatalog(GuideCatalog.default_root())
        #: Every sample's pane: its item, its state and buttons, its features, its guide.
        self._samples = SamplePanes(manager.config, self._guide_catalog)
        self._status_lines = StatusLines(describe_shortcut)
        #: What the last save replaced, for the toast's Undo.
        self._undo = SettingsUndo()
        #: The Assistant's conversation: the window's, not its page's, so a language switch (which
        #: draws every page anew) keeps the thread. Built when its pane first opens.
        self._assistant: Any = None
        #: The pages drawn in settings panes' frames (the AI settings), built when first opened.
        self._frames = EmbeddedFrames(
            {
                **{
                    SETTINGS_PANE_PREFIX + category: page
                    for category, page in self._embedded_pages().items()
                },
                **self._omnia_pages(),
                **self._pane_pages.category_features(),
                **self._pane_pages.framed(),
            },
            eval_js=lambda js: self.eval_js(js),
            parent_widget=lambda: self,
            show_guide=self._guide_ops.show_guide,
            open_pane=self._panes.open_with,
            show_guide_link=self._guide_ops.show_guide_link,
            # Called once the window is built (WebDialog.cover).
            cover=lambda widget: self.cover(widget),
        )
        #: A script for the page a pane draws, waiting for that pane to open (a page's link to
        #: another pane: Smart Notes' to a subtab of the AI settings).
        self._pane_scripts: dict[str, str] = {}
        if pane and script:
            self._pane_scripts[pane] = script
        width, height = self.SIZE
        super().__init__(
            parent,
            title=self._window_title(),
            html=self._render(self._pane),
            handlers={op: getattr(self, name) for op, name in HANDLERS.items()},
            width=width,
            height=height,
            minimum=self.MINIMUM,
            save_before_close=SAVE_BEFORE_CLOSE,
        )

    # --- the op handlers' controllers (stateless parts of this window) ----------------
    @cached_property
    def _config_ops(self) -> ConfigOps:
        return ConfigOps(self)

    @cached_property
    def _sections_ops(self) -> SectionsOps:
        return SectionsOps(self)

    @cached_property
    def _jobs(self) -> JobProgress:
        return JobProgress(self)

    @cached_property
    def _samples_ops(self) -> SampleOps:
        return SampleOps(self)

    @cached_property
    def _guide_ops(self) -> GuideOps:
        return GuideOps(self)

    @cached_property
    def _panes(self) -> PaneOps:
        return PaneOps(self)

    @cached_property
    def _pane_pages(self) -> PanePages:
        return PanePages(self)

    def _embedded_pages(self) -> dict[str, Any]:
        """Each category whose settings are a page of their own (see :class:`PanePages`)."""
        return self._pane_pages.embedded()

    def _omnia_pages(self) -> dict[str, Any]:
        """Each pane of the whole add-on, and how to build its page."""
        return self._pane_pages.omnia()

    def _feature_pages(self) -> dict[str, Any]:
        """Each feature whose window's page is drawn in its pane instead."""
        return self._pane_pages.features()

    def _window_title(self) -> str:
        """ "Omnia — Auto Flip" while a feature's pane is open (see :meth:`PaneOps.title`)."""
        return self._panes.title()

    def _render(
        self,
        view: str = "",
        open_sample: str = "",
        place: Optional[dict[str, Any]] = None,
    ) -> str:
        """The page in the current language, opened on pane ``view`` (or the overview).

        ``open_sample`` is the sample nested under Samples in the sidebar when ``view`` is not
        a sample: the one the page had open before it was drawn again. ``place`` is where the
        reader was in it (``build_settings_html``).
        """
        grouped = grouped_plugins(self._manager, order=category_order())
        groups = [
            (name, [self._feature(plugin) for plugin in plugins])
            for name, plugins in grouped
        ]
        repo = self._manager.config
        sections = self._sections()
        return build_settings_html(
            groups,
            dark=theme_manager.night_mode,
            view=view,
            settings_tabs=sections.section_tabs(
                has_guide=self._has_guide,
                page_below=lambda plugin: plugin.id in self._pane_pages.under_forms(),
                note_type_count=lambda plugin: NoteTypeListing.badge(plugin, repo),
            ),
            # For search: what each pane's form will draw, and each settings tab's. The repo,
            # so a plugin whose options depend on current settings answers as its pane would.
            fields={
                plugin.id: plugin.config_schema(repo)
                for plugin in [
                    *(plugin for _, plugins in grouped for plugin in plugins),
                    *(plugin for tabs in sections.sections.values() for plugin in tabs),
                ]
                if not plugin.has_custom_config_dialog()
            },
            samples=self._samples.models(),
            sample_features=self._samples.features_pane.tabs(),
            open_sample=open_sample,
            place=place,
        )

    def _sections(self) -> CategorySettings:
        return CategorySettings.of(
            registered_sections(),
            {component.id: component for component in self._manager.components()},
        )

    def _has_guide(self, plugin: Component) -> bool:
        return bool(plugin.guide) and self._guide_catalog.has(plugin.guide)

    def _settings_category(self, pane_id: str) -> Optional[str]:
        """The category whose settings pane ``pane_id`` is, or None for any other pane."""
        if not pane_id.startswith(SETTINGS_PANE_PREFIX):
            return None
        category = pane_id[len(SETTINGS_PANE_PREFIX) :]
        if category in EMBEDDED_SETTINGS or self._sections().tabs(category):
            return category
        return None

    def _settings_pane(self, category: str) -> SettingsPane:
        """``category``'s settings pane as the page drew it (a category that has one)."""
        if category in EMBEDDED_SETTINGS:
            return SettingsPane(category, EMBEDDED_SETTINGS[category], embedded=True)
        return SettingsPane(category, SECTIONS)

    @staticmethod
    def _category_title(category: str) -> str:
        return i18n.tr(category_style(category).title or category)

    def _feature(self, plugin: FeaturePlugin) -> FeatureModel:
        custom = plugin.has_custom_config_dialog()
        count = NoteTypeListing.badge(plugin, self._manager.config)
        return FeatureModel(
            id=plugin.id,
            name=plugin.name or plugin.id,
            description=plugin.description,
            # Only the extended help (empty when a plugin sets no tooltip) — the pane shows an
            # (i) popover for it; the plain description is already rendered under its name.
            tooltip=plugin.tooltip,
            enabled=self._manager.config.is_enabled(plugin.id),
            active=self._manager.is_active(plugin.id),
            configurable=bool(custom or plugin.config_schema()),
            usage=plugin.usage,
            has_guide=self._has_guide(plugin),
            custom=custom,
            embedded=plugin.id in self._feature_pages(),
            page_below=plugin.id in self._pane_pages.under_forms(),
            status_line=self._status_line(plugin.id),
            style=feature_style(plugin.id, plugin.group),
            note_type_count=count,
            face=Faces.feature(plugin.id),
        )

    def _status_line(self, plugin_id: str) -> str:
        """``plugin_id``'s line on the overview, from what is stored now."""
        plugin = self._plugin(plugin_id)
        if plugin is None:
            return ""
        return self._status_lines.of(
            plugin, stored_values(self._manager.config, plugin_id)
        )

    # --- pycmd handlers -------------------------------------------------------------
    def _on_open_pane(self, data: dict[str, Any]) -> dict[str, Any]:
        """A view was opened: title, remember, and answer it (see :class:`PaneOps`)."""
        return self._panes.open(data)

    def _open_pane_with(self, pane_id: str, script: str) -> None:
        """Put pane ``pane_id`` on screen, running ``script`` in the page it draws."""
        self._panes.open_with(pane_id, script)

    def _on_embed(self, data: dict[str, Any]) -> Any:
        """A message from the page drawn in a settings pane's frame, answered by that page."""
        return self._panes.embed(data)

    def _on_toggle(self, data: dict[str, Any]) -> dict[str, Any]:
        """Apply a switch toggle; return the resulting active state for the JS to reflect."""
        plugin_id = str(data.get("id", ""))
        enabled = bool(data.get("enabled"))
        try:
            active = self._manager.set_enabled(plugin_id, enabled)
        except KeyError:
            return {
                "active": False,
                "status": t("unknown feature", "không có tính năng này"),
            }
        # A page that shows what its running feature computes says so; one that sets its
        # feature up stays, on or off.
        follows = self._frames.follows_feature(plugin_id)
        if follows:
            # Its page is let go, and drawn anew for the feature's new state (06-embed).
            self._frames.close(plugin_id)
        return {
            "active": active,
            "status": status_text(enabled=enabled, active=active),
            "pageFollows": follows,
        }

    def _on_configure(self, data: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Answer a Configure press.

        See :class:`ConfigOps`.
        """
        return self._config_ops.on_configure(data)

    def _plugin(self, plugin_id: str) -> Optional[Component]:
        return self._manager.component(plugin_id)

    def _on_endpoint_models(self, data: dict[str, Any]) -> dict[str, Any]:
        """List an endpoint's models for a model picker on the page (pushed back).

        See :class:`ConfigOps`.
        """
        return self._config_ops.on_endpoint_models(data)

    def _on_save_ai_choice(self, data: dict[str, Any]) -> dict[str, Any]:
        """Store one model choice from a feature's model row (``[ai_presets]``, ADR-034).

        See :class:`ConfigOps`.
        """
        return self._config_ops.on_save_ai_choice(data)

    def _on_preview(self, data: dict[str, Any]) -> dict[str, Any]:
        """What a feature's rules say about the values on its pane, for its live preview.

        See :class:`ConfigOps`.
        """
        return self._config_ops.on_preview(data)

    def _on_close(self, _data: dict[str, Any]) -> None:
        """The page has saved what it held: close, deferred off this bridge callback.

        Tearing the webview down from inside its own ``pycmd`` callback would leave the page
        waiting for an answer from a view that is gone.
        """
        from aqt.qt import QTimer

        QTimer.singleShot(0, self.close_now)

    def _on_field_action(self, data: dict[str, Any]) -> None:
        """The button under a field of the open pane was pressed.

        See :class:`ConfigOps`.
        """
        self._config_ops.on_field_action(data)

    def _on_capture_shortcut(self, data: dict[str, Any]) -> None:
        """Record a new key combination for one shortcut field of the open panel.

        See :class:`ConfigOps`.
        """
        self._config_ops.on_capture_shortcut(data)

    def _on_save_config(self, data: dict[str, Any]) -> dict[str, Any]:
        """Persist one plugin's settings from the page, and re-apply them.

        See :class:`ConfigOps`.
        """
        return self._config_ops.on_save_config(data)

    def _on_undo_config(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Take the last save back: write what its keys held before it, and re-apply.

        See :class:`ConfigOps`.
        """
        return self._config_ops.on_undo_config(_data)

    def _on_save_sections(self, data: dict[str, Any]) -> dict[str, Any]:
        """Keep every settings tab the page sends, or none of them when one would be refused.

        See :class:`SectionsOps`.
        """
        return self._sections_ops.on_save_sections(data)

    def _on_undo_sections(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Take the last save back: write what its tabs held before it, and re-apply.

        See :class:`SectionsOps`.
        """
        return self._sections_ops.on_undo_sections(_data)

    def _on_note_type(self, data: dict[str, Any]) -> dict[str, Any]:
        """A feature pane's Note types button and its form (see :class:`NoteTypeOps`)."""
        return NoteTypeOps(self).answer(data)

    def _on_stop_job(self, data: dict[str, Any]) -> dict[str, Any]:
        """Ask one plugin's running job to stop.

        See :class:`JobProgress`.
        """
        return self._jobs.on_stop_job(data)

    # --- the samples' panes --------------------------------------------------------------

    def _on_sample_action(self, data: dict[str, Any]) -> None:
        """Run one of a sample's buttons (``install``, ``update``, ``tools``, ``mark``).

        See :class:`SampleOps`.
        """
        self._samples_ops.on_sample_action(data)

    def _on_save_sample_feature(self, data: dict[str, Any]) -> dict[str, Any]:
        """Keep a sample feature's form as it changes, and restart the sample features.

        See :class:`SampleOps`.
        """
        return self._samples_ops.on_save_sample_feature(data)

    def _on_undo_sample_feature(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Take the last feature save back, and answer the pane on screen as it now stands.

        See :class:`SampleOps`.
        """
        return self._samples_ops.on_undo_sample_feature(_data)

    def _on_create_deck(self, data: dict[str, Any]) -> dict[str, Any]:
        """Make the deck a deck picker's Add deck… names (:class:`DeckCreator`)."""
        return DeckCreator().create(data)

    def _on_guide(self, data: dict[str, Any]) -> dict[str, Any]:
        """A guide, read inside the pane that asked for it as tabs (decision items 14 and 15).

        See :class:`GuideOps`.
        """
        return self._guide_ops.on_guide(data)

    def _on_guide_link(self, data: dict[str, Any]) -> dict[str, Any]:
        """Follow a link on the guide page at ``path``: another page in place, or the browser.

        See :class:`GuideOps`.
        """
        return self._guide_ops.on_guide_link(data)

    def _on_guide_page(self, data: dict[str, Any]) -> dict[str, Any]:
        """A guide page by its catalog path, drawn anew in the language now.

        See :class:`GuideOps`.
        """
        return self._guide_ops.on_guide_page(data)

    def _open_custom_dialog(self, plugin: Component) -> None:
        """Open a plugin's own dialog (it owns its persistence), then re-apply it."""
        dialog = plugin.custom_config_dialog(self._manager.config, self)
        if dialog is not None and dialog.exec():
            self._manager.reload(plugin.id)
            self._push_card_state(plugin.id)

    # --- the interface language ---------------------------------------------------------
    def _on_set_language(self, data: dict[str, Any]) -> None:
        """Switch Omnia to ``language`` and redraw this page in it, on the view it was on.

        The redraw is DEFERRED off this bridge callback, like every window opened from here:
        replacing the page from inside its own pycmd callback tears down the page that is
        still waiting for the answer. Every open child window that has a ``relanguage()`` —
        guides, Memory Stages — follows straight away, and the pages
        in the panes' frames are drawn anew; any other window picks the language up the next
        time it opens, and the reviewer on the next card. The page opens where the reader
        was (``place``: the tab, the scroll, a guide read there with its way back, and the
        inner tab of the page in the pane's frame).
        """
        code = str(data.get("language", ""))
        if code not in i18n.LANGUAGE_CODES:
            return
        try:
            UiLanguage(self._manager.config).choose(code)
        # The choice is a convenience: a config write that fails must not stop the switch.
        except Exception:
            logger.exception("settings: could not remember the interface language")
        from aqt.qt import QTimer

        view = str(data.get("view", ""))
        # The sample nested under Samples stays there, whichever pane is on screen.
        sample = str(data.get("sample", ""))
        if not sample.startswith(SAMPLE_PANE_PREFIX):
            sample = ""
        place = data.get("place")
        kept = place if isinstance(place, dict) else None
        QTimer.singleShot(0, lambda: self._relanguage(view, sample, kept))

    def _relanguage(
        self,
        view: str = "",
        open_sample: str = "",
        place: Optional[dict[str, Any]] = None,
    ) -> None:
        """Redraw everything this window owns in the current language."""
        self.setWindowTitle(self._window_title())
        # The page is new: what was pushed into the old one has to be pushed again, and the
        # pages its frames held are gone with it (each is built anew when its pane opens).
        self._jobs_shown.clear()
        self._sync_shown = (None, "")
        self._frames.close_all()
        # A script left for a pane's page was for the page that is gone.
        self._pane_scripts.clear()
        self.set_html(self._render(view=view, open_sample=open_sample, place=place))
        from aqt.qt import QDialog

        for child in self.findChildren(QDialog):
            relanguage = getattr(child, "relanguage", None)
            if callable(relanguage):
                relanguage()

    def _push_card_state(self, plugin_id: str) -> None:
        """Re-state one feature in the open page after its settings changed.

        A reload can fail — a setting the plugin refuses leaves it inactive — and the page has
        no idea, so its row would keep saying "on" and the overview would keep counting it; its
        status line has changed with its settings too. Re-rendering the whole page would work
        but would throw away the reader's place, so only the feature that changed is pushed.
        """
        enabled = self._manager.config.is_enabled(plugin_id)
        active = self._manager.is_active(plugin_id)
        state = json.dumps(
            {
                "id": plugin_id,
                "enabled": enabled,
                "active": active,
                "status": status_text(enabled=enabled, active=active),
                "line": i18n.tr(self._status_line(plugin_id)),
            }
        )
        self.eval_js(f"window.omniaSettings.setCardState({state});")

    def done(self, result: int) -> None:
        """The window is going: the pages in its frames let go of what they hold."""
        self._frames.close_all()
        self._close_assistant()
        super().done(result)

    def closeEvent(self, evt: Any) -> None:  # noqa: N802 (Qt override name)
        """As :meth:`done`, for a window closed by its title bar (once it really closes)."""
        super().closeEvent(evt)
        if evt.isAccepted():
            self._frames.close_all()
            self._close_assistant()

    def _close_assistant(self) -> None:
        """An answer still coming is stopped; the conversation goes with the window."""
        if self._assistant is not None:
            self._assistant.close()

    def showEvent(self, evt: Any) -> None:  # noqa: N802 (Qt override name)
        """Start watching once the page is on screen.

        Here rather than in ``__init__``: the page has to exist before anything can be pushed
        into it, and a pull — or a batch — may already have been running before this window was
        opened. That is the ordinary case for the background batch: it is started from the
        browser, and this window is opened afterwards to see how it is getting on.
        """
        super().showEvent(evt)
        self._jobs.watch()
