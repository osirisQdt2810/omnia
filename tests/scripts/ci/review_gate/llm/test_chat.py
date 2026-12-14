"""Tests for one OpenAI-compatible endpoint and why a call failed (:class:`ChatClient`)."""

from __future__ import annotations

import pytest
from review_gate.llm.chat import ChatClient, ProviderError

from tests.scripts.ci.review_gate.llm.fakes import FakeTransport

KEY = "test-key-value"


def client(transport: FakeTransport, **options) -> ChatClient:
    return ChatClient("https://llm.example.com/v1/", KEY, transport, **options)


class TestARequest:
    def test_it_posts_the_body_with_the_key_and_an_agent(self):
        transport = FakeTransport({"choices": []})
        assert client(transport).complete({"model": "m"}) == {"choices": []}
        url, headers, body = transport.requests[0]
        assert url == "https://llm.example.com/v1/chat/completions"
        assert headers["Authorization"] == f"Bearer {KEY}"
        # Cloudflare refuses urllib's default agent (error 1010).
        assert headers["User-Agent"].startswith("omnia-review-gate")
        assert body == {"model": "m"}


class TestWhyItFailed:
    @pytest.mark.parametrize(
        ("answer", "reason"),
        [
            (
                (429, {"error": {"message": "Resource exhausted"}}),
                "rate limited or out of quota (429)",
            ),
            (
                (503, [{"error": {"code": 503, "message": "high demand"}}]),
                "server error (503): high demand",
            ),
            (
                (400, {"error": {"message": "Request too large: token limit"}}),
                "quota or token limit (400)",
            ),
            ((404, {"error": {"message": "model not found"}}), "request refused (404)"),
            ((200, b"<html>"), "unreadable answer"),
            (TimeoutError("slow"), "timed out after 120 s"),
            (OSError("no route"), "network error"),
        ],
    )
    def test_every_failure_is_a_provider_failure_with_a_reason(self, answer, reason):
        with pytest.raises(
            ProviderError, match=reason.replace("(", r"\(").replace(")", r"\)")
        ):
            client(FakeTransport(answer)).complete({})

    def test_the_reason_never_shows_the_key_or_an_account_id(self):
        message = f"Limit reached in organization `org_01abcdef123456` for {KEY[:4]}"
        with pytest.raises(ProviderError) as failure:
            client(FakeTransport((429, {"error": {"message": message}}))).complete({})
        assert "org_01abcdef123456" not in str(failure.value)
        assert KEY not in str(failure.value)


class TestAShortWait:
    def test_a_429_asking_for_a_short_wait_is_waited_for(self):
        waits: list[float] = []
        transport = FakeTransport(
            (429, {"error": {"message": "TPM"}}, {"retry-after": "12"}), {"ok": 1}
        )
        answer = client(transport, retry_after_max=30, sleep=waits.append).complete({})
        assert answer == {"ok": 1}
        assert waits == [12.5]

    def test_a_long_wait_or_none_allowed_fails_at_once(self):
        transport = FakeTransport(
            (429, {"error": {"message": "RPD"}}, {"Retry-After": "3600"})
        )
        with pytest.raises(ProviderError):
            client(transport, retry_after_max=30, sleep=lambda _: None).complete({})
        transport = FakeTransport(
            (429, {"error": {"message": "x"}}, {"retry-after": "1"})
        )
        with pytest.raises(ProviderError):
            client(transport).complete({})  # retry_after_max 0: never waits
