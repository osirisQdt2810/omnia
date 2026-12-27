"""``SpokenText``: a voice reads sb and sth in full."""

from __future__ import annotations

import pytest

from omnia.plugins.intelligence.smart_notes.engine.voice import SpokenText


class TestSpokenText:
    @pytest.mark.parametrize(
        ("written", "read"),
        [
            ("attribute sth to sb", "attribute something to someone"),
            ("put pressure on sb/sth", "put pressure on someone or something"),
            ("look after So/Sth", "look after someone or something"),
            ("change st into st", "change something into something"),
            ("in sb's shoes, not sb’s", "in someone's shoes, not someone’s"),
            ("make s.o. laugh", "make someone laugh"),
        ],
    )
    def test_the_short_forms_are_read_in_full(self, written, read):
        assert SpokenText.for_voice(written, "en-US") == read

    @pytest.mark.parametrize(
        "text", ["So far so good.", "Main st. on the 21st", "St. Helens", "S.O.S."]
    )
    def test_other_words_stay(self, text):
        assert SpokenText.for_voice(text, "en") == text

    def test_a_voice_of_another_language_gets_the_text_as_it_is(self):
        assert SpokenText.for_voice("đưa sth", "vi") == "đưa sth"
        assert SpokenText.for_voice("sth", None, "de-DE-KatjaNeural") == "sth"

    def test_a_voice_that_names_no_language_reads_them_in_full(self):
        assert SpokenText.for_voice("do sth", None, "af_heart") == "do something"
