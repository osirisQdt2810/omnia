"""The AI settings page: provider choice, keys, usage, the playground and native runtimes.

What used to be the AI settings window's whole body: it builds the shared
:class:`~omnia.gui.intelligence.settings.context.AiSettingsContext` and the controllers (provider
defaults and keys, native runtimes, the omnia-infer runtime row, ADR-049, its model list, an
endpoint card's model rows and their modes, and the speech-recognition playground), draws the
page, and names the ops it answers. A feature's own model is chosen in its own pane, not here. Everything that
decides anything lives in the controllers and in ``html.py``. Drawn in the AI category's
settings pane of the settings window (``gui/shell/kit/embedded``), and by
:class:`~omnia.gui.intelligence.settings.dialog.AiSettingsDialog` for a caller that still opens it as a
window. Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from aqt.theme import theme_manager

from omnia import active_voice_cache
from omnia.core.components.logs import get_logger
from omnia.core.system.native_runtimes.venvs import default_manager
from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs
from omnia.gui.intelligence.settings.context import AiSettingsContext
from omnia.gui.intelligence.settings.controllers import (
    AccountController,
    DefaultsController,
    EndpointController,
    EndpointSetupController,
    ModelLibraryController,
    NativeRuntimeController,
    OmniaInferController,
    SpeechTestController,
)
from omnia.gui.intelligence.settings.document import build_ai_settings_html
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp

if TYPE_CHECKING:
    from omnia.core.components.config import ConfigRepository

logger = get_logger("ai_settings")


class AiSettingsPage(EmbeddedPage):
    """The shared AI settings, opened on one of its subtabs.

    Args:
        repo: The provider/secrets config repository.
        host: Where the page is drawn: its pushes and the widget its native dialogs sit on.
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
        self._defaults = DefaultsController(self._ctx)
        self._endpoints = EndpointController(self._ctx)
        self._native = NativeRuntimeController(self._ctx)
        self._omnia_infer = OmniaInferController(self._ctx)
        self._model_library = ModelLibraryController(self._ctx)
        self._endpoint_setup = EndpointSetupController(self._ctx)
        self._speech = SpeechTestController(self._ctx)
        self._tab = tab

    def ops(self) -> Mapping[str, PageOp]:
        """The ops of the eight controllers."""
        return {
            **self._account.ops(),
            **self._defaults.ops(),
            **self._endpoints.ops(),
            **self._native.ops(),
            **self._omnia_infer.ops(),
            **self._model_library.ops(),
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
        return build_ai_settings_html(
            dark=theme_manager.night_mode,
            catalog=CatalogInputs.read(self._ctx).catalog(
                self._ctx.cached_fetched_voices()
            ),
            tab=self._tab,
            account=initial,
        )
