"""Answers given on the card on screen, as core events (ADR-094)."""

from __future__ import annotations

import types

import pytest

from omnia.core.reviewer.answer_events import (
    CHOICE,
    NAMESPACE,
    QUIZ,
    AcceptedAnswers,
    AnswerEvent,
    AnswerEvents,
    QuestionAskers,
    reports_quiz,
)
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat


class TestParse:
    def test_the_compact_message_args(self):
        assert AnswerEvent.parse({"args": ["3", "4", "5200"]}, QUIZ) == AnswerEvent(
            0, QUIZ, 3, 4, 5200
        )

    def test_the_json_form(self):
        data = {"correct": 1, "total": 1, "elapsed_ms": 800}
        assert AnswerEvent.parse(data, QUIZ) == AnswerEvent(0, QUIZ, 1, 1, 800)

    def test_an_optional_card_id(self):
        assert AnswerEvent.parse({"args": ["3", "4", "5200", "77"]}, QUIZ) == (
            AnswerEvent(77, QUIZ, 3, 4, 5200)
        )
        data = {"correct": 1, "total": 1, "elapsed_ms": 0, "card_id": 77}
        assert AnswerEvent.parse(data, QUIZ) == AnswerEvent(77, QUIZ, 1, 1, 0)

    def test_a_card_id_that_is_not_a_number_is_refused(self):
        assert AnswerEvent.parse({"args": ["1", "1", "0", "abc"]}, QUIZ) is None

    def test_elapsed_is_optional(self):
        assert AnswerEvent.parse({"args": ["2", "2"]}, QUIZ) == AnswerEvent(
            0, QUIZ, 2, 2, 0
        )

    def test_nothing_asked_is_a_report_that_asked_nothing(self):
        event = AnswerEvent.parse({"args": ["0", "0", "0", "77"]}, QUIZ)

        assert event == AnswerEvent(77, QUIZ, 0, 0, 0)
        assert event.asked is False and event.share == 0.0
        assert AnswerEvent(1, QUIZ, 0, 1).asked is True

    @pytest.mark.parametrize(
        "args",
        [
            ["x", "4", "10"],  # not a number
            ["5", "4", "10"],  # more right than asked
            ["1", "0", "10"],  # right answers to nothing asked
            ["1", "2", "-5"],  # negative time
            ["1"],  # too short
            [],
        ],
    )
    def test_what_is_not_a_report_is_refused(self, args):
        assert AnswerEvent.parse({"args": args}, QUIZ) is None

    def test_an_empty_payload_is_refused(self):
        assert AnswerEvent.parse({}, QUIZ) is None

    def test_the_share(self):
        assert AnswerEvent(1, QUIZ, 3, 4).share == 0.75


class TestReportsQuiz:
    def test_a_template_sending_the_message_reports(self):
        assert reports_quiz('pycmd("omnia:answer:quiz:" + right + ":" + asked)')

    def test_a_template_that_does_not(self):
        assert not reports_quiz("<div>{{Front}}</div>")
        assert not reports_quiz('pycmd("omnia:word_mastery:score:1:1")')


@pytest.fixture
def seam(monkeypatch, gui_hooks):
    reviewer = types.SimpleNamespace(card=types.SimpleNamespace(id=7))
    monkeypatch.setattr(
        anki_compat, "main_window", lambda: types.SimpleNamespace(reviewer=reviewer)
    )
    web = WebInjector()
    events = AnswerEvents(web)
    events.install()
    space = types.SimpleNamespace(
        events=events, web=web, reviewer=reviewer, hooks=gui_hooks
    )
    yield space
    events.uninstall()


def _quiz(seam, tail: str, context=None):
    return seam.web._router.dispatch(
        f"omnia:{NAMESPACE}:quiz:{tail}", context or seam.reviewer
    )[1]


class TestPublishAndSubscribe:
    def test_every_subscriber_is_told(self, seam):
        heard: list = []
        seam.events.subscribe("a", lambda card, event: heard.append(("a", event)))
        seam.events.subscribe("b", lambda card, event: heard.append(("b", card.id)))

        event = seam.events.publish(seam.reviewer.card, CHOICE, 1, 1, 900)

        assert event == AnswerEvent(7, CHOICE, 1, 1, 900)
        assert heard == [("a", event), ("b", 7)]
        assert seam.events.latest(seam.reviewer.card) == event

    def test_a_raising_subscriber_does_not_stop_the_others(self, seam):
        heard: list = []

        def broken(_card, _event):
            raise RuntimeError("boom")

        seam.events.subscribe("broken", broken)
        seam.events.subscribe("ok", lambda card, event: heard.append(event.kind))

        seam.events.publish(seam.reviewer.card, CHOICE, 0, 1, 0)

        assert heard == [CHOICE]

    def test_an_unsubscribed_grader_is_not_told(self, seam):
        heard: list = []
        seam.events.subscribe("a", lambda card, event: heard.append(event))
        seam.events.unsubscribe("a")
        seam.events.unsubscribe("never")

        seam.events.publish(seam.reviewer.card, CHOICE, 1, 1, 0)

        assert heard == []

    def test_a_question_shown_forgets_the_last_answer(self, seam):
        seam.events.publish(seam.reviewer.card, CHOICE, 1, 1, 0)

        seam.hooks.reviewer_did_show_question.fire(seam.reviewer.card)

        assert seam.events.latest(seam.reviewer.card) is None

    def test_leaving_the_reviewer_forgets_it_too(self, seam):
        seam.events.publish(seam.reviewer.card, CHOICE, 1, 1, 0)

        seam.hooks.reviewer_will_end.fire()

        assert seam.events.latest(seam.reviewer.card) is None


