"""A card template's Level 2 as the page posts it, read against what is stored (LevelTwoEdit)."""

from __future__ import annotations

import pytest

from omnia.gui.reviewing.word_mastery.level_two import LevelTwoEdit
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import LevelTwoSpec


class TestWhatASaveWrites:
    def test_the_page_edits_the_entry_in_days_and_percent(self):
        shown = LevelTwoEdit.shown(LevelTwoSpec())

        assert (shown["entry_stability_days"], shown["entry_retrievability"]) == (
            30.0,
            90.0,
        )

    def test_nothing_when_it_reads_as_stored(self):
        spec = LevelTwoSpec()

        assert LevelTwoEdit(LevelTwoEdit.shown(spec), spec, {}).changed() is None

    def test_a_number_is_clamped_and_converted(self):
        spec = LevelTwoSpec()
        posted = {**LevelTwoEdit.shown(spec), "entry_retrievability": 150}

        table = LevelTwoEdit(posted, spec, {}).changed()

        assert table is not None and table["entry_retrievability"] == pytest.approx(1.0)

    def test_an_unreadable_number_keeps_the_stored_one(self):
        spec = LevelTwoSpec()
        posted = {
            **LevelTwoEdit.shown(spec),
            "entry_stability_days": "x",
            "move_up_after": 3,
        }

        table = LevelTwoEdit(posted, spec, {}).changed()

        assert table is not None
        assert table["entry_stability_days"] == 30.0 and table["move_up_after"] == 3
