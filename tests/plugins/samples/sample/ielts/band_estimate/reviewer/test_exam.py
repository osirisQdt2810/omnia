"""Band Estimate on the reviewer: which cards, what the back shows, and that it never grades.

Against the real web injector, ease pipeline and answer events, with the card on a fake
reviewer, Voice Answer's practice and the model both fakes.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.components import services
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.reviewer.ease_pipeline import EasePipeline
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.ielts.band_estimate.config import (
    BandEstimateNoteType,
    BandEstimateSettings,
)
from omnia.plugins.samples.sample.ielts.band_estimate.reviewer.exam import (
    HEARD_BEFORE,
    RUNNING,
    ExamReviewer,
)
from omnia.plugins.samples.sample.ielts.band_estimate.reviewer.spoken import SpokenTest
from omnia.plugins.samples.sample.scope import FeatureScope
from tests.plugins.samples.sample.ielts.band_estimate.reviewer.test_spoken import (
    Practice,
)

_WRITING, _SPEAKING = "IELTS Writing", "IELTS Speaking"
_ESSAY = "word " * 260
_KEYS = {"task", "cc", "lr", "gra", "fc"}


class _Model:
    def __init__(self) -> None:
        self.reply = json.dumps(
            {"criteria": {k: {"band": 6, "reason": "ok"} for k in _KEYS}}
        )
        self.prompts: list[str] = []

    def generate_text(self, prompt, **_kwargs):
        self.prompts.append(prompt)
        return self.reply


class _Env:
    """The reviewer on one card, with the feature attached."""

    def __init__(self, monkeypatch, run: str) -> None:
        self.card = types.SimpleNamespace(id=7)
        self.reviewer = types.SimpleNamespace(card=self.card, state="answer")
        self.note_type, self.template = _WRITING, "Exam"
        self.fields = {"Task": "2", "Prompt": "Should <b>parks</b> be free?"}
        self.evals: list[str] = []
        self.jobs: list = []
        self.model = _Model()
        self.asked_for: list[dict] = []
        patch = monkeypatch.setattr
        window = types.SimpleNamespace(reviewer=self.reviewer)
        patch(anki_compat, "main_window", lambda: window)
        patch(anki_compat, "current_card", lambda: self.reviewer.card)
        patch(anki_compat, "reviewer_side", lambda: self.reviewer.state)
        patch(anki_compat, "reviewer_eval", self.evals.append)
        patch(anki_compat, "card_note_type_name", lambda _c: self.note_type)
        patch(anki_compat, "card_template_name", lambda _c: self.template)
        patch(anki_compat, "card_note_fields", lambda _c: self.fields)
        patch(anki_compat, "run_in_background", self._background)
        self.web = WebInjector()
        self.ease = EasePipeline()
        self.ctx = types.SimpleNamespace(
            web=self.web,
            ease=self.ease,
            answers=AnswerEvents(self.web),
            providers=types.SimpleNamespace(llm=self._llm),
        )
        entries = {
            name: BandEstimateNoteType(enabled=True, skill=skill)
            for name, skill in ((_WRITING, "writing"), (_SPEAKING, "speaking"))
        }
        settings = BandEstimateSettings(
            provider="custom:home", model="judge", mode="gpu", run=run
        )
        self.exam = ExamReviewer("band_estimate", FeatureScope(settings, entries))
        self.exam.attach(self.ctx)

    def _llm(self, **choice):
        self.asked_for.append(choice)
        return self.model

    def _background(self, op, *, on_success, on_failure, uses_collection):
        def finish():
            try:
                result = op()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(result)

        self.jobs.append(finish)

    def state(self, text: str = _ESSAY) -> dict:
        return self._send(self.exam.on_state, text)

    def estimate(self, text: str = _ESSAY) -> dict:
        return self._send(self.exam.on_estimate, text)

    def _send(self, op, text: str) -> dict:
        reply = op({"card_id": self.reviewer.card.id, "text": text}, self.reviewer)
        assert reply["ok"], reply
        return reply["view"]

    def pushed(self) -> dict:
        """The view the last push drew."""
        return json.loads(self.evals[-1].split(".show(", 1)[1].rsplit("); }", 1)[0])

    def speak(self, practice: Practice, *said: str) -> None:
        """Take a Speaking test, one answer per text, then turn the card over."""
        self.note_type, self.fields = _SPEAKING, {}
        self.reviewer.state = "question"
        self.exam.question_js(self.card)
        for index, text in enumerate(said):
            self.answer(index)
            practice.say(index, text)
        self.reviewer.state = "answer"
        self.exam.answer_js(self.card)

    def answer(self, index: int) -> dict:
        data = {"card_id": 7, "index": index, "part": 1, "question": f"Q{index}?"}
        return self.exam.on_start(data, self.reviewer)


@pytest.fixture
def make_env(monkeypatch, gui_hooks):
    made: list[_Env] = []

    def make(run: str = "button") -> _Env:
        made.append(_Env(monkeypatch, run))
        return made[-1]

    yield make
    for env in made:
        env.exam.stop()


@pytest.fixture
def env(make_env) -> _Env:
    return make_env()


@pytest.fixture
def practice():
    fake = Practice()
    services.provide(SpokenTest.VOICE, fake)
    yield fake
    services.revoke(SpokenTest.VOICE)


class TestAWrittenExam:
    def test_the_back_offers_the_button_and_sends_nothing(self, env):
        assert "omniaBandEstimate.back" in env.exam.answer_js(env.card)
        view = env.state()
        assert view["state"] == "ready" and view["button"]
        assert env.jobs == [] and env.asked_for == []

    def test_the_press_asks_the_chosen_model_and_the_result_is_pushed(self, env):
        assert env.estimate()["state"] == "running"
        assert env.asked_for == [
            {"provider": "custom:home", "model": "judge", "mode": "gpu"}
        ]
        env.jobs.pop()()

        view = env.pushed()
        assert view["state"] == "done" and view["card_id"] == 7
        assert view["estimate"]["overall"]["band"] == "6.0"
        assert len(view["estimate"]["criteria"]) == 4
        assert "Should parks be free?" in env.model.prompts[0]

    def test_a_redrawn_back_shows_the_estimate_without_a_second_request(self, env):
        env.estimate()
        env.jobs.pop()()
        assert env.state()["state"] == "done" and env.jobs == []

    def test_a_short_answer_is_refused_and_a_shorter_one_than_asked_noted(self, env):
        view = env.state("word " * 30)
        assert view["state"] == "refused" and "button" not in view

        env.estimate("word " * 200)
        env.jobs.pop()()
        assert any("200 of 250" in note for note in env.pushed()["notes"])

    def test_the_notes_own_word_count_sets_the_length(self, env):
        env.fields["Words"] = "40+"
        assert env.state("word " * 30)["state"] == "ready"

    def test_task_1_without_a_model_answer_judges_three(self, env):
        env.fields = {"Task": "1", "Prompt": "The chart"}
        env.estimate()
        env.jobs.pop()()
        estimate = env.pushed()["estimate"]
        assert estimate["criteria"][0]["band"] == ""
        assert "3 of 4" in estimate["overall"]["note"]

    def test_an_error_is_shown_with_the_button_again(self, env):
        env.model.reply = "sorry"
        env.estimate()
        env.jobs.pop()()
        view = env.pushed()
        assert view["state"] == "error" and view["button"]
        assert "JSON" in view["message"]


class TestByItself:
    def test_the_back_asks_at_once_and_an_error_is_not_retried(self, make_env):
        env = make_env("auto")
        env.model.reply = "sorry"
        assert env.state()["state"] == "running"
        env.jobs.pop()()
        assert env.pushed()["state"] == "error"
        assert env.state()["state"] == "error" and env.jobs == []


class TestASpokenExam:
    def test_what_was_heard_is_estimated_without_pronunciation(self, env, practice):
        env.speak(practice, "word " * 50, "", "word " * 50)
        view = env.state("")
        assert view["state"] == "ready"
        assert view["notes"] == ["Heard 2 of 3 answers."]

        env.estimate("")
        env.jobs.pop()()
        estimate = env.pushed()["estimate"]
        assert [row["band"] for row in estimate["criteria"]] == ["6", "6", "6", ""]
        assert "EXAMINER: Q0?" in env.model.prompts[0]

    def test_the_front_listens_with_its_words(self, env, practice):
        env.note_type, env.reviewer.state = _SPEAKING, "question"
        js = env.exam.question_js(env.card)
        assert "omniaBandEstimate.front" in js and '"card_id": 7' in js

    def test_the_last_answer_is_waited_for_then_the_button_comes(self, env, practice):
        env.speak(practice, "word " * 90)
        env.reviewer.state = "question"
        env.answer(1)
        env.reviewer.state = "answer"
        env.exam.answer_js(env.card)
        assert practice.released[-1] == 1
        assert env.state("")["state"] == "pending"

        practice.say(1, "the last words")
        assert env.pushed()["state"] == "ready"

    def test_without_voice_answer_the_back_says_to_turn_it_on(self, env):
        env.note_type, env.reviewer.state = _SPEAKING, "question"
        assert env.exam.question_js(env.card) is None
        env.reviewer.state = "answer"
        view = env.state("")
        assert view["state"] == "refused" and "Voice Answer" in view["message"]

    def test_leaving_the_reviewer_lets_the_microphone_go(self, env, practice):
        env.note_type, env.reviewer.state = _SPEAKING, "question"
        env.exam.question_js(env.card)
        env.answer(0)
        env.exam.forget()
        assert practice.cancels == 1


class TestWhichCards:
    @pytest.mark.parametrize(
        ("note_type", "template"), [(_WRITING, "Draft"), ("Basic", "Exam")]
    )
    def test_every_other_card_is_left_alone(self, env, note_type, template):
        env.note_type, env.template = note_type, template
        assert env.exam.question_js(env.card) is None
        assert env.exam.answer_js(env.card) is None
        data = {"card_id": 7, "text": _ESSAY}
        assert env.exam.on_estimate(data, env.reviewer)["ok"] is False

    def test_a_message_for_another_card_side_or_page_does_nothing(self, env):
        data = {"card_id": 8, "text": _ESSAY}
        assert env.exam.on_estimate(data, env.reviewer)["ok"] is False
        data["card_id"] = 7
        assert env.exam.on_estimate(data, object())["ok"] is False
        env.reviewer.state = "question"
        assert env.exam.on_estimate(data, env.reviewer)["ok"] is False
        assert env.jobs == []

    def test_a_result_for_a_card_that_has_gone_is_not_drawn(self, env):
        env.estimate()
        env.reviewer.card = types.SimpleNamespace(id=8)
        env.reviewer.state = "question"
        env.exam.question_js(env.reviewer.card)
        env.jobs.pop()()
        assert env.evals == []


class TestItNeverGrades:
    def test_no_ease_no_quiz_and_no_rubric_is_touched(self, make_env, practice):
        env = make_env("auto")
        quizzes: list = []
        env.ctx.answers.subscribe("test", lambda *event: quizzes.append(event))
        env.speak(practice, "word " * 90)
        env.state("")
        env.jobs.pop()()

        assert env.pushed()["state"] == "done"
        assert not env.ease.has_transformers()
        assert [env.ease.compute_ease(env.card, e) for e in (1, 2, 3, 4)] == [
            1,
            2,
            3,
            4,
        ]
        assert quizzes == []
        sent = "".join(env.evals)
        assert "omnia:answer" not in sent and "ie-cell" not in sent


class TestSettingsSavedOnTheBack:
    """Every save restarts the feature: another model must not cost the test."""

    @staticmethod
    def _restart(env) -> None:
        settings = BandEstimateSettings(model="another")
        entries = {_SPEAKING: BandEstimateNoteType(enabled=True, skill="speaking")}
        ExamReviewer.detach(env.ctx, "band_estimate")
        env.exam = ExamReviewer("band_estimate", FeatureScope(settings, entries))
        env.exam.attach(env.ctx)

    def test_what_was_heard_is_still_there_for_the_new_model(self, env, practice):
        env.speak(practice, "word " * 60, "word " * 60)
        self._restart(env)

        assert env.estimate()["state"] == "running"
        assert env.asked_for[-1]["model"] == "another"
        assert services.lookup(HEARD_BEFORE) is None

    def test_a_card_shown_anew_does_not_get_it(self, env, practice):
        env.speak(practice, "word " * 100)
        ExamReviewer.detach(env.ctx, "band_estimate")
        env.reviewer.card = types.SimpleNamespace(id=7)
        self._restart(env)

        assert env.state()["state"] == "refused"


class TestStopping:
    def test_a_new_instance_stops_the_running_one(self, env):
        assert services.lookup(RUNNING) is env.exam
        ExamReviewer.detach(env.ctx, "band_estimate")
        assert services.lookup(RUNNING) is None
        ExamReviewer.detach(env.ctx, "band_estimate")
