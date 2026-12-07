"""``HttpClient.post_json_lines``: the streaming transport behind ``LLMProvider.stream_text``.

Three clients, three contracts: the base default buffers (so every existing client and fake
keeps working), the urllib client yields lines as they arrive and retries only the OPENING of
the connection, and the throttled client holds one limiter permit for the stream's whole life.
"""

from __future__ import annotations

import io
import json
import urllib.error
import urllib.request
from contextlib import contextmanager

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system.network.transport import (
    HttpClient,
    RetryPolicy,
    ThrottledHttpClient,
    UrllibHttpClient,
)


class _StreamResp:
    """A urlopen response: iterable by line, a context manager, records whether it closed."""

    def __init__(self, lines: list[bytes], fail_after: int | None = None) -> None:
        self._lines = lines
        self._fail_after = fail_after
        self.closed = False

    def __iter__(self):
        for index, line in enumerate(self._lines):
            if index == self._fail_after:
                raise TimeoutError("read timed out")
            yield line

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        self.closed = True
        return False


def _client(max_attempts: int = 3) -> UrllibHttpClient:
    return UrllibHttpClient(
        retry=RetryPolicy(
            max_attempts=max_attempts,
            base_delay=0,
            sleep=lambda _s: None,
            jitter=lambda: 0.0,
        )
    )


def _http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://x", code, "err", {}, io.BytesIO(b"boom"))


class _BufferingClient(HttpClient):
    """A client that implements only the abstract surface, like every pre-streaming client."""

    def __init__(self, body: bytes) -> None:
        self.body = body
        self.posted: list = []

    def post_json(self, url, payload, *, headers=None):
        raise AssertionError("unused")

    def put_json(self, url, payload, *, headers=None):
        raise AssertionError("unused")

    def post_form(self, url, fields, *, headers=None):
        raise AssertionError("unused")

    def post_multipart(self, url, fields, files, *, headers=None):
        raise AssertionError("unused")

    def post_json_for_bytes(self, url, payload, *, headers=None):
        self.posted.append((url, payload, headers))
        return self.body

    def get_bytes(self, url, *, params=None, headers=None):
        raise AssertionError("unused")

    def get_json(self, url, *, params=None, headers=None):
        raise AssertionError("unused")


class TestTheDefaultBuffers:
    def test_a_client_without_an_override_returns_the_whole_body_as_lines(self):
        client = _BufferingClient(b"data: a\n\ndata: b\r\n")
        lines = list(client.post_json_lines("https://x", {"q": 1}, headers={"A": "1"}))
        assert lines == [b"data: a", b"", b"data: b"]
        assert client.posted == [("https://x", {"q": 1}, {"A": "1"})]


