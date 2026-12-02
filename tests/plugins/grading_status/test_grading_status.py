"""Tests for the grading_status feature: the report wording, the payload, and the glue."""

from __future__ import annotations

import json
import logging
import types

import pytest

from omnia.core import anki_compat
from omnia.core.reviewer.ease_pipeline import (
    EaseDecision,
    EasePipeline,
    EaseStep,
    GraderStatus,
)
from omnia.core.reviewer.web_injector import WebInjector, _inject_css_js
from omnia.plugins.grading_status import (
    _CLEAR_JS,
    _REMOVE_JS,
    GradingStatusPlugin,
    render_js,
)
from omnia.plugins.grading_status.config import GradingStatusSettings
from omnia.plugins.grading_status.logic import (
    ANSWER,
    DEFAULT_POSITION,
    POSITIONS,
    QUESTION,
    GradingReport,
    normalize_position,
)

_TYPING = GraderStatus("typed_accuracy", "Typing Accuracy", "Typing", "on", "typing")
_OVERDUE = GraderStatus(
    "overdue_guard", "Overdue Guard", "Overdue", "overdue → Hard", "12 days late"
)
_FLIP = GraderStatus(
    "auto_flip", "Auto Flip", "Auto-flip Good", "will grade Good", "timer", presses=3
)
_NOT_TYPED = GraderStatus(
    "typed_accuracy", "Typing Accuracy", "Typing", "will not apply", applies=False
)


class TestPosition:
    def test_every_corner_is_kept(self):
        for corner in POSITIONS:
            assert normalize_position(corner) == corner

    def test_an_unknown_corner_is_drawn_in_the_default(self):
        assert normalize_position("middle") == DEFAULT_POSITION == "top_right"
        assert normalize_position(None) == "top_right"

    def test_the_settings_default_to_top_right_and_offer_the_corners(self):
        settings = GradingStatusSettings()
        assert (settings.position, settings.compact) == ("top_right", False)
        field = GradingStatusSettings.__fields__["position"]
        assert field.field_info.extra["choices"] == POSITIONS

    def test_a_corner_from_a_newer_build_still_loads(self):
        # ADR-010/024: a synced value this build does not know is translated, not refused.
        settings = GradingStatusSettings.parse_obj({"position": "centre"})
        report = GradingReport(QUESTION, ())
        assert report.payload(position=settings.position, compact=False)[
            "position"
        ] == ("top_right")


class TestQuestionSide:
    def test_lists_the_graders_that_apply_in_pipeline_order(self):
        report = GradingReport(QUESTION, (_FLIP, _TYPING, _OVERDUE))
        assert report.headline() == "Auto-flip Good · Typing · Overdue"

    def test_a_grader_that_will_not_apply_is_listed_but_not_summarised(self):
        report = GradingReport(QUESTION, (_NOT_TYPED, _OVERDUE))
        payload = report.payload(position="top_right", compact=False)
        assert payload["headline"] == "Overdue"
        assert [g["applies"] for g in payload["graders"]] == [False, True]

    def test_nothing_applies(self):
        assert GradingReport(QUESTION, (_NOT_TYPED,)).headline() == "your press stands"

    def test_no_grader_is_on(self):
        payload = GradingReport(QUESTION, ()).payload(
            position="top_left", compact=False
        )
        assert payload["graders"] == []
        assert payload["note"].startswith("No grading feature is on")

    def test_the_last_card_is_reported_when_a_grader_decided_it(self):
        last = EaseDecision(7, 3, 2, (EaseStep("overdue_guard", 3, 2, False),))
        report = GradingReport(
            QUESTION, (_OVERDUE,), last=last, last_reason="12 days late"
        )
        assert report.last_line() == {
            "text": "Last card: Hard by Overdue Guard",
            "reason": "12 days late",
        }

    def test_a_last_card_nobody_changed_is_not_reported(self):
        report = GradingReport(QUESTION, (), last=EaseDecision(7, 3, 3))
        assert report.last_line() is None

    def test_a_decider_that_no_longer_describes_itself_is_named_from_the_registry(
        self,
    ):
        last = EaseDecision(7, 3, 2, (EaseStep("overdue_guard", 3, 2, False),))
        report = GradingReport(
            QUESTION, (), names={"overdue_guard": "Overdue Guard"}, last=last
        )
        assert report.last_line()["text"] == "Last card: Hard by Overdue Guard"


