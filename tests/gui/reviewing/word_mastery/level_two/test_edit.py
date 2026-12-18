"""A card template's Level 2 as the page posts it, read against what is stored (LevelTwoEdit)."""

from __future__ import annotations

import pytest

from omnia.gui.reviewing.word_mastery.level_two import LevelTwoEdit
from omnia.plugins.reviewing.word_mastery.stages.forms import FormTicks
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import LevelTwoSpec


class TestWhatASaveWrites:
    def test_the_page_edits_the_entry_in_days_and_percent(self):
        shown = LevelTwoEdit.shown(LevelTwoSpec(), FormTicks())

        assert (shown["entry_stability_days"], shown["entry_retrievability"]) == (
            30.0,
            90.0,
        )

    def test_nothing_when_it_reads_as_stored(self):
        spec = LevelTwoSpec()

        assert (
            LevelTwoEdit(LevelTwoEdit.shown(spec, FormTicks()), spec, {}).changed()
            is None
        )

    def test_a_number_is_clamped_and_converted(self):
        spec = LevelTwoSpec()
        posted = {**LevelTwoEdit.shown(spec, FormTicks()), "entry_retrievability": 150}

        table = LevelTwoEdit(posted, spec, {}).changed()

        assert table is not None and table["entry_retrievability"] == pytest.approx(1.0)

    def test_an_unreadable_number_keeps_the_stored_one(self):
        spec = LevelTwoSpec()
        posted = {
            **LevelTwoEdit.shown(spec, FormTicks()),
            "entry_stability_days": "x",
            "move_up_after": 3,
        }

        table = LevelTwoEdit(posted, spec, {}).changed()

        assert table is not None
        assert table["entry_stability_days"] == 30.0 and table["move_up_after"] == 3


class TestItsOwnTicks:
    """Level 2's ticks: shown as Level 1's until it has its own, stored once they differ."""

    def test_a_level_two_without_ticks_shows_level_ones(self):
        shown = LevelTwoEdit.shown(LevelTwoSpec(), FormTicks(choice=False))

        assert shown["forms"] == {"choice": False, "cue": True, "type": True}

    def test_ticks_equal_to_level_ones_stay_unstored(self):
        level_one = FormTicks(choice=False)
        posted = LevelTwoEdit.shown(LevelTwoSpec(), level_one)

        edit = LevelTwoEdit(posted, LevelTwoSpec(), {}, level_one=level_one)

        assert edit.changed() is None

    def test_level_one_changing_alone_keeps_level_twos_ticks(self):
        posted = LevelTwoEdit.shown(LevelTwoSpec(), FormTicks())

        edit = LevelTwoEdit(
            posted, LevelTwoSpec(), {"x": 1}, level_one=FormTicks(type=False)
        )

        assert edit.changed() == {
            "x": 1,
            "forms": {"choice": True, "cue": True, "type": True},
        }

    def test_its_own_ticks_change_when_posted(self):
        spec = LevelTwoSpec(forms=FormTicks())
        posted = {
            **LevelTwoEdit.shown(spec, FormTicks()),
            "forms": {"choice": False},
        }

        table = LevelTwoEdit(posted, spec, {}).changed()

        assert table == {"forms": {"choice": False, "cue": True, "type": True}}
