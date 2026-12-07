"""The tools of one run, and the check each call passes (``core/intelligence/assistant/agent/registry.py``)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.agent import ToolRegistry
from tests.core.intelligence.assistant.agent.scripted import (
    EchoTool,
    FailingTool,
    WritingTool,
    call,
)


class TestRegistering:
    def test_a_read_only_registry_refuses_a_tool_that_writes(self):
        registry = ToolRegistry(read_only=True)

        with pytest.raises(ValueError, match="not read-only"):
            registry.register(WritingTool())

        assert len(registry) == 0

    def test_a_writing_tool_is_allowed_where_writing_is(self):
        registry = ToolRegistry(read_only=False)

        registry.register(WritingTool())

        assert "delete_note" in registry

    def test_one_name_once(self):
        registry = ToolRegistry()
        registry.register(EchoTool())

        with pytest.raises(ValueError, match="already registered"):
            registry.register(EchoTool())

    def test_specs_follow_registration_and_the_allowed_names(self):
        registry = ToolRegistry()
        registry.register(EchoTool())
        registry.register(FailingTool())

        assert [s.name for s in registry.specs()] == ["echo", "broken"]
        assert [s.name for s in registry.specs({"broken"})] == ["broken"]


class TestChecking:
    @pytest.fixture
    def registry(self) -> ToolRegistry:
        registry = ToolRegistry()
        registry.register(EchoTool())
        return registry

    def test_a_good_call_passes(self, registry):
        assert registry.check(call("echo", {"word": "hi", "times": 2})) == ""

    def test_an_unknown_tool_names_the_ones_there_are(self, registry):
        said = registry.check(call("delete_everything"))

        assert "no tool named 'delete_everything'" in said and "echo" in said

    def test_malformed_json_says_so(self, registry):
        said = registry.check(call("echo", '{"word": '))

        assert "not valid JSON" in said

    def test_a_missing_required_argument_is_named(self, registry):
        assert "'word' is required" in registry.check(call("echo", {"times": 1}))

    @pytest.mark.parametrize(
        "arguments,said",
        [
            ({"word": 3}, "'word' must be a string"),
            ({"word": "a", "times": "2"}, "'times' must be a integer"),
            ({"word": "a", "times": True}, "'times' must be a integer"),
            ({"word": "a", "colour": "red"}, "no argument 'colour'"),
        ],
    )
    def test_wrong_arguments_are_named(self, registry, arguments, said):
        assert said in registry.check(call("echo", arguments))
