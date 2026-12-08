"""``EndpointCard``: an endpoint card in 🔑 Keys as both install controllers read it.

A download and a removal start from the same card and fail on the same server, so the endpoint
they call and the way a failure reads on the card are one rule, kept here rather than in either
controller.

Only loaded inside Anki.
"""

from __future__ import annotations

from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import message_of, t
from omnia.gui.intelligence.settings.context import AiSettingsContext

logger = get_logger("ai_settings")


class EndpointCard:
    """The card-level reading a download and a removal share.

    Args:
        ctx: The shared AI settings context (the repository, the friendly failure words).
    """

    def __init__(self, ctx: AiSettingsContext) -> None:
        self._ctx = ctx

    def config_of(self, provider: str, data: dict[str, Any]) -> dict[str, str]:
        """The endpoint as ``InferAdmin`` takes it: what the card holds now (saved or not),
        else what is saved; the admin key over the API key."""
        sub = self._ctx.repo.llm_settings().subsection(provider)
        base_url = str(data.get("base_url") or getattr(sub, "base_url", "") or "")
        admin = str(data.get("admin_token") or getattr(sub, "admin_token", "") or "")
        api_key = str(data.get("api_key") or getattr(sub, "api_key", "") or "")
        return {"base_url": base_url, "api_key": admin or api_key}

    def failure_of(self, exc: Exception) -> dict[str, Any]:
        """A failure as the card shows it: a refusal in Omnia's words, else the reason."""
        from omnia.core.intelligence.providers.infer import (
            InferRefusedError,
            ServerTooOldError,
        )

        if isinstance(exc, InferRefusedError):
            logger.info("ai_settings: the server refused [%s]: %s", exc.code, exc)
            return {"error": message_of(exc), "error_code": exc.code}
        if isinstance(exc, ServerTooOldError):
            return {"error": message_of(exc), "too_old": True}
        if not isinstance(exc, ProviderError):
            logger.exception("ai_settings: the endpoint call failed", exc_info=exc)
        return {
            "error": self._ctx.friendly(
                exc, t("Could not reach the server", "Không kết nối được server")
            )
        }
