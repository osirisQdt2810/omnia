"""Renamed and removed fields: which apply to a note type, and which note takes what content."""

from __future__ import annotations

import pytest

from omnia.core.language.notes import AudioTag
from omnia.plugins.samples.sample_library.install.retired_fields import (
    AudioCarry,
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


class TestHtml5AudioCarry:
    """``carry: html5_audio`` (ADR-102): the audio field becomes an ``<audio>`` element."""

    _CARRY = AudioCarry("Word (audio)", "Word (audio filename)")

    @pytest.mark.parametrize(
        ("audio", "filename", "expected"),
        [
            ("[sound:a.mp3]", "a.mp3", AudioTag.html5("a.mp3")),
            ("[sound:a.mp3]", "", AudioTag.html5("a.mp3")),
            ("", "b b.mp3", AudioTag.html5("b b.mp3")),
            ("<br>", "x&amp;y.mp3", AudioTag.html5("x&y.mp3")),
            ("say [sound:a.mp3]", "a.mp3", f"say {AudioTag.html5('a.mp3')}"),
            (AudioTag.html5("c.mp3"), "c.mp3", None),
            ("", "", None),
            ("plain words", "d.mp3", None),
            # A bare ``omnia-…`` name with nothing wrapping it — a version before every audio
            # row embedded its own clip (ADR-102) could leave one — becomes its own element,
            # from ITSELF rather than ``source``: the file it already names is the one that
            # exists, never the filename field's (which may hold a different file, or none).
            (
                "omnia-1-Word (audio).mp3",
                "e.mp3",
                AudioTag.html5("omnia-1-Word (audio).mp3"),
            ),
            (
                "<!--omnia:78c5aa-->omnia-1-Word (audio)-52dea8.mp3",
                "",
                AudioTag.html5("omnia-1-Word (audio)-52dea8.mp3"),
            ),
            # Narrow on purpose: neither our prefix nor a recognised extension alone is enough,
            # so a learner's own short note is never mistaken for an orphaned filename.
            ("not-ours-1-Word (audio).mp3", "e.mp3", None),
            ("omnia-1-Word (audio).pdf", "e.mp3", None),
        ],
    )
    def test_each_note_converts_once(self, audio, filename, expected):
        assert self._CARRY.carried(audio, filename) == expected

    def test_resolve_makes_an_audio_carry(self):
        retired = RetiredFields(
            removals=(
                FieldRemoval("Word (audio filename)", "Word (audio)", "html5_audio"),
            )
        )

        changes = retired.resolve(["Word", "Word (audio)", "Word (audio filename)"])

        assert changes.removed == ("Word (audio filename)",)
        assert changes.carries == (self._CARRY,)
        assert isinstance(changes.carries[0], AudioCarry)

    def test_successors_name_renames_and_audio_removals_only(self):
        retired = RetiredFields(
            renames=(FieldRename("Old", "New"),),
            removals=(
                FieldRemoval("Word (audio filename)", "Word (audio)", "html5_audio"),
                FieldRemoval("Gone", "Word"),
            ),
        )

        assert retired.successors() == {
            "Old": "New",
            "Word (audio filename)": "Word (audio)",
        }
