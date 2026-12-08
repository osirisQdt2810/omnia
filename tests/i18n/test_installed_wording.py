"""A model on an endpoint is *installed* (omnia-infer 0.8), never "served": no string the learner
reads says so, in either language — the source's pairs, and the in-app guides."""

from __future__ import annotations

import re

import pytest

from tests.conftest import REPO_ROOT
from tests.i18n.i18n_collect import Inventory

#: The words of the selection omnia-infer 0.8 dropped: a server "served" what was picked.
_ENGLISH = re.compile(r"\b(served|serving)\b", re.IGNORECASE)
_VIETNAMESE = "đang phục vụ"


@pytest.fixture(scope="module")
def pairs() -> list:
    return Inventory.build().pairs


class TestTheInstalledWording:
    def test_no_string_the_learner_reads_says_served(self, pairs):
        found = [
            f"{pair.file}:{pair.line}: {pair.en[:80]!r}"
            for pair in pairs
            if _ENGLISH.search(pair.en) or _VIETNAMESE in pair.vi.lower()
        ]

        assert found == []

    def test_no_guide_says_served(self):
        guides = REPO_ROOT / "docs" / "guidance"
        found = [
            f"{path.relative_to(REPO_ROOT)}:{number}"
            for path in sorted(guides.rglob("*.md"))
            for number, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), 1
            )
            if _ENGLISH.search(line) or _VIETNAMESE in line.lower()
        ]

        assert found == []
