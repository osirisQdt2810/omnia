"""One OpenAI-compatible ``/chat/completions`` endpoint (:class:`ChatClient`) and why a call failed.

Every failure is a :class:`ProviderError` with a short reason the gate report shows: a 429
(rate limit or quota), a 4xx naming a quota or token limit, any other 4xx, a 5xx, a timeout,
or a network error. The key is sent as a bearer token and never appears in a reason. A
provider whose 429 says to retry within :attr:`ChatClient.retry_after_max` seconds (Groq's
per-minute token window; a ``retry-after`` header, or Gemini's "Please retry in 41s" /
``retryDelay`` in the body) is waited for and retried, up to :attr:`ChatClient.RETRIES` times;
otherwise the failure stands. A provider with a per-minute token limit is paced:
:meth:`ChatClient.delay` says how long to wait before a request of so many tokens fits the
last minute's window.

Stdlib only (``urllib``); the transport is injectable so tests use a fake HTTP.
"""

from __future__ import annotations

import json
import re
import socket
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from typing import Any

#: ``(url, headers, body, timeout) -> (status, headers, body)``; raises ``TimeoutError`` or
#: ``OSError`` when no answer comes.
Transport = Callable[
    [str, Mapping[str, str], bytes, float], tuple[int, Mapping[str, str], bytes]
]


class ProviderError(Exception):
    """A provider could not answer; ``str()`` is the reason the gate report shows."""


def urllib_transport(
    url: str, headers: Mapping[str, str], body: bytes, timeout: float
) -> tuple[int, Mapping[str, str], bytes]:
    """POST ``body`` to ``url`` and return the answer, an HTTP error status included."""
    request = urllib.request.Request(url, data=body, headers=dict(headers))
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.status, dict(answer.headers), answer.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers or {}), error.read()
    except TimeoutError as error:
        raise TimeoutError(str(error)) from error
    except urllib.error.URLError as error:
        if isinstance(error.reason, (socket.timeout, TimeoutError)):
            raise TimeoutError(str(error.reason)) from error
        raise OSError(str(error.reason)) from error


