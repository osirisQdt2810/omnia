"""The reviewer's card drawn from its template copy (glue, with Anki faked)."""

from __future__ import annotations

import types
from dataclasses import replace

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.rendering import MASK_FILTER, CardRenderer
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
    "Definition (audio)": "[sound:def.mp3]",
    "Example 1 (audio)": "[sound:eg1.mp3]",
    "Example 2 (audio)": "",
}


def _output(question="Q", answer="A"):
    return types.SimpleNamespace(
        question_text=question,
        answer_text=answer,
        question_av_tags=["q"],
        answer_av_tags=["a"],
    )


class _Env:
    """A reviewer card, Anki's renderer as a recorder, and the renderer under test."""

    def __init__(
        self, monkeypatch, plan, qfmt="{{Back}}", afmt="{{FrontSide}}<hr>{{Front}}"
    ):
        self.card = types.SimpleNamespace(id=1, reps=0)
        self.ctx = types.SimpleNamespace(card=lambda: self.card)
        self.renders: list[tuple[str, str]] = []
        self.back_has_box = True
        self.plan = plan
        monkeypatch.setattr(
            anki_compat, "reviewer_shows", lambda card: card is self.card
        )
        monkeypatch.setattr(
            anki_compat, "card_template_sources", lambda card: (qfmt, afmt)
        )
        monkeypatch.setattr(anki_compat, "card_note_fields", lambda card: dict(_FIELDS))
        monkeypatch.setattr(anki_compat, "render_card_with", self._render)
        self.renderer = CardRenderer(lambda card: self.plan)

    def _render(self, card, qfmt, afmt):
        self.renders.append((qfmt, afmt))
        # Anki renders again inside: the hook fires for our own render too.
        self.renderer._on_render(_output(), self.ctx)
        box = "[[type:Front]]" if "{{type:" in qfmt else ""
        back = box if (self.back_has_box or "{{type:" in afmt) else ""
        return _output("NEW " + qfmt + box, "NEW " + afmt + back)

    def render(self):
        output = _output()
        self.renderer._on_render(output, self.ctx)
        return output


_SWAP = SwapPair("Back", "Example")


def _plan(form=AnswerForm.TYPE, swap=False, **spec):
    values = {"answer_field": "Front", "front_swaps": (_SWAP,), **spec}
    return level_one_plan(
        TemplateSpec("Card 2", **values),
        _FIELDS,
        form,
        card_id=1,
        reps=0,
        front_swap=_SWAP if swap else None,
    )


class TestWhatIsRendered:
    def test_another_cards_render_is_untouched(self, monkeypatch):
        env = _Env(monkeypatch, _plan())
        output = _output()
        other = types.SimpleNamespace(card=lambda: types.SimpleNamespace(id=1, reps=0))
        env.renderer._on_render(output, other)
        assert output.question_text == "Q" and env.renders == []

    def test_no_plan_is_untouched(self, monkeypatch):
        env = _Env(monkeypatch, None)
        assert env.render().question_text == "Q"

    def test_the_output_is_replaced_in_place(self, monkeypatch):
        env = _Env(monkeypatch, _plan(swap=True))
        output = env.render()
        assert output.question_text.startswith("NEW ")
        assert output.answer_text.startswith("NEW ")
        assert output.question_av_tags == ["q"]
        assert len(env.renders) == 1  # its own render did not recurse

    def test_the_swap_masks_the_text_target(self, monkeypatch):
        env = _Env(monkeypatch, _plan(swap=True))
        env.render()
        question, _answer = env.renders[0]
        assert f"{{{{{MASK_FILTER}:Example}}}}" in question

    def test_a_box_is_added_once_and_the_back_gets_one_when_it_lacks_it(
        self, monkeypatch
    ):
        env = _Env(monkeypatch, _plan(), afmt="{{Front}}")
        env.back_has_box = False
        env.render()
        (q1, a1), (q2, a2) = env.renders
        assert q1.count("{{type:Front}}") == 1 and q1 == q2
        assert "{{type:" not in a1 and a2.count("{{type:Front}}") == 1

    def test_a_template_with_its_own_box_and_no_swap_is_not_rendered_again(
        self, monkeypatch
    ):
        env = _Env(monkeypatch, _plan(), qfmt="{{Back}}{{type:Front}}")
        assert env.render().question_text == "Q" and env.renders == []

    def test_an_older_say_mode_still_gets_its_box(self, monkeypatch):
        # answer_mode is gone: every card with an answer field is answered in one box.
        spec = TemplateSpec.of(
            "Card 2", {"answer_field": "Front", "answer_mode": "say"}
        )
        env = _Env(monkeypatch, level_one_plan(spec, _FIELDS, AnswerForm.TYPE))
        assert "[[type:Front]]" in env.render().question_text

    @pytest.mark.parametrize(
        ("picked", "played"),
        [
            (None, None),
            (SwapPair("Definition (audio)", "Example 1 (audio)"), "Example 1 (audio)"),
            # The note leaves the target empty: the back plays its own.
            (SwapPair("Definition (audio)", "Example 2 (audio)"), None),
        ],
    )
    def test_the_back_plays_the_picked_pair(self, monkeypatch, picked, played):
        spec = TemplateSpec("Card 1", back_audio_swaps=(picked,) if picked else ())
        plan = ShowPlan(1, 0, spec, None, back_swap=picked)
        env = _Env(monkeypatch, plan, qfmt="{{Front}}", afmt="{{Definition (audio)}}")
        env.render()
        if played is None:
            assert env.renders == []
        else:
            assert env.renders[0][1] == "{{" + played + "}}"

    def test_an_asking_card_swaps_its_back_too(self, monkeypatch):
        pair = SwapPair("Definition (audio)", "Example 1 (audio)")
        plan = _plan(back_audio_swaps=(pair,))
        plan = replace(plan, back_swap=pair)
        env = _Env(monkeypatch, plan, afmt="{{Front}}{{Definition (audio)}}")
        env.render()
        assert env.renders[0][1] == "{{Front}}{{Example 1 (audio)}}"

    def test_a_failed_render_leaves_the_output(self, monkeypatch):
        env = _Env(monkeypatch, _plan(swap=True))

        def broken(card, qfmt, afmt):
            raise AttributeError("no from_card_layout here")

        monkeypatch.setattr(anki_compat, "render_card_with", broken)
        output = env.render()
        assert output.question_text == "Q"
        assert env.renderer._busy is False


