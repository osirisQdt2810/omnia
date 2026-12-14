"""Tests for the ``openrouter`` entry: its request quirks and its parser (:class:`OpenRouterSource`)."""

from __future__ import annotations

import pytest
from review_gate.findings.parser import MalformedOutputError
from review_gate.sources.models.base import LlmSettings
from review_gate.sources.models.diff.chunks import ChunkPlanner
from review_gate.sources.models.diff.patch import FilePatch
from review_gate.sources.models.providers.openrouter import (
    OpenRouterParser,
    OpenRouterSource,
)

from tests.scripts.ci.review_gate.fakes import (
    HEAD,
    PATCH,
    PATH,
    FakePullRequest,
    FakeTransport,
    answer,
    finding,
    recorded_answer,
)

CHUNK = ChunkPlanner(10_000).plan([FilePatch(PATH, "modified", PATCH)])[0]


class TestTheParser:
    def test_its_recorded_answer_finds_the_three_planted_bugs(self):
        parsed = OpenRouterParser().parse(recorded_answer("openrouter"), CHUNK)
        assert [(f.line, f.severity) for f in parsed.findings] == [
            (5, "Critical"),
            (8, "Major"),
            (11, "Critical"),
        ]

    def test_json_inside_reasoning_or_prose_is_found(self):
        text = (
            "<think>Line 5 looks bad {not json}.</think>\nHere is my review:\n"
            '{"findings": [{"path": "app/users.py", "line": 5, "severity": "important",'
            ' "title": "SQL injection"}]}\nHope this helps.'
        )
        parsed = OpenRouterParser().parse(answer(text), CHUNK)
        assert [(f.line, f.severity) for f in parsed.findings] == [(5, "Major")]

    def test_prose_without_json_is_still_malformed(self):
        with pytest.raises(MalformedOutputError):
            OpenRouterParser().parse(answer("All good, no findings."), CHUNK)

    @pytest.mark.parametrize(
        ("word", "severity"),
        [
            ("blocker", "Critical"),
            ("important", "Major"),
            ("high", "Major"),
            ("moderate", "Minor"),
            ("suggestion", "Minor"),
            ("style", "Trivial"),
            ("nit", "Trivial"),
        ],
    )
    def test_free_model_words_map_to_the_four_severities(self, word, severity):
        assert OpenRouterParser().severity(word) == severity


class TestTheRequest:
    def test_no_response_format_and_the_caller_headers(self):
        transport = FakeTransport(answer({"findings": [finding(8, "Minor")]}))
        settings = LlmSettings(keys={"OPENROUTER_API_KEY": "k"})
        OpenRouterSource(FakePullRequest(), HEAD, settings, transport)()
        url, headers, body = transport.requests[0]
        assert url == "https://openrouter.ai/api/v1/chat/completions"
        assert body["model"].endswith(":free")
        assert "response_format" not in body
        assert headers["X-Title"] == "Omnia review gate"
