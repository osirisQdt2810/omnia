"""The reply: a tick needs the learner's own words, and a better version keeps some of them."""

from __future__ import annotations

import dataclasses
import json

import pytest

from omnia.core.intelligence.providers.llm import ReplyError
from omnia.plugins.samples.sample.shared_features.teacher_note.asking import (
    NoteReply,
    NoteRequest,
)
from omnia.plugins.samples.sample.shared_features.teacher_note.config import (
    NoteStyle,
)

_REQUEST = NoteRequest(
    "How long have you lived there?",
    ("Answers first", "Adds a detail"),
    "I live there since three years, near the river.",
)


def _reply(*checks, **more) -> str:
    said = {"good": "Quick.", "fix": "Say “I've lived”.", "better": "", **more}
    rows = [{"met": met, "quote": quote} for met, quote in checks]
    return json.dumps({"checks": rows, **said})


def _parse(reply: str) -> NoteReply:
    return NoteReply.parse(reply, _REQUEST)


class TestTheTicks:
    def test_each_with_the_words_that_show_it(self):
        note = _parse(_reply((True, "since three years"), (False, "")))

        assert note.ticks == (True, False) and note.error == ""
        assert (note.good, note.fix) == ("Quick.", "Say “I've lived”.")

    @pytest.mark.parametrize(
        "quote", ["I live there … near the river.", "“Near the River”"]
    )
    def test_a_quote_with_words_left_out_or_other_marks_is_theirs(self, quote):
        assert _parse(_reply((True, quote), (False, ""))).ticks == (True, False)

    @pytest.mark.parametrize("quote", ["", "...", "I have lived there"])
    def test_a_tick_with_no_words_of_theirs_is_not_believed(self, quote):
        note = _parse(_reply((True, quote), (True, "near the river")))

        assert note.ticks is None and "yours to set" in note.error
        assert note.fix, "what it advised is still worth reading"

    @pytest.mark.parametrize("met", ["yes", 1, None])
    def test_only_true_is_a_tick(self, met):
        assert _parse(_reply((met, "near the river"), (False, ""))).ticks[0] is False

    @pytest.mark.parametrize(
        "reply", ["sorry", '{"checks": []}', '{"checks": "all"}', _reply((True, "I"))]
    )
    def test_a_reply_that_does_not_answer_each_check_is_an_error(self, reply):
        with pytest.raises(ReplyError):
            _parse(reply)


class TestTheBetterVersion:
    def test_it_keeps_the_learners_words(self):
        better = "**I've lived** there **for** three years, near the river."

        assert _parse(_reply((False, ""), (False, ""), better=better)).better == better

    def test_somebody_elses_answer_is_left_out(self):
        better = "My apartment overlooks a magnificent harbour district."

        assert _parse(_reply((False, ""), (False, ""), better=better)).better == ""

    def test_what_is_no_text_is_nothing(self):
        note = _parse(_reply((False, ""), (False, ""), good=3, better=None))

        assert note.payload() == {
            "ticks": [False, False],
            "good": "",
            "fix": "Say “I've lived”.",
            "better": "",
            "error": "",
        }


class TestHowMuchItSays:
    @staticmethod
    def _parse(reply: str, **style) -> NoteReply:
        request = dataclasses.replace(_REQUEST, style=NoteStyle(**style))
        return NoteReply.parse(reply, request)

    @pytest.mark.parametrize(("most", "more"), [(1, ()), (3, ("Two.", "Three."))])
    def test_no_more_things_to_fix_than_it_may_name(self, most, more):
        reply = _reply(
            (False, ""), (False, ""), fix=["One.", "Two.", "Three.", "Four."]
        )

        note = self._parse(reply, fixes=most)

        assert (note.fix, note.more) == ("One.", more)
        assert ("more" in note.payload()) is bool(more)

    def test_one_line_where_a_list_was_asked_for_is_that_one(self):
        note = self._parse(_reply((False, ""), (False, ""), fix="One."), fixes=3)

        assert (note.fix, note.more) == ("One.", ())

    @pytest.mark.parametrize(("own", "shown"), [(0.0, True), (0.3, True), (0.9, False)])
    def test_a_better_version_keeps_the_share_of_their_words(self, own, shown):
        better = "I have lived there for three years."
        reply = _reply((False, ""), (False, ""), better=better)

        assert self._parse(reply, own_words=own).better == (better if shown else "")