class ChatClient:
    """Posts chat requests to one endpoint with one key."""

    AGENT = "omnia-review-gate/1.0"
    #: How many times a 429 asking for a short wait is waited for.
    RETRIES = 3
    #: Account and project ids some providers put in errors (Groq's ``org_…``).
    ACCOUNT = re.compile(r"\b(org|proj|user|project)[_-][A-Za-z0-9]{6,}")
    LIMIT_WORDS = ("quota", "token", "context", "too large", "limit", "exceeded")
    #: A retry delay in an error's text: Gemini's "Please retry in 41.5s" or ``"retryDelay": "41s"``.
    RETRY_IN = re.compile(
        r"(?:retry in|retryDelay\W+)\s*(?P<seconds>\d+(?:\.\d+)?)\s*s", re.IGNORECASE
    )
    #: "For more information …, head to: https://…" sentences, dropped so the limit's name fits.
    LINK_SENTENCE = re.compile(r"[A-Z][^.:]*:\s*https?://\S+\s*")
    WINDOW = 60.0

    def __init__(
        self,
        base_url: str,
        key: str,
        transport: Transport = urllib_transport,
        timeout: float = 120,
        retry_after_max: float = 0,
        extra_headers: Mapping[str, str] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        tokens_per_minute: int = 0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.url = base_url.rstrip("/") + "/chat/completions"
        self._key = key
        self._transport = transport
        self.timeout = timeout
        self.retry_after_max = retry_after_max
        self._headers = dict(extra_headers or {})
        self._sleep = sleep
        self.tokens_per_minute = tokens_per_minute
        self._clock = clock
        #: ``(sent at, tokens)`` of the requests in the last :attr:`WINDOW` seconds.
        self._sent: list[tuple[float, int]] = []

    def delay(self, tokens: int) -> float:
        """Seconds to wait before a request of about ``tokens`` fits the per-minute token
        limit (0 without one, or when it fits now)."""
        if not self.tokens_per_minute:
            return 0.0
        now = self._clock()
        self._sent = [(at, n) for at, n in self._sent if now - at < self.WINDOW]
        used = sum(n for _, n in self._sent)
        wait = 0.0
        for at, n in self._sent:
            if used + tokens <= self.tokens_per_minute:
                break
            used -= n
            wait = at + self.WINDOW - now
        return max(wait, 0.0)

    def complete(self, body: Mapping[str, Any], tokens: int = 0) -> dict[str, Any]:
        """POST one request of about ``tokens`` (counted for :meth:`delay`); return the JSON
        answer, or raise :class:`ProviderError`."""
        self._sent.append((self._clock(), tokens))
        status, headers, raw = self._post(body)
        for _ in range(self.RETRIES):
            wait = self._retry_after(headers, raw) if status == 429 else -1
            if not 0 <= wait <= self.retry_after_max:
                break
            self._sleep(wait + 0.5)
            status, headers, raw = self._post(body)
        if status >= 400:
            raise ProviderError(self._reason(status, raw))
        try:
            answer = json.loads(raw.decode("utf-8", "replace"))
        except ValueError as error:
            raise ProviderError(f"unreadable answer ({error})") from error
        if not isinstance(answer, dict):
            raise ProviderError("unreadable answer (not a JSON object)")
        return answer

    def _post(self, body: Mapping[str, Any]) -> tuple[int, Mapping[str, str], bytes]:
        headers = {
            "Authorization": f"Bearer {self._key}",
            "Content-Type": "application/json",
            # Cloudflare in front of some providers refuses urllib's default agent (1010).
            "User-Agent": self.AGENT,
            **self._headers,
        }
        data = json.dumps(body).encode("utf-8")
        try:
            return self._transport(self.url, headers, data, self.timeout)
        except TimeoutError as error:
            raise ProviderError(f"timed out after {round(self.timeout)} s") from error
        except OSError as error:
            raise ProviderError(f"network error ({error})"[:200]) from error

    @classmethod
    def _retry_after(cls, headers: Mapping[str, str], raw: bytes = b"") -> float:
        """The seconds a 429 asks to wait (its ``retry-after`` header, else a delay named in
        its body); -1 when it names none."""
        for name, value in headers.items():
            if name.lower() == "retry-after":
                try:
                    return float(value)
                except ValueError:
                    return -1
        found = cls.RETRY_IN.search(raw.decode("utf-8", "replace"))
        return float(found["seconds"]) if found else -1

    @classmethod
    def _reason(cls, status: int, raw: bytes) -> str:
        message = cls._message(raw)
        if status == 429:
            return f"rate limited or out of quota (429): {message}"[:420]
        if status >= 500:
            return f"server error ({status}): {message}"[:420]
        if any(word in message.lower() for word in cls.LIMIT_WORDS):
            return f"quota or token limit ({status}): {message}"[:420]
        return f"request refused ({status}): {message}"[:420]

    @classmethod
    def _message(cls, raw: bytes) -> str:
        """The error's message from the provider's JSON (an object or a one-item list), with
        account ids masked (the reason is shown on a public PR) and help links dropped (so a
        quota error keeps the name of the limit it hit)."""
        message = cls.LINK_SENTENCE.sub("", cls._raw_message(raw)).strip()
        return cls.ACCOUNT.sub(r"\1…", message)[:400]

    @staticmethod
    def _raw_message(raw: bytes) -> str:
        text = raw.decode("utf-8", "replace").strip()
        try:
            value: Any = json.loads(text)
        except ValueError:
            return " ".join(text.split())[:600] or "no message"
        if isinstance(value, list) and value:
            value = value[0]
        error = value.get("error") if isinstance(value, dict) else None
        if isinstance(error, dict):
            return " ".join(str(error.get("message") or error).split())[:600]
        return " ".join(str(error or value).split())[:600]
