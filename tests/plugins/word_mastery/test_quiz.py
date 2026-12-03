"""The answer overlay's text logic: comparison, hints, written options, distractors."""

from __future__ import annotations

import pytest

from omnia.plugins.word_mastery.quiz import (
    AnswerText,
    ChoiceList,
    CueMasker,
    DistractorPool,
    normalize,
    seeded_order,
)

_PHRASALS = [
    "give in",
    "give out",
    "give away",
    "take up",
    "look after",
    "go",
    "a much longer phrase",
]


class TestAnswerComparison:
    @pytest.mark.parametrize(
        "typed", ["give up", "Give Up", "  give   up ", "give up!", "GIVE UP."]
    )
    def test_case_spacing_and_punctuation_do_not_matter(self, typed):
        assert AnswerText("give up").matches(typed)

    @pytest.mark.parametrize("typed", ["give", "give in", "gave up", "", "   "])
    def test_a_different_or_empty_attempt_is_wrong(self, typed):
        assert not AnswerText("give up").matches(typed)

    def test_each_spelling_separated_by_semicolon_or_spaced_slash_counts(self):
        answer = AnswerText("colour; color / hue")
        for typed in ("colour", "Color", "hue", "colour; color / hue"):
            assert answer.matches(typed), typed
        assert not answer.matches("tint")

    @pytest.mark.parametrize(
        ("answer", "wrong"),
        [("Yes, please", "yes"), ("1,000", "1"), ("well, actually", "actually")],
    )
    def test_a_comma_does_not_split_an_answer(self, answer, wrong):
        assert not AnswerText(answer).matches(wrong)
        assert AnswerText(answer).matches(answer.upper())

    def test_a_slash_inside_a_word_is_not_a_separator(self):
        assert not AnswerText("and/or").matches("and")

    def test_accents_are_letters_not_decoration(self):
        assert AnswerText("café").matches("Café")
        assert not AnswerText("café").matches("cafe")
        assert AnswerText("bỏ cuộc").matches("Bỏ Cuộc")

    def test_an_apostrophe_does_not_split_a_word(self):
        assert normalize("Don't give up!") == "dont give up"
        assert AnswerText("don't").matches("dont")

    def test_an_answer_of_only_markup_or_spaces_is_empty(self):
        assert AnswerText("  ").is_empty
        assert AnswerText("...").is_empty
        assert not AnswerText("go").is_empty


class TestLetterCue:
    def test_first_letter_of_each_word_then_underscores(self):
        assert AnswerText("give up").letter_cue() == "g___ u_"

    def test_only_the_first_spelling_is_hinted(self):
        assert AnswerText("colour; color").letter_cue() == "c_____"

    def test_an_apostrophe_is_kept(self):
        assert AnswerText("don't give up").letter_cue() == "d__'_ g___ u_"

    def test_a_hyphen_is_kept(self):
        assert AnswerText("well-known").letter_cue() == "w___-k____"


class TestCueMasking:
    def test_the_answer_inside_the_hint_is_masked(self):
        masked = CueMasker().mask("to give up: stop trying", AnswerText("give up"))
        assert masked == "to g___ u_: stop trying"

    @pytest.mark.parametrize(
        ("hint", "expected"),
        [
            ("she gave up smoking", "she g___ u_ smoking"),
            ("he gives up often", "he g____ u_ often"),
            ("giving up is hard", "g_____ u_ is hard"),
            ("Give-up!", "G___-u_!"),
        ],
    )
    def test_every_inflection_is_masked_with_its_own_length(self, hint, expected):
        assert CueMasker().mask(hint, AnswerText("give up")) == expected

    def test_words_split_by_other_text_are_not_the_answer(self):
        hint = "give it up, give, then up"
        assert CueMasker().mask(hint, AnswerText("give up")) == hint

    def test_a_hint_without_the_answer_is_unchanged(self):
        hint = "bỏ cuộc, từ bỏ"
        masker = CueMasker()
        assert masker.mask(hint, AnswerText("give up")) == hint
        assert not masker.contains(hint, AnswerText("give up"))

    def test_an_ambiguous_answer_does_not_hide_another_word(self):
        # "left" (a direction) must not hide "leave"; a "leave" answer does hide "left".
        assert CueMasker().mask("Leave now", AnswerText("left")) == "Leave now"
        assert CueMasker().mask("He left early", AnswerText("leave")) == "He l___ early"

    @pytest.mark.parametrize(
        ("hint", "answer", "expected"),
        [
            ("Don't give up now", "don't give up", "D__'_ g___ u_ now"),
            ("He doesn’t care", "doesn't", "He d____'_ care"),
            ("Rock'n'roll is here", "rock'n'roll", "R___'_'____ is here"),
        ],
    )
    def test_a_word_with_an_apostrophe_is_one_word(self, hint, answer, expected):
        assert CueMasker().mask(hint, AnswerText(answer)) == expected

    @pytest.mark.parametrize(
        ("hint", "answer", "expected"),
        [
            ("l'homme est là", "homme", "l'h____ est là"),
            ("C'est l'amitié qui compte", "amitié", "C'est l'a_____ qui compte"),
            ("un homme d'affaires", "homme d'affaires", "un h____ d'________"),
            ("j'aime le café", "aimer", "j'a___ le café"),
        ],
    )
    def test_french_elision_masks_only_the_word(self, hint, answer, expected):
        assert CueMasker().mask(hint, AnswerText(answer)) == expected

    def test_an_elision_is_not_read_inside_a_phrase(self):
        # Only the FIRST word of the answer may carry an elided article in front of it.
        hint = "give l'up"
        assert CueMasker().mask(hint, AnswerText("give up")) == hint

    def test_every_accepted_spelling_is_masked(self):
        masked = CueMasker().mask("colour or color", AnswerText("colour; color"))
        assert masked == "c_____ or c____"


