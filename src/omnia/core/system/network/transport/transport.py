"""The HTTP surface providers depend on (:class:`HttpClient`)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import Any, Optional

from omnia.core.system.network.transport.multipart import MultipartFile

DEFAULT_TIMEOUT = 60


class HttpClient(ABC):
    """The HTTP surface the provider layer depends on."""

    @abstractmethod
    def post_json(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """POST ``payload`` as JSON; return the parsed JSON object response."""

    @abstractmethod
    def put_json(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """PUT ``payload`` as JSON; return the parsed JSON object response.

        Retried like a POST (429 and network errors only), not like a GET: the one PUT caller
        changes a server setting, and a 5xx may mean it already did.
        """

    def delete_json(
        self, url: str, *, headers: Optional[dict[str, str]] = None
    ) -> dict[str, Any]:
        """DELETE ``url``; return the parsed JSON object response.

        Not abstract, so a client written before it (a test's fake) still builds; the one
        caller cancels a server's job (``DELETE /admin/jobs/{id}``).

        Raises:
            NotImplementedError: This client cannot send a DELETE.
        """
        raise NotImplementedError(f"{type(self).__name__} cannot send DELETE")

    @abstractmethod
    def post_form(
        self,
        url: str,
        fields: dict[str, str],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """POST ``fields`` as ``application/x-www-form-urlencoded``; return the JSON object.

        Required by OAuth2 token endpoints (e.g. Google's), which reject a JSON body.
        """

    @abstractmethod
    def post_multipart(
        self,
        url: str,
        fields: dict[str, str],
        files: dict[str, MultipartFile],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """POST ``fields`` + ``files`` as ``multipart/form-data``; return the JSON object.

        Required by speech-to-text endpoints (``/audio/transcriptions``), which take the audio
        as a file upload rather than inside JSON.
        """

    @abstractmethod
    def post_json_for_bytes(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> bytes:
        """POST ``payload`` as JSON; return the raw response bytes (e.g. audio)."""

    def post_bytes(
        self,
        url: str,
        body: bytes,
        content_type: str,
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> bytes:
        """POST an already-encoded ``body`` of ``content_type``; return the raw response bytes.

        For a caller that encodes its own body (omnia-infer's client builds its
        ``multipart/form-data`` audio uploads itself). Not abstract: a client that cannot send
        one says so plainly.
        """
        raise NotImplementedError(
            f"{type(self).__name__} cannot POST a {content_type} body"
        )

    @abstractmethod
    def get_bytes(
        self,
        url: str,
        *,
        params: Optional[dict[str, str]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> bytes:
        """GET ``url`` (with optional query ``params``); return the raw response bytes."""

    @abstractmethod
    def get_json(
        self,
        url: str,
        *,
        params: Optional[dict[str, str]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """GET ``url`` (with optional query ``params``); return the parsed JSON object."""

    def post_json_lines(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
        timeout: Optional[float] = None,
    ) -> Iterator[bytes]:
        """POST ``payload`` as JSON; yield the response body one line at a time, as it arrives.

        The transport for a streamed answer (server-sent events). Each line comes without its
        line ending, blank lines included, because a blank line is how SSE separates events;
        what a line MEANS is the caller's business. Closing the iterator early (a learner's
        Stop) closes the connection.

        A NEW method with a default rather than an abstract one (ADR-016): a client that cannot
        stream still answers correctly, just all at once. The default buffers the whole body
        through :meth:`post_json_for_bytes` and splits it, so every existing client and fake
        keeps working; :class:`UrllibHttpClient` overrides it to yield lines as they arrive.

        Args:
            url: The endpoint.
            payload: The JSON body.
            headers: Extra request headers.
            timeout: Seconds to wait for the next bytes; ``None`` uses the client's default.
                Ignored by the buffering default.

        Raises:
            ProviderError: On an HTTP or network failure, before or during the stream.
        """
        body = self.post_json_for_bytes(url, payload, headers=headers)
        return iter(body.splitlines())

    def with_timeout(self, seconds: float) -> HttpClient:
        """This client with every call bounded by ``seconds`` too, never longer than its own
        bound: a caller that asks for one call's timeout (the omnia-infer client's
        ``Transport``) gets it. A NEW method with a default (ADR-016): a client that cannot
        bound a call (a test's fake) answers itself."""
        return self
