"""Step-through on the reviewer: the claim, the payloads, the page's reports, Enter, the grade.

Against the real web injector, ease pipeline and answer events, with the card and its note on a
fake reviewer. Memory Stages' form decision, Voice Answer's spoken practice and Auto Flip are
fakes published by name, as the real ones are.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.components import services
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.reviewer.ease_pipeline import EasePipeline, GradeSource
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.step_through import (
    StepThroughFeature,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.config import (
    StepThroughNoteType,
    StepThroughSettings,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.reviewer import (
    StepReviewer,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.reviewer.page import (
    ENTER_JS,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.reviewer.walk import (
    AUTO_FLIP,
    FORMS,
    RUNNING,
    VOICE,
)
from omnia.plugins.samples.sample.scope import FeatureScope

_INTERVIEW = "Interview Speaking"
_FIELDS = {
    "Parts": "We cache reads. || The catch is staleness. || So checkout reads the database.",
    "Answer": "We cache reads. The catch is staleness. So checkout reads the database.",
    "KeyPhrases": "cache || staleness || database",
    "Format": "speak",
    "Topic": "Caching",
}
_FRONT = '<div class="iv"><div id="iv-step" data-omnia-step></div></div>'


class _Voice:
    def __init__(self, score=1.0):
        self.value = score

    def score(self, transcript, answer, key_phrases, latency_s=None):
        return {
            "score": self.value,
            "phrases": [{"phrase": p, "covered": True} for p in key_phrases],
            "breakdown": "",
        }


class _Forms:
    def __init__(self, form):
        self.form = form

    def form_for(self, _card):
        return self.form


class _AutoFlip:
    def __init__(self):
        self.held = []

    def hold_question(self, card_id):
        self.held.append(card_id)


@pytest.fixture
def env(monkeypatch, gui_hooks):
    card = types.SimpleNamespace(id=7, nid=70, reps=3, custom_data="")
    reviewer = types.SimpleNamespace(card=card, state="question", _v3=None)
    fields = dict(_FIELDS)
    evals: list[str] = []
    monkeypatch.setattr(
        anki_compat, "main_window", lambda: types.SimpleNamespace(reviewer=reviewer)
    )
    monkeypatch.setattr(anki_compat, "current_card", lambda: reviewer.card)
    monkeypatch.setattr(anki_compat, "reviewer_side", lambda: reviewer.state)
    monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
    monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: _INTERVIEW)
    monkeypatch.setattr(anki_compat, "card_template_sources", lambda _c: (_FRONT, ""))
    monkeypatch.setattr(anki_compat, "card_note_fields", lambda _c: fields)
    monkeypatch.setattr(anki_compat, "run_in_background", lambda *a, **k: None)
    monkeypatch.setattr(
        anki_compat,
        "note_type_field_values",
        lambda _nt, _f, **_k: [
            (
                n,
                {
                    "Parts": f"Other {n} a. || Other {n} b. || Other {n} c.",
                    "Topic": "Caching",
                },
            )
            for n in range(71, 75)
        ],
    )
    web = WebInjector()
    ctx = types.SimpleNamespace(
        web=web, ease=EasePipeline(), answers=AnswerEvents(web), log=None
    )
    flip = _AutoFlip()
    services.provide(AUTO_FLIP, flip)
    space = types.SimpleNamespace(
        card=card, reviewer=reviewer, fields=fields, evals=evals, ctx=ctx, flip=flip
    )
    yield space
    for name in (AUTO_FLIP, VOICE, FORMS, RUNNING):
        services.revoke(name)
    StepReviewer.detach(ctx, "step_through")


def _attach(env, remember=False, entry=None):
    settings = StepThroughSettings(remember_weak_parts=remember)
    scope = FeatureScope(
        settings, {_INTERVIEW: entry or StepThroughNoteType(enabled=True)}, None
    )
    walk = StepReviewer("step_through", scope)
    walk.attach(env.ctx)
    return walk


def _payload(js: str) -> dict:
    return json.loads(js.split("window.omniaStep = ", 1)[1].split(";try", 1)[0])


def _report(env, k, kind="said", **extra):
    data = {"card_id": env.card.id, "k": k, "kind": kind, **extra}
    message = "omnia:" + json.dumps(
        {"plugin": "step_through", "op": "part", "data": data}
    )
    return env.ctx.web._router.dispatch(message, env.reviewer)[1]


class TestWhichCards:
    def test_a_card_with_parts_on_a_marked_template_is_claimed(self, env):
        _attach(env)

        assert env.ctx.answers.askers.asker_of(env.card) == "step_through"

    def test_a_short_answer_or_an_unmarked_template_is_not(self, env, monkeypatch):
        walk = _attach(env)
        env.fields["Parts"] = ""
        env.card.reps = 4  # another showing: decided again

        assert not walk.asks(env.card)
        env.fields["Parts"] = _FIELDS["Parts"]
        monkeypatch.setattr(
            anki_compat, "card_template_sources", lambda _c: ("<div></div>", "")
        )
        env.card.reps = 5
        assert not walk.asks(env.card)

    def test_a_note_type_it_is_off_for_is_not(self, env):
        scope = FeatureScope(StepThroughSettings(), {}, None)
        walk = StepReviewer("step_through", scope)

        assert not walk.asks(env.card)


class TestTheQuestion:
    def test_the_page_gets_each_part_and_how_it_is_asked(self, env):
        services.provide(FORMS, _Forms("choice"))
        walk = _attach(env)

        payload = _payload(walk.question_js(env.card))

        assert [p["form"] for p in payload["parts"]] == ["choice"] * 3
        assert all(len(p["options"]) == 4 for p in payload["parts"])
        assert payload["graded"] is True and payload["until"] == ["next", "done"]
        assert payload["labels"]["say_voice"].endswith("then say “next”, or press →.")
        assert env.flip.held == [7]

    def test_without_memory_stages_each_part_is_said(self, env):
        services.provide(VOICE, _Voice())
        walk = _attach(env)

        payload = _payload(walk.question_js(env.card))

        assert [p["form"] for p in payload["parts"]] == ["say"] * 3
        assert payload["voice"] is True

    def test_a_card_it_does_not_step_gets_nothing(self, env):
        walk = _attach(env)
        env.fields["Parts"] = ""

        assert walk.question_js(env.card) is None


class TestThePartsReported:
    def test_each_part_is_scored_and_the_last_one_finishes_the_walk(self, env):
        services.provide(VOICE, _Voice(1.0))
        walk = _attach(env)
        walk.question_js(env.card)

        first = _report(env, 0, text="we cache reads", latency_s=1.0)
        assert first["ok"] and first["part"]["percent"] == "100%"
        assert first["finished"] is False and "final" not in first
        _report(env, 1, kind="skipped")
        last = _report(env, 2, text="checkout reads the database")

        assert last["finished"] is True
        # Weighted by words: 3, 4 and 5 words; the middle one skipped.
        assert last["final"]["percent"] == "67%"
        assert last["final"]["words"] == "① 100% · ② 0% · ③ 100% → 67% · Hard"

    def test_a_part_twice_or_from_elsewhere_is_refused(self, env):
        walk = _attach(env)
        walk.question_js(env.card)
        _report(env, 0, kind="self")

        assert _report(env, 0, kind="self")["ok"] is False
        message = "omnia:" + json.dumps(
            {
                "plugin": "step_through",
                "op": "part",
                "data": {"card_id": 7, "k": 1, "kind": "self"},
            }
        )
        assert env.ctx.web._router.dispatch(message, object())[1]["ok"] is False

    def test_show_all_closes_the_walk(self, env):
        services.provide(FORMS, _Forms("type"))
        walk = _attach(env)
        walk.question_js(env.card)
        _report(env, 0, kind="typed", text="We cache reads.")
        message = "omnia:" + json.dumps(
            {"plugin": "step_through", "op": "finish", "data": {}}
        )

        reply = env.ctx.web._router.dispatch(message, env.reviewer)[1]

        assert reply["finished"] and reply["final"]["percent"] == "25%"


class TestEnter:
    def test_enter_asks_the_next_part_until_every_part_is_in(self, env):
        services.provide(FORMS, _Forms("cue"))
        walk = _attach(env)
        walk.question_js(env.card)
        flipped = []

        walk.on_enter(env.reviewer, lambda: flipped.append(True))
        assert env.evals == [ENTER_JS] and flipped == []

        for k in range(3):
            _report(env, k, kind="typed", text="x")
        walk.on_enter(env.reviewer, lambda: flipped.append(True))
        assert flipped == [True]

    def test_on_a_card_it_does_not_step_enter_is_ankis(self, env):
        walk = _attach(env)
        flipped = []

        walk.on_enter(env.reviewer, lambda: flipped.append(True))

        assert flipped == [True]


class TestTheGrade:
    def _walk_through(self, env, scores, remember=False):
        voice = _Voice()
        services.provide(VOICE, voice)
        walk = _attach(env, remember=remember)
        walk.question_js(env.card)
        for k, score in enumerate(scores):
            voice.value = score
            _report(env, k, text="said something")
        env.reviewer.state = "answer"
        return walk

    def test_a_finished_walk_is_a_measured_spoken_grade(self, env):
        self._walk_through(env, [1.0, 1.0, 1.0])

        decision = env.ctx.ease.decide(env.card, 3, ease_max=4)

        assert decision.final == 4
        graded = decision.graded
        assert graded.source is GradeSource.SPOKEN
        assert graded.words() == "① 100% · ② 100% · ③ 100% → 100% · Easy"

    def test_grading_status_follows_the_walk(self, env):
        services.provide(VOICE, _Voice(0.5))
        walk = _attach(env)
        walk.question_js(env.card)
        (status,) = env.ctx.ease.describe_all(env.card)
        assert status.label == "Parts"

        _report(env, 0, text="x")
        (status,) = env.ctx.ease.describe_all(env.card)
        assert status.label == "① 50%"

    def test_nothing_measuring_leaves_the_press(self, env):
        walk = _attach(env)
        walk.question_js(env.card)
        for k in range(3):
            _report(env, k, kind="self")
        env.reviewer.state = "answer"

        assert env.ctx.ease.decide(env.card, 3, ease_max=4).final == 3

    def test_weak_parts_are_kept_with_the_answer_when_remembered(
        self, env, monkeypatch
    ):
        staged = []
        monkeypatch.setattr(
            anki_compat,
            "stage_answer_custom_data",
            lambda reviewer, ease, key, value: staged.append((ease, key, value))
            or True,
        )
        walk = self._walk_through(env, [1.0, 0.3, 0.8], remember=True)

        walk._grader.stage_weak_parts((True, 2), env.reviewer, env.card)

        assert staged == [(2, "stp", "10,3,8")]

    def test_the_weakest_part_is_asked_one_form_easier_next_time(
        self, env, monkeypatch
    ):
        services.provide(FORMS, _Forms("type"))
        monkeypatch.setattr(
            anki_compat, "card_custom_data", lambda _c: {"stp": "10,3,8"}
        )
        walk = _attach(env, remember=True)

        payload = _payload(walk.question_js(env.card))

        assert [p["form"] for p in payload["parts"]] == ["type", "cue", "type"]


class TestTheAnswer:
    def test_turned_early_the_rest_is_skipped_and_the_page_told(self, env):
        services.provide(VOICE, _Voice(1.0))
        walk = _attach(env)
        walk.question_js(env.card)
        _report(env, 0, text="we cache reads")
        env.reviewer.state = "answer"

        payload = _payload(walk.answer_js(env.card))

        assert [p["kind"] for p in payload["parts"]] == ["said", "skipped", "skipped"]
        assert payload["parts"][0]["phrases"] == [{"phrase": "cache", "said": True}]
        assert payload["final"]["words"] == "① 100% · ② 0% · ③ 0% → 25% · Again"

    def test_a_card_it_did_not_step_gets_nothing(self, env):
        walk = _attach(env)

        assert walk.answer_js(env.card) is None


class TestTheFeature:
    def test_attach_then_detach_leaves_no_trace(self, env):
        from aqt.reviewer import Reviewer

        original = Reviewer.onEnterKey
        scope = FeatureScope(
            StepThroughSettings(), {_INTERVIEW: StepThroughNoteType(enabled=True)}, None
        )
        StepThroughFeature().attach(env.ctx, scope)
        assert Reviewer.onEnterKey is not original

        StepThroughFeature().detach(env.ctx)

        assert Reviewer.onEnterKey is original
        assert env.ctx.answers.askers.asker_of(env.card) is None
        assert not env.ctx.ease.has_transformers()
        assert services.lookup(RUNNING) is None
