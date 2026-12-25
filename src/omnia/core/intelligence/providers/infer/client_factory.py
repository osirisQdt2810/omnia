"""``InferClientFactory``: one endpoint's flattened config → a built ``InferClient``/``AdminClient``.

The one place that turns a provider config dict (``base_url``, ``api_key``, ``runtime``) into a
vendored ``omnia_infer.client`` client, wired to Omnia's own HTTP transport
(:class:`~omnia.core.intelligence.providers.infer.transport.OmniaHttpTransport`) and woken before every call
through the waker registry (ADR-068) when its endpoint is a local runtime's. Every public client
class forwards each call to a freshly resolved client rather than holding one across calls, so a
cached, long-lived caller (:class:`~omnia.core.intelligence.providers.infer.tts.InferTTSProvider`, built once
per profile by :class:`~omnia.core.intelligence.providers.hub.ProviderHub`) still wakes the runtime on EVERY
call, not just when it was first built.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.transport import OmniaHttpTransport
from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.wakers import endpoint_waker

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.client import (
        AdminClient,
        InferClient,
        Transport,
    )
    from omnia.core.system.network.transport import HttpClient

#: Said when a config names no endpoint to talk to (an empty ``base_url``): the caller asked
#: for a client before anything was configured.
_NO_ENDPOINT = Text(
    "No endpoint is configured for this.",
    "Chưa có endpoint nào được cấu hình cho việc này.",
)
#: A 5xx on ``/health``: the server is there but not answering properly (its proxy, or a
#: server starting up) — unreachable for now, never "not an omnia-infer".
_UNWELL = Text(
    "The server is not answering properly right now (HTTP {status}); try again in a moment.",
    "Server hiện không trả lời đúng (HTTP {status}); hãy thử lại sau giây lát.",
)


class InferClientFactory:
    """Builds ``InferClient``/``AdminClient`` for one endpoint's flattened config.

    Args:
        http: The HTTP client :class:`~omnia.core.intelligence.providers.infer.transport.OmniaHttpTransport`
            goes through (DIP), used when ``transport`` is not given.
        transport: The client's own ``Transport`` directly — a test's fake, bypassing
            ``OmniaHttpTransport``/``HttpClient`` entirely (the acceptance tests' "HTTP mocked
            through Transport" pattern).
        wake: Wake a local runtime before each call. False for a caller that only READS what
            the server says when a page is drawn: drawing never starts the runtime.
    """

    def __init__(
        self,
        http: Optional[HttpClient] = None,
        transport: Optional[Transport] = None,
        *,
        wake: bool = True,
    ) -> None:
        self._http = http
        self._transport = transport
        self._wakes = wake

    def wake(self, config: Mapping[str, Any]) -> None:
        """Make sure a local runtime serving this endpoint is up, before a call reaches it.

        A no-op for any endpoint not served by a runtime Omnia manages (every remote server,
        and a local one the learner started by hand): see
        :func:`omnia.core.system.native_runtimes.wakers.endpoint_waker`.
        """
        if not self._wakes:
            return
        waker = endpoint_waker(
            str(config.get("runtime", "") or ""), str(config.get("base_url", "") or "")
        )
        if waker is not None:
            waker.wake()

    def client(self, config: Mapping[str, Any]) -> InferClient:
        """This endpoint's ``/v1`` client, woken first.

        ``config["mode"]`` (``cpu``/``gpu``), when the choice names one, goes with every
        request as the ``X-Omnia-Mode`` header (the client sends it); none lets the server
        choose where the model runs.
        """
        from omnia.core.intelligence.providers.infer.client import InferClient
        from omnia.core.intelligence.providers.presets import MODEL_MODES

        self.wake(config)
        base_url, api_key = self._address(config)
        mode = str(config.get("mode", "") or "")
        return InferClient(
            base_url,
            api_key,
            transport=self._transport_for(),
            mode=mode if mode in MODEL_MODES else "",
        )

    def admin(self, config: Mapping[str, Any]) -> AdminClient:
        """This endpoint's ``/admin`` client, woken first."""
        from omnia.core.intelligence.providers.infer.client import AdminClient

        self.wake(config)
        base_url, api_key = self._address(config)
        return AdminClient(base_url, api_key, transport=self._transport_for())

    def health(self, config: Mapping[str, Any]) -> Any:
        """``GET /health`` (open, no key): its JSON, or None when it answers none.

        Every omnia-infer answers it with its version; a server that is not one (vLLM, Ollama)
        answers something else or nothing. Read before the first ``/admin`` call (see
        :class:`~omnia.core.intelligence.providers.infer.admin.server_health.ServerHealth`).

        A 4xx or an answer that is not JSON: None (not an omnia-infer).

        Raises:
            ProviderError: The server could not be reached, or answered 5xx; no status, so
                every caller reads it as unreachable.
        """
        import json

        base_url, _ = self._address(config)
        response = self._transport_for().request(
            "GET", f"{base_url}/health", headers={}, body=None, timeout=8.0
        )
        if response.status >= 500:
            raise ProviderError(_UNWELL.format(status=response.status))
        if response.status >= 400:
            return None
        try:
            return json.loads(response.body or b"null")
        except ValueError:
            return None

    def _transport_for(self) -> Transport:
        return self._transport or OmniaHttpTransport(self._http)

    def address(self, config: Mapping[str, Any]) -> tuple[str, dict[str, str]]:
        """The server's root and the headers a socket of its own opens with (a WebSocket goes
        through no ``Transport``): the key and, when the choice names one, the mode.

        Raises:
            ProviderError: ``config`` names no endpoint.
        """
        from omnia.core.intelligence.providers.infer.client import MODE_HEADER

        base_url, api_key = self._address(config)
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        if mode := str(config.get("mode", "") or ""):
            headers[MODE_HEADER] = mode
        return base_url, headers

    @staticmethod
    def _address(config: Mapping[str, Any]) -> tuple[str, str]:
        """``(server root, api key)``: strips the OpenAI-family ``/v1`` suffix an endpoint's
        Base URL carries, since ``ApiPaths`` already includes ``/v1``/``/admin`` in every path.
        """
        base_url = str(config.get("base_url", "") or "").strip()
        if not base_url:
            raise ProviderError(_NO_ENDPOINT)
        root = base_url.rstrip("/")
        if root.endswith("/v1"):
            root = root[: -len("/v1")]
        api_key = str(config.get("api_key", "") or "")
        return root, api_key
