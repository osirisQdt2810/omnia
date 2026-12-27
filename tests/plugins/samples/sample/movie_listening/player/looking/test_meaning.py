"""What a model is asked about a word, and how its answer is read."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.llm.judging import ReplyError
from omnia.plugins.samples.sample.movie_listening.player.looking import (
    BOTH,
    ENGLISH,
    VIETNAMESE,
    Meaning,
    MeaningRequest,
)

_ASKED = {
    "text": " takes  ",
    "line": "The boat takes two bags.",
    "around": ["Hurry.", "Which ones?"],
}


class TestTheQuestion:
    def test_it_holds_the_line_and_the_ones_beside_it(self):
        request = MeaningRequest.of(_ASKED, VIETNAMESE)

        assert request.text == "takes"
        prompt = request.prompt()
        assert "The line: The boat takes two bags." in prompt
        assert "Hurry.\nWhich ones?" in prompt
        assert '"vi"' in prompt and '"en"' not in prompt

    def test_it_is_cut_to_size_and_reads_anything(self):
        request = MeaningRequest.of(
            {"text": "x" * 900, "line": None, "around": ["a"] * 90}, "klingon"
        )

        assert (len(request.text), request.line) == (120, "")
        assert len(request.around) == 4 and request.language == VIETNAMESE
        assert MeaningRequest.of({"text": "a", "around": 5}, ENGLISH).around == ()


class TestTheAnswer:
    def test_it_is_read_out_of_what_a_model_wrote_around_it(self):
        request = MeaningRequest.of(_ASKED, BOTH)

        found = request.read('Sure: {"vi": "chở được", "en": "can carry"} Done.')

        assert found == Meaning("chở được", "can carry")
        assert Meaning("", "x").payload() == {"en": "x"}

    @pytest.mark.parametrize("reply", ["chở được", '{"vi": ""}', '{"en": "carry"}'])
    def test_one_with_no_meaning_is_refused(self, reply):
        with pytest.raises(ReplyError):
            MeaningRequest.of(_ASKED, VIETNAMESE).read(reply)
