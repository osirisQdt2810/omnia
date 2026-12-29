"""Tests for the grading_status feature: the report wording, the payload, and the glue."""

from __future__ import annotations

try:  # stdlib on Python 3.11+; the vendored tomli covers 3.10 (same fallback as loader.py)
    import tomllib  # noqa: TID251 - guarded below for Python 3.10
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 only
    import tomli as tomllib  # type: ignore[no-redef]

import json
import logging
import types

import pytest

from omnia.core.components.config.note_types import OVERRIDES_KEY
from omnia.core.reviewer.bottom_bar import BottomBar, ButtonLook
from omnia.core.reviewer.ease_pipeline import (
    AdjustmentCombiner,
    DifficultyReward,
    EaseDecision,
    EasePipeline,
    EaseStep,
    GraderStatus,
    GradeSource,
    HelpPenalty,
)
from omnia.core.reviewer.web_injector import WebInjector, _inject_css_js
from omnia.core.system import anki_compat
from omnia.plugins.grading.settings.grading_status import (
    _CLEAR_JS,
    _REMOVE_JS,
    GradingStatusSetting,
)
from omnia.plugins.grading.settings.grading_status.config import GradingStatusSettings
from omnia.plugins.grading.settings.grading_status.pill.label import (
    ANSWER,
    DEFAULT_POSITION,
    POSITIONS,
    QUESTION,
    GradingReport,
    normalize_position,
)

_TYPING = GraderStatus("answer_grading", "Answer Grading", "Typing", "on", "typing")
_OVERDUE = GraderStatus(
    "overdue_guard", "Overdue Guard", "Overdue", "overdue → Hard", "12 days late"
)
_FLIP = GraderStatus(
    "auto_flip", "Auto Flip", "Auto-flip Good", "will grade Good", "timer", presses=3
)
_NOT_TYPED = GraderStatus(
    "answer_grading", "Answer Grading", "Typing", "will not apply", applies=False
)


class TestPosition:
    def test_every_place_is_kept(self):
        for position in POSITIONS:
            assert normalize_position(position) == position

    def test_an_unknown_place_is_drawn_in_the_bottom_bar(self):
        assert normalize_position("middle") == DEFAULT_POSITION == "bottom_bar"
        assert normalize_position(None) == "bottom_bar"

    def test_the_settings_default_to_the_bar_and_offer_the_corners(self):
        settings = GradingStatusSettings()
        assert (settings.position, settings.compact) == ("bottom_bar", False)
        field = GradingStatusSettings.__fields__["position"]
        assert (
            field.field_info.extra["choices"]
            == POSITIONS
            == (
                "bottom_bar",
                "top_right",
                "top_left",
                "bottom_right",
                "bottom_left",
            )
        )
        assert set(field.field_info.extra["choice_labels"]) == set(POSITIONS)

    def test_a_place_from_a_newer_build_still_loads(self):
        # ADR-010/024: a synced value this build does not know is translated, not refused.
        settings = GradingStatusSettings.parse_obj({"position": "centre"})
        report = GradingReport(QUESTION, ())
        assert report.payload(position=settings.position, compact=False)[
            "position"
        ] == ("bottom_bar")

    def test_a_corner_an_earlier_build_stored_is_kept(self):
        settings = GradingStatusSettings.parse_obj({"position": "top_right"})
        assert settings.position == "top_right"
        report = GradingReport(QUESTION, ())
        assert report.payload(position=settings.position, compact=False)[
            "position"
        ] == ("top_right")


class TestBarLook:
    def test_the_bar_button_shows_the_icon_and_the_headline(self):
        report = GradingReport(QUESTION, (_FLIP, _OVERDUE))
        headline = "Auto-flip Good · Overdue"
        assert report.bar_look(compact=False) == ButtonLook("⚖", headline, headline)

    def test_icon_only_leaves_the_label_out_but_keeps_the_name(self):
        report = GradingReport(QUESTION, (_FLIP,))
        look = report.bar_look(compact=True)
        assert (look.label, look.tip) == ("", "Auto-flip Good")

    def test_the_payload_says_whether_the_label_is_the_bars(self):
        report = GradingReport(QUESTION, ())
        assert report.payload(position="bottom_bar", compact=False)["bar"] is True
        assert report.payload(position="top_left", compact=False)["bar"] is False
        assert report.payload(position="centre", compact=False)["bar"] is True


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
            "text": "Last card: Hard by Overdue Guard (Good → Hard)",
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
        assert (
            report.last_line()["text"]
            == "Last card: Hard by Overdue Guard (Good → Hard)"
        )


