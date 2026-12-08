"""``Transport``: the one seam between the client and HTTP.

Omnia injects its own adapter (``core.providers.infer.transport.OmniaHttpTransport``) so
retries, throttling and proxies stay Omnia's; :class:`UrllibTransport` is the stdlib default,
used directly by a hand-written script or a test. :class:`JsonExchange` is the shared request
shape every typed call makes (headers, JSON encode/decode, raising :class:`InferError`), used by
both :class:`~omnia_infer.client.inference.InferClient` and
:class:`~omnia_infer.client.admin.AdminClient`.

Holds ``TransportResponse``, ``StreamResponse``, ``Transport``, ``UrllibTransport``,
``JsonExchange``.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any, Iterator, Mapping, Optional, Protocol

from omnia_infer.client.codec import Codec
from omnia_infer.client.errors import ErrorBody, ErrorCode, InferError


@dataclasses.dataclass(frozen=True)
class TransportResponse:
    status: int
    headers: Mapping[str, str]
    body: bytes


@dataclasses.dataclass(frozen=True)
class StreamResponse:
    """A streamed reply's own status, known before its body is: an HTTP error on a stream must
    be raised as :class:`~omnia_infer.client.errors.InferError`, the same as a buffered one —
    never a body of error-JSON bytes handed to a caller expecting chat chunks."""

    status: int
    chunks: Iterator[bytes]


class Transport(Protocol):
    """What the client needs of an HTTP client: one buffered request, one streamed one."""

    def request(self, method: str, url: str, *, headers: Mapping[str, str],
               body: Optional[bytes], timeout: float) -> TransportResponse:
        ...

    def stream(self, method: str, url: str, *, headers: Mapping[str, str],
              body: Optional[bytes], timeout: float) -> StreamResponse:
        ...


class UrllibTransport:
    """The stdlib default: ``urllib.request``. Nothing to vendor; nothing to configure."""

    chunk_size = 8192

    def request(self, method: str, url: str, *, headers: Mapping[str, str] = (),
               body: Optional[bytes] = None, timeout: float = 60.0) -> TransportResponse:
        import urllib.error
        import urllib.request

        request = urllib.request.Request(url, data=body, method=method, headers=dict(headers))
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return TransportResponse(response.status, dict(response.headers.items()),
                                         response.read())
        except urllib.error.HTTPError as exc:
            return TransportResponse(exc.code, dict(exc.headers.items()), exc.read())

    def stream(self, method: str, url: str, *, headers: Mapping[str, str] = (),
              body: Optional[bytes] = None, timeout: float = 60.0) -> StreamResponse:
        import urllib.error
        import urllib.request

        request = urllib.request.Request(url, data=body, method=method, headers=dict(headers))
        try:
            response = urllib.request.urlopen(request, timeout=timeout)
        except urllib.error.HTTPError as exc:
            return StreamResponse(exc.code, iter((exc.read(),)))
        return StreamResponse(response.status, self._chunks(response))

    def _chunks(self, response) -> Iterator[bytes]:
        try:
            while True:
                chunk = response.read(self.chunk_size)
                if not chunk:
                    return
                yield chunk
        finally:
            response.close()


class JsonExchange:
    """One endpoint's JSON request/response shape: headers, encode, decode, raise.

    Every typed call (``InferClient``, ``AdminClient``) goes through this, so the token header,
    the JSON envelope and the one error model are written once.
    """

    def __init__(self, base_url: str, api_key: str, transport: Transport,
                timeout: float = 60.0, extra_headers: Optional[Mapping[str, str]] = None
                ) -> None:
        """``extra_headers`` go with every request (``InferClient``'s mode header)."""
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.transport = transport
        self.timeout = timeout
        self.extra_headers = dict(extra_headers or {})

    def headers(self, content_type: str = "application/json") -> dict:
        headers = {"Content-Type": content_type, **self.extra_headers}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def get(self, path: str) -> Any:
        return self._decoded(self.transport.request("GET", self.base_url + path,
                                                     headers=self.headers(), body=None,
                                                     timeout=self.timeout))

    def post(self, path: str, payload: Any) -> Any:
        body = json.dumps(Codec.encode(payload)).encode("utf-8")
        return self._decoded(self.transport.request("POST", self.base_url + path,
                                                     headers=self.headers(), body=body,
                                                     timeout=self.timeout))

    def put(self, path: str, payload: Any) -> Any:
        body = json.dumps(Codec.encode(payload)).encode("utf-8")
        return self._decoded(self.transport.request("PUT", self.base_url + path,
                                                     headers=self.headers(), body=body,
                                                     timeout=self.timeout))

    def delete(self, path: str) -> Any:
        return self._decoded(self.transport.request("DELETE", self.base_url + path,
                                                     headers=self.headers(), body=None,
                                                     timeout=self.timeout))

    def raw_post(self, path: str, body: bytes, content_type: str) -> TransportResponse:
        """A request whose body is not JSON (a speech request's reply is audio bytes); the
        caller reads ``.body`` itself after checking the status is not an error."""
        response = self.transport.request("POST", self.base_url + path,
                                           headers=self.headers(content_type), body=body,
                                           timeout=self.timeout)
        if response.status >= 400:
            self._decoded(response)  # raises InferError
        return response

    def stream_post(self, path: str, payload: Any) -> Iterator[bytes]:
        """Raises :class:`~omnia_infer.client.errors.InferError` at once for an HTTP error —
        before a caller ever starts iterating what it expects to be chat chunks."""
        body = json.dumps(Codec.encode(payload)).encode("utf-8")
        response = self.transport.stream("POST", self.base_url + path, headers=self.headers(),
                                         body=body, timeout=self.timeout)
        if response.status >= 400:
            self._decoded(TransportResponse(response.status, {}, b"".join(response.chunks)))
        return response.chunks

    def read_json(self, response: TransportResponse) -> Any:
        """``response``'s body as JSON, raising :class:`InferError` for a 4xx/5xx status.

        Public: a raw request (``raw_post``, for a body that is not JSON itself) still ends in
        an error body the caller must be able to decode the same way.
        """
        return self._decoded(response)

    def _decoded(self, response: TransportResponse) -> Any:
        try:
            data = json.loads(response.body or b"{}")
        except ValueError:
            data = {}
        if response.status >= 400:
            self._raise(response.status, data)
        return data

    @staticmethod
    def _raise(status: int, data: Any) -> None:
        if isinstance(data, dict) and "error" in data:
            body = ErrorBody.from_dict(data)
            raise InferError(status, body.error.code, body.error.message, **body.error.extra)
        raise InferError(status, ErrorCode.ENGINE_ERROR, str(data) or "request failed")
