"""Tests for user-tool naming: slugs and the ``user:`` namespace."""

from __future__ import annotations

import pytest

from omnia.plugins.intelligence.smart_notes.engine.tools import (
    UserToolError,
    is_user_tool,
    slugify,
    user_tool_name,
    validate_slug,
)


class TestSlugs:
    def test_slugify_makes_a_file_safe_name(self):
        assert slugify("Extract  the Extension!") == "extract-the-extension"

    def test_slugify_drops_leading_and_trailing_punctuation(self):
        assert slugify("  ...Audio ext...  ") == "audio-ext"

    def test_slugify_of_pure_punctuation_is_empty(self):
        assert slugify("///") == ""

    def test_validate_rejects_a_path_traversal(self):
        with pytest.raises(UserToolError):
            validate_slug("../../evil")

    def test_validate_rejects_upper_case(self):
        with pytest.raises(UserToolError):
            validate_slug("Ext")

    def test_validate_accepts_a_plain_slug(self):
        assert validate_slug("extract-ext") == "extract-ext"

    def test_user_names_are_namespaced(self):
        assert user_tool_name("ext") == "user:ext"
        assert is_user_tool("user:ext")
        assert not is_user_tool("cloze")
