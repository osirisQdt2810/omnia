"""The learner's own endpoints in AI settings: added, removed, their models and their server."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.endpoints import EndpointModelLister
from omnia.core.language.i18n import message_of, t
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.shutdown import SHUTDOWN
from omnia.gui.intelligence.settings.context import (
    AiSettingsContext,
    save_failed_message,
)
from omnia.gui.intelligence.settings.controllers.defaults import DefaultsController

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer import InferAdmin
    from omnia.core.intelligence.providers.infer.client import ServerSettings
    from omnia.core.system.network.transport import HttpClient

logger = get_logger("ai_settings")
#: The kinds a card has a model row for.
_LISTED = ("text", "image", "stt", "tts", "embeddings", "ocr", "vad")

#: The longest idle timeout omnia-infer takes (a day), in minutes.
_MAX_IDLE_MINUTES = 1440


class EndpointController:
    """Keys-tab endpoint ops: add/remove, list an endpoint's models, its server settings, Stop GPU."""

    def __init__(self, ctx: AiSettingsContext) -> None:
        self._ctx = ctx

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "add_endpoint": self.on_add_endpoint,
            "remove_endpoint": self.on_remove_endpoint,
            "list_endpoint_models": self.on_list_endpoint_models,
            "endpoint_server_settings": self.on_endpoint_server_settings,
            "endpoint_stop_gpu": self.on_endpoint_stop_gpu,
        }

    def on_add_endpoint(self, data: dict[str, Any]) -> dict[str, Any]:
        """Create one of the user's own endpoints and hand back the refreshed card list.

        The cards come back in the SAME reply rather than the page refetching them, so the new
        card is on screen as part of the click that made it. A second round trip is a window in
        which the page and the config disagree about what exists.
        """

        try:
            provider = self._ctx.repo.add_custom_provider(
                "llm", str(data.get("label", ""))
            )
        except ValueError as exc:
            # The user's own mistake — a blank or duplicate name — said back plainly.
            return {"error": message_of(exc)}
        except Exception:  # boundary: a bad write must not take the dialog down
            logger.exception("ai_settings: failed to add an endpoint")
            return {"error": save_failed_message()}
        return {"ok": True, "provider": provider, **self._endpoints_payload()}

    def on_remove_endpoint(self, data: dict[str, Any]) -> dict[str, Any]:
        """Delete one of the user's endpoints, its stored secrets included."""

        provider = str(data.get("provider", ""))
        try:
            self._ctx.repo.remove_custom_provider("llm", provider)
        except ValueError as exc:
            return {"error": message_of(exc)}
        except Exception:  # boundary: as above
            logger.exception("ai_settings: failed to remove %s", provider)
            return {
                "error": t("Could not remove — see logs.", "Không gỡ được — xem log.")
            }
        return {"ok": True, **self._endpoints_payload()}

    def _endpoints_payload(self) -> dict[str, Any]:
        """Everything on screen that adding or removing an endpoint invalidates.

        Three things, in the same reply as the click that changed them, because a second round
        trip is a window in which the page and the config disagree about what exists:

        * the Keys cards, so the endpoint appears or goes;
        * the LLM provider list and the model ids per provider, baked into the catalog when the
          dialog opened — rebuilt through the same reader the bake uses, so the two cannot
          derive a different answer. A removed
          endpoint stayed in the Account default picker, and choosing a model for it wrote a
          section back — so an endpoint whose key had already been shredded reappeared in Keys
          with no URL and no key. A new one, conversely, could not be picked as a default until
          the dialog was reopened;
        * the central defaults, since removing the active endpoint resets the domain's provider
          and the panel would otherwise go on showing the one that is gone.
        """
        from omnia.core.intelligence.providers.hub.views.accounts import key_cards
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        return {
            "providers": key_cards(self._ctx.repo.llm_settings()),
            "defaults": DefaultsController.payload(self._ctx.repo),
            **CatalogInputs.read(self._ctx).endpoint_catalog(),
        }

    def on_list_endpoint_models(self, data: dict[str, Any]) -> None:
        """Ask an OpenAI-compatible endpoint which models it serves (off-thread; pushed back).

        So the Text / Image model boxes offer what the server actually has instead of asking
        the user to type an id they would have to look up. Uses what is IN the card — a URL
        and key typed a moment ago, not yet saved — falling back to the saved values, so the
        list can be checked before pressing Save. Pushed via ``window.__snEndpointModels``.
        """
        provider = str(data.get("provider", ""))
        base_url, api_key, missing = self._endpoint_address(provider, data)
        if missing:
            self._push_endpoint_models(provider, error=missing)
            return

        auto = bool(data.get("auto"))

        def fetch() -> tuple[list[Any], str]:
            from omnia.core.intelligence.providers.errors import ProviderError
            from omnia.core.intelligence.providers.llm.openai_compatible import (
                OpenAICompatibleProvider,
            )
            from omnia.core.intelligence.providers.openai_family import with_api_path

            http = self._endpoint_http(auto)

            def listing(url: str) -> list[Any]:
                return OpenAICompatibleProvider(
                    api_key=api_key, base_url=url, http=http
                ).list_models()

            with SHUTDOWN.scope() as stop:
                try:
                    return listing(base_url), ""
                except ProviderError as exc:
                    # "HTTP 404 from https://host/models" does not tell anyone that the API is
                    # one level down. Try that once; on success, hand the page the corrected
                    # address to put in the box, so the fix is visible and saved rather than
                    # guessed again. Not while the profile closes: Anki waits for this op.
                    corrected = with_api_path(base_url)
                    if exc.status_code != 404 or not corrected or stop.cancelled:
                        raise
                    try:
                        return listing(corrected), corrected
                    except ProviderError:
                        raise exc from None  # the address the user typed is the one to explain

        anki_compat.run_in_background(
            fetch,
            on_success=lambda result: self._push_endpoint_models(
                provider, models=result[0], base_url=result[1]
            ),
            on_failure=lambda exc: self._push_endpoint_models(
                provider,
                error=self._ctx.friendly(
                    exc, t("Could not list models", "Không lấy được danh sách model")
                ),
            ),
            label=t(
                "Omnia: listing the endpoint's models…",
                "Omnia: đang lấy danh sách model của endpoint…",
            ),
            # Network only: off the single collection thread every review and sync queues on.
            uses_collection=False,
        )

    def _endpoint_address(
        self, provider: str, data: dict[str, Any]
    ) -> tuple[str, str, str]:
        """``(base_url, api_key, missing)`` for an endpoint card's op.

        What is IN the card wins — a URL and key typed a moment ago, not yet saved — and the
        saved subsection fills what is blank. ``missing`` is the plain sentence to show when
        either is still empty, else ``""``.
        """
        sub = self._ctx.repo.llm_settings().subsection(provider)
        base_url = str(
            data.get("base_url") or getattr(sub, "base_url", "") or ""
        ).strip()
        api_key = str(data.get("api_key") or getattr(sub, "api_key", "") or "").strip()
        if not base_url:
            return (
                base_url,
                api_key,
                t("Fill in the Base URL first.", "Hãy điền Base URL trước."),
            )
        if not api_key:
            return (
                base_url,
                api_key,
                t(
                    "Fill in the API key (any text, if your server needs none).",
                    "Hãy điền API key (gõ gì cũng được nếu server của bạn không cần).",
                ),
            )
        return base_url, api_key, ""

    @staticmethod
    def _endpoint_http(auto: bool) -> HttpClient:
        """The HTTP client for an endpoint card's request (built off-thread, in the op).

        An automatic load (the card just rendered) gives up in seconds and does not retry:
        opening a tab must never wait out a dead tunnel. A click is patient, because the user
        asked and the server may be waking up.
        """
        from omnia.core.system.network.transport import RetryPolicy, UrllibHttpClient

        if auto:
            return UrllibHttpClient(timeout=8, retry=RetryPolicy(max_attempts=1))
        return UrllibHttpClient(timeout=30, retry=RetryPolicy(max_attempts=2))

    def on_endpoint_server_settings(self, data: dict[str, Any]) -> None:
        """Read the server's idle timeout, or set it when ``minutes`` is given (off-thread).

        For an omnia-infer, which stops a model after it sits idle (``/admin/settings``). Read
        automatically when the card renders; set by its Apply button. Pushed via
        ``window.__snEndpointServer`` — the settings (with ``saved`` after a set),
        ``{unsupported}`` for a server that is not an omnia-infer, or ``{error}``.
        """
        provider = str(data.get("provider", ""))
        minutes: Optional[int] = None
        if "minutes" in data:
            try:
                minutes = int(str(data["minutes"]).strip())
            except ValueError:
                minutes = 0
            if not 1 <= minutes <= _MAX_IDLE_MINUTES:
                self._push_endpoint_server(
                    provider,
                    {
                        "error": t(
                            "Enter the minutes as a whole number from 1 to 1440.",
                            "Hãy nhập số phút là một số nguyên từ 1 đến 1440.",
                        )
                    },
                )
                return

        # The GPU's own timeout (ADR-067): what the card's GPU row is about. Default to
        # "gpu" rather than requiring the caller to say so: the automatic read ({auto: true})
        # and the refresh send no "device" at all, so reading the global minutes back there
        # (while Apply, which does send it, writes the per-device one) made the value the
        # learner just set look like it reverted the moment the window reopened. "all" is
        # the one explicit way to mean the whole server, not any particular device.
        device = "" if data.get("device") == "all" else "gpu"

        def apply(admin: InferAdmin, config: dict[str, str]) -> dict[str, Any]:
            if minutes is None:
                return self._idle_payload(admin.settings(config), device)
            saved = admin.set_idle_timeout(config, minutes, device)
            return {**self._idle_payload(saved, device), "saved": True}

        self._run_server_control(
            provider,
            data,
            apply,
            failed=(
                t(
                    "Could not read the server's settings",
                    "Không đọc được cài đặt của server",
                )
                if minutes is None
                else t(
                    "Could not change the idle timeout",
                    "Không đổi được thời gian chờ",
                )
            ),
            label=t(
                "Omnia: asking the endpoint for its settings…",
                "Omnia: đang hỏi cài đặt của endpoint…",
            ),
        )

    @staticmethod
    def _idle_payload(settings: ServerSettings, device: str) -> dict[str, Any]:
        """The idle timeout the card shows: ``device``'s own when the server keeps one."""
        idle = settings.idle
        minutes = idle.by_device.get(device, idle.minutes) if device else idle.minutes
        return {"idle_timeout_minutes": minutes}

    def on_endpoint_stop_gpu(self, data: dict[str, Any]) -> None:
        """Stop the server's running models now, freeing its GPU (off-thread; pushed back).

        ``device: "gpu"`` stops only the models on the GPU (a speech model on the CPU keeps
        serving); without it, every model stops.
        """
        device = "gpu" if data.get("device") == "gpu" else ""

        def stop(admin: InferAdmin, config: dict[str, str]) -> dict[str, Any]:
            admin.stop(config, device)
            return {"stopped": True}

        self._run_server_control(
            str(data.get("provider", "")),
            data,
            stop,
            failed=t(
                "Could not stop the server's models",
                "Không dừng được các model của server",
            ),
            label=t(
                "Omnia: stopping the endpoint's models…",
                "Omnia: đang dừng các model của endpoint…",
            ),
        )

    def _run_server_control(
        self,
        provider: str,
        data: dict[str, Any],
        action: Callable[[InferAdmin, dict[str, str]], dict[str, Any]],
        *,
        failed: str,
        label: str,
    ) -> None:
        """Run ``action(InferAdmin, config)`` off the collection thread and push its payload.

        A server that is not an omnia-infer is ``{unsupported: true}``, not a failure; an
        omnia-infer older than 0.7 says so. Never logs the address or key: both belong to the
        user's own server.
        """
        base_url, api_key, missing = self._endpoint_address(provider, data)
        if missing:
            self._push_endpoint_server(provider, {"error": missing})
            return
        auto = bool(data.get("auto"))
        config = {"base_url": base_url, "api_key": api_key}

        def work() -> dict[str, Any]:
            from omnia.core.intelligence.providers.infer import InferAdmin

            # Never wakes this computer's runtime: reading a card must not start it.
            admin = InferAdmin.for_endpoint(
                self._ctx.repo, http=self._endpoint_http(auto)
            )
            return action(admin, config)

        def on_failure(exc: Exception) -> None:
            from omnia.core.intelligence.providers.infer import (
                NotInferServerError,
                ServerTooOldError,
            )

            if isinstance(exc, NotInferServerError):
                self._push_endpoint_server(provider, {"unsupported": True})
            elif isinstance(exc, ServerTooOldError):
                self._push_endpoint_server(provider, {"error": message_of(exc)})
            else:
                self._push_endpoint_server(
                    provider, {"error": self._ctx.friendly(exc, failed)}
                )

        anki_compat.run_in_background(
            work,
            on_success=lambda payload: self._push_endpoint_server(provider, payload),
            on_failure=on_failure,
            label=label,
            # Network only: off the single collection thread every review and sync queues on.
            uses_collection=False,
        )

    def _push_endpoint_server(self, provider: str, payload: dict[str, Any]) -> None:
        """Send a remote-control result to the endpoint's Keys card."""
        self._ctx.eval_js(
            f"window.__snEndpointServer({json.dumps(provider)}, {json.dumps(payload)});"
        )

    def _push_endpoint_models(
        self,
        provider: str,
        *,
        models: Optional[list[Any]] = None,
        base_url: str = "",
        error: str = "",
    ) -> None:
        """Send ``{kind: [ids]}`` per row kind (or ``{error}``) to the Keys card.

        ``base_url`` rides along only when the listing worked at a corrected address, which
        the card then writes into its Base URL box.
        """
        if error:
            payload: dict[str, Any] = {"error": error}
        else:
            payload = {
                kind: EndpointModelLister.of_kind(kind, models or [])
                for kind in _LISTED
            }
            if base_url:
                payload["base_url"] = base_url
        self._ctx.eval_js(
            f"window.__snEndpointModels({json.dumps(provider)}, {json.dumps(payload)});"
        )