class TestAnswerSide:
    def test_a_rule_that_changed_the_grade(self):
        preview = EaseDecision(1, 3, 2, (EaseStep("overdue_guard", 3, 2, False),))
        report = GradingReport(ANSWER, (_FLIP, _OVERDUE), preview=preview)
        assert report.headline() == "→ Hard by Overdue Guard"

    def test_a_measured_grade_decides_the_verdict(self):
        preview = EaseDecision(1, 3, 3, (EaseStep("answer_grading", 3, 3, True),))
        report = GradingReport(ANSWER, (_TYPING, _OVERDUE), preview=preview)
        payload = report.payload(position="top_right", compact=False)
        assert payload["headline"] == "→ Good by Answer Grading"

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


class TestWhatGradedAndTheAdjustments:
    """The answer side says what measured the answer, and each grader's chain (ADR-112)."""

    def test_a_measured_grade_names_its_grader_and_source(self):
        preview = EaseDecision(
            1,
            3,
            3,
            (EaseStep("answer_grading", 3, 3, True, 1.0, GradeSource.CHOICE),),
        )
        report = GradingReport(
            ANSWER, (_TYPING,), {"answer_grading": "Answer Grading"}, preview=preview
        )

        assert report.score_line() == "→ Good by Answer Grading: 100%"

    def test_the_adjustments_come_before_the_graders_final_score(self):
        adjusted = AdjustmentCombiner().adjust(
            0.8,
            [
                HelpPenalty(0.05, {GradeSource.SPOKEN}, "cue hint"),
                DifficultyReward(0.5, {GradeSource.SPOKEN}, "Memory Stages Level 2"),
            ],
        )
        step = EaseStep(
            "voice_answer",
            3,
            3,
            True,
            adjusted.final,
            GradeSource.SPOKEN,
            adjusted=adjusted,
        )
        report = GradingReport(
            ANSWER,
            (),
            {"voice_answer": "Voice Answer"},
            preview=EaseDecision(1, 3, 3, (step,)),
        )

        assert report.score_line() == (
            "penalty (cue hint −5%) · reward (Memory Stages Level 2 +50%) → "
            "Good by Voice Answer: 88%"
        )

    def test_a_press_says_who_presses(self):
        report = GradingReport(ANSWER, (_FLIP,), preview=EaseDecision(1, 3, 3))

        assert report.score_line() == "→ Good by Auto Flip"
        assert GradingReport(
            ANSWER, (), preview=EaseDecision(1, 3, 3)
        ).score_line() == ("→ your press stands")

    def test_the_question_side_says_neither(self):
        report = GradingReport(QUESTION, (_FLIP,))

        assert report.score_line() == ""

    def test_the_last_card_says_its_source(self):
        last = EaseDecision(
            7,
            3,
            2,
            (
                EaseStep("answer_grading", 3, 3, True, 1.0, GradeSource.TYPED),
                EaseStep("overdue_guard", 3, 2, False),
            ),
        )
        report = GradingReport(
            QUESTION, (), names={"overdue_guard": "Overdue Guard"}, last=last
        )

        assert report.last_line()["text"] == (
            "Last card: Hard by Overdue Guard, from a typed answer (Good → Hard)"
        )

    def test_in_vietnamese(self):
        from omnia.core.language import i18n

        i18n.set_language("vi")
        preview = EaseDecision(
            1, 3, 3, (EaseStep("voice_answer", 3, 3, True, 1.0, GradeSource.SPOKEN),)
        )
        report = GradingReport(
            ANSWER, (), {"voice_answer": "Voice Answer"}, preview=preview
        )

        assert report.score_line() == "→ Good do Voice Answer: 100%"