class TestAnswerSide:
    def test_a_rule_that_changed_the_grade(self):
        preview = EaseDecision(1, 3, 2, (EaseStep("overdue_guard", 3, 2, False),))
        report = GradingReport(ANSWER, (_FLIP, _OVERDUE), preview=preview)
        assert report.headline() == "→ Hard by Overdue Guard"

    def test_a_measured_grade_and_the_rule_that_stepped_aside(self):
        preview = EaseDecision(
            1,
            3,
            3,
            (EaseStep("typed_accuracy", 3, 3, True),),
            yielded=("overdue_guard",),
        )
        report = GradingReport(ANSWER, (_TYPING, _OVERDUE), preview=preview)
        payload = report.payload(position="top_right", compact=False)
        assert payload["headline"] == "→ Good by Typing Accuracy"
        guard = payload["graders"][1]
        assert (guard["state"], guard["applies"]) == ("steps aside", False)

    def test_a_feature_pressing_for_you_is_credited(self):
        report = GradingReport(ANSWER, (_FLIP,), preview=EaseDecision(1, 3, 3))
        assert report.headline() == "→ Good by Auto Flip"

    def test_nobody_changes_the_press(self):
        report = GradingReport(ANSWER, (_NOT_TYPED,), preview=EaseDecision(1, 3, 3))
        assert report.headline() == "→ your press stands"

    def test_the_last_card_is_not_repeated_on_the_answer_side(self):
        last = EaseDecision(7, 3, 2, (EaseStep("overdue_guard", 3, 2, False),))
        report = GradingReport(ANSWER, (), preview=EaseDecision(1, 3, 3), last=last)
        assert report.last_line() is None


class TestPayloadAndScript:
    def _payload(self, **kw):
        report = GradingReport(QUESTION, (_FLIP, _NOT_TYPED))
        return report.payload(position="bottom_left", compact=True, **kw)

    def test_the_payload_is_json(self):
        payload = self._payload()
        assert json.loads(json.dumps(payload)) == payload
        assert set(payload) == {
            "position",
            "compact",
            "side",
            "headline",
            "title",
            "graders",
            "note",
            "last",
        }
        assert payload["graders"][0] == {
            "name": "Auto Flip",
            "state": "will grade Good",
            "reason": "timer",
            "applies": True,
        }

    def test_the_script_carries_the_payload(self):
        js = render_js(self._payload())
        assert "__PAYLOAD__" not in js
        assert json.dumps(self._payload()) in js
        assert "omnia-grading-status" in js
        assert "innerHTML" not in js  # every string goes in as text

    def test_remove_takes_the_label_and_its_style(self):
        # The style id is the web injector's (omnia-style-<plugin id>); pinned here because
        # pill.js names it as a literal.
        style_id = "omnia-style-grading_status"
        assert style_id in _inject_css_js("grading_status", "x")
        assert style_id in _REMOVE_JS
        assert "omnia-grading-status" in _REMOVE_JS


# --- the glue, against the real seams and the real grading plugins -----------------------
def _ctx(plugin_id: str, settings, ease: EasePipeline, web: WebInjector):
    return types.SimpleNamespace(
        plugin_id=plugin_id,
        settings=settings,
        log=logging.getLogger("omnia.test"),
        ease=ease,
        web=web,
    )


def _card(cid: int = 1, ivl: int = 10):
    return types.SimpleNamespace(
        id=cid, ivl=ivl, template=lambda: {"qfmt": "{{Front}}", "afmt": "{{Back}}"}
    )


