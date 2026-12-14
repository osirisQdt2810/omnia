"""Tests for the display_interval feature (interval formatting + the grading-bar label).

The plugin no longer uses the card-webview injector: it drives the reviewer's persistent
BOTTOM (grading) bar directly off the show-question / show-answer hooks via
``anki_compat.reviewer_bottom_eval``. These tests stub that eval to capture the JS and hand
the plugin a tiny fake context (ease pipeline + a settings object carrying ``text_color``).
"""

from __future__ import annotations

import json
import re
import types

from omnia.core.reviewer.ease_pipeline import (
    EasePipeline,
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.core.system import anki_compat
from omnia.plugins.grading.settings.display_interval import DisplayIntervalSetting
from omnia.plugins.grading.settings.display_interval.formatting.interval_text import (
    button_interval,
    format_interval,
)
from tests.conftest import FakeCard

_DAY = 86_400


def _plugin_with_ctx(
    ease: EasePipeline, text_color: str = "#c62828"
) -> DisplayIntervalSetting:
    """A plugin whose ``_ctx`` exposes just the ease pipeline + a ``text_color`` setting."""
    plugin = DisplayIntervalSetting()
    plugin._ctx = types.SimpleNamespace(
        ease=ease, settings=types.SimpleNamespace(text_color=text_color)
    )
    return plugin


class TestFormatInterval:
    def test_format_interval_buckets(self):
        assert format_interval(0) == "0"
        assert format_interval(30) == "<1m"
        assert format_interval(90) == "<2m"  # sub-10-minute -> "<Nm" (reference parity)
        assert format_interval(60 * 12) == "12m"  # 10+ minutes -> "Nm"
        assert format_interval(3600) == "1h"
        assert format_interval(86_400) == "1d"
        assert format_interval(86_400 * 45) == "2mo"
        assert format_interval(86_400 * 400) == "1.1y"


class TestButtonInterval:
    """What an answer button's time reads once the graders change what it does."""

    def test_a_button_the_graders_lower_keeps_ankis_text(self):
        # The grading-status pill already says the grade will change.
        assert button_interval(3, 2, 40 * _DAY, 12 * _DAY) is None

    def test_a_button_kept_but_rescheduled_shows_before_and_after(self):
        assert button_interval(2, 2, 25 * _DAY, 12 * _DAY) == "25d → 12d"
        assert button_interval(2, 2, 30 * _DAY, 12 * _DAY) == "1mo → 12d"

    def test_a_button_nothing_changes_keeps_ankis_text(self):
        assert button_interval(3, 3, 40 * _DAY, 40 * _DAY) is None

    def test_a_press_turned_into_again_keeps_ankis_text(self):
        assert button_interval(3, 1, 40 * _DAY, 600) is None


def _bar_buttons(js: str) -> dict:
    """The ``{ease: text}`` map the BUTTONS snippet was filled with."""
    return json.loads(re.search(r"const texts = (\{.*?\});", js).group(1))


class TestTheAnswerButtons:
    """On a late card, only a button that keeps its grade but waits longer is rewritten."""

    _ANKI = {1: 600, 2: 25 * _DAY, 3: 40 * _DAY, 4: 60 * _DAY}

    def _late_card_pipeline(self, *, measured=None) -> EasePipeline:
        ease = EasePipeline()
        if measured is not None:
            ease.add_transformer("typed", lambda c, e, **_: measured, priority=100)
        # Overdue Guard's shape: Good/Easy pressed become Hard, and Hard waits 12 days.
        ease.add_transformer(
            "guard", lambda c, e, **_: 2 if e >= 3 else None, priority=200, rule=True
        )
        ease.add_describer(
            "guard",
            lambda c: GraderStatus(
                "guard",
                "Guard",
                "G",
                "Hard: 25 days → 12 days",
                intervals=((2, 12 * _DAY),),
            ),
            priority=200,
        )
        return ease

    def _drawn(self, ease, monkeypatch) -> str:
        evals: list[str] = []
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, e: self._ANKI[e]
        )
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", evals.append)
        _plugin_with_ctx(ease)._on_answer(FakeCard(id=1))
        [js] = evals
        return js

    def test_only_hard_is_rewritten(self, monkeypatch):
        js = self._drawn(self._late_card_pipeline(), monkeypatch)

        # Good and Easy are lowered to Hard: they keep Anki's text (the pill says so).
        assert _bar_buttons(js) == {"2": "25d → 12d"}

    def test_the_label_says_the_capped_interval(self, monkeypatch):
        js = self._drawn(self._late_card_pipeline(), monkeypatch)

        assert '"interval: 12d"' in js

    def test_a_measured_grade_leaves_the_buttons_to_the_status_line(self, monkeypatch):
        js = self._drawn(
            self._late_card_pipeline(measured=MeasuredEase(3, 1.0, GradeSource.TYPED)),
            monkeypatch,
        )

        assert _bar_buttons(js) == {}

    def test_with_no_transformer_every_button_keeps_ankis_text(self, monkeypatch):
        js = self._drawn(EasePipeline(), monkeypatch)

        assert _bar_buttons(js) == {}
        assert "data-omnia-anki" in js  # an earlier rewrite is put back


