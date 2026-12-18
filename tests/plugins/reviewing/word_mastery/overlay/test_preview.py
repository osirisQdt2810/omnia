"""The settings page's preview: one card drawn as reviewing draws it, asked by a forced plan.

The plan applies to the previewed card only (Anki faked), ends with the session, and nothing is
ever answered, graded or logged.
"""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.overlay.preview import PreviewSession
from omnia.plugins.reviewing.word_mastery.quiz import HintStyle
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    SwapPair,
    TemplateSpec,
)
from tests.plugins.reviewing.word_mastery.stages.plan_fakes import level_one_plan

_FIELDS = {
    "Front": "resilient",
    "Back": "able to recover",
    "Example": "She was resilient.",
}
_SWAP = SwapPair("Back", "Example")


def _plan(form=AnswerForm.CUE, **spec) -> ShowPlan:
    values = {"answer_field": "Front", "front_swaps": (_SWAP,), **spec}
    hint = HintStyle.FILL_BLANKS if form is AnswerForm.CUE else None
    return level_one_plan(
        TemplateSpec("Card 2", **values),
        _FIELDS,
        form,
        card_id=7,
        reps=3,
        hint=hint,
        front_swap=_SWAP,
    )


def _no_review(*_args, **_kwargs):
    raise AssertionError("a preview never answers, grades or logs a review")


class _Anki:
    """Anki's renderer and hooks, recorded; the session under test."""

    def __init__(self, monkeypatch, gui_hooks) -> None:
        self.gui = gui_hooks
        self.anki = anki_compat.anki_hooks()
        self.renders: list = []
        monkeypatch.setattr(anki_compat, "card_note_fields", lambda c: dict(_FIELDS))
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda c: "Vocab")
        monkeypatch.setattr(
            anki_compat,
            "card_template_sources",
            lambda c: ("{{Back}}", "{{FrontSide}}<hr>{{Front}}"),
        )
        monkeypatch.setattr(anki_compat, "render_card_with", self._render)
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

    def render(self, card):
        """Anki renders ``card`` (the card view or anything else asking for it)."""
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
    def test_it_applies_to_the_previewed_card_only_as_decided(self, anki):
        card, other = _card(), _card(7)  # same id, another object (the Browser's)

        anki.session.show(card, _plan())

        assert anki.session.open
        plan = anki.session.plan_for(card)
        assert (plan.card_id, plan.reps, plan.form) == (7, 3, AnswerForm.CUE)
        assert plan.front_swap == _SWAP and plan.hint is HintStyle.FILL_BLANKS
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
        # Enter in it sends what the reviewer's box sends: the journey turns over on it.
        assert "pycmd('ans')" in previewed.question_text
        assert untouched.question_text == "Q [[type:Front]]"

    def test_ending_it_ends_the_plan_and_every_hook(self, anki):
        before = (
            anki.anki.card_did_render.count(),
            anki.anki.field_filter.count(),
            anki.gui.card_will_show.count(),
        )
        card = _card()
        anki.session.show(card, _plan())

        anki.session.end()

        assert anki.session.plan_for(card) is None and not anki.session.open
        after = (
            anki.anki.card_did_render.count(),
            anki.anki.field_filter.count(),
            anki.gui.card_will_show.count(),
        )
        assert after == before
        assert anki.render(card).question_text == "Q [[type:Front]]"

    def test_the_next_card_takes_the_plan_over_with_the_same_hooks(self, anki):
        first, second = _card(), _card(9)
        anki.session.show(first, _plan())
        hooked = anki.gui.card_will_show.count()
        anki.session.show(second, _plan(form=AnswerForm.CHOICE))

        assert anki.gui.card_will_show.count() == hooked
        assert anki.session.plan_for(first) is None
        assert anki.session.plan_for(second).form is AnswerForm.CHOICE

    def test_a_template_that_asks_nothing_has_no_form_and_no_panel(self, anki):
        card = _card()
        anki.session.show(card, _plan(answer_field=""))

        assert anki.session.plan_for(card).form is None
        assert anki.session.plan_for(card).hint is None
        shown = anki.gui.card_will_show.fire("Q", card, "previewQuestion")
        assert shown.startswith("Q<script>") and "omniaOverlay.clear()" in shown

    def test_a_front_asked_without_a_panel_clears_the_one_drawn_before(self, anki):
        # The panel lives outside the card's content: the next review's type form would show
        # the cue's hint left over from the review before.
        card = _card()
        anki.session.show(card, _plan(form=AnswerForm.CUE))
        anki.session.show(card, _plan(form=AnswerForm.TYPE))

        shown = anki.gui.card_will_show.fire("Q", card, "previewQuestion")

        assert "omniaOverlay.clear()" in shown and "omniaOverlay.render(" not in shown


class TestThePanelInThePreview:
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
