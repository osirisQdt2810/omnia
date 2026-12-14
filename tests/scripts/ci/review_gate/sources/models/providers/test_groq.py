"""Tests for the ``groq`` entry: its request quirks and its parser (:class:`GroqSource`)."""

from __future__ import annotations

import pytest
from review_gate.sources.models.base import LlmSettings
from review_gate.sources.models.diff.chunks import ChunkPlanner
from review_gate.sources.models.diff.patch import FilePatch
from review_gate.sources.models.providers.groq import GroqParser, GroqSource
from review_gate.verdict.outcome import BLOCKING

from tests.scripts.ci.review_gate.fakes import (
    HEAD,
    PATCH,
    PATH,
    FakePullRequest,
    FakeTransport,
    answer,
    recorded_answer,
)

CHUNK = ChunkPlanner(10_000).plan([FilePatch(PATH, "modified", PATCH)])[0]
SETTINGS = LlmSettings(keys={"GROQ_API_KEY": "k"})


class TestTheParser:
    def test_its_recorded_answer_is_read_and_its_reasoning_ignored(self):
        recorded = recorded_answer("groq")
        assert recorded["choices"][0]["message"]["reasoning"]
        parsed = GroqParser().parse(recorded, CHUNK)
        assert [(f.line, f.severity) for f in parsed.findings] == [
            (5, "Major"),
            (11, "Major"),
        ]

    @pytest.mark.parametrize(
        ("word", "severity"),
        [
            ("critical", "Critical"),
            ("high", "Major"),
            ("error", "Major"),
            ("medium", "Minor"),
            ("warning", "Minor"),
            ("low", "Trivial"),
            ("info", "Trivial"),
            ("nitpick", "Trivial"),
        ],
    )
    def test_gpt_oss_words_map_to_the_four_severities(self, word, severity):
        assert GroqParser().severity(word) == severity


class TestTheRequest:
    def test_it_names_max_completion_tokens_and_a_low_reasoning_effort(self):
        transport = FakeTransport(answer({"findings": []}))
        GroqSource(FakePullRequest(), HEAD, SETTINGS, transport)()
        url, _, body = transport.requests[0]
        assert url == "https://api.groq.com/openai/v1/chat/completions"
        assert body["model"] == "openai/gpt-oss-120b"
        assert "max_tokens" not in body and body["max_completion_tokens"] == 3_000
        assert body["reasoning_effort"] == "low"

    def test_its_minute_window_is_waited_out(self):
        waits: list[float] = []
        transport = FakeTransport(
            (429, {"error": {"message": "TPM"}}, {"retry-after": "31.3"}),
            recorded_answer("groq"),
        )
        source = GroqSource(
            FakePullRequest(), HEAD, SETTINGS, transport, sleep=waits.append
        )
        assert source().verdict == BLOCKING
        assert waits == [31.8]
