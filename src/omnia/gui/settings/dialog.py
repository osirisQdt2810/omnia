"""The Omnia settings window: a sidebar of every feature beside its overview or its pane.

Built on the reusable :class:`~omnia.gui.web_dialog.WebDialog` seam: the whole UI is HTML/CSS/
JS rendered inside an ``AnkiWebView``. The page is built by the pure ``html`` module; this class
is the thin Qt glue that supplies the view-models, answers the ``pycmd`` ops in
:data:`HANDLERS`, titles the window after the pane on screen and reopens it on the pane it was
last on. A category's settings are a pane too: Grading's settings sections, one tab each
(ADR-041), and the AI settings, a page of their own drawn in the pane's frame and answered
through ``embed`` (``gui/embedded``). Each sample is a pane as well (``sample:<id>``), drawn
and answered by :class:`~omnia.gui.sample_library.pane.SamplePanes`; its buttons ask their
questions in Qt dialogs (:class:`~omnia.gui.sample_library.actions.SampleActions`). So are the
Samples category's own two: the list of samples, and the Features pane, every sample feature
one tab each (:class:`~omnia.gui.sample_library.features_pane.FeaturesPane`). Only loaded
inside Anki.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Optional

from aqt.theme import theme_manager

from omnia.core import anki_compat, i18n
from omnia.core.guides import GuideCatalog
from omnia.core.i18n import UiLanguage, t
from omnia.core.logging import get_logger
from omnia.core.manager import grouped_plugins
from omnia.core.sections import registered_sections
from omnia.gui.embedded import Declined, EmbeddedFrames, EmbeddedPage, FrameHost
from omnia.gui.guides.tabs import GuideTabs
from omnia.gui.sample_library.pane import SamplePanes
from omnia.gui.settings.categories import (
    category_order,
    category_style,
    feature_style,
)
from omnia.gui.settings.category_settings import CategorySettings
from omnia.gui.settings.controls.collection_choices import CollectionChoices
from omnia.gui.settings.controls.feature_models import FeatureModels
from omnia.gui.settings.controls.model_choices import ModelChoices
from omnia.gui.settings.controls.note_type_map import NoteTypeMap
from omnia.gui.settings.controls.shortcut_capture import (
    ShortcutCaptureDialog,
    describe_shortcut,
)
from omnia.gui.settings.form.config_panel import panel_payload, stored_values
from omnia.gui.settings.form.previews import Previews
from omnia.gui.settings.form.undo import SettingsUndo
from omnia.gui.settings.html import SAVE_BEFORE_CLOSE, build_settings_html
from omnia.gui.settings.page import (
    ASSISTANT,
    EMBEDDED_SETTINGS,
    OMNIA_PANES,
    SAMPLE_FEATURES_PANE,
    SAMPLE_PANE_PREFIX,
    SAMPLES_PANE,
    SECTIONS,
    SETTINGS_PANE_PREFIX,
    SYNC,
    FeatureModel,
    OmniaPane,
    SettingsPane,
    StatusLines,
    status_text,
)
from omnia.gui.web_dialog import WebDialog

if TYPE_CHECKING:
    from omnia.core.manager import PluginManager
    from omnia.core.plugin import Component, FeaturePlugin
    from omnia.plugins.samples.sample_library.domain.catalog import Sample

logger = get_logger()

#: The plugin that hosts the sample features: restarted when a sample is installed, or when a
#: feature's settings are saved from a sample's pane, so the features run where they now should.
_SAMPLE_LIBRARY = "sample_library"

#: Every ``pycmd`` op the page can send, and the method that answers it. Declared rather than
#: written inline so the page and the router can be checked against each other: the sidebar and
#: the overview render one entry per window (:mod:`omnia.gui.settings.page.entries`), and an
#: entry whose op has no handler here is an advertised control that silently does nothing —
#: :class:`~omnia.gui.web_dialog.WebDialog` drops an unrouted message without a word. The Sync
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
    "sample-action": "_on_sample_action",
    "save-sample-feature": "_on_save_sample_feature",
    "undo-sample-feature": "_on_undo_sample_feature",
    "stop-job": "_on_stop_job",
    "guide": "_on_guide",
    "guide-link": "_on_guide_link",
    "set-language": "_on_set_language",
    "preview": "_on_preview",
    "close": "_on_close",
}


#: Where the pane the window was last on is kept: Anki's per-profile state, beside the window
#: sizes Anki itself remembers there. Local to this computer and never synced — where a window
#: was left is not a setting.
_LAST_PANE = "omnia.settings.pane"


class SettingsDialog(WebDialog):
    """Every feature in a sidebar, its overview with live switches, and one pane per feature."""

    #: The window's size, and the smallest it may be made (UI_DESIGN §3).
    SIZE = (920, 680)
    MINIMUM = (760, 560)

    def __init__(self, manager: PluginManager, parent: Any = None) -> None:
        self._manager = manager
        #: The feature whose pane is on screen ("" for the overview); titles the window.
        self._pane = _remembered_pane()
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
                **self._feature_pages(),
            },
            eval_js=lambda js: self.eval_js(js),
            parent_widget=lambda: self,
            show_guide=self._show_guide,
            open_pane=self._open_pane_with,
        )
        #: A script for the page a pane draws, waiting for that pane to open (a page's link to
        #: another pane: Smart Notes' to a subtab of the AI settings).
        self._pane_scripts: dict[str, str] = {}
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

    def _embedded_pages(self) -> dict[str, Any]:
        """Each category whose settings are a page of their own, and how to build that page.

        Keyed like ``page.EMBEDDED_SETTINGS``, which says how its pane looks (a test keeps the
        two in step).
        """
        return {"AI": self._ai_settings_page}

    def _omnia_pages(self) -> dict[str, Any]:
        """Each pane of the whole add-on, and how to build its page.

        Keyed by the ids in ``page.OMNIA_PANES``, which say how each pane looks (a test keeps
        the two in step).
        """
        return {SYNC.id: self._sync_page, ASSISTANT.id: self._assistant_page}

    def _feature_pages(self) -> dict[str, Any]:
        """Each feature whose window's page is drawn in its pane instead, and how to build it.

        Keyed by plugin id: the pane is the feature's own, with its switch and its guide.
        """
        return {
            "smart_notes": self._smart_notes_page,
            "cultivation": self._cultivation_page,
            "word_mastery": self._memory_stages_page,
            "note_maintenance": self._note_maintenance_page,
        }

    def _smart_notes_page(self, host: FrameHost) -> EmbeddedPage:
        from omnia.gui.smart_notes.dialogs.page import SmartNotesPage

        return SmartNotesPage(self._manager.config, host)

    def _memory_stages_page(self, host: FrameHost) -> EmbeddedPage:
        """Memory Stages' settings: set up whether it is on or off, re-applied once saved."""
        from omnia.gui.word_mastery.page import MemoryStagesPage

        return MemoryStagesPage(
            self._manager.config,
            host,
            on_saved=lambda: self._reapply("word_mastery"),
        )

    def _note_maintenance_page(self, host: FrameHost) -> EmbeddedPage:
        """Note Maintenance's settings: set up whether it is on or off, re-applied once saved."""
        from omnia.gui.note_maintenance.page import NoteMaintenancePage

        return NoteMaintenancePage(
            self._manager.config,
            host,
            on_saved=lambda: self._reapply("note_maintenance"),
        )

    def _reapply(self, plugin_id: str) -> None:
        """A page saved ``plugin_id``'s settings: apply them, and re-state it in the page."""
        try:
            self._manager.reload(plugin_id)
        # Broad at the UI boundary: the reload runs plugin code; what was saved stays saved.
        except Exception:
            logger.exception("settings: re-applying %s failed", plugin_id)
        self._push_card_state(plugin_id)

    def _cultivation_page(self, host: FrameHost) -> EmbeddedPage | Declined:
        """Cultivation's cards, once it is running: switched off, it has nothing to compute.

        Declined then, saying so: its page comes with its switch.
        """
        plugin = self._plugin("cultivation")
        if plugin is None or not self._manager.is_active(plugin.id):
            return Declined(follows_feature=True)
        from omnia.gui.cultivation.page import CultivationPage

        return CultivationPage(plugin, host)

    def _ai_settings_page(self, host: FrameHost) -> EmbeddedPage:
        from omnia.gui.ai_settings.page import AiSettingsPage

        return AiSettingsPage(self._manager.config, host)

    def _sync_page(self, host: FrameHost) -> EmbeddedPage:
        from omnia.gui.sync.page import SyncPage

        return SyncPage(self._manager.config, host)

    def _assistant_page(self, host: FrameHost) -> EmbeddedPage:
        """The Assistant (ADR-047): its conversation is this window's, so it survives a redraw."""
        from omnia.gui.assistant import AssistantPage, AssistantSession

        if self._assistant is None:
            self._assistant = AssistantSession(self._manager)
        return AssistantPage(self._assistant, host, repo=self._manager.config)

    def _window_title(self) -> str:
        """ "Omnia — Auto Flip" while a feature's pane is open: the title follows the pane."""
        omnia = _omnia_pane(self._pane) or _samples_category_pane(self._pane)
        if omnia is not None:
            return t("Omnia — {name}", "Omnia — {name}", name=i18n.tr(omnia.label))
        sample = self._samples.sample_of_pane(self._pane)
        if sample is not None:
            return t("Omnia — {name}", "Omnia — {name}", name=sample.title)
        category = self._settings_category(self._pane)
        if category is not None:
            return t(
                "Omnia — {name}",
                "Omnia — {name}",
                name=self._settings_pane(category).title(
                    self._category_title(category)
                ),
            )
        plugin = self._plugin(self._pane) if self._pane else None
        if plugin is None:
            return t("Omnia — All-in-One Toolkit", "Omnia — Bộ công cụ đa năng")
        return t("Omnia — {name}", "Omnia — {name}", name=plugin.name or plugin.id)

    def _render(self, view: str = "", open_sample: str = "") -> str:
        """The page in the current language, opened on pane ``view`` (or the overview).

        ``open_sample`` is the sample nested under Samples in the sidebar when ``view`` is not
        a sample: the one the page had open before it was drawn again.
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
            settings_tabs=sections.section_tabs(has_guide=self._has_guide),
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
            status_line=self._status_line(plugin.id),
            style=feature_style(plugin.id, plugin.group),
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
        """A view was opened: title the window after it, remember it, send what it draws.

        Answers a feature with declared settings with the payload its pane's form draws; a
        category's settings sections with one payload per tab (``tabs``); a sample with its
        state, buttons and features (``sample``); the Features pane with every sample feature's
        form (``sampleFeatures``); a settings pane that draws a page of its own
        with that page (``embed``), the first time only — its frame keeps it; and anything else
        (the overview, the Samples list, a feature whose settings are a window of its
        own, an id this build does not have) with ``{}``. Opening never opens that window: its
        pane's own button does (``configure``).
        """
        pane_id = str(data.get("id", ""))
        omnia = _omnia_pane(pane_id)
        samples_pane = _samples_category_pane(pane_id)
        sample = self._samples.sample_of_pane(pane_id)
        category = self._settings_category(pane_id)
        plugin = self._plugin(pane_id)
        known = any(
            pane is not None for pane in (omnia, samples_pane, sample, category, plugin)
        )
        self._pane = pane_id if known else ""
        _remember_pane(self._pane)
        self.setWindowTitle(self._window_title())
        if omnia is not None:
            return self._embed_payload(omnia.id)
        if samples_pane is SAMPLE_FEATURES_PANE:
            return {"sampleFeatures": self._features_payload()}
        if samples_pane is not None:
            return {}
        if sample is not None:
            return {"sample": self._sample_payload(sample)}
        if category is not None:
            return self._settings_payload(category)
        if plugin is not None and self._frames.has(plugin.id):
            return self._embed_payload(plugin.id)
        if plugin is None or plugin.has_custom_config_dialog():
            return {}
        return self._panel_payload(plugin)

    def _settings_payload(self, category: str) -> dict[str, Any]:
        """What ``category``'s settings pane draws: its page (once), or its tabs' forms."""
        pane_id = SETTINGS_PANE_PREFIX + category
        if self._frames.has(pane_id):
            return self._embed_payload(pane_id)
        return {
            "tabs": [
                self._tab_payload(plugin) for plugin in self._sections().tabs(category)
            ]
        }

    def _embed_payload(self, pane_id: str) -> dict[str, Any]:
        """The page pane ``pane_id`` draws in its frame, the first time only (the frame keeps it).

        A script another page left for it (:meth:`_open_pane_with`) runs in it once it is
        there: the page queues it until its document has loaded.
        """
        page = self._frames.open(pane_id)
        script = self._pane_scripts.pop(pane_id, "")
        if script:
            self._frames.run(pane_id, script)
        return {"embed": page} if page is not None else {}

    def _open_pane_with(self, pane_id: str, script: str) -> None:
        """Put pane ``pane_id`` on screen, running ``script`` in the page it draws."""
        self._pane_scripts[pane_id] = script
        self.eval_js(f"window.omniaSettings.openPane({json.dumps(pane_id)});")

    def _tab_payload(self, plugin: Component) -> dict[str, Any]:
        """One settings tab as the pane draws it, on the values stored now."""
        repo = self._manager.config
        return CategorySettings.tab_payload(
            plugin,
            self._form_values(plugin),
            repo=repo,
            has_guide=self._has_guide(plugin),
            describe_shortcut=describe_shortcut,
            models=ModelChoices.read(repo),
        )

    def _form_values(self, plugin: Component) -> dict[str, Any]:
        """What ``plugin``'s form starts from: its stored values, as it translates them."""
        values = stored_values(self._manager.config, plugin.id)
        return plugin.form_values(values, self._manager.provider_view(plugin.id))

    def _on_embed(self, data: dict[str, Any]) -> Any:
        """A message from the page drawn in a settings pane's frame, answered by that page."""
        return self._frames.answer(
            str(data.get("id", "")), str(data.get("message", ""))
        )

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
        if follows and not active:
            # Its page is let go with its feature (the page empties its frame).
            self._frames.close(plugin_id)
        return {
            "active": active,
            "status": status_text(enabled=enabled, active=active),
            "pageFollows": follows,
        }

    def _on_configure(self, data: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Answer a Configure press.

        Two different things wear one op. A plugin whose settings are declared
        :class:`~omnia.core.config.fields.ConfigField` values is answered with the payload its pane
        draws, as ``open-pane`` answers it (this op is kept as its alias).

        A plugin that owns a BESPOKE dialog (Smart Notes, Note Maintenance) still opens one, and
        that half must be DEFERRED off this pycmd/bridge callback: opening a webview dialog
        synchronously from inside the settings webview's bridge callback leaves the nested
        AnkiWebView loaded but never composited — the "blank Smart Notes dialog". A 0ms timer
        lets this callback return so the child opens on a clean event-loop turn and paints.

        Returns:
            The panel payload, or ``None`` when a bespoke dialog is opening instead.
        """
        plugin = self._plugin(str(data.get("id", "")))
        if plugin is None:
            return None
        if plugin.has_custom_config_dialog():
            from aqt.qt import QTimer

            QTimer.singleShot(0, lambda p=plugin: self._open_custom_dialog(p))
            return None
        return self._panel_payload(plugin)

    def _plugin(self, plugin_id: str) -> Optional[Component]:
        return self._manager.component(plugin_id)

    def _panel_payload(self, plugin: Component) -> dict[str, Any]:
        """What the page needs to draw this plugin's settings.

        A feature that does AI work also gets one model row per kind it declares, placed
        beside the setting that uses it (``FeatureModels.place``) and saved apart from its form
        (``save-ai-choice``).
        """
        repo = self._manager.config
        models = ModelChoices.read(repo)
        payload = panel_payload(
            plugin_id=plugin.id,
            name=plugin.name or plugin.id,
            # The repo, so a plugin whose options depend on current settings answers the same
            # whether or not the feature is switched on. See FeaturePlugin.config_schema.
            fields=plugin.config_schema(self._manager.config),
            # Shown raw when the section will not parse (see stored_values), so this opens.
            values=self._form_values(plugin),
            describe_shortcut=describe_shortcut,
            # Read once per panel, on the main thread (it is cheap), for the pickers.
            choices=CollectionChoices.read(),
            models=models,
        )
        section = FeatureModels.of(plugin.id)
        if section is not None:
            payload["fields"] = section.place(payload["fields"], repo, models)
        return payload

    def _on_endpoint_models(self, data: dict[str, Any]) -> dict[str, Any]:
        """List an endpoint's models for a model picker on the page (pushed back)."""
        from omnia.core.providers.views import ModelListRequest

        return ModelListRequest(self._manager.config.llm_settings, self.eval_js)(data)

    def _on_save_ai_choice(self, data: dict[str, Any]) -> dict[str, Any]:
        """Store one model choice from a feature's model row (``[ai_presets]``, ADR-034).

        Nothing is re-applied: a feature reads its choice afresh on every call it makes.

        Returns:
            ``{"models": …}`` — the feature's choices as stored now — plus ``"error"`` when
            nothing was.
        """
        section = FeatureModels.of(str(data.get("id", "")))
        if section is None:
            return {
                "error": t(
                    "That feature is no longer available.",
                    "Tính năng này không còn nữa.",
                )
            }
        return section.save(self._manager.config, data)

    def _on_preview(self, data: dict[str, Any]) -> dict[str, Any]:
        """What a feature's rules say about the values on its pane, for its live preview."""
        plugin = self._plugin(str(data.get("id", "")))
        return Previews.answer(plugin, data) if plugin is not None else {}

    def _on_close(self, _data: dict[str, Any]) -> None:
        """The page has saved what it held: close, deferred off this bridge callback.

        Tearing the webview down from inside its own ``pycmd`` callback would leave the page
        waiting for an answer from a view that is gone.
        """
        from aqt.qt import QTimer

        QTimer.singleShot(0, self.close_now)

    def _on_capture_shortcut(self, data: dict[str, Any]) -> None:
        """Record a new key combination for one shortcut field of the open panel.

        The page cannot record one itself (see ``controls/shortcut_capture``), so it asks for the
        native dialog. Deferred like every window opened from this page; by the time it closes
        this callback has long returned, so the answer goes back through
        ``window.omniaSettings.setShortcut``. Nothing is saved here: the page saves the change, as
        it saves any other.
        """
        key = str(data.get("key", ""))
        if not key:
            return
        current = str(data.get("value", ""))
        label = str(data.get("label", ""))
        from aqt.qt import QTimer

        QTimer.singleShot(0, lambda: self._capture_shortcut(key, current, label))

    def _capture_shortcut(self, key: str, current: str, label: str) -> None:
        dialog = ShortcutCaptureDialog(current, label, self)
        if not dialog.exec():
            return
        self.eval_js(
            "window.omniaSettings.setShortcut("
            + json.dumps(key)
            + ", "
            + json.dumps(dialog.captured().payload())
            + ");"
        )

    def _on_save_config(self, data: dict[str, Any]) -> dict[str, Any]:
        """Persist one plugin's settings from the page, and re-apply them.

        The page sends this as the learner changes a setting (half a second after the last
        change), so what the save replaces is remembered first: the toast's Undo
        (``undo-config``) takes it back.

        Returns:
            ``{}`` on success, or ``{"error": ...}`` — a save that could not be re-applied is
            still a save, and the pane says so rather than carrying on as though all was well.
        """
        plugin = self._plugin(str(data.get("id", "")))
        if plugin is None:
            return {
                "error": t(
                    "That feature is no longer available.",
                    "Tính năng này không còn nữa.",
                )
            }
        values = data.get("values")
        if not isinstance(values, dict):
            return {"error": t("Nothing to save.", "Không có gì để lưu.")}
        # A per-note-type map arrives as an EDIT of the stored table (the entries the page
        # drew, and the ones removed). Merged onto what is stored, so an entry or a key this
        # build does not draw survives, and checked as the table that will be written.
        repo = self._manager.config
        values = NoteTypeMap.merge_posted(
            plugin.config_schema(repo), repo.raw_section(plugin.id), values
        )
        # BEFORE the write, not after: `update_section` does not validate, and a rejected
        # value persisted here deactivates the plugin AND makes this panel unopenable — so the
        # one place that can still report the problem is this one, while it is still on screen.
        rejected = self._manager.config.section_rejects(plugin.id, values)
        if rejected:
            # The reason is pydantic's own text, which stays English (CONVENTIONS, "i18n").
            return {
                "error": t(
                    "Not saved — {reason}.", "Chưa lưu — {reason}.", reason=rejected
                )
            }
        self._undo.remember(repo, {plugin.id: values})
        return self._write(plugin, values)

    def _on_undo_config(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Take the last save back: write what its keys held before it, and re-apply.

        Returns:
            ``{"id": …, "payload": …}`` — the feature's settings as stored now, so the page
            redraws its form — or ``{"error": ...}``.
        """
        before = self._undo.take()
        if not before:
            return {"error": t("Nothing to undo.", "Không có gì để hoàn tác.")}
        plugin_id, values = next(iter(before.items()))
        plugin = self._plugin(plugin_id)
        if plugin is None:
            return {
                "error": t(
                    "That feature is no longer available.",
                    "Tính năng này không còn nữa.",
                )
            }
        rejected = self._manager.config.section_rejects(plugin.id, values)
        if rejected:
            return {
                "error": t(
                    "Not undone — {reason}.",
                    "Chưa hoàn tác — {reason}.",
                    reason=rejected,
                )
            }
        problem = self._write(plugin, values)
        if problem:
            return problem
        return {"id": plugin.id, "payload": self._panel_payload(plugin)}

    def _on_save_sections(self, data: dict[str, Any]) -> dict[str, Any]:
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
            problem = self._write(tabs[plugin_id], values).get("error")
            if problem:
                errors[plugin_id] = t(
                    "{name}: {problem}",
                    "{name}: {problem}",
                    name=tabs[plugin_id].name,
                    problem=problem,
                )
        return {"errors": errors} if errors else {}

    def _on_undo_sections(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Take the last save back: write what its tabs held before it, and re-apply.

        Returns:
            ``{"tabs": [...]}`` — each undone tab as stored now, so the page redraws it — or
            ``{"errors": {plugin id: message}}`` naming what could not be written back.
        """
        tabs = self._section_plugins()
        before = {
            plugin_id: values
            for plugin_id, values in self._undo.take().items()
            if plugin_id in tabs
        }
        errors = {
            plugin_id: problem
            for plugin_id, values in before.items()
            if (problem := self._write(tabs[plugin_id], values).get("error"))
        }
        if errors:
            return {"errors": errors}
        return {"tabs": [self._tab_payload(tabs[plugin_id]) for plugin_id in before]}

    def _section_plugins(self) -> dict[str, Component]:
        """Every section setting that is a tab, by id: the only sections a tab may write."""
        return {
            plugin.id: plugin
            for plugins in self._sections().sections.values()
            for plugin in plugins
        }

    def _write(self, plugin: Component, values: dict[str, Any]) -> dict[str, Any]:
        """Write ``values`` into ``plugin``'s section and re-apply it; ``{}`` or the error."""
        try:
            self._manager.config.update_section(plugin.id, values)
        except Exception:
            logger.exception("settings: saving %s failed", plugin.id)
            return {
                "error": t(
                    "Those settings could not be saved — see the Omnia log.",
                    "Không lưu được các cài đặt này — xem log của Omnia.",
                )
            }
        try:
            self._manager.reload(plugin.id)
        except Exception:
            logger.exception("settings: re-applying %s failed", plugin.id)
            self._push_card_state(plugin.id)
            return {
                "error": t(
                    "Saved, but the feature could not be re-applied. See the log.",
                    "Đã lưu, nhưng không áp dụng lại được tính năng. Xem log.",
                )
            }
        self._push_card_state(plugin.id)
        return {}

    def _watch_jobs(self) -> None:
        """Keep the Sync button and every plugin card showing what is running behind them.

        A background job outlives every window that can show it — that is the point of running
        it in the background — so this polls rather than being called back into: a closed dialog
        simply stops asking, where a callback held by one is a call into a deleted webview.

        ONE timer for both. Two would double the wake-ups for the same 500ms of nothing
        happening, and would let the Sync button and the cards disagree about what "now" is.
        """
        from aqt import mw

        if self._sync_timer is None:
            self._sync_timer = mw.progress.timer(500, self._tick, True, parent=self)
        self._tick()

    def _tick(self) -> None:
        """One poll: the sync button, then every plugin card."""
        self._sync_tick()
        self._jobs_tick()

    def _sync_tick(self) -> None:
        from omnia.core.sync.pull.progress import DONE, FAILED
        from omnia.gui.sync.pull.job import current

        job = current()
        if job is None:
            self._push_sync_progress(None, "")
            return
        progress = job.snapshot()
        finished = progress.phase in (DONE, FAILED)
        self._push_sync_progress(
            None if finished else progress.percent,
            job.result if finished else progress.summary(),
        )

    def _jobs_tick(self) -> None:
        """Keep every plugin card showing whatever its plugin says it is doing.

        Generic on purpose: this asks each card's plugin for ``<id>.progress`` and renders what
        answers, so a plugin gains a progress bar by publishing a
        :class:`~omnia.core.concurrency.progress.JobTracker` and this file learns nothing about
        it. A plugin that publishes none is simply not drawn — ``lookup`` answering ``None`` is
        the whole answer.

        Polled, like the sync watcher and for the same reason: the job outlives every window
        that can show it, so a closed dialog stops asking where a callback held by one is a call
        into a deleted webview.
        """
        from omnia.core import services
        from omnia.core.concurrency.progress import progress_service

        for plugin in self._manager.components():
            tracker = services.lookup(progress_service(plugin.id))
            if tracker is None:
                # Either the plugin has no jobs, or it is switched off and withdrew the
                # service mid-run. Clear whatever was last drawn rather than leaving a stale
                # bar sitting at 60% forever.
                self._push_card_progress(plugin.id, None, "", False)
                continue
            try:
                progress = tracker.snapshot()
            except Exception:  # pragma: no cover - a third-party tracker is not ours
                logger.exception("settings: %s reported unreadable progress", plugin.id)
                continue
            self._push_card_progress(
                plugin.id,
                progress.percent,
                progress.summary(),
                bool(progress.active and not progress.cancelled),
            )

    def _push_card_progress(
        self, plugin_id: str, percent: Any, text: str, stoppable: bool
    ) -> None:
        if self._jobs_shown.get(plugin_id) == (percent, text, stoppable):
            return  # nothing changed; do not repaint the page for it
        self._jobs_shown[plugin_id] = (percent, text, stoppable)
        self.eval_js(
            "window.omniaSettings.setCardProgress("
            + json.dumps(plugin_id)
            + ", "
            + json.dumps(percent)
            + ", "
            + json.dumps(text)
            + ", "
            + json.dumps(stoppable)
            + ");"
        )

    def _on_stop_job(self, data: dict[str, Any]) -> dict[str, Any]:
        """Ask one plugin's running job to stop.

        Asks; it does not force. The job stops where stopping is safe — for a batch that is
        between notes, so none is left half-generated — which is why the button goes to
        "Stopping…" rather than straight to gone.
        """
        from omnia.core import services
        from omnia.core.concurrency.progress import progress_service

        tracker = services.lookup(progress_service(str(data.get("id", ""))))
        cancel = getattr(tracker, "cancel", None)
        if callable(cancel):
            cancel()
        self._jobs_tick()
        return {}

    def _push_sync_progress(self, percent: Any, tip: str) -> None:
        if (percent, tip) == self._sync_shown:
            return  # nothing changed; do not repaint the page for it
        self._sync_shown = (percent, tip)
        self.eval_js(
            "window.omniaSettings.setActionProgress("
            + json.dumps("sync")
            + ", "
            + json.dumps(percent)
            + ", "
            + json.dumps(tip)
            + ");"
        )

    # --- the samples' panes --------------------------------------------------------------
    def _sample_payload(self, sample: Sample) -> dict[str, Any]:
        """What ``sample``'s pane draws, as it stands now."""
        return self._samples.payload(
            sample,
            # Read once per pane, on the main thread (it is cheap), for the features' pickers.
            choices=CollectionChoices.read(),
            describe_shortcut=describe_shortcut,
        )

    def _features_payload(self) -> dict[str, Any]:
        """What the Features pane draws, as it stands now."""
        return self._samples.features_pane.payload(
            # Read once per pane, on the main thread (it is cheap), for the pickers.
            choices=CollectionChoices.read(),
            describe_shortcut=describe_shortcut,
        )

    def _on_sample_action(self, data: dict[str, Any]) -> None:
        """Run one of a sample's buttons (``install``, ``update``, ``tools``, ``mark``).

        Its questions are Qt dialogs, so the flow is DEFERRED off this bridge callback, like
        every window opened from this page; when it ends the pane is drawn again
        (``showSample``).
        """
        sample = self._samples.sample(str(data.get("id", "")))
        op = str(data.get("op", ""))
        if sample is None:
            return
        from aqt.qt import QTimer

        from omnia.gui.sample_library.actions import SampleActions

        actions = SampleActions(
            self._samples,
            self,
            on_done=self._show_sample,
            on_features_changed=self._restart_sample_features,
        )
        QTimer.singleShot(0, lambda: actions.run(op, sample))

    def _show_sample(self, sample_id: str) -> None:
        """Draw sample ``sample_id``'s pane again from what is stored now."""
        sample = self._samples.sample(sample_id)
        if sample is not None:
            payload = json.dumps(self._sample_payload(sample))
            self.eval_js(f"window.omniaSettings.showSample({payload});")

    def _on_save_sample_feature(self, data: dict[str, Any]) -> dict[str, Any]:
        """Keep a sample feature's form as it changes, and restart the sample features.

        Sent by a feature's form — in a sample's pane, or on its tab of the Features pane — half
        a second after the last change; what it replaces is remembered for the toast's Undo
        (``undo-sample-feature``).

        Returns:
            ``{}``, or ``{"error": ...}`` when nothing was written.
        """
        feature = self._samples.feature(str(data.get("feature", "")))
        values = data.get("values")
        if feature is None or not isinstance(values, dict):
            return {"error": t("Nothing to save.", "Không có gì để lưu.")}
        # Broad at the UI boundary: what a failed config write raises depends on the storage
        # backend, and the learner must see that nothing was saved.
        try:
            error = self._samples.save_feature(feature, values)
        except Exception:
            logger.exception("settings: saving %s failed", feature.id)
            error = t(
                "Those settings could not be saved — see the Omnia log.",
                "Không lưu được các cài đặt này — xem log của Omnia.",
            )
        if error:
            return {"error": error}
        self._restart_sample_features()
        return {}

    def _on_undo_sample_feature(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Take the last feature save back, and answer the pane on screen as it now stands.

        Returns:
            ``{"sample": payload}`` for a sample's pane, ``{"sampleFeatures": payload}`` for
            the Features pane, or ``{"error": ...}``.
        """
        try:
            undone = self._samples.undo_feature()
        except Exception:
            logger.exception("settings: undoing a sample feature's save failed")
            undone = None
        if undone is None:
            return {"error": t("Nothing to undo.", "Không có gì để hoàn tác.")}
        self._restart_sample_features()
        if self._pane == SAMPLE_FEATURES_PANE.id:
            return {"sampleFeatures": self._features_payload()}
        sample = self._samples.sample_of_pane(self._pane)
        return {"sample": self._sample_payload(sample)} if sample is not None else {}

    def _restart_sample_features(self) -> None:
        """Start the sample features again on what is stored now; a failure is only logged."""
        try:
            self._manager.reload(_SAMPLE_LIBRARY)
        except Exception:
            logger.exception("settings: restarting the sample features failed")

    def _on_guide(self, data: dict[str, Any]) -> dict[str, Any]:
        """A guide, read inside the pane that asked for it as tabs (decision items 14 and 15).

        Asked by a pane's Guide button — a feature's, a settings tab's, or a sample's (its study
        guide, by its pane id) — and by a sample feature's Details, by the feature's id. No
        window opens: the page draws the tabs in place of the pane's settings, with the way
        back.

        Returns:
            ``{"id", "name", "path", "title", "fallback", "tabs"}`` (``GuideTabs.payload``),
            or ``{}`` when there is no such guide.
        """
        wanted = str(data.get("id", ""))
        sample = self._samples.sample_of_pane(wanted)
        if sample is not None:
            return self._samples.guide(sample, i18n.language())
        owner = self._plugin(wanted) or self._samples.feature(wanted)
        document = (
            self._guide_catalog.for_plugin(owner.guide)
            if owner is not None and owner.guide
            else None
        )
        if owner is None or document is None:
            return {}
        return {
            "id": owner.id,
            "name": owner.name or owner.id,
            **GuideTabs(self._guide_catalog, document).payload(i18n.language()),
        }

    def _on_guide_link(self, data: dict[str, Any]) -> dict[str, Any]:
        """Follow a link on the guide page at ``path``: another page in place, or the browser.

        The catalog decides where it goes (``GuideCatalog.follow``): a web link opens in the
        browser, deferred off this bridge callback, and answers ``{}`` — from any guide, a
        sample's study guide included; a link to another guide page answers that page, drawn in
        the same place; anything else goes nowhere.
        """
        href = str(data.get("href", ""))
        web = GuideCatalog.external(href)
        if web:
            from aqt.qt import QTimer

            QTimer.singleShot(0, lambda: anki_compat.open_external_url(web))
            return {}
        current = self._guide_catalog.document(str(data.get("path", "")))
        if current is None:
            return {}
        link = self._guide_catalog.follow(current, href)
        if link.document is None:
            return {}
        return GuideTabs(self._guide_catalog, link.document).payload(i18n.language())

    def _show_guide(self, plugin_id: str) -> None:
        """Put feature ``plugin_id``'s pane on screen, reading its guide (a framed page's link)."""
        self.eval_js(f"window.omniaSettings.showGuide({json.dumps(plugin_id)});")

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
        time it opens, and the reviewer on the next card.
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
        QTimer.singleShot(0, lambda: self._relanguage(view, sample))

    def _relanguage(self, view: str = "", open_sample: str = "") -> None:
        """Redraw everything this window owns in the current language."""
        self.setWindowTitle(self._window_title())
        # The page is new: what was pushed into the old one has to be pushed again, and the
        # pages its frames held are gone with it (each is built anew when its pane opens).
        self._jobs_shown.clear()
        self._sync_shown = (None, "")
        self._frames.close_all()
        # A script left for a pane's page was for the page that is gone.
        self._pane_scripts.clear()
        self.set_html(self._render(view=view, open_sample=open_sample))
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
        self._watch_jobs()


def _omnia_pane(pane_id: str) -> Optional[OmniaPane]:
    """The pane of the whole add-on ``pane_id`` names (Sync), or None."""
    return next((pane for pane in OMNIA_PANES if pane.id == pane_id), None)


def _samples_category_pane(pane_id: str) -> Optional[OmniaPane]:
    """The Samples category's own pane ``pane_id`` names (Samples, Features), or None."""
    return next(
        (pane for pane in (SAMPLES_PANE, SAMPLE_FEATURES_PANE) if pane.id == pane_id),
        None,
    )


def _remembered_pane() -> str:
    """The pane the window was last on in this profile, or "" (the overview)."""
    profile = _profile()
    return str(profile.get(_LAST_PANE, "")) if profile is not None else ""


def _remember_pane(pane: str) -> None:
    """Keep ``pane`` as the one to reopen on; a missing profile keeps nothing."""
    profile = _profile()
    if profile is not None:
        profile[_LAST_PANE] = pane


def _profile() -> Optional[dict[str, Any]]:
    """Anki's state for the open profile, saved by Anki when the profile closes."""
    from aqt import mw

    profile = getattr(getattr(mw, "pm", None), "profile", None)
    return profile if isinstance(profile, dict) else None
