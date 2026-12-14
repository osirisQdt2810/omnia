"""Tests for the ``gemini`` entry: its request quirks and its parser (:class:`GeminiSource`)."""

from __future__ import annotations

import pytest
from review_gate.sources.models.base import LlmSettings
from review_gate.sources.models.diff.chunks import ChunkPlanner
from review_gate.sources.models.diff.patch import FilePatch
from review_gate.sources.models.providers.gemini import GeminiParser, GeminiSource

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


class TestTheParser:
    def test_its_recorded_answer_finds_the_three_planted_bugs(self):
        parsed = GeminiParser().parse(recorded_answer("gemini"), CHUNK)
        assert [(f.line, f.severity) for f in parsed.findings] == [
            (5, "Critical"),
            (8, "Major"),
            (11, "Critical"),
        ]

    @pytest.mark.parametrize(
        ("word", "severity"),
        [
            ("critical", "Critical"),
            ("CRIT", "Critical"),
            ("high", "Major"),
            ("Major", "Major"),
            ("medium", "Minor"),
            ("minor", "Minor"),
            ("low", "Trivial"),
            ("nit", "Trivial"),
            ("trivial", "Trivial"),
        ],
    )
    def test_code_assist_words_map_to_the_four_severities(self, word, severity):
        assert GeminiParser().severity(word) == severity

    def test_its_own_field_names_are_read(self):
        item = {"file": PATH, "line_number": 8, "severity": "high", "title": "t"}
        parsed = GeminiParser().parse(answer({"findings": [item]}), CHUNK)
        assert [(f.path, f.line, f.severity) for f in parsed.findings] == [
            (PATH, 8, "Major")
        ]


class TestTheRequest:
    def test_it_asks_for_json_with_low_thinking_effort(self):
        transport = FakeTransport(answer({"findings": []}))
        GeminiSource(
            FakePullRequest(),
            HEAD,
            LlmSettings(keys={"GEMINI_API_KEY": "k"}),
            transport,
        )()
        url, _, body = transport.requests[0]
        assert (
            url
            == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        )
        assert body["model"] == "gemini-3.5-flash"
        assert body["reasoning_effort"] == "low"
        assert body["response_format"] == {"type": "json_object"}
