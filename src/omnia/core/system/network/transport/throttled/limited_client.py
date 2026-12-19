"""A client bounded by the provider limiter (:class:`ThrottledHttpClient`), and the default."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Optional

from omnia.core.system.network.limiter import PROVIDER_LIMITER, ProviderLimiter
from omnia.core.system.network.transport.multipart import MultipartFile
from omnia.core.system.network.transport.stdlib import UrllibHttpClient
from omnia.core.system.network.transport.transport import HttpClient


class ThrottledHttpClient(HttpClient):
    """Decorates an :class:`HttpClient` so every request holds one limiter permit.

    The HTTP request boundary is the only altitude at which the bound is both COMPLETE and
    NON-NESTING. Complete, because every provider call — the chat completion, the TTS
    synthesis, the OAuth token refresh, the language detection a voice-less TTS rule makes on
    the side — goes through an ``HttpClient``, while a bound placed on rules or notes counts
    the wrong thing (one rule can be several calls). Non-nesting, because an HTTP request never
    contains another HTTP request, so a permit can never be waited on by the holder of one.

    One exception to non-nesting: a STREAM (:meth:`post_json_lines`) holds its permit while
    the caller's own code runs between lines. A caller must therefore never make another
    provider call while it reads a stream — under a capacity of one (a narrowed run) that
    call would wait for the permit its own stream holds, forever. Read the stream to the end
    (or close it) first, then call again.

    The permit is held ACROSS :class:`RetryPolicy`'s backoff, deliberately. That is natural
    backpressure, and it is what keeps the two mechanisms from being confused for each other:
    the limiter is what prevents a SYSTEMATIC 429, retry is what absorbs an occasional one.
    Releasing during the sleep would let the pool refill with fresh requests inside the very
    rate-limit window that produced the 429, turning one into a storm.
    """

    def __init__(self, inner: HttpClient, limiter: ProviderLimiter) -> None:
        self._inner = inner
        self._limiter = limiter

    def with_timeout(self, seconds: float) -> HttpClient:
        return ThrottledHttpClient(self._inner.with_timeout(seconds), self._limiter)

    def post_json(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        with self._limiter.permit():
            return self._inner.post_json(url, payload, headers=headers)

    def put_json(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        with self._limiter.permit():
            return self._inner.put_json(url, payload, headers=headers)

    def delete_json(
        self, url: str, *, headers: Optional[dict[str, str]] = None
    ) -> dict[str, Any]:
        with self._limiter.permit():
            return self._inner.delete_json(url, headers=headers)

    def post_form(
        self,
        url: str,
        fields: dict[str, str],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        with self._limiter.permit():
            return self._inner.post_form(url, fields, headers=headers)

    def post_multipart(
        self,
        url: str,
        fields: dict[str, str],
        files: dict[str, MultipartFile],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        with self._limiter.permit():
            return self._inner.post_multipart(url, fields, files, headers=headers)

    def post_json_for_bytes(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> bytes:
        with self._limiter.permit():
            return self._inner.post_json_for_bytes(url, payload, headers=headers)

    def post_bytes(
        self,
        url: str,
        body: bytes,
        content_type: str,
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> bytes:
        with self._limiter.permit():
            return self._inner.post_bytes(url, body, content_type, headers=headers)

    def get_bytes(
        self,
        url: str,
        *,
        params: Optional[dict[str, str]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> bytes:
        with self._limiter.permit():
            return self._inner.get_bytes(url, params=params, headers=headers)

    def get_json(
        self,
        url: str,
        *,
        params: Optional[dict[str, str]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        with self._limiter.permit():
            # The inner client's get_json calls its OWN get_bytes, not this decorator's, so
            # exactly one permit is spent per request — never two for one round trip.
            return self._inner.get_json(url, params=params, headers=headers)

    def post_json_lines(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
        timeout: Optional[float] = None,
    ) -> Iterator[bytes]:
        """Stream through the inner client while holding ONE permit for the whole stream.

        The permit is taken when the first line is asked for and given back when the stream
        ends or is closed: a streamed answer occupies the provider for as long as it flows, so
        it counts against the bound for as long as it flows.
        """
        with self._limiter.permit():
            yield from self._inner.post_json_lines(
                url, payload, headers=headers, timeout=timeout
            )


# Process-wide default; providers fall back to this when none is injected. Note this is NOT a
# swappable global: providers capture it BY VALUE at construction (``http or
# DEFAULT_HTTP_CLIENT``), so rebinding the name later would be invisible to them. What changes
# at runtime is the limiter's CAPACITY, not this object.
DEFAULT_HTTP_CLIENT: HttpClient = ThrottledHttpClient(
    UrllibHttpClient(), PROVIDER_LIMITER
)
