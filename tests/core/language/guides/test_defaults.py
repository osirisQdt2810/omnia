"""The learner's own value after a default a guide quotes, where they changed it."""

from __future__ import annotations

from typing import Any, Optional

import pytest

from omnia.core.language.guides import GuideDefaults

_PAGE = (
    "Relations unlock at **Unlock relations: word stability at least** (21 days by default)"
    "<!-- setting: word_mastery.unlock_stability_days --> and\n"
    "**Unlock relations: word recall at least** (85% by default)"
    "<!-- setting: word_mastery.unlock_retrievability -->. Then they come.\n"
)


def _values(**stored: Any) -> Any:
    """A reader over ``{field: (default, current)}``; any other setting is unreadable."""

    def read(component: str, field: str) -> Optional[tuple[Any, Any]]:
        return stored.get(field) if component == "word_mastery" else None

    return read


class TestMarkers:
    def test_each_names_its_component_field_and_the_default_before_it(self):
        markers = GuideDefaults.markers(_PAGE)

        assert [(m.component, m.field) for m in markers] == [
            ("word_mastery", "unlock_stability_days"),
            ("word_mastery", "unlock_retrievability"),
        ]
        assert markers[0].before.endswith("(21 days by default)")
        assert markers[1].before == (
            "**Unlock relations: word recall at least** (85% by default)"
        )
        assert _PAGE[: markers[1].end].endswith("unlock_retrievability -->")

    def test_another_hidden_note_is_not_a_marker(self):
        assert GuideDefaults.markers("(3 by default)<!-- a note -->") == []


class TestAnnotate:
    def test_a_changed_value_follows_its_marker(self):
        page = GuideDefaults(
            _values(
                unlock_stability_days=(21.0, 14.0), unlock_retrievability=(0.85, 0.85)
            )
        ).annotate(_PAGE)

        assert "unlock_stability_days --> (yours: 14 days) and\n" in page
        assert "unlock_retrievability -->. Then" in page

    def test_every_default_unchanged_leaves_the_page_as_it_is(self):
        values = _values(
            unlock_stability_days=(21.0, 21.0), unlock_retrievability=(0.85, 0.85)
        )

        assert GuideDefaults(values).annotate(_PAGE) == _PAGE

    def test_an_unreadable_setting_gets_no_note(self):
        assert GuideDefaults(_values()).annotate(_PAGE) == _PAGE


class TestNote:
    @pytest.mark.parametrize(
        ("before", "default", "current", "note"),
        [
            ("(21 days by default)", 21.0, 14.0, "(yours: 14 days)"),
            ("(21 days by default)", 21.0, 1.0, "(yours: 1 day)"),
            ("(21 days by default)", 21.0, 14.5, "(yours: 14.5 days)"),
            ("(85% by default)", 0.85, 0.8, "(yours: 80%)"),
            ("(85% by default)", 0.85, 0.825, "(yours: 82.5%)"),
            ("(70% by default)", 70, 65, "(yours: 65%)"),
            ("(0.85 by default)", 0.85, 0.8, "(yours: 0.80)"),
            ("(**Slow answer after**, 60 s by default)", 60000, 90000, "(yours: 90 s)"),
            ("(1.2× by default)", 1.2, 1.5, "(yours: 1.5×)"),
            ("(**Words unlocked per day**, 10 by default)", 10, 20, "(yours: 20)"),
            ("(mặc định 21 ngày)", 21.0, 14.0, "(của bạn: 14 ngày)"),
            ("(mặc định 85%)", 0.85, 0.9, "(của bạn: 90%)"),
            (
                "(**Trả lời chậm khi quá**, mặc định 60 giây)",
                60000,
                45000,
                "(của bạn: 45 giây)",
            ),
            ("(mặc định 10)", 10, 3, "(của bạn: 3)"),
        ],
    )
    def test_a_changed_value_is_written_as_the_default_is(
        self, before, default, current, note
    ):
        assert GuideDefaults.note(before, default, current) == note

    @pytest.mark.parametrize(
        ("before", "default", "current"),
        [
            ("(21 days by default)", 21.0, 21.0),  # equal
            ("(21 days by default)", 21.0, 21),  # equal, an int
            ("(85% by default)", 0.85, 0.8500000000001),  # equal as shown
        ],
    )
    def test_the_default_itself_gets_no_note(self, before, default, current):
        assert GuideDefaults.note(before, default, current) == ""

    @pytest.mark.parametrize(
        ("before", "default", "current"),
        [
            ("(21 days by default)", 21.0, "14"),  # not a number
            ("(on by default)", True, False),  # a switch
            ("(21 days by default)", True, 3),  # a bool default
            ("(0.8 of its interval by default)", 0.8, 0.5),  # a unit of many words
            (
                "(20 days by default)",
                21.0,
                14.0,
            ),  # the shown default is not the model's
            ("(60 s by default)", 60000, 60005),  # needs more decimals than it can show
            ("(3 by default)", 0, 2),  # a zero default cannot set the scale
            ("Shown as three.", 3, 4),  # no default before it
            (
                "(21 days by default) and more",
                21.0,
                14.0,
            ),  # not right before the marker
        ],
    )
    def test_a_value_it_cannot_write_confidently_gets_no_note(
        self, before, default, current
    ):
        assert GuideDefaults.note(before, default, current) == ""

    def test_a_zero_default_shown_as_zero_writes_the_value_as_is(self):
        assert GuideDefaults.note("(0 days by default)", 0, 3) == "(yours: 3 days)"
