"""The AI settings window: provider choice, keys, usage, the playground and native runtimes.

A thin :class:`~omnia.gui.web_dialog.WebDialog` shell. It builds the shared
:class:`~omnia.gui.ai_settings.context.AiSettingsContext` and the three controllers (the third
being Per feature, ADR-034), and hands the page their ``ops()``; everything that decides anything lives in the controllers and in
``html.py``. Not a FeaturePlugin: it is reached from the AI category of the settings page and
from Smart Notes, and it works whichever AI features are switched on. Only loaded inside Anki.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from aqt.theme import theme_manager

from omnia import active_voice_cache
from omnia.core.i18n import t
from omnia.core.logging import get_logger
from omnia.core.runtime.native_runtime import default_manager
from omnia.gui.ai_settings.catalog_inputs import CatalogInputs
from omnia.gui.ai_settings.context import AiSettingsContext
from omnia.gui.ai_settings.controllers import (
    AccountController,
    FeaturePresetController,
    NativeRuntimeController,
)
from omnia.gui.ai_settings.html import build_ai_settings_html
from omnia.gui.web_dialog import WebDialog

if TYPE_CHECKING:
    from omnia.core.config import ConfigRepository

logger = get_logger("ai_settings")


class AiSettingsDialog(WebDialog):
    """The shared AI settings window, opened on one of its subtabs."""

    def __init__(
        self, repo: ConfigRepository, parent: Any = None, *, tab: str = ""
    ) -> None:
        # Built BEFORE super().__init__ because the handler map is the controllers' ops();
        # eval_js / parent_widget resolve at call time, once the webview exists (see
        # SmartNotesDialog for the same arrangement).
        self._ctx = AiSettingsContext(
            eval_js=lambda js: self.eval_js(js),
            parent_widget=lambda: self,
            repo=repo,
            native_manager=default_manager(),
            voice_cache=active_voice_cache(),
        )
        self._account = AccountController(self._ctx)
        # A guide opened from a Per feature card may switch Omnia's language: redraw then.
        self._presets = FeaturePresetController(
            self._ctx, on_language=lambda: self.relanguage()
        )
        self._tab = tab
        native = NativeRuntimeController(self._ctx)
        super().__init__(
            parent,
            title=_window_title(),
            html=self._render(),
            handlers={**self._account.ops(), **native.ops(), **self._presets.ops()},
            width=820,
            height=640,
        )

    def _render(self) -> str:
        """The whole page, in Omnia's current language, on the subtab it was opened on."""
        try:
            # Baked so the first paint needs no bridge round trip. Read-only and synchronous
            # (config + the usage snapshot, no network).
            initial: dict[str, Any] | None = self._account.on_account_data({})
        except (
            Exception
        ):  # boundary: the page can still ask for it once the bridge is up
            logger.exception("ai_settings: could not read the usage tables to bake")
            initial = None
        try:
            presets: dict[str, Any] | None = self._presets.on_presets_data({})
        except (
            Exception
        ):  # boundary: the page can still ask for them, as for the tables
            logger.exception(
                "ai_settings: could not read the per-feature choices to bake"
            )
            presets = None
        return build_ai_settings_html(
            dark=theme_manager.night_mode,
            catalog=CatalogInputs.read(self._ctx).catalog(
                self._ctx.cached_fetched_voices()
            ),
            tab=self._tab,
            account=initial,
            presets=presets,
        )

    def relanguage(self) -> None:
        """Redraw the window in Omnia's current language (the settings page's EN | VI switch).

        A fresh render rather than a patch: every word on the page is baked when it is built.
        """
        # Modal today, so a switch cannot reach it while open; kept for when it becomes non-modal.
        self.setWindowTitle(_window_title())
        self.set_html(self._render())


def _window_title() -> str:
    return t("Omnia — AI settings", "Omnia — Cài đặt AI")


def open_ai_settings(
    repo: ConfigRepository, parent: Any = None, *, tab: str = ""
) -> None:
    """Open the window modally on ``tab``; returns once it is closed.

    Modal, like the Sync panel, so a caller can refresh what the window may have changed (an
    endpoint added, a default picked) the moment it returns. A caller inside a webview bridge
    callback must defer this call with a 0ms timer: a webview dialog opened synchronously from
    there loads but never composites, which reads as a blank window.
    """
    AiSettingsDialog(repo, parent, tab=tab).exec()
