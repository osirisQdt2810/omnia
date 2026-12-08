"""The AI settings defaults: Omnia's default model per kind, and the Auto-detect voices."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.gui.intelligence.settings.context import AiSettingsContext

if TYPE_CHECKING:
    from omnia.core.components.config import ConfigRepository

logger = get_logger("ai_settings")


class DefaultsController:
    """The default-model picker, the Auto-detect voice map, and the voice catalog refresh."""

    def __init__(self, ctx: AiSettingsContext) -> None:
        self._ctx = ctx

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "set_default_model": self.on_set_default_model,
            "set_auto_voice": self.on_set_auto_voice,
            "refresh_voices": self.on_refresh_voices,
        }

    def on_set_default_model(self, data: dict[str, Any]) -> dict[str, Any]:
        """Set the central default provider+model for a kind.

        text/image → ``[llm]``, sound → ``[tts]``, stt → ``[stt]``. These central defaults are
        Omnia's default: what every AI feature reaches unless its own pane's Model section
        names another. Persists to providers.toml and returns the refreshed defaults so the
        picker reflects the saved state. ``mode`` is where an endpoint runs the model (written
        beside it, ADR-067), ignored for any other provider. Sound is Provider → Model →
        Voice: its ``voice`` comes beside its model.
        """
        from omnia.core.components.config.models import custom_provider_label
        from omnia.core.intelligence.providers.presets import MODEL_MODES

        kind = str(data.get("kind", "text"))
        provider = str(data.get("provider", "")).strip()
        model = str(data.get("model", ""))
        # Where an endpoint runs the model (ADR-067); none for any other provider. An
        # endpoint's blank mode is written (it clears one stored before); for a cloud API or a
        # builtin engine nothing is, so its section gets no empty ``text_mode``.
        mode: Optional[str] = str(data.get("mode") or "")
        mode = mode if mode in MODEL_MODES else ""
        if not custom_provider_label(provider):
            mode = None
        if not provider:
            return {"defaults": self.payload(self._ctx.repo)}
        try:
            if kind == "sound":
                voice = str(data.get("voice", ""))
                self._ctx.repo.set_active_tts(
                    provider, model=model or None, mode=mode, voice=voice or None
                )
            elif kind == "stt":
                self._ctx.repo.set_active_stt(provider, model=model or None, mode=mode)
            elif kind == "image":
                self._ctx.repo.set_active_llm(
                    provider, image_model=model or None, mode=mode if model else None
                )
            else:
                self._ctx.repo.set_active_llm(
                    provider, text_model=model or None, mode=mode if model else None
                )
        except Exception:  # boundary: a bad write must not crash the dialog
            logger.exception("ai_settings: failed to set default model")
            return {
                "error": t(
                    "Could not update the default model — see logs.",
                    "Không cập nhật được model mặc định — xem log.",
                )
            }
        return {"defaults": self.payload(self._ctx.repo)}

    @staticmethod
    def payload(repo: ConfigRepository) -> dict[str, Any]:
        """The central default (provider, model) per kind for the Account default picker."""
        from omnia.core.intelligence.providers.hub.views.accounts import default_models

        return default_models(
            repo.llm_settings(), repo.tts_settings(), repo.stt_settings()
        )

    def on_set_auto_voice(self, data: dict[str, Any]) -> dict[str, Any]:
        """Set (or clear) one language's global Auto-detect voice; return the refreshed map.

        The ``[tts.auto_voices]`` map is the source of truth for Auto-detect generation: this
        only writes the ``lang → "provider:voice"`` entry (an empty value clears it) and never
        validates it against the catalog — a stale mapping surfaces at generation time.
        """
        lang = str(data.get("lang", "")).strip()
        value = str(data.get("value", ""))
        if not lang:
            return {"auto_voices": dict(self._ctx.repo.tts_settings().auto_voices)}
        try:
            self._ctx.repo.set_auto_voice(lang, value)
        except Exception:  # boundary: a bad write must not crash the dialog
            logger.exception("ai_settings: failed to set auto voice")
            return {
                "error": t(
                    "Could not update the Auto-detect voice — see logs.",
                    "Không cập nhật được giọng tự nhận diện — xem log.",
                )
            }
        return {"auto_voices": dict(self._ctx.repo.tts_settings().auto_voices)}

    def on_refresh_voices(self, _data: dict[str, Any]) -> None:
        """Refresh the voice catalog off-thread (provider-agnostic), cache it, push the options.

        Asked by the page when the Sound tab is first shown (no button asks for it), so it runs
        without a progress window: the voice list itself says it is loading.

        Calls the generic :func:`omnia.core.intelligence.providers.tts.refresh_voices` — each provider decides
        whether it can fetch a live list (only edge_tts does this pass; google_cloud needs auth);
        no concrete provider is named here. Enriches ONLY the dropdown options (the fetched voices
        merged over the curated seed); it never touches the saved ``[tts.auto_voices]`` map.
        Pushed back through ``window.__snVoicesRefreshed`` with the rebuilt ``auto_voice_options``
        AND the refreshed per-provider ``voices`` map, so the Default/row voice pickers (which read
        ``CATALOG.voices``) also reflect the fetched voices.

        The cache write happens in ``on_success`` (the Qt main thread) — the collection-backed
        cache uses ``col.set_config``, which must never be touched from the background worker.
        """

        def fetch() -> dict[str, Any]:
            from omnia.core.intelligence.providers import tts
            from omnia.core.intelligence.providers.hub.views.catalog import (
                catalog_payload,
            )

            voices = {**tts.refresh_voices(), **self._endpoint_voices()}
            payload = catalog_payload(
                voices,
                custom_providers=list(self._ctx.repo.llm_settings().custom_providers()),
            )
            return {
                "voices": voices,  # the raw fetched map, saved on the main thread
                "options": {
                    "auto_voice_options": payload["auto_voice_options"],
                    "voices": payload["voices"],
                },
            }

        def on_success(res: dict[str, Any]) -> None:
            # QueryOp's success callback runs on the Qt main thread, the only safe place to
            # write the collection-backed voice cache.
            self._ctx.voice_cache().save(res["voices"])
            self._push_voices_refreshed(options=res["options"])

        anki_compat.run_in_background(
            fetch,
            on_success=on_success,
            on_failure=lambda exc: self._push_voices_refreshed(
                error=self._ctx.friendly(
                    exc,
                    t(
                        "Could not load the full voice list",
                        "Không tải được danh sách giọng đầy đủ",
                    ),
                )
            ),
        )

    def _endpoint_voices(self) -> dict[str, list[Any]]:
        """Each of the learner's endpoints' voices (its card's Sound model), off-thread.

        Never starts this computer's runtime: a stopped one simply lists none until it runs.
        """
        from omnia.core.intelligence.providers.hub.provider_configs import (
            ProviderConfigs,
        )
        from omnia.core.intelligence.providers.infer import (
            InferClientFactory,
            InferVoiceCatalog,
        )

        repo = self._ctx.repo
        configs = ProviderConfigs(repo)
        catalog = InferVoiceCatalog(InferClientFactory(wake=False))
        found: dict[str, list[Any]] = {}
        for provider in repo.llm_settings().custom_providers():
            voices = catalog.endpoint_voices(
                provider, configs.endpoint_tts_config(provider)
            )
            if voices:
                found[provider] = voices
        return found

    def _push_voices_refreshed(
        self, *, options: Optional[dict[str, Any]] = None, error: str = ""
    ) -> None:
        """Send the refreshed Auto-detect options to ``window.__snVoicesRefreshed``."""
        payload: dict[str, Any] = {"error": error} if error else (options or {})
        self._ctx.eval_js(f"window.__snVoicesRefreshed({json.dumps(payload)});")