class TestTheMaskFilter:
    def test_only_omnia_mask_during_its_own_render(self, monkeypatch):
        env = _Env(monkeypatch, _plan(swap=True))
        seen = []

        def render(card, qfmt, afmt):
            seen.append(
                env.renderer._on_filter(
                    "She was resilient.", "Example", MASK_FILTER, None
                )
            )
            seen.append(env.renderer._on_filter("resilient", "Example", "text", None))
            return _output(answer="[[type:Front]]")

        monkeypatch.setattr(anki_compat, "render_card_with", render)
        env.render()
        assert seen == ["She was _________.", "resilient"]
        assert (
            env.renderer._on_filter("resilient", "Example", MASK_FILTER, None)
            == "resilient"
        )


class TestInstall:
    def test_install_and_remove_leave_no_hook(self):
        hooks = anki_compat.anki_hooks()
        before = (hooks.card_did_render.count(), hooks.field_filter.count())
        renderer = CardRenderer(lambda card: None)
        renderer.install()
        assert hooks.card_did_render.count() == before[0] + 1
        renderer.remove()
        assert (hooks.card_did_render.count(), hooks.field_filter.count()) == before


_BROKEN = (
    "Front template has a problem:<br><a href='https://docs.ankiweb.net/templates/"
    "errors.html#template-syntax-error'>More information</a>"
)


class TestTheTrialRender:
    def test_it_renders_the_plans_copy_with_the_answer_masked_and_no_hook_left(
        self, monkeypatch
    ):
        env = _Env(monkeypatch, None)
        hooks = anki_compat.anki_hooks()
        before = hooks.field_filter.count()
        hooked = []

        def render(card, qfmt, afmt):
            env.renders.append((qfmt, afmt))
            hooked.append(hooks.field_filter.count())
            masked = env.renderer._on_filter(
                "She was resilient.", "Example", MASK_FILTER, None
            )
            return _output("<div>" + masked + "</div>[[type:Front]]", "[[type:Front]]")

        monkeypatch.setattr(anki_compat, "render_card_with", render)

        outcome = env.renderer.copy(env.card, _plan(swap=True))

        assert outcome.question == "<div>She was _________.</div>[[type:Front]]"
        assert not outcome.broken and not outcome.blank_front
        assert f"{{{{{MASK_FILTER}:Example}}}}" in env.renders[0][0]
        # Its mask filter is hooked for the render only.
        assert hooked == [before + 1] and hooks.field_filter.count() == before

    def test_a_render_that_raises_is_a_broken_outcome(self, monkeypatch):
        env = _Env(monkeypatch, None)

        def render(card, qfmt, afmt):
            raise RuntimeError("backend gone")

        monkeypatch.setattr(anki_compat, "render_card_with", render)

        outcome = env.renderer.copy(env.card, _plan(swap=True))

        assert outcome.raised and outcome.broken

    def test_a_card_with_no_front_template_is_not_tried(self, monkeypatch):
        env = _Env(monkeypatch, None, qfmt="")

        assert env.renderer.copy(env.card, _plan()) is None
        assert env.renders == []


