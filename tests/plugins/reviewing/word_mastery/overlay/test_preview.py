"""The settings page's preview: one card in Anki's previewer, asked by a forced plan (Anki faked).

The plan applies to the previewed card only, ends when the previewer closes, and nothing is ever
answered, graded or logged.
"""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.overlay.preview import (
    FLIP_MESSAGE,
    PreviewSession,
)
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    SwapPair,
    TemplateSpec,
)

_FIELDS = {
    "Front": "resilient",
    "Back": "able to recover",
    "Example": "She was resilient.",
}
_SWAP = SwapPair("Back", "Example")


def _plan(form=AnswerForm.CUE, **spec) -> ShowPlan:
    values = {"answer_field": "Front", "front_swaps": (_SWAP,), **spec}
    return ShowPlan(0, 0, TemplateSpec("Card 2", **values), form, front_swap=_SWAP)


def _no_review(*_args, **_kwargs):
    raise AssertionError("a preview never answers, grades or logs a review")


class _Anki:
    """Anki's previewer and renderer, recorded; the session under test."""

    def __init__(self, monkeypatch, gui_hooks) -> None:
        self.gui = gui_hooks
        self.anki = anki_compat.anki_hooks()
        self.opened: list = []
        self.shown: list = []
        self.turned: list = []
        self.renders: list = []
        self.previewer = types.SimpleNamespace(name="previewer")
        monkeypatch.setattr(anki_compat, "card_note_fields", lambda c: dict(_FIELDS))
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda c: "Vocab")
        monkeypatch.setattr(
            anki_compat,
            "card_template_sources",
            lambda c: ("{{Back}}", "{{FrontSide}}<hr>{{Front}}"),
        )
        monkeypatch.setattr(anki_compat, "render_card_with", self._render)
        monkeypatch.setattr(anki_compat, "open_card_previewer", self._open)
        monkeypatch.setattr(anki_compat, "previewer_show_card", self._show)
        monkeypatch.setattr(anki_compat, "previewer_turn_over", self.turned.append)
        monkeypatch.setattr(
            anki_compat,
            "note_type_field_values",
            lambda *_a, **_k: [
                (i, {"Front": w}) for i, w in enumerate(["reside", "resist", "recover"])
            ],
        )
        for name in (
            "reviewer_answer_card",
            "reviewer_show_answer",
            "apply_card_changes",
        ):
            monkeypatch.setattr(anki_compat, name, _no_review)
        self.session = PreviewSession()

    def _render(self, card, qfmt, afmt):
        self.renders.append((card, qfmt))
        box = "[[type:Front]]" if "{{type:" in qfmt else ""
        return types.SimpleNamespace(
            question_text="NEW " + qfmt + box,
            answer_text="NEW " + afmt + box,
            question_av_tags=[],
            answer_av_tags=[],
        )

    def _open(self, card, on_close):
        self.opened.append(card)
        self.on_close = on_close
        return self.previewer

    def _show(self, previewer, card):
        self.shown.append(card)

    def render(self, card):
        """Anki renders ``card`` (the previewer or anything else asking for it)."""
        output = types.SimpleNamespace(
            question_text="Q [[type:Front]]",
            answer_text="A",
            question_av_tags=[],
            answer_av_tags=[],
        )
        self.anki.card_did_render.fire(output, types.SimpleNamespace(card=lambda: card))
        return output


@pytest.fixture
def anki(monkeypatch, gui_hooks):
    return _Anki(monkeypatch, gui_hooks)


def _card(cid=7):
    return types.SimpleNamespace(id=cid, reps=3)


