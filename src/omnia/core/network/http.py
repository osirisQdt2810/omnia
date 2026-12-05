"""HTTP client abstraction for the provider layer.

An :class:`HttpClient` (ABC) defines the small surface providers need; :class:`UrllibHttpClient`
is the stdlib-only implementation (so the add-on needs nothing vendored for HTTP, and runs
identically on macOS + Windows). Providers depend on the abstraction and receive a client by
injection (DIP), so tests pass a fake instead of monkeypatching globals.

Calls are blocking — run them off the Qt main thread (see CONVENTIONS Part 2 → Threading).
All failures raise :class:`~omnia.core.providers.errors.ProviderError`.
"""

from __future__ import annotations

import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any, Optional, TypeVar

from omnia.core.i18n import Text
from omnia.core.network.limiter import PROVIDER_LIMITER, ProviderLimiter
from omnia.core.providers.errors import ProviderError

DEFAULT_TIMEOUT = 60

_T = TypeVar("_T")

# HTTP methods safe to retry on a 5xx: a 5xx may mean the server DID process a non-idempotent
# request, so retrying a POST risks a double-charge (e.g. a duplicate LLM/TTS billing). GET/HEAD
# carry no side effects, so retrying them on transient 5xx is safe.
_IDEMPOTENT_METHODS = frozenset({"GET", "HEAD"})


def _parse_retry_after(headers: Any) -> Optional[float]:
    """Return the ``Retry-After`` delay in seconds, or None when absent/non-numeric.

    Only the delta-seconds form is honored (the form these APIs use for 429/503); the rarer
    HTTP-date form falls back to the caller's backoff (returns None).
    """
    if headers is None:
        return None
    value = headers.get("Retry-After")
    if value is None:
        return None
    value = str(value).strip()
    if value.isdigit():
        return float(value)
    return None


@dataclass
class RetryPolicy:
    """Exponential-backoff-with-jitter retry on transient HTTP failures.

    Adapted from vio-ai's shared HTTP retry: retries 429 + 5xx responses and network
    errors. Collaborators (``sleep``, ``jitter``) are injected so it's testable without
    real delays.
    """

    max_attempts: int = 3
    base_delay: float = 0.5
    max_delay: float = 8.0
    retriable_statuses: tuple[int, ...] = (429, 500, 502, 503, 504)
    sleep: Callable[[float], None] = time.sleep
    jitter: Callable[[], float] = field(default=lambda: random.uniform(0, 1.0))

    def delay_for(self, attempt: int) -> float:
        """Return the backoff delay (seconds) before retry ``attempt`` (0-indexed)."""
        return min(self.base_delay * (2**attempt) + self.jitter(), self.max_delay)


@dataclass(frozen=True)
class MultipartFile:
    """One file part of a ``multipart/form-data`` body (e.g. the audio of a transcription)."""

    filename: str
    data: bytes
    content_type: str = "application/octet-stream"


