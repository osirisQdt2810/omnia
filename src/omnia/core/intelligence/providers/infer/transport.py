"""``OmniaHttpTransport``: adapts :class:`~omnia.core.system.network.transport.HttpClient` to the vendored
``omnia_infer.client``'s :class:`~omnia_infer.client.transport.Transport` protocol.

Omnia's :class:`~omnia.core.system.network.transport.HttpClient` is a set of typed, use-case methods
(``get_json``, ``post_json_for_bytes``, …) that raise :class:`~omnia.core.intelligence.providers.errors.
ProviderError` on an HTTP error, carrying the upstream status as ``status_code``. The client's
``Transport`` wants the opposite shape: a raw ``(status, headers, body)`` even for a 4xx/5xx, so
its own :class:`~omnia_infer.client.transport.JsonExchange` can decode omnia-infer's structured
error envelope (``ErrorCode``, the ``model``/``mode``/``filter`` extras) into an
:class:`~omnia_infer.client.errors.InferError`. This adapter bridges the two: it calls the typed
method for the request's HTTP verb and, on a :class:`ProviderError` that carries a status, hands
the client the response's own raw body (:attr:`ProviderError.body`, kept whole by the HTTP
client) to decode the same way — never the error's text, which keeps only the body's start.

# ponytail: only JSON request bodies are supported (every call Omnia makes through this adapter
# is JSON: admin calls, ``/v1/audio/speech``, ``/v1/embeddings``). A multipart POST (the client's
# own ``InferClient.transcribe()``) has no Omnia caller today — speech-to-text keeps using
# ``OpenAICompatibleSTT``'s own multipart upload (§5.2) — so it is refused here rather than
# silently mis-encoded; add a raw byte-POST to ``HttpClient`` first if that changes.
# ponytail: a successful response always reports status 200 (``HttpClient``'s typed methods do
# not expose the exact 2xx code, e.g. a job's 202 Accepted) and ``{}`` headers — harmless, since
# every caller here only tests ``status < 400`` and reads the JSON body, never a response header.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import TYPE_CHECKING, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system.network.transport import DEFAULT_HTTP_CLIENT, HttpClient

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.client import (
        StreamResponse,
        TransportResponse,
    )

#: Bodies this adapter encodes/decodes as JSON (see the first ponytail above).
_JSON_CONTENT_TYPE = "application/json"


class OmniaHttpTransport:
    """``Transport`` over an injected :class:`HttpClient` (DIP: tests inject a fake one)."""

    def __init__(self, http: Optional[HttpClient] = None) -> None:
        self._http = http or DEFAULT_HTTP_CLIENT

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str],
        body: Optional[bytes],
        timeout: float,
    ) -> TransportResponse:
        from omnia.core.intelligence.providers.infer.client import TransportResponse

        # The client's own bound for this call (8 s for ``/health``), within the client's. A
        # duck-typed client without ``with_timeout`` (a test's fake) is used as it is.
        bound = getattr(self._http, "with_timeout", None)
        http = bound(timeout) if bound is not None else self._http
        try:
            return TransportResponse(
                200, {}, self._dispatch(http, method, url, headers, body)
            )
        except ProviderError as exc:
            return self._error_response(exc)

    def stream(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str],
        body: Optional[bytes],
        timeout: float,
    ) -> StreamResponse:
        """A single buffered chunk (Omnia never streams through this transport — §5.2:
        ``InferClient.stream_chat`` has no Omnia caller; text generation keeps going through
        ``OpenAICompatibleProvider``, which speaks ``/v1`` directly)."""
        from omnia.core.intelligence.providers.infer.client import StreamResponse

        response = self.request(
            method, url, headers=headers, body=body, timeout=timeout
        )
        return StreamResponse(response.status, iter((response.body,)))

    @staticmethod
    def _dispatch(
        http: HttpClient,
        method: str,
        url: str,
        headers: Mapping[str, str],
        body: Optional[bytes],
    ) -> bytes:
        method = method.upper()
        if method == "GET":
            return http.get_bytes(url, headers=dict(headers))
        if method == "DELETE":
            return json.dumps(http.delete_json(url, headers=dict(headers))).encode(
                "utf-8"
            )
        content_type = next(
            (v for k, v in headers.items() if k.lower() == "content-type"), ""
        )
        if not content_type.startswith(_JSON_CONTENT_TYPE):
            if method == "POST":
                # An upload the client encoded itself (the audio of /v1/audio/score).
                others = {
                    k: v for k, v in headers.items() if k.lower() != "content-type"
                }
                return http.post_bytes(url, body or b"", content_type, headers=others)
            raise ProviderError(  # i18n: keep (a wiring bug, for the log)
                f"OmniaHttpTransport: a non-JSON {method} body is not supported "
                f"(content-type {content_type!r})"
            )
        payload = json.loads(body or b"{}")
        if method == "POST":
            return http.post_json_for_bytes(url, payload, headers=dict(headers))
        if method == "PUT":
            return json.dumps(
                http.put_json(url, payload, headers=dict(headers))
            ).encode("utf-8")
        raise ProviderError(  # i18n: keep (a wiring bug, for the log)
            f"OmniaHttpTransport: unsupported HTTP method {method!r}"
        )

    @staticmethod
    def _error_response(exc: ProviderError) -> TransportResponse:
        """``exc`` as a ``TransportResponse`` the client's ``JsonExchange`` can decode.

        The body is the response's own (``exc.body``); a status with no body kept (an HTTP
        client that does not keep one) reads as a generic ``engine_error``. A status-less
        failure (a network error, never reaching the server) is re-raised as-is: there is no
        HTTP response to adapt.
        """
        from omnia.core.intelligence.providers.infer.client import TransportResponse

        if exc.status_code is None:
            raise exc
        body = exc.body
        if body is None:
            body = json.dumps(
                {
                    "error": {
                        "message": "",
                        "type": "engine_error",
                        "code": "engine_error",
                    }
                }
            ).encode("utf-8")
        return TransportResponse(exc.status_code, {}, body)