class TestARedrawForAGradeThatLandsLate:
    """The label is drawn at show-answer; answer_grading's ease arrives after that.

    So the late grader announces its grade on the ease pipeline's status bus and the plugin
    listens there and redraws. Before this, a mistyped
    answer left the bar reading the interval for an ungraded Good next to a button about to
    grade the card Hard — a correct number for a question nobody was asking.
    """

    def test_enabling_listens_and_disabling_stops(self, monkeypatch):
        # Through the real on_enable/on_disable: an announcement nobody listens to redraws
        # nothing, and a listener that outlives the switch would draw for a disabled feature.
        redraws: list = []
        monkeypatch.setattr(anki_compat, "subscribe_hook", lambda *_a, **_k: None)
        monkeypatch.setattr(anki_compat, "unsubscribe_hook", lambda *_a, **_k: None)
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", lambda _js: None)
        ctx = types.SimpleNamespace(
            ease=EasePipeline(),
            settings=types.SimpleNamespace(text_color="#c62828", show_interval=True),
        )
        plugin = DisplayIntervalSetting()
        monkeypatch.setattr(plugin, "_refresh", lambda: redraws.append(1))

        plugin.on_enable(ctx)
        ctx.ease.announce_status_change()
        assert redraws == [1]

        plugin.on_disable(ctx)
        ctx.ease.announce_status_change()
        assert redraws == [1]

    def test_a_refresh_redraws_with_the_ease_staged_since(self, monkeypatch):
        evals: list[str] = []
        staged: dict = {}
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, ease: ease * 86_400
        )
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", evals.append)
        monkeypatch.setattr(anki_compat, "reviewer_side", lambda: "answer")
        monkeypatch.setattr(anki_compat, "current_card", lambda: FakeCard(id=1))

        ease = EasePipeline()
        # A transformer that stages LATE, the way answer_grading's pycmd result does.
        ease.add_transformer(
            "typed", lambda card, e, **_: staged.get("ease"), priority=100
        )
        plugin = _plugin_with_ctx(ease)

        plugin._on_answer(FakeCard(id=1))
        assert "3d" in evals[-1], evals[-1]  # an ungraded Good

        staged["ease"] = 2  # the typing measurement lands: Hard
        plugin._refresh()

        assert "2d" in evals[-1], evals[-1]

    def test_a_refresh_on_the_question_side_draws_nothing(self, monkeypatch):
        # The question hook has just HIDDEN the label; a stale redraw would put the previous
        # card's interval back on screen over a question the user has not turned over.
        evals: list[str] = []
        # Patched so the ONLY thing that can stop a draw here is the side check — without it,
        # this passed because computing an interval with no Anki simply raised.
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, ease: 3 * 86_400
        )
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", evals.append)
        monkeypatch.setattr(anki_compat, "reviewer_side", lambda: "question")
        monkeypatch.setattr(anki_compat, "current_card", lambda: FakeCard(id=1))

        _plugin_with_ctx(EasePipeline())._refresh()

        assert evals == []

    def test_a_refresh_with_no_card_is_harmless(self, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, ease: 3 * 86_400
        )
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", evals.append)
        monkeypatch.setattr(anki_compat, "reviewer_side", lambda: "answer")
        monkeypatch.setattr(anki_compat, "current_card", lambda: None)

        _plugin_with_ctx(EasePipeline())._refresh()

        assert evals == []


