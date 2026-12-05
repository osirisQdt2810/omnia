"""The AI settings page: provider choice, keys, usage, the playground and native runtimes.

What used to be the AI settings window's whole body: it builds the shared
:class:`~omnia.gui.ai_settings.context.AiSettingsContext` and the six controllers (Per feature,
ADR-034, the omnia-infer runtime row, ADR-049, an endpoint card's Models & mode, and the
speech-recognition playground beside the first two), draws the page, and names the ops it answers. Everything that
decides anything lives in the controllers and in ``html.py``. Drawn in the AI category's
settings pane of the settings window (``gui/embedded``), and by
:class:`~omnia.gui.ai_settings.dialog.AiSettingsDialog` for a caller that still opens it as a
window. Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from aqt.theme import theme_manager

from omnia import active_voice_cache
from omnia.core.logging import get_logger
from omnia.core.runtime.native_runtime import default_manager
from omnia.gui.ai_settings.catalog_inputs import CatalogInputs
from omnia.gui.ai_settings.context import AiSettingsContext
from omnia.gui.ai_settings.controllers import (
    AccountController,
    EndpointSetupController,
    FeaturePresetController,
    NativeRuntimeController,
    OmniaInferController,
    SpeechTestController,
)
from omnia.gui.ai_settings.html import build_ai_settings_html
from omnia.gui.embedded import EmbeddedPage, FrameHost, PageOp

if TYPE_CHECKING:
    from omnia.core.config import ConfigRepository

logger = get_logger("ai_settings")


class AiSettingsPage(EmbeddedPage):
    """The shared AI settings, opened on one of its subtabs.

    Args:
        repo: The provider/secrets config repository.
        host: Where the page is drawn: its pushes, the widget its native dialogs sit on, and
            where a feature's guide is read.
        tab: The subtab to open on (``html.TABS``); anything else opens Text.
    """

    def __init__(
        self, repo: ConfigRepository, host: FrameHost, *, tab: str = ""
    ) -> None:
        # eval_js / parent_widget resolve at call time: a window shell builds this before its
        # webview exists, and they are only called long after (see AiSettingsContext).
        self._ctx = AiSettingsContext(
            eval_js=host.eval_js,
            parent_widget=host.parent_widget,
            repo=repo,
            native_manager=default_manager(),
            voice_cache=active_voice_cache(),
        )
        self._account = AccountController(self._ctx)
        # A Per feature card's Details: the feature's guide, in the settings window (the
        # Assistant's, in the Assistant's pane).
        self._presets = FeaturePresetController(
            self._ctx, show_guide=host.show_guide, open_pane=host.open_pane
        )
        self._native = NativeRuntimeController(self._ctx)
        self._omnia_infer = OmniaInferController(self._ctx)
        self._endpoint_setup = EndpointSetupController(self._ctx)
        self._speech = SpeechTestController(self._ctx)
        self._tab = tab

    def ops(self) -> Mapping[str, PageOp]:
        """The ops of the five controllers."""
        return {
            **self._account.ops(),
            **self._native.ops(),
            **self._presets.ops(),
            **self._omnia_infer.ops(),
            **self._endpoint_setup.ops(),
            **self._speech.ops(),
        }

    def close(self) -> None:
        """The page is let go: the playground stops recording and deletes its take."""
        self._speech.close()

    def html(self) -> str:
        """The whole page, in Omnia's current language, on the subtab it was opened on."""
        try:
            # Baked so the first paint needs no bridge round trip. Read-only and synchronous
            # (config + the usage snapshot, no network).
            initial: dict[str, Any] | None = self._account.on_account_data({})
        # Boundary: the page can still ask for it once the bridge is up.
        except Exception:
            logger.exception("ai_settings: could not read the usage tables to bake")
            initial = None
        try:
            presets: dict[str, Any] | None = self._presets.on_presets_data({})
        # Boundary: the page can still ask for them, as for the tables.
        except Exception:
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