@pytest.fixture
def overdue(monkeypatch):
    """Every card was last reviewed 22 days ago (12 days late on a 10-day interval)."""
    monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: 0)
    monkeypatch.setattr(
        anki_compat, "next_interval_seconds", lambda card, ease: 3 * 86_400
    )
    monkeypatch.setattr("time.time", lambda: 22 * 86_400)
    monkeypatch.setattr(anki_compat, "answer_button_count", lambda card: 4)


@pytest.fixture
def seams(overdue):
    """One pipeline and one injector shared by Overdue Guard and Grading Status, enabled."""
    from omnia.plugins.overdue_guard import OverdueGuardPlugin
    from omnia.plugins.overdue_guard.config import OverdueGuardSettings

    ease, web = EasePipeline(), WebInjector()
    guard = OverdueGuardPlugin()
    guard_ctx = _ctx("overdue_guard", OverdueGuardSettings(), ease, web)
    guard.on_enable(guard_ctx)
    status = GradingStatusPlugin()
    status_ctx = _ctx("grading_status", GradingStatusSettings(), ease, web)
    status.on_enable(status_ctx)
    return types.SimpleNamespace(
        ease=ease,
        web=web,
        guard=guard,
        guard_ctx=guard_ctx,
        status=status,
        status_ctx=status_ctx,
    )


def _drawn(web: WebInjector, side: str, card) -> dict:
    """The payload the injector would draw for ``card`` on ``side``."""
    js = web._dynamic_js(side, card)
    start = js.rindex("})(") + 3
    return json.loads(js[start : js.rindex(");")])


class TestGradingStatusPlugin:
    def test_is_registered_on_by_default_under_grading(self):
        from omnia.core.registry import get_registered

        cls = get_registered()["grading_status"]
        assert cls is GradingStatusPlugin
        assert cls.enabled_by_default is True
        assert cls.group == "Grading"

    def test_the_css_is_injected_on_both_sides(self, seams):
        css = seams.web.collect_js("question")
        assert "omnia-style-grading_status" in css
        assert seams.web.collect_js("answer") == css

    def test_question_side_lists_the_active_graders(self, seams):
        payload = _drawn(seams.web, "question", _card())
        assert payload["headline"] == "Overdue"
        assert payload["graders"][0]["state"] == "overdue → Hard"
        assert payload["position"] == "top_right"

    def test_answer_side_says_the_grade_and_who_decided_it(self, seams):
        payload = _drawn(seams.web, "answer", _card())
        assert payload["headline"] == "→ Hard by Overdue Guard"
        assert payload["title"] == "This card will be graded"

    def test_the_preview_never_consumes_a_staged_grade(self, seams):
        staged = {1: 4}

        def typed(card, ease, *, apply=True):
            return staged.pop(card.id, None) if apply else staged.get(card.id)

        seams.ease.add_transformer("typed_accuracy", typed, priority=100)
        _drawn(seams.web, "answer", _card())
        assert staged == {1: 4}

    def test_a_disabled_grader_is_not_listed(self, seams):
        seams.ease.add_describer("auto_flip", lambda card: _FLIP, priority=0)
        seams.guard.on_disable(seams.guard_ctx)
        payload = _drawn(seams.web, "question", _card())
        assert [g["name"] for g in payload["graders"]] == ["Auto Flip"]

    def test_with_no_grader_on_the_label_is_taken_off(self, seams):
        seams.guard.on_disable(seams.guard_ctx)
        assert seams.web._dynamic_js("question", _card()) == _CLEAR_JS
        assert "omnia-style-grading_status" not in _CLEAR_JS  # a redraw needs the style

    def test_with_no_grader_on_the_last_card_is_still_reported(self, seams):
        from aqt.reviewer import Reviewer

        _drawn(seams.web, "answer", _card(cid=1))
        seams.ease.install()
        try:
            Reviewer(card=_card(cid=1))._answerCard(3)
        finally:
            seams.ease.uninstall()
        seams.guard.on_disable(seams.guard_ctx)

        payload = _drawn(seams.web, "question", _card(cid=2))
        assert payload["last"]["text"] == "Last card: Hard by Overdue Guard"
        assert payload["note"].startswith("No grading feature is on")

    def test_a_failing_report_costs_the_label_not_the_other_scripts(self, seams):
        def broken(card, ease):
            raise RuntimeError("boom")

        # A transformer that raises during the preview fold (describers are isolated by the
        # pipeline; this is the path that is not).
        seams.ease.add_transformer("broken", broken, priority=1)
        seams.web.add_dynamic("other", on_answer=lambda card: "other();")
        assert seams.web._dynamic_js("answer", _card()) == "other();"

    def test_the_next_question_reports_the_last_answer_and_its_reason(self, seams):
        from aqt.reviewer import Reviewer

        answered = _card(cid=1)
        _drawn(seams.web, "answer", answered)  # what the learner saw before answering
        seams.ease.install()
        try:
            Reviewer(card=answered)._answerCard(3)
        finally:
            seams.ease.uninstall()

        payload = _drawn(seams.web, "question", _card(cid=2))
        assert payload["last"] == {
            "text": "Last card: Hard by Overdue Guard",
            "reason": (
                "12 days late on a 10-day interval: a grade nothing measured is capped "
                "to Hard."
            ),
        }

    def test_an_announcement_redraws_the_card_on_screen(self, seams, monkeypatch):
        evals: list = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        monkeypatch.setattr(anki_compat, "reviewer_side", lambda: "answer")
        monkeypatch.setattr(anki_compat, "current_card", lambda: _card())

        seams.ease.announce_status_change()

        assert len(evals) == 1
        assert json.dumps("→ Hard by Overdue Guard") in evals[0]

    def test_no_redraw_outside_the_reviewer(self, seams, monkeypatch):
        evals: list = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        monkeypatch.setattr(anki_compat, "reviewer_side", lambda: None)

        seams.ease.announce_status_change()

        assert evals == []

    def test_the_configured_corner_and_icon_only(self, overdue):
        ease, web = EasePipeline(), WebInjector()
        ease.add_describer("auto_flip", lambda card: _FLIP)
        settings = GradingStatusSettings(position="bottom_left", compact=True)
        GradingStatusPlugin().on_enable(_ctx("grading_status", settings, ease, web))
        payload = _drawn(web, "question", _card())
        assert (payload["position"], payload["compact"]) == ("bottom_left", True)

    def test_disable_leaves_no_trace(self, seams, monkeypatch):
        evals: list = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)

        seams.status.on_disable(seams.status_ctx)

        assert evals == [_REMOVE_JS]
        assert seams.web.collect_js("question") == ""
        assert seams.web._dynamic_js("question", _card()) == ""
        seams.ease.announce_status_change()  # the listener is gone
        assert evals == [_REMOVE_JS]