class TestAnswerLabel:
    def test_answer_evals_pipeline_ease_and_formats(self, monkeypatch):
        captured: dict = {}
        evals: list[str] = []

        def fake_next_ivl(card, ease):
            captured["ease"] = ease
            return 3 * 86_400  # 3 days

        monkeypatch.setattr(anki_compat, "next_interval_seconds", fake_next_ivl)
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", evals.append)

        ease = EasePipeline()
        ease.add_transformer(
            "guard", lambda card, e, **_: 2, priority=200, rule=True
        )  # force Hard
        _plugin_with_ctx(ease)._on_answer(FakeCard(id=1))

        assert captured["ease"] == 2  # used the pipeline-effective ease, not raw Good
        assert len(evals) == 1
        assert "interval: 3d" in evals[0]

    def test_answer_uses_nondestructive_preview(self, monkeypatch):
        # The label must PREVIEW (apply=False): an apply-aware, staged transformer (like
        # answer_grading) is peeked, not consumed, so the real grade still receives it.
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, ease: 86_400
        )
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", lambda _js: None)

        pending = {1: 2}

        def staged(card, ease, *, apply=True):
            cid = card.id
            return pending.pop(cid, None) if apply else pending.get(cid)

        ease = EasePipeline()
        ease.add_transformer("typed", staged, priority=100)
        _plugin_with_ctx(ease)._on_answer(FakeCard(id=1))
        # The preview did NOT consume the staged ease; the real grade still gets it.
        assert ease.compute_ease(FakeCard(id=1), 3) == 2

    def test_answer_noop_when_no_interval(self, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, ease: None
        )
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", evals.append)

        _plugin_with_ctx(EasePipeline())._on_answer(FakeCard(id=1))
        assert evals == []  # nothing pushed to the bar when there's no interval

    def test_answer_tolerates_extra_hook_args(self, monkeypatch):
        # The reviewer_did_show_answer hook passes the card first; extra args must not break it.
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, ease: 86_400
        )
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", lambda _js: None)
        _plugin_with_ctx(EasePipeline())._on_answer(FakeCard(id=1), "extra")  # no raise