class TestAPairThatBreaksTheCard:
    def test_the_showing_is_drawn_again_without_its_swaps(self, monkeypatch):
        env = _Env(monkeypatch, _plan(swap=True))

        def render(card, qfmt, afmt):
            env.renders.append((qfmt, afmt))
            if "Example" in qfmt:
                return _output(_BROKEN, _BROKEN)
            return _output("NEW " + qfmt, "NEW " + afmt + "[[type:Front]]")

        monkeypatch.setattr(anki_compat, "render_card_with", render)

        output = env.render()

        assert "Example" in env.renders[0][0] and "Example" not in env.renders[-1][0]
        assert output.question_text == "NEW {{Back}}\n{{type:Front}}"

    def test_a_blank_front_is_skipped_too(self, monkeypatch):
        env = _Env(monkeypatch, _plan(swap=True))

        def render(card, qfmt, afmt):
            env.renders.append((qfmt, afmt))
            question = "[[type:Front]]" if "Example" in qfmt else "the meaning"
            return _output(question, "[[type:Front]]")

        monkeypatch.setattr(anki_compat, "render_card_with", render)

        assert env.render().question_text == "the meaning"


class TestWhichCardsItRewrites:
    def test_a_renderer_given_its_own_card_leaves_the_reviewers_alone(
        self, monkeypatch
    ):
        env = _Env(monkeypatch, None)
        mine = types.SimpleNamespace(id=2, reps=0)
        renderer = CardRenderer(lambda card: _plan(), shows=lambda card: card is mine)
        reviewers, previewed = _output(), _output()

        renderer._on_render(reviewers, env.ctx)
        renderer._on_render(previewed, types.SimpleNamespace(card=lambda: mine))

        assert reviewers.question_text == "Q"
        assert previewed.question_text.startswith("NEW ")


def _level_two_plan(clip: str = "tough.mp3", sound_field: str = "Synonyms (audio)"):
    from omnia.plugins.reviewing.word_mastery.extraction import Item
    from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
    from omnia.plugins.reviewing.word_mastery.stages.levels import Round

    spec = TemplateSpec("Card 2", answer_field="Front")
    round_ = Round(
        2,
        AnswerForm.TYPE,
        "Front",
        AnswerText("tough"),
        answers=("tough", "hardy"),
        badge="Synonym",
        target="a",
        item=Item("tough (adj): hard to break", "tough", clip),
        sound_field=sound_field,
    )
    return ShowPlan(1, 0, spec, AnswerForm.TYPE, forms=(AnswerForm.TYPE,), round=round_)


class TestALevelTwoBack:
    def test_the_back_names_the_item_and_adds_its_clip(self, monkeypatch):
        env = _Env(monkeypatch, _level_two_plan(), afmt="{{FrontSide}}<hr>{{Back}}")
        env.render()
        _question, answer = env.renders[0]
        assert answer.endswith("{{omnia_item:Front}}{{omnia_clip:Front}}")

    def test_the_sound_field_on_the_back_plays_the_items_clip_only(self, monkeypatch):
        afmt = "{{Back}}{{Synonyms (audio)}}"
        env = _Env(monkeypatch, _level_two_plan(), afmt=afmt)
        env.render()
        _question, answer = env.renders[0]
        assert "{{omnia_clip:Synonyms (audio)}}" in answer
        assert answer.endswith("{{omnia_item:Front}}")

    def test_the_filters_draw_the_item_and_its_clip(self, monkeypatch):
        env = _Env(monkeypatch, _level_two_plan())
        env.renderer._round = env.plan.round
        on = env.renderer._on_filter
        assert on("x", "Front", "omnia_clip", None) == "[sound:tough.mp3]"
        item = on("x", "Front", "omnia_item", None)
        assert "Synonym" in item and "tough (adj): hard to break" in item
        env.renderer._round = None
        assert on("x", "Front", "omnia_clip", None) == "x"

    def test_no_clip_plays_nothing(self, monkeypatch):
        env = _Env(monkeypatch, _level_two_plan(clip=""))
        env.renderer._round = env.plan.round
        assert env.renderer._on_filter("x", "Front", "omnia_clip", None) == ""