class TestPayloadAndScript:
    def _payload(self, **kw):
        report = GradingReport(QUESTION, (_FLIP, _NOT_TYPED))
        return report.payload(position="bottom_left", compact=True, **kw)

    def test_the_payload_is_json(self):
        payload = self._payload()
        assert json.loads(json.dumps(payload)) == payload
        assert set(payload) == {
            "position",
            "bar",
            "compact",
            "score",
            "side",
            "headline",
            "title",
            "graders",
            "note",
            "last",
            "orderWarning",
        }
        assert payload["graders"][0] == {
            "id": "auto_flip",
            "name": "Auto Flip",
            "state": "will grade Good",
            "reason": "timer",
            "applies": True,
            "tip": "",
        }

    def test_the_script_carries_the_payload(self):
        js = GradingStatusSetting.render_js(self._payload())
        assert "__PAYLOAD__" not in js
        assert json.dumps(self._payload()) in js
        assert "omnia-grading-status" in js
        assert "innerHTML" not in js  # every string goes in as text

    def test_the_stylesheet_starts_with_the_shared_popover_and_corner_rules(self):
        from omnia.core.reviewer.bottom_bar import POPOVER_CSS
        from omnia.core.reviewer.placement.corner import corner_css
        from omnia.plugins.grading.settings.grading_status import _CSS

        assert _CSS.startswith(
            POPOVER_CSS + corner_css("#omnia-grading-status", "omnia-gs--")
        )
        assert _CSS.count("44px") == 2  # pill.css restates no offset

    def test_the_panel_is_opaque_in_both_themes(self):
        # The card's text showed through a translucent panel. Omnia's tokens are absent in
        # Anki's reviewer, so each colour falls back to a system colour or a solid one.
        import re

        from omnia.plugins.grading.settings.grading_status import _CSS

        panels = re.findall(r"\.omnia-gs__panel \{([^}]*)\}", _CSS)
        backgrounds = [
            line.split(":", 1)[1].strip()
            for rule in panels
            for line in rule.splitlines()
            if line.strip().startswith("background:")
        ]

        assert backgrounds == ["var(--popover, Canvas);", "var(--popover, #202126);"]
        assert "color: var(--fg, CanvasText);" in panels[0]
        assert "var(--hairline-strong, ButtonBorder)" in panels[0]

    def test_remove_takes_the_label_and_its_style(self):
        # The style id is the web injector's (omnia-style-<plugin id>); pinned here because
        # pill.js names it as a literal.
        style_id = "omnia-style-grading_status"
        assert style_id in _inject_css_js("grading_status", "x")
        assert style_id in _REMOVE_JS
        assert "omnia-grading-status" in _REMOVE_JS


