"""The answer overlay's text logic: comparison, hints, written options, distractors."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.domain.overlay.quiz import (
    AnswerText,
    ChoiceList,
    CueMasker,
    DistractorPool,
    PhraseCue,
    ScopedPool,
    is_sentence,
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

    def test_a_typed_answer_splits_at_a_semicolon_however_long_the_parts(self):
        answer = AnswerText("come to terms with something; accept")
        assert answer.matches("accept")
        assert answer.matches("come to terms with something")
        assert ChoiceList.without_answer(["accept", "deny"], answer) == ["deny"]
        assert answer.letter_cue() == "c___ t_ t____ w___ s________"

    def test_in_a_spoken_answer_a_semicolon_in_a_sentence_is_punctuation(self):
        text = "I listened to both sides first; then I proposed a fix"
        answer = AnswerText(text, split_long=False)
        assert not answer.matches("then I proposed a fix")
        assert answer.matches(text)
        assert AnswerText(text).matches("then I proposed a fix")  # typed: two spellings

    def test_spoken_short_parts_are_spellings_up_to_four_words_each(self):
        answer = AnswerText("look forward to it / can't wait for it", split_long=False)
        assert answer.matches("can't wait for it")
        assert answer.matches("look forward to it")
        longer = AnswerText(
            "I look forward to it / I really cannot wait for it", split_long=False
        )
        assert not longer.matches("I look forward to it")

    def test_an_answer_of_only_markup_or_spaces_is_empty(self):
        assert AnswerText("  ").is_empty
        assert AnswerText("...").is_empty
        assert not AnswerText("go").is_empty


class TestLetterCue:
    def test_first_letter_of_each_word_then_underscores(self):
        assert AnswerText("give up").letter_cue() == "g___ u_"

    def test_only_the_first_spelling_is_hinted(self):
        assert AnswerText("colour; color").letter_cue() == "c_____"

    def test_a_spoken_sentence_with_a_semicolon_is_hinted_whole(self):
        answer = AnswerText(
            "I listened first; then I fixed it myself", split_long=False
        )
        assert answer.letter_cue() == "I l_______ f____; t___ I f____ i_ m_____"
        assert AnswerText(answer.text).letter_cue() == "I l_______ f____"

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


class TestPhraseCue:
    _ANSWER = AnswerText("We shipped it in two weeks by cutting the scope early")

    def test_the_phrases_are_masked_in_the_answer_in_answer_order(self):
        masked, phrases = PhraseCue().mask(
            self._ANSWER, ["cutting the scope", "two weeks"]
        )
        assert masked == "We shipped it in t__ w____ by c______ t__ s____ early"
        assert phrases == ("two weeks", "cutting the scope")

    def test_a_phrase_is_found_in_any_inflection(self):
        masked, phrases = PhraseCue().mask(
            AnswerText("In the end she gave up smoking"), ["give up"]
        )
        assert masked == "In the end she g___ u_ smoking"
        assert phrases == ("give up",)

    def test_phrases_not_in_the_answer_are_skipped(self):
        masked, phrases = PhraseCue().mask(self._ANSWER, ["two weeks", "on budget"])
        assert phrases == ("two weeks",)
        assert "t__ w____" in masked

    def test_nothing_found_leaves_the_answer_as_shown(self):
        answer = AnswerText("  We   shipped it ")
        assert PhraseCue().mask(answer, ["on budget"]) == ("We shipped it", ())
        assert PhraseCue().mask(answer, []) == ("We shipped it", ())

    def test_a_phrase_inside_an_already_masked_one_is_not_found_twice(self):
        _masked, phrases = PhraseCue().mask(self._ANSWER, ["two weeks", "weeks"])
        assert phrases == ("two weeks",)

    @pytest.mark.parametrize(
        "phrases", [["cause", "root cause"], ["root cause", "cause"]]
    )
    def test_a_longer_phrase_wins_over_one_inside_it_in_any_order(self, phrases):
        answer = AnswerText("We found the root cause in a day")
        masked, found = PhraseCue().mask(answer, phrases)
        assert masked == "We found the r___ c____ in a day"
        assert found == ("root cause",)

    def test_a_one_character_word_is_masked_whole(self):
        masked, found = PhraseCue().mask(
            AnswerText("Latency fell by 5 x in a week"), ["5 x", "a week"]
        )
        assert masked == "Latency fell by _ _ in _ w___"
        assert found == ("5 x", "a week")
        # The letter cue and a cue field keep a one-letter word as it is.
        assert CueMasker().mask("give a hand", AnswerText("a hand")) == "give a h___"

    def test_typographic_apostrophes_do_not_hide_a_phrase(self):
        masked, phrases = PhraseCue().mask(
            AnswerText("I’d rather ask early"), ["ask early"]
        )
        assert masked == "I'd rather a__ e____" and phrases == ("ask early",)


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


class TestSentenceDistractors:
    _ANSWER = AnswerText("I start by listening to every side first")  # 7 words
    # Sentences of 8-9 words starting with other letters, and short replies starting with
    # the answer's own "I": by first letter the short ones would look as close.
    _POOL = [
        "Then we measured it again the next week",
        "We split all of the work into tracks",
        "So I wrote the plan down for the team",
        "I agree",
        "I do",
        "I see",
        "In a way",
        "A very long answer that goes on and on and on for far too many words",
    ]

    def test_a_sentence_is_four_words_or_more(self):
        assert is_sentence("give up on it!")  # punctuation is not a word
        assert not is_sentence("give up - now")

    def test_sentences_are_matched_by_word_count_not_first_letter(self):
        picked = DistractorPool(self._POOL).pick(self._ANSWER, "1:0")
        assert sorted(picked) == sorted(self._POOL[:3])

    def test_a_short_answer_still_prefers_its_first_letter(self):
        picked = DistractorPool(["take up", "give in"]).pick(AnswerText("give up"), "s")
        assert picked[0] == "give in"


class TestScopedPool:
    _ROWS = [
        ("we cut the scope early", "Behavioural", "Deadlines"),
        ("we shipped in two weeks", "Behavioural", "Deadlines"),
        ("i asked my lead for help", "Behavioural", "Conflict"),
        ("i listened to both sides first", "Behavioural", "Conflict"),
        ("we added a cache in front", "System design", "Caching"),
        ("we sharded the table by user", "System design", "Storage"),
        ("we kept a write ahead log", "System design", "Storage"),
    ]
    _ANSWER = AnswerText("we cut the scope early")

    def _pick(self, rows=None, seed="1:0", **kwargs):
        return ScopedPool(rows or self._ROWS).pick(self._ANSWER, seed, **kwargs)

    def test_never_an_answer_of_the_same_distinct_value(self):
        for seed in range(20):
            picked = self._pick(seed=str(seed), distinct="Deadlines")
            assert "we shipped in two weeks" not in picked
            assert len(picked) == 3

    def test_the_same_group_comes_first(self):
        picked = self._pick(group="Behavioural", distinct="Deadlines")
        assert sorted(picked[:2]) == [
            "i asked my lead for help",
            "i listened to both sides first",
        ]
        assert picked[2] in {r[0] for r in self._ROWS if r[1] == "System design"}

    def test_the_whole_pool_tops_up_a_small_group(self):
        rows = [*self._ROWS, ("we wrote it down", "Solo", "")]
        picked = self._pick(rows, group="Solo")
        assert picked[0] == "we wrote it down" and len(picked) == 3

    def test_empty_values_scope_nothing(self):
        rows = [(answer, "", "") for answer, _g, _d in self._ROWS]
        assert self._pick(rows, group="", distinct="") == DistractorPool(
            r[0] for r in rows
        ).pick(self._ANSWER, "1:0")
        # An empty distinct value on the asked note keeps nobody out, even notes with none.
        assert len(self._pick(rows, distinct="")) == 3

    def test_the_answer_and_excluded_options_are_never_offered(self):
        picked = self._pick(
            exclude=["we added a cache in front"], group="System design"
        )
        assert "we added a cache in front" not in picked
        assert "we cut the scope early" not in picked

    def test_the_same_seed_gives_the_same_pick(self):
        first = self._pick(group="System design", distinct="Deadlines")
        assert self._pick(group="System design", distinct="Deadlines") == first

    def test_a_warmed_pool_has_every_group_built(self):
        pool = ScopedPool(self._ROWS)
        assert set(pool.groups) == {"behavioural", "system design"}
        assert len(pool.groups["behavioural"]) == 4 and len(pool) == len(self._ROWS)
        before = dict(pool.groups)
        pool.pick(self._ANSWER, "2", group="BEHAVIOURAL")  # any case: the same group
        assert dict(pool.groups) == before

    def test_one_group_holding_every_row_is_the_whole_pool(self):
        rows = [(answer, "Behavioural", topic) for answer, _g, topic in self._ROWS]
        pool = ScopedPool(rows)
        [whole] = pool.groups.values()
        assert whole is pool._whole  # no second index of the same rows
        picked = pool.pick(
            self._ANSWER, "1:0", group="Behavioural", distinct="Deadlines"
        )
        assert len(picked) == 3 and "we shipped in two weeks" not in picked


class TestSeededOrder:
    def test_stable_and_independent_of_input_order(self):
        items = ["a", "b", "c", "d"]
        assert seeded_order(items, "s") == seeded_order(reversed(items), "s")
        assert sorted(seeded_order(items, "s")) == items