class TestTheForcedPlan:
    def test_it_applies_to_the_previewed_card_only(self, anki):
        card, other = _card(), _card(7)  # same id, another object (the Browser's)

        answer = anki.session.show(card, _plan())

        assert answer == "resilient" and anki.opened == [card]
        plan = anki.session.plan_for(card)
        assert (plan.card_id, plan.reps, plan.form) == (7, 3, AnswerForm.CUE)
        assert plan.front_swap == _SWAP and plan.hint is not None
        assert anki.session.plan_for(other) is None

    def test_the_renderer_rewrites_that_card_and_no_other(self, anki):
        card, other = _card(), _card(8)
        anki.session.show(card, _plan(form=AnswerForm.TYPE))

        previewed = anki.render(card)
        untouched = anki.render(other)

        assert [c for c, _q in anki.renders] == [card]
        assert "{{omnia_mask:Example}}" in anki.renders[0][1]
        # The previewer shows no box: the card draws one to type in.
        assert "[[type:" not in previewed.question_text
        assert "id='typeans'" in previewed.question_text
        assert untouched.question_text == "Q [[type:Front]]"

    def test_closing_the_previewer_ends_the_plan_and_every_hook(self, anki):
        before = (
            anki.anki.card_did_render.count(),
            anki.anki.field_filter.count(),
            anki.gui.card_will_show.count(),
            anki.gui.webview_did_receive_js_message.count(),
        )
        card = _card()
        anki.session.show(card, _plan())

        anki.on_close()

        assert anki.session.plan_for(card) is None and not anki.session.open
        after = (
            anki.anki.card_did_render.count(),
            anki.anki.field_filter.count(),
            anki.gui.card_will_show.count(),
            anki.gui.webview_did_receive_js_message.count(),
        )
        assert after == before
        assert anki.render(card).question_text == "Q [[type:Front]]"

    def test_another_press_shows_another_card_in_the_same_previewer(self, anki):
        first, second = _card(), _card(9)
        anki.session.show(first, _plan())
        anki.session.show(second, _plan(form=AnswerForm.CHOICE))

        assert anki.opened == [first] and anki.shown == [second]
        assert anki.session.plan_for(first) is None
        assert anki.session.plan_for(second).form is AnswerForm.CHOICE

    def test_a_template_that_asks_nothing_has_no_form_and_no_panel(self, anki):
        card = _card()
        anki.session.show(card, _plan(answer_field=""))

        assert anki.session.plan_for(card).form is None
        assert anki.gui.card_will_show.fire("Q", card, "previewQuestion") == "Q"


class TestThePanelInThePreviewer:
    def test_the_question_draws_the_panel_marked_as_a_preview(self, anki):
        card = _card()
        anki.session.show(card, _plan(form=AnswerForm.CHOICE))

        shown = anki.gui.card_will_show.fire("Q", card, "previewQuestion")

        assert shown.startswith("Q<style>") and "window.omniaOverlay.render(" in shown
        assert '"preview": true' in shown and '"panel": "choice"' in shown
        # The reviewer's own card is never drawn on.
        assert anki.gui.card_will_show.fire("Q", _card(8), "reviewQuestion") == "Q"

    def test_the_answer_side_clears_it(self, anki):
        card = _card()
        anki.session.show(card, _plan())
        shown = anki.gui.card_will_show.fire("A", card, "previewAnswer")
        assert "omniaOverlay.clear()" in shown

    def test_turning_over_is_asked_of_this_previewer_only(self, anki):
        anki.session.show(_card(), _plan())
        hook = anki.gui.webview_did_receive_js_message

        assert hook.fire((False, None), FLIP_MESSAGE, anki.previewer) == (True, None)
        assert hook.fire((False, None), FLIP_MESSAGE, object()) == (False, None)
        assert hook.fire(
            (False, None), "omnia:word_mastery:pick:0:7:5", anki.previewer
        ) == (
            False,
            None,
        )
        assert anki.turned == [anki.previewer]


class TestWhenThePreviewerCannotOpen:
    def test_the_session_is_left_closed(self, anki, monkeypatch):
        def broken(card, on_close):
            raise AttributeError("another previewer")

        monkeypatch.setattr(anki_compat, "open_card_previewer", broken)

        with pytest.raises(AttributeError):
            anki.session.show(_card(), _plan())
        assert not anki.session.open and anki.gui.card_will_show.count() == 0
