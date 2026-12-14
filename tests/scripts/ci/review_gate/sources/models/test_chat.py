"""Tests for one OpenAI-compatible endpoint and why a call failed (:class:`ChatClient`)."""

from __future__ import annotations

import pytest
from review_gate.sources.models.chat import ChatClient, ProviderError

from tests.scripts.ci.review_gate.fakes import FakeTransport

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


#: Gemini's quota 429 as its OpenAI-compatible endpoint sends it (a one-item list, no header).
GEMINI_QUOTA = [
    {
        "error": {
            "code": 429,
            "message": (
                "You exceeded your current quota, please check your plan and billing"
                " details. For more information on this error, head to:"
                " https://ai.google.dev/gemini-api/docs/rate-limits. To monitor your"
                " current usage, head to: https://ai.dev/rate-limit.\n* Quota exceeded"
                " for metric: generativelanguage.googleapis.com/"
                "generate_content_free_tier_input_token_count, limit: 250000, model:"
                " gemini-3.5-flash\nPlease retry in 41.5s."
            ),
            "status": "RESOURCE_EXHAUSTED",
        }
    }
]


class TestGeminiQuota:
    def test_the_delay_in_the_body_is_waited_for(self):
        waits: list[float] = []
        transport = FakeTransport((429, GEMINI_QUOTA), {"ok": 1})
        answer = client(transport, retry_after_max=65, sleep=waits.append).complete({})
        assert answer == {"ok": 1} and waits == [42.0]

    def test_the_reason_keeps_the_limit_it_hit(self):
        with pytest.raises(ProviderError) as failure:
            client(FakeTransport((429, GEMINI_QUOTA))).complete({})
        reason = str(failure.value)
        assert "generate_content_free_tier_input_token_count, limit: 250000" in reason
        assert "https://" not in reason


class TestPacing:
    def make(self, now: list[float]) -> ChatClient:
        return client(
            FakeTransport(*[{"ok": 1}] * 5),
            tokens_per_minute=10_000,
            clock=lambda: now[0],
        )

    def test_no_limit_never_waits(self):
        paced = client(FakeTransport({"ok": 1}))
        paced.complete({}, 50_000)
        assert paced.delay(50_000) == 0

    def test_a_request_waits_until_the_minute_window_has_room(self):
        now = [100.0]
        paced = self.make(now)
        assert paced.delay(6_000) == 0
        paced.complete({}, 6_000)
        now[0] = 110.0
        assert paced.delay(3_000) == 0
        paced.complete({}, 3_000)
        now[0] = 120.0
        # 9 000 sent in the window: 6 000 more fits once the first leaves it (at 160).
        assert paced.delay(6_000) == 40.0
        now[0] = 161.0
        assert paced.delay(6_000) == 0
