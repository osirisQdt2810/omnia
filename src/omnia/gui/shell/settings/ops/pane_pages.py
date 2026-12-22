"""The pages drawn in settings panes' frames, and how each is built (:class:`PanePages`)."""

from __future__ import annotations

import functools
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.gui.shell.kit.embedded import Declined, EmbeddedPage, FrameHost
from omnia.gui.shell.settings.page import (
    AI_FEATURES_PANE,
    ASSISTANT,
    SAMPLE_PANE_PREFIX,
    SYNC,
)

if TYPE_CHECKING:
    from omnia.gui.shell.settings.dialog import SettingsDialog

logger = get_logger()

#: The sample feature whose map a sample's pane draws (its id, persisted: ADR-010).
_STUDY_PATH = "study_path"


class PanePages:
    """Builds the page a pane draws in its frame: a category's, the add-on's, or a feature's.

    A part of the settings window, holding no state of its own: the Assistant's conversation is
    the window's, so a redraw keeps it.
    """

    def __init__(self, window: SettingsDialog) -> None:
        self._window = window

    def embedded(self) -> dict[str, Any]:
        """Each category whose settings are a page of their own, and how to build that page.

        Keyed like ``page.EMBEDDED_SETTINGS``, which says how its pane looks (a test keeps the
        two in step).
        """
        return {"AI": self.ai_settings}

    def category_features(self) -> dict[str, Any]:
        """Each category's Features pane that draws a page (the AI one: Clippers), and how to
        build that page.

        Keyed by the panes' ids, as ``page.FEATURE_PAGES`` names them (a test keeps the two in
        step).
        """
        return {AI_FEATURES_PANE.id: self.clippers}

    def omnia(self) -> dict[str, Any]:
        """Each pane of the whole add-on, and how to build its page.

        Keyed by the ids in ``page.OMNIA_PANES``, which say how each pane looks (a test keeps
        the two in step).
        """
        return {SYNC.id: self.sync, ASSISTANT.id: self.assistant}

    def features(self) -> dict[str, Any]:
        """Each feature whose window's page is drawn in its pane instead, and how to build it.

        Keyed by plugin id: the pane is the feature's own, with its switch and its guide.
        """
        return {
            "smart_notes": self.smart_notes,
            "cultivation": self.cultivation,
            "word_mastery": self.memory_stages,
            "note_maintenance": self.note_maintenance,
        }

    def framed(self) -> dict[str, Any]:
        """Every feature page drawn in a frame of its pane: instead of its form
        (:meth:`features`) or under it (:meth:`under_forms`), and each sample's page under
        its body (:meth:`samples`)."""
        return {**self.features(), **self.under_forms(), **self.samples()}

    def samples(self) -> dict[str, Any]:
        """Each sample whose pane draws a page under its body (a sample feature's: Study
        Path's map), and how to build it; keyed by the sample's pane id."""
        samples = self._window._samples
        return {
            SAMPLE_PANE_PREFIX
            + sample.id: functools.partial(
                self.study_path, path=samples.settings_bundle(sample, _STUDY_PATH)
            )
            for sample in samples.framed_samples()
        }

    def study_path(self, host: FrameHost, path: str = "") -> EmbeddedPage:
        """Study Path's map, under its bundle's pane (ADR-107). It finds the running feature
        by name, so it is drawn whether the feature runs or not, and says which.

        A bundle with Study Path settings of its own draws its own path's map (``path``, its
        id, ADR-128); any other, the default path's.
        """
        from omnia.gui.samples.sample.interview_prep.study_path.page import (
            StudyPathPage,
        )

        return StudyPathPage(host, path=path) if path else StudyPathPage(host)

    def under_forms(self) -> dict[str, Any]:
        """Each feature whose pane draws a page of its own UNDER its settings form, and how to
        build it.

        Keyed by plugin id, like :meth:`features`; the form is drawn as for any feature. A
        settings tab of a category (Grading Status) draws its page under the tab's form.
        """
        return {"phrase_check": self.phrase_check, "grading_status": self.grading_order}

    def grading_order(self, host: FrameHost) -> EmbeddedPage:
        """Grading Status' Grading order page, under its tab (ADR-094).

        Each change is remembered for the window's Undo, and Grading Status is re-applied, so
        the pipeline takes the new order at once.
        """
        from omnia.gui.grading.settings.grading_status.page import GradingOrderPage

        window = self._window
        manager = window._manager

        def write(
            values: Mapping[str, Any], before: Mapping[str, Any] | None
        ) -> dict[str, Any]:
            plugin = manager.component("grading_status")
            if plugin is None:
                return {
                    "error": t(
                        "That feature is no longer available.",
                        "Tính năng này không còn nữa.",
                    )
                }
            if before is None:
                window._undo.remember(manager.config, {plugin.id: dict(values)})
            else:
                window._undo.remember_before({plugin.id: before})
            return window._config_ops.write(plugin, dict(values))

        return GradingOrderPage(
            manager.config,
            host,
            slots=manager.grader_order,
            names=lambda: {
                component.id: component.name or component.id
                for component in manager.components()
            },
            write=write,
        )

    def phrase_check(self, host: FrameHost) -> EmbeddedPage:
        """Phrase Check's test panel and rules, under its form.

        Each rules save is remembered for the window's Undo, as a form's is.
        """
        from omnia.gui.intelligence.phrase_check.page import PhraseCheckPage
        from omnia.gui.shell.settings.form.choices.model import ModelChoices

        manager = self._window._manager

        def model() -> tuple[Any, Any]:
            return (
                manager.provider_view("phrase_check").preset_choice("text"),
                ModelChoices.read(manager.config).defaults.get("text", {}),
            )

        return PhraseCheckPage(
            manager.config,
            host,
            model=model,
            before_write=self.remember("phrase_check"),
        )

    def smart_notes(self, host: FrameHost) -> EmbeddedPage:
        from omnia.gui.intelligence.smart_notes.page import SmartNotesPage

        return SmartNotesPage(self._window._manager.config, host)

    def memory_stages(self, host: FrameHost) -> EmbeddedPage:
        """Memory Stages' settings: set up whether it is on or off, re-applied once saved.

        Each save is remembered for the window's Undo, as a form's is.
        """
        from omnia.core.reviewer.ease_pipeline import GradeSource
        from omnia.gui.reviewing.word_mastery.page import MemoryStagesPage

        manager = self._window._manager

        def answers_graded() -> bool:
            # Switched off, Memory Stages asks nothing: there is nothing to warn of.
            return not manager.is_active("word_mastery") or any(
                GradeSource.TYPED in slot.measures for slot in manager.grader_order()
            )

        return MemoryStagesPage(
            manager.config,
            host,
            on_saved=lambda: self.reapply("word_mastery"),
            before_write=self.remember("word_mastery"),
            answers_graded=answers_graded,
            providers=lambda: manager.provider_view("word_mastery"),
        )

    def note_maintenance(self, host: FrameHost) -> EmbeddedPage:
        """Note Maintenance's settings: set up whether it is on or off, re-applied once saved.

        Each save is remembered for the window's Undo, as a form's is.
        """
        from omnia.gui.editing.note_maintenance.page import NoteMaintenancePage

        return NoteMaintenancePage(
            self._window._manager.config,
            host,
            on_saved=lambda: self.reapply("note_maintenance"),
            before_write=self.remember("note_maintenance"),
        )

    def remember(self, plugin_id: str) -> Callable[[Mapping[str, Any]], None]:
        """What a page calls before it writes ``plugin_id``'s settings: the window's Undo then
        takes that write back (``undo-config``), as it takes back a form's."""
        window = self._window

        def before_write(values: Mapping[str, Any]) -> None:
            window._undo.remember(window._manager.config, {plugin_id: values})

        return before_write

    def reapply(self, plugin_id: str) -> None:
        """A page saved ``plugin_id``'s settings: apply them, and re-state it in the page."""
        try:
            self._window._manager.reload(plugin_id)
        # Broad at the UI boundary: the reload runs plugin code; what was saved stays saved.
        except Exception:
            logger.exception("settings: re-applying %s failed", plugin_id)
        self._window._push_card_state(plugin_id)

    def cultivation(self, host: FrameHost) -> EmbeddedPage | Declined:
        """Cultivation's page, on or off: off, its settings can still be set up.

        Its card is what the RUNNING feature computes, so the page follows the switch: it is
        drawn anew when the feature is switched on or off (``CultivationPage.follows_feature``).
        """
        plugin = self._window._plugin("cultivation")
        if plugin is None:
            return Declined(follows_feature=True)
        from omnia.gui.progress.cultivation.page import CultivationPage

        return CultivationPage(
            plugin,
            host,
            repo=self._window._manager.config,
            running=self._window._manager.is_active(plugin.id),
        )

    def ai_settings(self, host: FrameHost) -> EmbeddedPage:
        from omnia.gui.intelligence.settings.page import AiSettingsPage

        manager = self._window._manager
        return AiSettingsPage(manager.config, host, components=manager.components)

    def clippers(self, host: FrameHost) -> EmbeddedPage:
        """The Clippers page: installing the clippers, their connection, what each can use."""
        from omnia.gui.shell.clippers import ClippersPage

        manager = self._window._manager
        return ClippersPage(manager.config, host, is_active=manager.is_active)

    def sync(self, host: FrameHost) -> EmbeddedPage:
        from omnia.gui.shell.sync.page import SyncPage

        return SyncPage(self._window._manager.config, host)

    def assistant(self, host: FrameHost) -> EmbeddedPage:
        """The Assistant (ADR-047): its conversation is this window's, so it survives a redraw."""
        from omnia.gui.shell.assistant import AssistantPage, AssistantSession

        window = self._window
        if window._assistant is None:
            window._assistant = AssistantSession(window._manager)
        return AssistantPage(window._assistant, host, repo=window._manager.config)
