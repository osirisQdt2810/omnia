"""``OmniaHttpTransport``: adapts :class:`~omnia.core.network.http.HttpClient` to the vendored
``omnia_infer_client``'s :class:`~omnia_infer_client.transport.Transport` protocol.

Omnia's :class:`~omnia.core.network.http.HttpClient` is a set of typed, use-case methods
(``get_json``, ``post_json_for_bytes``, …) that raise :class:`~omnia.core.providers.errors.
ProviderError` on an HTTP error, carrying the upstream status as ``status_code``. The client's
``Transport`` wants the opposite shape: a raw ``(status, headers, body)`` even for a 4xx/5xx, so
its own :class:`~omnia_infer_client.transport.JsonExchange` can decode omnia-infer's structured
error envelope (``ErrorCode``, the ``model``/``mode``/``filter`` extras) into an
:class:`~omnia_infer_client.errors.InferError`. This adapter bridges the two: it calls the typed
method for the request's HTTP verb and, on a :class:`ProviderError` that carries a status, turns
the error text back into a response the client can decode the same way.

# ponytail: only JSON request bodies are supported (every call Omnia makes through this adapter
# is JSON: admin calls, ``/v1/audio/speech``, ``/v1/embeddings``). A multipart POST (the client's
# own ``InferClient.transcribe()``) has no Omnia caller today — speech-to-text keeps using
# ``OpenAICompatibleSTT``'s own multipart upload (§5.2) — so it is refused here rather than
# silently mis-encoded; add a raw byte-POST to ``HttpClient`` first if that changes.
# ponytail: a successful response always reports status 200 (``HttpClient``'s typed methods do
# not expose the exact 2xx code, e.g. a job's 202 Accepted) and ``{}`` headers — harmless, since
# every caller here only tests ``status < 400`` and reads the JSON body, never a response header.
# ponytail: the error body recovered from ``ProviderError`` is the ~500 characters
# ``UrllibHttpClient`` keeps of an HTTP error's text (see :mod:`omnia.core.network.http.
# urllib_client`), which is ample for omnia-infer's small ``{"error": {...}}`` envelope but would
# truncate an unusually long one (a job's full log tail inside ``extra``, say); decoding then
# falls back to a generic ``engine_error``, same as an unparsable body.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import TYPE_CHECKING, Optional

from omnia.core.network.http import DEFAULT_HTTP_CLIENT, HttpClient
from omnia.core.providers.errors import ProviderError, server_message

if TYPE_CHECKING:
    from omnia_infer_client.transport import StreamResponse, TransportResponse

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
        from omnia_infer_client.transport import TransportResponse

        try:
            return TransportResponse(
                200, {}, self._dispatch(method, url, headers, body)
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
        from omnia_infer_client.transport import StreamResponse

        response = self.request(
            method, url, headers=headers, body=body, timeout=timeout
        )
        return StreamResponse(response.status, iter((response.body,)))

    def _dispatch(
        self,
        method: str,
        url: str,
        headers: Mapping[str, str],
        body: Optional[bytes],
    ) -> bytes:
        method = method.upper()
        if method == "GET":
            return self._http.get_bytes(url, headers=dict(headers))
        if method == "DELETE":
            return json.dumps(
                self._http.delete_json(url, headers=dict(headers))
            ).encode("utf-8")
        content_type = next(
            (v for k, v in headers.items() if k.lower() == "content-type"), ""
        )
        if not content_type.startswith(_JSON_CONTENT_TYPE):
            raise ProviderError(  # i18n: keep (a wiring bug, for the log; see the ponytail above)
                f"OmniaHttpTransport: a non-JSON {method} body has no Omnia caller yet "
                f"(content-type {content_type!r})"
            )
        payload = json.loads(body or b"{}")
        if method == "POST":
            return self._http.post_json_for_bytes(url, payload, headers=dict(headers))
        if method == "PUT":
            return json.dumps(
                self._http.put_json(url, payload, headers=dict(headers))
            ).encode("utf-8")
        raise ProviderError(  # i18n: keep (a wiring bug, for the log)
            f"OmniaHttpTransport: unsupported HTTP method {method!r}"
        )

    @staticmethod
    def _error_response(exc: ProviderError) -> TransportResponse:
        """``exc`` as a ``TransportResponse`` the client's ``JsonExchange`` can decode.

        A status-less failure (a network error, never reaching the server) is re-raised as-is:
        there is no HTTP response to adapt, and Omnia's own call sites already turn a
        ``ProviderError`` into a readable message.
        """
        from omnia_infer_client.transport import TransportResponse

        if exc.status_code is None:
            raise exc
        text = str(exc.args[0]) if exc.args else ""
        start = text.find("{")
        body = text[start:].encode("utf-8") if start >= 0 else b""
        if not body:
            message = server_message(text) or text
            body = json.dumps(
                {
                    "error": {
                        "message": message,
                        "type": "engine_error",
                        "code": "engine_error",
                    }
                }
            ).encode("utf-8")
        return TransportResponse(exc.status_code, {}, body)