# --- the glue, against the real seams and the real grading plugins -----------------------
def _ctx(plugin_id: str, settings, ease: EasePipeline, web: WebInjector, bar=None):
    return types.SimpleNamespace(
        plugin_id=plugin_id,
        settings=settings,
        log=logging.getLogger("omnia.test"),
        ease=ease,
        web=web,
        bar=bar or BottomBar(web),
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
    from omnia.plugins.grading.overdue_guard import OverdueGuardPlugin
    from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings

    ease, web = EasePipeline(), WebInjector()
    bar = BottomBar(web)
    guard = OverdueGuardPlugin()
    guard_ctx = _ctx("overdue_guard", OverdueGuardSettings(), ease, web, bar)
    guard.on_enable(guard_ctx)
    status = GradingStatusSetting()
    status_ctx = _ctx("grading_status", GradingStatusSettings(), ease, web, bar)
    status.on_enable(status_ctx)
    return types.SimpleNamespace(
        ease=ease,
        web=web,
        bar=bar,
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
    def test_is_always_on_with_no_card_in_the_grading_category(self):
        # It explains how the grading features combine; it is not one of them to turn on.
        from omnia.core.components.sections import SectionSetting
        from omnia.core.registry import get_registered, registered_features

        cls = get_registered()["grading_status"]
        assert cls is GradingStatusSetting
        assert issubclass(cls, SectionSetting)
        assert "grading_status" not in registered_features()
        assert cls.group == "Grading"  # where its settings button sits
        assert cls.switch_setting == "show_label"
        assert "show_label" in GradingStatusSettings.__fields__

    def test_the_label_is_shown_by_default(self):
        assert GradingStatusSettings().show_label is True

    def test_a_hidden_label_draws_and_hooks_nothing(self, overdue, monkeypatch):
        evals: list = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        monkeypatch.setattr(anki_compat, "reviewer_side", lambda: "answer")
        monkeypatch.setattr(anki_compat, "current_card", lambda: _card())
        ease, web = EasePipeline(), WebInjector()
        ease.add_describer("auto_flip", lambda card: _FLIP)
        settings = GradingStatusSettings(show_label=False)
        GradingStatusSetting().on_enable(_ctx("grading_status", settings, ease, web))

        assert web.collect_js("question") == ""
        assert web._dynamic_js("question", _card()) == ""
        ease.announce_status_change()  # no listener redraws it either
        assert evals == []

    def test_each_note_type_draws_its_own_label(self, overdue, monkeypatch):
        """Shown on one, hidden or switched off on others, in the place and size each chose."""
        monkeypatch.setattr(anki_compat, "card_note_type_id", lambda card: card.ntid)
        section = {
            "show_label": False,
            OVERRIDES_KEY: {
                "1": {
                    "name": "Vocab",
                    "values": {
                        "show_label": True,
                        "position": "top_left",
                        "compact": True,
                        "grader_order": {},
                    },
                },
                "2": {
                    "name": "Off",
                    "enabled": False,
                    "values": {"show_label": True},
                },
            },
        }
        ease, web = EasePipeline(), WebInjector()
        ease.add_describer("auto_flip", lambda _card: _FLIP)
        ctx = _ctx("grading_status", GradingStatusSettings(show_label=False), ease, web)
        ctx.config = types.SimpleNamespace(raw_section=lambda _id: section)
        GradingStatusSetting().on_enable(ctx)

        def drawn(ntid: int) -> str:
            card = _card()
            card.ntid = ntid
            return web._dynamic_js(QUESTION, card)

        assert '"position": "top_left"' in drawn(1)
        assert _CLEAR_JS.strip() in drawn(2)  # switched off there
        assert _CLEAR_JS.strip() in drawn(3)  # the feature's own: hidden

    def test_a_hidden_label_still_tears_down(self, monkeypatch):
        # Showing it again reloads the plugin: on_disable runs on an enable that hooked nothing.
        evals: list = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        ease, web = EasePipeline(), WebInjector()
        ctx = _ctx("grading_status", GradingStatusSettings(show_label=False), ease, web)
        plugin = GradingStatusSetting()
        plugin.on_enable(ctx)

        plugin.on_disable(ctx)

        assert evals == [_REMOVE_JS]

    def test_the_css_is_injected_on_both_sides(self, seams):
        css = seams.web.collect_js("question")
        assert "omnia-style-grading_status" in css
        assert seams.web.collect_js("answer") == css

    def test_question_side_lists_the_active_graders(self, seams):
        payload = _drawn(seams.web, "question", _card())
        assert payload["headline"] == "Overdue"
        assert payload["graders"][0]["state"] == "overdue → Hard"
        assert payload["position"] == "bottom_bar"

    def test_answer_side_says_the_grade_and_who_decided_it(self, seams):
        payload = _drawn(seams.web, "answer", _card())
        assert payload["headline"] == "→ Hard by Overdue Guard"
        assert payload["title"] == "This card will be graded"

    def test_the_preview_never_consumes_a_staged_grade(self, seams):
        staged = {1: 4}

        def typed(card, ease, *, apply=True):
            return staged.pop(card.id, None) if apply else staged.get(card.id)

        seams.ease.add_transformer("answer_grading", typed, priority=100)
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
        assert (
            payload["last"]["text"] == "Last card: Hard by Overdue Guard (Good → Hard)"
        )
        assert payload["note"].startswith("No grading feature is on")

    def test_a_failing_report_costs_the_label_not_the_other_scripts(
        self, seams, monkeypatch
    ):
        def broken(*_args, **_kwargs):
            raise RuntimeError("boom")

        # The pipeline isolates its graders and describers; a fault in the preview itself is
        # the path that is not.
        monkeypatch.setattr(seams.ease, "decide", broken)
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
            "text": "Last card: Hard by Overdue Guard (Good → Hard)",
            "reason": (
                "12 days late on a 10-day interval: a grade nothing measured is lowered "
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
        GradingStatusSetting().on_enable(_ctx("grading_status", settings, ease, web))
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


class TestInTheBottomBar:
    """The default place (ADR-038): the label is the bar's button, the card holds its panel."""

    def test_the_label_is_a_panel_button_after_voice_answers(self, seams):
        _drawn(seams.web, "question", _card())
        [spec] = seams.bar.specs()
        assert (spec["plugin"], spec["order"], spec["panel"]) == (
            "grading_status",
            20,
            True,
        )
        assert (spec["icon"], spec["label"]) == ("⚖", "Overdue")

    def test_the_answer_side_puts_the_verdict_on_the_button(self, seams):
        _drawn(seams.web, "answer", _card())
        assert seams.bar.specs()[0]["label"] == "→ Hard by Overdue Guard"

    def test_icon_only_keeps_just_the_scale(self, overdue):
        ease, web = EasePipeline(), WebInjector()
        ease.add_describer("auto_flip", lambda card: _FLIP)
        ctx = _ctx("grading_status", GradingStatusSettings(compact=True), ease, web)
        GradingStatusSetting().on_enable(ctx)
        _drawn(web, "question", _card())
        assert ctx.bar.specs()[0]["label"] == ""

    def test_with_nothing_to_say_the_button_is_taken_off(self, seams):
        _drawn(seams.web, "question", _card())
        seams.guard.on_disable(seams.guard_ctx)
        assert seams.web._dynamic_js("question", _card()) == _CLEAR_JS
        assert seams.bar.specs() == []

    def test_an_announcement_relabels_the_button(self, seams, monkeypatch):
        monkeypatch.setattr(anki_compat, "reviewer_eval", lambda js: None)
        monkeypatch.setattr(anki_compat, "reviewer_side", lambda: "answer")
        monkeypatch.setattr(anki_compat, "current_card", lambda: _card())
        _drawn(seams.web, "question", _card())

        seams.ease.announce_status_change()

        assert seams.bar.specs()[0]["label"] == "→ Hard by Overdue Guard"

    def test_a_corner_puts_nothing_in_the_bar(self, overdue):
        ease, web = EasePipeline(), WebInjector()
        ease.add_describer("auto_flip", lambda card: _FLIP)
        ctx = _ctx(
            "grading_status", GradingStatusSettings(position="top_left"), ease, web
        )
        GradingStatusSetting().on_enable(ctx)
        assert _drawn(web, "question", _card())["position"] == "top_left"
        assert ctx.bar.specs() == []

    def test_disable_takes_the_button_away(self, seams, monkeypatch):
        monkeypatch.setattr(anki_compat, "reviewer_eval", lambda js: None)
        _drawn(seams.web, "question", _card())
        seams.status.on_disable(seams.status_ctx)
        assert seams.bar.specs() == []
        seams.bar.show("grading_status", ButtonLook("⚖"))  # a late redraw draws nothing
        assert seams.bar.specs() == []


#: The card webview, and what of Grading Status' element a learner could see.
_SNAP = """
function snap() {
  var root = document.getElementById("omnia-grading-status");
  out.push({cls: root.className, panel: root.getAttribute("data-omnia-panel"),
    open: root.hasAttribute("data-omnia-open"),
    names: root.querySelectorAll(".omnia-gs__name").map(function (n) { return n.textContent; })});
}
"""


class TestTheScriptInTheBar:
    def _render(self, position: str) -> str:
        report = GradingReport(QUESTION, (_FLIP, _OVERDUE))
        return GradingStatusSetting.render_js(
            report.payload(position=position, compact=False)
        )

    def test_in_the_bar_the_element_is_only_a_panel_saying_the_headline(
        self, run_in_page
    ):
        (state,) = run_in_page(_SNAP, self._render("bottom_bar"), "snap();")
        assert state["cls"] == "omnia-gs--bar"
        assert state["panel"] == "grading_status"
        assert "Auto-flip Good · Overdue" in state["names"]

    def test_a_redraw_keeps_a_panel_the_bar_opened(self, run_in_page):
        (state,) = run_in_page(
            _SNAP,
            self._render("bottom_bar"),
            'document.getElementById("omnia-grading-status")'
            '.setAttribute("data-omnia-open", "");',
            self._render("bottom_bar"),
            "snap();",
        )
        assert state["open"] is True

    def test_a_corner_is_not_a_panel(self, run_in_page):
        (state,) = run_in_page(
            _SNAP, self._render("bottom_bar"), self._render("top_left"), "snap();"
        )
        assert (state["cls"], state["panel"], state["open"]) == (
            "omnia-gs--top_left",
            None,
            False,
        )


class TestTheOrderIsHandedToThePipeline:
    """Grading Status owns the learner's order; the pipeline never reads its section."""

    class _Config:
        def __init__(self, section: dict) -> None:
            self.section = section

        def raw_section(self, _plugin_id: str) -> dict:
            return dict(self.section)

    def _enabled(self, section: dict, **settings):
        ease, web = EasePipeline(), WebInjector()
        ease.add_transformer("a", lambda c, e, **_: None, 100)
        ease.add_transformer("b", lambda c, e, **_: None, 105)
        ctx = _ctx(
            "grading_status",
            GradingStatusSettings(**settings),
            ease,
            web,
        )
        ctx.config = self._Config(section)
        plugin = GradingStatusSetting()
        plugin.on_enable(ctx)
        return plugin, ctx, ease

    def test_even_with_the_label_hidden(self):
        _plugin, _ctx, ease = self._enabled(
            {}, show_label=False, grader_order={"b": 50}
        )

        assert ease.order_overrides() == {"b": 50}
        assert [slot.plugin_id for slot in ease.grader_order()] == ["b", "a"]

    def test_a_note_types_own_order_is_handed_over_too(self, monkeypatch):
        section = {
            "note_type_overrides": {
                "77": {"name": "Vocab", "values": {"grader_order": {"b": 50}}},
                "78": {"name": "Other", "values": {"compact": True}},
            }
        }
        _plugin, _ctx, ease = self._enabled(section)
        monkeypatch.setattr(anki_compat, "card_note_type_id", lambda card: card.ntid)

        own = ease.grader_order(types.SimpleNamespace(ntid=77))
        other = ease.grader_order(types.SimpleNamespace(ntid=78))

        assert [slot.plugin_id for slot in own] == ["b", "a"]
        assert [slot.plugin_id for slot in other] == ["a", "b"]

    def test_a_card_templates_own_order_is_handed_over_too(self, monkeypatch):
        section = {
            "note_type_overrides": {
                "77": {"name": "Vocab", "values": {"grader_order": {"b": 50}}},
            }
        }
        _plugin, _ctx, ease = self._enabled(
            section, template_overrides={"77": {"mean2word": {"a": 10, "b": 20}}}
        )
        monkeypatch.setattr(anki_compat, "card_note_type_id", lambda card: card.ntid)
        monkeypatch.setattr(anki_compat, "card_template_name", lambda card: card.tpl)

        def order(tpl: str) -> list:
            card = types.SimpleNamespace(ntid=77, tpl=tpl)
            return [slot.plugin_id for slot in ease.grader_order(card)]

        assert order("mean2word") == ["a", "b"]  # the template's own
        assert order("word2mean") == ["b", "a"]  # the note type's

    def test_the_template_orders_persist_in_the_section(self):
        values = GradingStatusSettings(
            template_overrides={"77": {"mean2word": {"a": 10}}}
        ).dict()

        assert GradingStatusSettings.parse_obj(values).template_overrides == {
            "77": {"mean2word": {"a": 10}}
        }

    def test_a_card_scope_is_not_an_order(self):
        from omnia.plugins.grading.settings.grading_status import GradingStatusSetting

        ctx = types.SimpleNamespace(
            plugin_id="grading_status",
            config=types.SimpleNamespace(
                raw_section=lambda _id: {
                    "note_type_overrides": {
                        "77": {
                            "name": "Vocab",
                            "cards": {"a": {"values": {"grader_order": {"b": 50}}}},
                        }
                    }
                }
            ),
        )

        assert GradingStatusSetting.orders_by_note_type(ctx) == {}

    def test_disabling_clears_it(self):
        plugin, ctx, ease = self._enabled({}, grader_order={"b": 50})

        plugin.on_disable(ctx)

        assert ease.order_overrides() == {}

    def test_a_rule_moved_first_is_warned_of_under_its_row(self, seams):
        seams.ease.add_transformer(
            "answer_grading",
            lambda c, e, **_: None,
            100,
            describer=lambda card: _TYPING,
        )
        seams.ease.set_order_overrides({"overdue_guard": 10})

        payload = _drawn(seams.web, "answer", _card())

        assert payload["orderWarning"]["after"] == "overdue_guard"
        assert payload["orderWarning"]["text"].startswith(
            "Overdue Guard runs before Answer Grading"
        )
        assert _drawn(seams.web, "question", _card())["orderWarning"] is not None
        seams.ease.set_order_overrides({})
        assert _drawn(seams.web, "answer", _card())["orderWarning"] is None


class TestAQuestionSidePress:
    """An answer key pressed before the card flips grades nothing (Anki ignores it)."""

    def test_it_leaves_the_staged_score_and_the_last_card_alone(self, seams):
        from aqt.reviewer import Reviewer

        from omnia.core.reviewer.ease_pipeline import MeasuredEase

        staged: dict = {}

        def quiz(card, ease, *, apply=True):
            return staged.pop(card.id, None) if apply else staged.get(card.id)

        seams.ease.add_transformer("answer_grading", quiz, priority=100)
        first, second = _card(cid=1), _card(cid=2)
        _drawn(seams.web, "answer", first)
        seams.ease.install()
        try:
            Reviewer(card=first)._answerCard(3)  # graded Hard by Overdue Guard
            last = seams.ease.last_decision

            # The template scored before the card flipped.
            staged[2] = MeasuredEase(1, 0.0, GradeSource.CHOICE)
            reviewer = Reviewer(card=second)
            reviewer.state = "question"
            reviewer._answerCard(3)

            assert staged == {2: MeasuredEase(1, 0.0, GradeSource.CHOICE)}
            assert seams.ease.last_decision is last
            payload = _drawn(seams.web, "question", second)
            assert (
                payload["last"]["text"]
                == "Last card: Hard by Overdue Guard (Good → Hard)"
            )

            reviewer.state = "answer"
            reviewer._answerCard(3)  # the real answer is the one the score grades
        finally:
            seams.ease.uninstall()
        assert reviewer.answered_with == [3, 1]
        assert seams.ease.last_decision.decided_by.plugin_id == "answer_grading"


# --- the switch it used to have -----------------------------------------------------------
def _write_switch(config_dir, enabled: bool) -> None:
    """Store the old ``[plugins.grading_status]`` switch, as an earlier build wrote it."""
    with (config_dir / "omnia.toml").open("a", encoding="utf-8") as handle:
        handle.write(f"\n[plugins.grading_status]\nenabled = {str(enabled).lower()}\n")


def _repo(config_dir):
    from omnia.core.components.config import ConfigLoader, ConfigRepository

    return ConfigRepository(ConfigLoader(config_dir))


@pytest.fixture
def only_grading_status():
    """A registry holding Grading Status alone, so a real manager starts nothing else."""
    from omnia.core import registry

    snapshot = dict(registry.COMPONENT_REGISTRY)
    registry.COMPONENT_REGISTRY.clear()
    registry.COMPONENT_REGISTRY["grading_status"] = GradingStatusSetting
    yield
    registry.COMPONENT_REGISTRY.clear()
    registry.COMPONENT_REGISTRY.update(snapshot)


class TestTheSwitchItUsedToHave:
    """``show_label`` replaced the on/off switch, and starts from what that switch said."""

    def test_switched_off_before_means_the_label_starts_hidden(self, config_dir):
        _write_switch(config_dir, False)

        assert _repo(config_dir).feature_settings("grading_status").show_label is False

    def test_switched_on_before_or_never_touched_means_shown(self, config_dir):
        assert _repo(config_dir).feature_settings("grading_status").show_label is True
        _write_switch(config_dir, True)
        assert _repo(config_dir).feature_settings("grading_status").show_label is True

    def test_a_saved_setting_wins_and_the_old_flag_is_never_rewritten(self, config_dir):
        _write_switch(config_dir, False)
        repo = _repo(config_dir)

        repo.update_section("grading_status", {"show_label": True})

        assert _repo(config_dir).feature_settings("grading_status").show_label is True
        stored = tomllib.loads((config_dir / "omnia.toml").read_text(encoding="utf-8"))
        assert stored["plugins"]["grading_status"] == {"enabled": False}

    def test_it_runs_with_the_old_switch_off_and_draws_nothing(
        self, config_dir, tmp_path, only_grading_status
    ):
        from omnia.core.manager import PluginManager
        from omnia.core.plugin import AddonPaths

        _write_switch(config_dir, False)
        web = WebInjector()
        manager = PluginManager(
            _repo(config_dir),
            AddonPaths(tmp_path, tmp_path / "web", tmp_path / "uf"),
            web=web,
        )
        manager.setup()
        try:
            assert manager.is_active("grading_status") is True
            assert "omnia-style-grading_status" not in web.collect_js("question")
            # The switch cannot be pressed any more, and pressing it through the API writes
            # nothing: the old flag stays what the user left it.
            manager.set_enabled("grading_status", True)
            assert manager.config.feature_settings("grading_status").show_label is False
        finally:
            manager.teardown()

    def test_showing_it_again_from_the_settings_draws_it(
        self, config_dir, tmp_path, only_grading_status
    ):
        from omnia.core.manager import PluginManager
        from omnia.core.plugin import AddonPaths

        _write_switch(config_dir, False)
        web = WebInjector()
        manager = PluginManager(
            _repo(config_dir),
            AddonPaths(tmp_path, tmp_path / "web", tmp_path / "uf"),
            web=web,
        )
        manager.setup()
        try:
            # What saving the settings panel does: write the section, then reload.
            manager.config.update_section("grading_status", {"show_label": True})
            manager.reload("grading_status")

            assert "omnia-style-grading_status" in web.collect_js("question")
        finally:
            manager.teardown()


class TestTheScores:
    """Each grader's score and each rule's change, read off the fold's own record."""

    def _report(self, *steps):
        return GradingReport(
            ANSWER,
            (),
            names={
                "voice_answer": "Voice Answer",
                "answer_grading": "Answer Grading",
                "overdue_guard": "Overdue Guard",
            },
            preview=EaseDecision(1, 3, steps[-1].after, tuple(steps)),
        )

    def test_a_spoken_score_with_its_self_correction(self):
        step = EaseStep(
            "voice_answer",
            3,
            2,
            True,
            0.75,
            GradeSource.SPOKEN,
            1.0,
            (("self-correction", 0.25),),
        )

        assert self._report(step).score_line() == "→ Hard by Voice Answer: 75%"

    def test_a_typed_score_and_the_help_it_paid(self):
        step = EaseStep(
            "answer_grading", 3, 3, True, 0.81, GradeSource.TYPED, 0.9, (("help", 0.1),)
        )

        assert self._report(step).score_line() == "→ Good by Answer Grading: 81%"

    def test_a_quiz_share_right(self):
        step = EaseStep("answer_grading", 3, 2, True, 0.6, GradeSource.CHOICE)

        assert self._report(step).score_line() == "→ Hard by Answer Grading: 60%"

    def test_a_rule_that_changed_the_grade_decides_the_line(self):
        steps = (
            EaseStep("answer_grading", 3, 3, True, 1.0, GradeSource.TYPED),
            EaseStep("overdue_guard", 3, 2, False),
        )

        assert self._report(*steps).score_line() == "→ Hard by Overdue Guard"

    def test_only_the_measurement_that_stood_is_said(self):
        steps = (
            EaseStep("answer_grading", 3, 4, True, 1.0, GradeSource.TYPED),
            EaseStep("voice_answer", 4, 2, True, 0.6, GradeSource.SPOKEN),
            EaseStep("overdue_guard", 2, 2, False),
        )
        report = self._report(*steps)

        assert report.score_line() == "→ Hard by Voice Answer: 60%"
        assert report.verdict() == "→ Hard by Voice Answer"

    def test_a_grader_row_tip_names_its_bands(self):
        status = GraderStatus(
            "voice_answer",
            "Voice Answer",
            "Voice",
            "measured: Hard",
            bands="Again < 50% ≤ Hard",
        )
        payload = GradingReport(ANSWER, (status,)).payload(position="", compact=False)

        assert payload["graders"][0]["tip"] == "Bands: Again < 50% ≤ Hard"
