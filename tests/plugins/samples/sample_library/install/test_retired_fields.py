"""Renamed and removed fields: which apply to a note type, and which note takes what content."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample_library.install.retired_fields import (
    FieldCarry,
    FieldRemoval,
    FieldRename,
    RetiredChanges,
    RetiredFields,
)

RETIRED = RetiredFields(
    renames=(FieldRename("Synonyms (explained)", "Synonyms"),),
    removals=(
        FieldRemoval("Meaning (vi, formatted)", into="Meaning (vi)"),
        FieldRemoval("Relation (synonym)"),
    ),
)


class TestResolve:
    def test_an_old_note_type_gets_every_change_with_its_carries(self):
        fields = [
            "Word",
            "Meaning (vi)",
            "Meaning (vi, formatted)",
            "Synonyms",
            "synonyms (EXPLAINED)",
            "Relation (synonym)",
        ]

        assert RETIRED.resolve(fields) == RetiredChanges(
            renames=(FieldRename("synonyms (EXPLAINED)", "Synonyms"),),
            removed=("Synonyms", "Meaning (vi, formatted)", "Relation (synonym)"),
            carries=(
                FieldCarry("synonyms (EXPLAINED)", "Synonyms"),
                FieldCarry("Meaning (vi)", "Meaning (vi, formatted)"),
            ),
        )
        assert RETIRED.applies_to(fields)

    def test_a_current_note_type_gets_nothing(self):
        fields = ["Word", "Meaning (vi)", "Synonyms"]

        assert RETIRED.resolve(fields) == RetiredChanges()
        assert not RETIRED.applies_to(fields)

    def test_a_rename_with_nothing_in_the_way_removes_nothing(self):
        changes = RETIRED.resolve(["Word", "Synonyms (explained)"])

        assert changes.renames == (FieldRename("Synonyms (explained)", "Synonyms"),)
        assert changes.removed == () and changes.carries == ()

    def test_a_removal_whose_successor_is_missing_carries_nothing(self):
        changes = RETIRED.resolve(["Word", "Meaning (vi, formatted)"])

        assert changes.removed == ("Meaning (vi, formatted)",)
        assert changes.carries == ()

    def test_the_names_that_go_away(self):
        assert RETIRED.names() == (
            "Synonyms (explained)",
            "Meaning (vi, formatted)",
            "Relation (synonym)",
        )


class TestFieldCarry:
    @pytest.mark.parametrize(
        "target, source, takes",
        [
            ("", "kinh khủng", True),
            ("<br>", "kinh khủng", True),
            (" <div>&nbsp;</div>", "kinh khủng", True),
            ("kinh khủng, khủng khiếp", "<b><u>kinh khủng</u></b>, khủng khiếp", True),
            ("kinh khủng", "<b><u>sợ hãi</u></b>", False),
            ("long list", "short list", False),
            ("", "", False),
            ("", "<br>", False),
            ("same", "same", False),
            ('<img src="a.png">', "text", False),
            ("", '<img src="a.png">', True),
        ],
    )
    def test_the_target_takes_the_content_only_when_it_loses_nothing(
        self, target, source, takes
    ):
        assert FieldCarry.takes(target, source) is takes
