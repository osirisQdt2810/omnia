"""Tests for :class:`UserToolStore`: ``user_files/tools/``."""

from __future__ import annotations

import pytest

from omnia.plugins.intelligence.smart_notes.engine.tools import (
    UserToolError,
    UserToolSource,
)


class TestUserToolStore:
    def test_write_then_read_round_trips(self, store):
        store.write(UserToolSource(slug="ext", code="X = 1", prompt="p"))

        assert store.read("ext").code == "X = 1"
        assert store.read("ext").prompt == "p"

    def test_reading_an_absent_tool_is_none(self, store):
        assert store.read("nope") is None

    def test_listing_is_sorted_and_skips_non_slug_files(self, store):
        store.write(UserToolSource(slug="beta", code="X = 1"))
        store.write(UserToolSource(slug="alpha", code="X = 1"))
        (store.directory / "__init__.py").write_text("", encoding="utf-8")
        (store.directory / "notes.txt").write_text("hi", encoding="utf-8")

        assert [source.slug for source in store.list()] == ["alpha", "beta"]

    def test_delete_reports_whether_it_existed(self, store):
        store.write(UserToolSource(slug="ext", code="X = 1"))

        assert store.delete("ext") is True
        assert store.delete("ext") is False

    def test_a_bad_slug_cannot_escape_the_directory(self, store):
        with pytest.raises(UserToolError):
            store.path_for("../outside")
