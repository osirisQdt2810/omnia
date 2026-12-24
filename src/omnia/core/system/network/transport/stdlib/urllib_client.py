"""The stdlib HTTP client (:class:`UrllibHttpClient`): urllib, retries, streaming."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from typing import Any, Optional, TypeVar

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text
from omnia.core.system.network.transport.multipart import (
    MultipartFile,
    encode_multipart,
)
from omnia.core.system.network.transport.retry import RetryPolicy, parse_retry_after
from omnia.core.system.network.transport.transport import DEFAULT_TIMEOUT, HttpClient

_T = TypeVar("_T")


# HTTP methods safe to retry on a 5xx: a 5xx may mean the server DID process a non-idempotent
# request, so retrying a POST risks a double-charge (e.g. a duplicate LLM/TTS billing). GET/HEAD
# carry no side effects, so retrying them on transient 5xx is safe.
_IDEMPOTENT_METHODS = frozenset({"GET", "HEAD"})
#: What a request says it is, unless its caller says otherwise: some services (Groq, behind
#: Cloudflare) refuse Python's own name with a 403.
_USER_AGENT = "Omnia-Anki-Add-on"
#: The most of a service's own words an error repeats.
_SAID_CHARS = 500


class UrllibHttpClient(HttpClient):
    """Stdlib (``urllib``) implementation of :class:`HttpClient`."""

    def __init__(
        self, timeout: int = DEFAULT_TIMEOUT, retry: Optional[RetryPolicy] = None
    ) -> None:
        self._timeout = timeout
        self._retry = retry or RetryPolicy()

    def with_timeout(self, seconds: float) -> UrllibHttpClient:
        bound = max(1, int(seconds))
        if bound >= self._timeout:
            return self
        return UrllibHttpClient(timeout=bound, retry=self._retry)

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

    def post_bytes(
        self,
        url: str,
        body: bytes,
        content_type: str,
        *,
        headers: Optional[dict[str, str]] = None,
    ) -> bytes:
        all_headers = {"Content-Type": content_type, **(headers or {})}
        return self._request(
            urllib.request.Request(url, data=body, headers=all_headers, method="POST")
        )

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

    @staticmethod
    def _said(raw: bytes) -> str:
        """What a refused request's body says, short enough to show: the ``message`` of an
        ``error`` object, a web page's title, else its start."""
        text = raw.decode("utf-8", "replace").strip()
        page = re.search(r"<title>\s*(.*?)\s*</title>", text, re.S | re.I)
        if page is not None:
            return page.group(1)[:_SAID_CHARS]
        try:
            error = json.loads(text).get("error")
            message = error.get("message") if isinstance(error, dict) else error
        except (ValueError, AttributeError):
            message = None
        said = message if isinstance(message, str) and message else text
        return said[:_SAID_CHARS]

    def _attempt(
        self,
        req: urllib.request.Request,
        open_: Callable[[urllib.request.Request], _T],
    ) -> _T:
        """Run ``open_(req)`` under :class:`RetryPolicy`; the one retry loop of this client.

        ``open_`` is :meth:`_open` for a buffered request and :meth:`_open_stream` for a
        streamed one, so both retry by exactly the same rules.
        """
        if not req.has_header("User-agent"):
            req.add_header("User-Agent", _USER_AGENT)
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
                    raw = exc.read()
                    raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                        f"HTTP {exc.code} from {req.full_url}: {self._said(raw)}",
                        status_code=exc.code,
                        body=raw,
                    ) from exc
                # Honor a server-supplied Retry-After (429/503) over the computed backoff.
                retry_after = parse_retry_after(exc.headers)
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
