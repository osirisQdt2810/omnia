"""A generated list loses the head word, its repeats and its excluded words — nothing else.

The words are generic (a word and a few synonyms or antonyms), never anyone's study material.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.lists import ListSanitiser


def _ul(*items: str) -> str:
    return "<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>"


class TestTheHeadWord:
    def test_the_head_word_itself_is_dropped(self):
        cleaned = ListSanitiser("glad").clean(_ul("glad (ɡlæd)", "cheerful (ˈtʃɪrfəl)"))

        assert cleaned == _ul("cheerful (ˈtʃɪrfəl)")

    def test_a_simple_variant_of_it_is_dropped(self):
        cleaned = ListSanitiser("scatter").clean(
            _ul("disperse", "scattered", "Scatters", "spread")
        )

        assert cleaned == _ul("disperse", "spread")

    def test_a_phrase_built_on_it_is_dropped(self):
        cleaned = ListSanitiser("daytime").clean(
            _ul("day", "daytime hours", "daylight")
        )

        assert cleaned == _ul("day", "daylight")

    def test_a_morphological_opposite_is_not_the_word(self):
        assert ListSanitiser("formal").clean(_ul("informal")) == _ul("informal")

    def test_markup_around_the_head_word_does_not_hide_it(self):
        cleaned = ListSanitiser("<b>glad</b>&nbsp;").clean(_ul("<i>glad</i>", "happy"))

        assert cleaned == _ul("happy")


class TestRepeats:
    def test_a_word_listed_twice_counts_once_in_any_case(self):
        cleaned = ListSanitiser("glad").clean(_ul("happy (ˈhæpi)", "HAPPY", "joyful"))

        assert cleaned == _ul("happy (ˈhæpi)", "joyful")

    def test_a_variant_of_an_earlier_word_is_a_repeat(self):
        assert ListSanitiser("x").clean(_ul("cheer", "cheers")) == _ul("cheer")


class TestTheExcludedList:
    def test_an_antonym_that_is_also_a_synonym_is_dropped(self):
        synonyms = _ul("cost (kɔst)", "value (ˈvælju)")

        cleaned = ListSanitiser("price", synonyms).clean(
            _ul("value (ˈvælju)", "discount (ˈdɪskaʊnt)", "costs")
        )

        assert cleaned == _ul("discount (ˈdɪskaʊnt)")

    def test_a_list_that_loses_every_item_comes_back_empty(self):
        assert ListSanitiser("price", _ul("cost")).clean(_ul("cost", "price")) == ""


class TestWhatIsKept:
    def test_a_value_with_no_list_is_returned_unchanged(self):
        assert ListSanitiser("glad").clean("glad, happy") == "glad, happy"

    def test_text_around_the_list_and_its_attributes_are_kept(self):
        value = '<p>Synonyms</p><ul class="x"><li>glad</li><li>happy</li></ul>'

        assert ListSanitiser("glad").clean(value) == (
            '<p>Synonyms</p><ul class="x"><li>happy</li></ul>'
        )

    def test_order_and_item_markup_are_kept(self):
        value = _ul("<b>joyful</b> (ˈdʒɔɪfəl)", "happy", "content")

        assert ListSanitiser("glad").clean(value) == value


class TestPlaceholders:
    def test_a_plain_placeholder_becomes_empty(self):
        assert ListSanitiser("glad").clean("No antonyms found.") == ""

    def test_a_list_holding_only_a_placeholder_becomes_empty(self):
        for placeholder in ("N/A", "none", "-", "No true antonym in this sense"):
            assert ListSanitiser("glad").clean(_ul(placeholder)) == "", placeholder

    def test_case_does_not_matter(self):
        assert ListSanitiser("glad").clean(_ul("NONE", "n/a")) == ""

    def test_an_explained_placeholder_is_dropped_too(self):
        cleaned = ListSanitiser("glad").clean(
            _ul("No synonyms found: nothing fits", "happy (ˈhæpi) (vui): plainer")
        )

        assert cleaned == _ul("happy (ˈhæpi) (vui): plainer")

    def test_the_word_no_is_not_a_placeholder(self):
        value = _ul("no (noʊ) (không): the opposite answer")

        assert ListSanitiser("yes").clean(value) == value


class TestTheLength:
    def test_seven_items_are_cut_to_the_first_five(self):
        words = ["happy", "cheerful", "joyful", "merry", "jolly", "elated", "content"]

        assert ListSanitiser("glad").clean(_ul(*words)) == _ul(*words[:5])

    def test_a_two_item_list_is_kept(self):
        value = _ul("happy (ˈhæpi)", "cheerful (ˈtʃɪrfəl)")

        assert ListSanitiser("glad").clean(value) == value

    def test_the_cap_counts_only_kept_items(self):
        words = [
            "glad",
            "happy",
            "happy",
            "cheerful",
            "joyful",
            "merry",
            "jolly",
            "elated",
        ]

        assert ListSanitiser("glad").clean(_ul(*words)) == _ul(
            "happy", "cheerful", "joyful", "merry", "jolly"
        )


class TestTheExplainedFormat:
    def test_the_head_word_is_removed_from_an_explained_list(self):
        cleaned = ListSanitiser("scared").clean(
            _ul(
                "scared (skɛrd) (sợ hãi): the word itself",
                "afraid (əˈfreɪd) (sợ): more formal than scared",
            )
        )

        assert cleaned == _ul("afraid (əˈfreɪd) (sợ): more formal than scared")

    def test_an_explanation_naming_the_head_word_does_not_drop_the_item(self):
        value = _ul("cheerful: brighter than glad")

        assert ListSanitiser("glad").clean(value) == value


class TestAnItemlessList:
    def test_an_empty_list_on_two_lines_becomes_empty(self):
        assert ListSanitiser("path").clean("<ul>\n</ul>") == ""

    def test_an_empty_list_with_blank_space_becomes_empty(self):
        assert ListSanitiser("path").clean("  <ul>  \n \n</ul>\n") == ""

    def test_an_empty_li_does_not_count_as_an_item(self):
        assert ListSanitiser("path").clean("<ul>\n<li> </li>\n</ul>") == ""


class TestTheModelsProse:
    _IPA = (
        "scared (ˈskɛrd) (sợ): informal",
        "frightened (ˈfraɪtənd) (hoảng sợ): sudden",
    )

    def test_a_sentence_before_the_colon_is_dropped(self):
        long = (
            "this word is hard because the definition is about a person who keeps watch"
        )
        cleaned = ListSanitiser("afraid").clean(_ul(*self._IPA, long))

        assert cleaned == _ul(*self._IPA)

    def test_reasoning_openers_are_dropped(self):
        for prose in (
            "Wait, the definition says a guardian",
            "Note: there are few true synonyms",
            "I think fearful fits too",
            "As a noun it means something else",
            "Let me check the part of speech",
            "Here are the synonyms",
            "let's check again",
        ):
            assert ListSanitiser("afraid").clean(_ul(prose, *self._IPA)) == _ul(
                *self._IPA
            ), prose

    def test_an_item_without_ipa_among_items_with_it_is_dropped(self):
        cleaned = ListSanitiser("afraid").clean(_ul(*self._IPA, "fearful: lasting"))

        assert cleaned == _ul(*self._IPA)

    def test_a_list_with_no_ipa_at_all_is_kept(self):
        plain = _ul("scared", "frightened", "fearful")

        assert ListSanitiser("afraid").clean(plain) == plain

    def test_real_words_that_look_like_openers_are_kept(self):
        items = (
            "here (ˈhɪr) (ở đây): this place",
            "as a rule (æz ə ˈrul) (thường thì): most of the time",
            "wait (ˈweɪt) (chờ): stay instead of going",
        )

        assert ListSanitiser("x").clean(_ul(*items)) == _ul(*items)

    def test_a_list_of_only_prose_becomes_empty(self):
        assert ListSanitiser("idle").clean(_ul("Wait, let me think about idle")) == ""


class TestTheHeadWordAsAWholeWord:
    def test_a_phrase_holding_a_one_word_head_is_dropped(self):
        cleaned = ListSanitiser("pot").clean(_ul("cooking pot", "pan", "kettle"))

        assert cleaned == _ul("pan", "kettle")

    def test_a_phrase_holding_a_phrase_head_is_dropped(self):
        cleaned = ListSanitiser("look up").clean(
            _ul("look up to", "consult", "search for")
        )

        assert cleaned == _ul("consult", "search for")

    def test_a_word_only_sharing_letters_is_kept(self):
        cleaned = ListSanitiser("look up").clean(_ul("outlook", "lookup table"))

        assert cleaned == _ul("outlook", "lookup table")
