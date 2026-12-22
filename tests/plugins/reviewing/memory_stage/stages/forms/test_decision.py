"""Memory Stages' form for a showing, as another feature reads it (:class:`FormDecision`)."""

from __future__ import annotations

import types

from omnia.plugins.reviewing.memory_stage.stages.forms import AnswerForm, FormDecision


def _plan(form, asks=True):
    return types.SimpleNamespace(form=form, asks=asks)


class TestTheFormOfAShowing:
    def test_the_first_form_the_showing_tries(self):
        decision = FormDecision(lambda _card: _plan(AnswerForm.CUE))

        assert decision.form_for(object()) == "cue"

    def test_nothing_when_memory_stages_does_not_ask_it(self):
        assert FormDecision(lambda _card: None).form_for(object()) == ""
        assert FormDecision(lambda _c: _plan(AnswerForm.TYPE, False)).form_for(1) == ""
        assert FormDecision(lambda _card: _plan(None)).form_for(object()) == ""

    def test_a_plan_that_cannot_be_made_reads_as_none(self):
        def broken(_card):
            raise RuntimeError("no collection")

        assert FormDecision(broken).form_for(object()) == ""
