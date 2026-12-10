"""What a grade was read off (ADR-094)."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.core.reviewer.ease_pipeline import GradeSource


class TestGradeSource:
    def test_the_stored_values_never_change(self):
        assert [s.value for s in GradeSource] == ["typed", "choice", "spoken", "button"]

    def test_it_reads_from_its_stored_value(self):
        assert GradeSource("choice") is GradeSource.CHOICE

    def test_every_source_has_a_label_in_both_languages(self):
        for source in GradeSource:
            assert source.label and source.label.vi

    def test_the_label_follows_the_interface_language(self):
        assert i18n.tr(GradeSource.TYPED.label) == "a typed answer"
