"""Tests for :class:`UserToolSource`: one tool as it lives on disk."""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.tools import (
    UserToolSource,
)


class TestUserToolSource:
    def test_the_prompt_round_trips_through_the_file_text(self):
        source = UserToolSource(slug="ext", code="X = 1\n", prompt="take the extension")

        parsed = UserToolSource.parse("ext", source.render())

        assert parsed.prompt == "take the extension"
        assert parsed.code == "X = 1\n"

    def test_a_multiline_prompt_survives(self):
        prompt = "line one\nline two"

        parsed = UserToolSource.parse(
            "ext", UserToolSource(slug="ext", code="X = 1", prompt=prompt).render()
        )

        assert parsed.prompt == prompt

    def test_rerendering_does_not_stack_headers(self):
        first = UserToolSource(slug="ext", code="X = 1", prompt="a").render()

        second = UserToolSource(slug="ext", code=first, prompt="b").render()

        assert second.count("omnia-user-tool:") == 1
        assert UserToolSource.parse("ext", second).prompt == "b"

    def test_a_hand_written_file_without_a_header_still_loads(self):
        parsed = UserToolSource.parse("ext", "X = 1\n")

        assert parsed.prompt == ""
        assert parsed.code == "X = 1\n"

    def test_a_corrupt_header_costs_only_the_prompt(self):
        parsed = UserToolSource.parse("ext", "# omnia-user-tool: {not json\nX = 1\n")

        assert parsed.prompt == ""
        assert parsed.code == "X = 1\n"