def encode_multipart(
    fields: dict[str, str],
    files: dict[str, MultipartFile],
    *,
    boundary: Optional[str] = None,
) -> tuple[bytes, str]:
    """Encode ``fields`` + ``files`` as a ``multipart/form-data`` body (RFC 7578).

    Stdlib has no encoder (``email`` writes MIME for mail, with line folding a server would
    choke on), so the body is built by hand: one part per field, then one per file, each
    framed by the boundary, CRLF line endings throughout.

    Args:
        fields: Plain text parts, in order.
        files: File parts keyed by their form field name, in order.
        boundary: The separator; a random one when omitted. Injectable so a test can pin the
            exact bytes.

    Returns:
        ``(body, content_type)`` — the header value carries the boundary.
    """
    marker = boundary or f"omnia-{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.append(
            f'--{marker}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'.encode()
        )
        chunks.append(str(value).encode("utf-8") + b"\r\n")
    for name, part in files.items():
        chunks.append(
            (
                f"--{marker}\r\n"
                f'Content-Disposition: form-data; name="{name}"; '
                f'filename="{part.filename}"\r\n'
                f"Content-Type: {part.content_type}\r\n\r\n"
            ).encode()
        )
        chunks.append(part.data + b"\r\n")
    chunks.append(f"--{marker}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={marker}"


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
        caller cancels a server's job (``DELETE /setup/job``).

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


class UrllibHttpClient(HttpClient):
    """Stdlib (``urllib``) implementation of :class:`HttpClient`."""

    def __init__(
        self, timeout: int = DEFAULT_TIMEOUT, retry: Optional[RetryPolicy] = None
    ) -> None:
        self._timeout = timeout
        self._retry = retry or RetryPolicy()

    def post_json(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        return self._parse_json_object(
            self._request(self._build_post(url, payload, headers)), url
        )

    def put_json(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        return self._parse_json_object(
            self._request(self._build_post(url, payload, headers, method="PUT")), url
        )

    def delete_json(
        self, url: str, *, headers: Optional[dict[str, str]] = None
    ) -> dict[str, Any]:
        req = urllib.request.Request(url, headers=dict(headers or {}), method="DELETE")
        return self._parse_json_object(self._request(req), url)

    def post_form(
        self,
        url: str,
        fields: dict[str, str],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        return self._parse_json_object(
            self._request(self._build_form(url, fields, headers)), url
        )

    def post_multipart(
        self,
        url: str,
        fields: dict[str, str],
        files: dict[str, MultipartFile],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        body, content_type = encode_multipart(fields, files)
        all_headers = {"Content-Type": content_type, **(headers or {})}
        req = urllib.request.Request(url, data=body, headers=all_headers, method="POST")
        return self._parse_json_object(self._request(req), url)

    def post_json_for_bytes(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> bytes:
        return self._request(self._build_post(url, payload, headers))

    def get_bytes(
        self,
        url: str,
        *,
        params: Optional[dict[str, str]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> bytes:
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers=headers or {}, method="GET")
        return self._request(req)

    def get_json(
        self,
        url: str,
        *,
        params: Optional[dict[str, str]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        full = url
        if params:
            full = f"{url}?{urllib.parse.urlencode(params)}"
        return self._parse_json_object(
            self.get_bytes(url, params=params, headers=headers), full
        )

    def post_json_lines(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
        timeout: Optional[float] = None,
    ) -> Iterator[bytes]:
        """Yield the response lines as the server sends them.

        A generator, so nothing is sent until the first line is asked for. Opening the
        connection goes through the same retry loop as every other POST (429 and network errors
        only); once the first byte has arrived nothing is retried, because a retry would replay
        text the caller has already shown. Closing the generator closes the response.
        """
        req = self._build_post(url, payload, headers)
        resp = self._attempt(req, lambda r: self._open_stream(r, timeout))
        with resp:
            try:
                for line in resp:
                    yield line.rstrip(b"\r\n")
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                raise ProviderError(
                    Text(
                        "Network error calling {url}: {error}",
                        "Lỗi mạng khi gọi {url}: {error}",
                    ).format(url=req.full_url, error=exc)
                ) from exc

    @staticmethod
    def _build_post(
        url: str,
        payload: dict[str, Any],
        headers: Optional[dict[str, str]],
        method: str = "POST",
    ) -> urllib.request.Request:
        body = json.dumps(payload).encode("utf-8")
        all_headers = {"Content-Type": "application/json", **(headers or {})}
        return urllib.request.Request(
            url, data=body, headers=all_headers, method=method
        )

    @staticmethod
    def _build_form(
        url: str, fields: dict[str, str], headers: Optional[dict[str, str]]
    ) -> urllib.request.Request:
        body = urllib.parse.urlencode(fields).encode("utf-8")
        all_headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            **(headers or {}),
        }
        return urllib.request.Request(
            url, data=body, headers=all_headers, method="POST"
        )

    @staticmethod
    def _parse_json_object(raw: bytes, url: str) -> dict[str, Any]:
        try:
            parsed = json.loads(raw)
        except ValueError as exc:
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                f"Invalid JSON response from {url}: {exc}"
            ) from exc
        if not isinstance(parsed, dict):
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                f"Expected a JSON object from {url}, got {type(parsed).__name__}"
            )
        return parsed

    def _open(self, req: urllib.request.Request) -> bytes:
        """Perform ONE attempt and return the body. The only buffered I/O in this class.

        Separated from :meth:`_request` so a test or the throughput benchmark can substitute a
        transport and still run the REAL retry loop above it. Before this seam existed the
        benchmark replaced the whole client, which silently removed ``RetryPolicy`` from the
        rig — and then used that rig to make a claim about the division of labour between the
        limiter and retry.
        """
        with urllib.request.urlopen(req, timeout=self._timeout) as resp:
            body: bytes = resp.read()
            return body

    def _open_stream(
        self, req: urllib.request.Request, timeout: Optional[float]
    ) -> Any:
        """Open ``req`` and return the live response, unread: :meth:`_open`'s streaming twin."""
        return urllib.request.urlopen(
            req, timeout=self._timeout if timeout is None else timeout
        )

    def _request(self, req: urllib.request.Request) -> bytes:
        return self._attempt(req, self._open)

    def _attempt(
        self,
        req: urllib.request.Request,
        open_: Callable[[urllib.request.Request], _T],
    ) -> _T:
        """Run ``open_(req)`` under :class:`RetryPolicy`; the one retry loop of this client.

        ``open_`` is :meth:`_open` for a buffered request and :meth:`_open_stream` for a
        streamed one, so both retry by exactly the same rules.
        """
        retry = self._retry
        # A non-idempotent method (POST) retries only on 429 (rate-limited — rejected, not
        # processed) + network errors, NEVER on 5xx (which may mean the request WAS processed →
        # a retry double-charges). Idempotent GET/HEAD retry the full transient set.
        if req.get_method() in _IDEMPOTENT_METHODS:
            retriable = retry.retriable_statuses
        else:
            retriable = tuple(code for code in retry.retriable_statuses if code == 429)
        for attempt in range(retry.max_attempts):
            last = attempt >= retry.max_attempts - 1
            retry_after: Optional[float] = None
            try:
                return open_(req)
            except urllib.error.HTTPError as exc:
                if last or exc.code not in retriable:
                    body = exc.read().decode("utf-8", "replace")[:500]
                    raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                        f"HTTP {exc.code} from {req.full_url}: {body}",
                        status_code=exc.code,
                    ) from exc
                # Honor a server-supplied Retry-After (429/503) over the computed backoff.
                retry_after = _parse_retry_after(exc.headers)
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                # EVERY method keeps the full budget here, POST included, and that is a
                # deliberate non-change: the 5xx narrowing above rests on the server having
                # ANSWERED, while a network error means nothing came back at all. Narrowing a
                # POST's network retry to bound a possible double-charge was tried and reverted —
                # it does not avoid the charge (the user re-runs the field and pays anyway, after
                # being shown an error), and an ungated change to how every provider on every
                # path retries does not belong in a throughput change. Pinned by
                # ``test_a_post_keeps_the_full_network_retry_budget``.
                if last:
                    raise ProviderError(
                        Text(
                            "Network error calling {url}: {error}",
                            "Lỗi mạng khi gọi {url}: {error}",
                        ).format(url=req.full_url, error=exc)
                    ) from exc
            delay = retry_after if retry_after is not None else retry.delay_for(attempt)
            retry.sleep(min(delay, retry.max_delay))
        raise ProviderError(  # i18n: keep (unreachable)
            f"Request to {req.full_url} exhausted retries"
        )  # unreachable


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
