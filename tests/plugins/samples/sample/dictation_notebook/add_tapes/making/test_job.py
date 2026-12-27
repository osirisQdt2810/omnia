"""Old notes to tapes: cut, heard, compared, their phrases chosen."""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system.native_runtimes.audio_codec.film import FilmCancelledError
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making import job
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.job import (
    Models,
    TapesJob,
)
from tests.plugins.samples.sample.dictation_notebook.add_tapes.fakes import (
    HEARD,
    Ear,
    Tool,
    Writer,
    old_tape,
    sounds_in,
)

_CHOSEN = json.dumps(
    {"1": {"title": "At a café", "phrases": {"A": ["carrying a tray"]}}}
)


@pytest.fixture
def run(tmp_path):
    media = sounds_in(tmp_path / "media", 1, 2, 3)

    def run(*tapes, tool=None, stt=None, llm=None, compare=True, **more):
        models = Models(stt, llm, compare)
        return TapesJob(tapes, media, tmp_path, tool or Tool(), models, **more).run()

    return run


class TestTheTapes:
    def test_each_line_has_its_times_its_phrase_and_its_translation(self, run):
        draft = run(old_tape(), stt=Ear(), llm=Writer(_CHOSEN))

        (tape,) = draft.ready
        first, second = tape.lines
        assert (tape.title, tape.doubts, draft.remarks) == ("At a café", (), [])
        assert first.start == pytest.approx(1.88, abs=0.06)
        assert first.phrases == ("carrying a tray",) and first.vi
        # What the model left out, the rule fills in.
        assert second.phrases == ("chairs are being stacked",)

    def test_one_that_cannot_be_cut_or_has_no_sound_says_so_and_the_rest_goes_on(
        self, run
    ):
        draft = run(old_tape(1), old_tape(2), old_tape(9), tool=Tool(["2.mp3"]))

        assert [t.problem for t in draft.tapes] == [None, job.NOT_CUT, job.NO_SOUND]
        assert [t.old.note_id for t in draft.ready] == [1]


class TestTheCheck:
    def test_a_line_that_differs_is_heard_once_more_alone(self, run):
        whole = HEARD.replace("tray", "trail")
        doubted = run(old_tape(), stt=Ear(whole, "The waiter's carrying a tree."))
        cleared = run(old_tape(), stt=Ear(whole, "The waiter is carrying a tray"))

        assert [x.heard for x in doubted.ready[0].doubts] == [
            "The waiter's carrying a tree."
        ]
        assert cleared.ready[0].doubts == ()

    def test_a_model_that_fails_ends_the_hearing_and_not_the_work(self, run):
        ear = Ear(ProviderError("busy"))
        draft = run(old_tape(1), old_tape(2), stt=ear)

        assert len(draft.ready) == 2 and ear.heard == 1
        assert "busy" in str(draft.remarks[0])

    @pytest.mark.parametrize(
        ("compare", "why"), [(True, job.NO_SPEECH_MODEL), (False, job.SWITCHED_OFF)]
    )
    def test_without_one_it_says_so(self, run, compare, why):
        draft = run(old_tape(), compare=compare)
        assert draft.remarks[0] == job.NOT_COMPARED.format(reason=why)


class TestThePhrases:
    @pytest.mark.parametrize("llm", [None, Writer(ProviderError("no quota"))])
    def test_the_rule_stands_in_for_a_model(self, run, llm):
        draft = run(old_tape(), stt=Ear(), llm=llm)
        assert draft.ready[0].lines[0].phrases == ("carrying a tray",)
        assert len(draft.remarks) == 1 and draft.ready[0].title == ""


class TestStop:
    def test_it_is_asked_between_the_steps(self, run):
        with pytest.raises(FilmCancelledError):
            run(old_tape(), cancelled=lambda: True)

    def test_every_stage_is_told(self, run):
        told = []
        run(
            old_tape(),
            stt=Ear(),
            llm=Writer(_CHOSEN),
            progress=lambda stage, *_done: told.append(stage),
        )
        assert list(dict.fromkeys(told)) == [job.CUTTING, job.HEARING, job.CHOOSING]