class TestATemplatesQuiz:
    def test_what_a_subscriber_answers_goes_back_to_the_template(self, seam):
        seam.events.subscribe("g", lambda card, event: {"ease": 2})
        seam.events.subscribe("quiet", lambda card, event: None)

        assert _quiz(seam, "1:2:900:7") == {"ease": 2, "ok": True}

    def test_the_live_reviewers_report_is_published(self, seam):
        heard: list = []
        seam.events.subscribe("g", lambda card, event: heard.append(event))

        assert _quiz(seam, "3:4:5200:7") == {"ok": True}
        assert heard == [AnswerEvent(7, QUIZ, 3, 4, 5200)]

    def test_a_report_naming_no_card_is_for_the_card_on_screen(self, seam):
        _quiz(seam, "1:1:300")

        assert seam.events.latest(seam.reviewer.card) == AnswerEvent(7, QUIZ, 1, 1, 300)

    def test_another_webview_is_refused(self, seam):
        reply = _quiz(seam, "3:4:5200:7", context=object())

        assert reply["ok"] is False
        assert seam.events.latest(seam.reviewer.card) is None

    def test_a_report_for_another_card_is_refused(self, seam):
        reply = _quiz(seam, "3:4:5200:8")

        assert reply["ok"] is False
        assert seam.events.latest(seam.reviewer.card) is None

    def test_an_invalid_report_is_refused(self, seam):
        assert _quiz(seam, "5:4:10")["ok"] is False

    def test_no_card_on_screen_is_refused(self, seam):
        seam.reviewer.card = None

        assert _quiz(seam, "1:1:0")["ok"] is False

    def test_uninstall_unroutes_and_unhooks(self, seam):
        seam.events.uninstall()

        assert (NAMESPACE, "quiz") not in seam.web._router._handlers
        assert seam.hooks.reviewer_did_show_question.count() == 0
        seam.events.install()  # the fixture uninstalls again


class TestAcceptedAnswers:
    def test_the_closest_declared_answer(self):
        accepted = AcceptedAnswers()
        accepted.declare(7, ["tough", "hardy", " "])
        assert accepted.of(7) == ("tough", "hardy")
        assert accepted.closest(7, "Hardy!") == "hardy"
        assert accepted.closest(7, "tuff") == "tough"
        assert accepted.closest(8, "tough") is None

    def test_one_card_at_a_time_and_forgotten(self):
        accepted = AcceptedAnswers()
        accepted.declare(7, ["a"])
        accepted.declare(8, ["b"])
        assert accepted.of(7) == () and accepted.of(8) == ("b",)
        accepted.declare(8, [])
        assert accepted.of(8) == ()
        accepted.declare(9, ["c"])
        accepted.forget()
        assert accepted.of(9) == ()

    def test_the_typed_answer_is_compared_with_the_closest(
        self, monkeypatch, gui_hooks
    ):
        events = AnswerEvents(WebInjector())
        events.install()
        card = types.SimpleNamespace(id=7)
        monkeypatch.setattr(anki_compat, "current_card", lambda: card)
        compare = gui_hooks.reviewer_will_compare_answer
        assert compare.fire(("tough, hardy", "hardy"), "Synonyms") == (
            "tough, hardy",
            "hardy",
        )
        events.accepted.declare(7, ["tough", "hardy"])
        assert compare.fire(("tough, hardy", "hardi"), "Synonyms") == ("hardy", "hardi")
        gui_hooks.reviewer_did_show_question.fire(card)
        assert events.accepted.of(7) == ()
        events.uninstall()


class TestQuestionAskers:
    """A feature that asks a card's question itself claims it; other askers leave it alone."""

    def test_no_claim_means_no_asker(self):
        assert QuestionAskers().asker_of(types.SimpleNamespace(id=1)) is None

    def test_the_owner_whose_predicate_says_yes(self):
        askers = QuestionAskers()
        askers.claim("other", lambda _card: False)
        askers.claim("step_through", lambda card: card.id == 7)

        assert askers.asker_of(types.SimpleNamespace(id=7)) == "step_through"
        assert askers.asker_of(types.SimpleNamespace(id=8)) is None

    def test_a_released_claim_is_gone(self):
        askers = QuestionAskers()
        askers.claim("step_through", lambda _card: True)
        askers.release("step_through")
        askers.release("never_claimed")

        assert askers.asker_of(types.SimpleNamespace(id=1)) is None

    def test_a_claim_that_raises_reads_as_none(self):
        askers = QuestionAskers()

        def broken(_card):
            raise RuntimeError("boom")

        askers.claim("broken", broken)

        assert askers.asker_of(types.SimpleNamespace(id=1)) is None

    def test_no_card_has_no_asker(self):
        askers = QuestionAskers()
        askers.claim("step_through", lambda _card: True)

        assert askers.asker_of(None) is None

    def test_the_seam_carries_one(self):
        events = AnswerEvents(WebInjector())

        assert isinstance(events.askers, QuestionAskers)
