"""Level 2: one of the note's other answers, each target on its own ladder."""

from __future__ import annotations

from collections import Counter

from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.levels import (
    LevelTwo,
    RoundRequest,
)
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import (
    LADDER_KEY,
    LadderRecord,
    Rung,
    TargetState,
)
from omnia.plugins.reviewing.word_mastery.stages.memory import CardState
from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec
from tests.plugins.reviewing.word_mastery.stages.memory_fakes import memory_at

_FIELDS = {
    "Word": "resilient",
    "Synonyms": "tough; hardy; resilient",
    "Synonyms (audio)": "[sound:tough.mp3][sound:hardy_1.mp3]",
    "Collocations": "",
    "Antonyms": "fragile, brittle",
}
_LEVEL_TWO = {
    "targets": [
        {
            "id": "a",
            "label": "Synonym",
            "field": "Synonyms",
            "sound_field": "Synonyms (audio)",
        },
        {"id": "b", "label": "Collocation", "field": "Collocations"},
        {"id": "c", "label": "Antonym", "field": "Antonyms"},
    ]
}


def _spec(**level_two) -> TemplateSpec:
    return TemplateSpec.of(
        "mean2word", {"answer_field": "Word", "level_two": {**_LEVEL_TWO, **level_two}}
    )


def _request(
    memory=None, *, reps=0, custom=None, spec=None, fields=None
) -> RoundRequest:
    return RoundRequest(
        1,
        reps,
        spec or _spec(),
        memory or memory_at(40, 0.95),
        fields or _FIELDS,
        FormPolicy(),
        custom or {},
    )


class TestEntry:
    def test_a_strong_card_enters_level_two(self):
        round_ = LevelTwo().round(_request())
        assert round_ is not None and round_.level == 2
        assert round_.wanted is AnswerForm.CHOICE and round_.answer_field == "Word"

    def test_a_card_short_of_the_entry_stays_at_level_one(self):
        assert LevelTwo().round(_request(memory_at(20, 0.95))) is None
        assert LevelTwo().round(_request(memory_at(40, 0.85))) is None

    def test_a_lapse_drops_it(self):
        relearning = memory_at(40, 0.95, state=CardState.RELEARNING)
        assert LevelTwo().round(_request(relearning)) is None
        assert LevelTwo().round(_request(memory_at(40, 0.95, lapsed=True))) is None

    def test_no_targets_is_no_level_two(self):
        spec = TemplateSpec("t", answer_field="Word")
        assert LevelTwo().round(_request(spec=spec)) is None


class TestTargets:
    def test_an_empty_target_is_skipped_and_each_left_has_its_chance(self):
        badges = Counter(
            LevelTwo().round(_request(reps=reps)).badge for reps in range(300)
        )
        assert set(badges) == {"Synonym", "Antonym"}
        assert 100 < badges["Synonym"] < 200

    def test_all_empty_stays_at_level_one(self):
        fields = {**_FIELDS, "Synonyms": "resilient", "Antonyms": ""}
        assert LevelTwo().round(_request(fields=fields)) is None

    def test_the_cards_own_answer_is_never_an_item(self):
        for reps in range(50):
            round_ = LevelTwo().round(_request(reps=reps))
            assert "resilient" not in round_.answers
            assert "resilient" in round_.excluded

    def test_the_pick_is_seeded(self):
        first = LevelTwo().round(_request(reps=7))
        assert LevelTwo().round(_request(reps=7)) == first


class TestTheAnswers:
    def test_typing_accepts_any_item_a_choice_or_cue_pins_one(self):
        custom = {LADDER_KEY: "a3jc3j"}
        round_ = LevelTwo().round(_request(custom=custom))
        assert round_.wanted is AnswerForm.TYPE
        assert set(round_.accepted(AnswerForm.TYPE)) == set(round_.answers)
        assert round_.accepted(AnswerForm.CHOICE) == (round_.answer.shown,)
        assert round_.accepted(AnswerForm.CUE) == (round_.answer.shown,)

    def test_the_item_carries_its_own_clip(self):
        clips = {
            r.item.answer: r.item.clip
            for r in (LevelTwo().round(_request(reps=n)) for n in range(60))
            if r.badge == "Synonym"
        }
        assert clips == {"tough": "tough.mp3", "hardy": "hardy_1.mp3"}


class TestPerTargetLadders:
    def test_each_target_asks_at_its_own_rung(self):
        custom = {LADDER_KEY: LadderRecord.encode({"a": TargetState(Rung.CUE)})}
        wanted = {
            r.badge: r.wanted
            for r in (
                LevelTwo().round(_request(reps=n, custom=custom)) for n in range(40)
            )
        }
        assert wanted == {"Synonym": AnswerForm.CUE, "Antonym": AnswerForm.CHOICE}

    def test_a_target_sent_back_asks_level_one_and_keeps_its_name(self):
        custom = {LADDER_KEY: "a0jc0j"}
        round_ = LevelTwo().round(_request(custom=custom))
        assert round_.level == 1 and round_.target in {"a", "c"}
        assert round_.answer.shown == "resilient"
