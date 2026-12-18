"""The learner's custom rules kept on this computer, named by their content."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.extraction.user_code import (
    ITEMS,
    CodeStore,
)


class TestTheStore:
    def test_write_then_read(self, tmp_path):
        store = CodeStore(tmp_path / "memory_stages")
        slug = store.write(ITEMS, "x = 1\n")
        assert slug.startswith("items-") and store.read(slug) == "x = 1\n"
        assert store.write(ITEMS, "x = 1\n") == slug

    def test_a_missing_or_foreign_name_reads_nothing(self, tmp_path):
        store = CodeStore(tmp_path)
        assert store.read("items-0000000000000000") is None
        assert store.read("../secrets") is None
        with pytest.raises(ValueError):
            store.path_for("../secrets")
