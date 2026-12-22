"""The choice form: the answer among three wrong options, never one of the note's own answers."""

from __future__ import annotations

from omnia.plugins.reviewing.memory_stage.quiz import AnswerText, HintMaker, ScopedPool
from omnia.plugins.reviewing.memory_stage.stages.forms import ChoiceForm, FormRequest

_FORM = ChoiceForm(HintMaker())


def _request(**values) -> FormRequest:
    return FormRequest(
        seed="3:1", answer=AnswerText("bounce back"), cue_style="random", **values
    )


class TestOptions:
    def test_written_first_then_the_pool(self):
        pool = ScopedPool((a, "", "") for a in ("rally", "revive", "recover"))
        question = _FORM.ask(_request(written=("give in",), pool=pool))
        assert question is not None and "give in" in question.options
        assert len(question.options) == 4 and "bounce back" in question.options

    def test_too_few_is_no_choice(self):
        assert _FORM.ask(_request(written=("give in", "give out"))) is None

    def test_the_notes_own_answers_are_never_wrong_options(self):
        pool = ScopedPool(
            (a, "", "") for a in ("recover", "rally", "revive", "rebound", "renew")
        )
        excluded = ("bounce back", "recover", "rally")
        for seed in range(20):
            request = FormRequest(
                seed=str(seed),
                answer=AnswerText("bounce back"),
                cue_style="random",
                pool=pool,
                excluded=excluded,
            )
            question = _FORM.ask(request)
            assert question is None or not {"recover", "rally"} & set(question.options)

    def test_sentences_are_stacked(self):
        long = ("we roll it back now", "we ship it out now", "we test it all now")
        request = FormRequest(
            seed="1",
            answer=AnswerText("we bring it back now"),
            cue_style="random",
            written=long,
        )
        assert _FORM.ask(request).stack
