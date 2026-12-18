"""Each part's form, from Memory Stages' decision (:class:`PartForms`)."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    PartForms,
)


class TestPartForms:
    def test_every_part_in_the_decided_form(self):
        assert PartForms.of("cue", 3) == ("cue", "cue", "cue")

    def test_without_memory_stages_each_part_is_said(self):
        assert PartForms.of("", 2) == ("say", "say")
        assert PartForms.of("level-9", 2) == ("say", "say")

    def test_the_weakest_part_one_form_easier(self):
        assert PartForms.of("type", 3, weakest=1) == ("type", "cue", "type")
        assert PartForms.of("cue", 2, weakest=0) == ("choice", "cue")
        assert PartForms.of("choice", 2, weakest=0) == ("choice", "choice")

    def test_a_weakest_part_out_of_range_changes_nothing(self):
        assert PartForms.of("type", 2, weakest=5) == ("type", "type")