class TestAQuestionSidePress:
    """An answer key pressed before the card flips grades nothing (Anki ignores it)."""

    def test_it_leaves_the_staged_score_and_the_last_card_alone(self, seams):
        from aqt.reviewer import Reviewer

        from omnia.core.reviewer.ease_pipeline import MeasuredEase

        staged: dict = {}

        def quiz(card, ease, *, apply=True):
            return staged.pop(card.id, None) if apply else staged.get(card.id)

        seams.ease.add_transformer("word_mastery", quiz, priority=110)
        first, second = _card(cid=1), _card(cid=2)
        _drawn(seams.web, "answer", first)
        seams.ease.install()
        try:
            Reviewer(card=first)._answerCard(3)  # graded Hard by Overdue Guard
            last = seams.ease.last_decision

            staged[2] = MeasuredEase(1)  # the template scored before the card flipped
            reviewer = Reviewer(card=second)
            reviewer.state = "question"
            reviewer._answerCard(3)

            assert staged == {2: MeasuredEase(1)}
            assert seams.ease.last_decision is last
            payload = _drawn(seams.web, "question", second)
            assert payload["last"]["text"] == "Last card: Hard by Overdue Guard"

            reviewer.state = "answer"
            reviewer._answerCard(3)  # the real answer is the one the score grades
        finally:
            seams.ease.uninstall()
        assert reviewer.answered_with == [3, 1]
        assert seams.ease.last_decision.decided_by.plugin_id == "word_mastery"
