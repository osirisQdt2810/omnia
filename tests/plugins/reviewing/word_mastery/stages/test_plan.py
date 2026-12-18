"""A showing's plan: its level's round, the forms it tries, its swaps (ADR-091, ADR-093)."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.quiz import HintMaker, HintStyle
from omnia.plugins.reviewing.word_mastery.stages.forms import (
    AnswerForm,
    FormPolicy,
    FormTicks,
)
from omnia.plugins.reviewing.word_mastery.stages.memory import CardState
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlanner
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    SwapPair,
    TemplateSpec,
)
from tests.plugins.reviewing.word_mastery.stages.memory_fakes import (
    card_memory,
    memory_at,
)

_POLICY = FormPolicy()


_DEF_EX1 = SwapPair("Definition", "Example 1")
_DEF_EX2 = SwapPair("Definition", "Example 2")
_AUDIO = SwapPair("Definition (audio)", "Example 1 (audio)")


class TestShowPlanner:
    SPEC = TemplateSpec("mean2word", answer_field="Word", front_swaps=(_DEF_EX1,))
    FIELDS = {
        "Word": "resilient",
        "Definition": "able to recover",
        "Example 1": "x",
        "Example 2": "y",
        "Definition (audio)": "[sound:d.mp3]",
        "Example 1 (audio)": "e1.mp3",
    }

    def _plan(self, memory, *, card_id=1, reps=0, spec=SPEC, fields=None):
        return ShowPlanner(_POLICY, HintMaker()).plan(
            card_id=card_id,
            reps=reps,
            spec=spec,
            memory=memory,
            fields=self.FIELDS if fields is None else fields,
        )

    def test_a_self_asking_card_has_no_form(self):
        plan = self._plan(memory_at(25, 0.9), spec=TemplateSpec("word2mean"))
        assert plan.form is None and plan.front_swap is None and plan.back_swap is None

    def test_the_seed_is_the_card_and_its_reviews(self):
        assert self._plan(memory_at(2, 0.9), card_id=7, reps=3).seed == "7:3"

    def test_a_cue_gets_a_hint_style(self):
        plan = self._plan(memory_at(3, 0.9))
        assert plan.form is AnswerForm.CUE
        assert isinstance(plan.hint, HintStyle)

    def test_a_cue_on_a_short_answer_has_no_hint(self):
        plan = self._plan(memory_at(3, 0.9), fields={"Word": "up"})
        assert plan.form is AnswerForm.CUE and plan.hint is None

    def test_the_swap_share_is_seeded_and_about_seventy_percent(self):
        hits = [
            self._plan(memory_at(10, 0.92), card_id=i).front_swap for i in range(1000)
        ]
        assert 0.65 < sum(h is not None for h in hits) / len(hits) < 0.75
        again = [
            self._plan(memory_at(10, 0.92), card_id=i).front_swap for i in range(1000)
        ]
        assert again == hits

    def test_one_pair_is_picked_at_random_among_the_filled(self):
        spec = TemplateSpec(
            "t", answer_field="Word", front_swaps=(_DEF_EX1, _DEF_EX2), swap_share=1.0
        )
        picked = {
            self._plan(memory_at(10, 0.92), card_id=i, spec=spec).front_swap
            for i in range(200)
        }
        assert picked == {_DEF_EX1, _DEF_EX2}
        only_one = {**self.FIELDS, "Example 2": ""}
        picked = {
            self._plan(memory_at(10, 0.92), card_id=i, spec=spec, fields=only_one)
            for i in range(50)
        }
        assert {plan.front_swap for plan in picked} == {_DEF_EX1}

    def test_no_swap_when_the_other_field_is_empty_or_the_form_is_not_type(self):
        empty = {**self.FIELDS, "Example 1": "<br>"}
        assert not any(
            self._plan(memory_at(10, 0.92), card_id=i, fields=empty).front_swap
            for i in range(50)
        )
        assert not any(
            self._plan(memory_at(3, 0.9), card_id=i).front_swap for i in range(50)
        )

    def test_a_self_asking_card_swaps_by_the_same_test(self):
        spec = TemplateSpec("word2mean", back_audio_swaps=(_AUDIO,), swap_share=1.0)
        typed = self._plan(memory_at(10, 0.92), spec=spec)
        assert typed.form is None and typed.back_swap == _AUDIO
        assert self._plan(memory_at(3, 0.9), spec=spec).back_swap is None
        new = card_memory(0, 0, state=CardState.NEW)
        assert self._plan(new, spec=spec).back_swap is None

    def test_front_and_back_draw_apart(self):
        spec = TemplateSpec(
            "t",
            answer_field="Word",
            front_swaps=(_DEF_EX1,),
            back_audio_swaps=(_AUDIO,),
        )
        plans = [
            self._plan(memory_at(10, 0.92), card_id=i, spec=spec) for i in range(400)
        ]
        front = [p.front_swap is not None for p in plans]
        back = [p.back_swap is not None for p in plans]
        assert front != back
        assert 0.6 < sum(back) / len(back) < 0.8


class TestTheTicks:
    def _plan(self, memory, **spec):
        values = {"answer_field": "Word", **spec}
        return ShowPlanner(_POLICY, HintMaker()).plan(
            card_id=1,
            reps=0,
            spec=TemplateSpec("t", **values),
            memory=memory,
            fields={"Word": "resilient"},
        )

    def test_a_new_card_with_the_choice_unticked_is_a_cue(self):
        new = card_memory(0, 0, state=CardState.NEW)
        plan = self._plan(new, forms=FormTicks(choice=False))
        assert plan.form is AnswerForm.CUE and plan.forms == (
            AnswerForm.CUE,
            AnswerForm.TYPE,
        )
        assert isinstance(plan.hint, HintStyle)

    def test_none_ticked_leaves_the_card_to_its_template(self):
        plan = self._plan(memory_at(3, 0.9), forms=FormTicks(False, False, False))
        assert plan.form is None and plan.round is None and not plan.asks

    def test_a_break_brings_the_easier_form_back(self):
        assert self._plan(memory_at(46, 0.9)).form is AnswerForm.TYPE
        assert self._plan(memory_at(46, 0.65)).form is AnswerForm.CHOICE


class TestLevelTwo:
    SPEC = TemplateSpec.of(
        "mean2word",
        {
            "answer_field": "Word",
            "front_swaps": [{"from": "Definition", "to": "Example 1"}],
            "swap_share": 1.0,
            "level_two": {"targets": [{"field": "Synonyms", "label": "Synonym"}]},
        },
    )
    FIELDS = {
        "Word": "resilient",
        "Definition": "able to recover",
        "Example 1": "x",
        "Synonyms": "tough, hardy",
    }

    def _plan(self, memory, custom=None):
        return ShowPlanner(_POLICY, HintMaker()).plan(
            card_id=1,
            reps=0,
            spec=self.SPEC,
            memory=memory,
            fields=self.FIELDS,
            custom_data=custom,
        )

    def test_a_strong_card_asks_a_target_and_swaps_nothing(self):
        plan = self._plan(memory_at(40, 0.95))
        assert plan.level == 2 and plan.round.badge == "Synonym"
        assert plan.form is AnswerForm.CHOICE
        assert plan.front_swap is None and plan.back_swap is None

    def test_below_the_entry_level_one_swaps_as_before(self):
        plan = self._plan(memory_at(20, 0.95))
        assert plan.level == 1 and plan.front_swap is not None

    def test_level_two_asks_with_its_own_ticks(self):
        spec = TemplateSpec.of(
            "mean2word",
            {
                "answer_field": "Word",
                "forms": {"choice": True, "cue": True, "type": True},
                "level_two": {
                    "targets": [{"field": "Synonyms", "label": "Synonym"}],
                    "forms": {"choice": False, "cue": True, "type": True},
                },
            },
        )
        plan = ShowPlanner(_POLICY, HintMaker()).plan(
            card_id=1, reps=0, spec=spec, memory=memory_at(40, 0.95), fields=self.FIELDS
        )
        assert plan.level == 2 and plan.form is AnswerForm.CUE

    def test_without_ticks_of_its_own_level_two_uses_level_ones(self):
        spec = TemplateSpec.of(
            "mean2word",
            {
                "answer_field": "Word",
                "forms": {"choice": False},
                "level_two": {"targets": [{"field": "Synonyms", "label": "Synonym"}]},
            },
        )
        assert spec.ticks(2) == spec.ticks(1) == FormTicks(choice=False)


class TestSwapThresholds:
    PAIR = (SwapPair("Definition", "Example 1"),)
    FIELDS = {"Word": "resilient", "Definition": "d", "Example 1": "e"}

    def _swap(self, memory, **spec):
        values = {"answer_field": "Word", "front_swaps": self.PAIR, "swap_share": 1.0}
        return (
            ShowPlanner(_POLICY, HintMaker())
            .plan(
                card_id=1,
                reps=0,
                spec=TemplateSpec("t", **{**values, **spec}),
                memory=memory,
                fields=self.FIELDS,
            )
            .front_swap
        )

    def test_by_default_it_swaps_at_the_type_level(self):
        assert self._swap(memory_at(7, 0.9)) is not None
        assert self._swap(memory_at(6, 0.99)) is None

    def test_its_own_thresholds_move_the_swaps(self):
        earlier = {
            "swap_by_type": False,
            "swap_stability_days": 2.0,
            "swap_retrievability": 0.8,
        }
        assert self._swap(memory_at(3, 0.9), **earlier) is not None
        assert self._swap(memory_at(1, 0.9), **earlier) is None
        later = {"swap_by_type": False, "swap_stability_days": 30.0}
        assert self._swap(memory_at(10, 0.95), **later) is None

    def test_a_new_card_never_swaps(self):
        new = card_memory(0, 0, state=CardState.NEW)
        unlinked = {"swap_stability_days": 0.0, "swap_retrievability": 0.0}
        assert self._swap(new, swap_by_type=False, **unlinked) is None

    def test_the_thresholds_are_read_and_clamped(self):
        spec = TemplateSpec.of(
            "t",
            {
                "swap_by_type": False,
                "swap_stability_days": -3,
                "swap_retrievability": 2,
            },
        )
        assert not spec.swap_by_type
        assert (spec.swap_stability_days, spec.swap_retrievability) == (0.0, 1.0)
        assert TemplateSpec.of("t", {}).swap_by_type
        assert TemplateSpec.of("t", {"swap_stability_days": 2}).swap_by_type
