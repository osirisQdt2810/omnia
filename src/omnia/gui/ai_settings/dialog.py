"""The AI settings window: provider choice, keys, usage, the playground and native runtimes.

A thin :class:`~omnia.gui.web_dialog.WebDialog` shell. It builds the shared
:class:`~omnia.gui.ai_settings.context.AiSettingsContext` and the two controllers, and hands the
page their ``ops()``; everything that decides anything lives in the controllers and in
``html.py``. Not a FeaturePlugin: it is reached from the AI category of the settings page and
from Smart Notes, and it works whichever AI features are switched on. Only loaded inside Anki.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from aqt.theme import theme_manager

from omnia import active_voice_cache
from omnia.core.logging import get_logger
from omnia.core.runtime.native_runtime import default_manager
from omnia.gui.ai_settings.catalog_inputs import CatalogInputs
from omnia.gui.ai_settings.context import AiSettingsContext
from omnia.gui.ai_settings.controllers import AccountController, NativeRuntimeController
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
        account = AccountController(self._ctx)
        native = NativeRuntimeController(self._ctx)
        try:
            # Baked so the first paint needs no bridge round trip. Read-only and synchronous
            # (config + the usage snapshot, no network).
            initial: dict[str, Any] | None = account.on_account_data({})
        except (
            Exception
        ):  # boundary: the page can still ask for it once the bridge is up
            logger.exception("ai_settings: could not read the usage tables to bake")
            initial = None
        super().__init__(
            parent,
            title="Omnia — AI settings",
            html=build_ai_settings_html(
                dark=theme_manager.night_mode,
                catalog=CatalogInputs.read(self._ctx).catalog(
                    self._ctx.cached_fetched_voices()
                ),
                tab=tab,
                account=initial,
            ),
            handlers={**account.ops(), **native.ops()},
            width=820,
            height=640,
        )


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
