"""The AI settings window's Per feature controller: each AI feature's own provider and model.

Reads the cards (:func:`~omnia.core.providers.views.accounts.feature_preset_cards`) and stores one
choice at a time through :meth:`~omnia.core.config.repository.ConfigRepository.set_ai_choice`
(ADR-034). Config only, no network, so every op answers synchronously on the main thread. A
feature's guide is read in the settings window, on that feature's pane (decision item 15);
where this page is a window of its own, the guide opens in one, deferred off the bridge
callback like every window opened from a page. Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Callable
from types import SimpleNamespace
from typing import Any, Optional

from omnia.core.ai_presets import AIChoice, AIConsumer
from omnia.core.assistant import CONSUMER as ASSISTANT_CONSUMER
from omnia.core.i18n import t
from omnia.core.logging import get_logger
from omnia.core.registry import get_registered
from omnia.gui.ai_settings.context import AiSettingsContext
from omnia.gui.guides.windows import GuideWindows
from omnia.gui.settings.page import ASSISTANT

logger = get_logger("ai_settings")


class FeaturePresetController:
    """Per feature ops: the cards, one choice saved, a feature's guide opened.

    Args:
        ctx: The window's shared context.
        show_guide: Puts a feature's guide on screen in the settings window, by plugin id;
            without one, the guide opens in a window of its own.
        open_pane: Puts another pane on screen with a script for its page: the Assistant's
            card opens the Assistant's guide in the Assistant's own reader (it has no feature
            pane). Without one, its guide opens in a window of its own too.
    """

    def __init__(
        self,
        ctx: AiSettingsContext,
        *,
        show_guide: Optional[Callable[[str], None]] = None,
        open_pane: Optional[Callable[[str, str], None]] = None,
    ) -> None:
        self._ctx = ctx
        self._show_guide = show_guide
        self._open_pane = open_pane
        # Built on first use: the repository is only read once an op runs.
        self._guides: Optional[GuideWindows] = None

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "presets_data": self.on_presets_data,
            "set_preset": self.on_set_preset,
            "open_feature_guide": self.on_open_feature_guide,
        }

    def on_presets_data(self, _data: dict[str, Any]) -> dict[str, Any]:
        """The Per feature cards.

        Each card's ``guide`` becomes whether that guide ships, which is what decides the
        Details button. The provider lists their pickers offer come with the catalog.
        """
        from omnia.core.providers.views.accounts import feature_preset_cards

        cards = feature_preset_cards(self._ctx.repo)
        for card in cards:
            card["guide"] = self._guide_ships(str(card["guide"]))
        return {"features": cards}

    def on_set_preset(self, data: dict[str, Any]) -> dict[str, Any]:
        """Store one feature's choice for one kind and answer with the refreshed cards.

        A model belongs to the provider it was picked for, so with Omnia's default provider
        (a blank one) no model is kept. A provider must be one the kind can use on this
        computer — a payload is input like any other, and a name nothing can build would only
        fail later, at generation time. A feature or kind the page should not have offered is
        refused by the repository. Either way the answer is a message, never a crash.
        """
        plugin_id = str(data.get("plugin") or "")
        kind = str(data.get("kind") or "")
        provider = str(data.get("provider") or "").strip()
        model = str(data.get("model") or "").strip() if provider else ""
        if provider and provider not in self._provider_names(kind):
            return {
                **self.on_presets_data({}),
                "error": t(
                    "“{provider}” is not a provider this computer can use for that.",
                    "“{provider}” không phải nhà cung cấp mà máy tính này dùng được cho việc "
                    "đó.",
                    provider=provider,
                ),
            }
        try:
            self._ctx.repo.set_ai_choice(plugin_id, kind, AIChoice(provider, model))
        # Boundary: a refused or failed write must not crash the window.
        except Exception:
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

    def _provider_names(self, kind: str) -> set[str]:
        """Every provider a ``kind`` row may name on this computer.

        The speech engines for ``stt``; otherwise every registered LLM provider plus the
        endpoints the learner added here.
        """
        if kind == "stt":
            from omnia.core.providers.stt import available_stt_providers

            return set(available_stt_providers())
        from omnia.core.providers.llm import available_llm_providers

        return {
            *available_llm_providers(),
            *self._ctx.repo.llm_settings().custom_providers(),
        }

    def on_open_feature_guide(self, data: dict[str, Any]) -> None:
        """Show a feature's guide (its card's Details button).

        In the settings window, on the feature's own pane. Where this page is a window of its
        own, in a guide window, deferred off the bridge.
        """
        consumer = AIConsumer.find(str(data.get("id") or ""))
        if consumer is not None and consumer.guide:
            self._open_consumer_guide(consumer)
            return
        plugin_cls = get_registered().get(str(data.get("id") or ""))
        if plugin_cls is None:
            return
        if self._show_guide is not None:
            self._show_guide(plugin_cls.id)
            return
        from aqt.qt import QTimer

        # A child of this window, so it closes with it.
        QTimer.singleShot(
            0,
            lambda cls=plugin_cls: self._guide_windows().show(
                cls, self._ctx.parent_widget()
            ),
        )

    def _open_consumer_guide(self, consumer: AIConsumer) -> None:
        """One of Omnia's own AI consumers' guide (the Assistant's: ADR-048).

        In the settings window, in the Assistant's pane, whose reader draws it; where this page
        is a window of its own, in a guide window like a feature's.
        """
        if self._open_pane is not None and consumer.id == ASSISTANT_CONSUMER:
            self._open_pane(
                ASSISTANT.id,
                "window.omniaAssistant && window.omniaAssistant.openGuide();",
            )
            return
        from aqt.qt import QTimer

        # Only what the guide window reads: its id, its name, its guide and a usage line.
        owner = SimpleNamespace(
            id=consumer.id, name=consumer.name, guide=consumer.guide, usage=""
        )
        QTimer.singleShot(
            0,
            lambda: self._guide_windows().show(
                owner,  # type: ignore[arg-type]
                self._ctx.parent_widget(),
            ),
        )

    def _guide_ships(self, slug: str) -> bool:
        return bool(slug) and self._guide_windows().catalog.has(slug)

    def _guide_windows(self) -> GuideWindows:
        if self._guides is None:
            self._guides = GuideWindows()
        return self._guides