class TestQuestionHides:
    def test_question_evals_hide(self, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", evals.append)

        _plugin_with_ctx(EasePipeline())._on_question(FakeCard(id=1))
        assert len(evals) == 1
        assert "__TA_NEXT_IVL" in evals[0]
        assert "none" in evals[0]  # hides via display = 'none'


class TestRenderJs:
    def test_render_js_substitutes_text_and_color(self):
        js = _plugin_with_ctx(EasePipeline(), text_color="#00ff00")._render_js(
            "interval: 3d"
        )
        assert '"interval: 3d"' in js  # JSON-encoded label
        assert '"#00ff00"' in js  # JSON-encoded configured colour
        assert "__TEXT__" not in js  # placeholders fully substituted
        assert "__COLOR__" not in js
        assert "__TA_NEXT_IVL" in js  # load-bearing element id preserved


class TestEnableDisable:
    def _ctx(self, *, shown: bool = True):
        return types.SimpleNamespace(
            ease=EasePipeline(),
            settings=types.SimpleNamespace(text_color="#c62828", show_interval=shown),
        )

    def test_enable_subscribes_both_hooks(self, gui_hooks):
        DisplayIntervalSetting().on_enable(self._ctx())
        assert gui_hooks.reviewer_did_show_question.count() == 1
        assert gui_hooks.reviewer_did_show_answer.count() == 1

    def test_while_the_interval_is_hidden_nothing_is_hooked(
        self, gui_hooks, monkeypatch
    ):
        # It is always on (ADR-041): "off" is its setting, so enabling it must do nothing.
        redraws: list = []
        plugin = DisplayIntervalSetting()
        monkeypatch.setattr(plugin, "_refresh", lambda: redraws.append(1))
        ctx = self._ctx(shown=False)

        plugin.on_enable(ctx)
        ctx.ease.announce_status_change()

        assert gui_hooks.reviewer_did_show_question.count() == 0
        assert gui_hooks.reviewer_did_show_answer.count() == 0
        assert gui_hooks.card_will_show.count() == 0
        assert redraws == []

    def test_disabling_a_hidden_one_is_harmless(self, gui_hooks, monkeypatch):
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", lambda _js: None)
        plugin = DisplayIntervalSetting()
        ctx = self._ctx(shown=False)
        plugin.on_enable(ctx)

        plugin.on_disable(ctx)

        assert gui_hooks.reviewer_did_show_answer.count() == 0

    def test_disable_unsubscribes_and_removes_label(self, gui_hooks, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", evals.append)

        plugin = DisplayIntervalSetting()
        ctx = self._ctx()
        plugin.on_enable(ctx)
        plugin.on_disable(ctx)

        assert gui_hooks.reviewer_did_show_question.count() == 0
        assert gui_hooks.reviewer_did_show_answer.count() == 0
        # Teardown removes the label from the bottom bar (REMOVE snippet references its id).
        assert any("__TA_NEXT_IVL" in js for js in evals)


class TestTemplatesHearTheCorrection:
    """``window.omniaIntervals`` is prepended before the typing grade exists — so it is said again.

    The prepend cannot carry a measurement that has not happened: answer_grading reports after
    the answer is on screen. A template branching on ``next_seconds`` ("read the definition
    aloud while the answer is still shaky") therefore saw the ungraded Good in exactly the case
    it exists for. A redraw cannot reach a script that already ran, but it can set the global
    again and fire the event the contract already defines.
    """

    def _plugin(self, ease, monkeypatch, staged, expose=True):
        import types as _t

        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, e: e * 86_400
        )
        monkeypatch.setattr(anki_compat, "reviewer_side", lambda: "answer")
        monkeypatch.setattr(anki_compat, "current_card", lambda: FakeCard(id=1, ivl=6))
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", lambda _js: None)
        ease.add_transformer(
            "typed", lambda card, e, **_: staged.get("ease"), priority=100
        )
        plugin = DisplayIntervalSetting()
        plugin._ctx = _t.SimpleNamespace(
            ease=ease,
            settings=_t.SimpleNamespace(
                text_color="#c62828", expose_to_templates=expose
            ),
        )
        return plugin

    def test_the_refresh_republishes_the_value_and_fires_the_event(self, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        staged: dict = {}
        plugin = self._plugin(EasePipeline(), monkeypatch, staged)

        first = plugin._on_card_will_show(
            "<b>a</b>", FakeCard(id=1, ivl=6), "reviewAnswer"
        )
        assert '"next_label": "3d"' in first  # an ungraded Good

        staged["ease"] = 2  # the typing measurement lands: Hard
        plugin._refresh()

        assert evals, "the card webview was never told"
        assert '"next_label": "2d"' in evals[-1]
        assert "window.omniaIntervals = " in evals[-1]
        assert "omnia:intervals" in evals[-1], "templates listen for this event"

    def test_the_prepend_and_the_correction_say_the_same_shape(self, monkeypatch):
        # One builder for both, so a field added to the prepend cannot go missing from the
        # correction — a template reading it on the event would see undefined.
        import json as _json
        import re as _re

        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        staged: dict = {}
        plugin = self._plugin(EasePipeline(), monkeypatch, staged)

        prepended = plugin._on_card_will_show(
            "a", FakeCard(id=1, ivl=6), "reviewAnswer"
        )
        staged["ease"] = (
            2  # a value that genuinely differs, or nothing is published at all
        )
        plugin._refresh()

        shape = lambda js: sorted(  # noqa: E731
            _json.loads(_re.search(r"window\.omniaIntervals = (\{.*?\});", js).group(1))
        )
        assert shape(prepended) == shape(evals[-1])

    def test_an_unchanged_value_fires_nothing(self, monkeypatch):
        # A correctly typed answer stages the very Good the preview already showed. The event
        # means "this changed"; firing it anyway is a duplicate a listener cannot tell apart,
        # so a template that plays audio on it played twice — on the COMMON case, not the
        # mistyped one this exists for.
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        plugin = self._plugin(
            EasePipeline(), monkeypatch, {"ease": 3}
        )  # == the Good preview

        plugin._on_card_will_show("a", FakeCard(id=1, ivl=6), "reviewAnswer")
        plugin._refresh()

        assert evals == []

    def test_the_next_card_publishes_from_scratch(self, monkeypatch):
        # What one card was told must not silence the next: the memory is per card, and the
        # question hook drops it.
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", lambda _js: None)
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        plugin = self._plugin(EasePipeline(), monkeypatch, {"ease": 2})

        plugin._on_card_will_show("a", FakeCard(id=1, ivl=6), "reviewAnswer")
        plugin._refresh()
        assert evals == [], "the prepend already said this"

        plugin._on_question()
        plugin._refresh()

        assert len(evals) == 1, "the next card was never told"

    def test_nothing_is_pushed_when_templates_are_not_exposed(self, monkeypatch):
        # The flag means "templates do not get this", and a correction is still that value.
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        plugin = self._plugin(EasePipeline(), monkeypatch, {"ease": 2}, expose=False)

        plugin._refresh()

        assert evals == []


class TestTemplateExpose:
    """card_will_show prepends window.omniaIntervals to the ANSWER html for template JS."""

    def _plugin(self, ease, expose=True, monkeypatch=None, seconds=3 * 86_400):
        import types as _t

        if monkeypatch is not None:
            monkeypatch.setattr(
                anki_compat, "next_interval_seconds", lambda card, e: seconds
            )
        plugin = DisplayIntervalSetting()
        plugin._ctx = _t.SimpleNamespace(
            ease=ease,
            settings=_t.SimpleNamespace(
                text_color="#c62828", expose_to_templates=expose
            ),
        )
        return plugin

    @staticmethod
    def _active_pipeline():
        """A pipeline with a passthrough transformer — exposure requires >=1 active."""
        ease = EasePipeline()
        ease.add_transformer("noop", lambda card, e, **_: e, priority=100)
        return ease

    def test_answer_prepends_intervals_script(self, monkeypatch):
        plugin = self._plugin(self._active_pipeline(), monkeypatch=monkeypatch)
        out = plugin._on_card_will_show(
            "<b>ans</b>", FakeCard(id=1, ivl=6), "reviewAnswer"
        )
        assert out.endswith("<b>ans</b>")  # original html intact, script prepended
        assert '"next_days": 3.0' in out
        assert '"next_seconds": 259200' in out
        assert '"next_label": "3d"' in out
        assert '"current_days": 6' in out
        assert '"state": "review"' in out
        assert "omnia:intervals" in out  # CustomEvent handshake

    def test_state_reflects_relearning(self, monkeypatch):
        # A just-lapsed card still carries a positive day ivl (e.g. 1) — the state field is
        # what lets a template put it back on the "still shaky" branch.
        plugin = self._plugin(self._active_pipeline(), monkeypatch=monkeypatch)
        out = plugin._on_card_will_show(
            "a", FakeCard(id=1, ivl=1, type=3), "reviewAnswer"
        )
        assert '"state": "relearning"' in out and '"current_days": 1' in out

    def test_uses_pipeline_preview_ease(self, monkeypatch):
        captured: dict = {}

        def fake_next(card, ease):
            captured["ease"] = ease
            return 86_400

        monkeypatch.setattr(anki_compat, "next_interval_seconds", fake_next)
        ease = EasePipeline()
        ease.add_transformer(
            "guard", lambda card, e, **_: 2, priority=200, rule=True
        )  # force Hard
        plugin = self._plugin(ease)
        plugin._on_card_will_show("x", FakeCard(id=1), "reviewAnswer")
        assert captured["ease"] == 2  # overdue_guard-style transform reflected

    def test_question_side_untouched(self, monkeypatch):
        plugin = self._plugin(self._active_pipeline(), monkeypatch=monkeypatch)
        assert plugin._on_card_will_show("q", FakeCard(id=1), "reviewQuestion") == "q"

    def test_flag_off_leaves_html_untouched(self, monkeypatch):
        plugin = self._plugin(
            self._active_pipeline(), expose=False, monkeypatch=monkeypatch
        )
        assert plugin._on_card_will_show("a", FakeCard(id=1), "reviewAnswer") == "a"

    def test_no_interval_available_passes_through(self, monkeypatch):
        monkeypatch.setattr(anki_compat, "next_interval_seconds", lambda c, e: None)
        plugin = self._plugin(self._active_pipeline())
        assert plugin._on_card_will_show("a", FakeCard(id=1), "reviewAnswer") == "a"

    def test_no_active_transformers_passes_through(self, monkeypatch):
        # overdue_guard / answer_grading off -> the preview adds nothing over the current
        # interval, so nothing is injected and the template's own fallback applies.
        plugin = self._plugin(EasePipeline(), monkeypatch=monkeypatch)
        assert plugin._on_card_will_show("a", FakeCard(id=1), "reviewAnswer") == "a"

    def test_enable_subscribes_card_will_show(self, gui_hooks):
        import types as _t

        plugin = DisplayIntervalSetting()
        ctx = _t.SimpleNamespace(
            ease=EasePipeline(),
            settings=_t.SimpleNamespace(
                text_color="#c62828", expose_to_templates=True, show_interval=True
            ),
        )
        plugin.on_enable(ctx)
        assert gui_hooks.card_will_show.count() == 1
        plugin.on_disable(ctx)
        assert gui_hooks.card_will_show.count() == 0
