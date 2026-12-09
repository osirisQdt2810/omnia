"""Tools another plugin publishes for Smart Notes: listed, run and withdrawn like its own."""

from __future__ import annotations

from typing import Any, ClassVar

import pytest
from pydantic import BaseModel

from omnia.core.components import services
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    Empty,
    Produced,
    ToolError,
    ToolRequest,
    get_tool,
    registered_tools,
    tools_catalog,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.contributed import (
    TOOL_SERVICE_PREFIX,
)

_NAME = "demo_fix"


class _Params(BaseModel):
    source_field: str = ""


class _Contribution:
    name = _NAME
    label = "Demo fix"
    description = "Fixes the demo."
    kinds: ClassVar = frozenset({"text"})
    deterministic = False
    uses_provider = False
    required_params: ClassVar = frozenset({"source_field"})
    params_model = _Params

    def __init__(self, answer: Any = "fixed"):
        self.answer = answer

    def run(self, fields, params):
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    @staticmethod
    def referenced_fields(params):
        return [params.get("source_field", "")]

    @staticmethod
    def prefill():
        return {"Basic": [{"field": "Fixed", "params": {"source_field": "Front"}}]}


@pytest.fixture
def published():
    def publish(contribution):
        services.provide(TOOL_SERVICE_PREFIX + _NAME, contribution)
        return contribution

    yield publish
    services.revoke(TOOL_SERVICE_PREFIX + _NAME)


def _request(params=None):
    from types import SimpleNamespace

    return ToolRequest(
        rule=SimpleNamespace(), fields={"Front": "x"}, params=params or {}
    )


class TestListing:
    def test_a_published_tool_is_listed_and_a_withdrawn_one_is_not(self, published):
        assert _NAME not in registered_tools()
        published(_Contribution())
        assert _NAME in registered_tools()
        services.revoke(TOOL_SERVICE_PREFIX + _NAME)
        assert get_tool(_NAME) is None

    def test_it_declares_what_its_contribution_says(self, published):
        published(_Contribution())
        cls = get_tool(_NAME)

        assert cls.kinds == frozenset({"text"})
        assert cls.required_params == frozenset({"source_field"})
        assert cls.reads_prompt({}) is False
        assert cls.referenced_fields({"source_field": "Front"}) == ["Front"]

    def test_the_catalog_carries_its_prefill(self, published):
        published(_Contribution())

        entry = next(e for e in tools_catalog(ctx=None) if e["name"] == _NAME)

        assert entry["prefill"]["Basic"][0]["params"] == {"source_field": "Front"}
        assert entry["required_params"] == ["source_field"]

    def test_a_builtin_has_no_prefill(self):
        entry = next(e for e in tools_catalog(ctx=None) if e["name"] == "cloze")

        assert entry["prefill"] == {}


class TestRunning:
    def test_its_text_is_produced(self, published):
        published(_Contribution("I agree."))

        outcome = get_tool(_NAME)().run(_request(), ctx=None)

        assert isinstance(outcome, Produced) and outcome.result.text == "I agree."

    def test_nothing_made_falls_through(self, published):
        published(_Contribution(""))

        assert isinstance(get_tool(_NAME)().run(_request(), ctx=None), Empty)

    def test_a_failure_is_a_tool_error_with_its_words(self, published):
        published(_Contribution(RuntimeError("no key")))

        with pytest.raises(ToolError, match="no key"):
            get_tool(_NAME)().run(_request(), ctx=None)