class TestChoiceParsing:
    def test_double_pipes(self):
        assert ChoiceList.parse("give in || give out ||take up") == [
            "give in",
            "give out",
            "take up",
        ]

    def test_one_per_line_dropping_blanks_and_repeats(self):
        assert ChoiceList.parse("give in\n\ngive out\nGive In\n") == [
            "give in",
            "give out",
        ]

    @pytest.mark.parametrize(
        "text",
        [
            '["give in", "give out"]',
            '{"options": ["give in", "give out"]}',
            '{"usage": {"options": ["give in", "give out"]}}',
        ],
    )
    def test_json_shapes(self, text):
        assert ChoiceList.parse(text) == ["give in", "give out"]

    @pytest.mark.parametrize(
        "junk",
        ["{not json", "[1, 2]", '{"usage": "x"}', '{"other": []}', "|| ||", "[]"],
    )
    def test_junk_is_unreadable(self, junk):
        assert ChoiceList.parse(junk) is None

    def test_an_empty_field_is_empty_not_unreadable(self):
        assert ChoiceList.parse("  \n ") == []

    def test_the_answer_is_dropped_in_any_case_or_spelling(self):
        options = ["Give Up", "give in", "colour", "take up"]
        assert ChoiceList.without_answer(options, AnswerText("give up")) == [
            "give in",
            "colour",
            "take up",
        ]
        assert ChoiceList.without_answer(
            ["Color", "hue"], AnswerText("colour; color")
        ) == ["hue"]


class TestDistractorPool:
    def test_the_most_confusable_come_first(self):
        picked = DistractorPool(_PHRASALS).pick(AnswerText("give up"), "1:0")
        assert sorted(picked) == ["give away", "give in", "give out"]

    def test_a_lower_tier_fills_in_when_the_best_runs_short(self):
        pool = DistractorPool(["give in", "take up", "a much longer phrase", "go"])
        picked = pool.pick(AnswerText("give up"), "1:0")
        assert picked[0] == "give in"
        assert sorted(picked[1:]) == ["go", "take up"]

    def test_the_same_seed_gives_the_same_pick(self):
        answer = AnswerText("look up")
        pool = DistractorPool(
            [f"look {p}" for p in ("in", "out", "at", "for", "into", "over")]
        )
        assert pool.pick(answer, "7:3") == DistractorPool(
            reversed([f"look {p}" for p in ("in", "out", "at", "for", "into", "over")])
        ).pick(answer, "7:3")

    def test_another_review_may_pick_others_among_equals(self):
        answer = AnswerText("look up")
        pool = DistractorPool(
            [f"look {p}" for p in ("in", "out", "at", "on", "by", "to", "ok")]
        )
        picks = {tuple(sorted(pool.pick(answer, f"7:{n}"))) for n in range(12)}
        assert len(picks) > 1

    def test_never_the_answer_its_spellings_or_case_variants(self):
        pool = ["GIVE UP", "give up!", "Give Up", "give in", "give out", "give away"]
        picked = DistractorPool(pool).pick(AnswerText("give up"), "1:0")
        assert sorted(picked) == ["give away", "give in", "give out"]
        picked = DistractorPool(["Color", "COLOUR", "hue", "tint"]).pick(
            AnswerText("colour; color"), "s"
        )
        assert sorted(picked) == ["hue", "tint"]

    def test_excluded_options_and_repeats_are_skipped(self):
        pool = DistractorPool(
            ["give in", "Give In", "give out", "give away", "take up"]
        )
        assert len(pool) == 4
        picked = pool.pick(AnswerText("give up"), "1:0", exclude=["give out"])
        assert "give out" not in picked
        assert len(picked) == len({p.lower() for p in picked}) == 3

    def test_too_small_a_pool_gives_what_there_is(self):
        picked = DistractorPool(["give in", ""]).pick(AnswerText("give up"), "s")
        assert picked == ["give in"]

    def test_a_large_tier_is_sampled_not_walked(self):
        # 5 000 equally good candidates: the pick still comes from the best tier, varies with
        # the seed, and never needs more than the capped sample.
        pool = DistractorPool([f"g{n:04d} up" for n in range(5000)], cap=16)
        picked = pool.pick(AnswerText("gxxxx up"), "1:0")
        assert len(picked) == 3 and all(p.startswith("g") for p in picked)
        assert pool.pick(AnswerText("gxxxx up"), "1:1") != picked


class TestSeededOrder:
    def test_stable_and_independent_of_input_order(self):
        items = ["a", "b", "c", "d"]
        assert seeded_order(items, "s") == seeded_order(reversed(items), "s")
        assert sorted(seeded_order(items, "s")) == items