class TestUrllibStreams:
    def test_lines_arrive_one_at_a_time_without_their_line_endings(self, monkeypatch):
        resp = _StreamResp([b"data: 1\r\n", b"\n", b"data: [DONE]\n"])
        sent: dict = {}

        def fake(req, timeout=None):
            sent["req"], sent["timeout"] = req, timeout
            return resp

        monkeypatch.setattr(urllib.request, "urlopen", fake)
        stream = _client().post_json_lines(
            "https://x/chat", {"stream": True}, headers={"Accept": "text/event-stream"}
        )
        assert next(stream) == b"data: 1"
        assert list(stream) == [b"", b"data: [DONE]"]
        req = sent["req"]
        assert req.get_method() == "POST"
        assert json.loads(req.data) == {"stream": True}
        assert req.get_header("Content-type") == "application/json"
        assert req.get_header("Accept") == "text/event-stream"
        assert sent["timeout"] == 60
        assert resp.closed is True

    def test_a_timeout_overrides_the_client_default(self, monkeypatch):
        seen: dict = {}

        def fake(req, timeout=None):
            seen["timeout"] = timeout
            return _StreamResp([])

        monkeypatch.setattr(urllib.request, "urlopen", fake)
        list(_client().post_json_lines("https://x", {}, timeout=300))
        assert seen["timeout"] == 300

    def test_nothing_is_sent_until_the_first_line_is_asked_for(self, monkeypatch):
        calls = {"n": 0}

        def fake(req, timeout=None):
            calls["n"] += 1
            return _StreamResp([b"x"])

        monkeypatch.setattr(urllib.request, "urlopen", fake)
        stream = _client().post_json_lines("https://x", {})
        assert calls["n"] == 0
        next(stream)
        assert calls["n"] == 1

    def test_closing_early_closes_the_response(self, monkeypatch):
        resp = _StreamResp([b"a", b"b", b"c"])
        monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=None: resp)
        stream = _client().post_json_lines("https://x", {})
        assert next(stream) == b"a"
        stream.close()  # type: ignore[attr-defined]
        assert resp.closed is True

    def test_opening_retries_a_429_like_any_post(self, monkeypatch):
        calls = {"n": 0}

        def fake(req, timeout=None):
            calls["n"] += 1
            if calls["n"] == 1:
                raise _http_error(429)
            return _StreamResp([b"ok"])

        monkeypatch.setattr(urllib.request, "urlopen", fake)
        assert list(_client().post_json_lines("https://x", {})) == [b"ok"]
        assert calls["n"] == 2

    def test_opening_never_retries_a_5xx_on_a_post(self, monkeypatch):
        calls = {"n": 0}

        def fake(req, timeout=None):
            calls["n"] += 1
            raise _http_error(503)

        monkeypatch.setattr(urllib.request, "urlopen", fake)
        with pytest.raises(ProviderError) as info:
            list(_client().post_json_lines("https://x", {}))
        assert info.value.status_code == 503
        assert calls["n"] == 1

    def test_a_failure_mid_stream_raises_and_is_not_retried(self, monkeypatch):
        calls = {"n": 0}
        resp = _StreamResp([b"a", b"b"], fail_after=1)

        def fake(req, timeout=None):
            calls["n"] += 1
            return resp

        monkeypatch.setattr(urllib.request, "urlopen", fake)
        stream = _client().post_json_lines("https://x", {})
        assert next(stream) == b"a"
        with pytest.raises(ProviderError, match="Network error"):
            next(stream)
        assert calls["n"] == 1
        assert resp.closed is True


class _SpyLimiter:
    """Records when a permit is taken and given back."""

    def __init__(self) -> None:
        self.events: list[str] = []

    @contextmanager
    def permit(self):
        self.events.append("acquire")
        try:
            yield
        finally:
            self.events.append("release")


class _LinesInner(_BufferingClient):
    def post_json_lines(self, url, payload, *, headers=None, timeout=None):
        self.posted.append((url, payload, headers, timeout))
        yield from (b"a", b"b", b"c")


class TestThrottledStreams:
    def test_the_permit_is_held_for_the_whole_stream(self):
        limiter = _SpyLimiter()
        inner = _LinesInner(b"")
        client = ThrottledHttpClient(inner, limiter)  # type: ignore[arg-type]
        stream = client.post_json_lines(
            "https://x", {"q": 1}, headers={"A": "1"}, timeout=9
        )
        assert limiter.events == []  # lazy: no permit before the first line
        assert next(stream) == b"a"
        assert limiter.events == ["acquire"]
        assert list(stream) == [b"b", b"c"]
        assert limiter.events == ["acquire", "release"]
        assert inner.posted == [("https://x", {"q": 1}, {"A": "1"}, 9)]

    def test_closing_early_gives_the_permit_back(self):
        limiter = _SpyLimiter()
        client = ThrottledHttpClient(_LinesInner(b""), limiter)  # type: ignore[arg-type]
        stream = client.post_json_lines("https://x", {})
        next(stream)
        stream.close()  # type: ignore[attr-defined]
        assert limiter.events == ["acquire", "release"]

    def test_it_streams_through_the_real_urllib_client(self, monkeypatch):
        monkeypatch.setattr(
            urllib.request,
            "urlopen",
            lambda req, timeout=None: _StreamResp([b"data: x\n", b"data: [DONE]\n"]),
        )
        limiter = _SpyLimiter()
        client = ThrottledHttpClient(_client(), limiter)  # type: ignore[arg-type]
        assert list(client.post_json_lines("https://x", {})) == [
            b"data: x",
            b"data: [DONE]",
        ]
        assert limiter.events == ["acquire", "release"]
