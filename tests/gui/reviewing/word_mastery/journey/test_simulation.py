"""One note's journey, simulated answer by answer (journey.simulation).

Its reviews are planned by the plugin's own planner and its card scheduled by
:mod:`~omnia.gui.reviewing.word_mastery.journey.scheduler`, so these check what the journey
adds: the memory each answer leaves, a lapse lowering the form, the hold after a passing answer,
and the path being built on the answers given.
"""

from __future__ import annotations

from omnia.gui.reviewing.word_mastery.journey.fsrs import Grade, Scheduling
from omnia.gui.reviewing.word_mastery.journey.simulation import (
    RANK,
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


def _journey(spec=_ASKING, policy=None, card_id=1, fields=_FIELDS, **scheduling):
    return LearningJourney(
        policy or FormPolicy(),
        spec,
        Scheduling(**scheduling),
        card_id=card_id,
        fields=fields,
    )


def _walk(journey, *grades):
    """The reviews from new, each answered with the next of ``grades``."""
    steps = [journey.first()]
    for grade in grades:
        steps.append(journey.answer(steps[-1], grade))
    return steps


def _goods(journey, count):
    return _walk(journey, *([Grade.GOOD] * count))


class TestAGoodStreak:
    def test_it_starts_new_goes_through_the_learning_steps_and_reaches_type(self):
        steps = _goods(_journey(), 3)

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
        assert steps[3].day == 13 and round(steps[3].stability, 1) == 11.0

    def test_each_review_is_seeded_by_the_card_and_its_reviews_so_far(self):
        steps = _goods(_journey(card_id=77), 5)

        assert [(s.plan.card_id, s.plan.reps) for s in steps] == [
            (77, n) for n in range(len(steps))
        ]

    def test_no_learning_steps_go_straight_to_reviews(self):
        steps = _goods(_journey(learning_steps=()), 1)

        assert [s.reason for s in steps] == [Reason.NEW, Reason.SHORT_MEMORY]

    def test_it_becomes_secure_once_the_memory_is_long_enough(self):
        steps = _goods(_journey(), 8)

        secure = [s for s in steps if s.secure]
        assert secure and all(s.stability >= 21 for s in secure)
        assert not steps[0].secure


class TestEachAnswer:
    def test_says_what_it_was_and_the_level_before_it(self):
        first, second = _walk(_journey(), Grade.HARD)

        assert (first.answered, first.before) == (None, None)
        assert (second.answered, second.before) == (Grade.HARD, AnswerForm.CHOICE)

    def test_easy_on_a_new_card_skips_its_learning_steps(self):
        _, after = _walk(_journey(), Grade.EASY)

        assert after.day == 8 and after.level is AnswerForm.TYPE

    def test_the_same_answers_give_the_same_path(self):
        journey = _journey()
        grades = (Grade.GOOD, Grade.GOOD, Grade.HARD, Grade.AGAIN, Grade.GOOD)

        assert _walk(journey, *grades) == _walk(journey, *grades)

    def test_its_wait_is_offered_before_it_is_given(self):
        journey = _journey()
        step = _goods(journey, 2)[-1]

        waits = journey.waits(step)

        assert waits[Grade.AGAIN] == 10.0  # the relearning step
        assert waits[Grade.GOOD] == (journey.answer(step, Grade.GOOD).day - 2) * 1440


class TestALapse:
    def test_again_at_type_drops_the_card_back_to_choice_to_relearn(self):
        journey = _journey()
        at_type = _goods(journey, 3)[-1]

        lapsed = journey.answer(at_type, Grade.AGAIN)

        assert at_type.level is AnswerForm.TYPE
        assert lapsed.level is AnswerForm.CHOICE and lapsed.reason is Reason.RELEARNING
        assert lapsed.day == at_type.day and lapsed.stability < at_type.stability
        assert not lapsed.secure

    def test_after_relearning_the_form_comes_from_the_lowered_memory(self):
        journey = _journey()
        steps = _walk(
            journey, Grade.GOOD, Grade.GOOD, Grade.GOOD, Grade.AGAIN, Grade.GOOD
        )

        relearned = steps[-1]

        assert relearned.reason is not Reason.HELD
        assert RANK[relearned.level] < RANK[AnswerForm.TYPE]

    def test_without_relearning_steps_it_waits_and_is_asked_from_its_memory(self):
        journey = _journey(relearning_steps=())
        at_type = _goods(journey, 3)[-1]

        lapsed = journey.answer(at_type, Grade.AGAIN)

        assert lapsed.day > at_type.day
        assert lapsed.level is not AnswerForm.TYPE and lapsed.reason is not Reason.HELD


class TestTheHold:
    def test_the_form_never_falls_without_a_lapse_for_any_note(self):
        grades = (Grade.HARD, Grade.GOOD, Grade.EASY)
        for card_id in range(1, 40):
            journey = _journey(card_id=card_id)
            steps = _walk(journey, *(grades[(card_id + n) % 3] for n in range(8)))
            ranks = [RANK[s.level] for s in steps]
            assert ranks == sorted(ranks), card_id

    def test_a_review_whose_recall_dips_under_type_stays_at_type(self):
        # Type from 90 % recall: review 6's interval, rounded, leaves 89.99 %.
        policy = FormPolicy(type_retrievability=0.9)
        spec = TemplateSpec(
            "Card 2", answer_field="Front", front_swaps=(_SWAP,), swap_share=0.01
        )

        steps = _goods(_journey(spec, policy=policy, card_id=3), 8)

        kept = [s for s in steps if s.reason is Reason.HELD]
        assert kept and all(s.level is AnswerForm.TYPE for s in kept)
        assert all(s.plan.form is AnswerForm.TYPE for s in kept)

    def test_a_review_whose_recall_dips_under_cue_stays_at_cue(self):
        # Type needs no stability, so no memory is too short for it: review 4's recall
        # (just under 90 %) is a choice, held at the cue reached, never promoted to Type.
        policy = FormPolicy(
            choice_below=0.9, type_retrievability=0.95, type_stability_days=0
        )

        steps = _goods(_journey(policy=policy), 6)

        kept = [s for s in steps if s.reason is Reason.HELD]
        assert kept and all(s.level is AnswerForm.CUE for s in kept)
        assert all(s.plan.form is AnswerForm.CUE for s in kept)

    def test_a_lapse_lets_the_form_fall(self):
        policy = FormPolicy(type_retrievability=0.9)
        journey = _journey(policy=policy)
        at_type = _goods(journey, 3)[-1]

        lapsed = journey.answer(at_type, Grade.AGAIN)

        assert lapsed.reason is not Reason.HELD and lapsed.level is AnswerForm.CHOICE


class TestASwap:
    def test_a_type_review_may_swap_when_the_note_fills_the_pair(self):
        steps = _goods(_journey(), 8)

        swapped = [s for s in steps if s.swapped]
        assert swapped and all(s.level is AnswerForm.TYPE for s in swapped)
        assert all(s.plan.front_swap == _SWAP for s in swapped)

    def test_never_when_the_note_leaves_the_target_empty(self):
        steps = _goods(_journey(fields={**_FIELDS, "Example": ""}), 8)

        assert not any(s.swapped for s in steps)


class TestASelfAskingTemplate:
    def test_it_has_no_form_and_its_back_audio_swaps_at_the_type_level(self):
        spec = TemplateSpec("Recall", back_audio_swaps=(SwapPair("Audio", "Audio 2"),))

        steps = _goods(_journey(spec), 8)

        assert all(s.plan.form is None for s in steps)
        swapped = [s for s in steps if s.plan.back_swap is not None]
        assert swapped and all(s.level is AnswerForm.TYPE for s in swapped)
        assert swapped[0].plan.back_swap == SwapPair("Audio", "Audio 2")
