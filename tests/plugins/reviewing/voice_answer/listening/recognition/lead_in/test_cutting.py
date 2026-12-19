"""A sentence cut right before the answer's first occurrence, its end kept within a limit."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition.lead_in import (
    LeadInCut,
)

POUNCE = "The cat was hiding in the bushes, ready to pounce."


class TestBefore:
    def test_the_sentence_is_cut_right_before_the_answer_with_no_ellipsis(self):
        assert LeadInCut(["pounce"]).before(POUNCE) == (
            "The cat was hiding in the bushes, ready to"
        )

    def test_a_word_form_of_the_answer_cuts_there_case_ignored(self):
        cut = LeadInCut(["pounce"])
        assert cut.before("The cat POUNCED on the mouse.") == "The cat"
        assert cut.before("It keeps pouncing.") == "It keeps"

    def test_the_first_occurrence_cuts_and_any_accepted_answer_counts(self):
        cut = LeadInCut(["leap", "spring"])
        assert cut.before("Deer spring up and leap away.") == "Deer"

    def test_a_phrase_answer_cuts_where_its_words_follow_one_another(self):
        cut = LeadInCut(["knitting needle"])
        assert cut.before("She dropped a knitting needle.") == "She dropped a"

    def test_an_opening_quote_or_bracket_is_left_out(self):
        assert LeadInCut(["pounce"]).before('He shouted "Pounce!"') == "He shouted"

    def test_line_breaks_read_as_spaces(self):
        assert LeadInCut(["pounce"]).before("Ready\nto pounce") == "Ready to"

    def test_no_occurrence_is_none_and_one_at_the_start_is_empty(self):
        cut = LeadInCut(["pounce"])
        assert cut.before("The cat sat still.") is None
        assert cut.before("Pounce on it!") == ""


class TestTail:
    def test_a_short_text_is_kept_whole(self):
        assert LeadInCut.tail("ready to", 450) == "ready to"

    def test_a_long_text_keeps_its_end_from_a_whole_word(self):
        assert LeadInCut.tail("alpha beta gamma delta", 12) == "gamma delta"
        assert LeadInCut.tail("alpha beta gamma delta", 11) == "gamma delta"
        assert LeadInCut.tail("alpha beta gamma delta", 10) == "delta"

    def test_no_room_or_no_whole_word_is_empty(self):
        assert LeadInCut.tail("alpha beta", 0) == ""
        assert LeadInCut.tail("alphabet", 3) == ""
