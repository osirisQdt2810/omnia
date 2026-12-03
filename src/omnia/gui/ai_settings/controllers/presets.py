"""The AI settings window's Per feature controller: each AI feature's own provider and model.

Reads the cards (:func:`~omnia.core.providers.accounts.feature_preset_cards`) and stores one
choice at a time through :meth:`~omnia.core.config.repository.ConfigRepository.set_ai_choice`
(ADR-034). Config only, no network, so every op answers synchronously on the main thread. A
feature's guide opens in a window of its own, deferred off the bridge callback like every
window opened from a page. Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.ai_presets import AIChoice
from omnia.core.i18n import t
from omnia.core.logging import get_logger
from omnia.core.registry import get_registered
from omnia.gui.ai_settings.context import AiSettingsContext

if TYPE_CHECKING:
    from omnia.core.plugin import FeaturePlugin
    from omnia.gui.guides.catalog import GuideCatalog

logger = get_logger("ai_settings")


class FeaturePresetController:
    """Per feature ops: the cards, one choice saved, a feature's guide opened."""

    def __init__(self, ctx: AiSettingsContext) -> None:
        self._ctx = ctx
        self._catalog: Optional[GuideCatalog] = None
        # One guide window per feature: a second Details click raises the open one.
        self._guides: dict[str, Any] = {}

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "presets_data": self.on_presets_data,
            "set_preset": self.on_set_preset,
            "open_feature_guide": self.on_open_feature_guide,
        }

    def on_presets_data(self, _data: dict[str, Any]) -> dict[str, Any]:
        """The Per feature cards, and the speech-to-text choices their pickers share.

        Each card's ``guide`` becomes whether that guide ships, which is what decides the
        Details button.
        """
        from omnia.core.providers.accounts import feature_preset_cards, stt_options

        cards = feature_preset_cards(self._ctx.repo)
        for card in cards:
            card["guide"] = self._guide_ships(str(card["guide"]))
        return {"features": cards, "stt": stt_options()}

    def on_set_preset(self, data: dict[str, Any]) -> dict[str, Any]:
        """Store one feature's choice for one kind and answer with the refreshed cards.

        A model belongs to the provider it was picked for, so with Omnia's default provider
        (a blank one) no model is kept. A feature or kind the page should not have offered is
        refused by the repository and answered with a message, never a crash.
        """
        plugin_id = str(data.get("plugin", ""))
        kind = str(data.get("kind", ""))
        provider = str(data.get("provider", "")).strip()
        model = str(data.get("model", "")).strip() if provider else ""
        try:
            self._ctx.repo.set_ai_choice(plugin_id, kind, AIChoice(provider, model))
        except (
            Exception
        ):  # boundary: a refused or failed write must not crash the window
            logger.exception(
                "ai_settings: could not save the %s choice of %s", kind, plugin_id
            )
            return {
                **self.on_presets_data({}),
                "error": t(
                    "Could not save that choice — see logs.",
                    "Không lưu được lựa chọn đó — xem log.",
                ),
            }
        return self.on_presets_data({})

    def on_open_feature_guide(self, data: dict[str, Any]) -> None:
        """Open a feature's guide (its card's Details button), deferred off the bridge."""
        plugin_cls = get_registered().get(str(data.get("id", "")))
        if plugin_cls is None:
            return
        from aqt.qt import QTimer

        QTimer.singleShot(0, lambda cls=plugin_cls: self._open_guide(cls))

    def _open_guide(self, plugin_cls: type[FeaturePlugin]) -> None:
        shown = self._guides.get(plugin_cls.id)
        if shown is not None:
            shown.raise_()
            shown.activateWindow()
            return
        from omnia.gui.guides.dialog import open_plugin_guide

        # An instance, as the guide window expects: a plugin's constructor only sets up its
        # own state (the manager builds every one at startup), and the window reads only its
        # class attributes — id, name, guide and usage.
        window = open_plugin_guide(
            plugin_cls(),
            self._ctx.repo,
            self._ctx.parent_widget(),
            catalog=self._guide_catalog(),
        )
        if window is not None:
            self._guides[plugin_cls.id] = window
            window.finished.connect(
                lambda _result, pid=plugin_cls.id: self._guides.pop(pid, None)
            )

    def _guide_ships(self, slug: str) -> bool:
        return bool(slug) and self._guide_catalog().for_plugin(slug) is not None

    def _guide_catalog(self) -> GuideCatalog:
        if self._catalog is None:
            from omnia.gui.guides.catalog import GuideCatalog

            self._catalog = GuideCatalog(GuideCatalog.default_root())
        return self._catalog
