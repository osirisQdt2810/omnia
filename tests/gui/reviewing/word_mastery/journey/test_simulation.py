"""One note's journey, simulated with every answer Good (journey.simulation).

Its reviews are planned by the plugin's own planner, so these check what the journey adds: the
memory it walks, the path only going forward, and where the journey ends.
"""

from __future__ import annotations

from omnia.gui.reviewing.word_mastery.journey.fsrs import Scheduling
from omnia.gui.reviewing.word_mastery.journey.simulation import (
    MAX_STEPS,
    LearningJourney,
    Reason,
)
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    SwapPair,
    TemplateSpec,
)

_FIELDS = {
    "Front": "resilient",
    "Back": "able to recover quickly",
    "Example": "She was resilient after the loss.",
    "Audio": "[sound:resilient.mp3]",
    "Audio 2": "[sound:example.mp3]",
}
_SWAP = SwapPair("Back", "Example")
_ASKING = TemplateSpec("Card 2", answer_field="Front", front_swaps=(_SWAP,))
_RANK = {AnswerForm.CHOICE: 0, AnswerForm.CUE: 1, AnswerForm.TYPE: 2}


def _steps(spec=_ASKING, policy=None, card_id=1, fields=_FIELDS, **scheduling):
    journey = LearningJourney(policy or FormPolicy(), spec, Scheduling(**scheduling))
    return journey.steps(card_id, fields)


class TestFromNewToType:
    def test_it_starts_new_goes_through_the_learning_steps_and_reaches_type(self):
        steps = _steps()

        assert [(s.review, s.day) for s in steps[:3]] == [(1, 0), (2, 0), (3, 2)]
        assert [s.reason for s in steps[:3]] == [
            Reason.NEW,
            Reason.LEARNING,
            Reason.SHORT_MEMORY,
        ]
        assert [s.plan.form for s in steps[:3]] == [
            AnswerForm.CHOICE,
            AnswerForm.CHOICE,
            AnswerForm.CUE,
        ]
        assert steps[2].plan.hint is not None  # a cue's style, picked by the plugin
        assert steps[3].level is AnswerForm.TYPE and steps[3].reason is Reason.TYPE

    def test_each_review_is_seeded_by_the_card_and_its_reviews_so_far(self):
        steps = _steps(card_id=77)

        assert [(s.plan.card_id, s.plan.reps) for s in steps] == [
            (77, n) for n in range(len(steps))
        ]

    def test_no_learning_steps_go_straight_to_reviews(self):
        steps = _steps(learning_steps=0)

        assert [s.reason for s in steps[:2]] == [Reason.NEW, Reason.SHORT_MEMORY]


class TestOnlyForward:
    def test_the_form_never_goes_back_for_any_note(self):
        for card_id in range(1, 60):
            ranks = [_RANK[s.level] for s in _steps(card_id=card_id)]
            assert ranks == sorted(ranks), card_id

    def test_a_review_whose_recall_dips_under_type_stays_at_type(self):
        # Type from 90 % recall: review 6's interval, rounded, leaves 89.99 %.
        policy = FormPolicy(type_retrievability=0.9)
        spec = TemplateSpec(
            "Card 2", answer_field="Front", front_swaps=(_SWAP,), swap_share=0.01
        )

        steps = _steps(spec, policy=policy, card_id=3)

        kept = [s for s in steps if s.reason is Reason.FORWARD]
        assert kept and all(s.level is AnswerForm.TYPE for s in kept)
        assert all(s.plan.form is AnswerForm.TYPE for s in kept)

    def test_a_review_whose_recall_dips_under_cue_stays_at_cue(self):
        # Type needs no stability, so no memory is too short for it: review 4's recall
        # (just under 90 %) is a choice, held at the cue reached, never promoted to Type.
        policy = FormPolicy(
            choice_below=0.9, type_retrievability=0.95, type_stability_days=0
        )

        steps = _steps(policy=policy)

        kept = [s for s in steps if s.reason is Reason.FORWARD]
        assert kept and all(s.level is AnswerForm.CUE for s in kept)
        assert all(s.plan.form is AnswerForm.CUE for s in kept)
        assert not steps[kept[0].review - 1].last


class TestWhereItEnds:
    def test_at_the_first_type_review_that_swaps(self):
        steps = _steps()

        assert steps[-1].last and steps[-1].level is AnswerForm.TYPE
        assert steps[-1].plan.front_swap == _SWAP
        assert not any(s.last for s in steps[:-1])
        assert not any(s.swapped for s in steps[:-1])

    def test_at_the_first_type_review_when_the_note_cannot_swap(self):
        empty = {**_FIELDS, "Example": ""}

        steps = _steps(fields=empty)

        assert steps[-1].level is AnswerForm.TYPE and not steps[-1].swapped
        assert [s.level for s in steps].count(AnswerForm.TYPE) == 1

    def test_after_the_most_reviews_a_journey_shows(self):
        never_type = FormPolicy(type_retrievability=0.99)

        steps = _steps(policy=never_type)

        assert len(steps) == MAX_STEPS and steps[-1].last


class TestASelfAskingTemplate:
    def test_it_has_no_form_and_ends_with_its_back_audio_swapped(self):
        spec = TemplateSpec("Recall", back_audio_swaps=(SwapPair("Audio", "Audio 2"),))

        steps = _steps(spec)

        assert all(s.plan.form is None for s in steps)
        assert steps[-1].level is AnswerForm.TYPE
        assert steps[-1].plan.back_swap == SwapPair("Audio", "Audio 2")
